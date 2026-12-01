import io
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from learn.models import Book, Chapter, Classroom, Item, Learner, Override, Response, Test

User = get_user_model()


class SeedDemoTests(TestCase):
    def test_refuse_when_debug_false(self):
        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError) as ctx:
                call_command("seed_demo", sandbox=True, small=True)
            self.assertIn("DEBUG is on", str(ctx.exception))

    def test_refuse_when_usable_password(self):
        teacher = User.objects.create_user("dev_teacher", password="some-real-password")
        with override_settings(DEBUG=True):
            with self.assertRaises(CommandError) as ctx:
                call_command("seed_demo", sandbox=True, small=True)
            self.assertIn("usable password", str(ctx.exception))

    def test_sandbox_content_present_and_no_future_dates(self):
        with override_settings(DEBUG=True):
            out = io.StringIO()
            call_command("seed_demo", sandbox=True, small=True, reset=True, stdout=out)
            output = out.getvalue()
            self.assertIn("Sandbox class SAND04", output)
            self.assertIn("Sandbox class SAND06", output)
            self.assertIn("Sandbox class SAND07", output)

            # Classes exist
            c4 = Classroom.objects.get(code="SAND04")
            c6 = Classroom.objects.get(code="SAND06")
            c7 = Classroom.objects.get(code="SAND07")
            self.assertEqual(c4.grade, 4)
            self.assertEqual(c6.grade, 6)
            self.assertEqual(c7.grade, 7)

            # Visibly labelled sample data
            self.assertIn("Sample data", c4.name)

            # Dev teacher owns them and has unusable password
            teacher = User.objects.get(username="dev_teacher")
            self.assertFalse(teacher.has_usable_password())
            self.assertEqual(c4.teacher, teacher)

            # Learners have PIN hashes
            learners = list(c4.learners.all())
            self.assertTrue(len(learners) > 0)
            for l in learners:
                self.assertTrue(bool(l.pin_hash))

            # A few have not started yet (0 responses)
            unstarted = [l for l in learners if l.responses.count() == 0]
            self.assertTrue(len(unstarted) >= 1)

            # Tests present: 2 finished + 1 open
            tests = list(c4.tests.all())
            self.assertEqual(len(tests), 3)
            finished = [t for t in tests if not t.open]
            open_tests = [t for t in tests if t.open]
            self.assertEqual(len(finished), 2)
            self.assertEqual(len(open_tests), 1)

            # Overrides and self-tests exist
            self.assertTrue(Override.objects.filter(learner__classroom=c4).exists())
            self.assertTrue(Test.objects.filter(learner__classroom=c4).exists())

            # Class 4 textbook & handwritten questions
            self.assertTrue(c4.books.filter(filename="maths-class-4.pdf").exists())
            book = c4.books.get(filename="maths-class-4.pdf")
            self.assertTrue(book.chapters.exists())

            sample_items = Item.objects.filter(classroom=c4, source=Item.BOOK)
            self.assertTrue(sample_items.count() >= 4)
            self.assertTrue(sample_items.filter(approved=True).exists())
            self.assertTrue(sample_items.filter(approved=False).exists())
            for item in sample_items:
                self.assertEqual(item.meta.get("source_note"), "Sample question written for demo data")

            # No future dates anywhere
            now = timezone.now() + timedelta(seconds=5)
            for r in Response.objects.filter(learner__classroom__in=[c4, c6, c7]):
                self.assertLessEqual(r.created, now)
            for l in Learner.objects.filter(classroom__in=[c4, c6, c7]):
                self.assertLessEqual(l.created, now)
            for t in Test.objects.filter(classroom__in=[c4, c6, c7]):
                self.assertLessEqual(t.created, now)

    def test_idempotent_and_reset_safety(self):
        with override_settings(DEBUG=True):
            other_user = User.objects.create_user("other_teacher", password="pw")
            other_class = Classroom.objects.create(name="Real Class", code="REAL01", teacher=other_user, grade=5)

            call_command("seed_demo", sandbox=True, small=True)

            out2 = io.StringIO()
            call_command("seed_demo", sandbox=True, small=True, stdout=out2)
            self.assertIn("already exists", out2.getvalue())

            call_command("seed_demo", sandbox=True, small=True, reset=True)
            self.assertTrue(Classroom.objects.filter(code="REAL01").exists())
            self.assertEqual(Classroom.objects.get(code="REAL01").teacher, other_user)
