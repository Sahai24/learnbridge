"""Word and fact tables behind the science, social-studies and language-learning questions.

Every entry has English, Hindi and Kannada. These are machine-assisted DRAFTS that need review by
native speakers. Tier 0 is easy, 1 is medium, 2 is harder.
"""

# ---- single words and names: key -> (English, Hindi, Kannada) ----
W = {
    # planets and sky
    "mercury": ("Mercury", "बुध", "ಬುಧ"), "venus": ("Venus", "शुक्र", "ಶುಕ್ರ"), "earth": ("Earth", "पृथ्वी", "ಭೂಮಿ"),
    "mars": ("Mars", "मंगल", "ಮಂಗಳ"), "jupiter": ("Jupiter", "बृहस्पति", "ಗುರು"), "saturn": ("Saturn", "शनि", "ಶನಿ"),
    "moon": ("Moon", "चाँद", "ಚಂದ್ರ"), "sun": ("Sun", "सूरज", "ಸೂರ್ಯ"), "star": ("Star", "तारा", "ನಕ್ಷತ್ರ"),
    # body parts
    "eyes": ("Eyes", "आँखें", "ಕಣ್ಣುಗಳು"), "ears": ("Ears", "कान", "ಕಿವಿಗಳು"), "nose": ("Nose", "नाक", "ಮೂಗು"),
    "tongue": ("Tongue", "जीभ", "ನಾಲಿಗೆ"), "skin": ("Skin", "त्वचा", "ಚರ್ಮ"), "teeth": ("Teeth", "दाँत", "ಹಲ್ಲುಗಳು"),
    "legs": ("Legs", "पैर", "ಕಾಲುಗಳು"), "brain": ("Brain", "मस्तिष्क", "ಮೆದುಳು"), "heart": ("Heart", "हृदय", "ಹೃದಯ"),
    "lungs": ("Lungs", "फेफड़े", "ಶ್ವಾಸಕೋಶ"),
    # plants
    "root": ("Root", "जड़", "ಬೇರು"), "stem": ("Stem", "तना", "ಕಾಂಡ"), "leaf": ("Leaf", "पत्ती", "ಎಲೆ"),
    "flower": ("Flower", "फूल", "ಹೂವು"), "oxygen": ("Oxygen", "ऑक्सीजन", "ಆಮ್ಲಜನಕ"),
    "co2": ("Carbon dioxide", "कार्बन डाइऑक्साइड", "ಇಂಗಾಲದ ಡೈಆಕ್ಸೈಡ್"), "nitrogen": ("Nitrogen", "नाइट्रोजन", "ಸಾರಜನಕ"),
    "hydrogen": ("Hydrogen", "हाइड्रोजन", "ಹೈಡ್ರೋಜನ್"), "chlorophyll": ("Chlorophyll", "क्लोरोफिल", "ಕ್ಲೋರೊಫಿಲ್"),
    "water": ("Water", "पानी", "ನೀರು"), "sugar": ("Sugar", "चीनी", "ಸಕ್ಕರೆ"),
    # units and quantities
    "newton": ("Newton", "न्यूटन", "ನ್ಯೂಟನ್"), "joule": ("Joule", "जूल", "ಜೂಲ್"), "watt": ("Watt", "वाट", "ವ್ಯಾಟ್"),
    "ampere": ("Ampere", "एम्पियर", "ಆಂಪಿಯರ್"), "volt": ("Volt", "वोल्ट", "ವೋಲ್ಟ್"),
    "kilogram": ("Kilogram", "किलोग्राम", "ಕಿಲೋಗ್ರಾಂ"), "metre": ("Metre", "मीटर", "ಮೀಟರ್"),
    "pascal": ("Pascal", "पास्कल", "ಪಾಸ್ಕಲ್"), "hertz": ("Hertz", "हर्ट्ज़", "ಹರ್ಟ್ಜ್"),
    "d15aug": ("15 August", "15 अगस्त", "15 ಆಗಸ್ಟ್"), "d26jan": ("26 January", "26 जनवरी", "26 ಜನವರಿ"),
    "d2oct": ("2 October", "2 अक्टूबर", "2 ಅಕ್ಟೋಬರ್"), "d14nov": ("14 November", "14 नवंबर", "14 ನವೆಂಬರ್"),
    "force": ("force", "बल", "ಬಲ"), "energy": ("energy", "ऊर्जा", "ಶಕ್ತಿ"), "power": ("power", "शक्ति (पावर)", "ಸಾಮರ್ಥ್ಯ (ಪವರ್)"),
    "current": ("electric current", "विद्युत धारा", "ವಿದ್ಯುತ್ ಪ್ರವಾಹ"), "mass": ("mass", "द्रव्यमान", "ದ್ರವ್ಯರಾಶಿ"),
    "pd": ("potential difference", "विभवांतर", "ವಿಭವಾಂತರ"),
    # elements
    "el_h": ("Hydrogen", "हाइड्रोजन", "ಹೈಡ್ರೋಜನ್"), "el_o": ("Oxygen", "ऑक्सीजन", "ಆಮ್ಲಜನಕ"),
    "el_c": ("Carbon", "कार्बन", "ಇಂಗಾಲ"), "el_n": ("Nitrogen", "नाइट्रोजन", "ಸಾರಜನಕ"),
    "el_na": ("Sodium", "सोडियम", "ಸೋಡಿಯಂ"), "el_fe": ("Iron", "लोहा", "ಕಬ್ಬಿಣ"),
    "el_au": ("Gold", "सोना", "ಚಿನ್ನ"), "el_ca": ("Calcium", "कैल्शियम", "ಕ್ಯಾಲ್ಸಿಯಂ"),
    # directions and symbols
    "east": ("East", "पूर्व", "ಪೂರ್ವ"), "west": ("West", "पश्चिम", "ಪಶ್ಚಿಮ"), "north": ("North", "उत्तर", "ಉತ್ತರ"),
    "south": ("South", "दक्षिण", "ದಕ್ಷಿಣ"), "lotus": ("Lotus", "कमल", "ಕಮಲ"), "rose": ("Rose", "गुलाब", "ಗುಲಾಬಿ"),
    "marigold": ("Marigold", "गेंदा", "ಚೆಂಡು ಹೂವು"), "jasmine": ("Jasmine", "चमेली", "ಮಲ್ಲಿಗೆ"),
    "tiger": ("Tiger", "बाघ", "ಹುಲಿ"), "lion": ("Lion", "शेर", "ಸಿಂಹ"), "elephant": ("Elephant", "हाथी", "ಆನೆ"),
    "peacock": ("Peacock", "मोर", "ನವಿಲು"), "parrot": ("Parrot", "तोता", "ಗಿಳಿ"), "crow": ("Crow", "कौआ", "ಕಾಗೆ"),
    "mango": ("Mango", "आम", "ಮಾವಿನಹಣ್ಣು"), "banana": ("Banana", "केला", "ಬಾಳೆಹಣ್ಣು"), "apple": ("Apple", "सेब", "ಸೇಬು"),
    "newdelhi": ("New Delhi", "नई दिल्ली", "ನವದೆಹಲಿ"), "mumbai_c": ("Mumbai", "मुंबई", "ಮುಂಬೈ"),
    # festivals
    "diwali": ("Diwali", "दिवाली", "ದೀಪಾವಳಿ"), "holi": ("Holi", "होली", "ಹೋಳಿ"), "eid": ("Eid", "ईद", "ಈದ್"),
    "christmas": ("Christmas", "क्रिसमस", "ಕ್ರಿಸ್ಮಸ್"), "pongal": ("Pongal", "पोंगल", "ಪೊಂಗಲ್"),
    "ugadi": ("Ugadi", "उगादि", "ಯುಗಾದಿ"), "onam": ("Onam", "ओणम", "ಓಣಂ"), "dasara": ("Dasara", "दशहरा", "ದಸರಾ"),
    # people and government
    "gandhi": ("Mahatma Gandhi", "महात्मा गांधी", "ಮಹಾತ್ಮ ಗಾಂಧಿ"), "nehru": ("Jawaharlal Nehru", "जवाहरलाल नेहरू", "ಜವಾಹರಲಾಲ್ ನೆಹರು"),
    "tagore": ("Rabindranath Tagore", "रवींद्रनाथ टैगोर", "ರವೀಂದ್ರನಾಥ ಟ್ಯಾಗೋರ್"),
    "prasad": ("Rajendra Prasad", "राजेंद्र प्रसाद", "ರಾಜೇಂದ್ರ ಪ್ರಸಾದ್"),
    "patel": ("Sardar Vallabhbhai Patel", "सरदार वल्लभभाई पटेल", "ಸರ್ದಾರ್ ವಲ್ಲಭಭಾಯಿ ಪಟೇಲ್"),
    "ambedkar": ("B. R. Ambedkar", "बी. आर. आंबेडकर", "ಬಿ. ಆರ್. ಅಂಬೇಡ್ಕರ್"),
    "pm": ("Prime Minister", "प्रधानमंत्री", "ಪ್ರಧಾನ ಮಂತ್ರಿ"), "president": ("President", "राष्ट्रपति", "ರಾಷ್ಟ್ರಪತಿ"),
    "cm": ("Chief Minister", "मुख्यमंत्री", "ಮುಖ್ಯಮಂತ್ರಿ"), "governor": ("Governor", "राज्यपाल", "ರಾಜ್ಯಪಾಲ"),
    "speaker": ("Speaker", "अध्यक्ष", "ಸಭಾಧ್ಯಕ್ಷ"), "people": ("The people", "जनता", "ಜನರು"),
}

