"""Tests for student self-tests, teacher all-tests view, and online TTS endpoint."""
import io
import json
import urllib.error
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from .models import Attempt, Classroom, Item, Learner, Response, Test
from .tests import post

User = get_user_model()


class SelfTestAndTeacherTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher = User.objects.create_user("teacher1", password="pw-1")
        cls.teacher2 = User.objects.create_user("teacher2", password="pw-2")
        cls.classroom = Classroom.objects.create(name="Grade 4 Math", code="M401", teacher=cls.teacher, grade=4)
        cls.classroom2 = Classroom.objects.create(name="Grade 5 Math", code="M501", teacher=cls.teacher2, grade=5)

    def setUp(self):
        cache.clear()

    def start_learner(self, name="Asha", code=None, grade=4):
        c = Client()
        data = {"name": name, "grade": grade}
        if code:
            data["code"] = code
        post(c, "/api/learner/start/", data)
        return c

    def teacher_client(self, username="teacher1", pw="pw-1"):
        c = Client()
        self.assertTrue(c.login(username=username, password=pw))
        return c

    def test_model_validation_enforces_classroom_or_learner(self):
        t_both_empty = Test(title="Orphan Test")
        with self.assertRaises(ValidationError):
            t_both_empty.clean()

        l = Learner.objects.create(name="Solo", grade=3)
        t_learner = Test(title="Solo Self Test", learner=l)
        t_learner.clean()  # should not raise

        t_class = Test(title="Class Test", classroom=self.classroom)
        t_class.clean()  # should not raise

    def test_learner_without_classroom_can_create_and_take_self_test(self):
        c = self.start_learner(name="SoloStudent", grade=4)
        learner = Learner.objects.get(name="SoloStudent")
        self.assertIsNone(learner.classroom)

        # Validation: empty topics should fail with 400
        r_empty = post(c, "/api/learner/self-tests/", {"topics": [], "count": 5})
        self.assertEqual(r_empty.status_code, 400)

        # Validation: topics outside grade level (e.g. maths.percent for grade 4) should fail with 400
        r_unsuitable = post(c, "/api/learner/self-tests/", {"topics": ["maths.percent"], "count": 5})
        self.assertEqual(r_unsuitable.status_code, 400)

        # Create self-test
        r = post(c, "/api/learner/self-tests/", {"topics": ["maths.add", "maths.sub"], "count": 5})
        self.assertEqual(r.status_code, 200)
        test_id = r.json()["test_id"]

        test_obj = Test.objects.get(pk=test_id)
        self.assertEqual(test_obj.learner, learner)
        self.assertIsNone(test_obj.classroom)
        self.assertEqual(len(test_obj.blueprint), 5)

        # Starts test
        start_r = post(c, f"/api/learner/tests/{test_id}/start/")
        self.assertEqual(start_r.status_code, 200)
        paper = start_r.json()
        self.assertEqual(len(paper["questions"]), 5)

        # Submit answers
        answers = {q["key"]: {"choice": 0, "lang": "en"} for q in paper["questions"]}
        sub_r = post(c, f"/api/learner/attempts/{paper['attempt']}/submit/", {"answers": answers})
        self.assertEqual(sub_r.status_code, 200)
        res = sub_r.json()
        self.assertEqual(res["total"], 5)

    def test_fresh_questions_on_each_start_avoids_seen_texts(self):
        c = self.start_learner(name="FreshLearner", grade=4)
        # Test 1
        r1 = post(c, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5})
        paper1 = post(c, f"/api/learner/tests/{r1.json()['test_id']}/start/").json()
        keys1 = [q["key"] for q in paper1["questions"]]
        texts1 = {Item.objects.get(key=k).text_en for k in keys1}

        # Submit test 1
        answers1 = {k: {"choice": 0, "lang": "en"} for k in keys1}
        post(c, f"/api/learner/attempts/{paper1['attempt']}/submit/", {"answers": answers1})

        # Test 2
        r2 = post(c, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5})
        paper2 = post(c, f"/api/learner/tests/{r2.json()['test_id']}/start/").json()
        keys2 = [q["key"] for q in paper2["questions"]]
        texts2 = {Item.objects.get(key=k).text_en for k in keys2}

        # The questions generated are fresh items and avoid seen texts
        self.assertEqual(len(set(keys1).intersection(set(keys2))), 0)
        self.assertEqual(len(texts1.intersection(texts2)), 0)

    def test_resuming_unfinished_self_test_does_not_duplicate(self):
        c = self.start_learner(name="Resumer", grade=4)
        learner = Learner.objects.get(name="Resumer")

        # Create self test 1
        r1 = post(c, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5})
        test_id_1 = r1.json()["test_id"]

        # Call again with the same topics without answering -> resumes the same unfinished test
        r2 = post(c, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5})
        test_id_2 = r2.json()["test_id"]
        self.assertEqual(test_id_1, test_id_2)

        # Start an attempt
        start_r = post(c, f"/api/learner/tests/{test_id_1}/start/")
        attempt_id = start_r.json()["attempt"]
        paper_keys = [q["key"] for q in start_r.json()["questions"]]

        # Starting again without submitting resumes the same attempt
        start_r2 = post(c, f"/api/learner/tests/{test_id_1}/start/")
        self.assertEqual(start_r2.json()["attempt"], attempt_id)

        # Now start a new self-test with different topics -> deletes never-answered leftover and cleans its generated items
        r3 = post(c, "/api/learner/self-tests/", {"topics": ["maths.sub"], "count": 5})
        test_id_3 = r3.json()["test_id"]
        self.assertNotEqual(test_id_1, test_id_3)
        self.assertFalse(Test.objects.filter(pk=test_id_1).exists())
        # Unanswered items from leftover test are deleted
        for k in paper_keys:
            self.assertFalse(Item.objects.filter(key=k).exists())

    def test_access_rules_other_learner_or_teacher_cannot_access_self_test(self):
        c1 = self.start_learner(name="Learner1", grade=4)
        c2 = self.start_learner(name="Learner2", grade=4)
        t = self.teacher_client()

        r = post(c1, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5})
        test_id = r.json()["test_id"]

        # Other learner cannot start
        r_other_start = post(c2, f"/api/learner/tests/{test_id}/start/")
        self.assertEqual(r_other_start.status_code, 404)

        # Teacher cannot start or see in class tests
        r_teacher_start = post(t, f"/api/learner/tests/{test_id}/start/")
        self.assertEqual(r_teacher_start.status_code, 401)  # teachers don't have learner session

        # Teacher's test lists do not contain this self-test
        r_all_tests = t.get("/api/teacher/tests/")
        self.assertEqual(r_all_tests.status_code, 200)
        test_ids_in_teacher_view = [x["id"] for x in r_all_tests.json()["tests"]]
        self.assertNotIn(test_id, test_ids_in_teacher_view)

        # Check learner's tests endpoint
        c1_class_tests = c1.get("/api/learner/tests/").json()["tests"]
        # Self-test shows in learner's tests endpoint with is_self: True
        self_test_entry = next((item for item in c1_class_tests if item["id"] == test_id), None)
        self.assertIsNotNone(self_test_entry)
        self.assertTrue(self_test_entry["is_self"])

        # But for Learner 2, it does not appear
        c2_class_tests = c2.get("/api/learner/tests/").json()["tests"]
        self.assertNotIn(test_id, [item["id"] for item in c2_class_tests])

    def test_teacher_tests_overview_and_topic_test_creation(self):
        t = self.teacher_client()
        overview = t.get("/api/teacher/tests/").json()
        self.assertEqual(len(overview["classes"]), 1)
        self.assertEqual(overview["classes"][0]["code"], "M401")
        self.assertTrue(len(overview["classes"][0]["topics"]) > 0)

        # Create topic test for class
        topics = [overview["classes"][0]["topics"][0]["key"]]
        create_r = post(t, f"/api/teacher/classes/M401/tests/", {
            "title": "Topic Test 1",
            "topics": topics,
            "count": 5,
        })
        self.assertEqual(create_r.status_code, 200)
        new_test_id = create_r.json()["id"]

        test_obj = Test.objects.get(pk=new_test_id)
        self.assertEqual(test_obj.classroom, self.classroom)
        self.assertEqual(len(test_obj.blueprint), 5)


