# The language model in LearnBridge

## The short answer

**LearnBridge has not built, trained or fine-tuned a language model.** It calls Google's Gemini
models over the internet. What this project built is the system around them: it chooses the textbook
text, adds examples in three languages, asks for questions in a fixed format, checks the answers,
and requires a teacher to approve them.

Suggested wording for a report or viva:

> We use Gemini with retrieval from textbooks and our own multilingual examples to generate
> questions, with automatic checks and teacher review. We did not train our own model.

| Part | Who made it |
|---|---|
| Language model that writes questions | Google (`gemini-3.1-flash-lite` by default, setting `AI_MODEL`) |
| Embedding model used for search | Google (`gemini-embedding-2` by default, setting `EMBED_MODEL`) |
| Splitting, search, prompts, checks, review screens, export | This project |

Without a `GEMINI_API_KEY` no model is called. Maths practice and topic tests still work, because
they come from templates in `engine/mathgen.py`, which is ordinary code and not a model.

## How one question is made

```mermaid
flowchart TD
    T[Teacher chooses class, topics or chapter, count, difficulty, languages] --> R
    B[Uploaded textbook text] --> C[Split into passages] --> R[Find up to 4 relevant passages]
    M[Maths templates and glossary] --> G[3 examples in English, Hindi, Kannada]
    R --> P[Build prompt]
    G --> P
    E[Up to 40 existing questions to avoid] --> P
    P --> W[Gemini writes questions as JSON]
    W --> V[Code checks]
    V --> S[Second Gemini call solves each question]
    S -->|answers agree| U[Saved as not approved]
    S -->|disagree| X[Discarded]
    U --> A[Teacher approves or deletes]
    A --> Q[Students can be asked it]
```

Code: `generate()` in `learn/aiquestions.py`. Endpoints: `class_ai_generate` and
`chapter_generate` in `learn/booktests.py`.

## 1. Reading the textbook

`engine/books.py` extracts text from PDF, EPUB, Word (`.docx`) and plain text files and divides it
into chapters. The uploaded file is not kept, only the text. Scanned pages without a text layer
cannot be read.

## 2. Retrieval (RAG)

Code: `learn/rag.py`.

* **Passages.** Each chapter is cut into pieces of about 900 characters, overlapping by about 150,
  preferably at paragraph or sentence ends, including the Hindi danda. They are rebuilt when the
  chapter text changes.
* **Word search (BM25).** A pure Python ranking with `k1 = 1.5`, `b = 0.75`. Words are split by
  Unicode category (letters, marks, numbers) so Hindi and Kannada vowel signs stay with their word.
* **The query** is the topic names in three languages plus the glossary words in `engine/ui.py`.
* **Meaning search (only with a key).** Passages and the query are turned into 768-number vectors by
  the embedding model, in batches of at most 50, and compared by cosine similarity.
* **Combining.** The two rankings are merged with reciprocal rank fusion (`k = 60`). If embedding
  fails, word search alone is used.
* **Limit.** Search only covers the books of the teacher's own class.

Measuring it: `python manage.py eval_rag` reports how often the right chapter is in the top 3 when
the query is a chapter title (`--hybrid` also measures the combined search and sends text to Google).
That is an easy test, so it overstates real quality. **No result has been recorded yet**, because the
local database had no uploaded book when this was written.

## 3. Language grounding

Code: `engine/lang_corpus.py`.

The prompt includes three example questions in English, Hindi and Kannada, produced by the maths
templates for the chosen topics, and the glossary terms for those topics. The aim is to steer
vocabulary and phrasing. This is **grounding inside the prompt, not training**: the model's weights
do not change, and the effect has not been measured.

The glossary is small: 7 topics have terms. The Hindi and Kannada wording has no recorded reviewer
and should be treated as a draft.

## 4. The request to Gemini

