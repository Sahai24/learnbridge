import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from engine import config as C
from . import services
from .models import Classroom, Item, Learner, Response, TeacherFeedback
from .tests import answer_current, finish_quick_check, post

User = get_user_model()
# the app ships with maths only; these tests keep the other subjects working for when they are switched on
all_subjects = override_settings(ENABLED_SUBJECTS=["maths", "science", "social", "english", "hindi", "kannada"])


@all_subjects
class StudentDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher = User.objects.create_user("t1", password="pass-word-1")
        cls.classroom = Classroom.objects.create(name="4B", teacher=cls.teacher, grade=4)
        cls.class6 = Classroom.objects.create(name="6A", teacher=cls.teacher, grade=6)

    def student(self, code="", grade=4, pin="1234", pin_confirm="1234"):
        c = Client()
        payload = {"name": "Asha", "code": code, "grade": grade}
        if code:
            payload["pin"] = pin
            payload["pin_confirm"] = pin_confirm
        post(c, "/api/learner/start/", payload)
        return c

    def test_dashboard_needs_a_learner(self):
        self.assertEqual(Client().get("/api/learner/dashboard/").status_code, 401)

    def test_before_the_quick_check_there_is_nothing_to_study_yet(self):
        c = self.student()
        d = c.get("/api/learner/dashboard/").json()
        self.assertEqual((d["subject"], d["phase"]), ("maths", "diagnostic"))
        self.assertEqual(d["diagnostic"], {"done": 0, "total": 12})
        self.assertEqual(d["learner"]["grade"], 4)
        self.assertEqual(len(d["skills"]), 10)
        self.assertTrue(all(s["level"] == 0 and s["answers"] == 0 for s in d["skills"]))
        self.assertIsNone(d["next"])
        self.assertEqual(len(d["subjects"]), 6)
        r = post(c, "/api/learner/self/", {"subject": "maths", "skill": "maths.add", "lang": "en", "level": "easy", "grade": 4})
        self.assertEqual(r.status_code, 409)

    def test_progress_after_the_quick_check(self):
        c = self.student()
        finish_quick_check(c)
        d = c.get("/api/learner/dashboard/").json()
        self.assertEqual(d["phase"], "practice")
        self.assertGreaterEqual(d["totals"]["answers"], 12)
        self.assertEqual(d["totals"]["accuracy"], 100)
        self.assertEqual((d["totals"]["days"], d["totals"]["streak"]), (1, 1))
        checked = [s for s in d["skills"] if s["answers"]]
        self.assertEqual(len(checked), 4)                      # the quick check covers four topics
        self.assertTrue(all(1 <= s["level"] <= 5 for s in checked))
        self.assertEqual({l["code"] for l in d["languages"]}, set(C.LANGS))
        self.assertTrue(d["trend"])
        steps = [p["upto"] for p in d["trend"]]
        self.assertTrue(all(b - a >= 3 for a, b in zip(steps, steps[1:])))     # no 1-answer end point
        self.assertIsNotNone(d["next"])
        maths = next(s for s in d["subjects"] if s["key"] == "maths")
        self.assertEqual(maths["phase"], "practice")

    def test_the_dashboard_lists_every_subject_and_each_has_its_own_progress(self):
        c = self.student()
        finish_quick_check(c)
        post(c, "/api/learner/subject/", {"subject": "social"})
        d = c.get("/api/learner/dashboard/").json()
        self.assertEqual(d["subject"], "social")
        self.assertEqual(d["phase"], "diagnostic")
        by = {s["key"]: s for s in d["subjects"]}
        self.assertEqual(by["maths"]["phase"], "practice")
        self.assertEqual(by["social"]["phase"], "diagnostic")
        self.assertEqual(by["maths"]["secure"] + 0, by["maths"]["secure"])
        self.assertEqual(c.get("/api/learner/dashboard/?subject=maths").json()["subject"], "maths")
        self.assertEqual(c.get("/api/learner/dashboard/?subject=astrology").json()["subject"], "social")  # falls back

    def test_self_paced_study_stays_on_the_chosen_topic_language_and_level(self):
        c = self.student()
        finish_quick_check(c)
        before = Learner.objects.get().tracks["maths"]["practice_counts"]
        r = post(c, "/api/learner/self/", {"subject": "maths", "skill": "maths.mul", "lang": "kn", "level": "hard", "grade": 4})
        self.assertEqual(r.status_code, 200)
        for _ in range(4):
            q = c.get("/api/learner/activity/").json()["question"]
            self.assertEqual((q["progress"]["label"], q["lang"]), ("Self study", "kn"))
            item = Item.objects.get(key=q["key"])
            self.assertEqual(item.topic, "maths.mul")
            self.assertGreater(services.eff_b(item, 4), 0)           # a hard question
            post(c, "/api/learner/answer/", {"choice": item.answer, "shown_lang": "kn"})
        self.assertEqual(Response.objects.filter(phase="self").count(), 4)
        self.assertEqual(Learner.objects.get().tracks["maths"]["practice_counts"], before)   # not suggested practice
        post(c, "/api/learner/self/exit/")
        q = c.get("/api/learner/activity/").json()["question"]
        self.assertEqual(q["progress"]["label"], "Practice")

    def test_self_study_can_use_another_subject_or_a_nearby_class(self):
        c = self.student()
        finish_quick_check(c)
        post(c, "/api/learner/subject/", {"subject": "science"})
        finish_quick_check(c)
        r = post(c, "/api/learner/self/", {"subject": "science", "skill": "science.space", "lang": "hi", "level": "easy", "grade": 5})
        self.assertEqual(r.status_code, 200)
        q = c.get("/api/learner/activity/").json()["question"]
        item = Item.objects.get(key=q["key"])
        self.assertEqual((item.subject, item.topic, q["lang"]), ("science", "science.space", "hi"))
        self.assertLessEqual(item.grade_min, 5)
        self.assertGreaterEqual(item.grade_max, 5)

    def test_self_study_rejects_bad_choices(self):
        c = self.student()
        finish_quick_check(c)
        good = {"subject": "maths", "skill": "maths.add", "lang": "en", "level": "easy", "grade": 4}
        for bad in (dict(good, subject="x"), dict(good, skill="maths.nonsense"), dict(good, skill="social.states"),
                    dict(good, lang="fr"), dict(good, level="extreme"), dict(good, grade=7),
                    dict(good, skill="maths.percent")):           # percentages start in Class 6
            self.assertEqual(post(c, "/api/learner/self/", bad).status_code, 400, bad)
        self.assertEqual(post(c, "/api/learner/self/", dict(good, subject="kannada", skill="kannada.find", lang="kn")).status_code, 409)

    def test_a_language_lesson_cannot_be_studied_in_its_own_language(self):
        c = self.student()
        post(c, "/api/learner/subject/", {"subject": "hindi"})
        finish_quick_check(c)
        base = {"subject": "hindi", "skill": "hindi.find", "level": "easy", "grade": 4}
        self.assertEqual(post(c, "/api/learner/self/", dict(base, lang="hi")).status_code, 400)
        self.assertEqual(post(c, "/api/learner/self/", dict(base, lang="kn")).status_code, 200)

    def test_joining_a_class_later_makes_the_student_visible_to_the_teacher(self):
        c = self.student()                                   # started WITHOUT a class code
        t = Client()
        t.login(username="t1", password="pass-word-1")
        self.assertEqual(len(t.get(f"/api/teacher/classes/{self.classroom.code}/").json()["rows"]), 0)
        self.assertEqual(post(c, "/api/learner/join/", {"code": "NOPE99", "pin": "1234", "pin_confirm": "1234"}).status_code, 400)
        r = post(c, "/api/learner/join/", {"code": self.classroom.code.lower(), "pin": "1234", "pin_confirm": "1234"})
        self.assertEqual(r.status_code, 200)
        rows = t.get(f"/api/teacher/classes/{self.classroom.code}/").json()["rows"]
        self.assertEqual([x["learner"]["name"] for x in rows], ["Asha"])
        self.assertEqual(c.get("/api/learner/dashboard/").json()["class"]["code"], self.classroom.code)

    def test_joining_a_class_before_answering_moves_the_learner_to_its_class_level(self):
        c = self.student(grade=2)
        r = post(c, "/api/learner/join/", {"code": self.class6.code, "pin": "1234", "pin_confirm": "1234"})
        self.assertEqual(r.json()["class"]["grade"], 6)
        d = c.get("/api/learner/dashboard/").json()
        self.assertEqual(d["learner"]["grade"], 6)
        self.assertIn("maths.percent", [s["key"] for s in d["skills"]])       # Class 6 topics
        self.assertNotIn("maths.place", [s["key"] for s in d["skills"]])

    def test_joining_after_answering_keeps_the_learners_own_level(self):
        c = self.student(grade=4)
        answer_current(c)
        post(c, "/api/learner/join/", {"code": self.class6.code, "pin": "1234", "pin_confirm": "1234"})
        self.assertEqual(c.get("/api/learner/dashboard/").json()["learner"]["grade"], 4)


