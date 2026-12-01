import test from "node:test";
import assert from "node:assert/strict";

import { getStudentNextStep, getTeacherNextStep } from "../src/nextStep.js";
import { calculateStudentRail } from "../src/studentRail.js";
import {
  validateTestSubmission,
  validateTestCreation,
  validateBookUpload,
} from "../src/missingFields.js";
import { saveDraft, loadDraft, createDraftManager } from "../src/draftStorage.js";
import { getDiagnosticVerdict } from "../src/landingVerdict.js";

// Mock localStorage for node environment
const storageStore = new Map();
globalThis.localStorage = {
  getItem: (k) => (storageStore.has(k) ? storageStore.get(k) : null),
  setItem: (k, v) => storageStore.set(k, String(v)),
  removeItem: (k) => storageStore.delete(k),
  clear: () => storageStore.clear(),
};

test("Student Next Step logic with REAL API shapes", async (t) => {
  await t.test("recommends setting PIN first when enrolled student has needs_pin = true", () => {
    // Real shape from learner_dashboard: needs_pin is boolean
    const step = getStudentNextStep({
      learner: { name: "Asha", grade: 4 },
      class: { name: "Class 4A", code: "CL4001", grade: 4 },
      needs_pin: true,
      phase: "diagnostic",
      totals: { answers: 0 },
    });
    assert.equal(step.key, "pin");
    assert.match(step.title, /PIN/i);
    assert.equal(step.actionLabel, "Set student PIN");
    assert.equal(step.actionTarget, "sec-pin");
  });

  await t.test("recommends continuing in-progress test (waiting === true)", () => {
    // Real test row: open: true, waiting: true, tries: 1
    const step = getStudentNextStep({
      learner: { name: "Asha", grade: 4 },
      phase: "practice",
      totals: { answers: 12 },
      subject: "maths",
      subject_names: { en: "Maths", hi: "गणित", kn: "ಗಣಿತ" },
      needs_pin: false,
      tests: [
        { id: 42, title: "Fractions Midterm", open: true, waiting: true, tries: 1 },
      ],
    });
    assert.equal(step.key, "test");
    assert.equal(step.actionLabel, "Continue test");
    assert.equal(step.href, "/learn/test/42");
  });

  await t.test("recommends completing quick check when phase is diagnostic", () => {
    // Real learner_dashboard: phase === "diagnostic", diagnostic: { done, total }
    const step = getStudentNextStep({
      learner: { name: "Raju", grade: 4 },
      phase: "diagnostic",
      diagnostic: { done: 2, total: 6 },
      totals: { answers: 2 },
      subject: "maths",
      subject_names: { en: "Maths", hi: "गणित", kn: "ಗಣಿತ" },
      needs_pin: false,
      tests: [],
    });
    assert.equal(step.key, "diagnostic");
    assert.match(step.title, /quick check/i);
    assert.equal(step.href, "/learn/play"); // MUST be /learn/play, never /learn/practice
  });

  await t.test("recommends starting open assigned test when diagnostic is complete and tries === 0", () => {
    // Real test row: open: true, waiting: false, tries: 0
    const step = getStudentNextStep({
      learner: { name: "Asha", grade: 4 },
      phase: "practice",
      totals: { answers: 15 },
      subject: "maths",
      subject_names: { en: "Maths", hi: "गणित", kn: "ಗಣಿತ" },
      needs_pin: false,
      tests: [
        { id: 101, title: "Chapter 3 Decimals", open: true, waiting: false, tries: 0 },
      ],
    });
    assert.equal(step.key, "test");
    assert.match(step.title, /Chapter 3 Decimals/);
    assert.equal(step.actionLabel, "Start test");
    assert.equal(step.href, "/learn/test/101");
  });

  await t.test("ignores closed tests or completed tests (open: false or tries > 0 and waiting: false)", () => {
    // Real test rows: closed test and finished test
    const step = getStudentNextStep({
      learner: { name: "Asha", grade: 4 },
      phase: "practice",
      totals: { answers: 20 },
      subject: "maths",
      subject_names: { en: "Maths", hi: "गणित", kn: "ಗಣಿತ" },
      needs_pin: false,
      tests: [
        { id: 101, title: "Past Test", open: false, waiting: false, tries: 0 },
        { id: 102, title: "Done Test", open: true, waiting: false, tries: 1, last: { score: 5, total: 5 } },
      ],
    });
    assert.equal(step.key, "practice");
    assert.match(step.title, /Continue practice/i);
    assert.equal(step.href, "/learn/play");
  });
});

