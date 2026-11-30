"""Fresh maths questions, made on demand.

generate(topic, grade, idx, rng) returns one new question: several wordings ("templates") per topic,
random numbers scaled to the class and to the difficulty step idx (0 easy .. 9 hard), and four
choices. Every wrong choice carries a mistake code (see advice.py), so a wrong answer says
something about *why* it was wrong.

NOTE: the Hindi and Kannada wording is a machine-assisted DRAFT, like the rest of the item bank.
"""
import random

from . import config as C
from .content import (ADD_R, ALG_ADD, ALG_MUL, AREA_R, DIV_R, FRAC_K, MATHS_RANGES, MATHS_T, MEAS_R, MUL_R,
                      PCT_K, PERI_R, TIME_R, _rint, _scale)
from .recommender import item_b

TOPICS = [f"maths.{t}" for t in MATHS_RANGES]

# template key -> (English, Hindi, Kannada). The wordings in content.MATHS_T are reused too.
T = dict(MATHS_T)
T.update({
    "place_digit": ("In the number {n}, which digit is in the {p} place?",
                    "संख्या {n} में {p} के स्थान पर कौन सा अंक है?",
                    "{n} ಸಂಖ್ಯೆಯಲ್ಲಿ {p} ಸ್ಥಾನದಲ್ಲಿರುವ ಅಂಕೆ ಯಾವುದು?"),
    "place_build": ("Which number is the same as {x}?", "{x} किस संख्या के बराबर है?", "{x} ಯಾವ ಸಂಖ್ಯೆಗೆ ಸಮ?"),
    "add_bare": ("What is {a} + {b}?", "{a} + {b} कितना होता है?", "{a} + {b} ಎಷ್ಟು?"),
    "add_lib": ("A library has {a} story books and {b} science books. How many books are there in all?",
                "एक पुस्तकालय में {a} कहानी की किताबें और {b} विज्ञान की किताबें हैं। कुल कितनी किताबें हैं?",
                "ಒಂದು ಗ್ರಂಥಾಲಯದಲ್ಲಿ {a} ಕಥೆ ಪುಸ್ತಕಗಳು ಮತ್ತು {b} ವಿಜ್ಞಾನ ಪುಸ್ತಕಗಳಿವೆ. ಒಟ್ಟು ಎಷ್ಟು ಪುಸ್ತಕಗಳಿವೆ?"),
    "add_missing": ("What number added to {a} gives {c}?", "{a} में कौन सी संख्या जोड़ने पर {c} मिलता है?",
                    "{a} ಗೆ ಯಾವ ಸಂಖ್ಯೆ ಕೂಡಿಸಿದರೆ {c} ಸಿಗುತ್ತದೆ?"),
    "sub_bare": ("What is {a} − {b}?", "{a} − {b} कितना होता है?", "{a} − {b} ಎಷ್ಟು?"),
    "sub_bus": ("A bus has {a} people. {b} people get off. How many people are still on the bus?",
                "एक बस में {a} लोग हैं। {b} लोग उतर जाते हैं। बस में अब कितने लोग हैं?",
                "ಒಂದು ಬಸ್‌ನಲ್ಲಿ {a} ಜನರಿದ್ದಾರೆ. {b} ಜನರು ಇಳಿಯುತ್ತಾರೆ. ಈಗ ಬಸ್‌ನಲ್ಲಿ ಎಷ್ಟು ಜನರಿದ್ದಾರೆ?"),
    "sub_more": ("One box has {a} beads and another has {b} beads. How many more beads are in the first box?",
                 "एक डिब्बे में {a} मोती और दूसरे में {b} मोती हैं। पहले डिब्बे में कितने मोती ज़्यादा हैं?",
                 "ಒಂದು ಡಬ್ಬಿಯಲ್ಲಿ {a} ಮಣಿಗಳು ಮತ್ತು ಇನ್ನೊಂದರಲ್ಲಿ {b} ಮಣಿಗಳಿವೆ. ಮೊದಲ ಡಬ್ಬಿಯಲ್ಲಿ ಎಷ್ಟು ಮಣಿಗಳು ಹೆಚ್ಚಿವೆ?"),
    "mul_bare": ("What is {a} × {b}?", "{a} × {b} कितना होता है?", "{a} × {b} ಎಷ್ಟು?"),
    "mul_rows": ("A hall has {a} rows with {b} chairs in each row. How many chairs are there?",
                 "एक हॉल में {a} पंक्तियाँ हैं और हर पंक्ति में {b} कुर्सियाँ हैं। कुल कितनी कुर्सियाँ हैं?",
                 "ಒಂದು ಸಭಾಂಗಣದಲ್ಲಿ {a} ಸಾಲುಗಳಿವೆ ಮತ್ತು ಪ್ರತಿ ಸಾಲಿನಲ್ಲಿ {b} ಕುರ್ಚಿಗಳಿವೆ. ಒಟ್ಟು ಎಷ್ಟು ಕುರ್ಚಿಗಳಿವೆ?"),
    "div_bare": ("What is {a} ÷ {b}?", "{a} ÷ {b} कितना होता है?", "{a} ÷ {b} ಎಷ್ಟು?"),
    "div_boxes": ("{a} pencils are packed in boxes of {b}. How many boxes are needed?",
                  "{a} पेंसिलें डिब्बों में रखी जाती हैं और हर डिब्बे में {b} पेंसिलें आती हैं। कितने डिब्बे चाहिए?",
                  "{a} ಪೆನ್ಸಿಲ್‌ಗಳನ್ನು ತಲಾ {b} ರಂತೆ ಡಬ್ಬಿಗಳಲ್ಲಿ ಇಡಲಾಗುತ್ತದೆ. ಎಷ್ಟು ಡಬ್ಬಿಗಳು ಬೇಕು?"),
    "frac_story": ("There are {m} balloons and {n}/{d} of them are red. How many balloons are red?",
                   "{m} गुब्बारों में से {n}/{d} लाल हैं। कितने गुब्बारे लाल हैं?",
                   "{m} ಬಲೂನುಗಳಲ್ಲಿ {n}/{d} ಭಾಗ ಕೆಂಪು. ಎಷ್ಟು ಬಲೂನುಗಳು ಕೆಂಪು?"),
    "frac_left": ("Meena had {m} stickers and gave away {n}/{d} of them. How many stickers are left?",
                  "मीना के पास {m} स्टिकर थे। उसने उनमें से {n}/{d} दे दिए। कितने स्टिकर बचे?",
                  "ಮೀನಾಳ ಬಳಿ {m} ಸ್ಟಿಕ್ಕರ್‌ಗಳಿದ್ದವು. ಅವಳು ಅವುಗಳಲ್ಲಿ {n}/{d} ಭಾಗ ಕೊಟ್ಟಳು. ಎಷ್ಟು ಸ್ಟಿಕ್ಕರ್‌ಗಳು ಉಳಿದವು?"),
    "money_change": ("A toy costs ₹{a}. You pay ₹{c}. How much money do you get back?",
                     "एक खिलौना ₹{a} का है। आप ₹{c} देते हैं। आपको कितने रुपये वापस मिलेंगे?",
                     "ಒಂದು ಆಟಿಕೆಯ ಬೆಲೆ ₹{a}. ನೀವು ₹{c} ಕೊಡುತ್ತೀರಿ. ನಿಮಗೆ ಎಷ್ಟು ರೂಪಾಯಿ ಮರಳಿ ಸಿಗುತ್ತದೆ?"),
    "money_many": ("One notebook costs ₹{a}. What do {k} notebooks cost?",
                   "एक कॉपी ₹{a} की है। {k} कॉपियाँ कितने रुपये की होंगी?",
                   "ಒಂದು ನೋಟ್‌ಬುಕ್‌ನ ಬೆಲೆ ₹{a}. {k} ನೋಟ್‌ಬುಕ್‌ಗಳ ಬೆಲೆ ಎಷ್ಟು?"),
    "measure_km": ("{a} km {b} m is how many metres?", "{a} किलोमीटर {b} मीटर कितने मीटर के बराबर है?",
                   "{a} ಕಿಲೋಮೀಟರ್ {b} ಮೀಟರ್ ಎಂದರೆ ಎಷ್ಟು ಮೀಟರ್?"),
    "measure_kg": ("{a} kg {b} g is how many grams?", "{a} किलोग्राम {b} ग्राम कितने ग्राम के बराबर है?",
                   "{a} ಕಿಲೋಗ್ರಾಂ {b} ಗ್ರಾಂ ಎಂದರೆ ಎಷ್ಟು ಗ್ರಾಂ?"),
    "time_mins": ("{h} hours {m} minutes is how many minutes?", "{h} घंटे {m} मिनट कितने मिनट के बराबर है?",
                  "{h} ಗಂಟೆ {m} ನಿಮಿಷ ಎಂದರೆ ಎಷ್ಟು ನಿಮಿಷ?"),
    "peri_square": ("Each side of a square is {s} m. What is its perimeter in metres?",
                    "एक वर्ग की हर भुजा {s} मीटर है। उसका परिमाप कितने मीटर है?",
                    "ಒಂದು ಚೌಕದ ಪ್ರತಿ ಬಾಹು {s} ಮೀಟರ್. ಅದರ ಸುತ್ತಳತೆ ಎಷ್ಟು ಮೀಟರ್?"),
    "area_square": ("Each side of a square is {s} m. What is its area in square metres?",
                    "एक वर्ग की हर भुजा {s} मीटर है। उसका क्षेत्रफल कितने वर्ग मीटर है?",
                    "ಒಂದು ಚೌಕದ ಪ್ರತಿ ಬಾಹು {s} ಮೀಟರ್. ಅದರ ವಿಸ್ತೀರ್ಣ ಎಷ್ಟು ಚದರ ಮೀಟರ್?"),
    "percent_off": ("A bag costs ₹{n}. There is a {p}% discount. What is the price after the discount, in rupees?",
                    "एक बस्ता ₹{n} का है। उस पर {p}% की छूट है। छूट के बाद कीमत कितने रुपये है?",
                    "ಒಂದು ಚೀಲದ ಬೆಲೆ ₹{n}. ಅದರ ಮೇಲೆ {p}% ರಿಯಾಯಿತಿ ಇದೆ. ರಿಯಾಯಿತಿಯ ನಂತರ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ?"),
    "percent_of_what": ("{part} marks out of {n} is what percent?", "{n} में से {part} अंक कितने प्रतिशत हैं?",
                        "{n} ರಲ್ಲಿ {part} ಅಂಕಗಳು ಶೇಕಡಾ ಎಷ್ಟು?"),
    "alg_sub": ("If x − {a} = {b}, what is x?", "यदि x − {a} = {b} है, तो x का मान क्या है?", "x − {a} = {b} ಆದರೆ x ನ ಬೆಲೆ ಎಷ್ಟು?"),
    "alg_two": ("If {a}x + {c} = {b}, what is x?", "यदि {a}x + {c} = {b} है, तो x का मान क्या है?",
                "{a}x + {c} = {b} ಆದರೆ x ನ ಬೆಲೆ ಎಷ್ಟು?"),
})

