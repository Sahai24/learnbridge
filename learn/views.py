"""JSON API for the React front end (plus a catch-all that serves the built React app)."""
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from engine import config as C
from engine.classifier import LABEL_TEXT
from engine.curriculum import GRADES, SUBJECTS, subject_name, topic_name
from engine.model import LearnerState
from engine.ui import GLOSSARY, UI

from . import services
from .models import Classroom, Item, Learner, Override, TeacherFeedback

DEMO_USER = "demo_teacher"
DEMO_CODE = "DEMO01"
User = get_user_model()


def body(request):
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def err(msg, status=400):
    return JsonResponse({"error": msg}, status=status)


def teacher_required(view):
    def wrapped(request, *a, **kw):
        if not request.user.is_authenticated:
            return err("Please log in.", 401)
        return view(request, *a, **kw)
    wrapped.__name__ = view.__name__
    return wrapped


def _learner(request):
    lid = request.session.get("learner_id")
    return Learner.objects.filter(pk=lid).first() if lid else None


def _grade(value, default=None):
    try:
        g = int(value)
    except (TypeError, ValueError):
        return default
    return g if g in GRADES else default


def _subjects_meta(grade=None):
    keys = services.subjects_for(grade) if grade else list(SUBJECTS)
    return [{"key": k, "names": SUBJECTS[k]["names"], "kind": SUBJECTS[k]["kind"]} for k in keys]


# ---------- session ----------

@ensure_csrf_cookie
def session(request):
    learner = _learner(request)
    return JsonResponse({
        "learner": {"id": learner.pk, "name": learner.name, "grade": learner.grade, "subject": learner.subject}
        if learner else None,
        "user": {"username": request.user.username, "is_demo": request.user.username == DEMO_USER,
                 "is_admin": request.user.is_superuser}
        if request.user.is_authenticated else None,
        "demo_mode": settings.DEMO_MODE, "demo_code": DEMO_CODE,
        "teacher_signup": bool(settings.TEACHER_CODE),
        "langs": [{"code": l, "name": C.LANG_NAMES[l]} for l in C.LANGS],
        "grades": list(GRADES), "subjects": _subjects_meta(),
    })


# ---------- learner ----------

@require_http_methods(["POST"])
def learner_start(request):
    d = body(request)
    name = str(d.get("name", "")).strip()
    code = str(d.get("code", "")).strip().upper()
    if not name:
        return err("Please type your name.")
    classroom = None
    grade = _grade(d.get("grade"))
    if code:
        classroom = Classroom.objects.filter(code=code).first()
        if not classroom:
            return err("That class code was not found. Ask your teacher, or leave it empty.")
        grade = classroom.grade
    if grade is None:
        return err("Choose your class.")
    learner = services.start_learner(name, grade, classroom)
    request.session["learner_id"] = learner.pk
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def learner_leave(request):
    request.session.pop("learner_id", None)
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def learner_subject(request):
    learner = _learner(request)
    if not learner:
        return err("Start first.", 401)
    try:
        services.choose_subject(learner, str(body(request).get("subject", "")))
    except ValueError as e:
        return err(str(e))
    return JsonResponse({"ok": True})


def _question_payload(learner, pending, shown):
    item = Item.objects.get(key=pending["item"])
    subject = pending.get("subject") or item.subject
    t = services.track(learner, subject)
    if pending["phase"] == "diagnostic":
        progress = {"label": "Quick check", "done": t["plan_pos"], "total": len(t["plan"])}
    elif pending["phase"] == "self":
        progress = {"label": "Self study", "done": learner.responses.filter(phase="self").count(), "total": None}
    else:
        progress = {"label": "Practice", "done": sum(t["practice_counts"].values()), "total": None}
    help_block = None
    if pending.get("support"):
        strong = services.get_state(learner).strong_lang(services.langs_of(subject))
        if strong != shown and strong in item.langs():
            help_block = {"lang": strong, "text": item.text(strong), "options": item.options_for(strong)}
    glossary = None
    if pending.get("support") and item.topic in GLOSSARY:
        glossary = [{"en": g[0], "hi": g[1], "kn": g[2]} for g in GLOSSARY[item.topic]]
    return {
        "key": item.key, "text": item.text(shown), "lang": shown, "planned_lang": pending["lang"],
        "options": item.options_for(shown), "tts": C.LANG_TTS[shown],
        "subject": subject_name(subject), "skill_name": topic_name(item.topic, shown),
        "progress": progress, "glossary": glossary, "help": help_block,
        "reason": pending["reason"] if pending["phase"] == "practice" else None,
        "ui": {k: v[shown] for k, v in UI.items()},
        "langs": [{"code": l, "name": C.LANG_NAMES[l]} for l in item.langs()],
    }


def learner_activity(request):
    learner = _learner(request)
    if not learner:
        return err("Start first.", 401)
    pending = services.next_activity(learner)
    if pending is None:
        return JsonResponse({"status": "summary"})
    item = Item.objects.get(key=pending["item"])
    lang = request.GET.get("lang")
    shown = lang if lang in item.langs() else pending["lang"]
    return JsonResponse({"status": "question", "learner": learner.name,
                         "question": _question_payload(learner, pending, shown)})


