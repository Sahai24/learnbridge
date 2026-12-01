import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, Loading, useFetch } from "../components/bits.jsx";
import PageHead from "../components/PageHead.jsx";
import Panel from "../components/Panel.jsx";
import StepFlow from "../components/StepFlow.jsx";
import ReviewList from "../components/ReviewList.jsx";
import DraftControls from "../components/DraftControls.jsx";
import ActionBar from "../components/ActionBar.jsx";
import { createDraftManager } from "../draftStorage.js";
import { validateTestCreation } from "../missingFields.js";

const draftMgr = createDraftManager("lb_test_creation_draft");

const QUESTION_COUNTS = [5, 10, 15, 20];
const AI_COUNTS = [3, 5, 10];
const DIFFICULTIES = [
  { key: "easy", name: "Easy" },
  { key: "medium", name: "Medium" },
  { key: "hard", name: "Hard" },
];

export default function TeacherTests() {
  const navigate = useNavigate();
  const { data, error, loading, reload } = useFetch("/api/teacher/tests/");

  const [classCode, setClassCode] = useState("");
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [count, setCount] = useState(10);
  const [title, setTitle] = useState("");
  const [titleTouched, setTitleTouched] = useState(false);
  const [includeAi, setIncludeAi] = useState(false);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState(null);

  const [currentStep, setCurrentStep] = useState(1);
  const [draftRestored, setDraftRestored] = useState(false);
  const restoredDraftRef = useRef(null);
  const draftInitializedRef = useRef(false);

  // Restore draft from localStorage once
  useEffect(() => {
    const saved = draftMgr.load();
    if (saved && (saved.selectedTopics?.length || saved.title || saved.classCode)) {
      restoredDraftRef.current = saved;
    }
    draftInitializedRef.current = true;
  }, []);

  // Save draft on edit (only after draft initialization)
  useEffect(() => {
    if (!draftInitializedRef.current) return;
    if (selectedTopics.length > 0 || title.trim()) {
      draftMgr.save({ classCode, selectedTopics, count, title, includeAi });
    }
  }, [classCode, selectedTopics, count, title, includeAi]);

  const handleClearDraft = () => {
    const prev = { classCode, selectedTopics, count, title, includeAi };
    draftMgr.remove();
    setSelectedTopics([]);
    setTitle("");
    setTitleTouched(false);
    setIncludeAi(false);
    setDraftRestored(false);
    return prev;
  };

  const handleUndoClear = (prev) => {
    if (prev) {
      if (prev.classCode && classes.some((c) => c.code === prev.classCode)) {
        setClassCode(prev.classCode);
      }
      if (prev.selectedTopics) setSelectedTopics(prev.selectedTopics);
      if (prev.count) setCount(prev.count);
      if (prev.title) {
        setTitle(prev.title);
        setTitleTouched(true);
      }
      if (prev.includeAi !== undefined) setIncludeAi(prev.includeAi);
      draftMgr.save(prev);
      setDraftRestored(true);
    }
  };

  // AI generation state
  const [aiClassCode, setAiClassCode] = useState("");
  const [aiChapterId, setAiChapterId] = useState("");
  const [aiTopics, setAiTopics] = useState([]);
  const [aiCount, setAiCount] = useState(5);
  const [aiDifficulty, setAiDifficulty] = useState("medium");
  const [aiLangs, setAiLangs] = useState({ en: true, hi: true, kn: true });
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState(null);
  const [aiNote, setAiNote] = useState(null);
  const [reviewActionBusy, setReviewActionBusy] = useState({});

  useEffect(() => {
    document.title = "Tests · LearnBridge";
    if (new URLSearchParams(window.location.search).get("review") === "1" || window.location.hash === "#reviews") {
      setTimeout(() => {
        document.getElementById("reviews")?.scrollIntoView({ behavior: "smooth" });
      }, 150);
    }
  }, [data]);

  const classes = data?.classes || [];
  const tests = data?.tests || [];
  const unapproved = data?.unapproved || [];
  const isDemo = data?.is_demo;
  const aiConfigured = data?.ai_configured;

  // Reconcile draft with classes once loaded, or preselect first class
  useEffect(() => {
    if (!draftInitializedRef.current || classes.length === 0) return;

    const saved = restoredDraftRef.current;
    if (saved) {
      // Reconcile with real classes: ignore unknown class code
      const classExists = classes.some((c) => c.code === saved.classCode);
      const effectiveCode = classExists ? saved.classCode : classes[0].code;
      setClassCode(effectiveCode);
      if (!aiClassCode) setAiClassCode(classes[0].code);

      // Ignore unknown topics for this class
      const targetClass = classes.find((c) => c.code === effectiveCode) || classes[0];
      const validTopicKeys = new Set((targetClass?.topics || []).map((t) => t.key));
      const filteredTopics = Array.isArray(saved.selectedTopics)
        ? saved.selectedTopics.filter((k) => validTopicKeys.has(k))
        : [];
      setSelectedTopics(filteredTopics);

      if (saved.title) {
        setTitle(saved.title);
        setTitleTouched(true);
      }
      if (saved.count && [5, 10, 15, 20].includes(saved.count)) {
        setCount(saved.count);
      }
      if (saved.includeAi !== undefined) {
        setIncludeAi(Boolean(saved.includeAi));
      }

      setDraftRestored(true);
      restoredDraftRef.current = null;
    } else {
      if (!classCode) setClassCode(classes[0].code);
      if (!aiClassCode) setAiClassCode(classes[0].code);
    }
  }, [classes]);

  const currentClass = classes.find((c) => c.code === classCode) || classes[0];
  const classTopics = currentClass?.topics || [];

  const currentAiClass = classes.find((c) => c.code === aiClassCode) || classes[0];
  const aiClassTopics = currentAiClass?.topics || [];
  const aiClassChapters = currentAiClass?.chapters || [];

  // Reset topics and prefilled title when class changes
  const handleClassChange = (newCode) => {
    setClassCode(newCode);
    setSelectedTopics([]);
    setTitle("");
    setTitleTouched(false);
  };

  const handleAiClassChange = (newCode) => {
    setAiClassCode(newCode);
    setAiChapterId("");
    setAiTopics([]);
    setAiNote(null);
    setAiError(null);
  };

  // Toggle single topic
  const toggleTopic = (key) => {
    const next = selectedTopics.includes(key)
      ? selectedTopics.filter((k) => k !== key)
      : [...selectedTopics, key];
    setSelectedTopics(next);

    if (!titleTouched) {
      if (next.length === 0) {
        setTitle("");
      } else {
        const names = next
          .map((k) => classTopics.find((t) => t.key === k)?.name || k)
          .slice(0, 3);
        const nameStr = names.join(", ");
        setTitle(next.length > 3 ? `${nameStr} +${next.length - 3} more` : nameStr);
      }
    }
  };

  const toggleAiTopic = (key) => {
    setAiTopics((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  // Select all or deselect all
  const toggleSelectAll = () => {
    if (selectedTopics.length === classTopics.length) {
      setSelectedTopics([]);
      if (!titleTouched) setTitle("");
    } else {
      const allKeys = classTopics.map((t) => t.key);
      setSelectedTopics(allKeys);
      if (!titleTouched) {
        setTitle(currentClass ? `${currentClass.name} maths test` : "All topics test");
      }
    }
  };

  async function handleCreate(e) {
    e.preventDefault();
    if (!classCode) return;
    if (selectedTopics.length === 0) {
      setFormError("Tick at least one topic for the test.");
      return;
    }
    setBusy(true);
    setFormError(null);
    try {
      const res = await api.post(`/api/teacher/classes/${classCode}/tests/`, {
        title: title.trim() || `${currentClass?.name || "Class"} test`,
        topics: selectedTopics,
        count,
        chapters: [],
        include_ai: includeAi,
      });
      draftMgr.remove();
      setDraftRestored(false);
      setSelectedTopics([]);
      setTitle("");
      setTitleTouched(false);
      setIncludeAi(false);
      await reload();
      navigate(`/teacher/class/${classCode}/test/${res.id}`);
    } catch (err) {
      setFormError(err.message || "Failed to create test.");
    } finally {
      setBusy(false);
    }
  }

  async function handleAiGenerate(e) {
    e.preventDefault();
    if (!aiClassCode) return;
    setAiBusy(true);
    setAiError(null);
    setAiNote(null);
    try {
      const chosenLangs = Object.keys(aiLangs).filter((l) => aiLangs[l]);
      const res = await api.post(`/api/teacher/classes/${aiClassCode}/ai/generate/`, {
        topics: aiTopics,
        chapter: aiChapterId || null,
        count: aiCount,
        difficulty: aiDifficulty,
        langs: chosenLangs,
      });
      setAiNote(res.note || `Generated ${res.n} question(s).`);
      await reload();
    } catch (err) {
      setAiError(err.message || "Failed to generate AI questions.");
    } finally {
      setAiBusy(false);
    }
  }

  async function handleReviewAction(item, action) {
    const code = item.class_code || classCode;
    setReviewActionBusy((prev) => ({ ...prev, [item.key]: true }));
    try {
      await api.post(`/api/teacher/classes/${code}/questions/${item.key}/`, { action });
      await reload();
    } catch (err) {
      alert(err.message || "Action failed.");
    } finally {
      setReviewActionBusy((prev) => ({ ...prev, [item.key]: false }));
    }
  }

  const testSteps = [
    { id: 1, label: "Class and topics" },
    { id: 2, label: "Questions" },
    { id: 3, label: "Review and give" },
  ];

  const validation = validateTestCreation({ classCode, selectedTopics, title });

  const getMissingForStep = () => {
    if (currentStep === 1) {
      return selectedTopics.length === 0 ? "Select at least one topic" : null;
    }
    if (currentStep === 2) {
      return !title.trim() ? "Enter a test name" : null;
    }
    return validation.valid ? null : validation.missing;
  };

  const missingReason = getMissingForStep();

  const handleStepAction = (e) => {
    if (e && e.preventDefault) e.preventDefault();
    if (currentStep === 1) {
      if (selectedTopics.length === 0) return;
      setCurrentStep(2);
    } else if (currentStep === 2) {
      if (!title.trim()) return;
      setCurrentStep(3);
    } else if (currentStep === 3) {
      handleCreate(e);
    }
  };

  const handleBlocked = () => {
    if (currentStep === 1) {
      document.getElementById("topics-label")?.scrollIntoView({ behavior: "smooth" });
    } else if (currentStep === 2) {
      document.getElementById("test-title")?.focus();
    } else if (currentStep === 3) {
      if (selectedTopics.length === 0) setCurrentStep(1);
      else if (!title.trim()) setCurrentStep(2);
    }
  };

  return (
    <main id="main" className="page">
      <PageHead
        kicker="Assessments"
        title="Tests"
        lede="Create topic-based tests for your classes. Questions are created fresh for every student."
      />

      {loading && !data && <Loading />}
      {error && <ErrorNote error={error} onRetry={reload} />}

      {data && (
        <>
          {/* Create test section */}
          <Panel kicker="New test" title="Set a new test" id="create-test">
            {classes.length === 0 ? (
              <div>
                <p className="muted">You need to create a class before setting tests.</p>
                <Link to="/teacher" className="btn small">Create a class</Link>
              </div>
            ) : isDemo ? (
              <p className="notice">
                Creating tests is disabled on the demo account because it is shared and read-only.
                Create your own teacher account to set tests.
              </p>
            ) : (
              <div style={{ marginTop: "16px" }}>
                <DraftControls
                  restored={draftRestored}
                  onStartBlank={handleClearDraft}
                  onClear={handleClearDraft}
                  onUndo={handleUndoClear}
                  canClear={selectedTopics.length > 0 || Boolean(title.trim())}
                />

                <StepFlow
                  steps={testSteps}
                  activeStep={currentStep}
                  onStepClick={(stepId) => setCurrentStep(stepId)}
                />

                <form onSubmit={handleStepAction} className="selfstudy">
                  {currentStep === 1 && (
                    <div className="step-content">
                      {classes.length > 1 ? (
                        <div className="field-row">
                          <label className="field-label" htmlFor="tc-class">Class</label>
                          <select
                            id="tc-class"
                            value={classCode}
                            onChange={(e) => handleClassChange(e.target.value)}
                          >
                            {classes.map((c) => (
                              <option key={c.code} value={c.code}>
                                {c.name} (Class {c.grade})
                              </option>
                            ))}
                          </select>
                        </div>
                      ) : (
                        <div className="field-row">
                          <span className="field-label">Class</span>
                          <b>{classes[0]?.name} (Class {classes[0]?.grade})</b>
                        </div>
                      )}

                      <div className="field-row">
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                          <span className="field-label" id="topics-label">
                            Topics ({selectedTopics.length} of {classTopics.length} selected)
                          </span>
                          <button
                            type="button"
                            className="linklike small"
                            onClick={toggleSelectAll}
                          >
                            {selectedTopics.length === classTopics.length ? "Deselect all" : "Select all"}
                          </button>
                        </div>
                        <div className="choices" role="group" aria-labelledby="topics-label">
                          {classTopics.map((t) => {
                            const on = selectedTopics.includes(t.key);
                            return (
                              <button
                                key={t.key}
                                type="button"
                                className={on ? "on" : ""}
                                aria-pressed={on}
                                onClick={() => toggleTopic(t.key)}
                              >
                                {t.name}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    </div>
                  )}

                  {currentStep === 2 && (
                    <div className="step-content">
                      <div className="field-row">
                        <span className="field-label" id="count-label">Number of questions</span>
                        <div className="choices" role="group" aria-labelledby="count-label">
                          {QUESTION_COUNTS.map((c) => (
                            <button
                              key={c}
                              type="button"
                              className={count === c ? "on" : ""}
                              aria-pressed={count === c}
                              onClick={() => setCount(c)}
                            >
                              {c}
                            </button>
                          ))}
                        </div>
                      </div>

                      <div className="field-row">
                        <label className="field-label" htmlFor="test-title">Test name</label>
                        <input
                          id="test-title"
                          value={title}
                          onChange={(e) => {
                            setTitle(e.target.value);
                            setTitleTouched(true);
                          }}
                          placeholder="e.g. Unit 1 Maths Test"
                          maxLength={120}
                          required
                        />
                      </div>

                      {currentClass?.ai_approved_count > 0 && (
                        <div className="field-row">
                          <label className="check">
                            <input
                              type="checkbox"
                              checked={includeAi}
                              onChange={(e) => setIncludeAi(e.target.checked)}
                            />
                            Include approved AI questions ({currentClass.ai_approved_count} available for this class)
                          </label>
                        </div>
                      )}
                    </div>
                  )}

                  {currentStep === 3 && (
                    <div className="step-content">
                      <ReviewList
                        items={[
                          {
                            label: "Class",
                            value: `${currentClass?.name || classCode} (Class ${currentClass?.grade})`,
                            onEdit: () => setCurrentStep(1),
                            editLabel: "Change class",
                          },
                          {
                            label: "Topics",
                            value: selectedTopics.length > 0
                              ? selectedTopics.map((k) => classTopics.find((t) => t.key === k)?.name || k).join(", ")
                              : "None selected",
                            onEdit: () => setCurrentStep(1),
                            editLabel: "Change topics",
                          },
                          {
                            label: "Number of questions",
                            value: `${count} questions`,
                            onEdit: () => setCurrentStep(2),
                            editLabel: "Change count",
                          },
                          {
                            label: "Test name",
                            value: title || "Untitled test",
                            onEdit: () => setCurrentStep(2),
                            editLabel: "Change test name",
                          },
                          ...(currentClass?.ai_approved_count > 0
                            ? [
                                {
                                  label: "AI questions",
                                  value: includeAi ? "Included" : "Standard questions only",
                                  onEdit: () => setCurrentStep(2),
                                  editLabel: "Change AI setting",
                                },
                              ]
                            : []),
                        ]}
                      />
                    </div>
                  )}

                  {formError && <p className="error" role="alert">{formError}</p>}
                </form>

                <ActionBar
                  progressText={`Step ${currentStep} of 3`}
                  progressValue={(currentStep / 3) * 100}
                  actionLabel={
                    currentStep === 1
                      ? "Next: Questions"
                      : currentStep === 2
                      ? "Next: Review and give"
                      : busy
                      ? "Giving test..."
                      : "Give this test"
                  }
                  onAction={handleStepAction}
                  missing={missingReason}
                  onBlocked={handleBlocked}
                  secondaryActions={
                    currentStep > 1 ? (
                      <button
                        type="button"
                        className="btn quiet small"
                        onClick={() => setCurrentStep((s) => s - 1)}
                      >
                        ← Back
                      </button>
                    ) : null
                  }
                />
              </div>
            )}
          </Panel>

          {/* Write questions with AI section */}
          <Panel kicker="Artificial Intelligence" title="Write questions with AI" id="ai-write">
            <p className="muted">
              Generate new questions grounded in your textbook or syllabus topics with Gemini. Questions are checked and saved unapproved for your review.
            </p>

            {!aiConfigured ? (
              <div className="notice" style={{ marginTop: "12px" }}>
                <b>AI question generation is off</b>
                <p style={{ margin: "6px 0 0" }}>
                  To enable AI question generation, obtain a Google Gemini API key and set <code>GEMINI_API_KEY=your_key</code> in your <code>.env</code> file (or environment variables) and restart the server.
                </p>
              </div>
            ) : isDemo ? (
              <p className="notice" style={{ marginTop: "12px" }}>
                Writing questions with AI is disabled on the demo account because it is read-only.
              </p>
            ) : (
              <form onSubmit={handleAiGenerate} className="selfstudy" style={{ marginTop: "16px" }}>
                {classes.length > 1 && (
                  <div className="field-row">
                    <label className="field-label" htmlFor="ai-class">Class</label>
                    <select
                      id="ai-class"
                      value={aiClassCode}
                      onChange={(e) => handleAiClassChange(e.target.value)}
                    >
                      {classes.map((c) => (
                        <option key={c.code} value={c.code}>
                          {c.name} (Class {c.grade})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {aiClassChapters.length > 0 && (
                  <div className="field-row">
                    <label className="field-label" htmlFor="ai-chapter">Textbook chapter (optional)</label>
                    <select
                      id="ai-chapter"
                      value={aiChapterId}
                      onChange={(e) => setAiChapterId(e.target.value)}
                    >
                      <option value="">No specific chapter (use curriculum topics &amp; passages)</option>
                      {aiClassChapters.map((ch) => (
                        <option key={ch.id} value={ch.id}>
                          {ch.title}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div className="field-row">
                  <span className="field-label" id="ai-topics-label">Topics to cover (optional)</span>
                  <div className="choices" role="group" aria-labelledby="ai-topics-label">
                    {aiClassTopics.map((t) => {
                      const on = aiTopics.includes(t.key);
                      return (
                        <button
                          key={t.key}
                          type="button"
                          className={on ? "on" : ""}
                          aria-pressed={on}
                          onClick={() => toggleAiTopic(t.key)}
                        >
                          {t.name}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="field-row">
                  <span className="field-label" id="ai-diff-label">Difficulty</span>
                  <div className="choices" role="group" aria-labelledby="ai-diff-label">
                    {DIFFICULTIES.map((d) => (
                      <button
                        key={d.key}
                        type="button"
                        className={aiDifficulty === d.key ? "on" : ""}
                        aria-pressed={aiDifficulty === d.key}
                        onClick={() => setAiDifficulty(d.key)}
                      >
                        {d.name}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="field-row">
                  <span className="field-label" id="ai-count-label">Question count</span>
                  <div className="choices" role="group" aria-labelledby="ai-count-label">
                    {AI_COUNTS.map((c) => (
                      <button
                        key={c}
                        type="button"
                        className={aiCount === c ? "on" : ""}
                        aria-pressed={aiCount === c}
                        onClick={() => setAiCount(c)}
                      >
                        {c}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="field-row">
                  <span className="field-label">Languages</span>
                  <div style={{ display: "flex", gap: "16px", flexWrap: "wrap", alignItems: "center" }}>
                    <label className="check">
                      <input type="checkbox" checked disabled />
                      English (always)
                    </label>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={aiLangs.hi}
                        onChange={(e) => setAiLangs((prev) => ({ ...prev, hi: e.target.checked }))}
                      />
                      Hindi (Devanagari)
                    </label>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={aiLangs.kn}
                        onChange={(e) => setAiLangs((prev) => ({ ...prev, kn: e.target.checked }))}
                      />
                      Kannada
                    </label>
                  </div>
                </div>

                {aiError && <p className="error" role="alert">{aiError}</p>}
                {aiNote && <p className="notice" role="status">{aiNote}</p>}

                <div className="action-row" style={{ marginTop: "14px" }}>
                  <button type="submit" className="btn" disabled={aiBusy}>
                    {aiBusy ? "Writing questions..." : "Write questions with AI"}
                  </button>
                </div>
              </form>
            )}

            {/* Review list of unapproved questions */}
            {unapproved.length > 0 && (
              <div id="reviews" style={{ marginTop: "24px" }}>
                <h3>Questions waiting for review ({unapproved.length})</h3>
                <p className="muted small">
                  Read and check each question before approving it for your students.
                </p>
                <div style={{ display: "flex", flexDirection: "column", gap: "16px", marginTop: "12px" }}>
                  {unapproved.map((item) => {
                    const isBusy = reviewActionBusy[item.key];
                    const langsPresent = Object.keys(item.text || {});
                    return (
                      <div
                        key={item.key}
                        style={{
                          border: "1px solid var(--border, #ccc)",
                          borderRadius: "8px",
                          padding: "16px",
                          background: "var(--card-bg, #fff)",
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "8px" }}>
                          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                            <span className="badge small">{item.topic}</span>
                            {item.source_note && <span className="badge small">{item.source_note}</span>}
                            {item.chapter_title && <span className="muted small">Chapter: {item.chapter_title}</span>}
                            {item.class_name && <span className="muted small">({item.class_name})</span>}
                          </div>
                          <div style={{ display: "flex", gap: "8px" }}>
                            <button
                              type="button"
                              className="btn small"
                              disabled={isBusy}
                              onClick={() => handleReviewAction(item, "approve")}
                            >
                              Approve
                            </button>
                            <button
                              type="button"
                              className="btn quiet small"
                              disabled={isBusy}
                              onClick={() => handleReviewAction(item, "delete")}
                            >
                              Delete
                            </button>
                          </div>
                        </div>

                        {/* Languages side by side */}
                        <div
                          style={{
                            display: "grid",
                            gridTemplateColumns: `repeat(${Math.max(1, langsPresent.length)}, 1fr)`,
                            gap: "12px",
                            marginTop: "12px",
                          }}
                        >
                          {langsPresent.map((lang) => {
                            const label = lang === "en" ? "English" : lang === "hi" ? "Hindi" : "Kannada";
                            const qText = item.text[lang];
                            const opts = item.options[lang] || [];
                            return (
                              <div
                                key={lang}
                                style={{
                                  background: "var(--box-bg, #f8f9fa)",
                                  padding: "10px",
                                  borderRadius: "6px",
                                }}
                              >
                                <b>{label}</b>
                                <p style={{ margin: "6px 0 10px" }}>{qText}</p>
                                <ol style={{ margin: 0, paddingLeft: "20px" }}>
                                  {opts.map((opt, oIdx) => (
                                    <li
                                      key={oIdx}
                                      style={{
                                        fontWeight: oIdx === item.answer ? "bold" : "normal",
                                        color: oIdx === item.answer ? "var(--green-7, #2b8a3e)" : "inherit",
                                      }}
                                    >
                                      {opt} {oIdx === item.answer && "✓ (Correct)"}
                                    </li>
                                  ))}
                                </ol>
                              </div>
                            );
                          })}
                        </div>

                        {item.explanation && (
                          <p className="muted small" style={{ marginTop: "10px", marginBottom: "4px" }}>
                            <b>Explanation:</b> {item.explanation}
                          </p>
                        )}

                        {item.passage_text && item.passage_text.length > 0 && (
                          <div style={{ marginTop: "8px", background: "var(--sand, #fff9db)", padding: "8px 12px", borderRadius: "4px" }}>
                            <b className="small">Source textbook passage{item.passage_text.length > 1 ? "s" : ""}:</b>
                            {item.passage_text.map((p, pIdx) => (
                              <p key={pIdx} className="muted small" style={{ margin: "4px 0 0", fontStyle: "italic", whiteSpace: "pre-wrap" }}>
                                {p}
                              </p>
                            ))}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </Panel>

          {/* Existing tests list across all classes */}
          <Panel kicker="All classes" title="All tests" id="existing-tests">
            {tests.length === 0 ? (
              <p className="muted">No tests have been set yet.</p>
            ) : (
              <ul className="rows">
                {tests.map((t) => (
                  <li key={t.id}>
                    <div>
                      <b className="skillname">
                        <Link to={`/teacher/class/${t.class_code}/test/${t.id}`}>{t.title}</Link>
                      </b>
                      <p className="muted small">
                        {t.class_name} (Class {t.grade}) · {t.questions} questions ·{" "}
                        {t.done} of {t.learners} completed · set {t.created}
                        {t.open ? "" : " · closed"}
                      </p>
                    </div>
                    <Link
                      className="btn quiet small"
                      to={`/teacher/class/${t.class_code}/test/${t.id}`}
                    >
                      Results
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </>
      )}
    </main>
  );
}
