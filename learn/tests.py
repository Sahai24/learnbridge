import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from engine import config as C
from . import services
from .models import Classroom, Item, Learner, Override, Response, TeacherFeedback

User = get_user_model()


def post(client, url, data=None):
    return client.post(url, json.dumps(data or {}), content_type="application/json")


def answer_current(client, correct=True):
    """Answer the waiting question. Returns (question, answer response json) or (None, None) at the summary."""
    r = client.get("/api/learner/activity/").json()
    if r["status"] != "question":
        return None, None
    q = r["question"]
    item = Item.objects.get(key=q["key"])
    choice = item.answer if correct else next(i for i in range(4) if i != item.answer)
    return q, post(client, "/api/learner/answer/", {"choice": choice, "shown_lang": q["lang"]}).json()


def finish_quick_check(client, correct=True):
    n = 0
    while True:
        q, _ = answer_current(client, correct)
        if q is None:
            return n
        n += 1
        assert n < 40, "quick check did not end"


class LearnerFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher = User.objects.create_user("t1", password="pass-word-1")
        cls.classroom = Classroom.objects.create(name="4B", teacher=cls.teacher, grade=4)
        cls.class7 = Classroom.objects.create(name="7A", teacher=cls.teacher, grade=7)

    def start(self, client, name="Asha", code="", grade=4):
        return post(client, "/api/learner/start/", {"name": name, "code": code, "grade": grade})

    def test_start_needs_a_name_a_class_and_a_real_class_code(self):
        c = Client()
        self.assertEqual(self.start(c, name=" ").status_code, 400)
        self.assertEqual(self.start(c, code="NOPE99").status_code, 400)
        self.assertEqual(post(c, "/api/learner/start/", {"name": "Asha"}).status_code, 400)       # no class chosen
        self.assertEqual(self.start(c, grade=11).status_code, 400)
        self.assertEqual(self.start(c, grade=0).status_code, 400)
        self.assertEqual(self.start(c, grade=6).status_code, 200)
        self.assertEqual(Learner.objects.get().grade, 6)

    def test_a_class_code_sets_the_learners_class_level(self):
        c = Client()
        self.assertEqual(self.start(c, code=self.class7.code.lower(), grade=2).status_code, 200)
        learner = Learner.objects.get()
        self.assertEqual((learner.classroom, learner.grade), (self.class7, 7))

    def test_activity_needs_a_started_learner(self):
        self.assertEqual(Client().get("/api/learner/activity/").status_code, 401)

    def test_full_journey_quick_check_then_summary_then_practice(self):
        c = Client()
        self.start(c)
        seen_langs, steps = set(), 0
        while True:
            r = c.get("/api/learner/activity/").json()
            if r["status"] == "summary":
                break
            q = r["question"]
            self.assertEqual(q["progress"]["label"], "Quick check")
            self.assertEqual(len(q["options"]), 4)
            seen_langs.add(q["lang"])
            item = Item.objects.get(key=q["key"])
            post(c, "/api/learner/answer/", {"choice": item.answer, "shown_lang": q["lang"]})
            steps += 1
            self.assertLess(steps, 12 + C.MAX_PROBES + 1)
        self.assertGreaterEqual(steps, 12)
        self.assertEqual(seen_langs, set(C.LANGS))
        learner = Learner.objects.get()
        self.assertEqual(learner.tracks["maths"]["phase"], "practice")
        diag = learner.tracks["maths"]["skills"]
        self.assertEqual(len(diag), 4)
        self.assertTrue(set(diag) <= set(learner.labels))

        s = c.get("/api/learner/summary/").json()
        self.assertEqual(s["status"], "ok")
        self.assertTrue(s["first"])
        self.assertEqual(s["subject"], "Maths")
        self.assertEqual(len(s["rows"]), 10)       # every Class 4 maths topic, not just the four checked
        self.assertEqual(c.get("/api/learner/activity/").json()["status"], "summary")   # not before the summary is seen
        post(c, "/api/learner/summary/continue/")
        q = c.get("/api/learner/activity/").json()["question"]
        self.assertEqual(q["progress"]["label"], "Practice")
        self.assertTrue(q["reason"])

    def test_the_same_question_is_asked_twice_in_two_languages(self):
        c = Client()
        self.start(c)
        asked = []
        for _ in range(8):
            q, _ = answer_current(c)
            asked.append((q["key"], q["lang"]))
        by_item = {}
        for key, lang in asked:
            by_item.setdefault(key, []).append(lang)
        twins = [langs for langs in by_item.values() if len(langs) == 2]
        self.assertEqual(len(twins), 4)                       # one twin per checked topic
        self.assertTrue(all(a != b for a, b in twins))

    def test_answer_validation_and_double_submit(self):
        c = Client()
        self.start(c)
        q = c.get("/api/learner/activity/").json()["question"]
        self.assertEqual(post(c, "/api/learner/answer/", {"choice": 9, "shown_lang": "en"}).status_code, 400)
        self.assertEqual(post(c, "/api/learner/answer/", {"choice": -1, "shown_lang": "en"}).status_code, 400)
        self.assertEqual(post(c, "/api/learner/answer/", {"shown_lang": "en"}).status_code, 400)
        self.assertEqual(post(c, "/api/learner/answer/", {"choice": 0, "shown_lang": q["lang"]}).status_code, 200)
        self.assertEqual(post(c, "/api/learner/answer/", {"choice": 0, "shown_lang": q["lang"]}).status_code, 409)
        self.assertEqual(Response.objects.count(), 1)

    def test_switching_language_keeps_the_choices_in_the_same_order(self):
        c = Client()
        self.start(c)
        base = c.get("/api/learner/activity/").json()["question"]
        other = next(l for l in C.LANGS if l != base["planned_lang"])
        sw = c.get(f"/api/learner/activity/?lang={other}").json()["question"]
        self.assertEqual(sw["key"], base["key"])
        self.assertNotEqual(sw["text"], base["text"])
        self.assertEqual(len(sw["options"]), 4)
        post(c, "/api/learner/answer/", {"choice": 0, "shown_lang": other})
        resp = Response.objects.get()
        self.assertEqual(resp.lang, other)
        self.assertTrue(resp.switched)

    def test_answer_result_gives_the_right_answer_in_the_shown_language(self):
        c = Client()
        self.start(c)
        q = c.get("/api/learner/activity/").json()["question"]
        item = Item.objects.get(key=q["key"])
        r = post(c, "/api/learner/answer/", {"choice": (item.answer + 1) % 4, "shown_lang": q["lang"]}).json()
        self.assertFalse(r["correct"])
        self.assertEqual(r["answer"], item.answer)
        self.assertEqual(r["answer_text"], item.options_for(q["lang"])[item.answer])

    def test_each_subject_has_its_own_quick_check_and_shares_language_confidence(self):
        c = Client()
        self.start(c, grade=4)
        finish_quick_check(c)
        before = Learner.objects.get().state["lam"]
        self.assertEqual(post(c, "/api/learner/subject/", {"subject": "science"}).status_code, 200)
        q = c.get("/api/learner/activity/").json()["question"]
        self.assertEqual((q["subject"], q["progress"]["label"]), ("Science and EVS", "Quick check"))
        n = finish_quick_check(c, correct=False)
        self.assertGreaterEqual(n, 12)
        learner = Learner.objects.get()
        self.assertEqual(learner.tracks["science"]["phase"], "practice")
        self.assertEqual(learner.tracks["maths"]["phase"], "practice")
        self.assertTrue(any(k.startswith("science.") for k in learner.labels))
        self.assertTrue(any(k.startswith("maths.") for k in learner.labels))
        self.assertNotEqual(learner.state["lam"], before)          # science answers moved the shared language scores
        self.assertEqual(post(c, "/api/learner/subject/", {"subject": "astrology"}).status_code, 400)

    def test_language_lessons_are_shown_in_the_other_two_languages_only(self):
        c = Client()
        self.start(c, grade=3)
        self.assertEqual(post(c, "/api/learner/subject/", {"subject": "kannada"}).status_code, 200)
        langs, n = set(), 0
        while True:                       # two topics, so the quick check is shorter than for maths
            q, _ = answer_current(c)
            if q is None:
                break
            n += 1
            self.assertEqual({l["code"] for l in q["langs"]}, {"en", "hi"})     # never offered in Kannada
            self.assertIn(q["lang"], {"en", "hi"})
            langs.add(q["lang"])
            self.assertLess(n, 20)
        self.assertGreaterEqual(n, 6)
        self.assertEqual(langs, {"en", "hi"})

    def test_a_class_has_the_subjects_and_topics_for_its_level(self):
        for grade, maths_topics in ((1, 4), (4, 10), (10, 2)):
            self.assertEqual(len(services.topics_for("maths", grade)), maths_topics, grade)
        self.assertEqual(set(services.subjects_for(1)), {"maths", "science", "social", "english", "hindi", "kannada"})

    def test_model_state_moves_with_answers(self):
        c = Client()
        self.start(c)
        for _ in range(6):
            answer_current(c, correct=False)
        st = Learner.objects.get().state
        self.assertTrue(any(v < 0 for v in st["theta"].values()))
        self.assertEqual(sum(st["n_skill"].values()), 6)

    def test_a_higher_class_item_counts_as_harder(self):
        low, high = Item.objects.get(key="maths.add.g3.05"), Item.objects.get(key="maths.add.g5.05")
        self.assertEqual(services.eff_b(low, 4), low.difficulty + C.GRADE_SHIFT * -1)
        self.assertAlmostEqual(services.eff_b(high, 4) - services.eff_b(low, 4), high.difficulty - low.difficulty + 2 * C.GRADE_SHIFT)