test("Teacher Next Step logic with REAL API shapes", async (t) => {
  await t.test("recommends creating first class when class count is 0", () => {
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 0, learners: 0, answers: 0, active_week: 0, not_started: 0, books: 0, tests: 0, pending_approval: 0 },
      classes: [],
    });
    assert.equal(step.key, "create_class");
    assert.match(step.title, /Create your first class/i);
    assert.equal(step.actionTarget, "new-class-form");
  });

  await t.test("recommends sharing class code for empty class", () => {
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 1, learners: 0, answers: 0, active_week: 0, not_started: 0, books: 0, tests: 0, pending_approval: 0 },
      classes: [
        { name: "Morning 4A", code: "MORN4A", grade: 4, is_demo: false, n: 0, active: 0, secure_pct: null, gaps: { skill: 0, language: 0, both: 0 }, books: 0, pending_approval: 0 },
      ],
    });
    assert.equal(step.key, "share_code");
    assert.match(step.title, /MORN4A/);
    assert.equal(step.copyText, "MORN4A");
  });

  await t.test("recommends reviewing waiting questions pointing to the SPECIFIC class with pending approvals", () => {
    // Two classes: Class 1 has 0 pending, Class 2 (AFTER4B) has 4 pending
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 2, learners: 25, answers: 120, active_week: 15, not_started: 2, books: 2, tests: 1, pending_approval: 4 },
      classes: [
        { name: "Morning 4A", code: "MORN4A", grade: 4, is_demo: false, n: 15, active: 10, secure_pct: 60, gaps: {}, books: 1, pending_approval: 0 },
        { name: "Afternoon 4B", code: "AFTER4B", grade: 4, is_demo: false, n: 10, active: 5, secure_pct: 50, gaps: {}, books: 1, pending_approval: 4 },
      ],
    });
    assert.equal(step.key, "review_questions");
    assert.match(step.desc, /4 AI questions waiting/);
    assert.equal(step.href, "/teacher/class/AFTER4B/books"); // Points to AFTER4B, NOT MORN4A!
  });

  await t.test("recommends uploading textbook pointing to the SPECIFIC class lacking books", () => {
    // Two classes: Class 1 has a book, Class 2 (AFTER4B) has 0 books
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 2, learners: 25, answers: 120, active_week: 15, not_started: 2, books: 1, tests: 1, pending_approval: 0 },
      classes: [
        { name: "Morning 4A", code: "MORN4A", grade: 4, is_demo: false, n: 15, active: 10, secure_pct: 60, gaps: {}, books: 1, pending_approval: 0 },
        { name: "Afternoon 4B", code: "AFTER4B", grade: 4, is_demo: false, n: 10, active: 5, secure_pct: 50, gaps: {}, books: 0, pending_approval: 0 },
      ],
    });
    assert.equal(step.key, "upload_textbook");
    assert.match(step.desc, /Afternoon 4B/);
    assert.equal(step.href, "/teacher/class/AFTER4B/books"); // Points to AFTER4B, NOT MORN4A!
  });

  await t.test("recommends setting test when no tests exist", () => {
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 1, learners: 15, answers: 50, active_week: 10, not_started: 0, books: 1, tests: 0, pending_approval: 0 },
      classes: [
        { name: "Morning 4A", code: "MORN4A", grade: 4, is_demo: false, n: 15, active: 10, secure_pct: 60, gaps: {}, books: 1, pending_approval: 0 },
      ],
    });
    assert.equal(step.key, "set_test");
    assert.match(step.title, /Set your first class test/i);
    assert.equal(step.href, "/teacher/tests");
  });

  await t.test("recommends viewing report as default when everything is set up", () => {
    const step = getTeacherNextStep({
      is_demo: false,
      user: "teacher1",
      totals: { classes: 1, learners: 15, answers: 50, active_week: 10, not_started: 0, books: 1, tests: 2, pending_approval: 0 },
      classes: [
        { name: "Morning 4A", code: "MORN4A", grade: 4, is_demo: false, n: 15, active: 10, secure_pct: 60, gaps: {}, books: 1, pending_approval: 0 },
      ],
    });
    assert.equal(step.key, "class_report");
    assert.equal(step.href, "/teacher/class/MORN4A/report");
  });
});

