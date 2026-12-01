"""Dashboards: student progress and self-paced study, teacher overview, super-admin console."""
import csv
from collections import Counter, defaultdict
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models
from django.db.models import Avg, Count, Q
from django.http import Http404, JsonResponse, StreamingHttpResponse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_http_methods

from engine import config as C
from engine.classifier import LABEL_TEXT
from engine.curriculum import SUBJECTS, subject_name, topic_name
from engine.model import LearnerState
from engine.recommender import recommend

from . import ratelimit, services
from .models import Book, Classroom, Item, Learner, Response, TeacherFeedback, Test
from .views import DEMO_USER, _grade, _is_demo, _learner, _subjects_meta, body, err, teacher_required

User = get_user_model()


def learner_required(view):
    def wrapped(request, *a, **kw):
        learner = _learner(request)
        if not learner:
            return err("Start first.", 401)
        return view(request, learner, *a, **kw)
    wrapped.__name__ = view.__name__
    return wrapped


def _pct(correct, n):
    return round(100 * correct / n) if n else None


def _local_date(dt):
    return timezone.localtime(dt).date()


# ---------------------------------------------------------------------
# Student dashboard
# ---------------------------------------------------------------------

def _level(theta, n):
    """1 to 5 from the skill estimate; 0 when nothing has been answered."""
    return 0 if n == 0 else 1 + int(max(0.0, min(0.999, (theta + 1.5) / 3.0)) * 5)


def _streak(dates):
    """Consecutive days of study ending today or yesterday."""
    if not dates:
        return 0
    today = timezone.localdate()
    day = today if today in dates else today - timedelta(days=1)
    n = 0
    while day in dates:
        n += 1
        day -= timedelta(days=1)
    return n


@learner_required
def learner_dashboard(request, learner):
    available = services.subjects_for(learner.grade)
    subject = request.GET.get("subject")
    subject = subject if subject in available else (learner.subject if learner.subject in available else available[0])
    st = LearnerState.from_dict(learner.state)
    langs = services.langs_of(subject)
    topics = services.topics_for(subject, learner.grade)
    t = services.track(learner, subject)
    labels = services._labels_for(learner, subject, st)
    all_resp = list(learner.responses.select_related("item").order_by("created", "id"))
    resp = [r for r in all_resp if r.item.subject == subject]

    skills = []
    for s in topics:
        rs = [r for r in resp if r.item.topic == s]
        recent = rs[-10:]
        lab = labels[s]
        skills.append({
            "key": s, "name": topic_name(s), "label": lab["label"], "text": LABEL_TEXT[lab["label"]],
            "conf": int(round(lab["conf"] * 100)), "level": _level(lab["theta"], lab["n"]), "answers": len(rs),
            "accuracy": _pct(sum(1 for r in rs if r.correct), len(rs)),
            "recent_accuracy": _pct(sum(1 for r in recent if r.correct), len(recent)),
            "action": services.ACTIONS[lab["label"]]})

    tail = resp[-40:]
    trend = []
    for i in range(0, len(tail), 5):
        chunk = tail[i:i + 5]
        if len(chunk) < 3 and trend:
            break                     # a tiny last step would draw a misleading dip
        trend.append({"upto": len(resp) - len(tail) + i + len(chunk),
                      "accuracy": _pct(sum(1 for r in chunk if r.correct), len(chunk))})
    languages = []
    for l in langs:
        rs = [r for r in resp if r.lang == l]
        languages.append({"code": l, "name": C.LANG_NAMES_EN[l], "answers": len(rs),
                          "accuracy": _pct(sum(1 for r in rs if r.correct), len(rs))})

    subjects = []
    for s in available:
        ts = services.track(learner, s)
        rs = [r for r in all_resp if r.item.subject == s]
        lab = services._labels_for(learner, s, st)
        subjects.append({"key": s, "names": SUBJECTS[s]["names"], "kind": SUBJECTS[s]["kind"], "phase": ts["phase"],
                         "done": ts["plan_pos"], "total": len(ts["plan"]), "answers": len(rs),
                         "topics": len(lab), "secure": sum(1 for v in lab.values() if v["label"] == "secure"),
                         "accuracy": _pct(sum(1 for r in rs if r.correct), len(rs))})

    dates = {_local_date(r.created) for r in all_resp}
    nxt = None
    if t["phase"] == "practice":
        rec = recommend(st, labels, t["practice_counts"], services.overrides_for(learner), langs)
        if rec:
            nxt = {"skill": topic_name(rec["skill"]), "lang": C.LANG_NAMES_EN[rec["lang"]],
                   "reason": rec["reason"], "kind": rec["kind"]}
    recent_rows = [{"when": timezone.localtime(r.created).strftime("%d %b, %H:%M"),
                    "subject": subject_name(r.item.subject), "skill": topic_name(r.item.topic),
                    "lang": C.LANG_NAMES_EN[r.lang], "correct": r.correct, "phase": r.phase}
                   for r in reversed(all_resp[-8:])]
    g = learner.grade
    near = [x for x in range(g - 2, g + 3) if 1 <= x <= 10]
    return JsonResponse({
        "learner": {"name": learner.name, "grade": g},
        "needs_pin": bool(learner.classroom and not learner.pin_hash),
        "class": {"name": learner.classroom.name, "code": learner.classroom.code} if learner.classroom else None,
        "subject": subject, "subject_names": SUBJECTS[subject]["names"], "subjects": subjects,
        "phase": t["phase"], "diagnostic": {"done": t["plan_pos"], "total": len(t["plan"])},
        "totals": {"answers": len(all_resp), "correct": sum(1 for r in all_resp if r.correct),
                   "accuracy": _pct(sum(1 for r in all_resp if r.correct), len(all_resp)),
                   "days": len(dates), "streak": _streak(dates),
                   "secure": sum(1 for s in skills if s["label"] == "secure"), "topics": len(skills)},
        "skills": skills, "trend": trend, "languages": languages, "recent": recent_rows, "next": nxt,
        "strong": C.LANG_NAMES_EN[st.strong_lang(langs)], "mode": learner.mode,
        "options": {"levels": list(services.SELF_LEVELS),
                    "langs": [{"code": l, "name": C.LANG_NAMES[l]} for l in langs],
                    "grades": near,
                    "topics_by_grade": {str(x): [{"key": s, "name": topic_name(s)} for s in services.topics_for(subject, x)]
                                        for x in near}},
    })


