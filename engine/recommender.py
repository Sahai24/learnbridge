"""Diagnostic protocol and recommender.

Diagnostic: for each of up to four skills, one medium item is asked in two languages (a twin pair,
spread across rounds) and a second item in the third language, so a full check is 12 activities.
A subject shown in only two languages uses each of them, one twice. Low-confidence skills get one
extra probing item instead of a label.

Recommender (next exercise depends on the gap type):
  skill gap     -> concept practice at suitable difficulty, in the learner's stronger language
  language gap  -> vocabulary and reading support in the weaker language, then the same skill there
  both          -> start in the stronger language, add language support gradually
  secure        -> a harder item, with an occasional item in the weaker language
"""
from . import config as C
from .classifier import SECURE, SKILL, LANGUAGE, BOTH, UNKNOWN


def item_b(idx):
    """Difficulty of the idx-th item (0 easy .. 9 hard) on the common scale."""
    return round(C.B_MIN + C.B_STEP * idx, 3)


def diagnostic_skills(skills):
    return list(skills)[:C.MAX_DIAGNOSTIC_SKILLS]


def diagnostic_plan(skills, lang_order):
    """(skill, slot, lang) steps. slot 0 is the twin item, slot 1 the second item.

    lang_order lists the languages the subject can be shown in (two or three).
    """
    a, b, c = (list(lang_order) * 3)[:3]
    skills = diagnostic_skills(skills)
    plan = [(s, 0, a) for s in skills]
    plan += [(s, 0, b) for s in skills]      # twin: same item, other language
    plan += [(s, 1, c) for s in skills]
    return plan


def probe_for(st, labels, probes_by_skill, langs=None, conf_min=None):
    """One extra item for the least-certain skill, as (skill, lang, k), or None.

    k says how many probes that skill has already had, which sets the next difficulty.
    """
    cm = C.CONF_MIN if conf_min is None else conf_min
    shaky = [s for s, lab in labels.items()
             if lab["conf"] < cm and probes_by_skill.get(s, 0) < len(C.PROBE_B)]
    if not shaky:
        return None
    s = min(shaky, key=lambda k: labels[k]["conf"])
    w = labels[s]["weak_lang"]
    lang = w if w else min(langs or C.LANGS, key=lambda l: st.n_lang.get(l, 0))
    return (s, lang, probes_by_skill.get(s, 0))


PRIORITY = {BOTH: 0, SKILL: 1, LANGUAGE: 2, UNKNOWN: 3, SECURE: 4}
FORCED = {"skill": SKILL, "language": LANGUAGE, "both": BOTH}


def clamp_b(b):
    return max(item_b(0), min(item_b(C.N_LEVELS - 1), b))


def recommend(st, labels, practice_counts, overrides=None, langs=None):
    """Pick the next practice step. Returns dict(skill, kind, lang, support, target_b, reason) or None.

    labels holds the skills to choose from; langs the languages this subject can be shown in.
    """
    overrides = overrides or {}
    cand = []
    for s, lab in labels.items():
        ov = overrides.get(s)
        if ov == "hold":
            continue
        kind = FORCED.get(ov, lab["label"])
        cand.append((PRIORITY.get(kind, 3), practice_counts.get(s, 0), st.theta.get(s, 0.0), s, kind, ov))
    if not cand:
        return None
    cand.sort()
    _, c, _, s, kind, ov = cand[0]
    langs = list(langs or C.LANGS)
    strong = st.strong_lang(langs)
    weak = labels[s]["weak_lang"] if labels[s]["weak_lang"] in langs else st.weak_lang(langs)
    why_prefix = "Your teacher chose this. " if ov else ""
    support = False
    if kind == SKILL:
        lang, extra = strong, 0.0
        reason = "Skill practice at the right level, in your stronger language."
    elif kind == LANGUAGE:
        lang = weak
        support = (c % 2 == 0)
        extra = 0.5 if support else 0.0
        reason = ("Words to know first, then the same skill in this language."
                  if support else "Same skill again, now without word help.")
    elif kind == BOTH:
        if c < 3:
            lang, extra = strong, 0.0
            reason = "Starting in your stronger language to build the skill."
        elif (c - 3) % 2 == 0:
            lang, support, extra = weak, True, 0.5
            reason = "Adding the other language, with word help."
        else:
            lang, extra = strong, 0.0
            reason = "Back to your stronger language to keep the skill growing."
    else:  # secure or unknown
        if kind == SECURE and c % 2 == 1:
            lang, extra = weak, 0.0
            reason = "Keeping your other language sharp."
        else:
            lang, extra = strong, 0.0
            reason = "A harder item to keep you moving." if kind == SECURE else "Getting to know your level."
    target = (st.theta.get(s, 0.0) + st.lam.get(lang, 0.0) + extra - 0.85
              + (0.5 if kind == SECURE else 0.0))
    return {"skill": s, "kind": kind, "lang": lang, "support": support,
            "target_b": clamp_b(target), "reason": why_prefix + reason}
