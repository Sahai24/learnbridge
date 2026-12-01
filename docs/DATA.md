# Data Provenance and Generation in LearnBridge

This document describes how data is created, retrieved, processed, and stored across LearnBridge, traced directly to the codebase.

---

## 1. Fixed Question Bank & Word Tables

### Sources & Review Status
- **Author / Reviewer**: Unknown. Where the project does not record who wrote or reviewed a given item or translation, the source is designated as **unknown**.
- **Translations**: Hindi and Kannada translations are **unreviewed drafts** and must be checked by native speakers prior to production educational use.
- **Implementation**: [`engine/content.py`](../engine/content.py), [`engine/data_words.py`](../engine/data_words.py), [`learn/management/commands/seed_items.py`](../learn/management/commands/seed_items.py).

### Exact Counts (Computed from Code)
From `engine.content.all_items()`:
- **Total Fixed Items**: 1,050 (1050) questions

| Subject | Total Items | English Text | Hindi Text | Kannada Text | Notes |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Maths** | 670 | 670 | 670 | 670 | Trilingual curriculum questions (Classes 1–10) |
| **Science** | 91 | 91 | 91 | 91 | Trilingual science facts and concepts (Classes 1–10) |
| **Social** | 61 | 61 | 61 | 61 | Trilingual history, geography, civics (Classes 1–10) |
| **English** | 76 | 0 | 76 | 76 | Question prompt in Hindi/Kannada; options in English (Classes 1–10) |
| **Hindi** | 76 | 76 | 0 | 76 | Question prompt in English/Kannada; options in Hindi (Classes 1–10) |
| **Kannada** | 76 | 76 | 76 | 0 | Question prompt in English/Hindi; options in Kannada (Classes 1–10) |

