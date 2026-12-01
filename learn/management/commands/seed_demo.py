import os
import random
from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from engine import books
from engine import config as C
from engine.curriculum import topic_name
from engine.simulator import make_learner, p_correct
from learn import rag, services, testing
from learn.models import Attempt, Book, Chapter, Classroom, Item, Learner, Override, Response, Test

NAMES_4 = ["Aarav", "Ananya", "Diya", "Ishaan", "Kavya", "Rohan", "Meera", "Arjun", "Sneha", "Vihaan",
           "Lakshmi", "Pranav", "Divya", "Karthik", "Riya", "Manoj"]
NAMES_7 = ["Aditi", "Bharat", "Chitra", "Deepak", "Esha", "Farhan", "Geeta", "Harsh"]

# (code, name, grade, learners, subjects some of them also study)
CLASSES = [
    ("DEMO01", "Demo class 4A (simulated learners)", 4, NAMES_4, ["science", "social", "kannada"]),
    ("DEMO07", "Demo class 7B (simulated learners)", 7, NAMES_7, ["science", "social", "hindi"]),
]

NAMES_4_SANDBOX = [
    "Aarav S.", "Ananya P.", "Diya M.", "Ishaan B.", "Kavya R.", "Rohan G.",
    "Meera N.", "Arjun K.", "Sneha T.", "Vihaan J.", "Lakshmi D.", "Pranav S.",
    "Divya C.", "Karthik V.", "Riya A.", "Manoj B.", "Nisha K.", "Aditya P.",
    "Tanvi R.", "Sanjay M.", "Pooja V.", "Nikhil T.", "Deepa H.", "Harish L."
]
NAMES_6_SANDBOX = [
    "Aditi S.", "Bharat K.", "Chitra L.", "Deepak R.", "Esha M.", "Farhan Q.",
    "Geeta P.", "Harsh V.", "Priya N.", "Rahul D.", "Sai C.", "Aniket G.",
    "Bhavna J.", "Chetan T.", "Devi S.", "Gaurav B.", "Hemant K.", "Indira P.",
    "Jaya M.", "Kiran V.", "Lalit N.", "Madhav R."
]
NAMES_7_SANDBOX = [
    "Siddharth M.", "Neha K.", "Varun S.", "Swati P.", "Akash R.", "Bhumika T.",
    "Chirag D.", "Divyansh G.", "Ekta J.", "Faisal N.", "Gayatri B.", "Hitesh C.",
    "Ishita V.", "Jatin L.", "Komal H.", "Lavanya S.", "Manish K.", "Namrata P.",
    "Omkar R.", "Pallavi M."
]

SANDBOX_CLASSES = [
    ("SAND04", "Class 4A (Sample data)", 4, NAMES_4_SANDBOX, ["science", "kannada"]),
    ("SAND06", "Class 6B (Sample data)", 6, NAMES_6_SANDBOX, ["science", "social"]),
    ("SAND07", "Class 7A (Sample data)", 7, NAMES_7_SANDBOX, ["science", "hindi"]),
]


