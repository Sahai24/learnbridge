# LearnBridge Architecture

LearnBridge is a multilingual diagnostic and adaptive practice web application for primary and secondary education (Classes 1 to 10) in Indian schools, supporting English, Hindi, and Kannada.

---

## 1. System Architecture

The application is structured into four main layers: the React single-page frontend, the Django web and API application, the Python diagnostic engine, and the relational database, with external service integrations.

```mermaid
flowchart TD
    subgraph Client["Client Tier (Browser)"]
        UI["React SPA (Vite, Open Props)"]
        TTSClient["Web Speech API (Client Synthesis)"]
        DraftStorage["localStorage (Test Drafts)"]
    end

    subgraph Server["Application Server Tier"]
        WN["WhiteNoise (Static Assets & Manifest)"]
        HC["HealthCheckMiddleware (/api/health/)"]
        Auth["Session & CSRF Management"]
        RL["Rate Limiter (learn/ratelimit.py)"]
        APIs["Django REST-style Views (learn/views.py, dashboards.py)"]
        RAG["RAG & AI Pipeline (learn/rag.py, aiquestions.py)"]
    end

    subgraph Engine["Engine Tier (engine/)"]
        Recommender["Recommender (engine/recommender.py)"]
        Classifier["Gap Classifier (engine/classifier.py)"]
        State["Learner State (engine/model.py)"]
        MathGen["Procedural Math Generator (engine/mathgen.py)"]
        BookParser["E-Book Parser (engine/books.py using pypdf)"]
    end

    subgraph DB["Persistence Tier"]
        Database[("SQLite (Dev) / PostgreSQL (Prod)")]
    end

    subgraph External["External Services"]
        GoogleFonts["Google Fonts (Anek Latin, Devanagari, Kannada)"]
        GoogleTTS["Google TTS Proxy (Fallback Speech)"]
        GeminiAPI["Google Gemini API (Optional RAG & Question Gen)"]
    end

    UI --> WN
    UI --> HC
    UI --> Auth
    Auth --> RL
    RL --> Database
    Auth --> APIs
    APIs --> Engine
    APIs --> Database
    APIs --> RAG
    RAG --> GeminiAPI
    APIs --> GoogleTTS
    UI --> GoogleFonts
    UI --> TTSClient
    UI --> DraftStorage
```

### Component Roles

1. **Frontend (SPA)**:
   - Built with React and Vite, using Open Props and custom CSS variables for high-contrast, accessible layouts.
   - Handles client-side voice synthesis via the standard Web Speech API, with an automatic fallback to the server-side online TTS proxy when regional voices (such as Kannada or Hindi) are not installed on the user device.
   - Uses browser `localStorage` to cache in-progress answers during assigned or self-directed tests to prevent progress loss upon accidental page reload.

2. **Backend (Django)**:
   - **`HealthCheckMiddleware`**: Positioned at the very top of the middleware stack to respond to Docker and cloud health probes (`/api/health/`) without failing host validation when internal IPs are omitted from `ALLOWED_HOSTS`.
   - **WhiteNoise**: Serves static assets directly with security headers and explicit MIME typing (`application/manifest+json` for `.webmanifest`).
   - **Authentication & Sessions**: Manages session cookies (`sessionid`) and CSRF protection (`csrftoken`). Rotates session keys (`cycle_key()`) upon student PIN authentication and on sign-out, removing only the student from the session so any concurrent teacher login is preserved.
   - **Database-Backed Rate Limiting**: Protects teacher logins, student PIN entries, and class code attempts using SHA-256 hashed keys and atomic database transactions.

3. **Engine (`engine/`)**:
   - Implements a two-factor logistic learner model ($P(\text{correct}) = \sigma(\theta_{\text{skill}} + \lambda_{\text{language}} - b_{\text{item}})$) with Elo-style gradient updates on error $e = y - P$ after each answer (`engine/model.py`), anchoring the strongest language at $\lambda = 0$ for identifiability.
   - Diagnoses whether errors originate from language comprehension barriers or conceptual skill deficits (`engine/classifier.py`).
   - Generates procedural maths questions across 12 core domains (`engine/mathgen.py`).
   - Parses uploaded textbook PDFs using `pypdf` (`engine/books.py`).

4. **Retrieval-Augmented Generation (RAG)**:
   - Splits textbook chapters into overlapping semantic chunks (`learn/rag.py`).
   - Implements BM25 text ranking and optional vector retrieval using Gemini embeddings.
   - Prompts Gemini for candidate practice questions, running every output through a strict, fail-closed verification pipeline before presenting them for teacher review.