class TtsEndpointTests(TestCase):
    def setUp(self):
        cache.clear()

    def start_learner(self):
        c = Client()
        post(c, "/api/learner/start/", {"name": "AudioStudent", "grade": 3})
        return c

    def test_tts_disabled_setting_returns_404(self):
        c = self.start_learner()
        with override_settings(ONLINE_TTS=False):
            r = c.get("/api/tts/?lang=kn&text=Namaskara")
            self.assertEqual(r.status_code, 404)

    def test_tts_requires_authentication(self):
        anon = Client()
        r = anon.get("/api/tts/?lang=kn&text=Namaskara")
        self.assertEqual(r.status_code, 401)

    def test_tts_parameter_validation(self):
        c = self.start_learner()

        # Missing or invalid lang
        self.assertEqual(c.get("/api/tts/?text=Hello").status_code, 400)
        self.assertEqual(c.get("/api/tts/?lang=fr&text=Hello").status_code, 400)

        # Empty text or whitespace only
        self.assertEqual(c.get("/api/tts/?lang=en&text=").status_code, 400)
        self.assertEqual(c.get("/api/tts/?lang=en&text=%20%20").status_code, 400)

        # Text exceeding 200 chars
        too_long = "a" * 201
        self.assertEqual(c.get(f"/api/tts/?lang=en&text={too_long}").status_code, 400)

    @override_settings(ONLINE_TTS=True)
    def test_tts_success_caching_and_upstream_handling(self):
        c = self.start_learner()
        fake_mp3 = b"\xff\xfb\x90\x00" + b"fake-audio-bytes"

        # Mock urllib.request.urlopen for successful response
        mock_response = mock.MagicMock()
        mock_response.status = 200
        mock_response.headers.get.return_value = "audio/mpeg"
        mock_response.read.return_value = fake_mp3
        mock_response.__enter__.return_value = mock_response

        with mock.patch("urllib.request.urlopen", return_value=mock_response) as mock_urlopen:
            # First request: fetches from upstream
            r1 = c.get("/api/tts/?lang=kn&text=Namaste")
            self.assertEqual(r1.status_code, 200)
            self.assertEqual(r1["Content-Type"], "audio/mpeg")
            self.assertEqual(r1["Cache-Control"], "private, max-age=86400")
            self.assertEqual(r1.content, fake_mp3)
            self.assertEqual(mock_urlopen.call_count, 1)

            # Second request: served from cache (urlopen not called again, retains Cache-Control)
            r2 = c.get("/api/tts/?lang=kn&text=Namaste")
            self.assertEqual(r2.status_code, 200)
            self.assertEqual(r2["Cache-Control"], "private, max-age=86400")
            self.assertEqual(r2.content, fake_mp3)
            self.assertEqual(mock_urlopen.call_count, 1)

    @override_settings(ONLINE_TTS=True)
    def test_tts_upstream_failure_returns_502(self):
        c = self.start_learner()

        # Upstream network error
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Connection refused")):
            r = c.get("/api/tts/?lang=kn&text=ErrorTest")
            self.assertEqual(r.status_code, 502)

        # Upstream non-audio response
        bad_response = mock.MagicMock()
        bad_response.status = 200
        bad_response.headers.get.return_value = "text/html"
        bad_response.read.return_value = b"<html>blocked</html>"
        bad_response.__enter__.return_value = bad_response

        with mock.patch("urllib.request.urlopen", return_value=bad_response):
            r = c.get("/api/tts/?lang=kn&text=ErrorTest2")
            self.assertEqual(r.status_code, 502)

    @override_settings(ONLINE_TTS=True)
    def test_tts_rate_limiting_counts_every_upstream_attempt(self):
        c = self.start_learner()
        # Mock upstream failures to verify failing attempts are counted
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Fail")):
            # Make 120 unique failing requests to consume limit
            for i in range(120):
                r = c.get(f"/api/tts/?lang=kn&text=Text{i}")
                self.assertEqual(r.status_code, 502)

            # 121st request should be rate-limited even though upstream was failing
            r_blocked = c.get("/api/tts/?lang=kn&text=Text121")
            self.assertEqual(r_blocked.status_code, 429)
