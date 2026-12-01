"""JSON API for the React front end (plus a catch-all that serves the built React app)."""
import hmac
import json
import logging
from pathlib import Path
import threading

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db.models import Avg, Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from engine import config as C
from engine.classifier import LABEL_TEXT
from engine.curriculum import GRADES, SUBJECTS, subject_name, topic_name
from engine.model import LearnerState
from engine.ui import GLOSSARY, UI

from . import ratelimit, services
from .models import Classroom, Item, Learner, Override, TeacherFeedback

DEMO_USER = "demo_teacher"
DUMMY_PIN_HASH = make_password("0000")
User = get_user_model()
logger = logging.getLogger(__name__)


def _send_email_async(subject, message, from_email, recipient_list):
    """Send email in a background daemon thread to ensure consistent response timing.
    Runs synchronously if settings.SYNC_AUTH_EMAILS is True (useful for tests).
    Logs errors without including reset links or tokens.
    """
    def _do_send():
        try:
            send_mail(
                subject,
                message,
                from_email,
                recipient_list,
                fail_silently=False,
            )
        except Exception as e:
            logger.warning("Password reset email delivery failed: %s", type(e).__name__)

    if getattr(settings, "SYNC_AUTH_EMAILS", False):
        _do_send()
        return None
    t = threading.Thread(target=_do_send, daemon=True)
    t.start()
    return t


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
    keys = services.subjects_for(grade) if grade else services.enabled_subjects()
    return [{"key": k, "names": SUBJECTS[k]["names"], "kind": SUBJECTS[k]["kind"]} for k in keys]


