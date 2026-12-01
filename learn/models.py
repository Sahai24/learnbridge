import secrets

from django.conf import settings
from django.db import models


def new_code():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(6))


GRADE_CHOICES = [(g, f"Class {g}") for g in range(1, 11)]


class Classroom(models.Model):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=8, unique=True, default=new_code)
    grade = models.PositiveSmallIntegerField(default=4, choices=GRADE_CHOICES)   # school class (1 to 10)
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="classrooms")
    is_demo = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Item(models.Model):
    """One question. Text exists for each language it can be shown in; answer choices are per language."""
    key = models.CharField(max_length=64, unique=True)
    subject = models.CharField(max_length=16, default="maths", db_index=True)
    topic = models.CharField(max_length=40, default="", db_index=True)     # skill key, e.g. "maths.add"
    grade_min = models.PositiveSmallIntegerField(default=4)                # first class it suits (its difficulty is for this class)
    grade_max = models.PositiveSmallIntegerField(default=4)
    difficulty = models.FloatField()
    text_en = models.TextField(blank=True)
    text_hi = models.TextField(blank=True)
    text_kn = models.TextField(blank=True)
    options = models.JSONField()          # {"en": [4 choices], "hi": [...], "kn": [...]}, same order in every language
    answer = models.IntegerField()        # index of the right choice
    BANK, GENERATED, BOOK = "bank", "generated", "book"
    source = models.CharField(max_length=10, default=BANK, db_index=True)   # fixed bank, made on demand, or from an ebook
    meta = models.JSONField(default=dict, blank=True)    # template, mistake code per choice, explanations
    chapter = models.ForeignKey("Chapter", null=True, blank=True, on_delete=models.SET_NULL, related_name="items")
    classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.CASCADE, related_name="items")
    approved = models.BooleanField(default=True)         # AI-written book questions wait for the teacher

    class Meta:
        ordering = ["subject", "topic", "grade_min", "difficulty"]

    def text(self, lang):
        return {"en": self.text_en, "hi": self.text_hi, "kn": self.text_kn}[lang]

    def langs(self):
        return [l for l in ("en", "hi", "kn") if self.text(l)]

    def options_for(self, lang):
        return self.options.get(lang) or []

    def __str__(self):
        return self.key


class Learner(models.Model):
    name = models.CharField(max_length=60)
    classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.CASCADE, related_name="learners")
    grade = models.PositiveSmallIntegerField(default=4, choices=GRADE_CHOICES)
    subject = models.CharField(max_length=16, default="maths")            # the subject being studied now
    pin_hash = models.CharField(max_length=128, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    state = models.JSONField(default=dict)          # engine LearnerState (skills from every subject, shared languages)
    labels = models.JSONField(default=dict)         # latest gap label for every skill met so far
    tracks = models.JSONField(default=dict)         # per subject: phase, diagnostic plan, probes, practice counts
    pending = models.JSONField(null=True, blank=True)
    mode = models.JSONField(null=True, blank=True)  # self-study {subject, skill, lang, level, grade}; None = suggested path

    # kept so older code paths and the data migration keep working while rows are converted
    DIAGNOSTIC, PRACTICE = "diagnostic", "practice"

    def __str__(self):
        return self.name


class Response(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE, related_name="responses")
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    lang = models.CharField(max_length=2)
    chosen = models.IntegerField(null=True, blank=True)   # index of the chosen answer
    correct = models.BooleanField()
    switched = models.BooleanField(default=False)    # learner changed language before answering
    support = models.BooleanField(default=False)     # word help was shown
    phase = models.CharField(max_length=12)          # diagnostic, practice, self or test
    created = models.DateTimeField(auto_now_add=True)
    attempt = models.ForeignKey("Attempt", null=True, blank=True, on_delete=models.SET_NULL, related_name="responses")

    class Meta:
        ordering = ["created", "id"]


class Override(models.Model):
    KINDS = [("skill", "Skill practice"), ("language", "Language support"), ("both", "Skill and language"),
             ("hold", "Hold this skill")]
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE, related_name="overrides")
    skill = models.CharField(max_length=40)
    kind = models.CharField(max_length=10, choices=KINDS)
    created = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("learner", "skill")


class TeacherFeedback(models.Model):
    classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.SET_NULL)
    rating = models.PositiveSmallIntegerField()
    would_change = models.BooleanField()
    comment = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)


class Book(models.Model):
    """An ebook a teacher uploaded for a class. Only the text is kept, not the file."""
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="books")
    title = models.CharField(max_length=120)
    filename = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Chapter(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="chapters")
    number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=150)
    text = models.TextField()
    page_start = models.PositiveIntegerField(null=True, blank=True)
    page_end = models.PositiveIntegerField(null=True, blank=True)
    topics = models.JSONField(default=list, blank=True)     # skill keys; detected, then checked by the teacher

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"{self.book.title}: {self.title}"


class BookChunk(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="chunks")
    order = models.PositiveIntegerField()
    text = models.TextField()
    embedding = models.JSONField(null=True, blank=True)
    embed_model = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        ordering = ["chapter", "order"]
        indexes = [
            models.Index(fields=["chapter", "order"]),
        ]

    def __str__(self):
        return f"{self.chapter.title} [chunk {self.order}]"


class Test(models.Model):
    """A class test or self test. The blueprint (topic and difficulty of each question) is the same for everyone;
    the questions themselves are made fresh for each student."""
    classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.CASCADE, related_name="tests")
    learner = models.ForeignKey(Learner, null=True, blank=True, on_delete=models.CASCADE, related_name="self_tests")
    title = models.CharField(max_length=120)
    blueprint = models.JSONField(default=list)      # [{topic, level (0-9), chapter (id or null)}]
    book_questions = models.JSONField(default=list, blank=True)   # chapter ids whose approved questions may be used
    open = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(classroom__isnull=False) | models.Q(learner__isnull=False),
                name="test_has_classroom_or_learner",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.classroom_id and not self.learner_id:
            from django.core.exceptions import ValidationError
            raise ValidationError("Test must belong to either a classroom or a learner.")

    def __str__(self):
        return self.title


class Attempt(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="attempts")
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE, related_name="attempts")
    paper = models.JSONField(default=list)          # item keys, in order
    started = models.DateTimeField(auto_now_add=True)
    submitted = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["started", "id"]


class RateLimitRecord(models.Model):
    """Database-backed attempt tracker for rate limiting and brute force protection."""
    key_hash = models.CharField(max_length=64, db_index=True)
    scope = models.CharField(max_length=32, db_index=True)
    account_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    failures = models.PositiveIntegerField(default=0)
    first_failure = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True, db_index=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["key_hash", "scope"], name="unique_ratelimit_key_scope"),
        ]
        indexes = [
            models.Index(fields=["key_hash", "scope"]),
            models.Index(fields=["account_hash"]),
            models.Index(fields=["locked_until"]),
        ]

    def __str__(self):
        return f"{self.scope}:{self.key_hash[:8]}"
