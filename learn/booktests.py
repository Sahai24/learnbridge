"""API for ebooks, class tests and student reports."""
from django.conf import settings
from django.db import models, transaction
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from engine import books, mathgen
from engine import config as C
from engine.curriculum import topic_name

from . import aiquestions, rag, reports, services, testing
from .dashboards import learner_required
from .models import Attempt, Book, Chapter, Item, Learner, Test
from .views import _class_for, _is_demo, body, err, teacher_required

DEMO_MESSAGE = "The demo account can only look. Create your own teacher account to upload books and set tests."


def _writes_allowed(view):
    """Teacher views that change things: signed in, and not the shared demo account."""
    def wrapped(request, *a, **kw):
        if request.method == "POST" and _is_demo(request.user):
            return err(DEMO_MESSAGE, 403)
        return view(request, *a, **kw)
    wrapped.__name__ = view.__name__
    return teacher_required(wrapped)


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _when(dt):
    return timezone.localtime(dt).strftime("%d %b %Y")


# ---------------------------------------------------------------- books
def _chapter_row(ch):
    pages = f"{ch.page_start} to {ch.page_end}" if ch.page_start else None
    return {"id": ch.pk, "number": ch.number, "title": ch.title, "pages": pages, "topics": ch.topics,
            "words": len(ch.text.split()), "preview": " ".join(ch.text[:600].split())[:240],
            "approved": sum(1 for i in ch.items.all() if i.approved),
            "waiting": sum(1 for i in ch.items.all() if not i.approved)}


def _overview(classroom):
    rows = []
    for b in classroom.books.order_by("-created").prefetch_related("chapters__items"):
        rows.append({"id": b.pk, "title": b.title, "filename": b.filename, "added": _when(b.created),
                     "chapters": [_chapter_row(ch) for ch in b.chapters.all()]})
    n = classroom.learners.count()
    tests = [{"id": t.pk, "title": t.title, "open": t.open, "questions": len(t.blueprint), "created": _when(t.created),
              "done": t.attempts.filter(submitted__isnull=False).values("learner").distinct().count(), "learners": n}
             for t in classroom.tests.all()]
    return {"class": {"name": classroom.name, "code": classroom.code, "grade": classroom.grade, "is_demo": classroom.is_demo},
            "books": rows, "tests": tests, "ai": settings.AI_QUESTIONS, "max_mb": settings.MAX_BOOK_MB,
            "extensions": list(books.EXTENSIONS),
            "topics": [{"key": t, "name": topic_name(t),
                        "in_class": mathgen.grade_range(t)[0] <= classroom.grade <= mathgen.grade_range(t)[1]}
                       for t in mathgen.TOPICS]}


@_writes_allowed
@require_http_methods(["GET", "POST"])
def class_books(request, code):
    classroom = _class_for(request, code)
    if request.method == "GET":
        return JsonResponse(_overview(classroom))
    upload = request.FILES.get("file")
    if not upload:
        return err("Choose a file to upload.")
    if upload.size > settings.MAX_BOOK_MB * 1024 * 1024:
        return err(f"The file is larger than {settings.MAX_BOOK_MB} MB. Upload it in parts.")
    try:
        chapters = books.read_book(upload.name, upload.read())
    except books.BookError as e:
        return err(str(e))
    title = str(request.POST.get("title", "")).strip() or upload.name.rsplit(".", 1)[0]
    with transaction.atomic():
        book = Book.objects.create(classroom=classroom, title=title[:120], filename=upload.name[:200])
        for n, ch in enumerate(chapters, 1):
            text = ch["text"].replace("\x00", "")        # PostgreSQL refuses NUL characters
            chapter_obj = Chapter.objects.create(book=book, number=n, title=ch["title"].replace("\x00", ""), text=text,
                                                 page_start=ch["page_start"], page_end=ch["page_end"],
                                                 topics=books.detect_topics(ch["title"], text))
            rag.build_chunks(chapter_obj)
    return JsonResponse({"ok": True, "id": book.pk, "chapters": len(chapters)})


@_writes_allowed
@require_http_methods(["POST"])
def book_delete(request, code, pk):
    book = Book.objects.filter(pk=pk, classroom=_class_for(request, code)).first()
    if not book:
        raise Http404
    # questions students have already answered stay (their reports need them); the rest go with the book
    Item.objects.filter(source=Item.BOOK, chapter__book=book, response__isnull=True).delete()
    book.delete()
    return JsonResponse({"ok": True})


