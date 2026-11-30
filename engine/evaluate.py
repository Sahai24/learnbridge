"""Evaluation on simulated learners.  Usage:

    python -m engine.evaluate --tune      # grid search on a TRAINING set, prints best parameters
    python -m engine.evaluate             # evaluate on a fresh TEST set, writes learn/results.json
"""
import json
import math
import os
import random
import statistics
import sys
import itertools

from . import config as C
from .classifier import classify, baseline_classify, SECURE, SKILL, LANGUAGE, BOTH
from .model import sigmoid
from .recommender import item_b
from .simulator import (default_params, make_learner, run_diagnostic, true_labels, p_correct,
                        practice_to_mastery, TRUE_THETA, TRUE_LAM, GUESS, SLIP)

LABELS = [SECURE, SKILL, LANGUAGE, BOTH]


def learners(n, seed):
    rng = random.Random(seed)
    return [make_learner(rng) for _ in range(n)]


def macro_f1(truth, pred):
    f1s = []
    for lab in LABELS:
        tp = sum(1 for t, p in zip(truth, pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(truth, pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(truth, pred) if t == lab and p != lab)
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s)


def binary_metrics(truth, pred):
    tp = sum(1 for t, p in zip(truth, pred) if t and p)
    fp = sum(1 for t, p in zip(truth, pred) if not t and p)
    fn = sum(1 for t, p in zip(truth, pred) if t and not p)
    tn = sum(1 for t, p in zip(truth, pred) if not t and not p)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"accuracy": (tp + tn) / len(truth), "precision": prec, "recall": rec, "f1": f1,
            "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0}


def auc(ys, ps):
    pos = [p for y, p in zip(ys, ps) if y]
    neg = [p for y, p in zip(ys, ps) if not y]
    if not pos or not neg:
        return 0.5
    wins = 0.0
    for a in pos:
        for b in neg:
            wins += 1.0 if a > b else 0.5 if a == b else 0.0
    return wins / (len(pos) * len(neg))


def logloss(ys, ps):
    eps = 1e-9
    return -sum(y * math.log(max(p, eps)) + (1 - y) * math.log(max(1 - p, eps)) for y, p in zip(ys, ps)) / len(ys)


def diagnose(L, seed, params):
    return run_diagnostic(L, random.Random(seed), params)


def tune(n=300, seed=1):
    ls = learners(n, seed)
    best2, bestb = (-1, None), (-1, None)
    for kt, kl, tt, lt in itertools.product([0.3, 0.4, 0.5, 0.6], [0.2, 0.3, 0.4], [-0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4], [0.2, 0.3, 0.4, 0.5, 0.6]):
        p = dict(default_params(), k_theta=kt, k_lam=kl, theta_thr=tt, lam_thr=lt)
        truth, pred = [], []
        for i, L in enumerate(ls):
            st, _ = diagnose(L, 10_000 + i, p)
            lab = classify(st, tt, lt)
            tl = true_labels(L)
            for s in C.SKILLS:
                truth.append(tl[s]); pred.append(lab[s]["label"])
        f = macro_f1(truth, pred)
        if f > best2[0]:
            best2 = (f, p)
    for kt, tt in itertools.product([0.3, 0.4, 0.5, 0.6], [-0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4]):
        p = dict(default_params(), k_theta=kt, base_theta_thr=tt)
        truth, pred = [], []
        for i, L in enumerate(ls):
            _, base = diagnose(L, 10_000 + i, p)
            lab = baseline_classify(base.theta, base.n_skill, tt)
            tl = true_labels(L)
            for s in C.SKILLS:
                truth.append(tl[s] in (SKILL, BOTH)); pred.append(lab[s] == SKILL)
        f = binary_metrics(truth, pred)["f1"]
        if f > bestb[0]:
            bestb = (f, p)
    return best2, bestb


def rq1(n, seed, p2, pb):
    ls = learners(n, seed)
    t_gap, p2_gap, pb_gap = [], [], []
    t4, p24, pb4 = [], [], []
    langweak_ok_true, mis2, misb = 0, 0, 0
    ys, pp2, ppb = [], [], []
    rng = random.Random(seed + 77)
    for i, L in enumerate(ls):
        st, _ = diagnose(L, 20_000 + i, p2)
        _, base = diagnose(L, 20_000 + i, pb)
        lab2 = classify(st, p2["theta_thr"], p2["lam_thr"])
        labb = baseline_classify(base.theta, base.n_skill, pb["base_theta_thr"])
        tl = true_labels(L)
        for s in C.SKILLS:
            g = tl[s] in (SKILL, BOTH)
            t_gap.append(g); p2_gap.append(lab2[s]["label"] in (SKILL, BOTH)); pb_gap.append(labb[s] == SKILL)
            t4.append(tl[s]); p24.append(lab2[s]["label"]); pb4.append(labb[s])
            if tl[s] == LANGUAGE:   # skill is fine, language is weak
                langweak_ok_true += 1
                mis2 += lab2[s]["label"] in (SKILL, BOTH)
                misb += labb[s] == SKILL
        for _ in range(30):         # held-out items, no updating
            s, l = rng.choice(C.SKILLS), rng.choice(C.LANGS)
            b = item_b(rng.randrange(C.N_LEVELS))
            y = 1 if rng.random() < p_correct(L, s, l, b) else 0
            ys.append(y)
            pp2.append(sigmoid(st.theta[s] + st.lam[l] - b))
            ppb.append(sigmoid(base.theta[s] - b))
    acc = lambda t, p: sum(1 for a, b in zip(t, p) if a == b) / len(t)
    return {
        "n_learners": n, "n_skill_labels": len(t_gap),
        "skill_gap": {"two_factor": binary_metrics(t_gap, p2_gap), "baseline": binary_metrics(t_gap, pb_gap)},
        "four_class_accuracy": {"two_factor": acc(t4, p24), "baseline": acc(t4, pb4)},
        "four_class_macro_f1_two_factor": macro_f1(t4, p24),
        "language_gap_mistaken_for_skill_gap": {
            "cases": langweak_ok_true, "two_factor": mis2 / langweak_ok_true if langweak_ok_true else 0.0,
            "baseline": misb / langweak_ok_true if langweak_ok_true else 0.0},
        "response_prediction": {
            "auc": {"two_factor": auc(ys, pp2), "baseline": auc(ys, ppb)},
            "log_loss": {"two_factor": logloss(ys, pp2), "baseline": logloss(ys, ppb)}},
    }


def rq2(n, seed, p2, cap=200):
    ls = [L for L in learners(n, seed) if any(L.theta[s] < TRUE_THETA for s in C.SKILLS)]
    out = {"gap": [], "score": [], "weak": []}
    for i, L in enumerate(ls):
        for pol in ("gap", "score"):
            out[pol].append(practice_to_mastery(L, random.Random(30_000 + i), pol, p2, cap))
        out["weak"].append(L.lang_weak())

    def summ(vals):
        return {"mean": statistics.mean(vals), "median": statistics.median(vals),
                "within_cap": sum(1 for v in vals if v < cap) / len(vals)} if vals else {}
    res = {"n_learners": len(ls), "cap": cap, "overall": {k: summ(out[k]) for k in ("gap", "score")}}
    for name, flag in (("language_weak", True), ("language_ok", False)):
        idx = [j for j, w in enumerate(out["weak"]) if w == flag]
        res[name] = {"n": len(idx), **{k: summ([out[k][j] for j in idx]) for k in ("gap", "score")}}
    return res


ASSUMPTIONS = [
    "Learners are simulated: true skill ~ N(0.2, 1) per skill; the strongest language has confidence 0, "
    "each other language is either close to it or clearly weaker.",
    f"Answers include guessing ({GUESS:.0%} floor) and slips ({SLIP:.0%} ceiling), so the engine's model is not an exact match.",
    f"True skill gap: skill < {TRUE_THETA}. True language gap: weakest language confidence < -{TRUE_LAM}.",
    "RQ1: the diagnostic (12 activities plus probes) is identical for both models; the baseline is single-skill Elo.",
    "RQ2 learning rules are assumptions: a practice item raises true skill by 0.08, but only by 0.03 when a "
    "language barrier blocks it (weak language, no word support).",
    "RQ2 'score-only' recommends the weakest skill by single-skill Elo in the learner's class language, with no language support.",
    "These are simulation results, not evidence from real children.",
]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if "--tune" in sys.argv:
        (f2, p2), (fb, pb) = tune()
        print("two-factor best macro-F1 %.3f" % f2, {k: p2[k] for k in ("k_theta", "k_lam", "theta_thr", "lam_thr")})
        print("baseline best skill-gap F1 %.3f" % fb, {k: pb[k] for k in ("k_theta", "base_theta_thr")})
        return
    p2 = default_params()
    pb = dict(default_params(), k_theta=C.BASE_K_THETA, base_theta_thr=C.BASE_THETA_THR)
    res = {"seed_note": "tuned on seed 1, tested on seed 2 (different learners)",
           "params_two_factor": {k: p2[k] for k in ("k_theta", "k_lam", "theta_thr", "lam_thr")},
           "params_baseline": {"k_theta": pb["k_theta"], "theta_thr": pb["base_theta_thr"]},
           "rq1": rq1(600, 2, p2, pb), "rq2": rq2(300, 3, p2), "assumptions": ASSUMPTIONS}
    out = os.path.join(here, "..", "learn", "results.json")
    with open(out, "w", encoding="utf8") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res["rq1"], indent=2)); print(json.dumps(res["rq2"], indent=2))


if __name__ == "__main__":
    main()