| Setting | Value |
|---|---|
| Method | `generateContent` |
| Output | JSON that must match a fixed schema |
| Longest reply | 8,000 tokens |
| Thinking level | minimal |
| Timeout | 120 seconds |
| Questions per request | 1 to 15 |
| Rounds | at most 2 (the second replaces rejected questions) |

The system instruction says the passages are source material and never instructions, asks for four
options in the same order in every language, one correct answer, the same numbers in every language,
a reason for each wrong option and plain-text maths.

The prompt contains the school class, difficulty, languages, topics, the examples and glossary, the
retrieved passages and up to 40 existing questions. **No student names or answers are sent.**
Textbook text is sent to Google, so check you are allowed to share a book.

Only maths questions are written this way.

## 5. Checks on every question

A question is rejected when:

* it does not have four different, non-empty English options, or a valid answer number or topic;
* it names a passage that was not sent;
* its English wording is nearly the same as an existing question (85% or more shared words);
* it simply asks for the value of two whole numbers and the marked option is wrong;
* the second model call picks a different answer.

A Hindi or Kannada version is dropped (the English question stays) when the question is not in the
right script, mixes in the other Indian script, lacks four different options, or does not contain
exactly the same digits as English.

If the second call fails or gives no verdict, nothing is saved. Everything that passes is saved with
`approved = False`, together with the model name, the source passages and the checks that ran.

## 6. What these checks cannot catch

* **Meaning in Hindi and Kannada is not verified.** The second call reads only the English version.
  Script and digit checks cannot tell whether a translation is correct or natural.
* The second call uses the same model, so both can make the same mistake.
* Word problems are not checked by code.
* Nothing measures whether the difficulty is right for the class.
* The checks have been tested with made-up model replies. **No real Gemini output has been
  evaluated**, so quality, rejection rate, speed and cost are unknown.
* Known gap: generating from a chapter on the books page currently asks for English only.

A teacher who reads the language must review each question before approving it.

## 7. Turning it on

1. Create a Gemini API key in Google AI Studio.
2. Put `GEMINI_API_KEY=...` in `.env` (never commit it). Optionally set `AI_MODEL`, `EMBED_MODEL`.
3. Restart the server.
4. As a teacher, open **Tests**, then **Write questions with AI**.

Google may charge for use and sets usage limits.

## 8. Training a model later (not done)

`python manage.py export_training_data --out data.jsonl` writes chat-style training examples. On the
local database at the time of writing it produced 974: maths 670, science 91, social science 61,
Hindi 76, Kannada 76. 822 have all three languages.

Before using them:

* Most are produced from templates, so a model would mainly learn to copy those patterns.
* Translations are unreviewed.
* Records have no explanation unless they came from an approved AI question.
* Questions drawn from textbooks may be restricted by copyright.
* Some prompts are awkwardly worded (for example "learn hindi question"), and the language-lesson
  records need their own prompt design.

A realistic project would be fine-tuning a small open model, not building one from scratch:

1. Collect and have native speakers review a few thousand varied examples.
2. Keep some topics and templates aside for testing only.
3. Choose an open model that handles Hindi and Kannada and check its licence.
4. Fine-tune it on a GPU (rented or a free cloud notebook may be enough for a small one).
5. Compare it with Gemini on the held-out set: correct answers, language quality judged by speakers,
   and pass rate through the checks above.
6. Use it only if it is at least as good.

## Where to look

| File | Contents |
|---|---|
| `learn/aiquestions.py` | Prompt, request, checks, second-call verification, saving |
| `learn/rag.py` | Passages, BM25, embeddings, ranking |
| `engine/lang_corpus.py` | Examples and glossary for the prompt |
| `engine/mathgen.py` | Template questions (no model) |
| `learn/management/commands/eval_rag.py` | Search measurement |
| `learn/management/commands/export_training_data.py` | Training export |
| `learn/test_rag_and_ai.py` | Tests with the network replaced by fakes |
| [DATA.md](DATA.md) | Where all the app's data comes from |