@require_http_methods(["POST"])
def learner_answer(request):
    learner = _learner(request)
    if not learner:
        return err("Start first.", 401)
    pending = learner.pending
    if not pending:
        return err("No question is waiting.", 409)
    item = Item.objects.get(key=pending["item"])
    d = body(request)
    shown = d.get("shown_lang") if d.get("shown_lang") in item.langs() else pending["lang"]
    try:
        chosen = int(d.get("choice"))
    except (TypeError, ValueError):
        chosen = None
    if chosen is None or not 0 <= chosen < len(item.options_for(shown)):
        return err("Please choose an answer.")
    resp, _ = services.record_response(learner, item, shown, chosen, switched=shown != pending["lang"],
                                       support=pending.get("support", False))
    return JsonResponse({"correct": resp.correct, "answer": item.answer, "chosen": chosen,
                         "answer_text": item.options_for(shown)[item.answer], "text": item.text(shown),
                         "lang": shown, "options": item.options_for(shown),
                         "ui": {k: v[shown] for k, v in UI.items()}})


def _summary_payload(learner, subject):
    st = LearnerState.from_dict(learner.state)
    t = services.track(learner, subject)
    return {"learner": learner.name, "subject": subject_name(subject), "rows": services.label_rows(learner, subject),
            "strong": C.LANG_NAMES_EN[st.strong_lang(services.langs_of(subject))],
            "first": not t["summary_seen"], "phase": t["phase"]}


def learner_summary(request):
    learner = _learner(request)
    if not learner:
        return err("Start first.", 401)
    subject = request.GET.get("subject") or learner.subject
    if subject not in SUBJECTS:
        subject = learner.subject
    t = services.track(learner, subject)
    if t["phase"] == Learner.DIAGNOSTIC:
        return JsonResponse({"status": "diagnostic"})
    return JsonResponse({"status": "ok", **_summary_payload(learner, subject)})


@require_http_methods(["POST"])
def learner_summary_continue(request):
    learner = _learner(request)
    if not learner:
        return err("Start first.", 401)
    services.track(learner, learner.subject)["summary_seen"] = True
    learner.save()
    return JsonResponse({"ok": True})


# ---------- teacher auth ----------