def _chapter_for(request, code, pk):
    ch = Chapter.objects.filter(pk=pk, book__classroom=_class_for(request, code)).first()
    if not ch:
        raise Http404
    return ch


def _question_row(item):
    return {"key": item.key, "text": item.text_en, "options": item.options_for("en"), "answer": item.answer,
            "topic": topic_name(item.topic), "approved": item.approved,
            "explanation": item.meta.get("explanation", "")}


def _ai_question_detail(item):
    return {
        "key": item.key,
        "class_code": item.classroom.code if item.classroom else (item.chapter.book.classroom.code if item.chapter else ""),
        "class_name": item.classroom.name if item.classroom else (item.chapter.book.classroom.name if item.chapter else ""),
        "topic": topic_name(item.topic),
        "topic_key": item.topic,
        "text": {l: item.text(l) for l in ("en", "hi", "kn") if item.text(l)},
        "options": {l: item.options_for(l) for l in ("en", "hi", "kn") if item.options_for(l)},
        "answer": item.answer,
        "explanation": item.meta.get("explanation", ""),
        "passage_text": item.meta.get("passage_text", []),
        "chapter_title": item.chapter.title if item.chapter else None,
        "approved": item.approved,
        "source_note": item.meta.get("source_note") or ("Sample question written for demo data" if item.meta.get("sample_demo") else ("Written by Gemini" if item.source == Item.BOOK else "")),
    }


@_writes_allowed
@require_http_methods(["GET", "POST"])
def chapter_detail(request, code, pk):
    ch = _chapter_for(request, code, pk)
    if request.method == "POST":
        topics = body(request).get("topics")
        if not isinstance(topics, list) or any(t not in mathgen.TOPICS for t in topics):
            return err("Unknown topic.")
        ch.topics = list(dict.fromkeys(topics))
        ch.save(update_fields=["topics"])
        return JsonResponse({"ok": True})
    samples = []
    for t in ch.topics:
        q = mathgen.generate(t, ch.book.classroom.grade, 4)
        samples.append({"topic": topic_name(t), "text": q["text"]["en"], "options": q["options"]["en"], "answer": q["answer"]})
    return JsonResponse({"chapter": {"id": ch.pk, "title": ch.title}, "samples": samples,
                         "questions": [_question_row(i) for i in ch.items.filter(source=Item.BOOK).order_by("approved", "id")]})


@_writes_allowed
@require_http_methods(["POST"])
def chapter_generate(request, code, pk):
    ch = _chapter_for(request, code, pk)
    d = body(request)
    count = _int(d.get("count"), 5)
    langs = d.get("langs") if isinstance(d.get("langs"), list) else ["en", "hi", "kn"]
    try:
        saved, note = aiquestions.generate(
            target=ch,
            grade=ch.book.classroom.grade,
            count=count,
            langs=langs,
        )
    except aiquestions.AIError as e:
        return err(str(e), 502 if settings.AI_QUESTIONS else 409)
    return JsonResponse({"ok": True, "n": len(saved), "note": note})


@_writes_allowed
@require_http_methods(["POST"])
def class_ai_generate(request, code):
    classroom = _class_for(request, code)
    d = body(request)
    topics = d.get("topics") if isinstance(d.get("topics"), list) else []
    allowed_topics = set(services.topics_for("maths", classroom.grade))
    if topics and any(t not in allowed_topics for t in topics):
        return err("Unknown topic or topic not suitable for this class level.", 400)

    count = _int(d.get("count"), 5)
    difficulty = str(d.get("difficulty", "medium"))
    langs = d.get("langs") if isinstance(d.get("langs"), list) else ["en", "hi", "kn"]

    chapter = None
    if d.get("chapter") is not None and str(d.get("chapter")).strip() != "":
        chapter_id = _int(d.get("chapter"))
        if not chapter_id:
            return err("Chapter not found.", 404)
        chapter = Chapter.objects.filter(pk=chapter_id, book__classroom=classroom).first()
        if not chapter:
            return err("Chapter not found for this class.", 404)

    try:
        saved, note = aiquestions.generate(
            target=chapter or classroom,
            grade=classroom.grade,
            count=count,
            topics=[str(t) for t in topics] if topics else None,
            difficulty=difficulty,
            langs=langs,
            classroom=classroom,
        )
    except aiquestions.AIError as e:
        return err(str(e), 502 if settings.AI_QUESTIONS else 409)
    return JsonResponse({
        "ok": True,
        "n": len(saved),
        "note": note,
        "questions": [_ai_question_detail(i) for i in saved],
    })


