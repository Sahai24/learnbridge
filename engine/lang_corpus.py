"""Language grounding corpus: parallel en/hi/kn question triples and glossary terms.
Provides vocabulary and stylistic grounding for LLM generation without any network or Django dependencies.
"""
import random

from . import mathgen
from .curriculum import topic_name
from .ui import GLOSSARY

DIFF_MAP = {
    "easy": 1,
    "medium": 4,
    "hard": 7,
}


def get_grounding_examples(topics, grade=4, difficulty="medium", count=3):
    """Retrieve parallel en/hi/kn question examples from mathgen and content templates
    matching the requested topics, class and difficulty level.
    """
    diff_idx = DIFF_MAP.get(difficulty, 4) if isinstance(difficulty, str) else int(difficulty)
    rng = random.Random(42)  # Deterministic seed for stable, high-quality prompt examples

    target_topics = [t for t in topics if t in mathgen.TOPICS] if topics else mathgen.TOPICS[:4]
    if not target_topics:
        target_topics = ["maths.add", "maths.sub"]

    examples = []
    # Pick examples across the topics
    for idx, topic in enumerate(target_topics):
        if len(examples) >= count:
            break
        # Vary the difficulty step slightly around diff_idx
        step = max(0, min(9, diff_idx + (idx % 3) - 1))
        try:
            q = mathgen.generate(topic, grade, step, rng=rng)
            examples.append({
                "topic": topic,
                "topic_name": topic_name(topic, "en"),
                "en": {
                    "question": q["text"]["en"],
                    "options": q["options"]["en"],
                    "answer_index": q["answer"],
                },
                "hi": {
                    "question": q["text"]["hi"],
                    "options": q["options"]["hi"],
                },
                "kn": {
                    "question": q["text"]["kn"],
                    "options": q["options"]["kn"],
                },
            })
        except Exception:
            continue

    # If we need more examples, fill with other topics for this grade
    if len(examples) < count:
        for t in mathgen.TOPICS:
            if t not in target_topics:
                try:
                    q = mathgen.generate(t, grade, diff_idx, rng=rng)
                    examples.append({
                        "topic": t,
                        "topic_name": topic_name(t, "en"),
                        "en": {
                            "question": q["text"]["en"],
                            "options": q["options"]["en"],
                            "answer_index": q["answer"],
                        },
                        "hi": {
                            "question": q["text"]["hi"],
                            "options": q["options"]["hi"],
                        },
                        "kn": {
                            "question": q["text"]["kn"],
                            "options": q["options"]["kn"],
                        },
                    })
                    if len(examples) >= count:
                        break
                except Exception:
                    continue

    return examples


def get_glossary_terms(topics):
    """Retrieve parallel glossary terms (en, hi, kn) for the requested topics."""
    terms = []
    seen = set()
    for t in (topics or []):
        for en, hi, kn in GLOSSARY.get(t, []):
            if en not in seen:
                seen.add(en)
                terms.append({"en": en, "hi": hi, "kn": kn, "topic": t})
    return terms


def format_grounding_block(topics, grade=4, difficulty="medium", count=3):
    """Format language grounding examples and glossary into prompt text."""
    examples = get_grounding_examples(topics, grade, difficulty, count)
    glossary = get_glossary_terms(topics)

    lines = ["## STYLE AND VOCABULARY EXAMPLES (English, Hindi, Kannada)"]
    lines.append("Follow these examples for natural phrasing and terminology across all three languages:")

    for i, ex in enumerate(examples, 1):
        lines.append(f"\nExample {i} ({ex['topic']}):")
        lines.append(f"  English: {ex['en']['question']}")
        lines.append(f"    Options: {', '.join(ex['en']['options'])}")
        lines.append(f"  Hindi (Devanagari): {ex['hi']['question']}")
        lines.append(f"    Options: {', '.join(ex['hi']['options'])}")
        lines.append(f"  Kannada: {ex['kn']['question']}")
        lines.append(f"    Options: {', '.join(ex['kn']['options'])}")

    if glossary:
        lines.append("\n## GLOSSARY OF MATHEMATICAL TERMS")
        lines.append("Use these standard terms:")
        for item in glossary:
            lines.append(f"- English: \"{item['en']}\" -> Hindi: \"{item['hi']}\" -> Kannada: \"{item['kn']}\"")

    return "\n".join(lines)