@all_subjects
class TeacherDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.t1 = User.objects.create_user("t1", password="pass-word-1")
        cls.t2 = User.objects.create_user("t2", password="pass-word-1")
        cls.c1 = Classroom.objects.create(name="4B", teacher=cls.t1, grade=4)
        cls.c2 = Classroom.objects.create(name="5A", teacher=cls.t2, grade=5)

    def test_needs_login(self):
        self.assertEqual(Client().get("/api/teacher/overview/").status_code, 401)

    def test_overview_counts_only_my_classes_and_flags_learners_who_need_help(self):
        mine = Client()
        post(mine, "/api/learner/start/", {"name": "Meera", "code": self.c1.code, "pin": "1234", "pin_confirm": "1234"})
        finish_quick_check(mine, correct=False)               # gets everything wrong: gaps everywhere
        other = Client()
        post(other, "/api/learner/start/", {"name": "Zed", "code": self.c2.code, "pin": "1234", "pin_confirm": "1234"})
        finish_quick_check(other)
        post(Client(), "/api/learner/start/", {"name": "Nobody", "grade": 4})   # no class: belongs to nobody

        t = Client()
        t.login(username="t1", password="pass-word-1")
        d = t.get("/api/teacher/overview/").json()
        self.assertEqual((d["totals"]["classes"], d["totals"]["learners"], d["totals"]["active_week"]), (1, 1, 1))
        self.assertGreaterEqual(d["totals"]["answers"], 12)
        self.assertEqual([a["name"] for a in d["attention"]], ["Meera"])
        self.assertIn("Maths", d["attention"][0]["reason"])
        self.assertEqual(d["classes"][0]["grade"], 4)
        self.assertEqual(len(d["daily"]), 14)
        self.assertEqual(d["daily"][-1]["n"], d["totals"]["answers"])    # all answered today
        self.assertEqual([x["skill"] for x in d["distribution"]], ["Maths"])   # only subjects with data

    def test_the_overview_spans_subjects(self):
        c = Client()
        post(c, "/api/learner/start/", {"name": "Meera", "code": self.c1.code, "pin": "1234", "pin_confirm": "1234"})
        finish_quick_check(c, correct=False)
        post(c, "/api/learner/subject/", {"subject": "science"})
        finish_quick_check(c, correct=False)
        t = Client()
        t.login(username="t1", password="pass-word-1")
        d = t.get("/api/teacher/overview/").json()
        self.assertEqual([x["skill"] for x in d["distribution"]], ["Maths", "Science and EVS"])
        self.assertEqual(d["attention_total"], 1)

    def test_a_learner_who_has_not_started_is_counted_but_not_flagged(self):
        c = Client()
        post(c, "/api/learner/start/", {"name": "Late", "code": self.c1.code, "pin": "1234", "pin_confirm": "1234"})
        t = Client()
        t.login(username="t1", password="pass-word-1")
        d = t.get("/api/teacher/overview/").json()
        self.assertEqual(d["totals"]["not_started"], 1)
        self.assertEqual(d["attention"], [])


