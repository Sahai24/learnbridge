"""Subjects, topics and their names in English, Hindi and Kannada.

A skill is the key "subject.topic" (for example "maths.add"). Which classes (1 to 10) a topic is
available for is decided by the item bank in engine/content.py.

NOTE: Hindi and Kannada wording here and in the item bank is a machine-assisted DRAFT.
Native speakers must review it before real classroom use.
"""

GRADES = list(range(1, 11))

SUBJECTS = {
    "maths": {"names": {"en": "Maths", "hi": "गणित", "kn": "ಗಣಿತ"}, "kind": "core"},
    "science": {"names": {"en": "Science and EVS", "hi": "विज्ञान और पर्यावरण", "kn": "ವಿಜ್ಞಾನ ಮತ್ತು ಪರಿಸರ"}, "kind": "core"},
    "social": {"names": {"en": "Social studies", "hi": "सामाजिक अध्ययन", "kn": "ಸಮಾಜ ವಿಜ್ಞಾನ"}, "kind": "core"},
    "english": {"names": {"en": "Learn English", "hi": "अंग्रेज़ी सीखें", "kn": "ಇಂಗ್ಲಿಷ್ ಕಲಿಯಿರಿ"}, "kind": "language", "target": "en"},
    "hindi": {"names": {"en": "Learn Hindi", "hi": "हिन्दी सीखें", "kn": "ಹಿಂದಿ ಕಲಿಯಿರಿ"}, "kind": "language", "target": "hi"},
    "kannada": {"names": {"en": "Learn Kannada", "hi": "कन्नड़ सीखें", "kn": "ಕನ್ನಡ ಕಲಿಯಿರಿ"}, "kind": "language", "target": "kn"},
}

TOPIC_NAMES = {
    # maths
    "maths.place": {"en": "Place value", "hi": "स्थानीय मान", "kn": "ಸ್ಥಾನಬೆಲೆ"},
    "maths.add": {"en": "Addition", "hi": "जोड़", "kn": "ಕೂಡುವಿಕೆ"},
    "maths.sub": {"en": "Subtraction", "hi": "घटाव", "kn": "ಕಳೆಯುವಿಕೆ"},
    "maths.mul": {"en": "Multiplication", "hi": "गुणा", "kn": "ಗುಣಾಕಾರ"},
    "maths.div": {"en": "Division", "hi": "भाग", "kn": "ಭಾಗಾಕಾರ"},
    "maths.frac": {"en": "Fractions", "hi": "भिन्न", "kn": "ಭಿನ್ನರಾಶಿ"},
    "maths.money": {"en": "Money", "hi": "पैसे", "kn": "ಹಣ"},
    "maths.measure": {"en": "Measurement", "hi": "माप", "kn": "ಅಳತೆ"},
    "maths.time": {"en": "Time", "hi": "समय", "kn": "ಸಮಯ"},
    "maths.geometry": {"en": "Perimeter and area", "hi": "परिमाप और क्षेत्रफल", "kn": "ಸುತ್ತಳತೆ ಮತ್ತು ವಿಸ್ತೀರ್ಣ"},
    "maths.percent": {"en": "Percentages", "hi": "प्रतिशत", "kn": "ಶೇಕಡಾ"},
    "maths.algebra": {"en": "Algebra", "hi": "बीजगणित", "kn": "ಬೀಜಗಣಿತ"},
    "maths.book": {"en": "Questions from the book", "hi": "पुस्तक के प्रश्न", "kn": "ಪುಸ್ತಕದ ಪ್ರಶ್ನೆಗಳು"},
    # science and EVS
    "science.living": {"en": "Living things", "hi": "जीव-जंतु", "kn": "ಜೀವಿಗಳು"},
    "science.body": {"en": "My body", "hi": "मेरा शरीर", "kn": "ನನ್ನ ದೇಹ"},
    "science.matter": {"en": "Solids, liquids and gases", "hi": "ठोस, द्रव और गैस", "kn": "ಘನ, ದ್ರವ ಮತ್ತು ಅನಿಲ"},
    "science.space": {"en": "Earth and space", "hi": "पृथ्वी और अंतरिक्ष", "kn": "ಭೂಮಿ ಮತ್ತು ಬಾಹ್ಯಾಕಾಶ"},
    "science.plants": {"en": "Plants", "hi": "पौधे", "kn": "ಸಸ್ಯಗಳು"},
    "science.energy": {"en": "Units and energy", "hi": "मात्रक और ऊर्जा", "kn": "ಮಾನಗಳು ಮತ್ತು ಶಕ್ತಿ"},
    "science.chemistry": {"en": "Elements", "hi": "तत्व", "kn": "ಮೂಲಧಾತುಗಳು"},
    # social studies
    "social.symbols": {"en": "Symbols and directions", "hi": "प्रतीक और दिशाएँ", "kn": "ಚಿಹ್ನೆಗಳು ಮತ್ತು ದಿಕ್ಕುಗಳು"},
    "social.festivals": {"en": "Festivals", "hi": "त्योहार", "kn": "ಹಬ್ಬಗಳು"},
    "social.states": {"en": "States and capitals", "hi": "राज्य और राजधानियाँ", "kn": "ರಾಜ್ಯಗಳು ಮತ್ತು ರಾಜಧಾನಿಗಳು"},
    "social.history": {"en": "People and history", "hi": "लोग और इतिहास", "kn": "ಜನರು ಮತ್ತು ಇತಿಹಾಸ"},
    "social.civics": {"en": "Government and rights", "hi": "सरकार और अधिकार", "kn": "ಸರ್ಕಾರ ಮತ್ತು ಹಕ್ಕುಗಳು"},
}
for _lang in ("english", "hindi", "kannada"):
    TOPIC_NAMES[f"{_lang}.find"] = {"en": "Find the word", "hi": "सही शब्द चुनें", "kn": "ಸರಿಯಾದ ಪದ ಆರಿಸಿ"}
    TOPIC_NAMES[f"{_lang}.meaning"] = {"en": "Word meanings", "hi": "शब्दों के अर्थ", "kn": "ಪದಗಳ ಅರ್ಥ"}


def subject_of(skill):
    return skill.split(".", 1)[0]


def topic_name(skill, lang="en"):
    return TOPIC_NAMES.get(skill, {}).get(lang) or TOPIC_NAMES.get(skill, {}).get("en") or skill


def subject_name(subject, lang="en"):
    return SUBJECTS[subject]["names"][lang]


def subject_langs(subject, all_langs):
    """Languages a subject can be shown in. A language lesson is not shown in the language being learned."""
    target = SUBJECTS[subject].get("target")
    return [l for l in all_langs if l != target]