@_writes_allowed
@require_http_methods(["POST"])
def question_review(request, code, key):
    classroom = _class_for(request, code)
    item = Item.objects.filter(key=key, source=Item.BOOK).filter(
        models.Q(classroom=classroom) | models.Q(chapter__book__classroom=classroom)
    ).first()
    if not item:
        raise Http404
    action = body(request).get("action")
    if action == "approve":
        item.approved = True
        item.save(update_fields=["approved"])
    elif action == "delete":
        if item.response_set.exists():
            item.approved = False          # keep it for the reports, stop asking it
            item.save(update_fields=["approved"])
        else:
            item.delete()
    else:
        return err("Unknown choice.")
    return JsonResponse({"ok": True})


# ---------------------------------------------------------------- tests (teacher)
@_writes_allowed
@require_http_methods(["POST"])
def class_tests(request, code):
    classroom = _class_for(request, code)
    d = body(request)
    ids = d.get("chapters") if isinstance(d.get("chapters"), list) else []
    topics = d.get("topics") if isinstance(d.get("topics"), list) else []
    chapters = list(Chapter.objects.filter(pk__in=[_int(i) for i in ids], book__classroom=classroom).order_by("book_id", "number"))
    try:
        test = testing.create_test(classroom, str(d.get("title", "")), chapters, [str(t) for t in topics],
                                   _int(d.get("count"), 10), bool(d.get("use_book")), bool(d.get("include_ai")))
    except testing.TestError as e:
        return err(str(e))
    return JsonResponse({"ok": True, "id": test.pk, "questions": len(test.blueprint)})


@_writes_allowed
@require_http_methods(["GET", "POST"])
def teacher_test(request, code, pk):
    classroom = _class_for(request, code)
    test = Test.objects.filter(pk=pk, classroom=classroom).first()
    if not test:
        raise Http404
    if request.method == "POST":
        d = body(request)
        if d.get("delete"):
            testing.delete_test(test)
        else:
            test.open = bool(d.get("open"))
            test.save(update_fields=["open"])
        return JsonResponse({"ok": True})
    return JsonResponse({"class": {"name": classroom.name, "code": classroom.code},
                         "test": {"id": test.pk, "title": test.title, "open": test.open, "questions": len(test.blueprint),
                                  "created": _when(test.created)},
                         **reports.test_results(test)})


@teacher_required
def learner_report(request, code, pk):
    classroom = _class_for(request, code)
    learner = Learner.objects.filter(pk=pk, classroom=classroom).first()
    if not learner:
        raise Http404
    return JsonResponse({"class": {"name": classroom.name, "code": classroom.code, "grade": classroom.grade},
                         **reports.student_report(learner)})


@teacher_required
def teacher_all_tests(request):
    teacher = request.user
    classrooms = list(teacher.classrooms.order_by("grade", "name"))
    classes_data = []
    for c in classrooms:
        ai_approved_count = Item.objects.filter(source=Item.BOOK, approved=True).filter(
            models.Q(classroom=c) | models.Q(chapter__book__classroom=c)
        ).count()
        classes_data.append({
            "name": c.name,
            "code": c.code,
            "grade": c.grade,
            "is_demo": c.is_demo,
            "ai_approved_count": ai_approved_count,
            "chapters": [{"id": ch.pk, "title": ch.title} for b in c.books.all() for ch in b.chapters.all()],
            "topics": [
                {"key": t, "name": topic_name(t)}
                for t in mathgen.TOPICS
                if mathgen.grade_range(t)[0] <= c.grade <= mathgen.grade_range(t)[1]
            ]
        })
    tests_qs = Test.objects.filter(classroom__teacher=teacher, classroom__isnull=False).select_related("classroom").order_by("-created")
    tests_data = []
    for t in tests_qs:
        tests_data.append({
            "id": t.pk,
            "title": t.title,
            "class_name": t.classroom.name,
            "class_code": t.classroom.code,
            "grade": t.classroom.grade,
            "open": t.open,
            "questions": len(t.blueprint),
            "created": _when(t.created),
            "done": t.attempts.filter(submitted__isnull=False).values("learner").distinct().count(),
            "learners": t.classroom.learners.count(),
        })

    unapproved_qs = Item.objects.filter(source=Item.BOOK, approved=False).filter(
        models.Q(classroom__teacher=teacher) | models.Q(chapter__book__classroom__teacher=teacher)
    ).distinct().order_by("-id")
    unapproved_data = [_ai_question_detail(it) for it in unapproved_qs]

    return JsonResponse({
        "classes": classes_data,
        "tests": tests_data,
        "unapproved": unapproved_data,
        "ai_configured": bool(settings.GEMINI_API_KEY),
        "is_demo": _is_demo(teacher),
    })