@all_subjects
@override_settings(DEV_LOGIN=True)
class AdminDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.admin = User.objects.create_superuser("boss", password="pass-word-1")
        cls.teacher = User.objects.create_user("t1", password="pass-word-1")

    def as_admin(self):
        c = Client()
        c.login(username="boss", password="pass-word-1")
        return c

    def test_only_superusers_get_in(self):
        urls = ["overview", "users", "items", "learners", "feedback", "export"]
        for u in urls:
            self.assertEqual(Client().get(f"/api/admin/{u}/").status_code, 401, u)
        t = Client()
        t.login(username="t1", password="pass-word-1")
        for u in urls:
            self.assertEqual(t.get(f"/api/admin/{u}/").status_code, 403, u)
        self.assertEqual(t.post("/api/admin/learners/1/delete/").status_code, 403)

    def test_session_tells_the_front_end_who_is_an_admin(self):
        self.assertTrue(self.as_admin().get("/api/session/").json()["user"]["is_admin"])
        t = Client()
        t.login(username="t1", password="pass-word-1")
        self.assertFalse(t.get("/api/session/").json()["user"]["is_admin"])

    def test_overview(self):
        TeacherFeedback.objects.create(rating=5, would_change=True, comment="useful")
        d = self.as_admin().get("/api/admin/overview/").json()
        t = d["totals"]
        self.assertEqual((t["learners"], t["classes"], t["teachers"]), (24, 2, 1))    # demo account and admin not counted
        self.assertEqual(t["items"], Item.objects.exclude(source=Item.GENERATED).count())
        self.assertGreater(t["items"], 1000)
        self.assertGreater(t["answers"], 400)
        self.assertEqual(d["feedback"]["n"], 1)
        self.assertEqual(len(d["languages"]), 3)
        self.assertEqual(len(d["subjects"]), 6)
        self.assertEqual({g["name"]: g["learners"] for g in d["grades"] if g["learners"]}, {"Class 4": 16, "Class 7": 8})
        self.assertEqual(len(d["daily"]), 21)
        self.assertGreater(sum(x["n"] for x in d["labels"]), 100)
        self.assertTrue(d["settings"]["dev_login"])

    def test_switching_a_teacher_off_blocks_their_login_but_not_admins(self):
        a = self.as_admin()
        users = a.get("/api/admin/users/").json()["users"]
        t1 = next(u for u in users if u["username"] == "t1")
        self.assertEqual(post(a, f"/api/admin/users/{t1['id']}/", {"active": False}).status_code, 200)
        self.assertFalse(Client().login(username="t1", password="pass-word-1"))
        self.assertEqual(post(a, f"/api/admin/users/{self.admin.pk}/", {"active": False}).status_code, 403)
        post(a, f"/api/admin/users/{t1['id']}/", {"active": True})
        self.assertTrue(Client().login(username="t1", password="pass-word-1"))

    def test_item_analytics_cover_every_subject_and_flag_a_language_far_below_another(self):
        item = Item.objects.get(key="maths.add.g4.04")
        learner = Learner.objects.first()
        for i in range(10):
            Response.objects.create(learner=learner, item=item, lang="en", correct=True, phase="practice")
            Response.objects.create(learner=learner, item=item, lang="kn", correct=i < 3, phase="practice")
        d = self.as_admin().get("/api/admin/items/").json()
        rows = {r["key"]: r for r in d["items"]}
        fixed = Item.objects.exclude(source=Item.GENERATED).count()
        self.assertEqual(sum(1 for k in rows if not k.startswith("generated:")), fixed)
        self.assertTrue(any(k.startswith("generated:") for k in rows))              # one row per wording
        self.assertEqual(len(rows), len(d["items"]))
        self.assertEqual({r["subject"] for r in rows.values()}, {"maths", "science", "social", "english", "hindi", "kannada"})
        self.assertIn("Kannada", rows["maths.add.g4.04"]["flag"])
        self.assertIsNone(rows["maths.place.g1.00"]["flag"])
        self.assertEqual(rows["maths.add.g4.04"]["grades"], "4-4")
        self.assertEqual(len(d["subjects"]), 6)

    def test_csv_export_has_subject_and_class_but_no_names(self):
        r = self.as_admin().get("/api/admin/export/")
        text = b"".join(r.streaming_content).decode()
        lines = text.strip().splitlines()
        self.assertTrue(lines[0].startswith("response_id,learner_id,learner_class,class_code"))
        self.assertIn("subject,topic", lines[0])
        self.assertEqual(len(lines) - 1, Response.objects.count())
        self.assertIn(",science,science.", text)
        for name in ("Aarav", "Ananya", "Aditi", "Bharat"):
            self.assertNotIn(name, text)
        self.assertIn("attachment", r["Content-Disposition"])

    def test_deleting_a_learner_removes_their_answers(self):
        a = self.as_admin()
        learner = Learner.objects.first()
        n = learner.responses.count()
        total = Response.objects.count()
        # Deleting without confirm_name returns 400
        self.assertEqual(post(a, f"/api/admin/learners/{learner.pk}/delete/").status_code, 400)
        # Deleting with mismatched name returns 400
        self.assertEqual(post(a, f"/api/admin/learners/{learner.pk}/delete/", {"confirm_name": "wrong"}).status_code, 400)
        # Deleting with matching name returns 200
        self.assertEqual(post(a, f"/api/admin/learners/{learner.pk}/delete/", {"confirm_name": learner.name}).status_code, 200)
        self.assertEqual(Response.objects.count(), total - n)
        self.assertEqual(post(a, f"/api/admin/learners/{learner.pk}/delete/", {"confirm_name": learner.name}).status_code, 404)

    def test_admin_creates_teacher_and_validation(self):
        a = self.as_admin()

        # 1. Admin creates a teacher who can then sign in
        r = post(a, "/api/admin/users/", {"username": "new_teacher", "password": "secure-pass-word-123"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["user"]["username"], "new_teacher")
        self.assertNotIn("password", r.json())
        self.assertNotIn("password", r.json()["user"])

        # Check teacher can sign in
        tc = Client()
        self.assertTrue(tc.login(username="new_teacher", password="secure-pass-word-123"))
        sess = tc.get("/api/session/").json()
        self.assertFalse(sess["user"]["is_admin"])

        # Check DB flags: ordinary active teacher, not staff or superuser
        u = User.objects.get(username="new_teacher")
        self.assertTrue(u.is_active)
        self.assertFalse(u.is_staff)
        self.assertFalse(u.is_superuser)

        # 2. Non-admin and signed-out are refused
        anon = Client()
        self.assertEqual(post(anon, "/api/admin/users/", {"username": "anon_teacher", "password": "pass-word-123"}).status_code, 401)
        self.assertEqual(post(tc, "/api/admin/users/", {"username": "teacher_teacher", "password": "pass-word-123"}).status_code, 403)

        # 3. Extra superuser fields ignored
        r_sneaky = post(a, "/api/admin/users/", {
            "username": "sneaky_teacher",
            "password": "secure-pass-word-123",
            "is_superuser": True,
            "is_staff": True,
        })
        self.assertEqual(r_sneaky.status_code, 200)
        sneaky = User.objects.get(username="sneaky_teacher")
        self.assertFalse(sneaky.is_superuser)
        self.assertFalse(sneaky.is_staff)

        # 4. Weak password rejected
        self.assertEqual(post(a, "/api/admin/users/", {"username": "weak_pw_teacher", "password": "short"}).status_code, 400)

        # 5. Duplicate username (different case) rejected
        self.assertEqual(post(a, "/api/admin/users/", {"username": "T1", "password": "secure-pass-word-123"}).status_code, 400)
        self.assertEqual(post(a, "/api/admin/users/", {"username": "NEW_TEACHER", "password": "secure-pass-word-123"}).status_code, 400)

        # 6. Reserved usernames rejected
        for res in ("demo_teacher", "dev_teacher", "dev_admin", "Demo_Teacher"):
            self.assertEqual(post(a, "/api/admin/users/", {"username": res, "password": "secure-pass-word-123"}).status_code, 400)

        # 7. Invalid usernames rejected (invalid characters, whitespace, over 150 chars, empty)
        self.assertEqual(post(a, "/api/admin/users/", {"username": "invalid name with space", "password": "secure-pass-word-123"}).status_code, 400)
        self.assertEqual(post(a, "/api/admin/users/", {"username": "bad!name#", "password": "secure-pass-word-123"}).status_code, 400)
        self.assertEqual(post(a, "/api/admin/users/", {"username": "a" * 151, "password": "secure-pass-word-123"}).status_code, 400)
        self.assertEqual(post(a, "/api/admin/users/", {"username": "", "password": "secure-pass-word-123"}).status_code, 400)

        # 8. GET unchanged
        get_res = a.get("/api/admin/users/")
        self.assertEqual(get_res.status_code, 200)
        self.assertIn("users", get_res.json())
        self.assertEqual(get_res.json()["you"], self.admin.pk)