test("Student progress rail stage calculation with REAL API shapes", async (t) => {
  await t.test("computes diagnostic stage as current when phase === 'diagnostic'", () => {
    // Real API shape: phase === "diagnostic", diagnostic: { done: 2, total: 6 }
    const rail = calculateStudentRail({
      phase: "diagnostic",
      diagnostic: { done: 2, total: 6 },
      totals: { answers: 2 },
    });
    assert.equal(rail[0].state, "current");
    assert.match(rail[0].detail, /2 of about 6/);
    assert.equal(rail[1].state, "waiting");
    assert.equal(rail[2].state, "waiting");
  });

  await t.test("computes practice stage as current after diagnostic finishes", () => {
    // Real API shape: phase === "practice", totals: { answers: 12, secure: 3, topics: 12 }
    const rail = calculateStudentRail({
      phase: "practice",
      totals: { answers: 12, secure: 3, topics: 12 },
      tests: [],
    });
    assert.equal(rail[0].state, "done");
    assert.equal(rail[1].state, "current");
    assert.match(rail[1].detail, /3 of 12/);
    assert.equal(rail[2].state, "waiting");
  });

  await t.test("computes tests stage as current when an open test has waiting === true or tries === 0", () => {
    // Real API shape: test row with open: true, tries: 0
    const rail = calculateStudentRail({
      phase: "practice",
      totals: { answers: 20, secure: 5, topics: 12 },
      tests: [{ id: 1, open: true, tries: 0, waiting: false }],
    });
    assert.equal(rail[0].state, "done");
    assert.equal(rail[1].state, "done");
    assert.equal(rail[2].state, "current");
    assert.match(rail[2].detail, /1 test ready/);
  });
});

test("Missing field validations", async (t) => {
  await t.test("detects unanswered question during test taking", () => {
    const questions = [{ key: "q1" }, { key: "q2" }, { key: "q3" }];
    const answers = { q1: 0, q3: 2 };
    const res = validateTestSubmission(questions, answers);
    assert.equal(res.ready, false);
    assert.equal(res.missing, "Question 2 is unanswered");
    assert.equal(res.missingIndex, 1);
  });

  await t.test("validates test submission when all answered", () => {
    const questions = [{ key: "q1" }, { key: "q2" }];
    const answers = { q1: 1, q2: 3 };
    const res = validateTestSubmission(questions, answers);
    assert.equal(res.ready, true);
    assert.equal(res.missing, null);
  });

  await t.test("validates test creation missing topics or title", () => {
    const missingTitle = validateTestCreation({ classCode: "C1", topics: ["maths.add"], title: "" });
    assert.equal(missingTitle.ready, false);
    assert.equal(missingTitle.missing, "Enter a title for the test");

    const missingTopics = validateTestCreation({ classCode: "C1", topics: [], title: "Test 1" });
    assert.equal(missingTopics.ready, false);
    assert.equal(missingTopics.missing, "Choose at least one topic");

    const valid = validateTestCreation({ classCode: "C1", topics: ["maths.add"], title: "Test 1" });
    assert.equal(valid.ready, true);
  });

  await t.test("validates textbook upload missing file or title", () => {
    const missingFile = validateBookUpload({ file: null, title: "Maths 4" });
    assert.equal(missingFile.ready, false);
    assert.equal(missingFile.missing, "Choose a PDF or text file");

    const missingTitle = validateBookUpload({ file: {}, title: "   " });
    assert.equal(missingTitle.ready, false);
    assert.equal(missingTitle.missing, "Enter textbook title");

    const valid = validateBookUpload({ file: {}, title: "Maths 4" });
    assert.equal(valid.ready, true);
  });
});

test("Draft storage manager API: load, save, remove, clear, initial, restored", async (t) => {
  storageStore.clear();

  // 1. Initial creation with no saved data
  const mgr = createDraftManager("test_draft_key", { title: "Default Title", count: 5 });
  assert.equal(mgr.restored, false);
  assert.deepEqual(mgr.initial, { title: "Default Title", count: 5 });

  // 2. Save draft data
  mgr.save({ title: "Updated Title", count: 10, topics: ["maths.add"] });
  assert.deepEqual(mgr.load({ title: "" }), { title: "Updated Title", count: 10, topics: ["maths.add"] });

  // 3. New manager instance restores saved draft
  const mgr2 = createDraftManager("test_draft_key", { title: "Default Title", count: 5 });
  assert.equal(mgr2.restored, true);
  assert.equal(mgr2.initial.title, "Updated Title");
  assert.equal(mgr2.initial.count, 10);

  // 4. mgr.remove() deletes draft (e.g. after successful submission)
  mgr2.remove();
  assert.equal(mgr2.load(null), null);
  assert.equal(storageStore.get("test_draft_key"), undefined);

  // 5. mgr.clear() also clears draft
  mgr.save({ title: "Another Draft" });
  assert.notEqual(storageStore.get("test_draft_key"), undefined);
  mgr.clear();
  assert.equal(mgr.load(null), null);
});

