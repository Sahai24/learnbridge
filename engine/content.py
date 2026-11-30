"""The item bank, generated in code: Classes 1 to 10, six subjects, three languages.

* Maths: 12 topics, numbers scaled to the class, generated (so every class has a full easy-to-hard ladder).
* Science and EVS, Social studies: fact questions built from the translated tables in data_words.py.
* Learn English / Hindi / Kannada: vocabulary lessons. The question is written in the learner's own
  language and the answer choices are in the language being learned (or the other way round), so a
  language lesson is never shown in the language being learned.

Every item has text in each language it can be shown in, and answer choices per language, so the
language the question is read in can change while the answer stays the same.

NOTE: the Hindi and Kannada wording is a machine-assisted DRAFT. Native speakers must review it.
"""
import random

from . import config as C
from .data_words import (ANIMALS, BIRDS, FRUITS, VEGETABLES, SOLIDS, LIQUIDS, GASES, LIVING_STEMS, MATTER_STEMS,
                         W, BODY_FACTS, SPACE_FACTS, PLANT_FACTS, ENERGY_FACTS, ELEMENTS, ELEMENT_STEM,
                         SYMBOL_FACTS, FESTIVAL_FACTS, STATES, CAPITAL_STEM, STATE_STEM, HISTORY_FACTS,
                         CIVICS_FACTS, VOCAB, LANG_NAME_IN, FIND_STEM, MEANING_STEM)
from .recommender import item_b

TIER_B = {0: -0.8, 1: 0.0, 2: 0.8}


def _item(key, subject, topic, gmin, gmax, b, text, options, answer):
    return {"key": key, "subject": subject, "topic": topic, "grade_min": gmin, "grade_max": gmax,
            "difficulty": round(b, 3), "text": text, "options": options, "answer": answer}


def available_langs(item):
    return [l for l in C.LANGS if item["text"].get(l)]


