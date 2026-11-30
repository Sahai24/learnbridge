// Pure helpers for speech synthesis and text-to-speech mapping.
// No browser APIs (window, document, SpeechSynthesis) are used here so this
// module can be tested in Node.js and run in any environment.

export const wordsOf = (text) =>
  Array.from(String(text).matchAll(/\S+/g), (m) => ({ word: m[0], start: m.index }));

export function normalizeLang(lang) {
  if (!lang) return "en";
  const prefix = String(lang).slice(0, 2).toLowerCase();
  return prefix === "hi" ? "hi" : prefix === "kn" ? "kn" : "en";
}

const DICT = {
  en: {
    blank: "blank",
    plus: "plus",
    minus: "minus",
    times: "times",
    divided_by: "divided by",
    equals: "equals",
    percent: "percent",
    rupees: "rupees",
    half: "half",
    quarter: "quarter",
    three_quarters: "three quarters",
    fraction_by: (a, b) => `${a} by ${b}`,
  },
  hi: {
    blank: "खाली जगह",
    plus: "प्लस",
    minus: "माइनस",
    times: "गुणा",
    divided_by: "भाग",
    equals: "बराबर",
    percent: "प्रतिशत",
    rupees: "रुपये",
    half: "आधा",
    quarter: "एक चौथाई",
    three_quarters: "तीन चौथाई",
    fraction_by: (a, b) => `${a} बटा ${b}`,
  },
  kn: {
    blank: "ಖಾಲಿ ಜಾಗ",
    plus: "ಪ್ಲಸ್",
    minus: "ಮೈನಸ್",
    times: "ಗುಣಿಸು",
    divided_by: "ಭಾಗಿಸು",
    equals: "ಸಮ",
    percent: "ಪ್ರತಿಶತ",
    rupees: "ರೂಪಾಯಿ",
    half: "ಅರ್ಧ",
    quarter: "ಕಾಲು",
    three_quarters: "ಮುಕ್ಕಾಲು",
    fraction_by: (a, b) => `${a} ಬೈ ${b}`,
  },
};

/**
 * Converts a displayed word token into speakable text.
 * - Blanks (runs of _) -> "blank" / "खाली जगह" / "ಖಾಲಿ ಜಾಗ"
 * - Math operators: + × ÷ = % ₹
 * - Minus: − (U+2212) or - (U+002D) only between numbers
 * - Fractions: 1/2, 1/4, 3/4, or general a/b
 * - Preserves hyphenated words (e.g. "two-digit")
 */
export function toSpeakableWord(word, lang = "en", prevWord = null, nextWord = null) {
  if (!word) return "";
  const code = normalizeLang(lang);
  const dict = DICT[code] || DICT.en;

  // 1. Blanks: runs of _ (e.g. ___, ____, optionally followed by punctuation)
  const blankMatch = word.match(/^(_+)([.,?!:;।]*)$/);
  if (blankMatch) {
    return `${dict.blank}${blankMatch[2]}`;
  }

  // 2. Standalone math symbols
  if (word === "+") return dict.plus;
  if (word === "=") return dict.equals;
  if (word === "×") return dict.times;
  if (word === "÷") return dict.divided_by;
  if (word === "%") return dict.percent;
  if (word === "₹") return dict.rupees;
  if (word === "−") return dict.minus; // U+2212 mathematical minus

  // Standalone ASCII hyphen/minus: only between numbers
  if (word === "-") {
    const isPrevNum = prevWord && /\d/.test(prevWord);
    const isNextNum = nextWord && /\d/.test(nextWord);
    return isPrevNum && isNextNum ? dict.minus : "-";
  }

  // 3. Fractions like 1/2, 1/4, 3/4, or a/b (with optional punctuation)
  const fracMatch = word.match(/^(\d+)\/(\d+)([.,?!:;।]*)$/);
  if (fracMatch) {
    const [, num, den, punct] = fracMatch;
    if (num === "1" && den === "2") return `${dict.half}${punct}`;
    if (num === "1" && den === "4") return `${dict.quarter}${punct}`;
    if (num === "3" && den === "4") return `${dict.three_quarters}${punct}`;
    return `${dict.fraction_by(num, den)}${punct}`;
  }

  // 4. Currency symbol attached to number (e.g. ₹50, ₹1,200)
  const rupeeMatch = word.match(/^₹\s*([\d,]+)([.,?!:;।]*)$/);
  if (rupeeMatch) {
    return `${rupeeMatch[1]} ${dict.rupees}${rupeeMatch[2]}`;
  }

  // 5. Percent attached to number (e.g. 25%, 25.5%)
  const pctMatch = word.match(/^([\d,.]+)\s*%([.,?!:;।]*)$/);
  if (pctMatch) {
    return `${pctMatch[1]} ${dict.percent}${pctMatch[2]}`;
  }

  // 6. Subtraction between numbers within a single token (e.g. "12-5" or "12−5")
  // Note: hyphenated words with letters (e.g. "two-digit") are NOT matched here and stay untouched.
  const minusBetweenNumMatch = word.match(/^(\d+)[-−](\d+)([.,?!:;।]*)$/);
  if (minusBetweenNumMatch) {
    return `${minusBetweenNumMatch[1]} ${dict.minus} ${minusBetweenNumMatch[2]}${minusBetweenNumMatch[3]}`;
  }

  // 7. Plus, times, divided-by within a single token (e.g. "12+5", "12×5", "12÷5")
  const plusMatch = word.match(/^(\d+)\+(\d+)([.,?!:;।]*)$/);
  if (plusMatch) return `${plusMatch[1]} ${dict.plus} ${plusMatch[2]}${plusMatch[3]}`;

  const timesMatch = word.match(/^(\d+)×(\d+)([.,?!:;।]*)$/);
  if (timesMatch) return `${timesMatch[1]} ${dict.times} ${timesMatch[2]}${timesMatch[3]}`;

  const divMatch = word.match(/^(\d+)÷(\d+)([.,?!:;।]*)$/);
  if (divMatch) return `${divMatch[1]} ${dict.divided_by} ${divMatch[2]}${divMatch[3]}`;

  return word;
}

