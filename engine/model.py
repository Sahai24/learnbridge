"""Two-factor learner model: P(correct) = sigmoid(theta_skill + lambda_language - b_item).

theta = skill mastery, lambda = language confidence, b = item difficulty.
After each answer the error e = y - P moves both estimates in the direction of the error
(an Elo-style update, extended with a second factor). The learner's strongest language is
anchored at lambda = 0 so the two factors are identifiable.

Skills are plain string keys that appear as the learner meets them, so the same engine serves
every subject and class.
"""
import math

from . import config as C


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


class LearnerState:
    def __init__(self, theta=None, lam=None, n_skill=None, n_lang=None, bsum=None):
        self.theta = theta if theta is not None else {s: 0.0 for s in C.SKILLS}
        self.lam = lam if lam is not None else {l: 0.0 for l in C.LANGS}
        self.n_skill = n_skill if n_skill is not None else {s: 0 for s in C.SKILLS}
        self.n_lang = n_lang if n_lang is not None else {l: 0 for l in C.LANGS}
        self.bsum = bsum if bsum is not None else {s: 0.0 for s in C.SKILLS}
        for l in C.LANGS:
            self.lam.setdefault(l, 0.0)
            self.n_lang.setdefault(l, 0)

    def to_dict(self):
        return {"theta": self.theta, "lam": self.lam, "n_skill": self.n_skill,
                "n_lang": self.n_lang, "bsum": self.bsum}

    @classmethod
    def from_dict(cls, d):
        if not d:
            return cls()
        return cls(d.get("theta"), d.get("lam"), d.get("n_skill"), d.get("n_lang"), d.get("bsum"))

    def ensure(self, skill):
        self.theta.setdefault(skill, 0.0)
        self.n_skill.setdefault(skill, 0)
        self.bsum.setdefault(skill, 0.0)

    def mean_b(self, skill):
        n = self.n_skill.get(skill, 0)
        return self.bsum.get(skill, 0.0) / n if n else 0.0

    def strong_lang(self, langs=None):
        # highest lambda; ties go to the language with the most answers, then English
        langs = langs or C.LANGS
        return max(langs, key=lambda l: (self.lam.get(l, 0.0), self.n_lang.get(l, 0), l == "en"))

    def weak_lang(self, langs=None):
        langs = langs or C.LANGS
        return min(langs, key=lambda l: (self.lam.get(l, 0.0), -self.n_lang.get(l, 0)))


def predict(st, skill, lang, b, use_lang=True):
    return sigmoid(st.theta.get(skill, 0.0) + (st.lam.get(lang, 0.0) if use_lang else 0.0) - b)


def anchor(st):
    """Shift so the strongest language has lambda = 0 (theta absorbs the shift)."""
    m = max(st.lam.values())
    if m != 0.0:
        for l in st.lam:
            st.lam[l] -= m
        for s in st.theta:
            st.theta[s] += m


def update(st, skill, lang, b, y, use_lang=True, k_theta=None, k_lam=None):
    """Update the state with one answer (y = 1 correct, 0 wrong). Returns the prediction made."""
    st.ensure(skill)
    p = predict(st, skill, lang, b, use_lang)
    e = y - p
    kt = (k_theta if k_theta is not None else C.K_THETA)
    kl = (k_lam if k_lam is not None else C.K_LAMBDA)
    if st.n_skill[skill] < C.WARM_N:
        kt *= C.WARM_BOOST
    st.theta[skill] += kt * e
    if use_lang:
        st.lam[lang] += kl * e
    st.n_skill[skill] += 1
    st.n_lang[lang] += 1
    st.bsum[skill] += b
    anchor(st)
    return p


class BaselineElo:
    """Language-agnostic comparison model: one skill estimate per learner, no language factor."""

    def __init__(self):
        self.theta = {s: 0.0 for s in C.SKILLS}
        self.n_skill = {s: 0 for s in C.SKILLS}

    def predict(self, skill, lang, b):
        return sigmoid(self.theta.get(skill, 0.0) - b)

    def update(self, skill, lang, b, y, k_theta=None):
        self.theta.setdefault(skill, 0.0)
        self.n_skill.setdefault(skill, 0)
        p = self.predict(skill, lang, b)
        kt = k_theta if k_theta is not None else C.K_THETA
        if self.n_skill[skill] < C.WARM_N:
            kt *= C.WARM_BOOST
        self.theta[skill] += kt * (y - p)
        self.n_skill[skill] += 1
        return p