# ---- category lists for "Which of these is a ...?" questions: (English, Hindi, Kannada, tier) ----
ANIMALS = [("dog", "कुत्ता", "ನಾಯಿ", 0), ("cow", "गाय", "ಹಸು", 0), ("lion", "शेर", "ಸಿಂಹ", 0), ("elephant", "हाथी", "ಆನೆ", 0),
           ("tiger", "बाघ", "ಹುಲಿ", 0), ("monkey", "बंदर", "ಕೋತಿ", 0), ("horse", "घोड़ा", "ಕುದುರೆ", 1), ("camel", "ऊँट", "ಒಂಟೆ", 1),
           ("deer", "हिरन", "ಜಿಂಕೆ", 1), ("rabbit", "खरगोश", "ಮೊಲ", 1), ("goat", "बकरी", "ಮೇಕೆ", 1)]
BIRDS = [("crow", "कौआ", "ಕಾಗೆ", 0), ("parrot", "तोता", "ಗಿಳಿ", 0), ("peacock", "मोर", "ನವಿಲು", 0), ("sparrow", "गौरैया", "ಗುಬ್ಬಚ್ಚಿ", 0),
         ("hen", "मुर्गी", "ಕೋಳಿ", 1), ("duck", "बत्तख", "ಬಾತುಕೋಳಿ", 1), ("owl", "उल्लू", "ಗೂಬೆ", 1), ("eagle", "चील", "ಹದ್ದು", 1)]