# ---------------------------------------------------------------- tests (student)
@learner_required
def learner_tests(request, learner):
    rows = []
    if learner.classroom_id:
        for t in learner.classroom.tests.all():
            mine = list(t.attempts.filter(learner=learner))
            done = [a for a in mine if a.submitted]
            waiting = any(not a.submitted for a in mine)
            if not t.open and not done and not waiting:
                continue
            last = done[-1] if done else None
            rows.append({"id": t.pk, "title": t.title, "questions": len(t.blueprint), "open": t.open,
                         "waiting": waiting, "tries": len(done), "is_self": False,
                         "last": {"id": last.pk, "score": last.score, "total": len(last.paper)} if last else None})
    for t in learner.self_tests.all():
        mine = list(t.attempts.filter(learner=learner))
        done = [a for a in mine if a.submitted]
        waiting = any(not a.submitted for a in mine)
        last = done[-1] if done else None
        rows.append({"id": t.pk, "title": t.title, "questions": len(t.blueprint), "open": t.open,
                     "waiting": waiting, "tries": len(done), "is_self": True,
                     "last": {"id": last.pk, "score": last.score, "total": len(last.paper)} if last else None})
    return JsonResponse({"tests": rows})


def _paper_payload(attempt):
    questions = []
    for item in testing.paper_items(attempt):
        questions.append({"key": item.key, "topic": {l: topic_name(item.topic, l) for l in item.langs()},
                          "text": {l: item.text(l) for l in item.langs()},
                          "options": {l: item.options_for(l) for l in item.langs()}})
    return {"attempt": attempt.pk, "test_id": attempt.test_id, "title": attempt.test.title, "questions": questions,
            "langs": [{"code": l, "name": C.LANG_NAMES[l]} for l in C.LANGS]}


@require_http_methods(["POST"])
@learner_required
def learner_self_test_create(request, learner):
    d = body(request)
    topics = d.get("topics") if isinstance(d.get("topics"), list) else []
    count = _int(d.get("count"), 10)
    try:
        test = testing.create_self_test(learner, [str(t) for t in topics], count)
        attempt = testing.start_attempt(test, learner)
    except testing.TestError as e:
        return err(str(e), 400)
    return JsonResponse({"ok": True, "test_id": test.pk, "attempt_id": attempt.pk, **_paper_payload(attempt)})


@require_http_methods(["POST"])
@learner_required
def learner_test_start(request, learner, pk):
    test = None
    if learner.classroom_id:
        test = Test.objects.filter(pk=pk, classroom_id=learner.classroom_id).first()
    if not test:
        test = Test.objects.filter(pk=pk, learner=learner).first()
    if not test:
        raise Http404
    try:
        attempt = testing.start_attempt(test, learner)
    except testing.TestError as e:
        return err(str(e), 409)
    return JsonResponse(_paper_payload(attempt))


def _result_payload(attempt):
    rows, topics = [], {}
    for r in attempt.responses.select_related("item").order_by("id"):
        item = r.item
        options = item.options_for(r.lang)
        rows.append({"text": item.text(r.lang), "lang": r.lang, "correct": r.correct,
                     "chosen": options[r.chosen] if r.chosen is not None else None,
                     "answer": options[item.answer], "explanation": item.meta.get("explanation", "")})
        cell = topics.setdefault(item.topic, [0, 0])
        cell[0] += r.correct
        cell[1] += 1
    return {"title": attempt.test.title, "score": attempt.score, "total": len(rows), "questions": rows,
            "practise": [topic_name(t) for t, (c, n) in topics.items() if c < n]}


@learner_required
def learner_attempt(request, learner, pk):
    attempt = Attempt.objects.filter(pk=pk, learner=learner, submitted__isnull=False).first()
    if not attempt:
        raise Http404
    return JsonResponse(_result_payload(attempt))


@require_http_methods(["POST"])
@learner_required
def learner_attempt_submit(request, learner, pk):
    attempt = Attempt.objects.filter(pk=pk, learner=learner).first()
    if not attempt:
        raise Http404
    answers = body(request).get("answers")
    try:
        attempt = testing.submit_attempt(attempt, answers if isinstance(answers, dict) else {})
    except testing.TestError as e:
        return err(str(e), 409)
    return JsonResponse(_result_payload(attempt))
