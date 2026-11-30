"""Fresh questions, ebooks, class tests, student reports and AI-written questions."""
import io
import json
import zipfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from . import aiquestions, services
from .models import Attempt, Book, Chapter, Classroom, Item, Learner, Response
from .tests import answer_current, finish_quick_check, post

User = get_user_model()

BOOK = ("Chapter 1: Addition\n" + "In addition we add numbers. Find the sum of 24 and 35. Adding in columns helps. " * 8 +
        "\n\nChapter 2: Fractions\n" + "A fraction has a numerator and a denominator. One half of a cake is a fraction. " * 8)


class FreshQuestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)

    def start(self, grade=4):
        c = Client()
        post(c, "/api/learner/start/", {"name": "Asha", "grade": grade})
        return c

    def test_only_maths_is_offered(self):
        c = self.start()
        self.assertEqual([s["key"] for s in c.get("/api/session/").json()["subjects"]], ["maths"])
        self.assertEqual(post(c, "/api/learner/subject/", {"subject": "science"}).status_code, 400)

    def test_a_learner_in_a_switched_off_subject_is_moved_to_maths(self):
        c = self.start()
        Learner.objects.update(subject="science")
        self.assertEqual(c.get("/api/learner/activity/").json()["question"]["subject"], "Maths")

    def test_questions_are_generated_and_a_new_visit_gives_a_new_one(self):
        c = self.start()
        first = c.get("/api/learner/activity/").json()["question"]
        self.assertEqual(Item.objects.get(key=first["key"]).source, Item.GENERATED)
        self.assertEqual(c.get("/api/learner/activity/").json()["question"]["key"], first["key"])    # same visit
        second = c.get("/api/learner/activity/?fresh=1").json()["question"]
        self.assertNotEqual(second["key"], first["key"])
        self.assertEqual(second["lang"], first["lang"])
        self.assertFalse(Item.objects.filter(key=first["key"]).exists())      # unused questions are cleared away
        self.assertEqual(post(c, "/api/learner/answer/", {"choice": 0, "key": first["key"]}).status_code, 409)

    def test_two_learners_get_different_questions(self):
        a, b = self.start(), self.start()
        texts = set()
        for c in (a, b):
            for _ in range(6):
                q, _r = answer_current(c)
                texts.add(Item.objects.get(key=q["key"]).text_en)
        self.assertGreater(len(texts), 6)

    def test_the_twin_question_survives_a_new_visit(self):
        c = self.start()
        firsts = [answer_current(c)[0]["key"] for _ in range(4)]
        twin = c.get("/api/learner/activity/?fresh=1").json()["question"]
        self.assertEqual(twin["key"], firsts[0])

    def test_practice_also_refreshes(self):
        c = self.start()
        finish_quick_check(c)
        post(c, "/api/learner/summary/continue/")
        a = c.get("/api/learner/activity/").json()["question"]
        b = c.get("/api/learner/activity/?fresh=1").json()["question"]
        self.assertNotEqual(a["key"], b["key"])
        self.assertEqual(a["skill_name"], b["skill_name"])


class BookAndTestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher = User.objects.create_user("t1", password="pass-word-1")
        cls.classroom = Classroom.objects.create(name="4B", code="CLASS4", teacher=cls.teacher, grade=4)
        User.objects.create_user("t2", password="pass-word-2")

    def teacher_client(self, name="t1", pw="pass-word-1"):
        c = Client()
        self.assertTrue(c.login(username=name, password=pw))
        return c

    def student(self, name="Asha"):
        c = Client()
        post(c, "/api/learner/start/", {"name": name, "code": "CLASS4", "pin": "1234", "pin_confirm": "1234"})
        return c

    def upload(self, c, name="maths.txt", data=BOOK.encode()):
        return c.post("/api/teacher/classes/CLASS4/books/", {"file": SimpleUploadedFile(name, data), "title": "Maths 4"})

    def make_test(self, c, **kw):
        data = {"title": "Unit 1", "chapters": list(Chapter.objects.values_list("pk", flat=True)), "count": 6}
        data.update(kw)
        return post(c, "/api/teacher/classes/CLASS4/tests/", data)

    def test_upload_splits_chapters_and_finds_topics(self):
        c = self.teacher_client()
        r = self.upload(c)
        self.assertEqual((r.status_code, r.json()["chapters"]), (200, 2))
        got = [(ch.title, ch.topics) for ch in Chapter.objects.all()]
        self.assertEqual(got, [("Chapter 1: Addition", ["maths.add"]), ("Chapter 2: Fractions", ["maths.frac"])])
        d = c.get("/api/teacher/classes/CLASS4/books/").json()
        self.assertEqual(d["books"][0]["title"], "Maths 4")
        pk = Chapter.objects.first().pk
        self.assertEqual(len(c.get(f"/api/teacher/classes/CLASS4/chapters/{pk}/").json()["samples"]), 1)
        url = f"/api/teacher/classes/CLASS4/chapters/{pk}/"
        self.assertEqual(post(c, url, {"topics": ["maths.sub", "maths.add"]}).status_code, 200)
        self.assertEqual(post(c, url, {"topics": ["science.body"]}).status_code, 400)

    def test_word_and_epub_files_are_read(self):
        c = self.teacher_client()
        w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        para = lambda t, s="": f"<w:p>{f'<w:pPr><w:pStyle w:val={chr(34)}{s}{chr(34)}/></w:pPr>' if s else ''}<w:r><w:t>{t}</w:t></w:r></w:p>"
        docx = io.BytesIO()
        with zipfile.ZipFile(docx, "w") as z:
            z.writestr("word/document.xml", f'<w:document xmlns:w="{w}"><w:body>' + para("Perimeter", "Heading1") +
                       para("The perimeter of a rectangle is the distance around it. " * 10) + "</w:body></w:document>")
        self.assertEqual(self.upload(c, "a.docx", docx.getvalue()).status_code, 200)
        self.assertEqual(Chapter.objects.get().topics, ["maths.geometry"])

        epub = io.BytesIO()
        with zipfile.ZipFile(epub, "w") as z:
            z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                       '<rootfiles><rootfile full-path="O/p.opf"/></rootfiles></container>')
            z.writestr("O/p.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="a" href="a.html"/>'
                       '</manifest><spine><itemref idref="a"/></spine></package>')
            z.writestr("O/a.html", "<html><body><h1>Division</h1><p>" + "We divide to share equally. " * 20 + "</p></body></html>")
        self.assertEqual(self.upload(c, "b.epub", epub.getvalue()).status_code, 200)
        self.assertEqual(Chapter.objects.get(title="Division").topics, ["maths.div"])

    def test_bad_files_are_refused_with_a_reason(self):
        c = self.teacher_client()
        for name, data in (("a.exe", b"x" * 500), ("a.pdf", b"not a pdf"), ("a.docx", b"not a zip"), ("a.txt", b"  ")):
            r = self.upload(c, name, data)
            self.assertEqual(r.status_code, 400, name)
            self.assertTrue(r.json()["error"])
        with override_settings(MAX_BOOK_MB=0):
            self.assertEqual(self.upload(c).status_code, 400)
        self.assertEqual(Book.objects.count(), 0)

    def test_only_the_class_teacher_can_use_books_tests_and_reports(self):
        owner = self.teacher_client()
        self.upload(owner)
        self.make_test(owner)
        self.student()
        learner = Learner.objects.get()
        other = self.teacher_client("t2", "pass-word-2")
        for url in ("books/", f"learners/{learner.pk}/report/", f"tests/{self.classroom.tests.get().pk}/",
                    f"chapters/{Chapter.objects.first().pk}/"):
            self.assertEqual(other.get("/api/teacher/classes/CLASS4/" + url).status_code, 404, url)
            self.assertEqual(Client().get("/api/teacher/classes/CLASS4/" + url).status_code, 401, url)
        self.assertEqual(self.upload(other).status_code, 404)

    def test_each_student_gets_the_same_blueprint_with_their_own_questions(self):
        t = self.teacher_client()
        self.upload(t)
        pk = self.make_test(t).json()["id"]
        papers = []
        for name in ("Asha", "Ravi"):
            s = self.student(name)
            self.assertEqual(s.get("/api/learner/tests/").json()["tests"][0]["title"], "Unit 1")
            paper = post(s, f"/api/learner/tests/{pk}/start/").json()
            self.assertNotIn("answer", paper["questions"][0])
            again = post(s, f"/api/learner/tests/{pk}/start/").json()          # reloading keeps the same paper
            self.assertEqual(again["questions"], paper["questions"])
            papers.append(paper)
        topics = [[q["topic"]["en"] for q in p["questions"]] for p in papers]
        self.assertEqual(topics[0], topics[1])
        self.assertEqual(len(topics[0]), 6)
        self.assertNotEqual([q["text"]["en"] for q in papers[0]["questions"]], [q["text"]["en"] for q in papers[1]["questions"]])

    def test_submitting_a_test_feeds_the_student_and_class_reports(self):
        t = self.teacher_client()
        self.upload(t)
        pk = self.make_test(t, count=8).json()["id"]
        s = self.student()
        paper = post(s, f"/api/learner/tests/{pk}/start/").json()
        answers = {}
        for q in paper["questions"]:
            item = Item.objects.get(key=q["key"])
            right = item.topic == "maths.add"          # strong in addition, weak in fractions
            wrong = next(i for i, code in enumerate(item.meta["mistakes"]) if code)
            answers[item.key] = {"choice": item.answer if right else wrong, "lang": "en"}
        url = f"/api/learner/attempts/{paper['attempt']}/submit/"
        result = post(s, url, {"answers": answers}).json()
        self.assertEqual((result["score"], result["total"], result["practise"]), (4, 8, ["Fractions"]))
        self.assertEqual(post(s, url, {"answers": answers}).status_code, 409)
        self.assertEqual(Response.objects.filter(phase="test").count(), 8)

        learner = Learner.objects.get()
        report = t.get(f"/api/teacher/classes/CLASS4/learners/{learner.pk}/report/").json()
        weak, strong = report["topics"][0], report["topics"][-1]
        self.assertEqual((weak["name"], weak["status"], strong["name"], strong["status"]),
                         ("Fractions", "needs", "Addition", "secure"))
        self.assertTrue(weak["mistakes"] and weak["mistakes"][0]["fix"])
        self.assertEqual(weak["chapters"][0]["chapter"], "Chapter 2: Fractions")
        self.assertTrue(weak["examples"] and weak["plan"]["teach"])
        self.assertIn("fractions", report["summary"])
        self.assertIsNone(weak["language"])            # all in one language, so no claim about reading
        self.assertEqual(set(learner.__class__.objects.get().state["lam"].values()), {0.0})
        self.assertEqual(report["tests"][0]["percent"], 50)
        self.assertIn("Subtraction", report["untested"])

        results = t.get(f"/api/teacher/classes/CLASS4/tests/{pk}/").json()
        self.assertEqual((results["average"], results["students"][0]["name"], results["missing"]), (50, "Asha", []))

        again = post(s, f"/api/learner/tests/{pk}/start/").json()          # a retake has new questions
        self.assertNotEqual(again["attempt"], paper["attempt"])
        self.assertFalse({q["key"] for q in again["questions"]} & set(answers))

    def test_blank_answers_count_as_wrong(self):
        t = self.teacher_client()
        pk = self.make_test(t, chapters=[], topics=["maths.mul"], count=3).json()["id"]
        s = self.student()
        paper = post(s, f"/api/learner/tests/{pk}/start/").json()
        r = post(s, f"/api/learner/attempts/{paper['attempt']}/submit/", {"answers": {}}).json()
        self.assertEqual((r["score"], r["total"]), (0, 3))
        self.assertEqual(sum(Learner.objects.get().state["n_skill"].values()), 0)

    def test_closed_tests_and_outsiders(self):
        t = self.teacher_client()
        pk = self.make_test(t, chapters=[], topics=["maths.add"]).json()["id"]
        outsider = Client()
        post(outsider, "/api/learner/start/", {"name": "Zed", "grade": 4})
        self.assertEqual(post(outsider, f"/api/learner/tests/{pk}/start/").status_code, 404)
        post(t, f"/api/teacher/classes/CLASS4/tests/{pk}/", {"open": False})
        self.assertEqual(post(self.student(), f"/api/learner/tests/{pk}/start/").status_code, 409)
        self.assertEqual(post(t, f"/api/teacher/classes/CLASS4/tests/{pk}/", {"delete": True}).status_code, 200)
        self.assertEqual(Attempt.objects.count(), 0)

    def test_test_form_is_checked(self):
        t = self.teacher_client()
        self.assertEqual(self.make_test(t, chapters=[], topics=[]).status_code, 400)
        self.assertEqual(self.make_test(t, chapters=[], topics=["maths.add"], count=99).status_code, 400)
        self.assertEqual(self.make_test(t, chapters=[], topics=["maths.add"], title=" ").status_code, 400)

    def test_the_demo_account_cannot_upload_or_set_tests(self):
        call_command("seed_demo", verbosity=0)
        c = Client()
        c.force_login(User.objects.get(username="demo_teacher"))
        self.assertEqual(c.get("/api/teacher/classes/DEMO01/books/").status_code, 200)
        self.assertEqual(post(c, "/api/teacher/classes/DEMO01/tests/", {"title": "x"}).status_code, 403)
        tests = c.get("/api/teacher/classes/DEMO01/books/").json()["tests"]
        self.assertGreater(tests[0]["done"], 0)             # the demo has a finished test to look at

    # ---- AI-written questions -------------------------------------------------
    def fake_answer(self, prompt, schema=None, system=None):
        if schema == aiquestions.VERIFY_SCHEMA:
            return {"verifications": [{"question_index": 0, "solved_answer_index": 0}]}
        good = {
            "text": {"en": "What is 2/4 in its simplest form?"},
            "options": {"en": ["1/2", "2/2", "1/4", "4/2"]},
            "answer_index": 0,
            "topic": "maths.frac",
            "difficulty": "medium",
            "explanation": "Divide both by 2.",
            "wrong_reasons": ["", "Divided only the bottom.", "Divided only the top.", "Turned it upside down."],
        }
        return {
            "questions": [
                good,
                {**good, "options": {"en": ["a", "a", "b", "c"]}},
                {**good, "answer_index": 9},
            ]
        }

    def test_long_chapters_are_cut_down_before_sending(self):
        text = "a" * 50_000 + "b" * 50_000
        got = aiquestions._excerpt(text)
        self.assertLess(len(got), aiquestions.MAX_CHAPTER_CHARS + 100)
        self.assertTrue(got.startswith("a") and got.endswith("b"))
        self.assertEqual(aiquestions._excerpt("short"), "short")

    @override_settings(GEMINI_API_KEY="test-key", AI_MODEL="gemini-3.1-flash-lite")
    def test_the_gemini_request_and_reply(self):
        reply = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": '{"questions": []}'}]}}]}
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(reply).encode())) as send:
            self.assertEqual(aiquestions._ask("hello"), {"questions": []})
        request = send.call_args.args[0]
        self.assertNotIn("test-key", request.full_url)                    # the key travels in a header only
        self.assertEqual(request.headers["X-goog-api-key"], "test-key")
        config = json.loads(request.data)["generationConfig"]
        self.assertEqual(config["thinkingConfig"], {"thinkingLevel": "minimal"})
        reply["candidates"][0]["finishReason"] = "MAX_TOKENS"
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(reply).encode())):
            with self.assertRaises(aiquestions.AIError):
                aiquestions._ask("hello")

    def test_ai_questions_are_off_without_a_key(self):
        t = self.teacher_client()
        self.upload(t)
        url = f"/api/teacher/classes/CLASS4/chapters/{Chapter.objects.first().pk}/generate/"
        with override_settings(AI_QUESTIONS=False):
            self.assertEqual(post(t, url, {"count": 3}).status_code, 409)

    @override_settings(AI_QUESTIONS=True)
    def test_ai_questions_wait_for_the_teacher_then_join_tests(self):
        t = self.teacher_client()
        self.upload(t)
        ch = Chapter.objects.get(number=2)
        with mock.patch.object(aiquestions, "_ask", self.fake_answer):
            r = post(t, f"/api/teacher/classes/CLASS4/chapters/{ch.pk}/generate/", {"count": 3})
        self.assertEqual(r.json()["n"], 1)                     # the two broken questions are dropped
        item = Item.objects.get(source=Item.BOOK)
        self.assertFalse(item.approved)
        pk = self.make_test(t, chapters=[ch.pk], count=4, use_book=True).json()["id"]
        self.assertFalse(any(s.get("book") for s in self.classroom.tests.get(pk=pk).blueprint))
        post(t, f"/api/teacher/classes/CLASS4/questions/{item.key}/", {"action": "approve"})
        pk = self.make_test(t, chapters=[ch.pk], count=4, use_book=True).json()["id"]
        s = self.student()
        paper = post(s, f"/api/learner/tests/{pk}/start/").json()
        self.assertIn(item.key, [q["key"] for q in paper["questions"]])
        answers = {item.key: {"choice": 1, "lang": "kn"}}      # no Kannada text, so it is recorded as English
        r = post(s, f"/api/learner/attempts/{paper['attempt']}/submit/", {"answers": answers})
        self.assertEqual(r.status_code, 200)
        learner = Learner.objects.get()
        report = t.get(f"/api/teacher/classes/CLASS4/learners/{learner.pk}/report/").json()
        examples = [e for row in report["topics"] for e in row["examples"]]
        self.assertIn("Divided only the bottom.", [e["why"] for e in examples])
        self.assertTrue(report["ai_questions"])
        # practice never uses book questions, and deleting the book keeps answered ones
        self.assertEqual(services.make_item("maths.frac", 4, 3).source, Item.GENERATED)
        post(t, f"/api/teacher/classes/CLASS4/books/{ch.book_id}/delete/")
        self.assertTrue(Item.objects.filter(key=item.key).exists())