def dev_login_allowed(request):
    if not getattr(settings, "DEV_LOGIN", False):
        return False
    remote_addr = request.META.get("REMOTE_ADDR")
    if remote_addr not in ("127.0.0.1", "::1", *getattr(settings, "DEV_LOGIN_EXTRA_IPS", ())):
        return False
    if "HTTP_X_FORWARDED_FOR" in request.META or "x-forwarded-for" in getattr(request, "headers", {}):
        return False
    try:
        host = request.get_host()
    except Exception:
        return False
    if host.startswith("["):
        end = host.find("]")
        host_no_port = host[:end + 1] if end != -1 else host
    else:
        host_no_port = host.split(":", 1)[0]
    if host_no_port not in ("localhost", "127.0.0.1", "[::1]", "::1"):
        return False
    return True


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
        "dev_login": dev_login_allowed(request),
        "teacher_signup": bool(settings.TEACHER_CODE),
        "online_tts": getattr(settings, "ONLINE_TTS", True),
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
    pin = str(d.get("pin", "")).strip()
    pin_confirm = str(d.get("pin_confirm", "")).strip()

    if code:
        ip = ratelimit.get_client_ip(request)
        is_locked, retry_after = ratelimit.is_rate_limited("class_code", ip)
        if is_locked:
            return ratelimit.rate_limit_response(retry_after, "Too many wrong class code attempts. Please wait a few minutes.")
        classroom = Classroom.objects.filter(code=code).first()
        if not classroom:
            ratelimit.record_failure("class_code", ip, max_failures=80, lock_duration_sec=900)
            return err("That class code was not found. Ask your teacher, or leave it empty.")
        grade = classroom.grade

        if not (pin.isdigit() and 4 <= len(pin) <= 6):
            return err("PIN must be 4 to 6 digits.")
        if pin != pin_confirm:
            return err("PINs do not match.")

        if classroom.learners.filter(name__iexact=name).exists():
            return err("That name is already taken in this class. If this is you, choose 'I have been here before'. Otherwise, add an initial.")

    if grade is None:
        return err("Choose your class.")
    learner = services.start_learner(name, grade, classroom)
    if code:
        learner.pin_hash = make_password(pin)
        learner.save(update_fields=["pin_hash"])
    request.session.cycle_key()
    request.session["learner_id"] = learner.pk
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def learner_resume(request):
    d = body(request)
    code = str(d.get("code", "")).strip().upper()
    name_raw = str(d.get("name", "")).strip()
    name_lower = name_raw.lower()
    pin = str(d.get("pin", "")).strip()

    GENERIC_ERR = "Wrong class code, student name, or PIN."

    if not code or not name_lower:
        check_password(pin or "0000", DUMMY_PIN_HASH)
        return err(GENERIC_ERR, 400)

    ip = ratelimit.get_client_ip(request)

    # 1. Per-IP rate limit: generous for classroom (40 attempts)
    is_allowed_ip, retry_after_ip = ratelimit.reserve_attempt("pin_ip", ip, max_failures=40, lock_duration_sec=900)
    if not is_allowed_ip:
        return ratelimit.rate_limit_response(retry_after_ip, "Too many PIN attempts. Please wait a few minutes.")

    # 2. Per (class code, lower-cased name) + IP: 5 attempts
    name_key_ip = f"{code}:{name_lower}:{ip}"
    acct_tag = f"pin:{code}:{name_lower}"
    is_allowed_nip, retry_after_nip = ratelimit.reserve_attempt(
        "pin_name_ip", name_key_ip, max_failures=5, lock_duration_sec=900, account=acct_tag
    )
    if not is_allowed_nip:
        ratelimit.release_reservation("pin_ip", ip)
        return ratelimit.rate_limit_response(
            retry_after_nip,
            "Too many wrong PIN attempts for this student. Please wait a few minutes or ask your teacher."
        )

    # 3. Per (class code, lower-cased name) across all IPs: 20 attempts
    name_key = f"{code}:{name_lower}"
    is_allowed_name, retry_after_name = ratelimit.reserve_attempt(
        "pin_name", name_key, max_failures=20, lock_duration_sec=900, account=acct_tag
    )
    if not is_allowed_name:
        ratelimit.release_reservation("pin_name_ip", name_key_ip)
        ratelimit.release_reservation("pin_ip", ip)
        return ratelimit.rate_limit_response(
            retry_after_name,
            "Too many wrong PIN attempts for this student. Please wait a few minutes or ask your teacher."
        )

    classroom = Classroom.objects.filter(code=code).first()
    candidates = list(classroom.learners.filter(name__iexact=name_raw)) if classroom else []

    matched = None
    checked_any = False
    for c in candidates:
        if c.pin_hash:
            checked_any = True
            if check_password(pin, c.pin_hash):
                matched = c
                break

    if not checked_any:
        check_password(pin or "0000", DUMMY_PIN_HASH)

    if not matched:
        return err(GENERIC_ERR, 400)

    # On success: release IP reservation, clear name failures and lockout
    ratelimit.release_reservation("pin_ip", ip)
    ratelimit.clear_failures("pin_name_ip", name_key_ip)
    ratelimit.clear_failures("pin_name", name_key)
    ratelimit.clear_account_lockout(acct_tag)
    ratelimit.clear_account_lockout(f"learner:{matched.pk}")

    request.session.cycle_key()
    request.session["learner_id"] = matched.pk
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def learner_leave(request):
    if "learner_id" in request.session:
        del request.session["learner_id"]
    request.session.cycle_key()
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
    pending = services.next_activity(learner, fresh=request.GET.get("fresh") == "1")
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
    if d.get("key") and d["key"] != item.key:
        return err("This question was replaced by a new one. Reload the page.", 409)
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


def _invalidate_other_sessions(user, keep_session_key=None):
    """End all active sessions for this user except keep_session_key."""
    now = timezone.now()
    for s in Session.objects.filter(expire_date__gte=now):
        if keep_session_key and s.session_key == keep_session_key:
            continue
        try:
            data = s.get_decoded()
        except Exception:
            continue
        if str(data.get("_auth_user_id")) == str(user.pk):
            s.delete()


# ---------- teacher auth ----------

