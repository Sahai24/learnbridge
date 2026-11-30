"""The report a teacher reads: where one student stands, what needs work and how to improve it.

Everything comes from the student's own answers and the rules in engine/advice.py.
"""
from collections import Counter

from django.utils import timezone

from engine import advice
from engine import config as C
from engine.curriculum import topic_name

from . import services
from .models import Chapter, Item, Response

MIN_ANSWERS = 3
STATUS = {"needs": "Needs work", "developing": "Getting there", "more": "Too few answers to judge", "secure": "Doing well"}
ORDER = {"needs": 0, "developing": 1, "more": 2, "secure": 3}


def _pct(correct, n):
    return round(100 * correct / n) if n else None


def _status(responses):
    if len(responses) < MIN_ANSWERS:
        return "more"
    recent = responses[-10:]
    acc = _pct(sum(r.correct for r in recent), len(recent))
    return "secure" if acc >= 80 else "developing" if acc >= 50 else "needs"


def _chapter_ref(ch):
    pages = None
    if ch.page_start:
        pages = f"page {ch.page_start}" if ch.page_start == ch.page_end else f"pages {ch.page_start} to {ch.page_end}"
    return {"id": ch.pk, "book": ch.book.title, "chapter": ch.title, "pages": pages}


def _example(r):
    item = r.item
    options = item.options_for(r.lang) or item.options_for("en")
    why = (item.meta.get("why") or [])
    return {"question": item.text(r.lang) or item.text_en,
            "chosen": options[r.chosen] if r.chosen is not None else "left blank",
            "right": options[item.answer],
            "why": why[r.chosen] if r.chosen is not None and r.chosen < len(why) else None}


def _reading_trouble(languages, weak):
    """True only if the answers really compare: enough in the weak language and in another, with a clear gap."""
    enough = {code: acc for code, (n, acc) in languages.items() if n >= MIN_ANSWERS}
    others = [acc for code, acc in enough.items() if code != weak]
    return weak in enough and bool(others) and max(others) - enough[weak] >= 20


def _topic_row(topic, responses, label, chapters, languages):
    recent = responses[-10:]
    wrong = [r for r in responses if not r.correct]
    codes = Counter()
    for r in wrong[-15:]:
        by_choice = r.item.meta.get("mistakes") or []
        if r.chosen is not None and r.chosen < len(by_choice) and by_choice[r.chosen]:
            codes[by_choice[r.chosen]] += 1
    # a real pattern is worth more than a general slip, so slips go last
    ranked = sorted(codes.items(), key=lambda kv: (kv[0] == "calc", -kv[1]))[:3]
    mistakes = [{**advice.mistake(code), "times": n} for code, n in ranked]
    from_book = {r.item.chapter_id for r in wrong if r.item.chapter_id}
    refs = [_chapter_ref(ch) for ch in chapters if topic in ch.topics or ch.pk in from_book]
    status = _status(responses)

    lang_note = None
    if label and label["label"] in ("language", "both") and _reading_trouble(languages, label["weak_lang"]):
        name = C.LANG_NAMES_EN[label["weak_lang"]]
        lang_note = (f"Part of the difficulty looks like reading in {name}. Teach the key words of this topic in {name}, "
                     "let the student explain the question in their stronger language, then retry in "
                     f"{name} without help.")
    blanks = sum(1 for r in recent if r.chosen is None)
    return {"topic": topic, "name": topic_name(topic), "status": status, "status_text": STATUS[status],
            "answers": len(responses), "correct": sum(r.correct for r in responses),
            "accuracy": _pct(sum(r.correct for r in recent), len(recent)), "blanks": blanks,
            "mistakes": mistakes, "plan": advice.plan(topic), "language": lang_note,
            "chapters": refs[:4], "examples": [_example(r) for r in reversed(wrong[-2:])]}