---

## 2. Data Model

The database stores user accounts, classroom rosters, student learning trajectories, textbook materials, and security audit records. Every model uses Django's default auto-increment integer `id` primary key.

```mermaid
erDiagram
    AUTH_USER ||--o{ CLASSROOM : "teachers"
    CLASSROOM ||--o{ LEARNER : "enrolled students"
    CLASSROOM ||--o{ BOOK : "textbooks"
    CLASSROOM ||--o{ TEST : "assigned tests"
    CLASSROOM ||--o{ ITEM : "class-specific items"
    CLASSROOM ||--o{ TEACHER_FEEDBACK : "feedback"

    BOOK ||--o{ CHAPTER : "chapters"
    CHAPTER ||--o{ BOOK_CHUNK : "chunks (RAG)"
    CHAPTER ||--o{ ITEM : "book questions"

    LEARNER ||--o{ RESPONSE : "answers"
    LEARNER ||--o{ OVERRIDE : "teacher overrides"
    LEARNER ||--o{ TEST : "self-tests"
    LEARNER ||--o{ ATTEMPT : "test attempts"

    TEST ||--o{ ATTEMPT : "attempts"
    ATTEMPT ||--o{ RESPONSE : "responses"
    ITEM ||--o{ RESPONSE : "recorded answers"

    AUTH_USER {
        int id PK
        string username UK
        string email
        string password
        boolean is_superuser
        boolean is_staff
        boolean is_active
    }

    CLASSROOM {
        int id PK
        string name
        string code UK
        int grade
        int teacher_id FK
        boolean is_demo
        datetime created
    }

    LEARNER {
        int id PK
        string name
        int classroom_id FK "nullable"
        int grade
        string subject
        string pin_hash "nullable"
        datetime created
        json state "Two-factor skill & language mastery"
        json labels "Identified gap labels"
        json tracks "Subject diagnostic progress"
        json pending "Current active question, nullable"
        json mode "Self-study config, nullable"
    }

    ITEM {
        int id PK
        string key UK
        string subject
        string topic
        int grade_min
        int grade_max
        float difficulty
        text text_en
        text text_hi
        text text_kn
        json options
        int answer
        string source "bank, generated, or book"
        json meta
        int chapter_id FK "nullable"
        int classroom_id FK "nullable"
        boolean approved
    }

    RESPONSE {
        int id PK
        int learner_id FK
        int item_id FK
        string lang
        int chosen "nullable"
        boolean correct
        boolean switched
        boolean support
        string phase "diagnostic, practice, self, or test"
        datetime created
        int attempt_id FK "nullable"
    }

    OVERRIDE {
        int id PK
        int learner_id FK
        string skill
        string kind "skill, language, both, hold"
        datetime created
    }

    BOOK {
        int id PK
        int classroom_id FK
        string title
        string filename
        datetime created
    }

    CHAPTER {
        int id PK
        int book_id FK
        int number
        string title
        text text
        int page_start "nullable"
        int page_end "nullable"
        json topics
    }

    BOOK_CHUNK {
        int id PK
        int chapter_id FK
        int order
        text text
        json embedding "nullable"
        string embed_model
    }

    TEST {
        int id PK
        int classroom_id FK "nullable"
        int learner_id FK "nullable"
        string title
        json blueprint
        json book_questions
        boolean open
        datetime created
    }

    ATTEMPT {
        int id PK
        int test_id FK
        int learner_id FK
        json paper
        datetime started
        datetime submitted "nullable"
        int score "nullable"
    }

    RATE_LIMIT_RECORD {
        int id PK
        string key_hash "SHA-256(scope + identifier)"
        string scope
        string account_hash "SHA-256(account)"
        int failures
        datetime first_failure "nullable"
        datetime locked_until "nullable"
        datetime updated
    }

    TEACHER_FEEDBACK {
        int id PK
        int classroom_id FK "nullable"
        int rating
        boolean would_change
        text comment
        datetime created
    }
```

### Data Model Rules

- **Learner PIN Security**:
  - The `pin_hash` field stores a PBKDF2 SHA-256 password hash generated via Django's `make_password`.
  - The raw PIN is never stored in the database, logged in application logs, returned in any API response, or exported in student data dumps.
  - Excluded from Django admin (`LearnerAdmin.exclude = ("pin_hash",)`).
  - Learners practicing independently without a classroom do not have a PIN.