@require_http_methods(["POST"])
@learner_required
def learner_join(request, learner):
    d = body(request)
    code = str(d.get("code", "")).strip().upper()
    ip = ratelimit.get_client_ip(request)
    is_locked, retry_after = ratelimit.is_rate_limited("class_code", ip)
    if is_locked:
        return ratelimit.rate_limit_response(retry_after, "Too many wrong class code attempts. Please wait a few minutes.")

    classroom = Classroom.objects.filter(code=code).first()
    if not classroom:
        ratelimit.record_failure("class_code", ip, max_failures=80, lock_duration_sec=900)
        return err("That class code was not found. Check it with your teacher.")

    if classroom.learners.filter(name__iexact=learner.name).exclude(pk=learner.pk).exists():
        return err("That name is already taken in this class. Please contact your teacher or choose a different name.")

    pin = str(d.get("pin", "")).strip()
    pin_confirm = str(d.get("pin_confirm", "")).strip()
    if not (pin.isdigit() and 4 <= len(pin) <= 6):
        return err("PIN must be 4 to 6 digits.")
    if pin != pin_confirm:
        return err("PINs do not match.")
    learner.pin_hash = make_password(pin)

    learner.classroom = classroom
    if not learner.responses.exists() and learner.grade != classroom.grade:
        learner.grade = classroom.grade     # nothing answered yet, so move to the class's level
        learner.tracks, learner.labels, learner.pending, learner.mode = {}, {}, None, None
        learner.subject = "maths"
        learner.save()
        services.track(learner, "maths")
    learner.save()
    return JsonResponse({"class": {"name": classroom.name, "code": classroom.code, "grade": classroom.grade}})


