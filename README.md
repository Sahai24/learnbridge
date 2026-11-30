# LearnBridge

Language-aware adaptive learning for **Classes 1 to 10**, in **six subjects**, in English, Hindi and Kannada.
A learner model keeps a **skill** score and a **language-confidence** score apart, so a wrong answer can be traced to
the maths or to the words. Teachers get a class gap map, can override any recommendation, and can print a report.

**Stack:** React (Vite, Framer Motion) · Django (JSON API) · pure-Python engine · SQLite or PostgreSQL · Docker and Docker Compose.

```
engine/      the learner model, gap classifier, recommender, item bank, simulator  (no Django imports)
learn/       Django app: models, JSON API (views.py), demo seeding, tests
frontend/    React app (built into frontend/dist and served by Django)
config/      Django settings (everything deploy-specific comes from environment variables)
Dockerfile, docker-compose.yml, render.yaml, start.sh   container and deployment files
scripts/     setup.ps1 (Windows) and setup.sh (macOS/Linux): one-time local setup
docs/        EXPLAIN_TO_PROFESSOR.md: how to present the project
LOGIN_INFO.md  local sign-in details (git-ignored; made by make_login_info)
```

The same `engine/` code runs the web app and the simulator that produces the evaluation numbers.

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
| **Student** | `/learn` then **My dashboard** (`/learn/dashboard`) | Skills with levels, accuracy and day streak, a progress line, accuracy by language, a suggested next step, **self-paced study** (choose skill, language and level), and a box to join a class later with a class code. |
| **Teacher** | `/teacher` (**Teacher dashboard**) | Learners who need attention, activity chart, skills across all their classes, a card per class. Each class has a gap map that refreshes by itself every 10 seconds, per-learner detail, recommendation overrides and a printable report. |
| **Super admin** | `/manage` (**Administration**) | Platform totals and activity, teacher accounts (switch off or on), item-bank analytics that flag unclear Hindi or Kannada wording, learner list with delete (for data-removal requests), CSV export of all answers (learners as numbers only), and teacher feedback. |

A student only appears on a teacher's page once they are **in that teacher's class**: they type the class code when starting,
or later on their dashboard. The demo class codes are `DEMO01` (Class 4) and `DEMO07` (Class 7).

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
$env:DEBUG = "1"                           # local only: also turns on the demo button and teacher code "teacher"
python manage.py runserver
```

Open http://127.0.0.1:8000. For front-end work run `npm run dev` in `frontend/` (http://localhost:5173, API proxied to Django).
`requirements.txt` lists the packages; `requirements.lock.txt` pins the exact versions this project was tested with.

### Option 2: Docker Compose (web app plus PostgreSQL, one command)

Needs Docker Desktop running.

```sh
cp .env.example .env        # optional; every setting has a local default. On Windows: copy .env.example .env
docker compose up --build
```

Open http://localhost:8000. This starts two containers: `web` (Django and the built React app, served by gunicorn) and `db` (PostgreSQL 16).
On start it applies migrations, loads the 40-item bank and, when `DEMO_MODE=1`, creates the demo class.

| Command | What it does |
|---|---|
| `docker compose up --build` | Build and start (add `-d` to run in the background) |
| `docker compose logs -f web` | Watch the app's log |
| `docker compose exec web python manage.py createsuperuser` | Create an admin for `/admin/` |
| `docker compose down` | Stop; your data stays in the `pgdata` volume |
| `docker compose down -v` | Stop and delete all data |

Before sharing a compose-run instance with anyone, set a long random `SECRET_KEY`, set `TEACHER_CODE`, set `ALLOWED_HOSTS` to your
host name, and set `INSECURE_COOKIES=0` once it is served over HTTPS.

## Share it with other people

**Option A: a public link in about ten minutes (Render, free tier).**
1. Put this folder in a GitHub repository.
2. On render.com choose **New, then Blueprint**, pick the repository. `render.yaml` and the `Dockerfile` do the rest.
3. When asked, type a **TEACHER_CODE** (the code your teachers need to create an account).
4. You get a URL like `https://learnbridge.onrender.com`. Send it round.

The free tier sleeps when idle (the first visit takes a minute) and its SQLite file is wiped on every redeploy. That is fine for
a demo, because the demo class is rebuilt on start. For real classes add a free Postgres database (Neon or Supabase work) and set
`DATABASE_URL`.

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
| `DEMO_MODE` | `1` shows "Open the demo class" and seeds the simulated class (no real children's data). |
| `TEACHER_CODE` | Teachers must enter this to sign up. Empty switches sign-up off. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Creates (or updates) the super admin for `/manage` on every start. Leave empty for none. |
| `DATABASE_URL` | Optional Postgres URL. Default is a SQLite file. |

To use `/admin/`: `python manage.py createsuperuser`.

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

## Tests

```powershell
$env:DEBUG = "1"; .venv\Scripts\python manage.py test
```

89 tests cover the engine, the question bank (every class has every subject, language lessons never shown in the language learned), the full learner journey (quick check per subject, summary, practice, self-paced study), joining a class, teacher access rules, all three dashboards, admin-only access, the CSV export and the API.

## Honest limits

- **Science, social studies and the language lessons are a starter bank** built from short fact tables (about 1,050 questions in all). Maths covers every class fully; the other subjects have fewer questions per class, so learners will see repeats sooner. Add more with `import_items`.
- **Hindi and Kannada wording is a draft.** Native speakers must review the item bank and interface text before any classroom use.
- **Evaluation is on simulated learners.** RQ2 depends on assumed learning rules, which the evaluation page lists. These are not results from children.
- **The four-way label is only about 40% accurate** after a 12-question check; the language factor mainly reduces false skill-gap flags. Teachers can override any label.
- **Children's data.** Learners type a first name only. If you use real children, get school and parent consent and any ethics approval your college requires, and use a Postgres database you control.
- **Audio** uses the browser's built-in speech; Kannada voices are missing on some devices.