PLACES = [("ones", "इकाई", "ಬಿಡಿ"), ("tens", "दहाई", "ಹತ್ತರ"), ("hundreds", "सैकड़े", "ನೂರರ"),
          ("thousands", "हज़ार", "ಸಾವಿರದ"), ("ten thousands", "दस हज़ार", "ಹತ್ತು ಸಾವಿರದ")]


def grade_range(topic):
    return MATHS_RANGES[topic.split(".", 1)[1]]


def clamp_grade(topic, grade):
    """The nearest class this topic is generated for."""
    lo, hi = grade_range(topic)
    return max(lo, min(hi, grade))


def _column_bug(a, b):
    """The classic subtraction slip: taking the smaller digit from the larger in every column."""
    sa, sb = str(a), str(b).rjust(len(str(a)), "0")
    return int("".join(str(abs(int(x) - int(y))) for x, y in zip(sa, sb)))


def _no_carry(a, b):
    """Adding column by column and dropping every carry."""
    out, place = 0, 1
    while a or b:
        out += ((a % 10 + b % 10) % 10) * place
        a, b, place = a // 10, b // 10, place * 10
    return out


# Each maker returns (template, {param: value} or (en, hi, kn) param dicts, answer, [(wrong, code)], (low, high))
def _place(g, idx, rng):
    ndig = {1: 2, 2: 3, 3: 3, 4: 4, 5: 5}[g]
    digits = rng.sample(range(1, 10), ndig)
    n = int("".join(map(str, digits)))
    pos = rng.randrange(ndig)
    d, power = digits[pos], ndig - pos - 1
    form = rng.choice(["place", "place_digit", "place_build"])
    if form == "place":
        ans = d * 10 ** power
        wrong = [(d, "face_value"), (ans * 10, "wrong_place"), (ans // 10 or ans * 100, "wrong_place"), (ans + d, "calc")]
        return form, {"n": n, "d": d}, ans, wrong, (1, None)
    if form == "place_digit":
        params = [{"n": n, "p": PLACES[power][i]} for i in range(3)]
        wrong = [(x, "wrong_place") for x in digits if x != d]
        return form, params, d, wrong, (1, 9)
    expanded = " + ".join(str(x * 10 ** (ndig - i - 1)) for i, x in enumerate(digits))
    swapped = digits[:]
    swapped[0], swapped[1] = swapped[1], swapped[0]
    join = lambda ds: int("".join(map(str, ds)))
    wrong = [(join(swapped), "digit_order"), (join(digits[::-1]), "digit_order"), (sum(digits), "face_value"), (n * 10, "wrong_place")]
    return form, {"x": expanded}, n, wrong, (1, None)


def _add(g, idx, rng):
    m = _scale(*ADD_R[g], idx)
    a, b = _rint(rng, m * 0.6 + 1, m + 1), _rint(rng, m * 0.4 + 1, m * 0.9 + 1)
    total = a + b
    form = rng.choice(["add", "add_bare", "add_lib"] + (["add_missing"] if idx >= 4 else []))
    if form == "add_missing":
        return form, {"a": a, "c": total}, b, [(total + a, "added_instead"), (b + 10, "borrow"), (b - 10, "borrow")], (1, None)
    wrong = [(_no_carry(a, b), "carry"), (total - 10, "carry"), (abs(a - b), "subtracted_instead"), (total + 10, "carry")]
    return form, {"a": a, "b": b}, total, wrong, (1, None)


def _sub(g, idx, rng):
    m = _scale(*ADD_R[g], idx)
    a = _rint(rng, m * 0.6 + 2, m + 2)
    b = _rint(rng, max(1, a * 0.2), max(1, a * 0.8))
    form = rng.choice(["sub", "sub_bare", "sub_bus", "sub_more"])
    ans = a - b
    wrong = [(a + b, "added_instead"), (_column_bug(a, b), "borrow"), (ans + 10, "borrow"), (ans - 10, "borrow")]
    return form, {"a": a, "b": b}, ans, wrong, (1, None)


def _mul(g, idx, rng):
    (la, ha), (lb, hb) = MUL_R[g]
    a, b = _rint(rng, la, _scale(la, ha, idx)), _rint(rng, lb, _scale(lb, hb, idx))
    form = rng.choice(["mul", "mul_bare", "mul_rows"])
    ans = a * b
    wrong = [(a + b, "added_instead"), (ans + a, "times_table"), (ans - b, "times_table"), (ans - 10, "carry"), (ans + 10, "carry")]
    return form, {"a": a, "b": b}, ans, wrong, (1, None)


def _div(g, idx, rng):
    (ld, hd), (lq, hq) = DIV_R[g]
    b, q = _rint(rng, ld, _scale(ld, hd, idx)), _rint(rng, lq, _scale(lq, hq, idx))
    a = b * q
    form = rng.choice(["div", "div_bare", "div_boxes"])
    wrong = [(q + 1, "times_table"), (q - 1, "times_table"), (a - b, "subtracted_instead"), (b, "divisor_as_answer"), (q * 10, "extra_zero")]
    return form, {"a": a, "b": b}, q, wrong, (1, None)


def _frac(g, idx, rng):
    d = rng.choice([2, 4] if g == 3 else [2, 3, 4, 5, 6, 8, 10])
    n = 1 if d == 2 else rng.randint(1, d - 1)
    lo, hi = FRAC_K[g]
    k = _rint(rng, lo, _scale(lo, hi, idx) + 3)
    m = d * k
    form = rng.choice(["frac", "frac_story"] + (["frac_left"] if idx >= 3 else []))
    if form == "frac_left":
        ans = m - n * k
        wrong = [(n * k, "forgot_step"), (k, "one_part"), (m - n, "subtracted_top"), (ans + k, "calc")]
    else:
        ans = n * k
        wrong = [(k, "one_part"), (m - n * k, "other_part"), (m - n, "subtracted_top"), (m * n, "no_divide"), (ans + d, "calc")]
    return form, {"n": n, "d": d, "m": m}, ans, wrong, (1, None)


def _money(g, idx, rng):
    m = _scale(*ADD_R[g], idx)
    a, b = _rint(rng, m * 0.6 + 2, m + 2), _rint(rng, m * 0.4 + 1, m * 0.9 + 1)
    form = rng.choice(["money", "money_change"] + (["money_many"] if g >= 3 else []))
    if form == "money_change":
        c = a + b
        return form, {"a": a, "c": c}, b, [(c + a, "added_instead"), (b + 10, "borrow"), (b - 10, "borrow"), (a, "copied_number")], (1, None)
    if form == "money_many":
        k = rng.randint(2, 3 + idx)
        return form, {"a": a, "k": k}, a * k, [(a + k, "added_instead"), (a * (k - 1), "times_table"), (a * (k + 1), "times_table")], (1, None)
    return form, {"a": a, "b": b}, a + b, [(abs(a - b), "subtracted_instead"), (_no_carry(a, b), "carry"), (a + b + 10, "carry"), (a + b - 10, "carry")], (1, None)


def _measure(g, idx, rng):
    lo, hi = MEAS_R[g]
    a = _rint(rng, 1, _scale(lo, hi, idx) + 3)
    form = rng.choice(["measure"] + (["measure_km", "measure_kg"] if g >= 4 else []))
    per = 100 if form == "measure" else 1000
    b = rng.randint(1, 99) if per == 100 else rng.randint(1, 19) * 50
    ans = a * per + b
    wrong = [(a * (per // 10) + b, "conversion"), (a * per * 10 + b, "conversion"), (a + b, "no_conversion"), (a * per, "forgot_step")]
    return form, {"a": a, "b": b}, ans, wrong, (1, None)


def _time(g, idx, rng):
    lo, hi = TIME_R[g]
    form = rng.choice(["time"] + (["time_mins"] if g >= 3 else []))
    if form == "time_mins":
        h, m = rng.randint(1, 3 + idx // 2), rng.randint(1, 11) * 5
        ans = h * 60 + m
        return form, {"h": h, "m": m}, ans, [(h * 100 + m, "time_as_hundred"), (h + m, "no_conversion"), (h * 60, "forgot_step")], (1, None)
    h, m = rng.randint(1, 12), _rint(rng, lo, _scale(lo, hi, idx) + 1)
    wrap = lambda v: ((v - 1) % 12) + 1
    ans = wrap(h + m)
    wrong = [(wrap(h - m), "subtracted_instead"), (wrap(ans + 1), "counting"), (wrap(ans - 1), "counting"), (wrap(ans + 2), "counting")]
    return "time", {"h": h, "m": m}, ans, wrong, (1, 12)


def _geometry(g, idx, rng):
    square = rng.random() < 0.3
    if g <= 5:
        lo, hi = PERI_R[g]
        l = _rint(rng, lo + 1, _scale(lo, hi, idx) + 3)
        w = _rint(rng, lo, l - 1)
        if square:
            return "peri_square", {"s": l}, 4 * l, [(l * l, "area_for_perimeter"), (2 * l, "half_perimeter"), (l + 4, "added_instead")], (1, None)
        wrong = [(l + w, "half_perimeter"), (l * w, "area_for_perimeter"), (2 * l + w, "missed_side")]
        return "perimeter", {"l": l, "w": w}, 2 * (l + w), wrong, (1, None)
    lo, hi = AREA_R[g]
    l = _rint(rng, lo + 1, _scale(lo, hi, idx) + 3)
    w = _rint(rng, lo, l - 1)
    if square:
        return "area_square", {"s": l}, l * l, [(4 * l, "perimeter_for_area"), (2 * l, "added_instead"), (l * l + l, "times_table")], (1, None)
    wrong = [(2 * (l + w), "perimeter_for_area"), (l + w, "added_instead"), (l * w + l, "times_table")]
    return "area", {"l": l, "w": w}, l * w, wrong, (1, None)


def _percent(g, idx, rng):
    lo, hi = PCT_K[g]
    n = 20 * _rint(rng, lo, _scale(lo, hi, idx) + 3)
    easy, hard = [10, 50, 25, 20], [5, 15, 30, 35, 40, 45, 60, 75]
    p = rng.choice(easy if idx < 4 else easy + hard)
    amount = p * n // 100
    form = rng.choice(["percent", "percent_off"] + (["percent_of_what"] if idx >= 3 else []))
    if form == "percent_off":
        ans = n - amount
        wrong = [(amount, "forgot_step"), (n - p, "percent_as_amount"), (n + amount, "added_instead"), (ans + 10, "calc")]
        return form, {"p": p, "n": n}, ans, wrong, (1, None)
    if form == "percent_of_what":
        wrong = [(amount, "percent_as_amount"), (100 - p, "other_part"), (p + 5, "calc"), (p * 2, "calc")]
        return form, {"part": amount, "n": n}, p, wrong, (1, None)
    wrong = [(n * p // 10, "decimal_place"), (n - p, "percent_as_amount"), (n - amount, "other_part"), (amount + p, "calc")]
    return form, {"p": p, "n": n}, amount, wrong, (1, None)


def _algebra(g, idx, rng):
    if g <= 7:
        lo, hi = ALG_ADD[g]
        x, a = _rint(rng, lo + 1, _scale(lo, hi, idx) + 6), _rint(rng, 1, _scale(lo, hi, idx) + 6)
        if rng.random() < 0.5:
            return "alg_add", {"a": a, "b": x + a}, x, [(x + 2 * a, "same_operation"), (x + a, "copied_number"), (x + 1, "calc")], (1, None)
        b = x
        ans = b + a
        return "alg_sub", {"a": a, "b": b}, ans, [(abs(b - a), "same_operation"), (b, "copied_number"), (ans + 1, "calc")], (1, None)
    lo, hi = ALG_MUL[g]
    a = _rint(rng, 2, _scale(3, 12, idx))
    x = _rint(rng, lo, _scale(lo, hi, idx) + 3)
    if idx >= 4:
        c = rng.randint(2, 9 + idx * 3)
        b = a * x + c
        wrong = [((b + c) // a, "same_operation"), (b - c, "no_divide"), (b // a, "forgot_step"), (x + 1, "calc")]
        return "alg_two", {"a": a, "b": b, "c": c}, x, wrong, (1, None)
    b = a * x
    return "alg_mul", {"a": a, "b": b}, x, [(b * a, "same_operation"), (b - a, "subtracted_instead"), (x + 1, "calc"), (x + a, "calc")], (1, None)


MAKERS = {"place": _place, "add": _add, "sub": _sub, "mul": _mul, "div": _div, "frac": _frac, "money": _money,
          "measure": _measure, "time": _time, "geometry": _geometry, "percent": _percent, "algebra": _algebra}


def _choices(ans, wrong, bounds, rng):
    """Three wrong choices with their mistake codes, preferring real mistakes over nearby numbers."""
    lo, hi = bounds
    ok = lambda v: v != ans and v >= lo and (hi is None or v <= hi)
    found = {}
    for v, code in wrong:
        if ok(v) and v not in found:
            found[v] = code
    picked = rng.sample(list(found), min(3, len(found)))
    for d in (1, -1, 2, -2, 10, -10, 3, -3, 4, 5, 6):
        if len(picked) >= 3:
            break
        v = ans + d
        if ok(v) and v not in picked:
            picked.append(v)
            found[v] = "calc"
    values = picked + [ans]
    rng.shuffle(values)
    return [str(v) for v in values], values.index(ans), [None if v == ans else found[v] for v in values]


def generate(topic, grade, idx, rng=None):
    """One new question for a maths topic. grade is clamped to the classes the topic is made for."""
    rng = rng or random.Random(random.SystemRandom().getrandbits(64))
    name = topic.split(".", 1)[1]
    g = clamp_grade(topic, grade)
    idx = max(0, min(C.N_LEVELS - 1, int(idx)))
    template, params, ans, wrong, bounds = MAKERS[name](g, idx, rng)
    per_lang = params if isinstance(params, list) else [params] * len(C.LANGS)
    options, answer, mistakes = _choices(ans, wrong, bounds, rng)
    return {"subject": "maths", "topic": topic, "grade": g, "difficulty": item_b(idx), "template": template,
            "text": {l: T[template][i].format(**per_lang[i]) for i, l in enumerate(C.LANGS)},
            "options": {l: list(options) for l in C.LANGS}, "answer": answer, "mistakes": mistakes}


def idx_for(target_b):
    """The difficulty step whose difficulty is nearest to target_b."""
    return max(0, min(C.N_LEVELS - 1, int(round((target_b - C.B_MIN) / C.B_STEP))))