# ---------------------------------------------------------------- maths
MATHS_T = {
    "place": ("What is the value of the digit {d} in {n}?", "{n} में अंक {d} का स्थानीय मान क्या है?", "{n} ರಲ್ಲಿ ಅಂಕೆ {d} ರ ಸ್ಥಾನಬೆಲೆ ಎಷ್ಟು?"),
    "add": ("Sita has {a} pencils. She gets {b} more. How many pencils does she have now?",
            "सीता के पास {a} पेंसिलें हैं। उसे {b} पेंसिलें और मिलती हैं। अब उसके पास कितनी पेंसिलें हैं?",
            "ಸೀತಾಳ ಬಳಿ {a} ಪೆನ್ಸಿಲ್‌ಗಳಿವೆ. ಅವಳಿಗೆ ಇನ್ನೂ {b} ಪೆನ್ಸಿಲ್‌ಗಳು ಸಿಗುತ್ತವೆ. ಈಗ ಅವಳ ಬಳಿ ಎಷ್ಟು ಪೆನ್ಸಿಲ್‌ಗಳಿವೆ?"),
    "sub": ("Ravi has {a} mangoes and gives away {b}. How many mangoes are left?",
            "रवि के पास {a} आम हैं। वह {b} आम दे देता है। अब कितने आम बचे हैं?",
            "ರವಿಯ ಬಳಿ {a} ಮಾವಿನಹಣ್ಣುಗಳಿವೆ. ಅವನು {b} ಹಣ್ಣುಗಳನ್ನು ಕೊಡುತ್ತಾನೆ. ಈಗ ಎಷ್ಟು ಮಾವಿನಹಣ್ಣುಗಳು ಉಳಿದಿವೆ?"),
    "mul": ("There are {a} baskets and each basket has {b} apples. How many apples are there in all?",
            "{a} टोकरियाँ हैं और हर टोकरी में {b} सेब हैं। कुल कितने सेब हैं?",
            "{a} ಬುಟ್ಟಿಗಳಿವೆ ಮತ್ತು ಪ್ರತಿ ಬುಟ್ಟಿಯಲ್ಲಿ {b} ಸೇಬುಗಳಿವೆ. ಒಟ್ಟು ಎಷ್ಟು ಸೇಬುಗಳಿವೆ?"),
    "div": ("{a} apples are shared equally among {b} children. How many apples does each child get?",
            "{a} सेब {b} बच्चों में बराबर बाँटे जाते हैं। हर बच्चे को कितने सेब मिलेंगे?",
            "{a} ಸೇಬುಗಳನ್ನು {b} ಮಕ್ಕಳಿಗೆ ಸಮನಾಗಿ ಹಂಚಲಾಗುತ್ತದೆ. ಪ್ರತಿ ಮಗುವಿಗೆ ಎಷ್ಟು ಸೇಬುಗಳು ಸಿಗುತ್ತವೆ?"),
    "frac": ("What is {n}/{d} of {m}?", "{m} का {n}/{d} कितना होता है?", "{m} ರ {n}/{d} ಎಷ್ಟು?"),
    "money": ("A pen costs ₹{a} and a book costs ₹{b}. How much do they cost together?",
              "एक पेन ₹{a} का और एक किताब ₹{b} की है। दोनों मिलाकर कितने रुपये के हुए?",
              "ಒಂದು ಪೆನ್ ₹{a} ಮತ್ತು ಒಂದು ಪುಸ್ತಕ ₹{b}. ಎರಡೂ ಸೇರಿ ಎಷ್ಟು ರೂಪಾಯಿ?"),
    "measure": ("{a} m {b} cm is how many cm?", "{a} मीटर {b} सेंटीमीटर कितने सेंटीमीटर के बराबर है?",
                "{a} ಮೀಟರ್ {b} ಸೆಂಟಿಮೀಟರ್ ಎಂದರೆ ಎಷ್ಟು ಸೆಂಟಿಮೀಟರ್?"),
    "time": ("School starts at {h} o'clock and lasts {m} hours. At what o'clock does it end?",
             "स्कूल {h} बजे शुरू होता है और {m} घंटे चलता है। वह कितने बजे खत्म होगा?",
             "ಶಾಲೆ {h} ಗಂಟೆಗೆ ಶುರುವಾಗಿ {m} ಗಂಟೆಗಳ ಕಾಲ ನಡೆಯುತ್ತದೆ. ಅದು ಎಷ್ಟು ಗಂಟೆಗೆ ಮುಗಿಯುತ್ತದೆ?"),
    "perimeter": ("A rectangle is {l} m long and {w} m wide. What is its perimeter in metres?",
                  "एक आयत {l} मीटर लंबा और {w} मीटर चौड़ा है। उसका परिमाप कितने मीटर है?",
                  "ಒಂದು ಆಯತ {l} ಮೀಟರ್ ಉದ್ದ ಮತ್ತು {w} ಮೀಟರ್ ಅಗಲ ಇದೆ. ಅದರ ಸುತ್ತಳತೆ ಎಷ್ಟು ಮೀಟರ್?"),
    "area": ("A rectangle is {l} m long and {w} m wide. What is its area in square metres?",
             "एक आयत {l} मीटर लंबा और {w} मीटर चौड़ा है। उसका क्षेत्रफल कितने वर्ग मीटर है?",
             "ಒಂದು ಆಯತ {l} ಮೀಟರ್ ಉದ್ದ ಮತ್ತು {w} ಮೀಟರ್ ಅಗಲ ಇದೆ. ಅದರ ವಿಸ್ತೀರ್ಣ ಎಷ್ಟು ಚದರ ಮೀಟರ್?"),
    "percent": ("What is {p}% of {n}?", "{n} का {p}% कितना होता है?", "{n} ರ {p}% ಎಷ್ಟು?"),
    "alg_add": ("If x + {a} = {b}, what is x?", "यदि x + {a} = {b} है, तो x का मान क्या है?", "x + {a} = {b} ಆದರೆ x ನ ಬೆಲೆ ಎಷ್ಟು?"),
    "alg_mul": ("If {a}x = {b}, what is x?", "यदि {a}x = {b} है, तो x का मान क्या है?", "{a}x = {b} ಆದರೆ x ನ ಬೆಲೆ ಎಷ್ಟು?"),
}

