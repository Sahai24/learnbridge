"""Gap classifier: label each skill secure / skill gap / language gap / both, with a confidence."""
from . import config as C

SECURE, SKILL, LANGUAGE, BOTH, UNKNOWN = "secure", "skill", "language", "both", "unknown"

LABEL_TEXT = {
    SECURE: "Secure",
    SKILL: "Skill gap",
    LANGUAGE: "Language gap",
    BOTH: "Skill and language gap",
    UNKNOWN: "Not enough data",
}


def weak_language(st, lam_thr=None, langs=None):
    """The language (with enough answers) whose confidence is clearly below the strongest, or None."""
    thr = C.LAM_THR if lam_thr is None else lam_thr
    cands = [l for l in (langs or C.LANGS) if st.n_lang.get(l, 0) >= C.MIN_LANG_N]
    if not cands:
        return None
    w = min(cands, key=lambda l: st.lam.get(l, 0.0))
    return w if st.lam.get(w, 0.0) < -thr else None


def classify(st, theta_thr=None, lam_thr=None, skills=None, langs=None):
    """Return {skill: {label, conf, theta, weak_lang, lam_weak, n}} for the given skills.

    skills defaults to the simulator's four skills; langs defaults to all three languages
    (a subject taught in one of them passes only the languages it is shown in).
    """
    tthr = C.THETA_THR if theta_thr is None else theta_thr
    lthr = C.LAM_THR if lam_thr is None else lam_thr
    w = weak_language(st, lthr, langs)
    out = {}
    for s in (skills or C.SKILLS):
        n = st.n_skill.get(s, 0)
        if n == 0:
            out[s] = {"label": UNKNOWN, "conf": 0.0, "theta": 0.0, "weak_lang": None,
                      "lam_weak": None, "n": 0}
            continue
        th = st.theta.get(s, 0.0)
        skill_ok = th >= tthr
        lang_weak = w is not None
        if skill_ok and not lang_weak:
            label = SECURE
        elif skill_ok and lang_weak:
            label = LANGUAGE
        elif not skill_ok and not lang_weak:
            label = SKILL
        else:
            label = BOTH
        conf_skill = min(1.0, n / 3.0) * min(1.0, abs(th - tthr) / 0.5)
        if w is not None:
            conf_lang = min(1.0, st.n_lang[w] / 3.0) * min(1.0, abs(st.lam[w] + lthr) / 0.4)
            conf = min(conf_skill, conf_lang)
        else:
            conf = conf_skill
        out[s] = {"label": label, "conf": round(conf, 3), "theta": round(th, 3),
                  "weak_lang": w, "lam_weak": round(st.lam[w], 3) if w else None, "n": n}
    return out


def baseline_classify(theta, n_skill, theta_thr):
    """Language-agnostic labels: only 'secure' or 'skill' can be produced."""
    return {s: (UNKNOWN if n_skill.get(s, 0) == 0 else (SECURE if theta[s] >= theta_thr else SKILL))
            for s in C.SKILLS}