@require_http_methods(["POST"])
def auth_login(request):
    d = body(request)
    username = str(d.get("username", "")).strip()
    password = str(d.get("password", ""))
    remember_me = bool(d.get("remember_me"))
    ip = ratelimit.get_client_ip(request)

    # Rate limit reservation on account+ip and overall ip
    allowed, retry_after = ratelimit.reserve_attempt(
        "login_user_ip",
        f"{username.lower()}:{ip}",
        max_failures=5,
        lock_duration_sec=900,
        account=username.lower(),
    )
    if not allowed:
        return ratelimit.rate_limit_response(retry_after)

    allowed, retry_after = ratelimit.reserve_attempt(
        "login_ip",
        ip,
        max_failures=20,
        lock_duration_sec=900,
    )
    if not allowed:
        return ratelimit.rate_limit_response(retry_after)

    user = authenticate(request, username=username, password=password)
    if not user or not user.is_active:
        return err("Wrong username or password.", 401)

    # Success: clear failure count on account:ip and release reserved attempt on ip
    ratelimit.clear_failures("login_user_ip", f"{username.lower()}:{ip}")
    ratelimit.release_reservation("login_ip", ip)

    # Session duration: 14 days if remember_me, 8 hours otherwise
    if remember_me:
        request.session.set_expiry(1209600)  # 14 days
    else:
        request.session.set_expiry(28800)    # 8 hours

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
    ip = ratelimit.get_client_ip(request)

    # Rate limit teacher code attempts
    is_locked, retry_after = ratelimit.is_rate_limited("teacher_code", ip)
    if is_locked:
        return ratelimit.rate_limit_response(retry_after)

    code = str(d.get("code", "")).strip()
    if not hmac.compare_digest(code.encode("utf-8"), settings.TEACHER_CODE.encode("utf-8")):
        ratelimit.record_failure("teacher_code", ip, max_failures=5, lock_duration_sec=900)
        return err("Wrong teacher code.", 403)

    username = str(d.get("username", "")).strip()
    email = str(d.get("email", "")).strip()
    password = str(d.get("password", ""))

    if not username or username in (DEMO_USER, "dev_teacher", "dev_admin") or User.objects.filter(username__iexact=username).exists():
        return err("That username is not available.")

    # Email required and validated at self sign-up, unique case-insensitively
    if not email:
        return err("Email is required.")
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

    user = User.objects.create_user(username=username, email=email, password=password)
    request.session.set_expiry(28800)
    login(request, user)
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def auth_forgot(request):
    d = body(request)
    login_val = str(d.get("login", "")).strip()
    ip = ratelimit.get_client_ip(request)

    is_locked, retry_after = ratelimit.is_rate_limited("forgot", ip)
    if is_locked:
        return ratelimit.rate_limit_response(retry_after)

    ratelimit.record_failure("forgot", ip, max_failures=5, lock_duration_sec=900)

    user = None
    if login_val:
        user = User.objects.filter(is_active=True).filter(
            Q(username__iexact=login_val) | Q(email__iexact=login_val)
        ).first()

    # Never to demo or dev accounts; only active accounts with an email and usable password
    is_eligible = (
        user is not None
        and user.is_active
        and bool(user.email)
        and user.has_usable_password()
        and user.username not in (DEMO_USER, "dev_teacher", "dev_admin")
    )

    if is_eligible:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_link = f"{settings.SITE_URL}/teacher/reset#{uid}.{token}"

        if getattr(settings, "EMAIL_HOST", "") or settings.DEBUG:
            subject = "LearnBridge Password Reset"
            message = (
                f"Hello {user.username},\n\n"
                f"We received a request to reset your LearnBridge password.\n\n"
                f"Click the link below (or copy and paste it into your browser) to choose a new password:\n"
                f"{reset_link}\n\n"
                f"This link expires in 1 hour and can only be used once.\n\n"
                f"If you did not make this request, you can safely ignore this email.\n"
            )
            _send_email_async(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
            )
    else:
        # Dummy token computation for consistent timing
        default_token_generator.make_token(User(password="dummy-timing-hash"))

    email_configured = bool(getattr(settings, "EMAIL_HOST", "") or settings.DEBUG)
    return JsonResponse({
        "ok": True,
        "email_configured": email_configured,
    })


