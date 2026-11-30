"""Simulated learners with known true skill and language confidence (ground truth for evaluation).

The simulator runs the SAME engine code the web app uses (model, classifier, recommender).
Responses include guessing and slips, so the engine's model is deliberately not an exact match.
"""
import copy
import math
import random

from . import config as C
from .classifier import classify, SECURE, SKILL, LANGUAGE, BOTH
from .model import LearnerState, BaselineElo, update, sigmoid
from .recommender import diagnostic_plan, probe_for, item_b, recommend

TRUE_THETA = 0.0   # true skill below this = true skill gap
TRUE_LAM = 0.6     # true weakest-language confidence below -this = true language gap
GUESS, SLIP = 0.15, 0.08
SUPPORT_BOOST = 0.6


def default_params():
    return {"k_theta": C.K_THETA, "k_lam": C.K_LAMBDA, "theta_thr": C.THETA_THR,
            "lam_thr": C.LAM_THR, "base_theta_thr": C.THETA_THR}


class SimLearner:
    def __init__(self, theta, lam, class_lang):
        self.theta, self.lam, self.class_lang = theta, lam, class_lang

    def lang_weak(self):
        return min(self.lam.values()) < -TRUE_LAM


def make_learner(rng):
    theta = {s: rng.gauss(0.2, 1.0) for s in C.SKILLS}
    strong = rng.choice(C.LANGS)
    lam = {}
    for l in C.LANGS:
        if l == strong:
            lam[l] = 0.0
        elif rng.random() < 0.25:
            lam[l] = -rng.uniform(0.8, 2.0)     # clearly weaker language
        else:
            lam[l] = -rng.uniform(0.0, 0.4)     # close to the strongest
    return SimLearner(theta, lam, rng.choice(C.LANGS))


def p_correct(L, skill, lang, b, support=False):
    lam = min(0.0, L.lam[lang] + SUPPORT_BOOST) if support else L.lam[lang]
    return GUESS + (1 - GUESS - SLIP) * sigmoid(L.theta[skill] + lam - b)


def true_labels(L):
    weak = L.lang_weak()
    out = {}
    for s in C.SKILLS:
        gap = L.theta[s] < TRUE_THETA
        out[s] = BOTH if (gap and weak) else SKILL if gap else LANGUAGE if weak else SECURE
    return out


def run_diagnostic(L, rng, params=None):
    """Diagnostic + probes. Returns (two-factor state, baseline model)."""
    p = params or default_params()
    st, base = LearnerState(), BaselineElo()
    probes_by = {}
    order = list(C.LANGS)
    rng.shuffle(order)
    plan = [(sk, C.SLOT_B[slot], lang) for sk, slot, lang in diagnostic_plan(C.SKILLS, order)]
    probes = 0
    i = 0
    while True:
        if i >= len(plan):
            labels = classify(st, p["theta_thr"], p["lam_thr"], skills=C.SKILLS)
            pr = probe_for(st, labels, probes_by) if probes < C.MAX_PROBES else None
            if not pr:
                break
            sk, lang, k = pr
            probes_by[sk] = k + 1
            plan.append((sk, C.PROBE_B[k], lang))
            probes += 1
        s, b, lang = plan[i]
        i += 1
        y = 1 if rng.random() < p_correct(L, s, lang, b) else 0
        update(st, s, lang, b, y, True, p["k_theta"], p["k_lam"])
        base.update(s, lang, b, y, p["k_theta"])
    return st, base


def nearest_idx(target_b):
    return min(range(C.N_LEVELS), key=lambda i: abs(item_b(i) - target_b))


def practice_to_mastery(L, rng, policy, params=None, cap=200):
    """Practice items until every true skill is mastered (theta >= TRUE_THETA).

    Learning assumptions (explicit, see README): each practice item raises true skill by 0.08,
    or only 0.03 if a language barrier blocks it (weak language, no word support). Practising in a
    weak language raises language confidence a little (more with word support).
    policy 'gap'   = the engine's gap-type recommender
    policy 'score' = score-only: weakest skill by single-skill Elo, in the class language, no support.
    """
    p = params or default_params()
    L = copy.deepcopy(L)
    st, base = run_diagnostic(L, rng, p)
    counts = {s: 0 for s in C.SKILLS}
    for step in range(cap):
        if all(L.theta[s] >= TRUE_THETA for s in C.SKILLS):
            return step
        if policy == "gap":
            labels = classify(st, p["theta_thr"], p["lam_thr"], skills=C.SKILLS)
            rec = recommend(st, labels, counts)
            s, lang, support, tb = rec["skill"], rec["lang"], rec["support"], rec["target_b"]
        else:
            s = min(C.SKILLS, key=lambda k: base.theta[k])
            lang, support = L.class_lang, False
            tb = base.theta[s] - 0.85
        idx = nearest_idx(tb)
        b = item_b(idx)
        y = 1 if rng.random() < p_correct(L, s, lang, b, support) else 0
        eff = min(0.0, L.lam[lang] + SUPPORT_BOOST) if support else L.lam[lang]
        L.theta[s] = min(3.0, L.theta[s] + (0.08 if eff >= -TRUE_LAM else 0.03))
        if L.lam[lang] < 0:
            L.lam[lang] = min(0.0, L.lam[lang] + (0.12 if support else 0.06))
        update(st, s, lang, b, y, not support, p["k_theta"], p["k_lam"])
        base.update(s, lang, b, y, p["k_theta"])
        counts[s] += 1
    return cap