@override_settings(DEMO_MODE=True, TEACHER_CODE="letmein")
class TeacherTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_pages_need_login(self):
        c = Client()
        self.assertEqual(c.get("/api/teacher/classes/").status_code, 401)
        self.assertEqual(c.get("/api/teacher/classes/DEMO01/").status_code, 401)

    def test_demo_login_shows_the_demo_classes_and_their_gap_map(self):
        c = Client()
        self.assertEqual(post(c, "/api/auth/demo/").status_code, 200)
        classes = c.get("/api/teacher/classes/").json()
        self.assertTrue(classes["is_demo"])
        self.assertEqual({x["code"]: x["grade"] for x in classes["classes"]}, {"DEMO01": 4, "DEMO07": 7})
        d = c.get("/api/teacher/classes/DEMO01/").json()
        self.assertEqual((d["class"]["grade"], d["subject"]), (4, "maths"))
        self.assertEqual(len(d["rows"]), 16)
        self.assertEqual(len(d["skills"]), 10)
        self.assertEqual(len(d["rows"][0]["cells"]), 10)
        self.assertEqual(len(d["subjects"]), 6)
        labels = {cell["label"] for r in d["rows"] for cell in r["cells"]}
        self.assertTrue({"secure", "skill", "language"} <= labels)    # the demo shows real variety
        self.assertEqual(post(c, "/api/teacher/classes/", {"name": "x", "grade": 4}).status_code, 403)

    def test_the_class_gap_map_can_show_another_subject_and_class(self):
        c = Client()
        post(c, "/api/auth/demo/")
        sci = c.get("/api/teacher/classes/DEMO01/?subject=science").json()
        self.assertEqual(sci["subject"], "science")
        self.assertEqual([s["key"] for s in sci["skills"]],
                         ["science.living", "science.body", "science.matter", "science.space", "science.plants"])
        seven = c.get("/api/teacher/classes/DEMO07/").json()
        self.assertEqual((seven["class"]["grade"], len(seven["rows"])), (7, 8))
        self.assertIn("maths.percent", [s["key"] for s in seven["skills"]])      # Class 7 topics, not Class 4
        self.assertNotIn("maths.place", [s["key"] for s in seven["skills"]])
        self.assertEqual(c.get("/api/teacher/classes/DEMO01/?subject=nonsense").json()["subject"], "maths")

    def test_register_needs_the_teacher_code_and_a_strong_password(self):
        c = Client()
        self.assertEqual(post(c, "/api/auth/register/", {"username": "m", "password": "longenough1", "code": "bad"}).status_code, 403)
        self.assertEqual(post(c, "/api/auth/register/", {"username": "m", "password": "123", "code": "letmein"}).status_code, 400)
        self.assertEqual(post(c, "/api/auth/register/", {"username": "m", "password": "longenough1", "code": "letmein"}).status_code, 200)

    def test_a_teacher_creates_a_class_for_a_school_class_level(self):
        c = Client()
        post(c, "/api/auth/register/", {"username": "m", "password": "longenough1", "code": "letmein"})
        self.assertEqual(post(c, "/api/teacher/classes/", {"name": "Grade 5"}).status_code, 400)             # no level
        self.assertEqual(post(c, "/api/teacher/classes/", {"name": "Grade 5", "grade": 11}).status_code, 400)
        r = post(c, "/api/teacher/classes/", {"name": "Grade 9 B", "grade": 9})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Classroom.objects.get(code=r.json()["code"]).grade, 9)

    @override_settings(TEACHER_CODE="")
    def test_register_is_off_when_no_teacher_code_is_set(self):
        self.assertEqual(post(Client(), "/api/auth/register/", {"username": "m", "password": "longenough1", "code": ""}).status_code, 403)

    def test_a_teacher_cannot_open_another_teachers_class(self):
        c = Client()
        post(c, "/api/auth/register/", {"username": "other", "password": "longenough1", "code": "letmein"})
        self.assertEqual(c.get("/api/teacher/classes/DEMO01/").status_code, 404)
        demo_learner = Learner.objects.filter(classroom__code="DEMO01").first()
        self.assertEqual(c.get(f"/api/teacher/classes/DEMO01/learners/{demo_learner.pk}/").status_code, 404)

    def test_override_changes_the_next_recommendation(self):
        c = Client()
        post(c, "/api/auth/demo/")
        learner = Learner.objects.filter(classroom__code="DEMO01").first()
        url = f"/api/teacher/classes/DEMO01/learners/{learner.pk}/"
        self.assertEqual(post(c, url, {"skill": "maths.mul", "kind": "bogus"}).status_code, 400)
        self.assertEqual(post(c, url, {"skill": "mul", "kind": "skill"}).status_code, 400)          # must be a real topic key
        self.assertEqual(post(c, url, {"skill": "maths.mul", "kind": "skill"}).status_code, 200)
        self.assertEqual(Override.objects.get(learner=learner, skill="maths.mul").kind, "skill")
        detail = c.get(url).json()
        self.assertEqual(next(r for r in detail["rows"] if r["skill"] == "maths.mul")["override"], "skill")
        post(c, url, {"skill": "maths.mul", "kind": "auto"})
        self.assertFalse(Override.objects.filter(learner=learner).exists())

    def test_learner_detail_covers_any_subject_the_learner_studies(self):
        c = Client()
        post(c, "/api/auth/demo/")
        learner = Learner.objects.filter(classroom__code="DEMO01", responses__item__subject="science").first()
        d = c.get(f"/api/teacher/classes/DEMO01/learners/{learner.pk}/?subject=science").json()
        self.assertEqual(d["subject"], "science")
        self.assertEqual(len(d["rows"]), 5)
        self.assertTrue(any(h["subject"] == "Science and EVS" for h in d["history"]))

    def test_feedback_and_research(self):
        c = Client()
        self.assertEqual(post(c, "/api/feedback/", {"rating": 9}).status_code, 400)
        self.assertEqual(post(c, "/api/feedback/", {"rating": 4, "would_change": True, "comment": "ok"}).status_code, 200)
        r = c.get("/api/research/").json()
        self.assertEqual(r["feedback"]["n"], 1)
        self.assertEqual(r["feedback"]["would_change"], 1)
        self.assertIn("rq1", r["results"])

    def test_session_endpoint_lists_classes_and_subjects_and_spa_fallback(self):
        c = Client()
        s = c.get("/api/session/").json()
        self.assertIsNone(s["learner"])
        self.assertIsNone(s["user"])
        self.assertEqual(s["grades"], list(range(1, 11)))
        self.assertEqual([x["key"] for x in s["subjects"]], ["maths", "science", "social", "english", "hindi", "kannada"])
        self.assertEqual(c.get("/teacher/class/DEMO01/").status_code, 200)   # React route served by Django

    @override_settings(DEMO_MODE=False)
    def test_demo_login_is_off_unless_demo_mode(self):
        self.assertEqual(post(Client(), "/api/auth/demo/").status_code, 404)