@require_http_methods(["POST"])
def auth_reset(request):
    d = body(request)
    uidb64 = str(d.get("uid", "")).strip()
    token = str(d.get("token", "")).strip()
    password = str(d.get("password", ""))
    ip = ratelimit.get_client_ip(request)

    is_locked, retry_after = ratelimit.is_rate_limited("reset", ip)
    if is_locked:
        return ratelimit.rate_limit_response(retry_after)

    if not uidb64 or not token:
        ratelimit.record_failure("reset", ip, max_failures=5, lock_duration_sec=900)
        return err("This reset link is invalid or has expired.", 400)

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.filter(pk=uid, is_active=True).first()
    except (TypeError, ValueError, OverflowError):
        user = None

    if not user or not default_token_generator.check_token(user, token):
        ratelimit.record_failure("reset", ip, max_failures=5, lock_duration_sec=900)
        return err("This reset link is invalid or has expired.", 400)

    try:
        validate_password(password, user=user)
    except ValidationError as e:
        return err(" ".join(e.messages))

    user.set_password(password)
    user.save()

    # Invalidate all other sessions for this user
    _invalidate_other_sessions(user)

    # A successful reset clears that account's lock
    ratelimit.clear_account_lockout(user.username)

    return JsonResponse({"ok": True})


@teacher_required
@require_http_methods(["GET", "POST"])
def auth_account(request):
    is_demo_or_dev = request.user.username in (DEMO_USER, "dev_teacher", "dev_admin")

    if request.method == "GET":
        return JsonResponse({
            "username": request.user.username,
            "email": request.user.email or "",
            "is_admin": request.user.is_superuser,
            "is_demo": is_demo_or_dev,
            "read_only": is_demo_or_dev,
        })

    if is_demo_or_dev:
        return err("Demo and development accounts cannot be modified.", 403)

    d = body(request)
    current_password = str(d.get("current_password", ""))
    new_email = d.get("email")
    new_password = d.get("password")
    ip = ratelimit.get_client_ip(request)

    is_locked, retry_after = ratelimit.is_rate_limited(
        "change_password", f"{request.user.username.lower()}:{ip}"
    )
    if is_locked:
        return ratelimit.rate_limit_response(retry_after)

    if not request.user.check_password(current_password):
        ratelimit.record_failure(
            "change_password",
            f"{request.user.username.lower()}:{ip}",
            max_failures=5,
            lock_duration_sec=900,
            account=request.user.username.lower(),
        )
        return err("Current password is incorrect.", 400)

    ratelimit.clear_failures("change_password", f"{request.user.username.lower()}:{ip}")

    # Email update
    if new_email is not None:
        new_email = str(new_email).strip()
        if new_email != request.user.email:
            if new_email:
                try:
                    validate_email(new_email)
                except ValidationError:
                    return err("Enter a valid email address.")
                if User.objects.filter(email__iexact=new_email).exclude(pk=request.user.pk).exists():
                    return err("A user with that email already exists.")
            request.user.email = new_email

    # Password update
    if new_password:
        new_password = str(new_password)
        try:
            validate_password(new_password, user=request.user)
        except ValidationError as e:
            return err(" ".join(e.messages))
        request.user.set_password(new_password)

    request.user.save()

    # Keep this session signed in, invalidate others
    update_session_auth_hash(request, request.user)
    _invalidate_other_sessions(request.user, keep_session_key=request.session.session_key)

    return JsonResponse({
        "ok": True,
        "username": request.user.username,
        "email": request.user.email or "",
    })