@require_http_methods(["POST"])
@learner_required
def learner_set_pin(request, learner):
    if learner.pin_hash or not learner.classroom:
        return err("PIN already set or learner does not belong to a class.", 403)
    d = body(request)
    pin = str(d.get("pin", "")).strip()
    pin_confirm = str(d.get("pin_confirm", "")).strip()
    if not (pin.isdigit() and 4 <= len(pin) <= 6):
        return err("PIN must be 4 to 6 digits.")
    if pin != pin_confirm:
        return err("PINs do not match.")
    learner.pin_hash = make_password(pin)
    learner.save(update_fields=["pin_hash"])
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
@learner_required
def learner_self(request, learner):
    d = body(request)
    subject, skill, lang, level = d.get("subject"), d.get("skill"), d.get("lang"), d.get("level")
    grade = _grade(d.get("grade"), learner.grade)
    if subject not in services.subjects_for(learner.grade):
        return err("Choose a subject.")
    if services.track(learner, subject)["phase"] != "practice":
        return err("Finish the quick check for this subject first.", 409)
    if abs(grade - learner.grade) > 2:
        return err("Choose your own class or one up to two classes away.")
    if skill not in services.topics_for(subject, grade) or lang not in services.langs_of(subject) \
            or level not in services.SELF_LEVELS:
        return err("Choose a topic, a language and a level.")
    learner.mode = {"subject": subject, "skill": skill, "lang": lang, "level": level, "grade": grade}
    learner.subject = subject
    learner.pending = None
    services.track(learner, subject)["summary_seen"] = True   # the dashboard already shows what the summary does
    learner.save()
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
@learner_required
def learner_self_exit(request, learner):
    learner.mode = None
    if learner.pending and learner.pending.get("phase") == "self":
        learner.pending = None
    learner.save()
    return JsonResponse({"ok": True})


# ---------------------------------------------------------------------
# Teacher dashboard
# ---------------------------------------------------------------------

GAP_WEIGHT = {"both": 3, "skill": 2, "language": 1}


def _day_counts(qs, days=14):
    """Answers per local day for the last `days` days, oldest first, zero-filled."""
    since = timezone.localdate() - timedelta(days=days - 1)
    counts = Counter(_local_date(dt) for dt in
                     qs.filter(created__date__gte=since - timedelta(days=1)).values_list("created", flat=True))
    return [{"date": (since + timedelta(days=i)).strftime("%d %b"), "n": counts.get(since + timedelta(days=i), 0)}
            for i in range(days)]


def _gap_text(skill, label):
    return f"{subject_name(skill.split('.')[0])}, {topic_name(skill)}: {LABEL_TEXT[label].lower()}"