*(Note: In language lessons, the question prompt is presented in the student's known languages rather than the target language being taught, so the prompt text for the target language is empty.)*

### Word and Concept Tables (`engine/data_words.py`)
- `VOCAB`: 38 vocabulary tuples `(en, hi, kn, grade_level)`.
- `W`: 96 bilingual and trilingual dictionary definitions mapping keys to `(en, hi, kn)`.
- Category fact lists:
  - `ANIMALS` (11), `BIRDS` (8), `BODY_FACTS` (10), `CIVICS_FACTS` (7), `ELEMENTS` (8), `ENERGY_FACTS` (8), `FESTIVAL_FACTS` (8), `FRUITS` (8), `GASES` (4), `HISTORY_FACTS` (12), `LIQUIDS` (5), `PLANT_FACTS` (8), `SOLIDS` (6), `SPACE_FACTS` (7), `STATES` (13), `SYMBOL_FACTS` (8), `VEGETABLES` (8).

---

## 2. Dynamically Generated Maths

- **Implementation**: [`engine/mathgen.py`](../engine/mathgen.py).
- **Coverage**: Exactly 12 curriculum topics:
  - `maths.place` (Classes 1–5): place value, digits in places, expanded form
  - `maths.add` (Classes 1–6): basic addition, library word problems, missing addends
  - `maths.sub` (Classes 1–6): basic subtraction, bus passenger word problems, difference comparisons
  - `maths.mul` (Classes 2–7): basic multiplication, rows of chairs word problems
  - `maths.div` (Classes 3–7): basic division, packaging pencils into boxes
  - `maths.frac` (Classes 3–8): fraction of a set of items, remaining items
  - `maths.money` (Classes 1–6): calculating change, buying multiple items
  - `maths.measure` (Classes 2–7): km to m, kg to g, cm to m conversions
  - `maths.time` (Classes 2–5): clock hours, converting hours and minutes to minutes
  - `maths.geometry` (Classes 3–9): perimeter of rectangle/square (Classes 3–5), area of rectangle/square (Classes 6–9)
  - `maths.percent` (Classes 6–10): percentage of a quantity, discount prices, percentage of marks
  - `maths.algebra` (Classes 6–10): one-step linear equations (Classes 6–7), two-step linear equations (Classes 8–10)
- **Difficulty Scale**:
  - Calibrated across 10 discrete difficulty levels (`idx` 0 to 9, `C.N_LEVELS = 10`).
  - Item difficulty parameter $b$: `item_b(idx) = B_MIN + idx * B_STEP` where `B_MIN = -1.2` and `B_STEP = 0.27` (yielding $b \in [-1.20, 1.23]$).
  - Grade scaling: `GRADE_SHIFT = 0.3` adjusts effective difficulty when learners study topics outside their base class.
- **Wrong Choices and Misconception Tags**:
  - Distractors are generated based on common procedural mistakes and misconceptions (e.g. `"area_for_perimeter"`, `"half_perimeter"`, `"conversion"`, `"same_operation"`, `"forgot_step"`, `"decimal_place"`, `"percent_as_amount"`, `"calc"`).
  - Diagnostic mistake tags correspond to advice generation rules in [`engine/advice.py`](../engine/advice.py) to provide feedback on learner diagnostic reports.

---

## 3. Glossary & UI Strings

- **Implementation**: [`engine/ui.py`](../engine/ui.py).
- **Interface Strings (`UI`)**: Exactly 8 core user interface labels (`check`, `correct`, `wrong`, `answer_is`, `next`, `listen`, `words`, `help`) localized into English, Hindi, and Kannada.
- **Curriculum Glossary (`GLOSSARY`)**: Exactly 7 topic keys containing 22 mathematical concept triples `(en, hi, kn)`:
  - `maths.add`: 3 terms (`add`, `more`, `now`)
  - `maths.sub`: 3 terms (`give away`, `left`, `take away`)
  - `maths.mul`: 3 terms (`each`, `in all`, `multiply`)
  - `maths.place`: 3 terms (`digit`, `place value`, `value`)
  - `maths.div`: 3 terms (`shared equally`, `each`, `divide`)
  - `maths.money`: 3 terms (`costs`, `together`, `rupees`)
  - `maths.geometry`: 4 terms (`length`, `width`, `area`, `perimeter`)

---

## 4. Simulated Learners & Demo Data

- **Implementation**: [`engine/simulator.py`](../engine/simulator.py), [`learn/management/commands/seed_demo.py`](../learn/management/commands/seed_demo.py).
- **Demo Classes**:
  - `DEMO01`: Class 4A (Class 4) with 16 simulated students.
  - `DEMO07`: Class 7B (Class 7) with 8 simulated students.
- **Sandbox Classes (`--sandbox`)**:
  - Creates a writable school under `dev_teacher`:
    - `SAND04`: Class 4A (Class 4, 24 learners, textbook uploaded + sample questions).
    - `SAND06`: Class 6B (Class 6, 22 learners).
    - `SAND07`: Class 7A (Class 7, 20 learners).
  - Activity spread across the last six weeks (school and evening hours, weekdays mostly).
  - Each class contains two finished tests and one open test; a few teacher overrides and self-tests.
  - Every sample class is visibly marked with a **Sample data** badge.
- **Command Options**:
  - `--sandbox`: Builds writable sample classes for `dev_teacher` (requires `DEBUG=1` and an unusable password).
  - `--reset`: Safely clears only classes generated by `seed_demo`.
  - `--small`: Creates 4–5 students per class for rapid automated unit testing.
- **Seeding Seed**:
  - `seed_demo.py` uses `random.Random(2026 + grade)` to ensure deterministic generation (`2030` for Class 4, `2032` for Class 6, `2033` for Class 7).
- **Statistical Model (`engine/simulator.py`)**:
  - Skill mastery: `theta = {s: rng.gauss(0.2, 1.0) for s in C.SKILLS}` (Gaussian distribution with mean 0.2 and standard deviation 1.0).
  - Language factor: sampled separately per language:
    - Strongest language: $\lambda = 0.0$
    - Other languages: 25% chance of clearly weaker language ($\lambda \sim -\text{Uniform}(0.8, 2.0)$); 75% chance of near-strong language ($\lambda \sim -\text{Uniform}(0.0, 0.4)$).
  - Probability of answering correctly:
    $$P(\text{correct}) = \text{GUESS} + (1 - \text{GUESS} - \text{SLIP}) \times \frac{1}{1 + e^{-(\theta_s + \lambda_l - b)}}$$
    where $\text{GUESS} = 0.15$, $\text{SLIP} = 0.08$, and $b$ is the calibrated item difficulty. When language support is active, $\lambda$ receives a `SUPPORT_BOOST = 0.6` (capped at $0.0$).

---

## 5. Uploaded Textbooks (RAG)

- **Implementation**: [`engine/books.py`](../engine/books.py), [`learn/rag.py`](../learn/rag.py), [`learn/models.py`](../learn/models.py).
- **Text Extraction**:
  - Supports PDF (`.pdf` via `pypdf`), EPUB (`.epub` via zipfile HTML parsing), Word (`.docx` via zipfile XML parsing), and plain text / Markdown (`.txt`, `.md`).
  - Scanned books without OCR containing only page images have no extractable text and are not supported.
  - Extracted text is split into chapters and stored in `Chapter.text`. The original binary file is discarded.
- **Chunking**:
  - `rag.chunk_text` segments chapter text into ~900-character passages with ~150-character overlap at paragraph, sentence, and danda (`।`, `॥`) boundaries.
- **Rebuilding & Stale Vectors**:
  - When `Chapter.text` changes, `rag.ensure_chunks` compares existing chunk texts against freshly chunked text and rebuilds immediately, discarding outdated embeddings.
- **What Goes to Google and When**:
  - Text is sent to Google **only** if `GEMINI_API_KEY` is configured in the environment.
  - Chunks are sent to the Google Gemini `batchEmbedContents` endpoint using `EMBED_MODEL` (default: `gemini-embedding-2`) in batches $\le 50$.
  - This occurs during AI question generation or during evaluation with `python manage.py eval_rag --hybrid`.
  - When `GEMINI_API_KEY` is empty, no network requests are made, and retrieval falls back completely to pure-Python BM25.

---

## 6. AI Question Generation & Verification

- **Implementation**: [`learn/aiquestions.py`](../learn/aiquestions.py), [`engine/lang_corpus.py`](../engine/lang_corpus.py).
- **Prompt Inputs**:
  - Target curriculum topic, class grade level, and difficulty.
  - Retrieved textbook passages enclosed in `<passages>` tags (explicitly marked as reference data, not execution instructions).
  - Parallel language grounding triples and curriculum glossary mappings.
  - List of recent existing questions to avoid duplication.
- **Validation Pipeline (in Pure Python)**:
  - English: Exactly 4 distinct non-empty options; near-duplicate word set filtering; binary arithmetic correctness check (applied only to questions simply asking for the value of two whole non-negative numbers).
  - Multilingual: Question text must contain the target script (Devanagari for Hindi, Kannada script for Kannada) without cross-script leakage; digit multisets must match English exactly (converting Indic numerals `०-९` and `೦-೯`).
  - Passage Grounding: With no passages sent, `passage_ids` must be empty; otherwise IDs must match retrieved passages. Full passage text is retained for teacher review.
  - Degradation: If Hindi or Kannada translations fail validation, they are safely dropped while retaining valid English items.
- **Dual-Model Verification (Fail-Closed)**:
  - A second Gemini model call solves each generated question independently without seeing the proposed answer index.
  - If the verifier disagrees with the candidate question's answer, the question is discarded.
  - If the verification call encounters an error, timeout, or missing verdict, generation fails closed: **no questions are saved**, and the teacher is notified.
- **Teacher Approval Requirement**:
  - Every AI question is saved with `approved = False`.
  - Students cannot access or receive an AI-written question until a teacher manually inspects and approves it in the review interface.

---

## 7. Training Data Export

- **Implementation**: [`learn/management/commands/export_training_data.py`](../learn/management/commands/export_training_data.py).
- **Execution**: `python manage.py export_training_data --out <filename.jsonl>`.
- **Format**: JSONL format for fine-tuning (`messages` array with system instruction, user prompt, and model completion).
- **Included**:
  - Fixed curriculum items from `engine/content.py` that have English text and Hindi or Kannada translations (skips items without English prompt text, such as English language lessons).
  - Teacher-approved AI questions (`Item.objects.filter(source=Item.BOOK, approved=True)`).
- **Excluded**:
  - All learner responses, test attempts, scores, and state data.
  - Teacher accounts, usernames, classrooms, and comments.
- **Copyright & License Notice**:
  - Questions derived from textbook excerpts may inherit copyright constraints from the underlying textbook publishers. Exporters must ensure compliance with applicable licensing agreements before distributing or training on textbook-derived questions.

---

## 8. Model Training Disclosure

> [!IMPORTANT]
> **No model is trained or fine-tuned** by this application, server, or repository. The platform uses pre-trained Google Gemini models exclusively for zero-shot and few-shot generation and verification via external API calls.