MATHS_RANGES = {"place": (1, 5), "add": (1, 6), "sub": (1, 6), "mul": (2, 7), "div": (3, 7), "frac": (3, 8),
                "money": (1, 6), "measure": (2, 7), "time": (2, 5), "geometry": (3, 9), "percent": (6, 10),
                "algebra": (6, 10)}

ADD_R = {1: (2, 20), 2: (10, 99), 3: (50, 999), 4: (500, 9999), 5: (2000, 99999), 6: (10000, 999999)}
MUL_R = {2: ((2, 5), (2, 5)), 3: ((2, 10), (2, 10)), 4: ((10, 99), (2, 9)), 5: ((10, 99), (10, 40)),
         6: ((100, 999), (2, 12)), 7: ((100, 999), (10, 99))}
DIV_R = {3: ((2, 5), (2, 10)), 4: ((2, 9), (5, 20)), 5: ((5, 12), (10, 50)), 6: ((10, 25), (20, 100)), 7: ((12, 60), (30, 200))}
FRAC_K = {3: (1, 5), 4: (2, 10), 5: (3, 15), 6: (5, 30), 7: (10, 60), 8: (20, 100)}
MEAS_R = {2: (1, 5), 3: (1, 9), 4: (2, 20), 5: (5, 50), 6: (10, 99), 7: (20, 500)}
TIME_R = {2: (1, 3), 3: (1, 5), 4: (2, 8), 5: (3, 11)}
PERI_R = {3: (2, 12), 4: (3, 25), 5: (5, 60)}
AREA_R = {6: (5, 30), 7: (10, 60), 8: (20, 120), 9: (30, 300)}
PERCENTS = [10, 50, 20, 25, 5, 40, 15, 30, 60, 75]
PCT_K = {6: (1, 10), 7: (2, 20), 8: (5, 40), 9: (10, 100), 10: (20, 300)}
ALG_ADD = {6: (1, 30), 7: (5, 80)}
ALG_MUL = {8: (2, 20), 9: (5, 40), 10: (10, 80)}


def _scale(lo, hi, idx):
    return lo + (hi - lo) * idx / 9.0


def _rint(rng, lo, hi):
    lo = int(lo)
    return rng.randint(lo, max(lo, int(hi)))


def _numeric_options(ans, extra, rng, bounds=(1, None)):
    lo, hi = bounds
    ok = lambda v: v != ans and v >= lo and (hi is None or v <= hi)
    cands = {v for v in extra if ok(v)}
    for d in (1, -1, 10, -10, 2, -2, 100, -100, 5, -5, 3, -3):
        if len(cands) >= 8:
            break
        if ok(ans + d):
            cands.add(ans + d)
    options = rng.sample(sorted(cands), 3) + [ans]
    rng.shuffle(options)
    return [str(o) for o in options], options.index(ans)