/**
 * Estimates spoken duration for a word in milliseconds based on its spoken form.
 * - Digits cost ~450ms each (capped at 4500ms).
 * - Indic combining marks (\p{M}) are excluded from base letter counts.
 * - Base letters cost ~70ms each.
 * - Minimum base word duration of ~120ms.
 */
export function estimateWordDuration(spokenWord, rate = 0.85) {
  if (!spokenWord) return 100;
  const digits = (spokenWord.match(/\d/g) || []).length;
  // Strip combining marks (accents, matras, viramas)
  const nonCombining = spokenWord.replace(/\p{M}/gu, "");
  const letters = (nonCombining.match(/[\p{L}]/gu) || []).length;

  let ms = 120; // base word articulation
  if (digits > 0) {
    ms += Math.min(digits * 450, 4500);
  }
  if (letters > 0) {
    ms += letters * 70;
  }
  if (/[,،،]/.test(spokenWord)) {
    ms += 150;
  } else if (/[.?!।]$/.test(spokenWord)) {
    ms += 250;
  }
  return ms / (rate || 0.85);
}

/**
 * Chooses the best voice for the given language.
 * 1. Exact language tag match (e.g. "hi-IN" === "hi-IN"), preferring localService: true.
 * 2. Same language prefix match (e.g. "hi-*" for "hi"), preferring localService: true.
 * Returns null if no voice matches the language prefix.
 */
export function selectVoice(voices, lang) {
  if (!voices || voices.length === 0 || !lang) return null;
  const target = String(lang).toLowerCase().replace(/_/g, "-");
  const targetPrefix = target.split("-")[0];

  const exact = voices.filter(
    (v) => v.lang && v.lang.toLowerCase().replace(/_/g, "-") === target
  );
  if (exact.length > 0) {
    const local = exact.find((v) => v.localService);
    return local || exact[0];
  }

  const prefixMatches = voices.filter(
    (v) => v.lang && v.lang.toLowerCase().replace(/_/g, "-").split("-")[0] === targetPrefix
  );
  if (prefixMatches.length > 0) {
    const local = prefixMatches.find((v) => v.localService);
    return local || prefixMatches[0];
  }

  return null;
}

/**
 * Splits displayed text into sentence-sized chunks, building spoken text,
 * word estimates, and character-to-displayed-word index mapping.
 */
export function prepareChunks(text, lang = "en", segmentId = "q", rate = 0.85) {
  const words = wordsOf(text);
  if (words.length === 0) return [];

  // Group words into sentences
  const sentenceGroups = [];
  let currentGroup = [];

  for (let i = 0; i < words.length; i++) {
    currentGroup.push({ ...words[i], globalIndex: i });
    const isTerminator = /[.?!।]$/.test(words[i].word);
    const hasNext = i + 1 < words.length;
    // Split at terminator if there are more words, or if group is getting long (> 20 words)
    if ((isTerminator && hasNext) || (currentGroup.length >= 22 && hasNext)) {
      sentenceGroups.push(currentGroup);
      currentGroup = [];
    }
  }
  if (currentGroup.length > 0) {
    sentenceGroups.push(currentGroup);
  }

  // Build chunk structures
  return sentenceGroups.map((group, chunkIndex) => {
    let spokenText = "";
    const charToWordIndex = [];
    const wordEstimates = [];

    for (let k = 0; k < group.length; k++) {
      const item = group[k];
      const prev = item.globalIndex > 0 ? words[item.globalIndex - 1].word : null;
      const next = item.globalIndex + 1 < words.length ? words[item.globalIndex + 1].word : null;
      const spWord = toSpeakableWord(item.word, lang, prev, next);

      if (spokenText.length > 0) {
        charToWordIndex.push(item.globalIndex);
        spokenText += " ";
      }

      const start = spokenText.length;
      spokenText += spWord;
      const end = spokenText.length;

      for (let c = start; c < end; c++) {
        charToWordIndex.push(item.globalIndex);
      }

      const dur = estimateWordDuration(spWord, rate);
      wordEstimates.push({ wordIndex: item.globalIndex, duration: dur });
    }

    const totalEstimatedMs = wordEstimates.reduce((acc, w) => acc + w.duration, 0);

    return {
      segmentId,
      chunkIndex,
      startWordIndex: group[0].globalIndex,
      endWordIndex: group[group.length - 1].globalIndex,
      spokenText,
      charToWordIndex,
      wordEstimates,
      totalEstimatedMs,
    };
  });
}