class ContentToolsTests(TestCase):
    """The importer for adding questions, and the sign-in info file."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)

    def write(self, rows):
        import os, tempfile
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf8") as f:
            json.dump(rows, f, ensure_ascii=False)
        self.addCleanup(os.remove, path)
        return path

    def good(self, **kw):
        row = {"key": "science.body.x01", "subject": "science", "topic": "science.body", "grade_min": 2, "grade_max": 5,
               "difficulty": 0.1, "text": {"en": "Q?", "hi": "प्रश्न?", "kn": "ಪ್ರಶ್ನೆ?"},
               "options": {"en": ["a", "b", "c", "d"], "hi": ["अ", "ब", "स", "द"], "kn": ["ಅ", "ಬ", "ಸ", "ದ"]}, "answer": 2}
        row.update(kw)
        return row

    def test_a_valid_file_adds_and_then_updates_questions(self):
        n = Item.objects.count()
        from django.core.management import call_command as cc
        from io import StringIO
        out = StringIO()
        cc("import_items", self.write([self.good()]), stdout=out)
        self.assertIn("1 new", out.getvalue())
        self.assertEqual(Item.objects.count(), n + 1)
        item = Item.objects.get(key="science.body.x01")
        self.assertEqual((item.answer, item.options_for("hi")[0], item.langs()), (2, "अ", ["en", "hi", "kn"]))
        self.assertIn(item.key, [i.key for i in services.items_for("science", 3, "science.body")])
        out = StringIO()
        cc("import_items", self.write([self.good(difficulty=0.5)]), stdout=out)
        self.assertIn("1 updated", out.getvalue())
        self.assertEqual(Item.objects.count(), n + 1)

    def test_nothing_is_saved_if_any_question_is_wrong(self):
        from django.core.management.base import CommandError
        n = Item.objects.count()
        bad = [self.good(key="ok.1"), self.good(key="bad.1", subject="astrology"), self.good(key="bad.2", answer=7),
               self.good(key="bad.3", topic="maths.add"), self.good(key="bad.4", grade_max=11),
               self.good(key="bad.5", options={"en": ["a", "a", "c", "d"], "hi": [], "kn": []}),
               self.good(key="bad.6", subject="hindi", topic="hindi.find")]    # written in Hindi, the language being learned
        with self.assertRaises(CommandError) as cm:
            call_command("import_items", self.write(bad))
        msg = str(cm.exception)
        for key in ("bad.1", "bad.2", "bad.3", "bad.4", "bad.5", "bad.6"):
            self.assertIn(key, msg)
        self.assertNotIn("ok.1:", msg)
        self.assertEqual(Item.objects.count(), n)            # all or nothing

    def test_a_duplicate_key_in_the_file_is_refused(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("import_items", self.write([self.good(), self.good()]))

    def test_a_missing_file_gives_a_plain_error(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("import_items", "no-such-file.json")

    def test_the_login_info_file_lists_every_role(self):
        import os, tempfile
        from io import StringIO
        from pathlib import Path
        path = Path(tempfile.mkdtemp()) / "login.md"          # never touch the real LOGIN_INFO.md
        self.addCleanup(lambda: path.exists() and os.remove(path))
        call_command("make_login_info", admin_password="pw-for-test", output=str(path), stdout=StringIO())
        text = path.read_text(encoding="utf8")
        for part in ("Students (no account", "teacher1", "Super admin", "pw-for-test", "Local use only"):
            self.assertIn(part, text)
        # the teacher password in the file really works
        pw = text.split("| Password | `")[1].split("`")[0]
        self.assertTrue(Client().login(username="teacher1", password=pw))
        self.assertTrue(Classroom.objects.filter(teacher__username="teacher1", grade=5).exists())
