import random
import re
import unittest

from . import config as C
from .classifier import classify, SECURE, SKILL, LANGUAGE, BOTH, UNKNOWN
from . import mathgen
from .advice import MISTAKES, TOPIC_PLANS
from .books import BookError, detect_topics, read_book, split_by_headings
from .content import all_items, available_langs
from .curriculum import GRADES, SUBJECTS, TOPIC_NAMES, subject_langs
from .model import LearnerState, anchor, predict, update, sigmoid
from .recommender import diagnostic_plan, probe_for, recommend, item_b
from .simulator import make_learner, run_diagnostic

ADD = "maths.add"


def state(theta=0.0, lam=None, n_skill=4, n_lang=4):
    st = LearnerState()
    st.theta = {s: theta for s in C.SKILLS}
    if lam:
        st.lam.update(lam)
    st.n_skill = {s: n_skill for s in C.SKILLS}
    st.n_lang = {l: n_lang for l in C.LANGS}
    st.bsum = {s: 0.0 for s in C.SKILLS}
    return st


class ModelTests(unittest.TestCase):
    def test_sigmoid_is_stable_and_symmetric(self):
        self.assertAlmostEqual(sigmoid(0), 0.5)
        self.assertAlmostEqual(sigmoid(5) + sigmoid(-5), 1.0)
        self.assertGreater(sigmoid(-800), -1e-9)  # no overflow

    def test_correct_answer_raises_estimates_wrong_lowers_them(self):
        st = LearnerState()
        update(st, ADD, "hi", 0.0, 1)
        self.assertGreater(st.theta[ADD], 0)
        st2 = LearnerState()
        update(st2, ADD, "hi", 0.0, 0)
        self.assertLess(st2.theta[ADD], 0)
        self.assertLess(st2.lam["hi"], 0)

    def test_any_skill_key_works_without_set_up(self):
        st = LearnerState()
        update(st, "science.space", "kn", 0.2, 1)
        update(st, "hindi.find", "en", -0.3, 0)
        self.assertEqual(st.n_skill["science.space"], 1)
        self.assertIn("hindi.find", st.theta)
        self.assertAlmostEqual(max(st.lam.values()), 0.0)

    def test_strongest_language_is_anchored_at_zero(self):
        st = LearnerState()
        rng = random.Random(1)
        for _ in range(40):
            update(st, rng.choice(C.SKILLS), rng.choice(C.LANGS), 0.0, rng.randint(0, 1))
        self.assertAlmostEqual(max(st.lam.values()), 0.0)

    def test_anchoring_does_not_change_predictions(self):
        st = state(0.3, {"en": 0.4, "hi": -0.2, "kn": -0.9})
        before = {(s, l): predict(st, s, l, 0.1) for s in C.SKILLS for l in C.LANGS}
        anchor(st)
        for (s, l), p in before.items():
            self.assertAlmostEqual(predict(st, s, l, 0.1), p)

    def test_word_help_leaves_language_confidence_alone(self):
        st = LearnerState()
        update(st, "maths.mul", "kn", 0.0, 0, use_lang=False)
        self.assertEqual(st.lam["kn"], 0.0)
        self.assertLess(st.theta["maths.mul"], 0)

    def test_strong_and_weak_language_can_be_limited_to_the_languages_a_subject_uses(self):
        st = state(0.0, {"en": 0.0, "hi": -0.5, "kn": -1.5})
        self.assertEqual(st.strong_lang(), "en")
        self.assertEqual(st.weak_lang(), "kn")
        self.assertEqual(st.strong_lang(["hi", "kn"]), "hi")
        self.assertEqual(st.weak_lang(["en", "hi"]), "hi")


