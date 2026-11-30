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
    phase = models.CharField(max_length=12)          # diagnostic, practice or self
    created = models.DateTimeField(auto_now_add=True)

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