def make_schedule(rng, now, num_sessions):
    """Generate session start datetimes spread over the last 42 days (6 weeks), mostly weekdays, in school or evening hours."""
    recent_candidates = [d for d in range(1, 6) if (now - timedelta(days=d)).isoweekday() <= 5]
    older_candidates = [d for d in range(6, 42) if (now - timedelta(days=d)).isoweekday() <= 5]

    picked_days = set()
    if recent_candidates:
        sample_n = min(len(recent_candidates), max(1, num_sessions // 3))
        picked_days.update(rng.sample(recent_candidates, sample_n))
    needed = num_sessions - len(picked_days)
    if needed > 0 and older_candidates:
        sample_n = min(len(older_candidates), needed)
        picked_days.update(rng.sample(older_candidates, sample_n))

    sorted_days = sorted(list(picked_days), reverse=True)
    out = []
    for d in sorted_days:
        day_date = (now - timedelta(days=d)).date()
        if rng.random() < 0.65:
            hour = rng.randint(9, 14)
            minute = rng.randint(0, 59)
        else:
            hour = rng.randint(17, 20)
            minute = rng.randint(0, 59)
        dt = timezone.make_aware(datetime.combine(day_date, time(hour, minute)))
        if dt < now:
            out.append(dt)
    return out or [now - timedelta(days=1)]


def run_subject(learner, sim, rng, practice_target, schedule=None):
    """Take the quick check, then practise a little, answering like the simulated learner would.
    If schedule is provided, response timestamps are backdated appropriately.
    """
    practised = 0
    resp_index = 0
    while True:
        act = services.next_activity(learner)
        t = services.track(learner, learner.subject)
        if act is None:
            t["summary_seen"] = True
            learner.save()
            continue
        if act["phase"] == "practice" and practised >= practice_target:
            learner.pending = None
            learner.save()
            return
        item = Item.objects.get(key=act["item"])
        sim.theta.setdefault(item.topic, rng.gauss(0.2, 1.0))
        ok = rng.random() < p_correct(sim, item.topic, act["lang"], services.eff_b(item, learner.grade), act["support"])
        chosen = item.answer if ok else rng.choice([i for i in range(4) if i != item.answer])
        resp, _ = services.record_response(learner, item, act["lang"], chosen, False, act["support"])
        if schedule:
            session_idx = min(len(schedule) - 1, resp_index // 3)
            dt = schedule[session_idx] + timedelta(seconds=(resp_index % 3) * 45)
            Response.objects.filter(pk=resp.pk).update(created=dt)
        resp_index += 1
        if act["phase"] == "practice":
            practised += 1


def run_test(classroom, sims, rng):
    """One finished class test, sat by most of the class (used for demo_teacher)."""
    topics = services.topics_for("maths", classroom.grade)[:4]
    test = testing.create_test(classroom, "Maths check (demo)", topics=topics, count=12)
    for learner, sim in sims:
        if rng.random() < 0.15:
            continue                                  # a few have not taken it yet
        attempt = testing.start_attempt(test, learner, rng)
        answers = {}
        for item in testing.paper_items(attempt):
            sim.theta.setdefault(item.topic, rng.gauss(0.2, 1.0))
            lang = sim_lang(learner)
            ok = rng.random() < p_correct(sim, item.topic, lang, services.eff_b(item, learner.grade), False)
            wrong = [i for i in range(4) if i != item.answer]
            answers[item.key] = {"choice": item.answer if ok else rng.choice(wrong), "lang": lang}
        testing.submit_attempt(attempt, answers)


def run_sandbox_tests(classroom, sims, rng, now):
    """Two finished tests with results, one open test only some have taken, teacher overrides, and self-tests."""
    topics = services.topics_for("maths", classroom.grade)
    if not topics:
        topics = ["maths.add", "maths.sub"]

    # 1. Finished test 1 (~4 weeks ago)
    t1_created = now - timedelta(days=28, hours=rng.randint(2, 6))
    test1 = testing.create_test(classroom, f"Class {classroom.grade} Term Test 1", topics=topics[:3], count=10)
    Test.objects.filter(pk=test1.pk).update(created=t1_created, open=False)
    for learner, sim in sims:
        if rng.random() < 0.15:
            continue
        t_start = t1_created + timedelta(hours=rng.randint(1, 24), minutes=rng.randint(5, 50))
        attempt = testing.start_attempt(test1, learner, rng)
        answers = {}
        for item in testing.paper_items(attempt):
            sim.theta.setdefault(item.topic, rng.gauss(0.2, 1.0))
            lang = sim_lang(learner)
            ok = rng.random() < p_correct(sim, item.topic, lang, services.eff_b(item, classroom.grade), False)
            wrong = [i for i in range(4) if i != item.answer]
            answers[item.key] = {"choice": item.answer if ok else rng.choice(wrong), "lang": lang}
        testing.submit_attempt(attempt, answers)
        t_sub = t_start + timedelta(minutes=rng.randint(10, 25))
        Attempt.objects.filter(pk=attempt.pk).update(started=t_start, submitted=t_sub)
        for resp in attempt.responses.all():
            Response.objects.filter(pk=resp.pk).update(created=t_sub)

    # 2. Finished test 2 (~2 weeks ago)
    t2_created = now - timedelta(days=14, hours=rng.randint(2, 6))
    t2_topics = topics[1:4] if len(topics) >= 4 else topics
    test2 = testing.create_test(classroom, f"Class {classroom.grade} Mid-term Assessment", topics=t2_topics, count=10)
    Test.objects.filter(pk=test2.pk).update(created=t2_created, open=False)
    for learner, sim in sims:
        if rng.random() < 0.20:
            continue
        t_start = t2_created + timedelta(hours=rng.randint(1, 24), minutes=rng.randint(5, 50))
        attempt = testing.start_attempt(test2, learner, rng)
        answers = {}
        for item in testing.paper_items(attempt):
            sim.theta.setdefault(item.topic, rng.gauss(0.2, 1.0))
            lang = sim_lang(learner)
            ok = rng.random() < p_correct(sim, item.topic, lang, services.eff_b(item, classroom.grade), False)
            wrong = [i for i in range(4) if i != item.answer]
            answers[item.key] = {"choice": item.answer if ok else rng.choice(wrong), "lang": lang}
        testing.submit_attempt(attempt, answers)
        t_sub = t_start + timedelta(minutes=rng.randint(10, 25))
        Attempt.objects.filter(pk=attempt.pk).update(started=t_start, submitted=t_sub)
        for resp in attempt.responses.all():
            Response.objects.filter(pk=resp.pk).update(created=t_sub)

    # 3. Open test (~3 days ago)
    t3_created = now - timedelta(days=3, hours=rng.randint(2, 6))
    test3 = testing.create_test(classroom, f"Class {classroom.grade} Chapter 1 Review", topics=topics[:2], count=8)
    Test.objects.filter(pk=test3.pk).update(created=t3_created, open=True)
    for i, (learner, sim) in enumerate(sims):
        if i % 2 == 0:
            t_start = t3_created + timedelta(hours=rng.randint(2, 36))
            attempt = testing.start_attempt(test3, learner, rng)
            answers = {}
            for item in testing.paper_items(attempt):
                sim.theta.setdefault(item.topic, rng.gauss(0.2, 1.0))
                lang = sim_lang(learner)
                ok = rng.random() < p_correct(sim, item.topic, lang, services.eff_b(item, classroom.grade), False)
                wrong = [i for i in range(4) if i != item.answer]
                answers[item.key] = {"choice": item.answer if ok else rng.choice(wrong), "lang": lang}
            testing.submit_attempt(attempt, answers)
            t_sub = t_start + timedelta(minutes=rng.randint(8, 20))
            Attempt.objects.filter(pk=attempt.pk).update(started=t_start, submitted=t_sub)
            for resp in attempt.responses.all():
                Response.objects.filter(pk=resp.pk).update(created=t_sub)
        elif i == 1:
            t_start = now - timedelta(hours=2)
            attempt = testing.start_attempt(test3, learner, rng)
            Attempt.objects.filter(pk=attempt.pk).update(started=t_start)

    # 4. A few teacher overrides
    if len(sims) >= 2:
        Override.objects.update_or_create(
            learner=sims[0][0], skill=topics[0], defaults={"kind": "language"}
        )
        Override.objects.update_or_create(
            learner=sims[1][0], skill=topics[min(1, len(topics) - 1)], defaults={"kind": "skill"}
        )

    # 5. Some self-tests
    if len(sims) >= 3:
        for idx in (0, 2):
            s_learner = sims[idx][0]
            st_created = now - timedelta(days=5, hours=rng.randint(1, 10))
            st = Test.objects.create(
                learner=s_learner, title=f"Self-test: {topic_name(topics[0])}",
                blueprint=[{"topic": topics[0], "level": 3, "chapter": None}],
            )
            Test.objects.filter(pk=st.pk).update(created=st_created, open=False)
            attempt = testing.start_attempt(st, s_learner, rng)
            answers = {}
            for item in testing.paper_items(attempt):
                lang = sim_lang(s_learner)
                answers[item.key] = {"choice": item.answer, "lang": lang}
            testing.submit_attempt(attempt, answers)
            Attempt.objects.filter(pk=attempt.pk).update(started=st_created, submitted=st_created + timedelta(minutes=10))
            for resp in attempt.responses.all():
                Response.objects.filter(pk=resp.pk).update(created=st_created + timedelta(minutes=10))


def seed_class4_book_and_questions(classroom, now):
    """Upload sample Class 4 book and add sample questions tied to its chapters."""
    pdf_path = os.path.join(settings.BASE_DIR, "docs", "sample-books", "maths-class-4.pdf")
    if not os.path.exists(pdf_path):
        return
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()
    chapters = books.read_book("maths-class-4.pdf", pdf_bytes)
    book_created = now - timedelta(days=35)
    book = Book.objects.create(classroom=classroom, title="Class 4 Mathematics Textbook", filename="maths-class-4.pdf")
    Book.objects.filter(pk=book.pk).update(created=book_created)
    created_chapters = []
    for n, ch in enumerate(chapters, 1):
        text = ch["text"].replace("\x00", "")
        ch_obj = Chapter.objects.create(
            book=book, number=n, title=ch["title"].replace("\x00", ""), text=text,
            page_start=ch["page_start"], page_end=ch["page_end"],
            topics=books.detect_topics(ch["title"], text),
        )
        rag.build_chunks(ch_obj)
        created_chapters.append(ch_obj)

    sample_questions = [
        {
            "key": "sample.sand04.q1", "topic": "maths.sub", "difficulty": 0.2, "approved": True,
            "text": {
                "en": "Geeta has 12 apples. She gives 5 apples to her brother. How many apples does she have left?",
                "hi": "गीता के पास 12 सेब हैं। वह 5 सेब अपने भाई को देती है। उसके पास कितने सेब बचे हैं?",
                "kn": "ಗೀತಾಳ ಬಳಿ 12 ಸೇಬುಗಳಿವೆ. ಅವಳು 5 ಸೇಬುಗಳನ್ನು ತನ್ನ ಸಹೋದರನಿಗೆ ಕೊಡುತ್ತಾಳೆ. ಅವಳ ಬಳಿ ಎಷ್ಟು ಸೇಬುಗಳು ಉಳಿದಿವೆ?",
            },
            "options": {
                "en": ["7", "6", "17", "5"],
                "hi": ["7", "6", "17", "5"],
                "kn": ["7", "6", "17", "5"],
            },
            "answer": 0, "explanation": "12 - 5 = 7 apples.",
        },
        {
            "key": "sample.sand04.q2", "topic": "maths.mul", "difficulty": 0.3, "approved": True,
            "text": {
                "en": "A pencil costs 4 rupees. How much will 6 pencils cost?",
                "hi": "एक पेंसिल की कीमत 4 रुपये है। 6 पेंसिलों की कीमत कितनी होगी?",
                "kn": "ಒಂದು ಪೆನ್ಸಿಲ್‌ನ ಬೆಲೆ 4 ರೂಪಾಯಿ. 6 ಪೆನ್ಸಿಲ್‌ಗಳ ಬೆಲೆ ಎಷ್ಟು?",
            },
            "options": {
                "en": ["24 rupees", "20 rupees", "10 rupees", "18 rupees"],
                "hi": ["24 रुपये", "20 रुपये", "10 रुपये", "18 रुपये"],
                "kn": ["24 ರೂಪಾಯಿ", "20 ರೂಪಾಯಿ", "10 ರೂಪಾಯಿ", "18 ರೂಪಾಯಿ"],
            },
            "answer": 0, "explanation": "4 x 6 = 24 rupees.",
        },
        {
            "key": "sample.sand04.q3", "topic": "maths.time", "difficulty": 0.5, "approved": False,
            "text": {
                "en": "A train starts at 8:15 AM and reaches its destination at 10:45 AM. How long did the journey take?",
                "hi": "एक ट्रेन सुबह 8:15 बजे शुरू होती है और 10:45 बजे पहुंचती है। यात्रा में कितना समय लगा?",
                "kn": "ಒಂದು ರೈಲು ಬೆಳಿಗ್ಗೆ 8:15 ಕ್ಕೆ ಹೊರಟು 10:45 ಕ್ಕೆ ತಲುಪುತ್ತದೆ. ಪ್ರಯಾಣಕ್ಕೆ ಎಷ್ಟು ಸಮಯ ಬೇಕಾಯಿತು?",
            },
            "options": {
                "en": ["2 hours 30 minutes", "2 hours 15 minutes", "3 hours", "1 hour 30 minutes"],
                "hi": ["2 घंटे 30 मिनट", "2 घंटे 15 मिनट", "3 घंटे", "1 घंटा 30 मिनट"],
                "kn": ["2 ಗಂಟೆ 30 ನಿಮಿಷಗಳು", "2 ಗಂಟೆ 15 ನಿಮಿಷಗಳು", "3 ಗಂಟೆ", "1 ಗಂಟೆ 30 ನಿಮಿಷಗಳು"],
            },
            "answer": 0, "explanation": "From 8:15 to 10:45 is 2 hours and 30 minutes.",
        },
        {
            "key": "sample.sand04.q4", "topic": "maths.money", "difficulty": 0.4, "approved": False,
            "text": {
                "en": "Raju had 50 rupees. He bought a notebook for 28 rupees. How much money is left with him?",
                "hi": "राजू के पास 50 रुपये थे। उसने 28 रुपये में एक कॉपी खरीदी। अब उसके पास कितने रुपये बचे हैं?",
                "kn": "ರಾಜು ಬಳಿ 50 ರೂಪಾಯಿ ಇತ್ತು. ಅವನು 28 ರೂಪಾಯಿಗೆ ಒಂದು ನೋಟ್‌ಬುಕ್ ಖರೀದಿಸಿದನು. ಈಗ ಅವನ ಬಳಿ ಎಷ್ಟು ಹಣ ಉಳಿದಿದೆ?",
            },
            "options": {
                "en": ["22 rupees", "28 rupees", "32 rupees", "12 rupees"],
                "hi": ["22 रुपये", "28 रुपये", "32 रुपये", "12 रुपये"],
                "kn": ["22 ರೂಪಾಯಿ", "28 ರೂಪಾಯಿ", "32 ರೂಪಾಯಿ", "12 ರೂಪಾಯಿ"],
            },
            "answer": 0, "explanation": "50 - 28 = 22 rupees.",
        },
    ]
    for q in sample_questions:
        Item.objects.update_or_create(
            key=q["key"],
            defaults={
                "subject": "maths",
                "topic": q["topic"],
                "grade_min": 4,
                "grade_max": 4,
                "difficulty": q["difficulty"],
                "text_en": q["text"]["en"],
                "text_hi": q["text"]["hi"],
                "text_kn": q["text"]["kn"],
                "options": q["options"],
                "answer": q["answer"],
                "source": Item.BOOK,
                "chapter": created_chapters[0] if created_chapters else None,
                "classroom": classroom,
                "approved": q["approved"],
                "meta": {
                    "explanation": q["explanation"],
                    "source_note": "Sample question written for demo data",
                    "sample_demo": True,
                },
            }
        )


def sim_lang(learner):
    return services.get_state(learner).strong_lang()


class Command(BaseCommand):
    help = "Create demo teacher and demo classes or sandbox school for dev_teacher of simulated learners."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="delete and recreate the classes created by this command")
        parser.add_argument("--sandbox", action="store_true", help="build a writable sample school for dev_teacher (Classes 4, 6 and 7)")
        parser.add_argument("--small", action="store_true", help="build smaller classes (4-5 learners) for fast tests")

    def handle(self, *args, **opts):
        services.seed_items()
        User = get_user_model()
        now = timezone.now()

        if opts["sandbox"]:
            if not settings.DEBUG:
                raise CommandError("Sandbox sample data can only be created when DEBUG is on.")
            teacher = User.objects.filter(username="dev_teacher").first()
            if teacher:
                if teacher.has_usable_password():
                    raise CommandError("Refusing to create sandbox: dev_teacher has a usable password.")
            else:
                teacher = User.objects.create(username="dev_teacher")
                teacher.set_unusable_password()
                teacher.save()

            target_classes = SANDBOX_CLASSES
            created_codes = [c[0] for c in SANDBOX_CLASSES]
        else:
            teacher, created = User.objects.get_or_create(username="demo_teacher")
            if created:
                teacher.set_unusable_password()
                teacher.save()
            target_classes = CLASSES
            created_codes = [c[0] for c in CLASSES]

        if opts["reset"]:
            Classroom.objects.filter(code__in=created_codes).delete()

        for code, name, grade, names, extra in target_classes:
            existing = Classroom.objects.filter(code=code).first()
            if existing and not opts["reset"]:
                self.stdout.write(f"{code} already exists (use --reset to rebuild).")
                continue
            if existing:
                existing.delete()

            is_demo_class = not opts["sandbox"]
            classroom = Classroom.objects.create(name=name, code=code, grade=grade, teacher=teacher, is_demo=is_demo_class)
            Classroom.objects.filter(pk=classroom.pk).update(created=now - timedelta(days=42))

            rng = random.Random(2026 + grade)
            class_names = names[:4] if opts["small"] else names
            sims = []
            unstarted_count = 1 if opts["small"] else (2 if grade == 4 else 1)

            for i, nm in enumerate(class_names):
                sim = make_learner(rng)
                learner = services.start_learner(nm, grade, classroom, rng)

                # Set random unknown PIN hash for sandbox students
                if opts["sandbox"]:
                    learner.pin_hash = make_password(f"{rng.randint(1000, 9999)}")
                    learner.save(update_fields=["pin_hash"])

                # A few have not started yet
                if i >= len(class_names) - unstarted_count:
                    sims.append((learner, sim))
                    continue

                if opts["sandbox"]:
                    schedule = make_schedule(rng, now, rng.randint(6, 12))
                    Learner.objects.filter(pk=learner.pk).update(created=schedule[0])
                    run_subject(learner, sim, rng, rng.randint(4, 8), schedule=schedule)
                    if i % 2 == 0 and set(extra) <= set(services.enabled_subjects()):
                        subject = extra[(i // 2) % len(extra)]
                        services.choose_subject(learner, subject)
                        run_subject(learner, sim, rng, rng.randint(3, 6), schedule=schedule[len(schedule) // 2:])
                    learner.subject = "maths"
                    learner.save()
                else:
                    run_subject(learner, sim, rng, rng.randint(6, 14))
                    if i % 2 == 0 and set(extra) <= set(services.enabled_subjects()):
                        subject = extra[(i // 2) % len(extra)]
                        services.choose_subject(learner, subject)
                        run_subject(learner, sim, rng, rng.randint(4, 10))
                    learner.subject = "maths"
                    learner.save()

                sims.append((learner, sim))

            if opts["sandbox"]:
                active_sims = sims[:-unstarted_count]
                run_sandbox_tests(classroom, active_sims, rng, now)
                if grade == 4:
                    seed_class4_book_and_questions(classroom, now)
                self.stdout.write(f"Sandbox class {code} (Class {grade}) created with {len(class_names)} simulated learners.")
            else:
                run_test(classroom, sims, rng)
                self.stdout.write(f"Demo class {code} (Class {grade}) created with {len(class_names)} simulated learners.")
