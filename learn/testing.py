"""Class tests: one blueprint for everyone, fresh questions for each student."""
import random

from django.db import transaction
from django.utils import timezone

from engine import mathgen
from engine.model import update

from . import services
from .models import Attempt, Item, Learner, Response, Test
from engine.curriculum import topic_name

MIN_QUESTIONS, MAX_QUESTIONS = 3, 30
LEVEL_CYCLE = [3, 5, 7, 2, 6, 4, 8, 1]      # a spread of easy to hard within each topic


class TestError(ValueError):
    pass


def book_pool(chapter_ids):
    return Item.objects.filter(source=Item.BOOK, approved=True, chapter_id__in=chapter_ids)


def create_test(classroom, title, chapters=(), topics=(), count=10, use_book=False):
    """chapters are Chapter rows of this class; topics are extra skill keys chosen by hand."""
    title = title.strip()[:120]
    if not title:
        raise TestError("Give the test a name.")
    if not MIN_QUESTIONS <= count <= MAX_QUESTIONS:
        raise TestError(f"Choose between {MIN_QUESTIONS} and {MAX_QUESTIONS} questions.")
    pairs = {}                                       # topic -> chapter it came from (or None)
    for ch in chapters:
        for t in ch.topics:
            if t in mathgen.TOPICS:
                pairs.setdefault(t, ch.pk)
    for t in topics:
        if t not in mathgen.TOPICS:
            raise TestError("Unknown topic.")
        pairs.setdefault(t, None)
    book_ids = [ch.pk for ch in chapters] if use_book else []
    pool = book_pool(book_ids).count()
    if not pairs and not pool:
        raise TestError("Nothing to ask yet. Tick at least one topic, or approve some questions from the book.")
    n_book = min(pool, count if not pairs else count // 2)
    n_new = count - n_book if pairs else 0
    keys = list(pairs)
    slots = [{"topic": keys[i % len(keys)], "level": LEVEL_CYCLE[(i // len(keys)) % len(LEVEL_CYCLE)],
              "chapter": pairs[keys[i % len(keys)]]} for i in range(n_new)]
    slots.sort(key=lambda s: s["level"])             # easier questions first
    slots += [{"book": True}] * n_book
    return Test.objects.create(classroom=classroom, title=title, blueprint=slots, book_questions=book_ids)


def create_self_test(learner, topics, count=10):
    """A self-test for one learner on chosen topics of their class level."""
    if count not in (5, 10, 15) and not (MIN_QUESTIONS <= count <= MAX_QUESTIONS):
        raise TestError(f"Choose between {MIN_QUESTIONS} and {MAX_QUESTIONS} questions.")
    allowed = set(services.topics_for("maths", learner.grade))
    if not topics or any(t not in allowed for t in topics):
        raise TestError("Choose topics suitable for your class level.")
    chosen = list(dict.fromkeys(topics))

    names = [topic_name(t) for t in chosen[:3]]
    title = f"Self-test: {', '.join(names)}"
    if len(chosen) > 3:
        title += f" (+{len(chosen) - 3} more)"
    title = title[:120]

    slots = [{"topic": chosen[i % len(chosen)],
              "level": LEVEL_CYCLE[(i // len(chosen)) % len(LEVEL_CYCLE)],
              "chapter": None} for i in range(count)]
    slots.sort(key=lambda s: s["level"])

    # Resume an existing unfinished self-test if topics match, or clean up never-answered leftovers
    for leftover in list(Test.objects.filter(learner=learner)):
        if not leftover.attempts.filter(submitted__isnull=False).exists():
            old_topics = [s.get("topic") for s in leftover.blueprint]
            if old_topics == [s["topic"] for s in slots]:
                return leftover
            delete_test(leftover)

    return Test.objects.create(classroom=None, learner=learner, title=title, blueprint=slots, book_questions=[])


@transaction.atomic
def start_attempt(test, learner, rng=None):
    """The learner's unfinished paper if there is one, otherwise a new paper with new questions."""
    waiting = test.attempts.filter(learner=learner, submitted__isnull=True).first()
    if waiting:
        return waiting
    if not test.open:
        raise TestError("This test is closed.")
    rng = rng or random.SystemRandom()
    seen = services.seen_texts(learner)
    chapters = set(test.classroom.books.values_list("chapters__id", flat=True)) if test.classroom else set()
    pool = list(book_pool(test.book_questions)) if test.classroom else []
    rng.shuffle(pool)
    pool.sort(key=lambda it: it.text_en in seen)     # questions this learner has not had come first
    paper = []
    grade = test.classroom.grade if test.classroom else learner.grade
    for slot in test.blueprint:
        if slot.get("book"):
            if pool:
                paper.append(pool.pop(0).key)
            continue
        item = services.make_item(slot["topic"], grade, slot["level"], avoid=seen)
        if slot.get("chapter") and slot.get("chapter") in chapters:
            item.chapter_id = slot["chapter"]
            item.save(update_fields=["chapter"])
        seen.add(item.text_en)
        paper.append(item.key)
    if not paper:
        raise TestError("This test has no questions left. Ask your teacher." if test.classroom else "Could not generate questions.")
    return Attempt.objects.create(test=test, learner=learner, paper=paper)


def paper_items(attempt):
    found = {it.key: it for it in Item.objects.filter(key__in=attempt.paper)}
    return [found[k] for k in attempt.paper if k in found]


@transaction.atomic
def submit_attempt(attempt, answers):
    """answers maps question key -> {"choice": int or None, "lang": code}. Blank answers count as wrong."""
    attempt = Attempt.objects.select_for_update().get(pk=attempt.pk)
    if attempt.submitted:
        raise TestError("This test was already handed in.")
    learner = attempt.learner
    st = services.get_state(learner)
    score = 0
    # a test read in one language only cannot tell a language problem from a maths problem
    compares = len({a.get("lang") for a in answers.values() if isinstance(a, dict) and a.get("choice") is not None}) > 1
    for item in paper_items(attempt):
        given = answers.get(item.key) if isinstance(answers.get(item.key), dict) else {}
        lang = given.get("lang") if given.get("lang") in item.langs() else item.langs()[0]
        choice = given.get("choice")
        if not isinstance(choice, int) or not 0 <= choice < len(item.options_for(lang)):
            choice = None
        correct = choice == item.answer
        score += correct
        if choice is not None:                       # a blank says nothing about skill or language
            update(st, item.topic, lang, services.eff_b(item, learner.grade), int(correct), use_lang=compares)
        Response.objects.create(learner=learner, item=item, lang=lang, chosen=choice, correct=correct,
                                phase="test", attempt=attempt)
    learner.state = st.to_dict()
    topics = services.topics_for("maths", learner.grade)
    if any(st.n_skill.get(t) for t in topics):
        learner.labels.update(services._labels_for(learner, "maths", st))
    learner.save()
    attempt.score, attempt.submitted = score, timezone.now()
    attempt.save(update_fields=["score", "submitted"])
    return attempt


def delete_test(test):
    """Remove a test. Answers already given stay in each student's record."""
    unanswered = [k for a in test.attempts.filter(submitted__isnull=True) for k in a.paper]
    test.delete()
    for key in unanswered:
        services.discard_unused(key)