@require_http_methods(["GET"])
def auth_dev_accounts(request):
    if not dev_login_allowed(request):
        raise Http404

    admins = list(
        User.objects.filter(is_active=True, is_superuser=True)
        .order_by("username")
        .values("id", "username")
    )

    teachers_qs = (
        User.objects.filter(is_active=True, is_superuser=False)
        .prefetch_related("classrooms")
        .order_by("username")
    )
    teachers = [
        {
            "id": u.id,
            "username": u.username,
            "is_demo": u.username == DEMO_USER,
            "classes": [
                {"name": c.name, "code": c.code, "grade": c.grade}
                for c in u.classrooms.all()
            ],
        }
        for u in teachers_qs
    ]

    learners_qs = (
        Learner.objects.select_related("classroom")
        .annotate(answers_count=Count("responses"))
        .order_by("-created", "-id")
    )
    q = request.GET.get("q", "").strip()
    if q:
        learners_qs = learners_qs.filter(
            Q(name__icontains=q) | Q(classroom__code__icontains=q)
        )

    learners_total = learners_qs.count()
    learners = [
        {
            "id": l.id,
            "name": l.name,
            "grade": l.grade,
            "class_name": l.classroom.name if l.classroom else None,
            "code": l.classroom.code if l.classroom else None,
            "answers": l.answers_count,
        }
        for l in learners_qs[:100]
    ]

    return JsonResponse({
        "admins": admins,
        "teachers": teachers,
        "learners": learners,
        "learners_total": learners_total,
    })


@require_http_methods(["POST"])
def auth_dev(request):
    if not dev_login_allowed(request):
        raise Http404
    d = body(request)
    role = d.get("role")
    if role not in ("teacher", "admin", "student"):
        return err("Unknown role.", 400)

    has_id = "id" in d and d["id"] is not None
    if has_id:
        target_id = d["id"]
        if isinstance(target_id, bool) or not isinstance(target_id, int):
            return err("Invalid id.", 400)

        if role == "admin":
            user = User.objects.filter(id=target_id, is_active=True, is_superuser=True).first()
            if not user:
                raise Http404
            login(request, user)
            return JsonResponse({"ok": True})

        elif role == "teacher":
            user = User.objects.filter(id=target_id, is_active=True, is_superuser=False).first()
            if not user:
                raise Http404
            login(request, user)
            return JsonResponse({"ok": True})

        elif role == "student":
            learner = Learner.objects.filter(id=target_id).first()
            if not learner:
                raise Http404
            request.session["learner_id"] = learner.pk
            return JsonResponse({"ok": True})

    if role == "teacher":
        user = User.objects.filter(username="dev_teacher").first()
        if user:
            if user.has_usable_password():
                return err("Cannot take over account with a usable password.", 409)
        else:
            user = User(username="dev_teacher")
            user.set_unusable_password()
            user.save()
        if not user.classrooms.exists():
            Classroom.objects.create(teacher=user, name="Dev class", grade=4)
        login(request, user)
        return JsonResponse({"ok": True})

    elif role == "admin":
        user = User.objects.filter(username="dev_admin").first()
        if user:
            if user.has_usable_password():
                return err("Cannot take over account with a usable password.", 409)
            if not user.is_superuser or not user.is_staff:
                user.is_superuser = True
                user.is_staff = True
                user.save()
        else:
            user = User(username="dev_admin", is_superuser=True, is_staff=True)
            user.set_unusable_password()
            user.save()
        login(request, user)
        return JsonResponse({"ok": True})

    elif role == "student":
        teacher = User.objects.filter(username="dev_teacher").first()
        if teacher:
            if teacher.has_usable_password():
                return err("Cannot take over account with a usable password.", 409)
        else:
            teacher = User(username="dev_teacher")
            teacher.set_unusable_password()
            teacher.save()

        # The default dev student is a sandbox student with real history
        learner = Learner.objects.filter(classroom__teacher=teacher, responses__isnull=False).distinct().order_by("id").first()
        if not learner:
            dev_class = Classroom.objects.filter(teacher=teacher, name="Dev class").first()
            if not dev_class:
                dev_class = Classroom.objects.create(teacher=teacher, name="Dev class", grade=4)
            elif dev_class.grade != 4:
                dev_class.grade = 4
                dev_class.save()

            learner = Learner.objects.filter(classroom=dev_class, name="Dev student").first()
            if not learner:
                learner = services.start_learner("Dev student", classroom=dev_class)
        request.session["learner_id"] = learner.pk
        return JsonResponse({"ok": True})


