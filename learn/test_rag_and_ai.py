"""Comprehensive tests for RAG, language grounding, AI question generation and verification."""
import io
import json
import os
import tempfile
import unicodedata
import urllib.error
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from engine.lang_corpus import get_glossary_terms, get_grounding_examples
from learn import aiquestions, rag, testing
from learn.models import Book, BookChunk, Chapter, Classroom, Item, Learner, Test
from learn.tests import post

User = get_user_model()


class RagAndGroundingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher1 = User.objects.create_user("t_rag1", password="pw1")
        cls.teacher2 = User.objects.create_user("t_rag2", password="pw2")
        cls.class1 = Classroom.objects.create(name="Class 4A", code="C4A001", teacher=cls.teacher1, grade=4)
        cls.class2 = Classroom.objects.create(name="Class 4B", code="C4B001", teacher=cls.teacher2, grade=4)

        cls.book1 = Book.objects.create(classroom=cls.class1, title="Maths 4", filename="maths4.txt")
        cls.ch1 = Chapter.objects.create(
            book=cls.book1, number=1, title="Addition and Subtraction",
            text="Addition is putting things together. Find the sum of 25 and 35. Ram has 10 apples. " * 30 +
                 "\n\nSubtraction means taking away. Sita gives away 5 pencils. How many are left? " * 30,
            topics=["maths.add", "maths.sub"],
        )

        cls.book2 = Book.objects.create(classroom=cls.class2, title="Science 4", filename="sci4.txt")
        cls.ch2 = Chapter.objects.create(
            book=cls.book2, number=1, title="Plants and Animals",
            text="Plants have green leaves and need sunlight to grow. Animals eat food. " * 40,
            topics=["science.plants"],
        )

    def test_chunking_size_boundaries_and_danda(self):
        sample = (
            "पहला वाक्य यहाँ समाप्त होता है। दूसरा वाक्य यहाँ है। "
            "तीसरा वाक्य बहुत बड़ा है और इसमें कई शब्द हैं॥ "
            "चौथा वाक्य भी है। "
        ) * 15
        chunks = rag.chunk_text(sample, target_size=900, overlap=150)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            # Chunks are around target size
            self.assertLessEqual(len(c), 1400)
            self.assertGreater(len(c), 100)

        # Short text yields 1 chunk
        short = "This is a short chapter text."
        self.assertEqual(rag.chunk_text(short), [short])

    def test_devanagari_and_kannada_tokenisation(self):
        hi_text = "सीता के पास 5 पेंसिलें हैं। उसने 2 जोड़ दीं।"
        hi_toks = rag.tokenize(hi_text)
        self.assertIn("सीता", hi_toks)
        self.assertIn("पेंसिलें", hi_toks)
        self.assertIn("5", hi_toks)
        # Verify combining marks stay attached
        self.assertTrue(all(not unicodedata.category(t[0]).startswith("M") for t in hi_toks))

        kn_text = "ರಾಮು ಬಳಿ ೧೦ ಮಾವಿನ ಹಣ್ಣುಗಳಿವೆ."
        kn_toks = rag.tokenize(kn_text)
        self.assertIn("ರಾಮು", kn_toks)
        self.assertIn("ಮಾವಿನ", kn_toks)
        self.assertIn("ಹಣ್ಣುಗಳಿವೆ", kn_toks)

    def test_retrieval_ranking_and_teacher_isolation(self):
        rag.ensure_chunks(self.ch1)
        rag.ensure_chunks(self.ch2)

        # Retrieval for class 1
        results1 = rag.retrieve_passages(self.class1, query="addition sum apples", top_k=3)
        self.assertTrue(len(results1) > 0)
        # All results must belong to class 1
        for chunk in results1:
            self.assertEqual(chunk.chapter.book.classroom_id, self.class1.id)
            self.assertNotEqual(chunk.chapter.book.classroom_id, self.class2.id)

        # Retrieval for class 2
        results2 = rag.retrieve_passages(self.class2, query="plants leaves", top_k=3)
        self.assertTrue(len(results2) > 0)
        for chunk in results2:
            self.assertEqual(chunk.chapter.book.classroom_id, self.class2.id)
            self.assertNotEqual(chunk.chapter.book.classroom_id, self.class1.id)

    def test_embedding_fallback_to_bm25_on_network_error(self):
        rag.ensure_chunks(self.ch1)
        with override_settings(GEMINI_API_KEY="test-key"):
            with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network down")):
                # Should not raise; falls back silently to BM25
                results = rag.retrieve_passages(self.class1, query="apples", top_k=2)
                self.assertTrue(len(results) > 0)

    def test_language_grounding_corpus(self):
        examples = get_grounding_examples(["maths.add", "maths.sub"], grade=4, count=2)
        self.assertEqual(len(examples), 2)
        for ex in examples:
            self.assertIn("en", ex)
            self.assertIn("hi", ex)
            self.assertIn("kn", ex)
            self.assertEqual(len(ex["en"]["options"]), 4)

        terms = get_glossary_terms(["maths.add"])
        self.assertTrue(len(terms) > 0)
        self.assertEqual(terms[0]["en"], "add")


class AiQuestionValidationAndVerificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        cls.teacher = User.objects.create_user("t_ai", password="pw")
        cls.classroom = Classroom.objects.create(name="Class 4", code="C40001", teacher=cls.teacher, grade=4)
        cls.book = Book.objects.create(classroom=cls.classroom, title="Maths Book", filename="maths.txt")
        cls.chapter = Chapter.objects.create(
            book=cls.book, number=1, title="Chapter 1", text="Sample textbook text for RAG. " * 50,
            topics=["maths.add"],
        )

    def teacher_client(self):
        c = Client()
        c.login(username="t_ai", password="pw")
        return c

    def test_validator_options_count_and_distinctness(self):
        good = {
            "topic": "maths.add",
            "difficulty": "medium",
            "passage_ids": [],
            "answer_index": 0,
            "wrong_reasons": ["", "subtracted", "off by 1", "added wrong"],
            "explanation": "Add 10 and 20.",
            "text": {"en": "What is 10 + 20?"},
            "options": {"en": ["30", "10", "29", "40"]},
        }
        cleaned, err = aiquestions.validate_question(good, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        self.assertIsNone(err)

        # Duplicate options rejected
        bad_opts = {**good, "options": {"en": ["30", "30", "20", "10"]}}
        cleaned, err = aiquestions.validate_question(bad_opts, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNone(cleaned)
        self.assertEqual(err, "invalid_english_options")

    def test_validator_script_and_cross_script_leakage(self):
        # Kannada character leaked into Hindi options
        leaked = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 10 + 20?", "hi": "१० + २० ಎಷ್ಟು?", "kn": "೧೦ + ೨೦ ಎಷ್ಟು?"},
            "options": {
                "en": ["30", "10", "29", "40"],
                "hi": ["३०", "१०", "೨೯", "४०"],  # '೨೯' is Kannada leaked into Hindi!
                "kn": ["೩೦", "೧೦", "೨೯", "೪೦"],
            },
        }
        cleaned, err = aiquestions.validate_question(leaked, valid_passage_ids=set(), existing_texts=[])
        # Entire question is NOT dropped; invalid Hindi is dropped while English and Kannada are preserved
        self.assertIsNotNone(cleaned)
        self.assertEqual(cleaned["text"]["en"], "What is 10 + 20?")
        self.assertNotIn("hi", cleaned["text"])
        self.assertEqual(cleaned["text"]["kn"], "೧೦ + ೨೦ ಎಷ್ಟು?")

    def test_validator_digit_multiset_mismatch(self):
        mismatched_digits = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 10 + 20?", "hi": "१५ + २५ कितना होता है?"},  # 15+25 instead of 10+20!
            "options": {
                "en": ["30", "10", "29", "40"],
                "hi": ["४०", "२०", "३९", "५०"],
            },
        }
        cleaned, err = aiquestions.validate_question(mismatched_digits, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        # Hindi dropped due to digit multiset mismatch
        self.assertNotIn("hi", cleaned["text"])

    def test_validator_passage_id_constraint(self):
        q = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [99], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 10 + 20?"}, "options": {"en": ["30", "10", "29", "40"]},
        }
        # When passages 1 and 2 were sent, passage 99 is invalid
        cleaned, err = aiquestions.validate_question(q, valid_passage_ids={1, 2}, existing_texts=[])
        self.assertIsNone(cleaned)
        self.assertEqual(err, "invalid_passage_ids")

    def test_arithmetic_code_verifier(self):
        # Marked answer 1 is "10" but 25 + 15 = 40 (which is option 0)
        wrong_mark = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 1,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 25 + 15?"}, "options": {"en": ["40", "10", "25", "50"]},
        }
        cleaned, err = aiquestions.validate_question(wrong_mark, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNone(cleaned)
        self.assertEqual(err, "code_arithmetic_mismatch")

        # Comma grouping "1,234 + 5" with marked option "1,239" passes
        comma_grouped = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "Calculate 1,234 + 5."}, "options": {"en": ["1,239", "1,230", "1,240", "1,200"]},
        }
        cleaned, err = aiquestions.validate_question(comma_grouped, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        self.assertIn("arithmetic", cleaned["_checks_passed"])

        # "What is 25 + 34?" whose options do not contain 59 fails
        missing_result = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 25 + 34?"}, "options": {"en": ["10", "20", "30", "40"]},
        }
        cleaned, err = aiquestions.validate_question(missing_result, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNone(cleaned)
        self.assertEqual(err, "code_arithmetic_mismatch")

        # Longer expression "12 + 5 + 3" does not apply arithmetic check and is not falsely rejected
        longer_expr = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 12 + 5 + 3?"}, "options": {"en": ["20", "17", "15", "25"]},
        }
        cleaned, err = aiquestions.validate_question(longer_expr, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        self.assertNotIn("arithmetic", cleaned["_checks_passed"])

    def test_validator_equal_digit_multisets_when_english_has_no_digits(self):
        # English has no digits, but Hindi has digits -> Hindi must be dropped
        no_digits_en = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "Which operation combines two numbers?", "hi": "कौन सी क्रिया ५ और १० को जोड़ती है?"},
            "options": {
                "en": ["Addition", "Subtraction", "Multiplication", "Division"],
                "hi": ["जोड़", "घटाव", "गुणा", "भाग"],
            },
        }
        cleaned, err = aiquestions.validate_question(no_digits_en, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        self.assertNotIn("hi", cleaned["text"])

    def test_validator_target_script_in_question_text_itself(self):
        # Question text is English, only options have Devanagari -> Hindi must be dropped
        text_not_devanagari = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 10 + 20?", "hi": "What is 10 + 20?"},
            "options": {
                "en": ["30", "10", "29", "40"],
                "hi": ["३०", "१०", "२९", "४०"],
            },
        }
        cleaned, err = aiquestions.validate_question(text_not_devanagari, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNotNone(cleaned)
        self.assertNotIn("hi", cleaned["text"])

    def test_validator_no_passages_sent_requires_empty_passage_ids(self):
        q = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [1], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "What is 10 + 20?"}, "options": {"en": ["30", "10", "29", "40"]},
        }
        # With valid_passage_ids empty, non-empty passage_ids must be rejected
        cleaned, err = aiquestions.validate_question(q, valid_passage_ids=set(), existing_texts=[])
        self.assertIsNone(cleaned)
        self.assertEqual(err, "invalid_passage_ids")

    def test_verifier_fails_closed(self):
        cand = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test",
            "text": {"en": "Word problem about baskets"}, "options": {"en": ["A", "B", "C", "D"]},
        }
        # 1. Error in verifier call raises AIError (fails closed, saves nothing)
        with mock.patch.object(aiquestions, "_ask", side_effect=RuntimeError("API error")):
            with self.assertRaises(aiquestions.AIError):
                aiquestions._verify_with_model([cand])

        # 2. Reply without "verifications" raises AIError
        with mock.patch.object(aiquestions, "_ask", return_value={"wrong_key": []}):
            with self.assertRaises(aiquestions.AIError):
                aiquestions._verify_with_model([cand])

        # 3. Question without a verdict is discarded
        with mock.patch.object(aiquestions, "_ask", return_value={"verifications": []}):
            verified = aiquestions._verify_with_model([cand])
            self.assertEqual(len(verified), 0)

        # 4. Question where verifier disagrees is discarded
        verify_reply = {"verifications": [{"question_index": 0, "solved_answer_index": 2}]}
        with mock.patch.object(aiquestions, "_ask", return_value=verify_reply):
            verified = aiquestions._verify_with_model([cand])
            self.assertEqual(len(verified), 0)

        # 5. Question where verifier agrees is kept
        agree_reply = {"verifications": [{"question_index": 0, "solved_answer_index": 0}]}
        with mock.patch.object(aiquestions, "_ask", return_value=agree_reply):
            verified = aiquestions._verify_with_model([cand])
            self.assertEqual(len(verified), 1)

    def test_check_arithmetic_edge_cases(self):
        """_check_arithmetic applies only when the question simply asks for the value of two whole non-negative numbers."""
        # 1. Decimal numbers: "What is 2.5 + 1?" should NOT apply arithmetic check and NOT reject
        valid, applied = aiquestions._check_arithmetic("What is 2.5 + 1?", ["3.5", "1", "2", "3"], 0)
        self.assertTrue(valid)
        self.assertFalse(applied)

        # 2. Negative numbers: "What is -3 + 5?" should NOT apply
        valid, applied = aiquestions._check_arithmetic("What is -3 + 5?", ["2", "1", "0", "-2"], 0)
        self.assertTrue(valid)
        self.assertFalse(applied)

        # 3. Ranges: "The temperature is 10-12 degrees." should NOT apply
        valid, applied = aiquestions._check_arithmetic("The temperature is 10-12 degrees.", ["10", "11", "12", "13"], 1)
        self.assertTrue(valid)
        self.assertFalse(applied)

        # 4. Fractions: "What is 3/4 of 20?" should NOT apply
        valid, applied = aiquestions._check_arithmetic("What is 3/4 of 20?", ["15", "10", "5", "20"], 0)
        self.assertTrue(valid)
        self.assertFalse(applied)

        # 5. Pure two non-negative integers simply asking for value: applies!
        valid, applied = aiquestions._check_arithmetic("What is 25 + 34?", ["59", "58", "60", "50"], 0)
        self.assertTrue(valid)
        self.assertTrue(applied)

        # Wrong answer on valid simple arithmetic: rejects
        valid, applied = aiquestions._check_arithmetic("What is 25 + 34?", ["59", "58", "60", "50"], 1)
        self.assertFalse(valid)
        self.assertTrue(applied)

    def test_ensure_chunks_rebuilds_on_text_change(self):
        ch = Chapter.objects.create(
            book=self.book, number=99, title="Changing Chapter", text="Original text for chunking. " * 30,
            topics=["maths.add"],
        )
        rag.ensure_chunks(ch)
        self.assertEqual(ch.chunks.count(), 1)
        chunk = ch.chunks.first()
        chunk.embedding = [0.1, 0.2, 0.3]
        chunk.save()

        # Unchanged text keeps chunk and embedding
        rag.ensure_chunks(ch)
        chunk.refresh_from_db()
        self.assertEqual(chunk.embedding, [0.1, 0.2, 0.3])

        # Text changes -> chunks rebuilt and stale embedding dropped
        ch.text = "Completely new modified chapter content. " * 30
        ch.save()
        rag.ensure_chunks(ch)
        new_chunk = ch.chunks.first()
        self.assertIn("Completely new modified", new_chunk.text)
        self.assertIsNone(new_chunk.embedding)

    def test_class_ai_generate_validation_rules(self):
        t = self.teacher_client()
        url = f"/api/teacher/classes/{self.classroom.code}/ai/generate/"

        # Unknown or unsuitable topic -> 400
        r_bad_topic = post(t, url, {"topics": ["maths.unknown_topic"], "count": 2})
        self.assertEqual(r_bad_topic.status_code, 400)

        # Chapter id not belonging to class -> 404
        r_bad_chap = post(t, url, {"chapter": 99999, "count": 2})
        self.assertEqual(r_bad_chap.status_code, 404)

    def test_embed_model_in_env_file_settings(self):
        from django.conf import settings
        self.assertIn("EMBED_MODEL", settings.ENV_FILE_SETTINGS)

    def test_testing_pool_and_topic_isolation(self):
        # Create an approved AI question of topic maths.mul
        mult_item = Item.objects.create(
            key="book.test.mul1", subject="maths", topic="maths.mul",
            grade_min=4, grade_max=4, difficulty=0.0,
            text_en="Multiplication item?", options={"en": ["1", "2", "3", "4"]}, answer=0,
            source=Item.BOOK, classroom=self.classroom, approved=True,
        )

        t = self.teacher_client()
        # 1. Test created WITHOUT include_ai does NOT include mult_item
        r_no_ai = post(t, f"/api/teacher/classes/{self.classroom.code}/tests/", {
            "title": "No AI Test",
            "topics": ["maths.mul"],
            "count": 4,
            "include_ai": False,
        })
        self.assertEqual(r_no_ai.status_code, 200)
        test_no_ai_id = r_no_ai.json()["id"]

        s = Client()
        post(s, "/api/learner/start/", {"name": "TestStudentPool", "code": self.classroom.code, "grade": 4, "pin": "1234", "pin_confirm": "1234"})
        paper_no_ai = post(s, f"/api/learner/tests/{test_no_ai_id}/start/").json()
        self.assertNotIn(mult_item.key, [q["key"] for q in paper_no_ai["questions"]])

        # 2. Test created for topic maths.add with include_ai does NOT take mult_item
        r_add_ai = post(t, f"/api/teacher/classes/{self.classroom.code}/tests/", {
            "title": "Add AI Test",
            "topics": ["maths.add"],
            "count": 4,
            "include_ai": True,
        })
        test_add_id = r_add_ai.json()["id"]
        paper_add = post(s, f"/api/learner/tests/{test_add_id}/start/").json()
        self.assertNotIn(mult_item.key, [q["key"] for q in paper_add["questions"]])

    def test_review_permissions_and_unapproved_listing(self):
        t1 = self.teacher_client()
        # Create unapproved item for classroom
        item = Item.objects.create(
            key="book.test.review1", subject="maths", topic="maths.add",
            grade_min=4, grade_max=4, difficulty=0.0,
            text_en="Review question?", options={"en": ["1", "2", "3", "4"]}, answer=0,
            source=Item.BOOK, classroom=self.classroom, approved=False,
        )

        # Teacher 2 cannot review teacher 1's questions
        t2_user = User.objects.create_user("t2_other", password="pw2")
        t2 = Client()
        t2.login(username="t2_other", password="pw2")
        r_other = post(t2, f"/api/teacher/classes/{self.classroom.code}/questions/{item.key}/", {"action": "approve"})
        self.assertEqual(r_other.status_code, 404)

        # Teacher 1 approves question
        r_appr = post(t1, f"/api/teacher/classes/{self.classroom.code}/questions/{item.key}/", {"action": "approve"})
        self.assertEqual(r_appr.status_code, 200)
        item.refresh_from_db()
        self.assertTrue(item.approved)

        # Teacher 1 deletes question
        r_del = post(t1, f"/api/teacher/classes/{self.classroom.code}/questions/{item.key}/", {"action": "delete"})
        self.assertEqual(r_del.status_code, 200)
        self.assertFalse(Item.objects.filter(key=item.key).exists())

    def test_topic_test_includes_approved_ai_questions(self):
        # Create an approved AI question for this class
        ai_item = Item.objects.create(
            key="book.test.approved1", subject="maths", topic="maths.add",
            grade_min=4, grade_max=4, difficulty=0.0,
            text_en="Approved AI question?", options={"en": ["1", "2", "3", "4"]}, answer=0,
            source=Item.BOOK, classroom=self.classroom, approved=True,
        )
        t = self.teacher_client()
        # Create test with include_ai: True
        r = post(t, f"/api/teacher/classes/{self.classroom.code}/tests/", {
            "title": "AI Included Test",
            "topics": ["maths.add"],
            "count": 5,
            "include_ai": True,
        })
        self.assertEqual(r.status_code, 200)
        test_id = r.json()["id"]

        # Learner starts attempt
        s = Client()
        post(s, "/api/learner/start/", {"name": "TestStudent", "code": self.classroom.code, "grade": 4, "pin": "1234", "pin_confirm": "1234"})
        paper = post(s, f"/api/learner/tests/{test_id}/start/").json()
        keys = [q["key"] for q in paper["questions"]]
        self.assertIn(ai_item.key, keys)

        # Self-tests never include AI questions
        s2 = Client()
        post(s2, "/api/learner/start/", {"name": "SoloStudent", "grade": 4})
        self_test_res = post(s2, "/api/learner/self-tests/", {"topics": ["maths.add"], "count": 5}).json()
        self_paper = post(s2, f"/api/learner/tests/{self_test_res['test_id']}/start/").json()
        self.assertNotIn(ai_item.key, [q["key"] for q in self_paper["questions"]])


    def test_full_passage_stored_and_dropped_language_reported(self):
        long_passage = "A" * 500  # More than 200 chars
        raw_q = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [1], "answer_index": 0,
            "wrong_reasons": ["", "", "", ""], "explanation": "test explanation",
            "text": {"en": "Which shape has three sides?", "hi": "Invalid Hindi with English text"},
            "options": {"en": ["Triangle", "Square", "Circle", "Pentagon"], "hi": ["Triangle", "Square", "Circle", "Pentagon"]},
        }
        with override_settings(AI_QUESTIONS=True, GEMINI_API_KEY="test-key"):
            with mock.patch("learn.rag.retrieve_passages") as mock_rag:
                mock_chunk = mock.MagicMock()
                mock_chunk.text = long_passage
                mock_rag.return_value = [mock_chunk]

                def fake_ask(prompt, schema=None, system=None):
                    if schema == aiquestions.VERIFY_SCHEMA:
                        return {"verifications": [{"question_index": 0, "solved_answer_index": 0}]}
                    return {"questions": [raw_q]}

                with mock.patch.object(aiquestions, "_ask", side_effect=fake_ask):
                    items, note = aiquestions.generate(target=self.classroom, count=1, langs=["en", "hi"])

                self.assertEqual(len(items), 1)
                saved_item = items[0]
                # Stored passage is full 500 chars, not truncated to 200
                self.assertEqual(len(saved_item.meta["passage_text"][0]), 500)
                # Note reports dropped Hindi translation
                self.assertIn("Hindi", note)
                # Checks passed includes passage_grounding and verifier_agreed, but not arithmetic (didn't apply)
                self.assertIn("passage_grounding", saved_item.meta["checks_passed"])
                self.assertIn("verifier_agreed", saved_item.meta["checks_passed"])
                self.assertNotIn("arithmetic", saved_item.meta["checks_passed"])

    def test_item_classroom_cascades_on_delete(self):
        new_class = Classroom.objects.create(name="Temp Class", code="TMP001", teacher=self.teacher, grade=4)
        item = Item.objects.create(
            key="book.test.cascade", subject="maths", topic="maths.add",
            grade_min=4, grade_max=4, difficulty=0.0,
            text_en="Cascade test?", options={"en": ["1", "2", "3", "4"]}, answer=0,
            source=Item.BOOK, classroom=new_class, approved=False,
        )
        self.assertTrue(Item.objects.filter(key=item.key).exists())
        new_class.delete()
        self.assertFalse(Item.objects.filter(key=item.key).exists())

    def test_retrieve_passages_mode_bm25_and_hybrid(self):
        rag.ensure_chunks(self.chapter)
        # Mode bm25 runs without dense embeddings or GEMINI_API_KEY
        with override_settings(GEMINI_API_KEY=""):
            bm25_res = rag.retrieve_passages(self.classroom, query="RAG textbook", top_k=2, mode="bm25")
            self.assertTrue(len(bm25_res) > 0)

            # Mode hybrid raises RuntimeError if GEMINI_API_KEY is missing
            with self.assertRaises(RuntimeError):
                rag.retrieve_passages(self.classroom, query="RAG textbook", top_k=2, mode="hybrid")

    def test_chapter_generate_requests_all_three_langs_by_default(self):
        t = self.teacher_client()
        url = f"/api/teacher/classes/{self.classroom.code}/chapters/{self.chapter.id}/generate/"
        with override_settings(AI_QUESTIONS=True, GEMINI_API_KEY="test-key"):
            with mock.patch("learn.aiquestions.generate") as mock_gen:
                mock_gen.return_value = ([], "All good")
                r = post(t, url, {"count": 3})
                self.assertEqual(r.status_code, 200)
                mock_gen.assert_called_once()
                _, kwargs = mock_gen.call_args
                self.assertEqual(kwargs.get("langs"), ["en", "hi", "kn"])

        raw_q = {
            "topic": "maths.add", "difficulty": "medium", "passage_ids": [], "answer_index": 0,
            "wrong_reasons": ["", "wrong", "wrong", "wrong"], "explanation": "test explanation",
            "text": {
                "en": "What is 10 + 20?",
                "hi": "10 + 20 कितना होता है?",
                "kn": "10 + 20 ಎಷ್ಟು?",
            },
            "options": {
                "en": ["30", "20", "10", "40"],
                "hi": ["30", "20", "10", "40"],
                "kn": ["30", "20", "10", "40"],
            },
        }
        captured_prompts = []
        def fake_ask(prompt, schema=None, system=None):
            captured_prompts.append(prompt)
            if schema == aiquestions.VERIFY_SCHEMA:
                return {"verifications": [{"question_index": 0, "solved_answer_index": 0}]}
            return {"questions": [raw_q]}

        with override_settings(AI_QUESTIONS=True, GEMINI_API_KEY="test-key"):
            with mock.patch.object(aiquestions, "_ask", side_effect=fake_ask):
                r = post(t, url, {"count": 1})
                self.assertEqual(r.status_code, 200)
                self.assertTrue(len(captured_prompts) > 0)
                self.assertIn("Languages required: en, hi, kn", captured_prompts[0])
                item = Item.objects.filter(chapter=self.chapter).order_by("-id").first()
                self.assertIsNotNone(item)
                self.assertEqual(item.langs(), ["en", "hi", "kn"])


class ManagementCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_items", verbosity=0)
        t = User.objects.create_user("t_eval", password="pw")
        c = Classroom.objects.create(name="Eval Class", code="EVAL01", teacher=t, grade=4)
        b = Book.objects.create(classroom=c, title="Eval Book", filename="eval.txt")
        cls.chapter = Chapter.objects.create(
            book=b, number=1, title="Addition Concepts",
            text="Addition is putting things together. " * 30,
            topics=["maths.add"],
        )

    def test_export_training_data_has_no_personal_data(self):
        with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            call_command("export_training_data", out=tmp_path)
            self.assertTrue(os.path.exists(tmp_path))
            with open(tmp_path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]

            self.assertGreater(len(lines), 10)
            first = json.loads(lines[0])
            self.assertIn("messages", first)
            self.assertEqual(len(first["messages"]), 3)
            self.assertEqual(first["messages"][0]["role"], "system")
            self.assertEqual(first["messages"][1]["role"], "user")
            self.assertEqual(first["messages"][2]["role"], "assistant")
            self.assertIn("multilingual curriculum assistant for Indian schools", first["messages"][0]["content"])
            self.assertNotIn("mathematics curriculum assistant", first["messages"][0]["content"])

            # Check that prompts refer to specific subjects, not calling everything mathematics
            subjects_in_prompts = set()
            for line in lines:
                rec = json.loads(line)
                user_content = rec["messages"][1]["content"]
                for subj in ["mathematics", "science and evs", "social studies"]:
                    if subj in user_content.lower():
                        subjects_in_prompts.add(subj)

            self.assertIn("science and evs", subjects_in_prompts)
            self.assertIn("social studies", subjects_in_prompts)

            # Check for absence of user / learner fields
            for line in lines:
                self.assertNotIn("password", line.lower())
                self.assertNotIn("session", line.lower())
                self.assertNotIn("email", line.lower())
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_eval_rag_command(self):
        out = io.StringIO()
        call_command("eval_rag", stdout=out)
        output = out.getvalue()
        self.assertIn("Title queries are an easy, optimistic test", output)
        self.assertIn("Hybrid RRF: not evaluated (use --hybrid to opt in)", output)

        # Running with --hybrid outputs notice about Google
        out_hybrid = io.StringIO()
        call_command("eval_rag", hybrid=True, stdout=out_hybrid)
        hybrid_output = out_hybrid.getvalue()
        self.assertIn("Hybrid retrieval sends chapter text and queries to Google Gemini", hybrid_output)
