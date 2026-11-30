import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  createCalibrationTracker,
  estimateWordDuration,
  normalizeLang,
  prepareChunks,
  prepareTtsChunks,
  selectVoice,
  toSpeakableWord,
  wordsOf,
} from "../src/speechText.js";

describe("wordsOf", () => {
  it("splits text into non-whitespace words with their start offsets", () => {
    const words = wordsOf("3758 − 2013 = ___");
    assert.deepEqual(words, [
      { word: "3758", start: 0 },
      { word: "−", start: 5 },
      { word: "2013", start: 7 },
      { word: "=", start: 12 },
      { word: "___", start: 14 },
    ]);
  });

  it("handles empty or whitespace strings", () => {
    assert.deepEqual(wordsOf(""), []);
    assert.deepEqual(wordsOf("   \n\t  "), []);
  });
});

describe("normalizeLang", () => {
  it("extracts language prefixes correctly", () => {
    assert.equal(normalizeLang("en-IN"), "en");
    assert.equal(normalizeLang("hi_IN"), "hi");
    assert.equal(normalizeLang("kn-IN"), "kn");
    assert.equal(normalizeLang("kn"), "kn");
    assert.equal(normalizeLang(null), "en");
  });
});

describe("toSpeakableWord", () => {
  it("converts blanks (runs of _) to proper words in all 3 languages", () => {
    assert.equal(toSpeakableWord("___", "en"), "blank");
    assert.equal(toSpeakableWord("____", "hi"), "खाली जगह");
    assert.equal(toSpeakableWord("_", "kn"), "ಖಾಲಿ ಜಾಗ");
    assert.equal(toSpeakableWord("___?", "en"), "blank?");
  });

  it("converts mathematical symbols to words", () => {
    assert.equal(toSpeakableWord("+", "en"), "plus");
    assert.equal(toSpeakableWord("+", "hi"), "प्लस");
    assert.equal(toSpeakableWord("+", "kn"), "ಪ್ಲಸ್");

    assert.equal(toSpeakableWord("=", "en"), "equals");
    assert.equal(toSpeakableWord("=", "hi"), "बराबर");
    assert.equal(toSpeakableWord("=", "kn"), "ಸಮ");

    assert.equal(toSpeakableWord("×", "en"), "times");
    assert.equal(toSpeakableWord("×", "hi"), "गुणा");
    assert.equal(toSpeakableWord("×", "kn"), "ಗುಣಿಸು");

    assert.equal(toSpeakableWord("÷", "en"), "divided by");
    assert.equal(toSpeakableWord("÷", "hi"), "भाग");
    assert.equal(toSpeakableWord("÷", "kn"), "ಭಾಗಿಸು");

    assert.equal(toSpeakableWord("%", "en"), "percent");
    assert.equal(toSpeakableWord("%", "hi"), "प्रतिशत");
    assert.equal(toSpeakableWord("%", "kn"), "ಪ್ರತಿಶತ");

    assert.equal(toSpeakableWord("₹", "en"), "rupees");
    assert.equal(toSpeakableWord("₹", "hi"), "रुपये");
    assert.equal(toSpeakableWord("₹", "kn"), "ರೂಪಾಯಿ");
  });

  it("handles minus only between numbers and leaves hyphenated words alone", () => {
    // Mathematical minus U+2212
    assert.equal(toSpeakableWord("−", "en"), "minus");
    assert.equal(toSpeakableWord("−", "hi"), "माइनस");
    assert.equal(toSpeakableWord("−", "kn"), "ಮೈನಸ್");

    // ASCII hyphen between numbers
    assert.equal(toSpeakableWord("-", "en", "3758", "2013"), "minus");
    assert.equal(toSpeakableWord("12-5", "en"), "12 minus 5");
    assert.equal(toSpeakableWord("12-5", "hi"), "12 माइनस 5");

    // Hyphenated words with letters are left alone
    assert.equal(toSpeakableWord("two-digit", "en"), "two-digit");
    assert.equal(toSpeakableWord("well-known", "en"), "well-known");
    assert.equal(toSpeakableWord("-", "en", "word", "word"), "-");
  });

  it("converts currency and percent attached to numbers", () => {
    assert.equal(toSpeakableWord("₹50", "en"), "50 rupees");
    assert.equal(toSpeakableWord("₹50", "hi"), "50 रुपये");
    assert.equal(toSpeakableWord("₹50", "kn"), "50 ರೂಪಾಯಿ");

    assert.equal(toSpeakableWord("25%", "en"), "25 percent");
    assert.equal(toSpeakableWord("25%", "hi"), "25 प्रतिशत");
    assert.equal(toSpeakableWord("25%", "kn"), "25 ಪ್ರತಿಶತ");
  });

  it("converts fractions properly across all 3 languages", () => {
    // 1/2
    assert.equal(toSpeakableWord("1/2", "en"), "half");
    assert.equal(toSpeakableWord("1/2", "hi"), "आधा");
    assert.equal(toSpeakableWord("1/2", "kn"), "ಅರ್ಧ");

    // 1/4
    assert.equal(toSpeakableWord("1/4", "en"), "quarter");
    assert.equal(toSpeakableWord("1/4", "hi"), "एक चौथाई");
    assert.equal(toSpeakableWord("1/4", "kn"), "ಕಾಲು");

    // 3/4
    assert.equal(toSpeakableWord("3/4", "en"), "three quarters");
    assert.equal(toSpeakableWord("3/4", "hi"), "तीन चौथाई");
    assert.equal(toSpeakableWord("3/4", "kn"), "ಮುಕ್ಕಾಲು");

    // General a/b
    assert.equal(toSpeakableWord("2/3", "en"), "2 by 3");
    assert.equal(toSpeakableWord("2/3", "hi"), "2 बटा 3");
    assert.equal(toSpeakableWord("2/3", "kn"), "2 ಬೈ 3");

    // Trailing punctuation preserved
    assert.equal(toSpeakableWord("1/2?", "en"), "half?");
  });
});