# ---------- teacher ----------

def _is_demo(user):
    return user.username == DEMO_USER


def health_check(request):
    """Health check endpoint for Docker, Render, and monitoring.
    Requires no auth or cookies, verifies database connectivity,
    and returns 200 'OK' or 503 'Service Unavailable' with no leaked internal details.
    """
    from django.db import connection
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return HttpResponse("OK", content_type="text/plain; charset=utf-8", status=200)
    except Exception:
        return HttpResponse("Service Unavailable", content_type="text/plain; charset=utf-8", status=503)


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
                    "answers": learner.responses.count(), "phase": t["phase"],
                    "has_pin": bool(learner.pin_hash)},
        "subject": subject, "subjects": _subjects_meta(learner.grade),
        "rows": services.label_rows(learner, subject), "langs": lang_rows, "history": history,
        "strong": C.LANG_NAMES_EN[st.strong_lang(langs)],
        "kinds": [{"value": "auto", "name": "Automatic"}] + [{"value": k, "name": n} for k, n in Override.KINDS]})


@teacher_required
def teacher_learner_export(request, code, pk):
    classroom = _class_for(request, code)
    learner = Learner.objects.filter(pk=pk, classroom=classroom).first()
    if not learner:
        raise Http404
    from .dashboards import serialize_learner_export
    data = serialize_learner_export(learner)
    safe_name = "".join(c for c in learner.name if c.isalnum() or c in ("-", "_")).strip() or "student"
    resp = JsonResponse(data, json_dumps_params={"indent": 2, "ensure_ascii": False})
    resp["Content-Disposition"] = f'attachment; filename="learner_{learner.pk}_{safe_name}.json"'
    return resp


@require_http_methods(["POST"])
@teacher_required
def teacher_learner_delete(request, code, pk):
    classroom = _class_for(request, code)
    learner = Learner.objects.filter(pk=pk, classroom=classroom).first()
    if not learner:
        raise Http404
    if _is_demo(request.user):
        return err("Demo account cannot delete students.", 403)
    d = body(request)
    confirm_name = str(d.get("confirm_name", "")).strip()
    if confirm_name.lower() != learner.name.strip().lower():
        return err(f"Type the student's name ({learner.name}) to confirm deletion.", 400)
    learner.delete()
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
@teacher_required
def teacher_learner_pin(request, code, pk):
    classroom = _class_for(request, code)
    learner = Learner.objects.filter(pk=pk, classroom=classroom).first()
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
    c_code = classroom.code.upper()
    l_name = learner.name.strip().lower()
    ratelimit.clear_account_lockout(f"pin:{c_code}:{l_name}")
    ratelimit.clear_failures("pin_name", f"{c_code}:{l_name}")
    ratelimit.clear_account_lockout(f"learner:{learner.pk}")
    ratelimit.clear_failures("pin_learner", str(learner.pk))
    return JsonResponse({"ok": True})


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

def manifest(request):
    """Serve manifest.webmanifest with application/manifest+json MIME type."""
    p = Path(settings.BASE_DIR) / "frontend" / "dist" / "manifest.webmanifest"
    if not p.exists():
        p = Path(settings.BASE_DIR) / "frontend" / "public" / "manifest.webmanifest"
    if p.exists():
        resp = HttpResponse(p.read_bytes(), content_type="application/manifest+json")
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp
    raise Http404


def spa(request, path=""):
    index = Path(settings.BASE_DIR) / "frontend" / "dist" / "index.html"
    if not index.exists():
        return HttpResponse(
            "<h1>LearnBridge API is running</h1><p>The React app has not been built yet. "
            "Run <code>npm run build</code> in the <code>frontend</code> folder, or use "
            "<code>npm run dev</code> for development.</p>", status=200)
    return HttpResponse(index.read_text(encoding="utf8"))