@teacher_required
def teacher_overview(request):
    classes = list(request.user.classrooms.order_by("-created"))
    learners = list(Learner.objects.filter(classroom__in=classes).select_related("classroom"))
    answers = Response.objects.filter(learner__classroom__in=classes)
    now = timezone.now()
    week_ago = now - timedelta(days=7)
    last_seen = {}
    for lid, dt in answers.values_list("learner_id", "created"):
        if lid not in last_seen or dt > last_seen[lid]:
            last_seen[lid] = dt
    counts = dict(Counter(answers.values_list("learner_id", flat=True)))
    attention = []
    dist = {s: Counter() for s in SUBJECTS}
    per_class = defaultdict(lambda: {"n": 0, "cells": 0, "secure": 0, "gaps": Counter(), "active": 0})
    for L in learners:
        pc = per_class[L.classroom_id]
        pc["n"] += 1
        seen = last_seen.get(L.pk)
        idle = seen is None or seen < week_ago
        pc["active"] += 0 if idle else 1
        gaps = []
        for skill, d in L.labels.items():
            lab = d.get("label", "unknown")
            subj = skill.split(".")[0]
            if subj in dist:
                dist[subj][lab] += 1
            if lab != "unknown":
                pc["cells"] += 1
                pc["secure"] += lab == "secure"
            if lab in GAP_WEIGHT:
                pc["gaps"][lab] += 1
                gaps.append((skill, lab))
        gaps.sort(key=lambda g: -GAP_WEIGHT[g[1]])
        if gaps or (idle and seen is not None):
            reason = "; ".join(_gap_text(s, lab) for s, lab in gaps[:2]) if gaps else "No activity this week"
            attention.append({"id": L.pk, "name": L.name, "class": L.classroom.name, "code": L.classroom.code,
                              "reason": reason, "more": max(0, len(gaps) - 2), "idle": idle,
                              "score": sum(GAP_WEIGHT[lab] for _, lab in gaps) + (1 if idle else 0),
                              "answers": counts.get(L.pk, 0)})
    attention.sort(key=lambda a: (-a["score"], a["name"]))
    books_map = dict(Book.objects.filter(classroom__in=classes).values("classroom_id").annotate(c=Count("id")).values_list("classroom_id", "c"))
    pending_map = dict(
        Item.objects.filter(source=Item.BOOK, approved=False).filter(
            models.Q(classroom__in=classes) | models.Q(chapter__book__classroom__in=classes)
        ).values("classroom_id").annotate(c=Count("id")).values_list("classroom_id", "c")
    )
    unapproved_count = Item.objects.filter(source=Item.BOOK, approved=False).filter(
        models.Q(classroom__in=classes) | models.Q(chapter__book__classroom__in=classes)
    ).distinct().count()

    open_tests_list = []
    for t in Test.objects.filter(classroom__in=classes, open=True).select_related("classroom").order_by("-created"):
        done = t.attempts.filter(submitted__isnull=False).values("learner").distinct().count()
        n_learners = t.classroom.learners.count()
        open_tests_list.append({
            "id": t.pk,
            "title": t.title,
            "class_name": t.classroom.name,
            "class_code": t.classroom.code,
            "grade": t.classroom.grade,
            "done": done,
            "learners": n_learners,
            "questions": len(t.blueprint),
            "created": timezone.localtime(t.created).strftime("%d %b %Y") if t.created else "",
        })

    cls = []
    for c in classes:
        pc = per_class[c.pk]
        cls.append({"name": c.name, "code": c.code, "grade": c.grade, "is_demo": c.is_demo, "n": pc["n"],
                    "active": pc["active"],
                    "secure_pct": round(100 * pc["secure"] / pc["cells"]) if pc["cells"] else None,
                    "gaps": {k: pc["gaps"].get(k, 0) for k in ("skill", "language", "both")},
                    "books": books_map.get(c.pk, 0),
                    "pending_approval": pending_map.get(c.pk, 0)})
    return JsonResponse({
        "is_demo": _is_demo(request.user), "user": request.user.username,
        "totals": {"classes": len(classes), "learners": len(learners), "answers": answers.count(),
                   "active_week": sum(1 for L in learners if L.pk in last_seen and last_seen[L.pk] >= week_ago),
                   "not_started": sum(1 for L in learners if L.pk not in last_seen),
                   "books": Book.objects.filter(classroom__in=classes).count(),
                   "tests": Test.objects.filter(classroom__in=classes).count(),
                   "pending_approval": unapproved_count},
        "classes": cls, "attention": attention[:10], "attention_total": len(attention),
        "open_tests": open_tests_list,
        "unapproved_count": unapproved_count,
        "daily": _day_counts(answers),
        "distribution": [{"skill": subject_name(s), "parts": [
            {"label": lab, "text": LABEL_TEXT[lab], "n": dist[s].get(lab, 0)}
            for lab in ("secure", "language", "skill", "both", "unknown")]}
            for s in SUBJECTS if sum(dist[s].values())],
        "grades": list(range(1, 11)),
    })


# ---------------------------------------------------------------------
# Super admin dashboard (Django superusers only)
# ---------------------------------------------------------------------

def admin_required(view):
    def wrapped(request, *a, **kw):
        if not request.user.is_authenticated:
            return err("Please log in.", 401)
        if not request.user.is_superuser:
            return err("Only the site administrator can open this.", 403)
        return view(request, *a, **kw)
    wrapped.__name__ = view.__name__
    return wrapped


