// Pure logic for computing missing fields and actionable validation messages.

export function validateTestSubmission(questions = [], answers = {}) {
  if (!questions || questions.length === 0) {
    return { ready: false, missing: "No questions loaded", missingIndex: -1 };
  }

  for (let i = 0; i < questions.length; i++) {
    const q = questions[i];
    if (answers[q.key] === undefined || answers[q.key] === null) {
      return {
        ready: false,
        missing: `Question ${i + 1} is unanswered`,
        missingIndex: i,
      };
    }
  }

  return { ready: true, missing: null, missingIndex: -1 };
}

export function validateTestCreation(form = {}) {
  if (!form.classCode) {
    return { ready: false, missing: "Choose a classroom", field: "classCode" };
  }

  if (!form.topics || form.topics.length === 0) {
    return { ready: false, missing: "Choose at least one topic", field: "topics" };
  }

  if (!form.title || !form.title.trim()) {
    return { ready: false, missing: "Enter a title for the test", field: "title" };
  }

  return { ready: true, missing: null, field: null };
}

export function validateBookUpload(form = {}) {
  if (!form.file) {
    return { ready: false, missing: "Choose a PDF or text file", field: "file" };
  }

  if (!form.title || !form.title.trim()) {
    return { ready: false, missing: "Enter textbook title", field: "title" };
  }

  return { ready: true, missing: null, field: null };
}