/**
 * Creates a voice calibration manager to adjust timing estimates based on actual utterance duration.
 */
export function createCalibrationTracker() {
  const calibrations = new Map();

  return {
    getCalibration(voiceKey) {
      if (!voiceKey) return 1.0;
      return calibrations.get(voiceKey) || 1.0;
    },
    update(voiceKey, actualMs, estimatedMs) {
      if (!voiceKey || !actualMs || !estimatedMs || estimatedMs < 200 || actualMs < 100) return;
      const ratio = Math.max(0.5, Math.min(2.0, actualMs / estimatedMs));
      const current = calibrations.get(voiceKey) || 1.0;
      // Exponential moving average: 70% previous, 30% new
      const next = current * 0.7 + ratio * 0.3;
      calibrations.set(voiceKey, next);
    },
  };
}

/**
 * Splits text into chunks of at most maxChars (default 200), breaking at
 * sentence boundaries first, then at word boundaries if a sentence is too long.
 * Retains mapping from spoken words to original word indices and estimated durations.
 */
export function prepareTtsChunks(segments, rate = 0.85, maxChars = 200) {
  const result = [];

  for (const seg of segments || []) {
    const words = wordsOf(seg.text);
    if (words.length === 0) continue;

    const lang = normalizeLang(seg.lang);

    // Compute speakable words and estimates for each word
    const speakableWords = words.map((item, i) => {
      const prev = i > 0 ? words[i - 1].word : null;
      const next = i + 1 < words.length ? words[i + 1].word : null;
      const sp = toSpeakableWord(item.word, lang, prev, next);
      const dur = estimateWordDuration(sp, rate);
      return {
        wordIndex: i,
        displayWord: item.word,
        spokenWord: sp,
        duration: dur,
        isSentenceEnd: /[.?!।]$/.test(item.word),
      };
    });

    // Group into chunks of at most maxChars
    let currentChunkWords = [];
    let currentChunkLength = 0;

    const flushChunk = () => {
      if (currentChunkWords.length === 0) return;
      const spokenText = currentChunkWords.map((w) => w.spokenWord).join(" ").trim();
      const wordEstimates = currentChunkWords.map((w) => ({
        wordIndex: w.wordIndex,
        duration: w.duration,
      }));
      const totalEstimatedMs = wordEstimates.reduce((acc, w) => acc + w.duration, 0);

      result.push({
        segmentId: seg.id,
        lang,
        spokenText,
        wordEstimates,
        totalEstimatedMs,
      });

      currentChunkWords = [];
      currentChunkLength = 0;
    };

    // First break into sentence units
    const sentences = [];
    let curSent = [];
    for (const w of speakableWords) {
      curSent.push(w);
      if (w.isSentenceEnd) {
        sentences.push(curSent);
        curSent = [];
      }
    }
    if (curSent.length > 0) {
      sentences.push(curSent);
    }

    // Now pack sentences into chunks <= maxChars. If a sentence exceeds maxChars, pack its words.
    for (const sent of sentences) {
      const sentSpokenLen = sent.map((w) => w.spokenWord).join(" ").length;

      // If the whole sentence fits in the current chunk
      const additionalLen = (currentChunkLength > 0 ? 1 : 0) + sentSpokenLen;
      if (currentChunkLength + additionalLen <= maxChars) {
        currentChunkWords.push(...sent);
        currentChunkLength += additionalLen;
      } else if (sentSpokenLen <= maxChars) {
        // Sentence fits in a fresh chunk
        flushChunk();
        currentChunkWords.push(...sent);
        currentChunkLength = sentSpokenLen;
      } else {
        // Sentence is itself longer than maxChars: split word by word
        for (const w of sent) {
          const wordLen = w.spokenWord.length;
          const addWordLen = (currentChunkLength > 0 ? 1 : 0) + wordLen;
          if (currentChunkLength + addWordLen <= maxChars) {
            currentChunkWords.push(w);
            currentChunkLength += addWordLen;
          } else {
            flushChunk();
            currentChunkWords.push(w);
            currentChunkLength = wordLen;
          }
        }
      }
    }
    flushChunk();
  }

  return result;
}
