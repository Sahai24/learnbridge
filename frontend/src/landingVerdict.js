// Pure module for landing page interactive chalkboard diagnosis.
// Maps question answer pattern (comfortable language vs English) to diagnostic verdict.
// Aligned with engine/classifier.py categories: SECURE, LANGUAGE, SKILL, UNKNOWN.

export function getDiagnosticVerdict(comfortableRight, englishRight) {
  const cRight = Boolean(comfortableRight === true || comfortableRight === "right");
  const eRight = Boolean(englishRight === true || englishRight === "right");

  if (cRight && eRight) {
    return {
      key: "secure",
      title: "Secure",
      desc: "Nothing to fix. A harder question comes next.",
      tagLabel: "Secure",
    };
  }

  if (cRight && !eRight) {
    return {
      key: "language",
      title: "Language gap",
      desc: "The maths is fine. The words are in the way. She gets word help, then tries again without it.",
      tagLabel: "Language gap",
    };
  }

  if (!cRight && !eRight) {
    return {
      key: "skill",
      title: "Skill gap",
      desc: "The idea needs practice, starting in the language she knows best.",
      tagLabel: "Skill gap",
    };
  }

  // !cRight && eRight: Wrong in comfortable language, right in English
  return {
    key: "unknown",
    title: "Ask again",
    desc: "Probably a slip. One more question settles it.",
    tagLabel: "Ask again",
  };
}
