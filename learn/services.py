"""Glue between the Django models and the pure-Python engine.

A learner studies one subject at a time. Each subject has its own track (quick check, then practice),
while the language-confidence scores are shared across subjects, because they describe the learner.
"""
import random

from django.db import transaction

from engine import config as C
from engine.classifier import LABEL_TEXT, classify
from engine.content import all_items
from engine.curriculum import SUBJECTS, TOPIC_NAMES, subject_langs, topic_name
from engine.model import LearnerState, update
from engine.recommender import diagnostic_plan, diagnostic_skills, probe_for, recommend

from .models import Item, Learner, Override, Response

SELF_LEVELS = {"easy": -0.8, "medium": 0.0, "hard": 0.8}      # target difficulty for self-paced study
TOPIC_ORDER = {k: i for i, k in enumerate(TOPIC_NAMES)}


# ---------------------------------------------------------------- item bank
def seed_items():
    """Create or refresh the item bank. Returns the number of items."""
    for it in all_items():
        Item.objects.update_or_create(key=it["key"], defaults={
            "subject": it["subject"], "topic": it["topic"], "grade_min": it["grade_min"],
            "grade_max": it["grade_max"], "difficulty": it["difficulty"],
            "text_en": it["text"].get("en", ""), "text_hi": it["text"].get("hi", ""),
            "text_kn": it["text"].get("kn", ""), "options": it["options"], "answer": it["answer"]})
    return Item.objects.count()


def items_for(subject, grade, skill=None):
    qs = Item.objects.filter(subject=subject, grade_min__lte=grade, grade_max__gte=grade)
    return qs.filter(topic=skill) if skill else qs


def eff_b(item, grade):
    """Difficulty for this learner: an item meant for a higher class counts as harder."""
    return item.difficulty + C.GRADE_SHIFT * (item.grade_min - grade)


def topics_for(subject, grade):
    found = set(items_for(subject, grade).values_list("topic", flat=True))
    return sorted(found, key=lambda t: TOPIC_ORDER.get(t, 999))


def subjects_for(grade):
    return [s for s in SUBJECTS if items_for(s, grade).exists()]


def langs_of(subject):
    return subject_langs(subject, C.LANGS)


# ---------------------------------------------------------------- learner and tracks
def start_learner(name, grade=4, classroom=None, rng=None):
    rng = rng or random.Random()
    if classroom:
        grade = classroom.grade
    learner = Learner.objects.create(name=name.strip()[:60], classroom=classroom, grade=grade, subject="maths")
    learner.state = LearnerState().to_dict()
    learner.save()
    track(learner, "maths", rng)
    return learner


def track(learner, subject, rng=None):
    """The learner's progress record for a subject, created (with a diagnostic plan) on first use."""
    t = learner.tracks.get(subject)
    if t:
        return t
    rng = rng or random.Random()
    skills = diagnostic_skills(topics_for(subject, learner.grade))
    order = langs_of(subject)
    rng.shuffle(order)
    plan = [list(step) for step in diagnostic_plan(skills, order)]
    t = {"phase": Learner.DIAGNOSTIC, "plan": plan, "plan_pos": 0, "probes": 0, "probes_by": {},
         "practice_counts": {}, "summary_seen": False, "twins": {}, "skills": skills}
    learner.tracks[subject] = t
    learner.save()
    return t


def choose_subject(learner, subject):
    if subject not in SUBJECTS or not items_for(subject, learner.grade).exists():
        raise ValueError("That subject is not available for this class.")
    learner.subject = subject
    learner.mode = None
    if learner.pending and learner.pending.get("phase") != "diagnostic":
        learner.pending = None
    track(learner, subject)
    learner.save()


def get_state(learner):
    return LearnerState.from_dict(learner.state)


def overrides_for(learner):
    return {o.skill: o.kind for o in learner.overrides.all()}


def seen_counts(learner):
    counts = {}
    for item_id in learner.responses.values_list("item_id", flat=True):
        counts[item_id] = counts.get(item_id, 0) + 1
    return counts


# ---------------------------------------------------------------- choosing questions
def _pick(learner, subject, skill, target_b, lang, exclude=(), grade=None):
    """The least-seen question nearest the target difficulty that can be shown in `lang`."""
    grade = grade or learner.grade
    counts = seen_counts(learner)
    pool = [it for it in items_for(subject, grade, skill) if it.key not in exclude]
    cands = [it for it in pool if lang in it.langs()] or pool or list(items_for(subject, grade, skill))
    cands.sort(key=lambda it: (counts.get(it.id, 0), abs(eff_b(it, learner.grade) - target_b), it.key))
    return cands[0]


def _diagnostic_item(learner, t, subject, skill, slot, lang):
    if slot == 0:
        key = t["twins"].get(skill)
        if key:
            return Item.objects.get(key=key)
        item = _pick(learner, subject, skill, C.SLOT_B[0], lang)
        t["twins"][skill] = item.key
        return item
    if isinstance(slot, str) and slot.startswith("p"):
        k = min(int(slot[1:] or 0), len(C.PROBE_B) - 1)
        return _pick(learner, subject, skill, C.PROBE_B[k], lang)
    return _pick(learner, subject, skill, C.SLOT_B[1], lang, exclude={t["twins"].get(skill)})


