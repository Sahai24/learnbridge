"""Export parallel question triples from the item bank and approved AI questions
into a chat fine-tuning JSONL format. Contains NO learner or teacher personal data.
"""
import json
import os

from django.core.management.base import BaseCommand

from engine.curriculum import subject_name, topic_name
from learn.models import Item


class Command(BaseCommand):
    help = "Export parallel en/hi/kn question triples for training/fine-tuning (JSONL)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--out",
            default="training_data.jsonl",
            help="Path to output .jsonl file (default: training_data.jsonl)",
        )

    def handle(self, *args, **options):
        out_path = options["out"]

        # Only bank questions and approved AI questions
        items = (
            Item.objects.filter(source=Item.BANK)
            | Item.objects.filter(source=Item.BOOK, approved=True)
        ).distinct()

        exported_count = 0
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

        with open(out_path, "w", encoding="utf-8") as f:
            for item in items:
                # Require at least English and either Hindi or Kannada for a multilingual parallel triple
                text_en = item.text_en.strip()
                opts_en = item.options_for("en")
                if not text_en or len(opts_en) != 4:
                    continue

                text_hi = item.text_hi.strip()
                opts_hi = item.options_for("hi")
                text_kn = item.text_kn.strip()
                opts_kn = item.options_for("kn")

                if not text_hi and not text_kn:
                    continue

                subj_label = subject_name(item.subject, "en").lower()
                user_prompt = (
                    f"Write a multiple-choice school {subj_label} question for Class {item.grade_min} "
                    f"on the topic '{item.topic}' ({topic_name(item.topic, 'en')}) "
                    f"in English, Hindi (Devanagari), and Kannada."
                )

                assistant_payload = {
                    "subject": item.subject,
                    "topic": item.topic,
                    "grade": item.grade_min,
                    "difficulty": item.difficulty,
                    "answer_index": item.answer,
                    "explanation": item.meta.get("explanation", ""),
                    "languages": {
                        "en": {"question": text_en, "options": opts_en},
                    },
                }
                if text_hi and len(opts_hi) == 4:
                    assistant_payload["languages"]["hi"] = {"question": text_hi, "options": opts_hi}
                if text_kn and len(opts_kn) == 4:
                    assistant_payload["languages"]["kn"] = {"question": text_kn, "options": opts_kn}

                record = {
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a multilingual curriculum assistant for Indian schools. "
                                "You generate parallel questions and options in English, Hindi, and Kannada."
                            ),
                        },
                        {"role": "user", "content": user_prompt},
                        {"role": "assistant", "content": json.dumps(assistant_payload, ensure_ascii=False)},
                    ]
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                exported_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Exported {exported_count} parallel question triples to {out_path}")
        )