def student_report(learner):
    responses = list(learner.responses.filter(item__subject="maths").select_related("item").order_by("created", "id"))
    chapters = []
    if learner.classroom_id:
        chapters = list(Chapter.objects.filter(book__classroom_id=learner.classroom_id).select_related("book")
                        .defer("text").order_by("book_id", "number"))
    by_topic = {}
    for r in responses:
        by_topic.setdefault(r.item.topic, []).append(r)
    st = services.get_state(learner)
    labels = services._labels_for(learner, "maths", st)
    languages = {}
    for code in C.LANGS:
        rs = [r for r in responses if r.lang == code]
        if rs:
            languages[code] = (len(rs), _pct(sum(r.correct for r in rs), len(rs)))
    rows = [_topic_row(t, rs, labels.get(t), chapters, languages) for t, rs in by_topic.items()]
    rows.sort(key=lambda r: (ORDER[r["status"]], r["accuracy"] if r["accuracy"] is not None else 101, r["name"]))

    focus = [r for r in rows if r["status"] in ("needs", "developing")]
    strong = [r["name"] for r in rows if r["status"] == "secure"]
    untested = [topic_name(t) for t in services.topics_for("maths", learner.grade) if t not in by_topic]
    n, right = len(responses), sum(r.correct for r in responses)

    if not n:
        summary = f"{learner.name} has not answered any questions yet, so there is nothing to report."
    elif focus:
        names = ", ".join(r["name"].lower() for r in focus[:3])
        summary = f"{learner.name} should work first on {names}."
        if strong:
            summary += f" Strong topics: {', '.join(s.lower() for s in strong[:4])}."
    elif strong:
        summary = f"{learner.name} is doing well in {', '.join(s.lower() for s in strong[:4])}. Try harder questions and new topics."
    else:
        summary = f"There are not yet enough answers in any topic to judge. Ask {learner.name} to take a test."

    tests = []
    for a in learner.attempts.filter(submitted__isnull=False).select_related("test").order_by("submitted"):
        answered = list(a.responses.select_related("item"))
        topics = {}
        for r in answered:
            cell = topics.setdefault(r.item.topic, [0, 0])
            cell[0] += r.correct
            cell[1] += 1
        tests.append({"id": a.pk, "title": a.test.title, "when": timezone.localtime(a.submitted).strftime("%d %b %Y"),
                      "score": a.score, "total": len(answered), "percent": _pct(a.score, len(answered)),
                      "topics": [{"name": topic_name(t), "correct": c, "total": k} for t, (c, k) in topics.items()]})

    langs = [{"name": C.LANG_NAMES_EN[code], "answers": k, "accuracy": acc} for code, (k, acc) in languages.items()]

    return {"learner": {"id": learner.pk, "name": learner.name, "grade": learner.grade},
            "answers": n, "accuracy": _pct(right, n), "summary": summary, "topics": rows,
            "strong": strong, "untested": untested, "tests": tests, "languages": langs,
            "ai_questions": any(r.item.source == Item.BOOK for r in responses)}


def test_results(test):
    """How the whole class did on one test (each student's most recent paper)."""
    latest, tries = {}, Counter()
    for a in test.attempts.filter(submitted__isnull=False).select_related("learner").order_by("submitted", "id"):
        latest[a.learner_id] = a
        tries[a.learner_id] += 1
    answers = {}
    ids = [a.pk for a in latest.values()]
    for attempt_id, topic, ok in Response.objects.filter(attempt_id__in=ids).values_list("attempt_id", "item__topic", "correct"):
        answers.setdefault(attempt_id, []).append((topic, ok))
    topic_keys = list(dict.fromkeys(t for rows in answers.values() for t, _ in rows))
    totals = {t: [0, 0] for t in topic_keys}
    students = []
    for a in latest.values():
        rows = answers.get(a.pk, [])
        cells = {}
        for t, ok in rows:
            cell = cells.setdefault(t, [0, 0])
            cell[0] += ok
            cell[1] += 1
            totals[t][0] += ok
            totals[t][1] += 1
        students.append({"id": a.learner_id, "name": a.learner.name, "score": a.score, "total": len(rows),
                         "percent": _pct(a.score, len(rows)), "tries": tries[a.learner_id],
                         "topics": {t: _pct(c, n) for t, (c, n) in cells.items()}})
    students.sort(key=lambda s: (s["percent"] or 0, s["name"]))
    missing = [{"id": L.pk, "name": L.name} for L in test.classroom.learners.order_by("name") if L.pk not in latest] if test.classroom else []
    percents = [s["percent"] for s in students if s["percent"] is not None]
    return {"students": students, "missing": missing,
            "average": round(sum(percents) / len(percents)) if percents else None,
            "topics": [{"key": t, "name": topic_name(t), "percent": _pct(*totals[t])} for t in topic_keys]}