FRUITS = [("mango", "आम", "ಮಾವಿನಹಣ್ಣು", 0), ("banana", "केला", "ಬಾಳೆಹಣ್ಣು", 0), ("apple", "सेब", "ಸೇಬು", 0), ("orange", "संतरा", "ಕಿತ್ತಳೆ", 0),
          ("grapes", "अंगूर", "ದ್ರಾಕ್ಷಿ", 1), ("papaya", "पपीता", "ಪಪ್ಪಾಯಿ", 1), ("guava", "अमरूद", "ಸೀಬೆಹಣ್ಣು", 1), ("pomegranate", "अनार", "ದಾಳಿಂಬೆ", 1)]
VEGETABLES = [("potato", "आलू", "ಆಲೂಗಡ್ಡೆ", 0), ("tomato", "टमाटर", "ಟೊಮೆಟೊ", 0), ("onion", "प्याज़", "ಈರುಳ್ಳಿ", 0), ("carrot", "गाजर", "ಗಜ್ಜರಿ", 0),
              ("brinjal", "बैंगन", "ಬದನೆಕಾಯಿ", 1), ("cabbage", "पत्ता गोभी", "ಎಲೆಕೋಸು", 1), ("spinach", "पालक", "ಪಾಲಕ್", 1), ("cauliflower", "फूलगोभी", "ಹೂಕೋಸು", 1)]
SOLIDS = [("stone", "पत्थर", "ಕಲ್ಲು", 0), ("book", "किताब", "ಪುಸ್ತಕ", 0), ("iron", "लोहा", "ಕಬ್ಬಿಣ", 1), ("wood", "लकड़ी", "ಕಟ್ಟಿಗೆ", 1),
          ("glass", "काँच", "ಗಾಜು", 1), ("coin", "सिक्का", "ನಾಣ್ಯ", 1)]
LIQUIDS = [("water", "पानी", "ನೀರು", 0), ("milk", "दूध", "ಹಾಲು", 0), ("oil", "तेल", "ಎಣ್ಣೆ", 1), ("juice", "रस", "ರಸ", 1), ("petrol", "पेट्रोल", "ಪೆಟ್ರೋಲ್", 1)]
GASES = [("air", "हवा", "ಗಾಳಿ", 0), ("steam", "भाप", "ಹಬೆ", 1), ("oxygen", "ऑक्सीजन", "ಆಮ್ಲಜನಕ", 1), ("carbon dioxide", "कार्बन डाइऑक्साइड", "ಇಂಗಾಲದ ಡೈಆಕ್ಸೈಡ್", 1)]

LIVING_STEMS = {
    "animal": ("Which of these is an animal?", "इनमें से कौन-सा एक जानवर है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ಪ್ರಾಣಿ?"),
    "bird": ("Which of these is a bird?", "इनमें से कौन-सा एक पक्षी है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ಪಕ್ಷಿ?"),
    "fruit": ("Which of these is a fruit?", "इनमें से कौन-सा एक फल है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ಹಣ್ಣು?"),
    "vegetable": ("Which of these is a vegetable?", "इनमें से कौन-सी एक सब्ज़ी है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ತರಕಾರಿ?"),
}
MATTER_STEMS = {
    "solid": ("Which of these is a solid?", "इनमें से कौन-सा एक ठोस है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ಘನವಸ್ತು?"),
    "liquid": ("Which of these is a liquid?", "इनमें से कौन-सा एक द्रव है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ದ್ರವ?"),
    "gas": ("Which of these is a gas?", "इनमें से कौन-सी एक गैस है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ಅನಿಲ?"),
}

# ---- fact questions: (stem en/hi/kn, answer key or text, distractor keys or texts, tier) ----
def S(en, hi, kn):
    return (en, hi, kn)


