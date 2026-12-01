// Pure logic for student progress rail steps on Dashboard.
// Real data shapes from learner_dashboard:
// - phase: "diagnostic" | "practice"
// - diagnostic: { done, total }
// - totals: { answers, correct, accuracy, days, streak, secure, topics }
// - tests: [{ id, title, open, waiting, tries, is_self, last }]

export function calculateStudentRail(data) {
  if (!data) return [];

  const phase = data.phase || "diagnostic";
  const diagnostic = data.diagnostic || { done: 0, total: 10 };
  const totals = data.totals || { answers: 0 };
  const allTests = Array.isArray(data.tests) ? data.tests : [];

  const isDiagDone = phase === "practice";
  const openTests = allTests.filter((t) => t.open && (t.tries === 0 || t.waiting));
  const hasOpenTest = openTests.length > 0;
  const hasCompletedTest = allTests.some((t) => (t.tries || 0) > 0);

  // 1. Quick check
  let quickState = "waiting";
  let quickLabel = "Waiting";
  let quickDetail = "Short check to find your level";

  if (isDiagDone) {
    quickState = "done";
    quickLabel = "Done";
    quickDetail = "Completed diagnostic baseline";
  } else {
    quickState = "current";
    quickLabel = "Current step";
    quickDetail =
      diagnostic.done > 0
        ? `${diagnostic.done} of about ${diagnostic.total} questions done`
        : "Start check to find your level";
  }

  // 2. Practice
  let practiceState = "waiting";
  let practiceLabel = "Waiting";
  let practiceDetail = "Opens after quick check";

  if (isDiagDone) {
    const secureCount = totals.secure;
    const topicsCount = totals.topics;
    const hasSecureMetric = secureCount !== undefined && topicsCount !== undefined;

    if (hasOpenTest) {
      practiceState = "done";
      practiceLabel = "Done";
      practiceDetail = hasSecureMetric
        ? `${secureCount} of ${topicsCount} topics secure`
        : `${totals.answers} questions answered`;
    } else if (totals.answers >= 15 || hasCompletedTest) {
      practiceState = "done";
      practiceLabel = "Done";
      practiceDetail = hasSecureMetric
        ? `${secureCount} of ${topicsCount} topics secure`
        : `${totals.answers} questions answered`;
    } else {
      practiceState = "current";
      practiceLabel = "Current step";
      practiceDetail = hasSecureMetric
        ? `${secureCount} of ${topicsCount} topics secure`
        : "Practise with guided feedback";
    }
  }

  // 3. Tests
  let testState = "waiting";
  let testLabel = "Waiting";
  let testDetail = "Assigned by your teacher or self-tests";

  if (hasOpenTest) {
    testState = "current";
    testLabel = "Current step";
    testDetail = `${openTests.length} test${openTests.length === 1 ? "" : "s"} ready to take`;
  } else if (hasCompletedTest) {
    testState = "done";
    testLabel = "Done";
    testDetail = "Tests completed";
  } else if (isDiagDone) {
    testState = "waiting";
    testLabel = "Waiting";
    testDetail = "Available any time or assigned by teacher";
  }

  return [
    {
      key: "diagnostic",
      number: 1,
      title: "Quick check",
      state: quickState,
      label: quickLabel,
      detail: quickDetail,
    },
    {
      key: "practice",
      number: 2,
      title: "Practice",
      state: practiceState,
      label: practiceLabel,
      detail: practiceDetail,
    },
    {
      key: "tests",
      number: 3,
      title: "Tests",
      state: testState,
      label: testLabel,
      detail: testDetail,
    },
  ];
}
