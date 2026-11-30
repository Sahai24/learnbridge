import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from engine import config as C
from engine.simulator import make_learner, p_correct
from learn import services, testing
from learn.models import Classroom, Item

NAMES_4 = ["Aarav", "Ananya", "Diya", "Ishaan", "Kavya", "Rohan", "Meera", "Arjun", "Sneha", "Vihaan",
           "Lakshmi", "Pranav", "Divya", "Karthik", "Riya", "Manoj"]
NAMES_7 = ["Aditi", "Bharat", "Chitra", "Deepak", "Esha", "Farhan", "Geeta", "Harsh"]

# (code, name, grade, learners, subjects some of them also study)
CLASSES = [
    ("DEMO01", "Demo class 4A (simulated learners)", 4, NAMES_4, ["science", "social", "kannada"]),
    ("DEMO07", "Demo class 7B (simulated learners)", 7, NAMES_7, ["science", "social", "hindi"]),
]


def run_subject(learner, sim, rng, practice_target):
    """Take the quick check, then practise a little, answering like the simulated learner would."""
    practised = 0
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
        services.record_response(learner, item, act["lang"], chosen, False, act["support"])
        if act["phase"] == "practice":
            practised += 1


def run_test(classroom, sims, rng):
    """One finished class test, sat by most of the class."""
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


def sim_lang(learner):
    return services.get_state(learner).strong_lang()


class Command(BaseCommand):
    help = "Create a demo teacher and demo classes of simulated learners (no real children's data)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="delete and recreate the demo classes")

    def handle(self, *args, **opts):
        services.seed_items()
        User = get_user_model()
        teacher, created = User.objects.get_or_create(username="demo_teacher")
        if created:
            teacher.set_unusable_password()
            teacher.save()
        for code, name, grade, names, extra in CLASSES:
            existing = Classroom.objects.filter(code=code).first()
            if existing and not opts["reset"]:
                self.stdout.write(f"{code} already exists (use --reset to rebuild).")
                continue
            if existing:
                existing.delete()
            classroom = Classroom.objects.create(name=name, code=code, grade=grade, teacher=teacher, is_demo=True)
            rng = random.Random(2026 + grade)
            sims = []
            for i, nm in enumerate(names):
                sim = make_learner(rng)
                learner = services.start_learner(nm, grade, classroom, rng)
                run_subject(learner, sim, rng, rng.randint(6, 14))
                # about half the class also studies another subject, so the subject tabs have data
                if i % 2 == 0 and set(extra) <= set(services.enabled_subjects()):
                    subject = extra[(i // 2) % len(extra)]
                    services.choose_subject(learner, subject)
                    run_subject(learner, sim, rng, rng.randint(4, 10))
                learner.subject = "maths"
                learner.save()
                sims.append((learner, sim))
            run_test(classroom, sims, rng)
            self.stdout.write(f"Demo class {code} (Class {grade}) created with {len(names)} simulated learners.")