def _labels_for(learner, subject, st=None):
    st = st or get_state(learner)
    return classify(st, skills=topics_for(subject, learner.grade), langs=langs_of(subject))


def next_activity(learner):
    """Return the pending activity dict, or None if the learner should see their summary first."""
    if learner.pending:
        return learner.pending
    st = get_state(learner)
    mode = learner.mode
    subject = mode["subject"] if mode else learner.subject
    t = track(learner, subject)
    langs = langs_of(subject)

    if t["phase"] == Learner.DIAGNOSTIC:
        if t["plan_pos"] >= len(t["plan"]):
            labels = classify(st, skills=t["skills"], langs=langs)
            pr = probe_for(st, labels, t["probes_by"], langs) if t["probes"] < C.MAX_PROBES else None
            if pr:
                skill, lang, k = pr
                t["plan"].append([skill, f"p{k}", lang])
                t["probes_by"][skill] = k + 1
                t["probes"] += 1
            else:
                t["phase"] = Learner.PRACTICE
                t["summary_seen"] = False
                learner.labels.update(_labels_for(learner, subject, st))
                learner.save()
                return None
        skill, slot, lang = t["plan"][t["plan_pos"]]
        item = _diagnostic_item(learner, t, subject, skill, slot, lang)
        learner.pending = {"item": item.key, "lang": lang, "support": False, "phase": "diagnostic", "subject": subject,
                           "kind": None, "reason": "Quick check to find out where to help."}
        learner.save()
        return learner.pending

    if mode:   # self-paced: the learner chose subject, topic, language, level and class
        item = _pick(learner, subject, mode["skill"], SELF_LEVELS[mode["level"]], mode["lang"], grade=mode.get("grade"))
        learner.pending = {"item": item.key, "lang": mode["lang"], "support": False, "phase": "self", "subject": subject,
                           "kind": None, "reason": ""}
        learner.save()
        return learner.pending

    if not t["summary_seen"]:
        return None
    labels = _labels_for(learner, subject, st)
    ov = overrides_for(learner)
    rec = recommend(st, labels, t["practice_counts"], ov, langs) or recommend(st, labels, t["practice_counts"], {}, langs)
    item = _pick(learner, subject, rec["skill"], rec["target_b"], rec["lang"])
    learner.pending = {"item": item.key, "lang": rec["lang"], "support": rec["support"], "phase": "practice",
                       "subject": subject, "kind": rec["kind"], "reason": rec["reason"]}
    learner.save()
    return learner.pending


@transaction.atomic
def record_response(learner, item, lang, chosen, switched=False, support=False):
    """Save an answer, update the model, refresh the gap labels. Returns (response, labels)."""
    correct = chosen is not None and int(chosen) == item.answer
    phase = (learner.pending or {}).get("phase") or "practice"
    subject = item.subject
    st = get_state(learner)
    update(st, item.topic, lang, eff_b(item, learner.grade), 1 if correct else 0, use_lang=not support)
    resp = Response.objects.create(learner=learner, item=item, lang=lang, chosen=chosen, correct=correct,
                                   switched=switched, support=support, phase=phase)
    learner.state = st.to_dict()
    labels = _labels_for(learner, subject, st)
    learner.labels.update(labels)
    t = track(learner, subject)
    if phase == "diagnostic":
        t["plan_pos"] += 1
    elif phase == "practice":
        t["practice_counts"][item.topic] = t["practice_counts"].get(item.topic, 0) + 1
    learner.pending = None
    learner.save()
    return resp, labels


# ---------------------------------------------------------------- display helpers
ACTIONS = {
    "secure": "Keep going with harder questions; now and then practise in the other language.",
    "skill": "Concept practice at the right difficulty, in the learner's stronger language.",
    "language": "Reading support in the weaker language, then the same topic there without help.",
    "both": "Start in the stronger language, then add the other language with reading support.",
    "unknown": "Needs the quick check first.",
}


def label_rows(learner, subject=None):
    """Per-topic rows for display, for one subject."""
    subject = subject or learner.subject
    st = get_state(learner)
    labels = _labels_for(learner, subject, st)
    ov = overrides_for(learner)
    rows = []
    for s in topics_for(subject, learner.grade):
        lab = labels[s]
        rows.append({"skill": s, "name": topic_name(s), "label": lab["label"], "text": LABEL_TEXT[lab["label"]],
                     "conf": int(round(lab["conf"] * 100)), "theta": lab["theta"],
                     "weak_lang": C.LANG_NAMES_EN.get(lab["weak_lang"]) if lab["weak_lang"] else None,
                     "n": lab["n"], "override": ov.get(s), "action": ACTIONS[lab["label"]]})
    return rows
