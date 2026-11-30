"""Tunable constants for the LearnBridge engine.

K_THETA, K_LAMBDA, THETA_THR and LAM_THR were tuned on simulated learners
(see engine/evaluate.py and learn/results.json).
"""

LANGS = ["en", "hi", "kn"]
LANG_NAMES = {"en": "English", "hi": "हिन्दी", "kn": "ಕನ್ನಡ"}
LANG_NAMES_EN = {"en": "English", "hi": "Hindi", "kn": "Kannada"}
LANG_TTS = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN"}

# The four skills the simulator and the published evaluation use. The live app has many more
# (see engine/curriculum.py); the engine itself works with any set of skill keys.
SKILLS = ["maths.place", "maths.add", "maths.sub", "maths.mul"]

# Elo-style learning rates
K_THETA = 0.30
K_LAMBDA = 0.20
WARM_N = 5          # first WARM_N answers on a skill use a larger step
WARM_BOOST = 1.5

# Gap classification thresholds
THETA_THR = 0.2     # skill estimate below this -> skill gap
LAM_THR = 0.3       # weakest language below -LAM_THR -> language gap
MIN_LANG_N = 2      # a language needs this many answers before it can be called weak
CONF_MIN = 0.4      # below this the classifier asks for one more probing item
MAX_PROBES = 6

# Difficulty is on one scale. Within a class's item bank it runs from easy to hard.
B_MIN, B_STEP = -1.2, 0.27
N_LEVELS = 10
GRADE_SHIFT = 0.3   # an item meant for a class above the learner counts as this much harder per class

# Diagnostic: two item "slots" per skill, both medium difficulty; probes step outwards
SLOT_B = [-0.12, 0.15]
PROBE_B = [-0.39, 0.42, -0.66, 0.69, -0.93, 0.96, -1.2, 1.23]
MAX_DIAGNOSTIC_SKILLS = 4

# Recommender
TARGET_P = 0.7      # aim for ~70% chance of a correct answer

# Baseline (single-skill Elo) parameters, tuned separately for a fair comparison
BASE_K_THETA = 0.40
BASE_THETA_THR = 0.3