@admin_required
def admin_overview(request):
    resp = Response.objects.all()
    lang_rows = []
    for l in C.LANGS:
        q = resp.filter(lang=l)
        n = q.count()
        lang_rows.append({"name": C.LANG_NAMES_EN[l], "answers": n, "accuracy": _pct(q.filter(correct=True).count(), n)})
    subject_rows = []
    for s in SUBJECTS:
        q = resp.filter(item__subject=s)
        n = q.count()
        subject_rows.append({"name": subject_name(s), "answers": n, "accuracy": _pct(q.filter(correct=True).count(), n)})
    grade_rows = [{"name": f"Class {g}", "learners": Learner.objects.filter(grade=g).count(),
                   "answers": Response.objects.filter(learner__grade=g).count()} for g in range(1, 11)]
    labels = Counter()
    for lab in Learner.objects.values_list("labels", flat=True):
        for d in lab.values():
            labels[d.get("label", "unknown")] += 1
    fb = TeacherFeedback.objects.aggregate(n=Count("id"), rating=Avg("rating"))
    week_ago = timezone.now() - timedelta(days=7)
    return JsonResponse({
        "totals": {
            "teachers": User.objects.filter(is_superuser=False).exclude(username=DEMO_USER).count(),
            "classes": Classroom.objects.count(), "learners": Learner.objects.count(), "answers": resp.count(),
            "no_class": Learner.objects.filter(classroom__isnull=True).count(),
            "active_week": Learner.objects.filter(responses__created__gte=week_ago).distinct().count(),
            "items": Item.objects.exclude(source=Item.GENERATED).count()},
        "daily": _day_counts(resp, 21), "languages": lang_rows, "subjects": subject_rows, "grades": grade_rows,
        "labels": [{"label": k, "text": LABEL_TEXT[k], "n": labels.get(k, 0)}
                   for k in ("secure", "language", "skill", "both", "unknown")],
        "feedback": {"n": fb["n"], "rating": round(fb["rating"], 2) if fb["rating"] else None,
                     "would_change": TeacherFeedback.objects.filter(would_change=True).count()},
        "settings": {"dev_login": settings.DEV_LOGIN, "teacher_signup": bool(settings.TEACHER_CODE),
                     "database": settings.DATABASES["default"]["ENGINE"].rsplit(".", 1)[-1],
                     "debug": settings.DEBUG},
    })


RESERVED_TEACHER_USERNAMES = {"demo_teacher", "dev_teacher", "dev_admin"}


@require_http_methods(["GET", "POST"])
@admin_required
def admin_users(request):
    if request.method == "POST":
        d = body(request)
        username = str(d.get("username", "")).strip()
        email = str(d.get("email", "")).strip()
        password = str(d.get("password", ""))

        if not username:
            return err("Username is required.")
        if len(username) > 150:
            return err("Username cannot exceed 150 characters.")

        try:
            User._meta.get_field("username").run_validators(username)
        except ValidationError as e:
            return err(" ".join(e.messages))

        if username.lower() in RESERVED_TEACHER_USERNAMES:
            return err("That username is reserved.")

        if User.objects.filter(username__iexact=username).exists():
            return err("A user with that username already exists.")

        # Email is optional when an admin adds a teacher; validated and unique case-insensitively when present
        if email:
            try:
                validate_email(email)
            except ValidationError:
                return err("Enter a valid email address.")
            if User.objects.filter(email__iexact=email).exists():
                return err("A user with that email already exists.")

        try:
            validate_password(password, user=User(username=username, email=email))
        except ValidationError as e:
            return err(" ".join(e.messages))

        # Always creates an active ordinary teacher (never staff or superuser; ignores any such fields)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )
        return JsonResponse({"ok": True, "user": {"id": user.pk, "username": user.username, "email": user.email}})

    rows = []
    for u in User.objects.annotate(nc=Count("classrooms", distinct=True)).order_by("-is_superuser", "username"):
        rows.append({"id": u.pk, "username": u.username, "email": u.email or "", "classes": u.nc, "active": u.is_active,
                     "is_admin": u.is_superuser, "is_demo": u.username == DEMO_USER,
                     "learners": Learner.objects.filter(classroom__teacher=u).count(),
                     "joined": timezone.localtime(u.date_joined).strftime("%d %b %Y"),
                     "last_login": timezone.localtime(u.last_login).strftime("%d %b %Y, %H:%M") if u.last_login else "Never"})
    return JsonResponse({"users": rows, "you": request.user.pk})


@require_http_methods(["POST"])
@admin_required
def admin_user_toggle(request, pk):
    user = User.objects.filter(pk=pk).first()
    if not user:
        raise Http404
    if user.pk == request.user.pk or user.is_superuser:
        return err("Administrators can't be switched off here.", 403)
    user.is_active = bool(body(request).get("active"))
    user.save(update_fields=["is_active"])
    return JsonResponse({"ok": True, "active": user.is_active})