@require_http_methods(["POST"])
def auth_login(request):
    d = body(request)
    user = authenticate(request, username=str(d.get("username", "")), password=str(d.get("password", "")))
    if not user:
        return err("Wrong username or password.", 401)
    login(request, user)
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def auth_logout(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def auth_register(request):
    if not settings.TEACHER_CODE:
        return err("Teacher sign-up is switched off on this server.", 403)
    d = body(request)
    if str(d.get("code", "")) != settings.TEACHER_CODE:
        return err("Wrong teacher code.", 403)
    username, password = str(d.get("username", "")).strip(), str(d.get("password", ""))
    if not username or username == DEMO_USER or User.objects.filter(username=username).exists():
        return err("That username is not available.")
    try:
        validate_password(password)
    except ValidationError as e:
        return err(" ".join(e.messages))
    login(request, User.objects.create_user(username=username, password=password))
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def auth_demo(request):
    if not settings.DEMO_MODE:
        raise Http404
    user = User.objects.filter(username=DEMO_USER).first()
    if not user:
        return err("Demo data has not been created on this server.", 404)
    login(request, user)
    return JsonResponse({"ok": True})


# ---------- teacher ----------

def _is_demo(user):
    return user.username == DEMO_USER


@teacher_required
@require_http_methods(["GET", "POST"])
def teacher_classes(request):
    if request.method == "POST":
        if _is_demo(request.user):
            return err("The demo account cannot create classes.", 403)
        d = body(request)
        name = str(d.get("name", "")).strip()
        if not name:
            return err("Give the class a name.")
        grade = _grade(d.get("grade"))
        if grade is None:
            return err("Choose which school class this is (Class 1 to 10).")
        c = Classroom.objects.create(name=name[:80], grade=grade, teacher=request.user)
        return JsonResponse({"code": c.code})
    classes = request.user.classrooms.annotate(n=Count("learners")).order_by("-created")
    return JsonResponse({"classes": [{"name": c.name, "code": c.code, "n": c.n, "grade": c.grade, "is_demo": c.is_demo}
                                     for c in classes], "is_demo": _is_demo(request.user), "grades": list(GRADES)})


def _class_for(request, code):
    c = Classroom.objects.filter(code=code, teacher=request.user).first()
    if not c:
        raise Http404
    return c


def _pick_subject(request, grade):
    available = services.subjects_for(grade)
    s = request.GET.get("subject")
    return s if s in available else available[0]


def _class_payload(classroom, subject):
    skills = services.topics_for(subject, classroom.grade)
    learners = list(classroom.learners.order_by("name"))
    rows, counts = [], {s: {} for s in skills}
    for L in learners:
        cells = []
        for s in skills:
            d = L.labels.get(s) or {"label": "unknown", "conf": 0}
            cells.append({"skill": s, "label": d["label"], "text": LABEL_TEXT[d["label"]],
                          "conf": int(round(d["conf"] * 100))})
            counts[s][d["label"]] = counts[s].get(d["label"], 0) + 1
        rows.append({"learner": {"id": L.pk, "name": L.name, "n": L.responses.filter(item__subject=subject).count(),
                                 "grade": L.grade},
                     "cells": cells})
    total = max(len(learners), 1)
    summary = [{"skill": s, "name": topic_name(s),
                "parts": [{"label": lab, "text": LABEL_TEXT[lab], "n": counts[s].get(lab, 0),
                           "pct": round(100 * counts[s].get(lab, 0) / total)}
                          for lab in ("secure", "language", "skill", "both", "unknown")]} for s in skills]
    return {"class": {"name": classroom.name, "code": classroom.code, "grade": classroom.grade,
                      "is_demo": classroom.is_demo},
            "subject": subject, "subjects": _subjects_meta(classroom.grade),
            "skills": [{"key": s, "name": topic_name(s)} for s in skills],
            "rows": rows, "summary": summary, "actions": services.ACTIONS}


@teacher_required
def teacher_class(request, code):
    classroom = _class_for(request, code)
    return JsonResponse(_class_payload(classroom, _pick_subject(request, classroom.grade)))


@teacher_required
@require_http_methods(["GET", "POST"])
def teacher_learner(request, code, pk):
    classroom = _class_for(request, code)
    learner = Learner.objects.filter(pk=pk, classroom=classroom).first()
    if not learner:
        raise Http404
    if request.method == "POST":
        d = body(request)
        skill, kind = d.get("skill"), d.get("kind")
        if not isinstance(skill, str) or skill not in services.TOPIC_ORDER:
            return err("Unknown topic.")
        if kind in ("skill", "language", "both", "hold"):
            Override.objects.update_or_create(learner=learner, skill=skill, defaults={"kind": kind})
        elif kind == "auto":
            Override.objects.filter(learner=learner, skill=skill).delete()
        else:
            return err("Unknown choice.")
        if learner.pending and learner.pending.get("phase") == "practice":
            learner.pending = None     # next question is chosen again with the override applied
            learner.save()
        return JsonResponse({"ok": True})
    subject = _pick_subject(request, learner.grade)
    st = LearnerState.from_dict(learner.state)
    langs = services.langs_of(subject)
    lang_rows = [{"name": C.LANG_NAMES_EN[l], "lam": round(st.lam.get(l, 0.0), 2), "n": st.n_lang.get(l, 0),
                  "bar": max(0, min(100, int(100 + st.lam.get(l, 0.0) * 40)))} for l in C.LANGS]
    history = [{"when": r.created.strftime("%d %b %H:%M"), "subject": subject_name(r.item.subject),
                "skill": topic_name(r.item.topic), "lang": C.LANG_NAMES_EN[r.lang], "correct": r.correct,
                "switched": r.switched, "support": r.support, "phase": r.phase}
               for r in learner.responses.select_related("item").order_by("-created", "-id")[:40]]
    t = services.track(learner, subject)
    return JsonResponse({
        "class": {"name": classroom.name, "code": classroom.code, "grade": classroom.grade},
        "learner": {"id": learner.pk, "name": learner.name, "grade": learner.grade,
                    "answers": learner.responses.count(), "phase": t["phase"]},
        "subject": subject, "subjects": _subjects_meta(learner.grade),
        "rows": services.label_rows(learner, subject), "langs": lang_rows, "history": history,
        "strong": C.LANG_NAMES_EN[st.strong_lang(langs)],
        "kinds": [{"value": "auto", "name": "Automatic"}] + [{"value": k, "name": n} for k, n in Override.KINDS]})


# ---------- feedback and research ----------

@require_http_methods(["POST"])
def feedback(request):
    d = body(request)
    try:
        rating = int(d.get("rating"))
    except (TypeError, ValueError):
        rating = 0
    if not 1 <= rating <= 5:
        return err("Please give a rating from 1 to 5.")
    TeacherFeedback.objects.create(rating=rating, would_change=bool(d.get("would_change")),
                                   comment=str(d.get("comment", ""))[:1000])
    return JsonResponse({"ok": True})


def research(request):
    path = Path(__file__).parent / "results.json"
    results = json.loads(path.read_text(encoding="utf8")) if path.exists() else None
    fb = TeacherFeedback.objects.aggregate(n=Count("id"), rating=Avg("rating"))
    return JsonResponse({"results": results, "feedback": {
        "n": fb["n"], "rating": round(fb["rating"], 2) if fb["rating"] else None,
        "would_change": TeacherFeedback.objects.filter(would_change=True).count()}})


# ---------- the React app ----------

def spa(request, path=""):
    index = Path(settings.BASE_DIR) / "frontend" / "dist" / "index.html"
    if not index.exists():
        return HttpResponse(
            "<h1>LearnBridge API is running</h1><p>The React app has not been built yet. "
            "Run <code>npm run build</code> in the <code>frontend</code> folder, or use "
            "<code>npm run dev</code> for development.</p>", status=200)
    return HttpResponse(index.read_text(encoding="utf8"))