def _maths(topic, g, idx):
    """-> (template key, params, answer, extra distractors, bounds)"""
    rng = random.Random(f"maths.{topic}.{g}.{idx}")
    if topic in ("add", "money"):
        m = _scale(*ADD_R[g], idx)
        a, b = _rint(rng, m * 0.6 + 1, m + 1), _rint(rng, m * 0.4 + 1, m * 0.9 + 1)
        return topic, {"a": a, "b": b}, a + b, [a + b + 10, a + b - 10, a - b if a > b else a + b + 1], (1, None)
    if topic == "sub":
        m = _scale(*ADD_R[g], idx)
        a = _rint(rng, m * 0.6 + 2, m + 2)
        b = _rint(rng, max(1, a * 0.2), max(1, a * 0.8))
        return topic, {"a": a, "b": b}, a - b, [a + b, a - b + 10, a - b - 10], (1, None)
    if topic == "mul":
        (la, ha), (lb, hb) = MUL_R[g]
        a, b = _rint(rng, la, _scale(la, ha, idx)), _rint(rng, lb, _scale(lb, hb, idx))
        return topic, {"a": a, "b": b}, a * b, [a + b, a * b + a, a * b - b], (1, None)
    if topic == "div":
        (ld, hd), (lq, hq) = DIV_R[g]
        b, q = _rint(rng, ld, _scale(ld, hd, idx)), _rint(rng, lq, _scale(lq, hq, idx))
        return topic, {"a": b * q, "b": b}, q, [q + 1, q - 1, b, b * q - b], (1, None)
    if topic == "frac":
        d = rng.choice([2, 4] if g == 3 else [2, 3, 4, 5, 6, 8, 10])
        n = 1 if d == 2 else rng.randint(1, d - 1)
        lo, hi = FRAC_K[g]
        k = _rint(rng, lo, _scale(lo, hi, idx))
        return topic, {"n": n, "d": d, "m": d * k}, n * k, [k, d * k - n * k, n * k + k], (1, None)
    if topic == "measure":
        lo, hi = MEAS_R[g]
        a, b = _rint(rng, 1, _scale(lo, hi, idx)), rng.randint(1, 99)
        return topic, {"a": a, "b": b}, a * 100 + b, [a * 10 + b, a * 100 + b * 10, a + b], (1, None)
    if topic == "time":
        lo, hi = TIME_R[g]
        h, m = rng.randint(1, 12), _rint(rng, lo, _scale(lo, hi, idx))
        ans = ((h + m - 1) % 12) + 1
        return topic, {"h": h, "m": m}, ans, [((ans + d - 1) % 12) + 1 for d in (1, -1, 2, -2, 3)], (1, 12)
    if topic == "geometry":
        if g <= 5:
            lo, hi = PERI_R[g]
            l = _rint(rng, lo, _scale(lo, hi, idx))
            w = _rint(rng, lo, l)
            return "perimeter", {"l": l, "w": w}, 2 * (l + w), [l + w, l * w, 2 * l + w], (1, None)
        lo, hi = AREA_R[g]
        l = _rint(rng, lo, _scale(lo, hi, idx))
        w = _rint(rng, lo, l)
        return "area", {"l": l, "w": w}, l * w, [2 * (l + w), l + w, l * w + l], (1, None)
    if topic == "percent":
        lo, hi = PCT_K[g]
        k = _rint(rng, lo, _scale(lo, hi, idx))
        n, p = 20 * k, PERCENTS[idx]
        return topic, {"p": p, "n": n}, p * n // 100, [p * n // 10, p * n // 1000 + 1, n - p * n // 100], (1, None)
    if topic == "algebra":
        if g <= 7:
            lo, hi = ALG_ADD[g]
            x, a = _rint(rng, lo, _scale(lo, hi, idx)), _rint(rng, 1, _scale(lo, hi, idx))
            return "alg_add", {"a": a, "b": x + a}, x, [x + a, abs(x - a) or x + 2, x + 2 * a], (1, None)
        lo, hi = ALG_MUL[g]
        a = _rint(rng, 2, _scale(2, 12, idx))
        x = _rint(rng, lo, _scale(lo, hi, idx))
        return "alg_mul", {"a": a, "b": a * x}, x, [a * x, x + a, a + x + 1], (1, None)
    # place value
    ndig = {1: 2, 2: 3, 3: 3, 4: 4, 5: 5}[g]
    digits = rng.sample(range(1, 10), ndig)
    pos = idx % ndig
    d = digits[pos]
    ans = d * 10 ** (ndig - pos - 1)
    n = int("".join(map(str, digits)))
    return "place", {"n": n, "d": d}, ans, [ans * 10, max(ans // 10, 1), d, ans + d, ans * 100], (1, None)


def maths_items():
    out = []
    for topic, (lo, hi) in MATHS_RANGES.items():
        for g in range(lo, hi + 1):
            for idx in range(C.N_LEVELS):
                tkey, params, ans, extra, bounds = _maths(topic, g, idx)
                rng = random.Random(f"opts.{topic}.{g}.{idx}")
                opts, ai = _numeric_options(ans, extra, rng, bounds)
                text = {l: MATHS_T[tkey][i].format(**params) for i, l in enumerate(C.LANGS)}
                out.append(_item(f"maths.{topic}.g{g}.{idx:02d}", "maths", f"maths.{topic}", g, g, item_b(idx),
                                 text, {l: list(opts) for l in C.LANGS}, ai))
    return out


# ---------------------------------------------------------------- facts (science, social)
def _starts(tiers, lo, hi):
    """Each tier's first class. The easiest tier starts at lo; harder tiers start later; all run to hi."""
    present = sorted(set(tiers))
    n = len(present)
    return {t: int(lo + (hi - lo) * p / n) for p, t in enumerate(present)}


def _word(key, i):
    return W[key][i] if key in W else key


def _slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


def _fact_items(subject, topic, lo, hi, facts, tag="f"):
    starts = _starts([f[3] for f in facts], lo, hi)
    out = []
    for n, (stem, ans, distract, tier) in enumerate(facts):
        rng = random.Random(f"{topic}.{tag}{n}")
        keys = [ans] + rng.sample(distract, 3)
        rng.shuffle(keys)
        text = {l: stem[i] for i, l in enumerate(C.LANGS)}
        options = {l: [_word(k, i) for k in keys] for i, l in enumerate(C.LANGS)}
        b = TIER_B[tier] + rng.uniform(-0.12, 0.12)
        out.append(_item(f"{topic}.{tag}{n:02d}", subject, topic, starts[tier], hi, b, text, options, keys.index(ans)))
    return out


def _category_items(subject, topic, lo, hi, categories, stems):
    entries = [(cat, e) for cat, lst in categories.items() for e in lst]
    starts = _starts([e[3] for _, e in entries], lo, hi)
    out = []
    for cat, e in entries:
        rng = random.Random(f"{topic}.{cat}.{e[0]}")
        pool = [x for c2, lst in categories.items() if c2 != cat for x in lst]
        picks = [e] + rng.sample(pool, 3)
        rng.shuffle(picks)
        text = {l: stems[cat][i] for i, l in enumerate(C.LANGS)}
        options = {l: [p[i] for p in picks] for i, l in enumerate(C.LANGS)}
        b = TIER_B[e[3]] + rng.uniform(-0.12, 0.12)
        out.append(_item(f"{topic}.{cat}-{_slug(e[0])}", subject, topic, starts[e[3]], hi, b, text, options, picks.index(e)))
    return out


def science_items():
    out = []
    out += _category_items("science", "science.living", 1, 5,
                           {"animal": ANIMALS, "bird": BIRDS, "fruit": FRUITS, "vegetable": VEGETABLES}, LIVING_STEMS)
    out += _fact_items("science", "science.body", 1, 5, BODY_FACTS)
    out += _category_items("science", "science.matter", 3, 8, {"solid": SOLIDS, "liquid": LIQUIDS, "gas": GASES}, MATTER_STEMS)
    out += _fact_items("science", "science.space", 3, 8, SPACE_FACTS)
    out += _fact_items("science", "science.plants", 3, 10, PLANT_FACTS)
    out += _fact_items("science", "science.energy", 6, 10, ENERGY_FACTS)
    # elements: the stem names an element, the choices are symbols (the same in every language)
    starts = _starts([t for _, _, t in ELEMENTS], 6, 10)
    for n, (k, sym, tier) in enumerate(ELEMENTS):
        rng = random.Random(f"chem.{k}")
        symbols = [sym] + rng.sample([s for _, s, _ in ELEMENTS if s != sym], 3)
        rng.shuffle(symbols)
        text = {l: ELEMENT_STEM[i].format(x=W[k][i]) for i, l in enumerate(C.LANGS)}
        out.append(_item(f"science.chemistry.e{n:02d}", "science", "science.chemistry", starts[tier], 10,
                         TIER_B[tier] + rng.uniform(-0.12, 0.12), text, {l: list(symbols) for l in C.LANGS}, symbols.index(sym)))
    return out


def social_items():
    out = []
    out += _fact_items("social", "social.symbols", 1, 5, SYMBOL_FACTS)
    out += _fact_items("social", "social.festivals", 1, 6, FESTIVAL_FACTS)
    out += _fact_items("social", "social.history", 5, 10, HISTORY_FACTS)
    out += _fact_items("social", "social.civics", 6, 10, CIVICS_FACTS)
    # states and capitals, asked both ways
    starts = _starts([t for _, _, t in STATES], 4, 10)
    for n, (st, cap, tier) in enumerate(STATES):
        rng = random.Random(f"states.{n}")
        for way, stem, ask, answer, pool in (("cap", CAPITAL_STEM, st, cap, [c for _, c, _ in STATES]),
                                              ("st", STATE_STEM, cap, st, [s for s, _, _ in STATES])):
            picks = [answer] + rng.sample([p for p in pool if p != answer], 3)
            rng.shuffle(picks)
            text = {l: stem[i].format(x=ask[i]) for i, l in enumerate(C.LANGS)}
            options = {l: [p[i] for p in picks] for i, l in enumerate(C.LANGS)}
            out.append(_item(f"social.states.{way}-{_slug(st[0])}", "social", "social.states", starts[tier], 10,
                             TIER_B[tier] + 0.1 * (way == "st") + rng.uniform(-0.12, 0.12), text, options, picks.index(answer)))
    return out


# ---------------------------------------------------------------- language lessons
LANG_SUBJECT = {"en": "english", "hi": "hindi", "kn": "kannada"}


def language_items():
    out = []
    starts = {0: 1, 1: 3, 2: 6}      # easy words from Class 1, medium from Class 3, harder from Class 6
    for target, subject in LANG_SUBJECT.items():
        ti = C.LANGS.index(target)
        shown = [l for l in C.LANGS if l != target]
        for n, v in enumerate(VOCAB):
            rng = random.Random(f"{subject}.{n}")
            others = rng.sample([x for x in VOCAB if x is not v], 3)
            picks = [v] + others
            rng.shuffle(picks)
            tier = v[3]
            b = TIER_B[tier] + rng.uniform(-0.12, 0.12)
            # find the word: asked in the learner's language, choices are target-language words
            text = {l: "" for l in C.LANGS}
            options = {l: [] for l in C.LANGS}
            for l in shown:
                li = C.LANGS.index(l)
                text[l] = FIND_STEM[li].format(t=LANG_NAME_IN[target][li], w=v[li])
                options[l] = [p[ti] for p in picks]
            out.append(_item(f"{subject}.find.{n:02d}", subject, f"{subject}.find", starts[tier], 10, b, text, options, picks.index(v)))
            # meaning: shown the target word, choices are meanings in the learner's language
            text = {l: "" for l in C.LANGS}
            options = {l: [] for l in C.LANGS}
            for l in shown:
                li = C.LANGS.index(l)
                text[l] = MEANING_STEM[li].format(t=LANG_NAME_IN[target][li], w=v[ti])
                options[l] = [p[li] for p in picks]
            out.append(_item(f"{subject}.meaning.{n:02d}", subject, f"{subject}.meaning", starts[tier], 10, b + 0.1, text, options,
                             picks.index(v)))
    return out


def all_items():
    return maths_items() + science_items() + social_items() + language_items()