@require_http_methods(["POST"])
@admin_required
def admin_user_reset_link(request, pk):
    target_user = User.objects.filter(pk=pk).first()
    if not target_user:
        raise Http404
    if target_user.is_superuser or target_user.pk == request.user.pk or target_user.username in (DEMO_USER, "dev_teacher", "dev_admin"):
        return err("Reset links cannot be created for administrators, demo, or your own account.", 403)
    if not target_user.is_active or not target_user.has_usable_password():
        return err("Cannot create reset link for inactive or disabled user.", 400)

    uid = urlsafe_base64_encode(force_bytes(target_user.pk))
    token = default_token_generator.make_token(target_user)
    link = f"{settings.SITE_URL}/teacher/reset#{uid}.{token}"
    return JsonResponse({"ok": True, "link": link})


@admin_required
def admin_items(request):
    """Bank and book questions one by one. Generated questions are used once, so they are grouped by wording."""
    def group(key, source, topic, meta):
        return f"generated: {topic} / {meta.get('template')}" if source == Item.GENERATED else key

    stats = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for key, source, topic, meta, lang, ok in Response.objects.values_list(
            "item__key", "item__source", "item__topic", "item__meta", "lang", "correct"):
        cell = stats[group(key, source, topic, meta)][lang]
        cell[0] += 1
        cell[1] += 1 if ok else 0
    rows, done = [], set()
    answered = Item.objects.filter(source=Item.GENERATED, response__isnull=False).distinct()
    for it in [*Item.objects.exclude(source=Item.GENERATED), *answered]:
        key = group(it.key, it.source, it.topic, it.meta)
        if key in done:
            continue
        done.add(key)
        by = stats.get(key, {})
        n = sum(v[0] for v in by.values())
        langs = {l: ({"n": by[l][0], "acc": _pct(by[l][1], by[l][0])} if l in by else {"n": 0, "acc": None})
                 for l in C.LANGS}
        flag = None
        for a in C.LANGS:     # a language far below another one on the same question
            for b in C.LANGS:
                x, y = langs[a], langs[b]
                if a != b and x["n"] >= 8 and y["n"] >= 8 and x["acc"] - y["acc"] >= 20:
                    flag = f"{C.LANG_NAMES_EN[b]} is {x['acc'] - y['acc']} points below {C.LANG_NAMES_EN[a]}: check the wording"
        generated = it.source == Item.GENERATED
        rows.append({"key": key, "subject": it.subject, "subject_name": subject_name(it.subject),
                     "topic": topic_name(it.topic), "grades": "any" if generated else f"{it.grade_min}-{it.grade_max}",
                     "difficulty": None if generated else round(it.difficulty, 2), "answers": n,
                     "accuracy": _pct(sum(v[1] for v in by.values()), n), "langs": langs, "flag": flag,
                     "text": ("Example: " if generated else "") + (it.text_en or it.text_hi or it.text_kn)})
    return JsonResponse({"items": rows, "subjects": _subjects_meta()})


@admin_required
def admin_learners(request):
    rows = []
    for L in Learner.objects.select_related("classroom").annotate(na=Count("responses")).order_by("-created")[:60]:
        last = L.responses.order_by("-created").first()
        rows.append({"id": L.pk, "name": L.name, "grade": L.grade, "class": L.classroom.name if L.classroom else None,
                     "code": L.classroom.code if L.classroom else None, "answers": L.na,
                     "last": timezone.localtime(last.created).strftime("%d %b, %H:%M") if last else "Never"})
    return JsonResponse({"learners": rows, "total": Learner.objects.count()})


def serialize_learner_export(learner):
    """Serialize all stored data for a single learner as a JSON-safe dictionary.
    Excludes any teacher passwords, secrets, or other learners' data.
    """
    return {
        "profile": {
            "id": learner.pk,
            "name": learner.name,
            "grade": learner.grade,
            "subject": learner.subject,
            "classroom": {
                "name": learner.classroom.name,
                "code": learner.classroom.code,
                "grade": learner.classroom.grade,
            } if learner.classroom else None,
            "created": learner.created.isoformat(),
        },
        "diagnostic_state": {
            "labels": learner.labels,
            "tracks": learner.tracks,
            "state": learner.state,
        },
        "overrides": [
            {
                "skill": o.skill,
                "kind": o.kind,
                "created": o.created.isoformat(),
            }
            for o in learner.overrides.all().order_by("skill")
        ],
        "answers": [
            {
                "id": r.pk,
                "item_key": r.item.key,
                "subject": r.item.subject,
                "topic": r.item.topic,
                "lang_shown": r.lang,
                "chosen": r.chosen,
                "correct": r.correct,
                "switched": r.switched,
                "phase": r.phase,
                "support": r.support,
                "created": r.created.isoformat(),
            }
            for r in learner.responses.select_related("item").order_by("created")
        ],
        "test_attempts": [
            {
                "id": a.pk,
                "test_id": a.test_id,
                "test_title": a.test.title if a.test else None,
                "score": a.score,
                "paper_length": len(a.paper) if isinstance(a.paper, list) else None,
                "started": a.started.isoformat() if a.started else None,
                "submitted": a.submitted.isoformat() if a.submitted else None,
            }
            for a in learner.attempts.select_related("test").order_by("started")
        ],
    }