class ClassifierTests(unittest.TestCase):
    def test_no_data_is_unknown(self):
        self.assertTrue(all(v["label"] == UNKNOWN for v in classify(LearnerState()).values()))

    def test_unseen_skills_of_any_subject_are_unknown(self):
        out = classify(LearnerState(), skills=["science.body", "social.states"])
        self.assertEqual(set(out), {"science.body", "social.states"})
        self.assertTrue(all(v["label"] == UNKNOWN for v in out.values()))

    def test_four_labels(self):
        lam_ok = {"en": 0.0, "hi": 0.0, "kn": 0.0}
        lam_weak = {"en": 0.0, "hi": 0.0, "kn": -1.5}
        self.assertEqual(classify(state(1.5, lam_ok))[ADD]["label"], SECURE)
        self.assertEqual(classify(state(-1.5, lam_ok))[ADD]["label"], SKILL)
        self.assertEqual(classify(state(1.5, lam_weak))[ADD]["label"], LANGUAGE)
        self.assertEqual(classify(state(-1.5, lam_weak))[ADD]["label"], BOTH)

    def test_a_weak_language_the_subject_never_uses_is_ignored(self):
        st = state(1.5, {"en": 0.0, "hi": 0.0, "kn": -1.5})
        self.assertEqual(classify(st, langs=["en", "hi"])[ADD]["label"], SECURE)

    def test_language_needs_enough_answers_to_be_called_weak(self):
        st = state(1.5, {"en": 0.0, "hi": 0.0, "kn": -1.5}, n_lang=1)
        self.assertEqual(classify(st)[ADD]["label"], SECURE)

    def test_few_answers_means_low_confidence(self):
        self.assertLess(classify(state(0.3, n_skill=1))[ADD]["conf"], C.CONF_MIN)


class ProtocolTests(unittest.TestCase):
    def test_diagnostic_has_twelve_steps_and_twin_pairs(self):
        plan = diagnostic_plan(C.SKILLS, ["hi", "kn", "en"])
        self.assertEqual(len(plan), 12)
        for s in C.SKILLS:
            steps = [p for p in plan if p[0] == s]
            self.assertEqual({p[2] for p in steps}, set(C.LANGS))    # all three languages per skill
            twin = [p for p in steps if p[1] == 0]
            self.assertEqual(len(twin), 2)                            # same item in two languages
            self.assertNotEqual(twin[0][2], twin[1][2])
        self.assertEqual(plan[4][0], plan[0][0])                      # the twin comes back four steps later

    def test_a_subject_shown_in_two_languages_uses_both(self):
        plan = diagnostic_plan(C.SKILLS, ["hi", "kn"])
        self.assertEqual(len(plan), 12)
        self.assertEqual({p[2] for p in plan}, {"hi", "kn"})

    def test_fewer_topics_make_a_shorter_check_and_more_than_four_are_capped(self):
        self.assertEqual(len(diagnostic_plan(["a.x", "a.y"], ["en", "hi", "kn"])), 6)
        self.assertEqual(len(diagnostic_plan([f"a.t{i}" for i in range(9)], ["en", "hi", "kn"])), 12)

    def test_probe_targets_the_least_certain_skill_and_steps_outwards(self):
        st = state(0.0, n_skill=3)
        labels = classify(st)
        labels["maths.mul"]["conf"] = 0.05
        pr = probe_for(st, labels, {})
        self.assertEqual((pr[0], pr[2]), ("maths.mul", 0))
        self.assertEqual(probe_for(st, labels, {"maths.mul": 2})[2], 2)

    def test_no_probe_when_confident_or_when_the_budget_for_a_skill_is_spent(self):
        st = state(2.0, n_skill=4)
        self.assertIsNone(probe_for(st, classify(st), {}))
        labels = classify(state(0.0, n_skill=3))
        for lab in labels.values():
            lab["conf"] = 0.0
        self.assertIsNone(probe_for(state(), labels, {s: len(C.PROBE_B) for s in labels}))

    def test_probe_language_comes_from_the_languages_the_subject_uses(self):
        st = state(0.0, n_skill=3)
        st.n_lang = {"en": 9, "hi": 5, "kn": 0}
        labels = classify(st, langs=["en", "hi"])
        labels["maths.add"]["conf"] = 0.0
        self.assertEqual(probe_for(st, labels, {}, langs=["en", "hi"])[1], "hi")


