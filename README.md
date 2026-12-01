# LearnBridge

Language-aware adaptive learning for **Classes 1 to 10**, in English, Hindi and Kannada, currently **maths only**.
A learner model keeps a **skill** score and a **language-confidence** score apart, so a wrong answer can be traced to
the maths or to the words. Teachers get a class gap map, can override any recommendation, and can print a report.

## Maths with fresh questions, books, tests and reports

The app currently offers **maths only** (set `SUBJECTS` to bring the other subjects back; see Settings).

* **New questions every visit.** Maths questions are generated when a student needs one (`engine/mathgen.py`): 12 topics,
  several wordings each, numbers scaled to class and difficulty, three languages. Opening the practice page again gives a new
  question. Two exceptions keep results meaningful: the second half of a language "twin pair" is the same question in the other
  language, and a test paper stays the same until it is handed in.
* **Ebooks.** On a class page, **Books and tests** takes a PDF, EPUB, Word or text file (25 MB). It is split into chapters and
  matched to topics by keywords; the teacher corrects the ticks. Only the text is stored. Scanned books need OCR first.
* **Tests.** The teacher picks chapters or topics. Every student gets the same topic and difficulty plan with their own questions.
* **Student reports.** Weak topics first, likely mistakes (from which wrong choice was picked), how to improve, the book
  chapters and pages to revisit, test scores and language notes. Rules are in `engine/advice.py`. Printable.
* **Optional AI questions.** Put `GEMINI_API_KEY=...` in `.env` and teachers can have questions written from a chapter's own text
  (`learn/aiquestions.py`). The default model is `gemini-3.1-flash-lite` (change with `AI_MODEL`; Google has scheduled this model to shut down on 7 May 2027, after which use
  `gemini-3.5-flash-lite`); each request reads at most
  about 32,000 characters of the chapter. The text is sent to Google, and on Google's free tier it may be used to improve
  their products. A question reaches students only after a teacher approves it; they are in English only.

Without a key, questions follow the **topics** a chapter covers; they do not quote the book, and chapters on other topics (for
example trigonometry or statistics) get no questions.

**Stack:** React (Vite, Framer Motion) · Django (JSON API) · pure-Python engine · SQLite or PostgreSQL · Docker and Docker Compose.

```
engine/      the learner model, gap classifier, recommender, item bank, simulator  (no Django imports)
learn/       Django app: models, JSON API (views.py), demo seeding, tests
frontend/    React app (built into frontend/dist and served by Django)
config/      Django settings (everything deploy-specific comes from environment variables)
Dockerfile, docker-compose.yml, render.yaml, start.sh   container and deployment files
scripts/     setup.ps1 (Windows) and setup.sh (macOS/Linux): one-time local setup
docs/        EXPLAIN_TO_PROFESSOR.md: how to present the project
             ARCHITECTURE.md: system architecture diagrams, data model and limitations
             DATA.md: data dictionary and storage details
LOGIN_INFO.md  local sign-in details (git-ignored; made by make_login_info)
```

The same `engine/` code runs the web app and the simulator that produces the evaluation numbers.

## Dev login mode (hidden)

When `DEBUG=1` and `DEV_LOGIN=1` (enabled by default in local debug), open `/dev`, press **Alt+Shift+D** on any page, or click the footer note at the bottom of the landing page five times within six seconds.
It offers quick one-click login for local development and testing:
- **Any registered student**: search and sign in directly as any learner to inspect their dashboard and progress.
- **Any teacher**: sign in as any teacher account to see their classes and reports.
- **Super admin**: sign in as any administrator for `/manage`.
- **Quick test accounts**: instant default accounts (`dev_teacher`, `dev_admin`, `Dev student`) with an empty Class 4 "Dev class".

Dev login only works for local loopback requests (`localhost`, `127.0.0.1` or `[::1]`) without forwarded headers (`X-Forwarded-For`), and it is impossible to enable when `DEBUG` is off. There are no visible links to it. Because dev login signs in to real accounts without a password, `DEBUG` must stay off wherever real data is exposed.

