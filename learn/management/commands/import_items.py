import json

from django.core.management.base import BaseCommand, CommandError

from engine import config as C
from engine.curriculum import SUBJECTS, TOPIC_NAMES
from learn.models import Item

EXAMPLE = {
    "key": "science.body.x01", "subject": "science", "topic": "science.body", "grade_min": 2, "grade_max": 5,
    "difficulty": 0.0,
    "text": {"en": "Which part of the body do we use to see?", "hi": "...", "kn": "..."},
    "options": {"en": ["Eyes", "Ears", "Nose", "Skin"], "hi": ["..."] * 4, "kn": ["..."] * 4},
    "answer": 0,
}


def check(row, n):
    """Return a list of problems with one question, in plain words."""
    bad = []
    for f in ("key", "subject", "topic", "grade_min", "grade_max", "difficulty", "text", "options", "answer"):
        if f not in row:
            return [f"item {n}: missing '{f}'"]
    k = row["key"]
    if row["subject"] not in SUBJECTS:
        bad.append(f"{k}: unknown subject '{row['subject']}' (known: {', '.join(SUBJECTS)})")
    if row["topic"] not in TOPIC_NAMES or not row["topic"].startswith(row["subject"] + "."):
        bad.append(f"{k}: topic '{row['topic']}' is not a known topic of '{row['subject']}' "
                   f"(add it to TOPIC_NAMES in engine/curriculum.py first)")
    if not (isinstance(row["grade_min"], int) and isinstance(row["grade_max"], int)
            and 1 <= row["grade_min"] <= row["grade_max"] <= 10):
        bad.append(f"{k}: grade_min and grade_max must be whole numbers from 1 to 10, min not above max")
    if not isinstance(row["difficulty"], (int, float)) or not -2.5 <= row["difficulty"] <= 2.5:
        bad.append(f"{k}: difficulty must be a number from -2.5 (easy) to 2.5 (hard)")
    langs = [l for l in C.LANGS if row["text"].get(l)]
    target = SUBJECTS.get(row["subject"], {}).get("target")
    if len(langs) < 2:
        bad.append(f"{k}: needs question text in at least two languages")
    if target and target in langs:
        bad.append(f"{k}: a {row['subject']} lesson must not be written in the language being learned")
    for l in langs:
        opts = row["options"].get(l) or []
        if len(opts) != 4 or len(set(opts)) != 4:
            bad.append(f"{k}: '{l}' needs exactly four different answer choices")
    if not (isinstance(row["answer"], int) and 0 <= row["answer"] < 4):
        bad.append(f"{k}: answer must be 0, 1, 2 or 3 (the position of the right choice)")
    return bad


class Command(BaseCommand):
    help = ("Add or update questions from a JSON file: a list of items shaped like the example in "
            "learn/management/commands/import_items.py. Nothing is saved unless every item is valid.")

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?")
        parser.add_argument("--example", action="store_true", help="print an example item and exit")

    def handle(self, *args, **opts):
        if opts["example"]:
            self.stdout.write(json.dumps([EXAMPLE], indent=2, ensure_ascii=False))
            return
        if not opts["path"]:
            raise CommandError("Give the path of a JSON file, or use --example to see the format.")
        try:
            with open(opts["path"], encoding="utf8") as f:
                rows = json.load(f)
        except (OSError, ValueError) as e:
            raise CommandError(f"Could not read {opts['path']}: {e}")
        if not isinstance(rows, list):
            raise CommandError("The file must contain a list of items.")
        problems = [p for n, row in enumerate(rows, 1) for p in check(row, n)]
        keys = [r.get("key") for r in rows if isinstance(r, dict)]
        problems += [f"{k}: appears more than once in the file" for k in {k for k in keys if keys.count(k) > 1}]
        if problems:
            raise CommandError("Nothing was imported. Fix these first:\n  " + "\n  ".join(problems[:25]))
        made = 0
        for r in rows:
            _, created = Item.objects.update_or_create(key=r["key"], defaults={
                "subject": r["subject"], "topic": r["topic"], "grade_min": r["grade_min"], "grade_max": r["grade_max"],
                "difficulty": float(r["difficulty"]), "text_en": r["text"].get("en", ""), "text_hi": r["text"].get("hi", ""),
                "text_kn": r["text"].get("kn", ""), "options": {l: r["options"].get(l, []) for l in C.LANGS},
                "answer": r["answer"]})
            made += created
        self.stdout.write(f"Imported {len(rows)} items ({made} new, {len(rows) - made} updated).")