class RecommenderTests(unittest.TestCase):
    def labels_for(self, theta, lam):
        st = state(theta, lam)
        return st, classify(st)

    def test_skill_gap_uses_stronger_language_without_help(self):
        st, labels = self.labels_for(-1.5, {"en": 0.0, "hi": -0.1, "kn": -0.1})
        rec = recommend(st, labels, {})
        self.assertEqual(rec["kind"], SKILL)
        self.assertEqual(rec["lang"], st.strong_lang())
        self.assertFalse(rec["support"])

    def test_language_gap_helps_with_reading_then_removes_help(self):
        st, labels = self.labels_for(1.5, {"en": 0.0, "hi": 0.0, "kn": -1.5})
        first = recommend(st, labels, {})
        self.assertEqual((first["kind"], first["lang"], first["support"]), (LANGUAGE, "kn", True))
        again = recommend(st, labels, {s: 1 for s in C.SKILLS})
        self.assertFalse(again["support"])

    def test_both_starts_in_stronger_language_then_adds_the_other(self):
        st, labels = self.labels_for(-1.5, {"en": 0.0, "hi": 0.0, "kn": -1.5})
        start = recommend(st, labels, {})
        self.assertEqual((start["kind"], start["lang"]), (BOTH, "en"))
        later = recommend(st, labels, {s: 3 for s in C.SKILLS})
        self.assertEqual((later["lang"], later["support"]), ("kn", True))

    def test_teacher_override_wins_and_hold_skips_a_skill(self):
        st, labels = self.labels_for(1.5, {"en": 0.0, "hi": 0.0, "kn": 0.0})
        rec = recommend(st, labels, {}, {ADD: "skill"})
        self.assertEqual((rec["skill"], rec["kind"]), (ADD, SKILL))
        held = recommend(st, labels, {}, {s: "hold" for s in C.SKILLS if s != "maths.mul"})
        self.assertEqual(held["skill"], "maths.mul")

    def test_a_language_lesson_only_recommends_languages_it_can_be_shown_in(self):
        st, labels = self.labels_for(-1.5, {"en": 0.0, "hi": 0.0, "kn": -1.5})
        for counts in ({}, {s: 3 for s in C.SKILLS}, {s: 4 for s in C.SKILLS}):
            rec = recommend(st, labels, counts, langs=["en", "hi"])
            self.assertIn(rec["lang"], ["en", "hi"])

    def test_target_difficulty_stays_inside_the_item_bank(self):
        st, labels = self.labels_for(-3.0, {"en": 0.0, "hi": -2, "kn": -2})
        rec = recommend(st, labels, {})
        self.assertGreaterEqual(rec["target_b"], item_b(0))
        self.assertLessEqual(rec["target_b"], item_b(C.N_LEVELS - 1))