BODY_FACTS = [
    (S("Which part of the body do we use to see?", "देखने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ನೋಡಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "eyes", ["ears", "nose", "tongue", "skin", "teeth"], 0),
    (S("Which part of the body do we use to hear?", "सुनने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ಕೇಳಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "ears", ["eyes", "nose", "tongue", "skin", "legs"], 0),
    (S("Which part of the body do we use to smell?", "सूँघने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ವಾಸನೆ ನೋಡಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "nose", ["eyes", "ears", "tongue", "skin", "legs"], 0),
    (S("Which part of the body do we use to taste?", "स्वाद लेने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ರುಚಿ ನೋಡಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "tongue", ["eyes", "ears", "nose", "skin", "legs"], 0),
    (S("Which part of the body helps us to feel touch?", "स्पर्श महसूस करने में शरीर का कौन-सा अंग मदद करता है?", "ಸ್ಪರ್ಶ ತಿಳಿಯಲು ದೇಹದ ಯಾವ ಭಾಗ ಸಹಾಯ ಮಾಡುತ್ತದೆ?"), "skin", ["eyes", "ears", "teeth", "tongue", "legs"], 0),
    (S("Which part of the body do we use to chew food?", "खाना चबाने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ಆಹಾರ ಅಗಿಯಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "teeth", ["eyes", "ears", "nose", "skin", "legs"], 1),
    (S("Which part of the body do we use to walk?", "चलने के लिए हम शरीर के किस अंग का उपयोग करते हैं?", "ನಡೆಯಲು ನಾವು ದೇಹದ ಯಾವ ಭಾಗವನ್ನು ಬಳಸುತ್ತೇವೆ?"), "legs", ["eyes", "ears", "nose", "tongue", "teeth"], 1),
    (S("Which organ helps us to think?", "सोचने में कौन-सा अंग हमारी मदद करता है?", "ಯೋಚಿಸಲು ಯಾವ ಅಂಗ ನಮಗೆ ಸಹಾಯ ಮಾಡುತ್ತದೆ?"), "brain", ["heart", "lungs", "skin", "teeth", "legs"], 1),
    (S("Which organ pumps blood around the body?", "शरीर में रक्त को कौन-सा अंग पंप करता है?", "ದೇಹದಲ್ಲಿ ರಕ್ತವನ್ನು ಯಾವ ಅಂಗ ಪಂಪ್ ಮಾಡುತ್ತದೆ?"), "heart", ["brain", "lungs", "skin", "teeth", "legs"], 1),
    (S("Which organs help us to breathe?", "साँस लेने में कौन-से अंग मदद करते हैं?", "ಉಸಿರಾಡಲು ಯಾವ ಅಂಗಗಳು ಸಹಾಯ ಮಾಡುತ್ತವೆ?"), "lungs", ["brain", "heart", "skin", "teeth", "legs"], 1),
]

SPACE_FACTS = [
    (S("On which planet do we live?", "हम किस ग्रह पर रहते हैं?", "ನಾವು ಯಾವ ಗ್ರಹದಲ್ಲಿ ವಾಸಿಸುತ್ತೇವೆ?"), "earth", ["mars", "venus", "jupiter", "saturn"], 0),
    (S("What is our natural satellite?", "हमारा प्राकृतिक उपग्रह कौन-सा है?", "ನಮ್ಮ ನೈಸರ್ಗಿಕ ಉಪಗ್ರಹ ಯಾವುದು?"), "moon", ["sun", "star", "mars", "venus"], 0),
    (S("Which one is a star?", "इनमें से कौन-सा एक तारा है?", "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ನಕ್ಷತ್ರ?"), "sun", ["moon", "earth", "mars", "venus"], 1),
    (S("Which planet is closest to the Sun?", "सूर्य के सबसे निकट कौन-सा ग्रह है?", "ಸೂರ್ಯನಿಗೆ ಅತ್ಯಂತ ಹತ್ತಿರದ ಗ್ರಹ ಯಾವುದು?"), "mercury", ["venus", "earth", "mars", "jupiter", "saturn"], 1),
    (S("Which planet is called the Red Planet?", "किस ग्रह को लाल ग्रह कहा जाता है?", "ಯಾವ ಗ್ರಹವನ್ನು ಕೆಂಪು ಗ್ರಹ ಎಂದು ಕರೆಯುತ್ತಾರೆ?"), "mars", ["venus", "earth", "mercury", "jupiter", "saturn"], 1),
    (S("Which is the largest planet?", "सबसे बड़ा ग्रह कौन-सा है?", "ಅತ್ಯಂತ ದೊಡ್ಡ ಗ್ರಹ ಯಾವುದು?"), "jupiter", ["venus", "earth", "mercury", "mars", "saturn"], 1),
    (S("Which planet has bright rings around it?", "किस ग्रह के चारों ओर चमकीले छल्ले हैं?", "ಯಾವ ಗ್ರಹದ ಸುತ್ತ ಹೊಳೆಯುವ ಉಂಗುರಗಳಿವೆ?"), "saturn", ["venus", "earth", "mercury", "mars", "jupiter"], 1),
]

PLANT_FACTS = [
    (S("Which part of a plant has bright petals?", "पौधे के किस भाग में रंगीन पंखुड़ियाँ होती हैं?", "ಸಸ್ಯದ ಯಾವ ಭಾಗದಲ್ಲಿ ಬಣ್ಣದ ದಳಗಳಿರುತ್ತವೆ?"), "flower", ["root", "stem", "leaf"], 0),
    (S("Which part of a plant grows under the ground?", "पौधे का कौन-सा भाग ज़मीन के नीचे उगता है?", "ಸಸ್ಯದ ಯಾವ ಭಾಗ ನೆಲದ ಕೆಳಗೆ ಬೆಳೆಯುತ್ತದೆ?"), "root", ["stem", "leaf", "flower"], 0),
    (S("Which part of a plant takes in water from the soil?", "पौधे का कौन-सा भाग मिट्टी से पानी सोखता है?", "ಸಸ್ಯದ ಯಾವ ಭಾಗ ಮಣ್ಣಿನಿಂದ ನೀರನ್ನು ಹೀರಿಕೊಳ್ಳುತ್ತದೆ?"), "root", ["stem", "leaf", "flower"], 0),
    (S("Which part of a plant makes food for it?", "पौधे का कौन-सा भाग उसके लिए भोजन बनाता है?", "ಸಸ್ಯದ ಯಾವ ಭಾಗ ಅದಕ್ಕೆ ಆಹಾರ ತಯಾರಿಸುತ್ತದೆ?"), "leaf", ["root", "stem", "flower"], 1),
    (S("Which part of a plant holds it up and carries water to the leaves?", "पौधे का कौन-सा भाग उसे सहारा देता है और पत्तियों तक पानी पहुँचाता है?", "ಸಸ್ಯದ ಯಾವ ಭಾಗ ಅದನ್ನು ನಿಲ್ಲಿಸುತ್ತದೆ ಮತ್ತು ಎಲೆಗಳಿಗೆ ನೀರು ಒಯ್ಯುತ್ತದೆ?"), "stem", ["root", "leaf", "flower"], 1),
    (S("Which gas do plants take in to make food?", "भोजन बनाने के लिए पौधे कौन-सी गैस लेते हैं?", "ಆಹಾರ ತಯಾರಿಸಲು ಸಸ್ಯಗಳು ಯಾವ ಅನಿಲವನ್ನು ತೆಗೆದುಕೊಳ್ಳುತ್ತವೆ?"), "co2", ["oxygen", "nitrogen", "hydrogen"], 1),
    (S("Which gas do plants give out during photosynthesis?", "प्रकाश संश्लेषण के दौरान पौधे कौन-सी गैस छोड़ते हैं?", "ದ್ಯುತಿಸಂಶ್ಲೇಷಣೆಯ ಸಮಯದಲ್ಲಿ ಸಸ್ಯಗಳು ಯಾವ ಅನಿಲವನ್ನು ಹೊರಬಿಡುತ್ತವೆ?"), "oxygen", ["co2", "nitrogen", "hydrogen"], 1),
    (S("What is the green substance in leaves called?", "पत्तियों में पाए जाने वाले हरे पदार्थ को क्या कहते हैं?", "ಎಲೆಗಳಲ್ಲಿರುವ ಹಸಿರು ವಸ್ತುವನ್ನು ಏನೆಂದು ಕರೆಯುತ್ತಾರೆ?"), "chlorophyll", ["sugar", "water", "oxygen"], 2),
]

ENERGY_FACTS = [
    (S("Which unit measures force?", "बल की इकाई कौन-सी है?", "ಬಲದ ಮಾನ ಯಾವುದು?"), "newton", ["joule", "watt", "ampere", "volt"], 1),
    (S("Which unit measures energy?", "ऊर्जा की इकाई कौन-सी है?", "ಶಕ್ತಿಯ ಮಾನ ಯಾವುದು?"), "joule", ["newton", "watt", "ampere", "volt"], 1),
    (S("Which unit measures power?", "शक्ति (पावर) की इकाई कौन-सी है?", "ಸಾಮರ್ಥ್ಯದ (ಪವರ್) ಮಾನ ಯಾವುದು?"), "watt", ["newton", "joule", "ampere", "volt"], 1),
    (S("Which unit measures electric current?", "विद्युत धारा की इकाई कौन-सी है?", "ವಿದ್ಯುತ್ ಪ್ರವಾಹದ ಮಾನ ಯಾವುದು?"), "ampere", ["newton", "joule", "watt", "volt"], 1),
    (S("Which unit measures potential difference?", "विभवांतर की इकाई कौन-सी है?", "ವಿಭವಾಂತರದ ಮಾನ ಯಾವುದು?"), "volt", ["newton", "joule", "watt", "ampere"], 2),
    (S("Which unit measures pressure?", "दाब की इकाई कौन-सी है?", "ಒತ್ತಡದ ಮಾನ ಯಾವುದು?"), "pascal", ["newton", "joule", "watt", "volt"], 2),
    (S("Which unit measures frequency?", "आवृत्ति की इकाई कौन-सी है?", "ಆವರ್ತನದ ಮಾನ ಯಾವುದು?"), "hertz", ["newton", "joule", "watt", "ampere"], 2),
    (S("Which unit measures mass?", "द्रव्यमान की इकाई कौन-सी है?", "ದ್ರವ್ಯರಾಶಿಯ ಮಾನ ಯಾವುದು?"), "kilogram", ["newton", "joule", "metre", "volt"], 1),
]

# element: (key in W, symbol, tier)
ELEMENTS = [("el_h", "H", 0), ("el_o", "O", 0), ("el_c", "C", 0), ("el_n", "N", 1), ("el_na", "Na", 1), ("el_fe", "Fe", 1), ("el_au", "Au", 2), ("el_ca", "Ca", 2)]
ELEMENT_STEM = ("What is the chemical symbol of {x}?", "{x} का रासायनिक प्रतीक क्या है?", "{x} ರ ರಾಸಾಯನಿಕ ಸಂಕೇತ ಯಾವುದು?")

SYMBOL_FACTS = [
    (S("In which direction does the Sun rise?", "सूरज किस दिशा में उगता है?", "ಸೂರ್ಯ ಯಾವ ದಿಕ್ಕಿನಲ್ಲಿ ಉದಯಿಸುತ್ತಾನೆ?"), "east", ["west", "north", "south"], 0),
    (S("In which direction does the Sun set?", "सूरज किस दिशा में डूबता है?", "ಸೂರ್ಯ ಯಾವ ದಿಕ್ಕಿನಲ್ಲಿ ಮುಳುಗುತ್ತಾನೆ?"), "west", ["east", "north", "south"], 0),
    (S("What is the national flower of India?", "भारत का राष्ट्रीय फूल कौन-सा है?", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಹೂವು ಯಾವುದು?"), "lotus", ["rose", "marigold", "jasmine"], 0),
    (S("What is the national animal of India?", "भारत का राष्ट्रीय पशु कौन-सा है?", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪ್ರಾಣಿ ಯಾವುದು?"), "tiger", ["lion", "elephant", "peacock"], 1),
    (S("What is the national bird of India?", "भारत का राष्ट्रीय पक्षी कौन-सा है?", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪಕ್ಷಿ ಯಾವುದು?"), "peacock", ["parrot", "crow", "tiger"], 1),
    (S("What is the national fruit of India?", "भारत का राष्ट्रीय फल कौन-सा है?", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಹಣ್ಣು ಯಾವುದು?"), "mango", ["banana", "apple", "lotus"], 1),
    (S("What is the capital of India?", "भारत की राजधानी क्या है?", "ಭಾರತದ ರಾಜಧಾನಿ ಯಾವುದು?"), "newdelhi", ["mumbai_c", "east", "tiger"], 1),
    (S("How many colours are there in the Indian national flag?", "भारत के राष्ट्रीय ध्वज में कितने रंग हैं?", "ಭಾರತದ ರಾಷ್ಟ್ರಧ್ವಜದಲ್ಲಿ ಎಷ್ಟು ಬಣ್ಣಗಳಿವೆ?"), "3", ["2", "4", "5"], 1),
]

FESTIVAL_FACTS = [
    (S("Which festival is called the festival of lights?", "किस त्योहार को रोशनी का त्योहार कहा जाता है?", "ಯಾವ ಹಬ್ಬವನ್ನು ದೀಪಗಳ ಹಬ್ಬ ಎಂದು ಕರೆಯುತ್ತಾರೆ?"), "diwali", ["holi", "eid", "christmas", "pongal"], 0),
    (S("Which festival do people celebrate by playing with colours?", "लोग किस त्योहार को रंगों से खेलकर मनाते हैं?", "ಜನರು ಯಾವ ಹಬ್ಬವನ್ನು ಬಣ್ಣಗಳಿಂದ ಆಡಿ ಆಚರಿಸುತ್ತಾರೆ?"), "holi", ["diwali", "eid", "christmas", "pongal"], 0),
    (S("Which festival is celebrated on 25 December?", "25 दिसंबर को कौन-सा त्योहार मनाया जाता है?", "25 ಡಿಸೆಂಬರ್‌ನಲ್ಲಿ ಯಾವ ಹಬ್ಬ ಆಚರಿಸಲಾಗುತ್ತದೆ?"), "christmas", ["diwali", "holi", "eid", "pongal"], 0),
    (S("Which festival ends the month of Ramzan?", "रमज़ान के महीने के अंत में कौन-सा त्योहार आता है?", "ರಮಜಾನ್ ತಿಂಗಳ ಕೊನೆಯಲ್ಲಿ ಯಾವ ಹಬ್ಬ ಬರುತ್ತದೆ?"), "eid", ["diwali", "holi", "christmas", "pongal"], 1),
    (S("Which harvest festival is celebrated in Tamil Nadu in January?", "तमिलनाडु में जनवरी में कौन-सा फसल का त्योहार मनाया जाता है?", "ಜನವರಿಯಲ್ಲಿ ತಮಿಳುನಾಡಿನಲ್ಲಿ ಯಾವ ಸುಗ್ಗಿಯ ಹಬ್ಬ ಆಚರಿಸಲಾಗುತ್ತದೆ?"), "pongal", ["diwali", "holi", "eid", "onam"], 1),
    (S("Which festival marks the New Year in Karnataka?", "कर्नाटक में नया साल किस त्योहार से शुरू होता है?", "ಕರ್ನಾಟಕದಲ್ಲಿ ಹೊಸ ವರ್ಷವನ್ನು ಯಾವ ಹಬ್ಬ ಸೂಚಿಸುತ್ತದೆ?"), "ugadi", ["pongal", "onam", "holi", "eid"], 1),
    (S("Which festival is celebrated in Kerala with a flower carpet?", "केरल में फूलों की रंगोली के साथ कौन-सा त्योहार मनाया जाता है?", "ಕೇರಳದಲ್ಲಿ ಹೂವಿನ ರಂಗೋಲಿಯೊಂದಿಗೆ ಯಾವ ಹಬ್ಬ ಆಚರಿಸಲಾಗುತ್ತದೆ?"), "onam", ["pongal", "ugadi", "holi", "eid"], 1),
    (S("Which festival is famous in Mysuru with a grand procession?", "मैसूरु में भव्य जुलूस के लिए कौन-सा त्योहार प्रसिद्ध है?", "ಮೈಸೂರಿನಲ್ಲಿ ವೈಭವದ ಮೆರವಣಿಗೆಗಾಗಿ ಯಾವ ಹಬ್ಬ ಪ್ರಸಿದ್ಧ?"), "dasara", ["pongal", "onam", "holi", "eid"], 2),
]

# state -> capital: (state en/hi/kn, capital en/hi/kn, tier)
STATES = [
    (("Karnataka", "कर्नाटक", "ಕರ್ನಾಟಕ"), ("Bengaluru", "बेंगलुरु", "ಬೆಂಗಳೂರು"), 0),
    (("Tamil Nadu", "तमिलनाडु", "ತಮಿಳುನಾಡು"), ("Chennai", "चेन्नई", "ಚೆನ್ನೈ"), 0),
    (("Maharashtra", "महाराष्ट्र", "ಮಹಾರಾಷ್ಟ್ರ"), ("Mumbai", "मुंबई", "ಮುಂಬೈ"), 0),
    (("Kerala", "केरल", "ಕೇರಳ"), ("Thiruvananthapuram", "तिरुवनंतपुरम", "ತಿರುವನಂತಪುರಂ"), 1),
    (("Rajasthan", "राजस्थान", "ರಾಜಸ್ಥಾನ"), ("Jaipur", "जयपुर", "ಜೈಪುರ"), 1),
    (("Uttar Pradesh", "उत्तर प्रदेश", "ಉತ್ತರ ಪ್ರದೇಶ"), ("Lucknow", "लखनऊ", "ಲಖನೌ"), 1),
    (("West Bengal", "पश्चिम बंगाल", "ಪಶ್ಚಿಮ ಬಂಗಾಳ"), ("Kolkata", "कोलकाता", "ಕೋಲ್ಕತ್ತಾ"), 1),
    (("Telangana", "तेलंगाना", "ತೆಲಂಗಾಣ"), ("Hyderabad", "हैदराबाद", "ಹೈದರಾಬಾದ್"), 1),
    (("Punjab", "पंजाब", "ಪಂಜಾಬ್"), ("Chandigarh", "चंडीगढ़", "ಚಂಡೀಗಢ"), 1),
    (("Madhya Pradesh", "मध्य प्रदेश", "ಮಧ್ಯ ಪ್ರದೇಶ"), ("Bhopal", "भोपाल", "ಭೋಪಾಲ್"), 2),
    (("Bihar", "बिहार", "ಬಿಹಾರ"), ("Patna", "पटना", "ಪಟ್ನಾ"), 2),
    (("Odisha", "ओडिशा", "ಒಡಿಶಾ"), ("Bhubaneswar", "भुवनेश्वर", "ಭುವನೇಶ್ವರ"), 2),
    (("Gujarat", "गुजरात", "ಗುಜರಾತ್"), ("Gandhinagar", "गांधीनगर", "ಗಾಂಧಿನಗರ"), 2),
]
CAPITAL_STEM = ("What is the capital of {x}?", "{x} की राजधानी क्या है?", "{x} ರಾಜ್ಯದ ರಾಜಧಾನಿ ಯಾವುದು?")
STATE_STEM = ("{x} is the capital of which state?", "{x} किस राज्य की राजधानी है?", "{x} ಯಾವ ರಾಜ್ಯದ ರಾಜಧಾನಿ?")

HISTORY_FACTS = [
    (S("Who is called the Father of the Nation in India?", "भारत में राष्ट्रपिता किसे कहा जाता है?", "ಭಾರತದಲ್ಲಿ ರಾಷ್ಟ್ರಪಿತ ಎಂದು ಯಾರನ್ನು ಕರೆಯುತ್ತಾರೆ?"), "gandhi", ["nehru", "patel", "tagore", "ambedkar"], 0),
    (S("Who led the Dandi March (the Salt March)?", "दांडी मार्च (नमक सत्याग्रह) का नेतृत्व किसने किया?", "ದಂಡಿ ಯಾತ್ರೆಯ (ಉಪ್ಪಿನ ಸತ್ಯಾಗ್ರಹ) ನೇತೃತ್ವವನ್ನು ಯಾರು ವಹಿಸಿದ್ದರು?"), "gandhi", ["nehru", "patel", "tagore", "ambedkar"], 0),
    (S("On which date do we celebrate Independence Day?", "हम स्वतंत्रता दिवस किस तारीख को मनाते हैं?", "ನಾವು ಸ್ವಾತಂತ್ರ್ಯ ದಿನವನ್ನು ಯಾವ ದಿನಾಂಕದಂದು ಆಚರಿಸುತ್ತೇವೆ?"), "d15aug", ["d26jan", "d2oct", "d14nov"], 0),
    (S("On which date do we celebrate Republic Day?", "हम गणतंत्र दिवस किस तारीख को मनाते हैं?", "ನಾವು ಗಣರಾಜ್ಯೋತ್ಸವವನ್ನು ಯಾವ ದಿನಾಂಕದಂದು ಆಚರಿಸುತ್ತೇವೆ?"), "d26jan", ["d15aug", "d2oct", "d14nov"], 0),
    (S("On which date is Gandhi Jayanti?", "गांधी जयंती किस तारीख को होती है?", "ಗಾಂಧಿ ಜಯಂತಿ ಯಾವ ದಿನಾಂಕದಂದು?"), "d2oct", ["d15aug", "d26jan", "d14nov"], 0),
    (S("Who was the first Prime Minister of India?", "भारत के पहले प्रधानमंत्री कौन थे?", "ಭಾರತದ ಮೊದಲ ಪ್ರಧಾನ ಮಂತ್ರಿ ಯಾರು?"), "nehru", ["gandhi", "patel", "prasad", "ambedkar"], 1),
    (S("Who was the first President of India?", "भारत के पहले राष्ट्रपति कौन थे?", "ಭಾರತದ ಮೊದಲ ರಾಷ್ಟ್ರಪತಿ ಯಾರು?"), "prasad", ["gandhi", "nehru", "patel", "tagore"], 1),
    (S("Who wrote the Indian national anthem?", "भारत का राष्ट्रगान किसने लिखा?", "ಭಾರತದ ರಾಷ್ಟ್ರಗೀತೆಯನ್ನು ಯಾರು ಬರೆದರು?"), "tagore", ["gandhi", "nehru", "patel", "ambedkar"], 1),
    (S("Who is known as the Iron Man of India?", "भारत का लौह पुरुष किसे कहा जाता है?", "ಭಾರತದ ಉಕ್ಕಿನ ಮನುಷ್ಯ ಎಂದು ಯಾರನ್ನು ಕರೆಯುತ್ತಾರೆ?"), "patel", ["gandhi", "nehru", "prasad", "tagore"], 2),
    (S("Who chaired the committee that drafted the Indian Constitution?", "भारतीय संविधान का मसौदा बनाने वाली समिति के अध्यक्ष कौन थे?", "ಭಾರತದ ಸಂವಿಧಾನವನ್ನು ರಚಿಸಿದ ಸಮಿತಿಯ ಅಧ್ಯಕ್ಷರು ಯಾರು?"), "ambedkar", ["gandhi", "nehru", "patel", "prasad"], 2),
    (S("In which year did India become independent?", "भारत किस वर्ष स्वतंत्र हुआ?", "ಭಾರತ ಯಾವ ವರ್ಷ ಸ್ವತಂತ್ರವಾಯಿತು?"), "1947", ["1857", "1950", "1930", "1965"], 1),
    (S("In which year did the Indian Constitution come into force?", "भारत का संविधान किस वर्ष लागू हुआ?", "ಭಾರತದ ಸಂವಿಧಾನ ಯಾವ ವರ್ಷ ಜಾರಿಗೆ ಬಂತು?"), "1950", ["1947", "1857", "1930", "1965"], 2),
]

CIVICS_FACTS = [
    (S("Who is the head of the government of India?", "भारत सरकार का प्रमुख कौन होता है?", "ಭಾರತ ಸರ್ಕಾರದ ಮುಖ್ಯಸ್ಥರು ಯಾರು?"), "pm", ["president", "cm", "governor", "speaker"], 1),
    (S("Who is the head of the state of India?", "भारत के राज्य का प्रमुख कौन होता है?", "ಭಾರತದ ರಾಷ್ಟ್ರದ ಮುಖ್ಯಸ್ಥರು ಯಾರು?"), "president", ["pm", "cm", "governor", "speaker"], 1),
    (S("Who is the head of the government of a state?", "राज्य सरकार का प्रमुख कौन होता है?", "ರಾಜ್ಯ ಸರ್ಕಾರದ ಮುಖ್ಯಸ್ಥರು ಯಾರು?"), "cm", ["pm", "president", "governor", "speaker"], 1),
    (S("Who appoints the Chief Minister of a state?", "राज्य के मुख्यमंत्री की नियुक्ति कौन करता है?", "ರಾಜ್ಯದ ಮುಖ್ಯಮಂತ್ರಿಯನ್ನು ಯಾರು ನೇಮಿಸುತ್ತಾರೆ?"), "governor", ["pm", "president", "speaker", "people"], 2),
    (S("Who elects the Members of the Lok Sabha?", "लोक सभा के सदस्यों को कौन चुनता है?", "ಲೋಕಸಭೆಯ ಸದಸ್ಯರನ್ನು ಯಾರು ಆಯ್ಕೆ ಮಾಡುತ್ತಾರೆ?"), "people", ["pm", "president", "governor", "speaker"], 1),
    (S("At what age can an Indian citizen vote?", "भारत का नागरिक किस उम्र में मतदान कर सकता है?", "ಭಾರತದ ಪ್ರಜೆ ಯಾವ ವಯಸ್ಸಿನಲ್ಲಿ ಮತ ಚಲಾಯಿಸಬಹುದು?"), "18", ["16", "21", "25", "14"], 1),
    (S("How many houses does the Parliament of India have?", "भारत की संसद के कितने सदन हैं?", "ಭಾರತದ ಸಂಸತ್ತಿನಲ್ಲಿ ಎಷ್ಟು ಸದನಗಳಿವೆ?"), "2", ["1", "3", "4", "5"], 1),
]

# ---- vocabulary for the language lessons: (English, Hindi, Kannada, tier) ----
VOCAB = [
    ("cat", "बिल्ली", "ಬೆಕ್ಕು", 0), ("dog", "कुत्ता", "ನಾಯಿ", 0), ("sun", "सूरज", "ಸೂರ್ಯ", 0), ("moon", "चाँद", "ಚಂದ್ರ", 0),
    ("water", "पानी", "ನೀರು", 0), ("mother", "माँ", "ಅಮ್ಮ", 0), ("father", "पिता", "ಅಪ್ಪ", 0), ("book", "किताब", "ಪುಸ್ತಕ", 0),
    ("tree", "पेड़", "ಮರ", 0), ("house", "घर", "ಮನೆ", 0), ("flower", "फूल", "ಹೂವು", 0), ("fish", "मछली", "ಮೀನು", 0),
    ("rain", "बारिश", "ಮಳೆ", 0), ("milk", "दूध", "ಹಾಲು", 0), ("red", "लाल", "ಕೆಂಪು", 0), ("green", "हरा", "ಹಸಿರು", 0),
    ("school", "स्कूल", "ಶಾಲೆ", 1), ("teacher", "शिक्षक", "ಶಿಕ್ಷಕ", 1), ("friend", "दोस्त", "ಸ್ನೇಹಿತ", 1), ("river", "नदी", "ನದಿ", 1),
    ("mountain", "पहाड़", "ಬೆಟ್ಟ", 1), ("garden", "बगीचा", "ತೋಟ", 1), ("market", "बाज़ार", "ಮಾರುಕಟ್ಟೆ", 1), ("train", "रेलगाड़ी", "ರೈಲು", 1),
    ("village", "गाँव", "ಹಳ್ಳಿ", 1), ("doctor", "डॉक्टर", "ವೈದ್ಯ", 1), ("farmer", "किसान", "ರೈತ", 1), ("kitchen", "रसोई", "ಅಡುಗೆಮನೆ", 1),
    ("library", "पुस्तकालय", "ಗ್ರಂಥಾಲಯ", 2), ("government", "सरकार", "ಸರ್ಕಾರ", 2), ("knowledge", "ज्ञान", "ಜ್ಞಾನ", 2),
    ("freedom", "आज़ादी", "ಸ್ವಾತಂತ್ರ್ಯ", 2), ("environment", "पर्यावरण", "ಪರಿಸರ", 2), ("festival", "त्योहार", "ಹಬ್ಬ", 2),
    ("honesty", "ईमानदारी", "ಪ್ರಾಮಾಣಿಕತೆ", 2), ("courage", "साहस", "ಧೈರ್ಯ", 2), ("health", "स्वास्थ्य", "ಆರೋಗ್ಯ", 2), ("journey", "यात्रा", "ಪ್ರಯಾಣ", 2),
]

LANG_NAME_IN = {  # name of a language, written in each language
    "en": ("English", "अंग्रेज़ी", "ಇಂಗ್ಲಿಷ್"),
    "hi": ("Hindi", "हिन्दी", "ಹಿಂದಿ"),
    "kn": ("Kannada", "कन्नड़", "ಕನ್ನಡ"),
}
FIND_STEM = ("Which {t} word means \"{w}\"?", "\"{w}\" के लिए कौन-सा {t} शब्द है?", "\"{w}\" ಗೆ ಯಾವ {t} ಪದ ಸರಿ?")
MEANING_STEM = ("What does the {t} word \"{w}\" mean?", "{t} शब्द \"{w}\" का क्या अर्थ है?", "{t} ಪದ \"{w}\" ದ ಅರ್ಥವೇನು?")