describe("estimateWordDuration", () => {
  it("costs digits proportionally (~500ms per digit) matching Chrome measurements", () => {
    const dur14 = estimateWordDuration("14");
    // "14" takes ~1.1s in Chrome
    assert.ok(dur14 >= 1000 && dur14 <= 1400, `"14" estimate was ${dur14}ms, expected ~1.1-1.2s`);

    const durBig = estimateWordDuration("229304");
    // "229304" takes ~3.3s in Chrome
    assert.ok(durBig >= 3000 && durBig <= 3700, `"229304" estimate was ${durBig}ms, expected ~3.3s`);
  });

  it("does not count Indic combining marks as full letters", () => {
    // "रवि" has 2 base consonants (र, व) and 1 vowel matra (ि)
    const durRavi = estimateWordDuration("रवि");
    const durRav = estimateWordDuration("रव");
    // Should be almost identical since matra is a combining mark
    assert.equal(Math.round(durRavi), Math.round(durRav));
  });
});

describe("prepareChunks and character mapping", () => {
  it("splits multi-sentence questions into separate chunks", () => {
    const text = "Ravi has 12 mangoes and gives away 5. How many mangoes are left?";
    const chunks = prepareChunks(text, "en", "q");
    assert.equal(chunks.length, 2);

    assert.equal(chunks[0].startWordIndex, 0);
    assert.equal(chunks[0].endWordIndex, 7);
    assert.ok(chunks[0].spokenText.includes("Ravi"));
    assert.ok(chunks[0].spokenText.includes("5."));

    assert.equal(chunks[1].startWordIndex, 8);
    assert.equal(chunks[1].endWordIndex, 12);
    assert.ok(chunks[1].spokenText.includes("How"));
  });

  it("maps character positions back to displayed words accurately", () => {
    const text = "3758 − 2013 = ___";
    const [chunk] = prepareChunks(text, "en", "q");
    assert.equal(chunk.spokenText, "3758 minus 2013 equals blank");

    // Check mapping
    // "3758" -> word 0
    assert.equal(chunk.charToWordIndex[0], 0);
    assert.equal(chunk.charToWordIndex[3], 0);

    // "minus" -> word 1 ("−")
    const minusStart = chunk.spokenText.indexOf("minus");
    assert.equal(chunk.charToWordIndex[minusStart], 1);
    assert.equal(chunk.charToWordIndex[minusStart + 3], 1);

    // "2013" -> word 2 ("2013")
    const num2Start = chunk.spokenText.indexOf("2013");
    assert.equal(chunk.charToWordIndex[num2Start], 2);

    // "equals" -> word 3 ("=")
    const eqStart = chunk.spokenText.indexOf("equals");
    assert.equal(chunk.charToWordIndex[eqStart], 3);

    // "blank" -> word 4 ("___")
    const blankStart = chunk.spokenText.indexOf("blank");
    assert.equal(chunk.charToWordIndex[blankStart], 4);
    assert.equal(chunk.charToWordIndex[blankStart + 4], 4);

    // Char mapping covers full spokenText length
    assert.equal(chunk.charToWordIndex.length, chunk.spokenText.length);
  });
});

