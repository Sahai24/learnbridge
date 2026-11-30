// Pure logic for determining the primary "Next step" on Student and Teacher home screens.
// Grounded in real API response shapes from learn/dashboards.py and learn/booktests.py.

export function getStudentNextStep(data) {
  if (!data) return null;

  // 1. If enrolled in a classroom but no PIN is set yet
  if (data.needs_pin) {
    return {
      key: "pin",
      kicker: "Next step",
      title: "Protect your progress with a PIN",
      desc: "Choose a 4 to 6 digit PIN so you can come back to your work safely.",
      actionLabel: "Set student PIN",
      actionTarget: "sec-pin",
    };
  }

  // 2. Open assigned test that hasn't been completed yet
  // An open test with tries === 0 || waiting === true is the one to take; closed or finished ones are not.
  const tests = Array.isArray(data.tests) ? data.tests : [];
  const openTest = tests.find((t) => t.open && (t.tries === 0 || t.waiting === true));

  // If test is already in progress (waiting), prioritize completing it immediately
  if (openTest && openTest.waiting) {
    return {
      key: "test",
      kicker: "Next step",
      title: `Continue test: ${openTest.title}`,
      desc: "You have a test in progress. Pick up where you left off.",
      actionLabel: "Continue test",
      href: `/learn/test/${openTest.id}`,
    };
  }

  // 3. If diagnostic check is in progress or not finished
  const isDiagnostic =
    data.phase === "diagnostic" ||
    data.track?.phase === "diagnostic" ||
    (!data.phase && !data.track?.phase && (data.totals?.answers ?? data.answers_count ?? 0) === 0);

  if (isDiagnostic) {
    const done = data.diagnostic?.done ?? 0;
    const total = data.diagnostic?.total ?? 0;
    return {
      key: "diagnostic",
      kicker: "Next step",
      title: done > 0 ? "Continue your quick check" : "Complete your quick check",
      desc:
        done > 0
          ? `You have answered ${done} of about ${total} questions.`
          : "Answer a short set of questions so we can find what you know and where to help.",
      actionLabel: done > 0 ? "Continue quick check" : "Start quick check",
      href: "/learn/play",
    };
  }

  // 4. Assigned test with 0 tries
  if (openTest) {
    return {
      key: "test",
      kicker: "Next step",
      title: `Take test: ${openTest.title}`,
      desc: "Your teacher has assigned a test for your class.",
      actionLabel: "Start test",
      href: `/learn/test/${openTest.id}`,
    };
  }

  // 5. Default: continue adaptive practice
  const subj =
    data.subject_names?.en ||
    data.subject_name ||
    (typeof data.subject === "string" ? data.subject : "maths");

  return {
    key: "practice",
    kicker: "Next step",
    title: "Continue practice",
    desc: `Practise ${subj} with questions chosen for your level.`,
    actionLabel: "Start practice",
    href: "/learn/play",
  };
}

export function getTeacherNextStep(overview) {
  if (!overview) return null;

  const totals = overview.totals || {};
  const classes = overview.classes || [];
  const firstClass = classes[0];

  // 1. No classes created yet
  if ((totals.classes || 0) === 0 || classes.length === 0) {
    return {
      key: "create_class",
      kicker: "Next step",
      title: "Create your first class",
      desc: "Set up a class to enrol students and track diagnostic learning progress.",
      actionLabel: "Create a class",
      actionTarget: "new-class-form",
    };
  }

  // 2. Class exists but has zero learners
  const emptyClass = classes.find((c) => (c.n || 0) === 0);
  if ((totals.learners || 0) === 0 || emptyClass) {
    const target = emptyClass || firstClass;
    const code = target?.code || "";
    return {
      key: "share_code",
      kicker: "Next step",
      title: `Share class code: ${code}`,
      desc: `Give code ${code} to your students to let them join from the start page.`,
      actionLabel: "Copy class code",
      copyText: code,
    };
  }

  // 3. Questions waiting for teacher approval: point to the specific class
  if ((totals.pending_approval || 0) > 0) {
    const pendingClass = classes.find((c) => (c.pending_approval || 0) > 0) || firstClass;
    const targetCode = pendingClass?.code || "";
    return {
      key: "review_questions",
      kicker: "Next step",
      title: "Review waiting questions",
      desc: `${totals.pending_approval} AI question${
        totals.pending_approval === 1 ? "" : "s"
      } waiting for your approval before students see them.`,
      actionLabel: "Review questions",
      href: targetCode ? `/teacher/class/${targetCode}/books` : "/teacher/books",
    };
  }

  // 4. No textbook uploaded yet (and not a demo account): point to the specific class
  const classWithoutBooks = classes.find((c) => (c.books || 0) === 0);
  if (!overview.is_demo && ((totals.books || 0) === 0 || classWithoutBooks)) {
    const targetClass = classWithoutBooks || firstClass;
    const targetCode = targetClass?.code || "";
    return {
      key: "upload_textbook",
      kicker: "Next step",
      title: "Upload a class textbook",
      desc: `Upload an e-book or chapter PDF${
        targetClass?.name ? ` for ${targetClass.name}` : ""
      } to generate practice questions grounded in your syllabus.`,
      actionLabel: "Upload textbook",
      href: targetCode ? `/teacher/class/${targetCode}/books` : "/teacher/books",
    };
  }

  // 5. No tests created yet (and not a demo account)
  if ((totals.tests || 0) === 0 && !overview.is_demo) {
    return {
      key: "set_test",
      kicker: "Next step",
      title: "Set your first class test",
      desc: "Choose topics and question counts to check your students' understanding.",
      actionLabel: "Set a test",
      href: "/teacher/tests",
    };
  }

  // 6. Default: view student diagnostics / progress report for the first class
  return {
    key: "class_report",
    kicker: "Next step",
    title: "Review class progress",
    desc: `Check recent diagnostic progress and gaps for ${firstClass?.name || "your class"}.`,
    actionLabel: "View report",
    href: firstClass?.code ? `/teacher/class/${firstClass.code}/report` : "/teacher/tests",
  };
}