**In Docker Compose** also set `DEBUG=1` and `DEV_LOGIN_DOCKER=1` in `.env`, then run `docker compose up -d --build`.
Compose publishes the port on `127.0.0.1` only, so other computers cannot connect. To share it on a network, change the port
line in `docker-compose.yml` and set `DEBUG=0` and `DEV_LOGIN_DOCKER=0` first.

## Read aloud and design

**Listen** reads the question and then each choice. The word being read glows, and after an answer is checked the right one is
read out and lights up. Voices that do not report word positions get an estimated timing. Design tokens (shadows, corners,
easing, colour scales) come from [Open Props](https://github.com/argyleink/open-props) (MIT); the app's own look is in
`frontend/src/theme.css`.

## Classes and subjects

Every learner is in a school class (1 to 10), set by the class they pick or by their teacher's class code. Questions are
matched to that class, so a Class 2 learner and a Class 9 learner never get the same question.

| Subject | Topics (examples) | Classes | How it is built |
|---|---|---|---|
| **Maths** | place value, addition, subtraction, multiplication, division, fractions, money, measurement, time, perimeter and area, percentages, algebra | 1 to 10 (each class gets its own topics, 2 to 10 of them) | generated, with numbers scaled to the class and ten difficulty levels |
| **Science and EVS** | living things, my body, solids/liquids/gases, earth and space, plants, units and energy, elements | 1 to 10 | fact questions from translated word tables |
| **Social studies** | symbols and directions, festivals, states and capitals, people and history, government and rights | 1 to 10 | fact questions from translated word tables |
| **Learn English / Hindi / Kannada** | find the word, word meanings | 1 to 10 | vocabulary: the question is written in the learner's own language(s), the choices are in the language being learned |

* The bank has about **1,050 questions**. Each can be shown in English, Hindi and Kannada; a language lesson is shown in the *other
  two* languages (never the one being learned), which is the "help in your own language" part.
* Each subject has its **own quick check** (up to four topics, 12 questions). Language confidence is **shared across subjects**,
  because it describes the learner, so a language gap found in science also informs maths.
* Teachers create a class **for a school class level**; the gap map, report and learner pages have a tab per subject.
* A learner can study one class **up or down** (within two classes) in self-paced study.

**Adding more questions.** `python manage.py import_items questions.json` adds or updates questions from a JSON file and checks
every item first (nothing is saved if any is wrong; `--example` prints the format). A new *topic* in an existing subject needs its
name added to `TOPIC_NAMES` in `engine/curriculum.py`; a new *subject* needs an entry in `SUBJECTS` there too. Questions can also be
edited one by one in `/admin/`.

## Who uses what

| Role | Where | What they get |
|---|---|---|
| **Student** | `/learn` then **My dashboard** (`/learn/dashboard`) | Skills with levels, accuracy and day streak, a progress line, accuracy by language, a suggested next step, **self-paced study** (choose skill, language and level), student PIN protection when joined to a class, and "I have been here before" resuming. |
| **Teacher** | `/teacher` (**Teacher dashboard**) | Learners who need attention, activity chart, skills across all their classes, a card per class. Each class has a gap map that refreshes by itself every 10 seconds, per-learner detail, recommendation overrides and a printable report. |
| **Super admin** | `/manage` (**Administration**) | Platform totals and activity, teacher accounts (switch off or on), item-bank analytics that flag unclear Hindi or Kannada wording, learner list with delete (for data-removal requests), CSV export of all answers (learners as numbers only), and teacher feedback. |

A student only appears on a teacher's page once they are **in that teacher's class**: they type the class code when starting,
or later on their dashboard.

**Sample and demo data (`seed_demo`).**
* `python manage.py seed_demo`: Creates `demo_teacher` with read-only sample classes `DEMO01` (Class 4) and `DEMO07` (Class 7).
* `python manage.py seed_demo --sandbox`: Builds a full, writable sample school for `dev_teacher` across Classes 4, 6 and 7 (20–28 students each). Activity is spread realistically across the last six weeks (school and evening hours, weekdays mostly) so charts, streaks and last-active metrics reflect real usage. Each class has two finished tests and one open test; Class 4 includes an uploaded textbook (`maths-class-4.pdf`) with sample handwritten questions for review. Requires `DEBUG=1` and `dev_teacher` to have an unusable password.
* `python manage.py seed_demo --reset`: Safely resets only the classes created by this command, never touching other classes or accounts.
* `python manage.py seed_demo --small`: Creates compact classes (4–5 students each) for fast local unit testing.
Every sample class is visibly marked with a **Sample data** badge.

**Student PINs and resuming progress.**
* When joining with a class code (on start or from the dashboard), students choose a **4 to 6 digit PIN** (entered twice).
* Practising without a class requires no PIN.
* Student names must be unique within a class (case-insensitive). If a student returns, they choose **"I have been here before"** on the start page, providing their class code, first name, and PIN (`POST /api/learner/resume/`).
* Brute-force guessing is blocked by a 3-tier database rate limit (5 wrong attempts per student+IP, 20 per student globally across IPs with a 15-minute lockout, and 40 attempts per IP). Successful logins release IP reservations and clear lockouts.
* Session keys rotate upon student authentication (`cycle_key()`); leaving removes the student from the session and rotates the key, preserving any concurrent teacher login.
* Teachers (for their class) and administrators can reset a student's PIN from the student detail page, which also clears any active lockout. Demo accounts cannot reset PINs.
* For more technical details on system design, data flow, and model structure, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Sign-in details.** `python manage.py make_login_info` creates a sample teacher and class and writes `docs/LOGIN_INFO.md` (students, teacher, admin). The file is for local use and is git-ignored.

**Creating the super admin.** Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` (8+ characters, not a common password) and it is created on
every start, in Docker and on Render. Locally run
`python manage.py bootstrap_admin --username admin --password YOUR-PASSWORD`. Teachers sign up themselves with the teacher code;
only the admin can open `/manage`.

## Run it on your computer

### Option 1: virtual environment (best while developing)

The project has its own Python virtual environment in `.venv/`, so nothing is installed system-wide. One-time setup does it all
(virtual environment, packages, React build, database, demo data):

```powershell
# Windows PowerShell, from the learnbridge folder
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```
```sh
# macOS / Linux
sh scripts/setup.sh
```

Then, each time you want to run it:

```powershell
.venv\Scripts\Activate.ps1                # activate the virtual environment (optional; you can call .venv\Scripts\python directly)
python manage.py runserver
```

Debug mode is set in `.env`: `DEBUG=1` turns it on (local only; also turns on the hidden dev login and teacher code "teacher"),
`DEBUG=0` turns it off. Restart the server after changing it. A `DEBUG` variable already set in the terminal wins over `.env`.
With `DEBUG=0` on your own computer, also set `SECRET_KEY` and `INSECURE_COOKIES=1`.

Open http://127.0.0.1:8000. For front-end work run `npm run dev` in `frontend/` (http://localhost:5173, API proxied to Django).
`requirements.txt` lists the packages; `requirements.lock.txt` pins the exact versions this project was tested with.

### Option 2: Docker Compose (web app plus PostgreSQL, one command)

Needs Docker Desktop running.

```sh
cp .env.example .env        # optional; every setting has a local default. On Windows: copy .env.example .env
docker compose up --build
```

Open http://localhost:8000. This starts two containers: `web` (Django and the built React app, served by gunicorn) and `db` (PostgreSQL 16).
On start it applies migrations and loads the item bank.

| Command | What it does |
|---|---|
| `docker compose up --build` | Build and start (add `-d` to run in the background) |
| `docker compose logs -f web` | Watch the app's log |
| `docker compose exec web python manage.py createsuperuser` | Create an admin for `/admin/` |
| `docker compose down` | Stop; your data stays in the `pgdata` volume |
| `docker compose down -v` | Stop and delete all data |

### Database backups and restore

To create a database backup from Docker Compose:
- **Windows (PowerShell)**: `powershell -ExecutionPolicy Bypass -File .\scripts\backup.ps1`
- **Linux / macOS**: `./scripts/backup.sh`

Backups are saved to `backups/backup_YYYYMMDD_HHMMSS.sql`.

To restore a backup into Docker Compose (byte-safe across Windows PowerShell and Unix shells; do not run during normal operations):
```sh
# 1. Copy SQL dump into the container
docker compose cp backups/backup_YYYYMMDD_HHMMSS.sql db:/tmp/restore.sql

# 2. Execute restore directly inside the database container
docker compose exec -T db psql -U learnbridge -d learnbridge -f /tmp/restore.sql

# 3. Remove temporary file inside container
docker compose exec -T db rm -f /tmp/restore.sql
```
Or for a clean restore:
```sh
# 1. Ensure database service is running
docker compose up -d db

# 2. Recreate database
docker compose exec -T db dropdb -U learnbridge --if-exists learnbridge
docker compose exec -T db createdb -U learnbridge learnbridge

# 3. Copy dump and execute restore inside container
docker compose cp backups/backup_YYYYMMDD_HHMMSS.sql db:/tmp/restore.sql
docker compose exec -T db psql -U learnbridge -d learnbridge -f /tmp/restore.sql
docker compose exec -T db rm -f /tmp/restore.sql

# 4. Start application
docker compose up -d web
```

Before sharing a compose-run instance with anyone, set a long random `SECRET_KEY`, set `TEACHER_CODE`, set `ALLOWED_HOSTS` to your
host name, and set `INSECURE_COOKIES=0` once it is served over HTTPS.

## Share it with other people

**Option A: a public link in about ten minutes (Render, free tier).**
1. Put this folder in a GitHub repository.
2. On render.com choose **New, then Blueprint**, pick the repository. `render.yaml` and the `Dockerfile` do the rest.
3. When asked, type a **TEACHER_CODE** (the code your teachers need to create an account).
4. You get a URL like `https://learnbridge.onrender.com`. Send it round.

The free tier sleeps when idle (the first visit takes a minute) and its SQLite file is wiped on every redeploy. For persistent
data across redeploys, add a free Postgres database (Neon or Supabase work) and set `DATABASE_URL`.

**Option B: show it from your laptop right now.** Run it locally, then in a second terminal use a tunnel such as
`cloudflared tunnel --url http://localhost:8000` or `ngrok http 8000`. Add the tunnel's host name to `ALLOWED_HOSTS`
and `CSRF_TRUSTED_ORIGINS` (see below). It stops when your laptop does.

**Option C: any Docker host** (Railway, Fly.io, a VPS): use the `Dockerfile` (or `docker-compose.yml`) and set the variables below.

## Settings (environment variables)

| Variable | What it does |
|---|---|
| `SECRET_KEY` | Required when `DEBUG` is off. Any long random string. |
| `DEBUG` | `1` for local use only. |
| `ALLOWED_HOSTS` | Comma-separated host names the site answers to. Render's own host name is added automatically. |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated `https://...` origins, needed behind a tunnel or custom domain. |
| `SUBJECTS` | Comma-separated subjects switched on. Default `maths`. |
| `GEMINI_API_KEY`, `AI_MODEL`, `EMBED_MODEL` | Optional AI-written questions and RAG embeddings using Google Gemini (defaults: `gemini-3.1-flash-lite`, `gemini-embedding-2`). |
| `MAX_BOOK_MB` | Largest ebook upload (default 25). |
| `DEV_LOGIN` | When `DEBUG` is on, `1` (default) enables the hidden dev login at `/dev` (Alt+Shift+D) for local loopback requests. |
| `TEACHER_CODE` | Teachers must enter this to sign up. Empty switches sign-up off. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Creates (or updates) the super admin for `/manage` on every start. Leave empty for none. |
| `DATABASE_URL` | Optional Postgres URL. Default is a SQLite file. |
| `SITE_URL` | Base URL used for password reset links (e.g. `http://localhost:8000` or `https://learnbridge.onrender.com`). Default `http://localhost:8000`. |
| `TRUSTED_PROXY` | Set to `1` when behind a trusted reverse proxy setting `X-Forwarded-For`. Default `0` ignores `X-Forwarded-For` to prevent IP spoofing in rate limits. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | SMTP settings for password reset emails. In `DEBUG=1` without `EMAIL_HOST`, emails print to console. In production without `EMAIL_HOST`, users are guided to contact their administrator. |
| `ONLINE_TTS` | `1` (default) fetches audio from Google Translate TTS when the device lacks a voice (e.g. Kannada on Windows). `0` switches it off. |

To use `/admin/`: `python manage.py createsuperuser`.

## Adding teachers

There are two ways to add teacher accounts:

1. **Administrator adds teachers**: A signed-in super administrator opens Site administration at `/manage?tab=teachers`, fills in the "Add a teacher" form (username, password, and confirmation), and gives the teacher their password privately.
2. **Self sign-up with a code**: Set `TEACHER_CODE` in the environment (e.g. in `.env`). Teachers can then visit `/teacher/register`, enter the teacher code, and create their own account. Leaving `TEACHER_CODE` empty switches self-registration off.

### Creating the first administrator

To access `/manage`, an administrator account is required:
- **Environment variables (local or Docker)**: Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` in your environment or `.env`. The server runs `manage.py bootstrap_admin` on startup to create or update this super admin automatically.
- **Command line**: Run `.venv\Scripts\python manage.py bootstrap_admin --username <username> --password <password>` (or `python manage.py createsuperuser`). In Docker, run `docker compose exec web python manage.py bootstrap_admin --username <username> --password <password>`.

## Sign-in security and email setup

### Brute force protection and rate limiting
- **Attempt tracking**: Protected by database-backed counters (`RateLimitRecord`), ensuring rate limits work consistently across multiple workers/processes (e.g. gunicorn).
- **Account lockout**: 5 failed sign-in attempts per account + IP locks the account for 15 minutes. A broader IP-wide limit locks out an attacker after 20 failed attempts in 15 minutes. Returns HTTP 429 with `Retry-After`.
- **Learner-friendly class code limits**: Class code guessing allows up to 80 wrong attempts per 15 minutes per IP so an entire school class sharing a single public IP address will not be blocked by a few typos.
- **Other endpoints**: Teacher registration code guesses, forgot password requests, password resets, and authenticated password changes are all limited to 5 attempts per 15 minutes.
- **Constant-time checks**: Teacher code verification uses constant-time string comparison (`hmac.compare_digest`) to prevent timing side-channel attacks.
- **Privacy & cleanup**: Rate limit keys and account identifiers are stored strictly as SHA-256 hashes—no plaintext IP addresses or usernames are recorded. Expired records are pruned automatically.
- **Reverse proxy protection**: The `X-Forwarded-For` header is ignored by default to prevent IP spoofing; enable `TRUSTED_PROXY=1` only behind an authenticating reverse proxy.

### Session management & security headers
- **Session expiration**: Teacher and admin sessions expire after 8 hours (`SESSION_COOKIE_AGE = 28800`). Ticking "Keep me signed in on this device" sets a 14-day persistent session.
- **Session invalidation**: Resetting or changing a password invalidates all other active sessions for that account while keeping the current session.
- **Cookies & headers**: Cookies are marked `HttpOnly` and `SameSite=Lax`. All responses include `Referrer-Policy: same-origin`, `X-Frame-Options: DENY`, and Content Security Policy (`CSP`) headers. HSTS is automatically enabled whenever cookies are configured as secure.
- **CSRF protection**: CSRF verification is enforced on all state-changing POST requests.

### Password rules & forgot password workflow
- **Validation**: Passwords must be at least 8 characters long, cannot be purely numeric, cannot be common passwords, and cannot be too similar to the username or email. The UI features real-time rule verification, Caps Lock detection, and show/hide toggles.
- **Forgot password privacy**: Submitting `/teacher/forgot` displays identical confirmation timing and text whether or not the account exists, preventing user enumeration. Reset emails are only dispatched to active accounts with usable passwords (never demo or dev accounts).
- **URL fragment token**: Password reset links place the token in the URL fragment (`/teacher/reset#uid.token`). The token is read by JavaScript and never sent in HTTP request headers or logged in server logs.
- **Token lifecycle**: Reset tokens expire after 1 hour (`PASSWORD_RESET_TIMEOUT = 3600`) and can only be used once. A successful password reset immediately clears any active lockout for that account.
- **Email configuration**: Configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `EMAIL_USE_TLS`. In `DEBUG=1` without `EMAIL_HOST`, emails are logged to the console.
- **Admin fallback**: When email delivery is not configured, administrators can generate a 1-hour one-time password reset link directly in Site administration (`/manage?tab=teachers`) and share it with the teacher privately.
- **Administrator password recovery**: Administrators can reset their own password at any time from the server terminal:
  ```powershell
  .venv\Scripts\python manage.py changepassword <admin_username>
  ```
  Or in Docker:
  ```sh
  docker compose exec web python manage.py changepassword <admin_username>
  ```

## How it maps to the project plan

| Plan item | Where it lives |
|---|---|
| Twin-pair items in three languages | `engine/content.py` (about 1,050 questions), loaded by `manage.py seed_items`; subjects and topics in `engine/curriculum.py` |
| Two-factor model, Elo-style update, strongest language anchored at 0 | `engine/model.py` |
| Gap classifier with confidence and probing | `engine/classifier.py`, `engine/recommender.py` (`probe_for`) |
| Recommender with teacher override | `engine/recommender.py`, `learn/views.py` (`teacher_learner`) |
| Student, teacher and admin dashboards | `frontend/src/pages/Dashboard.jsx`, `TeacherHome.jsx`, `AdminDashboard.jsx`; API in `learn/dashboards.py` |
| Class gap map, printable report | `frontend/src/pages/ClassView.jsx`, `Report.jsx` (browser "Print or save as PDF") |
| RQ1 and RQ2 evaluation | `python -m engine.evaluate` writes `learn/results.json`; shown on the "How well it works" page |
| RQ3 teacher feedback | `Feedback.jsx`, stored in `TeacherFeedback`, summarised on the evaluation page |

Re-run the tuning and evaluation with `python -m engine.evaluate --tune` then `python -m engine.evaluate`.

## Data provenance and generation

For detailed documentation on where all data comes from, exact question counts per subject and language, generated maths specifications, textbook extraction and chunking, what data is sent to external services, and model training disclosures, see [docs/DATA.md](docs/DATA.md).

## Tests

```powershell
$env:DEBUG = "1"; .venv\Scripts\python manage.py test
```

113 tests cover the engine, generated questions, book reading, class tests, student reports, the question bank (every class has every subject, language lessons never shown in the language learned), the full learner journey (quick check per subject, summary, practice, self-paced study), joining a class, teacher access rules, all three dashboards, admin-only access, the CSV export and the API.

## Honest limits

- **Science, social studies and the language lessons are a starter bank** built from short fact tables (about 1,050 questions in all). Maths covers every class fully; the other subjects have fewer questions per class, so learners will see repeats sooner. Add more with `import_items`.
- **Hindi and Kannada wording is a draft.** Native speakers must review the item bank and interface text before any classroom use.
- **Evaluation is on simulated learners.** RQ2 depends on assumed learning rules, which the evaluation page lists. These are not results from children.
- **The four-way label is only about 40% accurate** after a 12-question check; the language factor mainly reduces false skill-gap flags. Teachers can override any label.
- **Children's data.** Learners type a first name only. If you use real children, get school and parent consent and any ethics approval your college requires, and use a Postgres database you control.
- **AI questions and RAG embeddings.** When `GEMINI_API_KEY` is configured, textbook chapter text and topic titles are sent to Google for embeddings (`EMBED_MODEL`, default `gemini-embedding-2`) and question generation (`AI_MODEL`, default `gemini-3.1-flash-lite`). Nothing is fine-tuned on the server; `python manage.py export_training_data` is provided to export parallel question triples from the item bank and approved questions for offline training later. Model-generated Hindi and Kannada wording is an automated draft requiring native-speaker review. All AI questions require explicit teacher review and approval before any student can see them.
- **Audio** uses the browser's built-in speech when available. When a device lacks a voice (e.g. Kannada on Windows), audio is fetched from Google Translate's unofficial speech endpoint (`https://translate.google.com/translate_tts`). Question and option text is sent to Google; this is an unsupported address and may stop working if Google changes it. You can disable online TTS entirely by setting `ONLINE_TTS=0` (the frontend will then light up words silently if no local voice is installed).