describe("selectVoice", () => {
  const mockVoices = [
    { name: "Google हिन्दी", lang: "hi-IN", localService: false },
    { name: "Microsoft Heera - English (India)", lang: "en-IN", localService: true },
    { name: "Microsoft Ravi - English (India)", lang: "en-IN", localService: true },
    { name: "Google US English", lang: "en-US", localService: false },
  ];

  it("prefers localService voices with exact tag match", () => {
    const voice = selectVoice(mockVoices, "en-IN");
    assert.ok(voice);
    assert.equal(voice.lang, "en-IN");
    assert.equal(voice.localService, true);
  });

  it("falls back to same language prefix if exact tag is not available", () => {
    const voice = selectVoice(mockVoices, "hi");
    assert.ok(voice);
    assert.equal(voice.name, "Google हिन्दी");
  });

  it("returns null when no voice exists for the language", () => {
    const voice = selectVoice(mockVoices, "kn");
    assert.equal(voice, null);
  });
});

describe("createCalibrationTracker", () => {
  it("starts at 1.0 and calibrates smoothly", () => {
    const tracker = createCalibrationTracker();
    assert.equal(tracker.getCalibration("TestVoice"), 1.0);

    // Actual took 1200ms when estimated 1000ms (ratio 1.2)
    tracker.update("TestVoice", 1200, 1000);
    // 0.7 * 1.0 + 0.3 * 1.2 = 1.06
    assert.ok(Math.abs(tracker.getCalibration("TestVoice") - 1.06) < 0.01);
  });
});

describe("prepareTtsChunks (200-character chunking for online TTS)", () => {
  it("keeps short segments intact without exceeding 200 characters", () => {
    const segments = [
      { id: "q", text: "What is 5 + 3?", lang: "en" },
      { id: "opt-0", text: "8", lang: "en" },
    ];
    const chunks = prepareTtsChunks(segments, 0.85, 200);
    assert.equal(chunks.length, 2);
    assert.equal(chunks[0].spokenText, "What is 5 plus 3?");
    assert.ok(chunks[0].spokenText.length <= 200);
    assert.equal(chunks[1].spokenText, "8");
    assert.ok(chunks[1].spokenText.length <= 200);
  });

  it("splits multi-sentence text at sentence boundaries into <= 200 char chunks", () => {
    const s1 = "This is the first sentence about mathematics in school.";
    const s2 = "Here is a second sentence explaining the fundamental rules of addition and subtraction clearly.";
    const s3 = "Finally, we have a third sentence that wraps up the whole problem so learners understand.";
    const text = `${s1} ${s2} ${s3}`;
    const chunks = prepareTtsChunks([{ id: "q", text, lang: "en" }], 0.85, 120);

    assert.ok(chunks.length >= 2);
    for (const chunk of chunks) {
      assert.ok(chunk.spokenText.length <= 120, `Chunk length ${chunk.spokenText.length} exceeded 120`);
    }
  });

  it("splits very long sentences at word boundaries so every chunk is <= 200 chars", () => {
    const longWords = Array.from({ length: 45 }, (_, i) => `word${i + 1}`).join(" ");
    const chunks = prepareTtsChunks([{ id: "q", text: longWords, lang: "en" }], 0.85, 100);

    assert.ok(chunks.length > 1);
    for (const chunk of chunks) {
      assert.ok(chunk.spokenText.length <= 100, `Chunk length ${chunk.spokenText.length} exceeded 100`);
    }
  });

  it("preserves Kannada text and segments in exact order", () => {
    const segments = [
      { id: "q", text: "ಮೂರು ಮತ್ತು ನಾಲ್ಕನ್ನು ಕೂಡಿಸಿದರೆ ಎಷ್ಟು ಬರುತ್ತದೆ?", lang: "kn" },
      { id: "opt-0", text: "ಏಳು", lang: "kn" },
      { id: "opt-1", text: "ಎಂಟು", lang: "kn" },
    ];
    const chunks = prepareTtsChunks(segments, 0.85, 200);
    assert.equal(chunks.length, 3);
    assert.equal(chunks[0].segmentId, "q");
    assert.equal(chunks[0].lang, "kn");
    assert.equal(chunks[1].segmentId, "opt-0");
    assert.equal(chunks[2].segmentId, "opt-1");
    for (const chunk of chunks) {
      assert.ok(chunk.spokenText.length <= 200);
      assert.ok(chunk.wordEstimates.length > 0);
      assert.ok(chunk.totalEstimatedMs > 0);
    }
  });
});