@admin_required
def admin_learner_export(request, pk):
    learner = Learner.objects.filter(pk=pk).first()
    if not learner:
        raise Http404
    data = serialize_learner_export(learner)
    safe_name = "".join(c for c in learner.name if c.isalnum() or c in ("-", "_")).strip() or "student"
    resp = JsonResponse(data, json_dumps_params={"indent": 2, "ensure_ascii": False})
    resp["Content-Disposition"] = f'attachment; filename="learner_{learner.pk}_{safe_name}.json"'
    return resp


@require_http_methods(["POST"])
@admin_required
def admin_learner_delete(request, pk):
    learner = Learner.objects.filter(pk=pk).first()
    if not learner:
        raise Http404
    if _is_demo(request.user):
        return err("Demo account cannot delete students.", 403)
    d = body(request)
    confirm_name = str(d.get("confirm_name", "")).strip()
    if not confirm_name or confirm_name.lower() != learner.name.strip().lower():
        return err(f"Type the student's name ({learner.name}) to confirm deletion.", 400)
    learner.delete()
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
@admin_required
def admin_learner_pin(request, pk):
    learner = Learner.objects.filter(pk=pk).first()
    if not learner:
        raise Http404
    if _is_demo(request.user):
        return err("Demo account cannot change student PINs.", 403)
    d = body(request)
    pin = str(d.get("pin", "")).strip()
    if not (pin.isdigit() and 4 <= len(pin) <= 6):
        return err("PIN must be 4 to 6 digits.")
    learner.pin_hash = make_password(pin)
    learner.save(update_fields=["pin_hash"])
    if learner.classroom:
        c_code = learner.classroom.code.upper()
        l_name = learner.name.strip().lower()
        ratelimit.clear_account_lockout(f"pin:{c_code}:{l_name}")
        ratelimit.clear_failures("pin_name", f"{c_code}:{l_name}")
    ratelimit.clear_account_lockout(f"learner:{learner.pk}")
    ratelimit.clear_failures("pin_learner", str(learner.pk))
    return JsonResponse({"ok": True})


@admin_required
def admin_feedback(request):
    rows = [{"when": timezone.localtime(f.created).strftime("%d %b %Y, %H:%M"), "rating": f.rating,
             "would_change": f.would_change, "comment": f.comment}
            for f in TeacherFeedback.objects.order_by("-created")[:100]]
    return JsonResponse({"feedback": rows})


class _Echo:
    def write(self, value):
        return value


@admin_required
def admin_export(request):
    """All answers as CSV for analysis. Learners appear only as numbers, never by name."""
    writer = csv.writer(_Echo())
    qs = Response.objects.select_related("item", "learner__classroom").order_by("id").iterator(chunk_size=2000)

    def rows():
        yield writer.writerow(["response_id", "learner_id", "learner_class", "class_code", "answered_at", "item", "subject",
                               "topic", "difficulty", "language", "correct", "switched_language", "reading_help", "phase"])
        for r in qs:
            yield writer.writerow([r.pk, r.learner_id, r.learner.grade,
                                   r.learner.classroom.code if r.learner.classroom else "", r.created.isoformat(),
                                   r.item.key, r.item.subject, r.item.topic, r.item.difficulty, r.lang, int(r.correct),
                                   int(r.switched), int(r.support), r.phase])
    out = StreamingHttpResponse(rows(), content_type="text/csv")
    out["Content-Disposition"] = 'attachment; filename="learnbridge_answers.csv"'
    return out