- **Test Ownership**:
  - A `Test` belongs either to a `Classroom` (created by a teacher for all students in the class) or to a `Learner` (a self-test created by an individual student).
  - Enforced by a database check constraint (`test_has_classroom_or_learner`) requiring at least one to be non-null, and a model `clean()` validation rejecting empty ownership.
- **Rate Limit Tracking**:
  - Attempt trackers in `RateLimitRecord` use one-way SHA-256 hashes of client IPs and account identifiers. Plaintext IP addresses and passwords are never stored in rate limit tables.
  - Lockout checks, increments, and resets are executed inside atomic database transactions using `select_for_update()` to prevent race conditions under concurrent requests.

---

## 3. Data Flow & Authentication

### Student Authentication & Resumption

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant Browser
    participant API as Django API (/api/learner/resume/)
    participant RL as Rate Limiter (DB)
    participant Session as Django Session

    Student->>Browser: Enters Class Code, Name, and PIN
    Browser->>API: POST /api/learner/resume/ {code, name, pin}

    API->>RL: reserve_attempt("pin_ip", ip, max=40)
    alt IP is locked out
        RL-->>API: Locked
        API-->>Browser: 429 Too Many Requests
    else IP allowed
        RL-->>API: Attempt reserved
    end

    API->>RL: reserve_attempt("pin_name_ip", code:name:ip, max=5)
    alt Student+IP locked out
        RL-->>API: Locked
        API->>RL: release_reservation("pin_ip", ip)
        API-->>Browser: 429 Too Many Requests
    else Student+IP allowed
        RL-->>API: Attempt reserved
    end

    API->>RL: reserve_attempt("pin_name", code:name, max=20)
    alt Student all-IP locked out
        RL-->>API: Locked
        API->>RL: release_reservation("pin_name_ip", code:name:ip)
        API->>RL: release_reservation("pin_ip", ip)
        API-->>Browser: 429 Too Many Requests
    else Student all-IP allowed
        RL-->>API: Attempt reserved
    end

    API->>API: Query candidates matching classroom code and student name
    alt No matching candidate or candidate lacks PIN
        API->>API: check_password(pin, DUMMY_PIN_HASH)
        API-->>Browser: 400 "Wrong class code, student name, or PIN."
    else Candidate found
        API->>API: check_password(pin, candidate.pin_hash)
        alt PIN matches candidate
            API->>RL: release_reservation("pin_ip", ip)
            API->>RL: Clear failures for pin_name_ip and pin_name
            API->>Session: cycle_key() & assign learner_id
            API-->>Browser: 200 { "ok": true }
        else PIN invalid
            API-->>Browser: 400 "Wrong class code, student name, or PIN."
        end
    end
```

---

## 4. Limitations

1. **Third-Party LLM Dependency (Gemini)**:
   - Question generation and semantic RAG embeddings rely on the external Google Gemini API.
   - The model is not an in-house model, and no fine-tuning or parameter adaptation has been performed. When no API key is configured, the system falls back entirely to procedural generation (`mathgen.py`) and BM25 search.
2. **Curriculum & Linguistic Review**:
   - Who wrote the translations is unknown, and the Hindi and Kannada curriculum translations, glossaries, and math question templates have not been reviewed by native curriculum linguists or certified textbook authors.
3. **Kannada Text-to-Speech Link**:
   - When client devices lack built-in Kannada speech synthesis voices, pronunciation audio is proxied through an unofficial Google Translate TTS endpoint. This fallback may be subject to network latency, upstream rate limits, or service availability changes.
4. **Classroom Validation**:
   - It has not been tested with real students. The diagnostic skill tracking algorithms (two-factor logistic skill estimates and language barrier classifiers) have been verified with simulated student models (`engine/simulator.py`) and automated test suites.
5. **Heuristic Student Modelling**:
   - Skill mastery and language barrier detection utilize an Elo-style gradient update and deterministic heuristics rather than deep learning or transformer-based student modelling.
6. **Production Infrastructure Requirements**:
   - Multi-worker or containerized deployments require a shared PostgreSQL database to ensure atomic row locking for rate limiting (`select_for_update()`). SQLite is intended exclusively for single-process local development.
   - Self-hosted operators must configure their own domain names, reverse proxies (e.g. Nginx or Caddy), SSL/TLS certificates, and environment secrets (`SECRET_KEY`, `ALLOWED_HOSTS`).