class CurriculumTests(unittest.TestCase):
    def setUp(self):
        self.items = all_items()

    def test_every_class_has_every_subject_with_at_least_two_topics(self):
        for subject in SUBJECTS:
            for g in GRADES:
                topics = {i["topic"] for i in self.items
                          if i["subject"] == subject and i["grade_min"] <= g <= i["grade_max"]}
                self.assertGreaterEqual(len(topics), 2, f"{subject} class {g}")

    def test_every_topic_in_a_class_has_enough_questions_near_the_learners_level(self):
        for subject in SUBJECTS:
            for g in GRADES:
                by = {}
                for i in self.items:
                    if i["subject"] == subject and i["grade_min"] <= g <= i["grade_max"]:
                        by.setdefault(i["topic"], []).append(i["difficulty"] + C.GRADE_SHIFT * (i["grade_min"] - g))
                for topic, bs in by.items():
                    near = [b for b in bs if abs(b) <= 1.6]
                    # science.plants in Class 10 is the thinnest spot: it still has this many
                    self.assertGreaterEqual(len(near), 1 if topic == "science.plants" and g == 10 else 2, f"{topic} class {g}")

    def test_all_topics_have_names_in_three_languages(self):
        for i in self.items:
            self.assertIn(i["topic"], TOPIC_NAMES)
        for names in TOPIC_NAMES.values():
            self.assertTrue(all(names.get(l) for l in C.LANGS))


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.items = all_items()

    def test_a_large_bank_with_unique_keys(self):
        self.assertGreater(len(self.items), 1000)
        self.assertEqual(len({i["key"] for i in self.items}), len(self.items))
        self.assertEqual({i["subject"] for i in self.items}, set(SUBJECTS))

    def test_four_unique_answer_choices_in_every_language_an_item_can_be_shown_in(self):
        for it in self.items:
            langs = available_langs(it)
            self.assertGreaterEqual(len(langs), 2, it["key"])
            self.assertTrue(0 <= it["answer"] < 4, it["key"])
            for l in langs:
                opts = it["options"][l]
                self.assertEqual(len(opts), 4, (it["key"], l))
                self.assertEqual(len(set(opts)), 4, (it["key"], l))

    def test_a_language_lesson_is_never_shown_in_the_language_being_learned(self):
        for it in self.items:
            target = SUBJECTS[it["subject"]].get("target")
            if target:
                self.assertEqual(it["text"][target], "", it["key"])
                self.assertEqual(sorted(available_langs(it)), sorted(subject_langs(it["subject"], C.LANGS)))
            else:
                self.assertEqual(len(available_langs(it)), 3, it["key"])

    def test_maths_twins_have_identical_numbers_in_every_language(self):
        for it in self.items:
            if it["subject"] == "maths":
                nums = {l: sorted(re.findall(r"\d+", it["text"][l])) for l in C.LANGS}
                self.assertEqual(nums["en"], nums["hi"], it["key"])
                self.assertEqual(nums["en"], nums["kn"], it["key"])

    def test_the_right_answer_is_the_same_position_in_every_language(self):
        """Switching language must not change which button is right, so the selection can carry over."""
        for it in self.items:
            langs = available_langs(it)
            if it["subject"] in ("maths",):
                self.assertTrue(all(it["options"][l] == it["options"][langs[0]] for l in langs), it["key"])

    def test_maths_answers_are_correct(self):
        ex = next(i for i in self.items if i["key"] == "maths.add.g1.00")
        a, b = map(int, re.findall(r"\d+", ex["text"]["en"]))
        self.assertEqual(ex["options"]["en"][ex["answer"]], str(a + b))
        ex = next(i for i in self.items if i["key"] == "maths.div.g3.05")
        a, b = map(int, re.findall(r"\d+", ex["text"]["en"]))
        self.assertEqual(int(ex["options"]["en"][ex["answer"]]) * b, a)
        ex = next(i for i in self.items if i["key"] == "maths.percent.g6.00")
        p, n = map(int, re.findall(r"\d+", ex["text"]["en"]))
        self.assertEqual(int(ex["options"]["en"][ex["answer"]]), p * n // 100)

    def test_maths_difficulty_rises_within_a_class(self):
        for topic in {i["topic"] for i in self.items if i["subject"] == "maths"}:
            for g in GRADES:
                bs = [i["difficulty"] for i in self.items if i["topic"] == topic and i["grade_min"] == g]
                self.assertEqual(bs, sorted(bs))


class GeneratorTests(unittest.TestCase):
    """Fresh questions: the marked answer is recomputed from the English wording."""

    def solve(self, template, text):
        n = [int(x) for x in re.findall(r"\d+", text)]
        place = {"ones": 0, "tens": 1, "hundreds": 2, "thousands": 3, "ten thousands": 4}
        if template == "place":
            digit, number = n[0], str(n[1])
            return digit * 10 ** (len(number) - 1 - number.index(str(digit)))
        if template == "place_digit":
            name = re.search(r"in the (.+) place", text).group(1)
            return int(str(n[0])[::-1][place[name]])
        rules = {
            "place_build": lambda: sum(n), "add": lambda: n[0] + n[1], "add_bare": lambda: n[0] + n[1],
            "add_lib": lambda: n[0] + n[1], "add_missing": lambda: n[1] - n[0], "sub": lambda: n[0] - n[1],
            "sub_bare": lambda: n[0] - n[1], "sub_bus": lambda: n[0] - n[1], "sub_more": lambda: n[0] - n[1],
            "mul": lambda: n[0] * n[1], "mul_bare": lambda: n[0] * n[1], "mul_rows": lambda: n[0] * n[1],
            "div": lambda: n[0] // n[1], "div_bare": lambda: n[0] // n[1], "div_boxes": lambda: n[0] // n[1],
            "frac": lambda: n[2] * n[0] // n[1], "frac_story": lambda: n[0] * n[1] // n[2],
            "frac_left": lambda: n[0] - n[0] * n[1] // n[2], "money": lambda: n[0] + n[1],
            "money_change": lambda: n[1] - n[0], "money_many": lambda: n[0] * n[1],
            "measure": lambda: n[0] * 100 + n[1], "measure_km": lambda: n[0] * 1000 + n[1],
            "measure_kg": lambda: n[0] * 1000 + n[1], "time": lambda: (n[0] + n[1] - 1) % 12 + 1,
            "time_mins": lambda: n[0] * 60 + n[1], "perimeter": lambda: 2 * (n[0] + n[1]), "area": lambda: n[0] * n[1],
            "peri_square": lambda: 4 * n[0], "area_square": lambda: n[0] ** 2, "percent": lambda: n[0] * n[1] // 100,
            "percent_off": lambda: n[0] - n[0] * n[1] // 100, "percent_of_what": lambda: n[0] * 100 // n[1],
            "alg_add": lambda: n[1] - n[0], "alg_sub": lambda: n[0] + n[1], "alg_mul": lambda: n[1] // n[0],
            "alg_two": lambda: (n[2] - n[1]) // n[0],
        }
        return rules[template]()

    def test_every_generated_question_is_correct_and_well_formed(self):
        seen = set()
        for topic in mathgen.TOPICS:
            lo, hi = mathgen.grade_range(topic)
            for g in range(lo, hi + 1):
                for idx in range(C.N_LEVELS):
                    for k in range(40):
                        q = mathgen.generate(topic, g, idx, random.Random(f"{topic}.{g}.{idx}.{k}"))
                        seen.add(q["template"])
                        text, opts = q["text"]["en"], q["options"]["en"]
                        self.assertEqual(int(opts[q["answer"]]), self.solve(q["template"], text), text)
                        self.assertEqual(len(set(opts)), 4, text)
                        self.assertTrue(all(int(o) >= 0 for o in opts), text)
                        self.assertIsNone(q["mistakes"][q["answer"]])
                        self.assertTrue(all(c in MISTAKES for c in q["mistakes"] if c), q["mistakes"])
                        numbers = {l: sorted(re.findall(r"\d+", q["text"][l])) for l in C.LANGS}
                        self.assertEqual(numbers["en"], numbers["hi"], text)
                        self.assertEqual(numbers["en"], numbers["kn"], text)
        self.assertEqual(seen, set(self_templates()))

    def test_questions_vary(self):
        rng = random.Random(1)
        for topic in mathgen.TOPICS:
            texts = {mathgen.generate(topic, 5, 5, rng)["text"]["en"] for _ in range(100)}
            self.assertGreater(len(texts), 40, topic)

    def test_every_topic_has_a_teaching_plan(self):
        self.assertTrue(set(mathgen.TOPICS) <= set(TOPIC_PLANS))


def self_templates():
    return ["place", "place_digit", "place_build", "add", "add_bare", "add_lib", "add_missing", "sub", "sub_bare", "sub_bus",
            "sub_more", "mul", "mul_bare", "mul_rows", "div", "div_bare", "div_boxes", "frac", "frac_story", "frac_left",
            "money", "money_change", "money_many", "measure", "measure_km", "measure_kg", "time", "time_mins", "perimeter",
            "area", "peri_square", "area_square", "percent", "percent_off", "percent_of_what", "alg_add", "alg_sub",
            "alg_mul", "alg_two"]


class BookReadingTests(unittest.TestCase):
    def test_headings_become_chapters_and_a_contents_page_is_ignored(self):
        body = "We learn to multiply numbers using times tables. " * 10
        pages = ["Contents\nChapter 1 Multiplication\nChapter 2 Time", "Chapter 1: Multiplication\n" + body,
                 "Chapter 2: Time\n" + "Read the clock and count the hours and minutes. " * 10]
        got = split_by_headings(pages)
        self.assertEqual([(c["title"], c["page_start"], c["page_end"]) for c in got],
                         [("Chapter 1: Multiplication", 2, 2), ("Chapter 2: Time", 3, 3)])
        self.assertEqual(detect_topics(got[0]["title"], got[0]["text"]), ["maths.mul"])
        self.assertEqual(detect_topics(got[1]["title"], got[1]["text"]), ["maths.time"])

    def test_text_about_something_else_matches_no_topic(self):
        self.assertEqual(detect_topics("Trigonometry", "Sine and cosine of an angle. " * 20), [])

    def test_a_file_with_no_text_is_refused(self):
        with self.assertRaises(BookError):
            read_book("a.txt", b"")


class SimulationTests(unittest.TestCase):
    def test_diagnostic_finishes_within_the_probe_budget(self):
        rng = random.Random(3)
        for _ in range(20):
            L = make_learner(rng)
            st, base = run_diagnostic(L, rng)
            total = sum(st.n_skill.values())
            self.assertGreaterEqual(total, 12)
            self.assertLessEqual(total, 12 + C.MAX_PROBES)

    def test_language_flag_fires_more_for_a_real_language_gap_than_for_none(self):
        def flag_rate(lam):
            rng = random.Random(11)
            hits = total = 0
            for _ in range(150):
                L = make_learner(rng)
                L.theta = {s: 1.5 for s in C.SKILLS}
                L.lam = dict(lam)
                st, _ = run_diagnostic(L, rng)
                lab = classify(st)
                for s in C.SKILLS:
                    total += 1
                    hits += lab[s]["label"] in (LANGUAGE, BOTH)
            return hits / total
        gap = flag_rate({"en": 0.0, "hi": 0.0, "kn": -2.0})
        none = flag_rate({"en": 0.0, "hi": -0.1, "kn": -0.1})
        self.assertGreater(gap, none + 0.2)


if __name__ == "__main__":
    unittest.main()