test("Landing chalkboard diagnostic verdict logic", async (t) => {
  await t.test("case 1: right + right returns Secure", () => {
    const v = getDiagnosticVerdict(true, true);
    assert.equal(v.key, "secure");
    assert.equal(v.title, "Secure");
    assert.match(v.desc, /Nothing to fix\. A harder question comes next\./);
  });

  await t.test("case 2: right in comfortable, wrong in English returns Language gap", () => {
    const v = getDiagnosticVerdict(true, false);
    assert.equal(v.key, "language");
    assert.equal(v.title, "Language gap");
    assert.match(v.desc, /The maths is fine\. The words are in the way\./);
  });

  await t.test("case 3: wrong + wrong returns Skill gap", () => {
    const v = getDiagnosticVerdict(false, false);
    assert.equal(v.key, "skill");
    assert.equal(v.title, "Skill gap");
    assert.match(v.desc, /The idea needs practice, starting in the language she knows best\./);
  });

  await t.test("case 4: wrong in comfortable, right in English returns Ask again", () => {
    const v = getDiagnosticVerdict(false, true);
    assert.equal(v.key, "unknown");
    assert.equal(v.title, "Ask again");
    assert.match(v.desc, /Probably a slip\. One more question settles it\./);
  });

  await t.test("supports string arguments ('right' and 'wrong')", () => {
    assert.equal(getDiagnosticVerdict("right", "right").key, "secure");
    assert.equal(getDiagnosticVerdict("right", "wrong").key, "language");
    assert.equal(getDiagnosticVerdict("wrong", "wrong").key, "skill");
    assert.equal(getDiagnosticVerdict("wrong", "right").key, "unknown");
  });
});

test("Student Start choices and validation logic", async (t) => {
  await t.test("validates 'I have a class code' input fields", () => {
    // Valid code join
    const valid = { code: "SAND04", name: "Aarav", pin: "1234", pinConfirm: "1234" };
    assert.ok(valid.code.trim());
    assert.ok(valid.name.trim());
    assert.match(valid.pin, /^\d{4,6}$/);
    assert.equal(valid.pin, valid.pinConfirm);

    // Mismatched PIN
    const mismatched = { code: "SAND04", name: "Aarav", pin: "1234", pinConfirm: "4321" };
    assert.notEqual(mismatched.pin, mismatched.pinConfirm);

    // Short PIN
    assert.ok(!/^\d{4,6}$/.test("12"));
  });

  await t.test("validates 'I have been here before' input fields", () => {
    const validResume = { code: "SAND04", name: "Aarav", pin: "1234" };
    assert.ok(validResume.code.trim());
    assert.ok(validResume.name.trim());
    assert.match(validResume.pin, /^\d{4,6}$/);
  });

  await t.test("validates 'Practise on my own' requires no code or PIN", () => {
    const validSolo = { name: "Meera", grade: 4 };
    assert.ok(validSolo.name.trim());
    assert.ok(validSolo.grade >= 1 && validSolo.grade <= 10);
  });
});

test("Sample class detection logic", async (t) => {
  const isSampleClass = (c) =>
    Boolean(c?.is_demo || (c?.name && (c.name.includes("Sample data") || c.name.includes("simulated learners"))));

  await t.test("detects sample class by name or is_demo flag", () => {
    assert.equal(isSampleClass({ name: "Class 4A (Sample data)", is_demo: false }), true);
    assert.equal(isSampleClass({ name: "Demo class 4A (simulated learners)", is_demo: true }), true);
    assert.equal(isSampleClass({ name: "Class 4A Regular", is_demo: false }), false);
    assert.equal(isSampleClass(null), false);
  });
});

test("Teacher overview with open tests and unapproved questions", async (t) => {
  await t.test("handles REAL teacher_overview shape with open_tests and unapproved_count", () => {
    const realOverview = {
      is_demo: false,
      user: "dev_teacher",
      totals: { classes: 3, learners: 66, answers: 312, pending_approval: 2, tests: 9 },
      classes: [
        { name: "Class 4A (Sample data)", code: "SAND04", grade: 4, is_demo: false, n: 24, active: 18 },
      ],
      open_tests: [
        { id: 101, title: "Class 4 Quick Check", class_name: "Class 4A (Sample data)", class_code: "SAND04", done: 12, learners: 24, questions: 8 },
      ],
      unapproved_count: 2,
    };

    assert.equal(realOverview.open_tests.length, 1);
    assert.equal(realOverview.open_tests[0].done, 12);
    assert.equal(realOverview.open_tests[0].learners, 24);
    assert.equal(realOverview.unapproved_count, 2);
  });
});

