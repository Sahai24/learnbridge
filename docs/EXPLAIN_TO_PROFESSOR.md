# How to explain LearnBridge to your professor

A speaking guide, not a script. Aim for 10 to 12 minutes, then questions. Say things in your own words.

## 0. Before you walk in

- Run `docker compose up --build` (your running containers still have the old version). Open http://127.0.0.1:8000.
- Keep `docs/LOGIN_INFO.md` open on your phone or a second window. Do not show it on the projector.
- Open three browser windows ahead of time: a student, the teacher dashboard (press **Open the demo class** on the home page), and the admin dashboard.
- Have a fallback: screenshots of each screen, in case the laptop or network fails.
- Run `DEBUG=1 python manage.py test` once the night before. It should print 89 tests passing.

## 1. The one-sentence pitch (say this first)

> "When a child gets a maths or science question wrong, today's apps can't tell whether the child doesn't know the subject or just doesn't understand the language of the question. LearnBridge separates the two, and gives different help for each."

If you only remember one thing, remember that sentence.

## 2. The problem (1 minute)

- India has many children studying in a language that is not their strongest one (English, Hindi, Kannada).
- A wrong answer looks the same in the data whether the cause is the **concept** or the **words**.
- Existing adaptive systems use one score per skill. They treat a language problem as a skill problem, so they give the child more of the same maths when what they need is word help.
- Link this to your related-work document: the gap you found is that the language factor is not modelled separately from skill.

## 3. The idea (2 minutes)

Use the whiteboard. Draw this:

```
P(correct) = sigmoid( skill + language confidence - question difficulty )
                       θ            λ                      b
```

- **θ (theta)** is how much the child knows of a topic (for example fractions). It is per topic.
- **λ (lambda)** is how comfortable the child is in a language. It is per language and **shared across subjects**: a language problem found in science also helps explain maths.
- Both are updated after every answer by an Elo-style rule (the same idea as chess ratings). Learning rate for θ is 0.30 and for λ is 0.20.
- The child's strongest language is fixed at λ = 0 so the two numbers don't trade off against each other.

Then the **diagnostic trick**: the same question is asked in two different languages, spaced four questions apart.

| Result | Meaning | Help given |
|---|---|---|
| Right in both | Secure | Harder question |
| Right in the strong language, wrong in the other | Language gap | Word help first, then the same skill in the weaker language |
| Wrong in both | Skill gap | Concept practice in the strong language |
| Wrong in the strong, right in the other | Probably a slip, so unknown | Ask once more |

There is also a "both" label (weak in skill and language). When confidence is low, the system asks extra probe questions at different difficulties instead of guessing.

## 4. Live demo (4 to 5 minutes)

Follow this order. It tells a story: student, then teacher, then admin.

1. **Home page.** Point at the hero: the sum 12 − 5 stays fixed while the words change from English to Hindi to Kannada. Say: "The numbers never move, only the language does."
2. **Student.** Start learning. Type a name and pick **Class 7**. Answer a few questions. Show:
   - the language switch (the three script buttons) on the question,
   - the **word help** box,
   - the end-of-check summary of what the system found.
3. **Student dashboard.** Show progress per subject, the subject tabs, and **self-paced study** (choose class level, topic, language, easy/medium/hard).
4. **Teacher.** Go to the demo class (DEMO07). Show the **gap map**: one row per child, one column per skill, colour and texture for the label. Open one learner to show the trend and the **override** (the teacher's judgement beats the system's). Open the **report** page and mention print or save as PDF.
5. **Admin.** Show the overview, users, the item bank with the subject filter, and the data export.
6. **One line on scale:** Classes 1 to 10, six subjects (Maths, Science and EVS, Social studies, and Learn English / Hindi / Kannada), about 1,050 questions, three languages.

Tip: if something is slow, keep talking about the gap map; it's the main result.

## 5. How it's built (1 minute)

Do not go through every file. Say:

- **Engine (pure Python, no web code):** the model, classifier, recommender, simulator. It is separate on purpose, so it can be tested alone and reused.
- **Django JSON API** on top, with Postgres in Docker and SQLite for local runs.
- **React single-page app** (Vite, React Router, Framer Motion) for the interface.
- **Docker + docker-compose** for one-command running, plus a Render deployment file so it can be shared by link.
- **89 automated tests** (37 on the engine, the rest on the API and dashboards).

Why this stack: Python because the model and the simulation are Python anyway, React because the child's screen needs fast, interactive changes (switching language mid-question).

## 6. Does it work? (2 minutes)

Be honest. A professor trusts honest numbers more than big ones.

- Real children were **not** tested. I used **simulated learners** with known true skill and language levels, so I can check the system's labels against the truth.
- Two-factor model vs a single-score baseline:
  - Skill-gap accuracy: **69% vs 64%**
  - False positives (flagging a skill gap that isn't there): **34% vs 51%**
- Four-way label accuracy is only about **40%**. Say so before they ask. Four labels from a handful of answers is hard, and that is why probes exist.
- The research question on whether the recommended help actually improves learning depends on **assumed learning rules** in the simulation. It shows the design is consistent, not that children learn faster.
- Parameters (learning rates, thresholds) were tuned on simulated data. Say this too.

The Research page in the app shows these results with their assumptions.

## 7. Limits and what comes next (1 minute)

- Hindi and Kannada text are **machine-assisted drafts** that need review by native speakers.
- Maths is complete for every class. Science, social studies and language lessons are a **starter bank** of about 370 questions, so students see repeats sooner there.
- No real-student study yet. Next step: a small pilot with a teacher, with consent, and compare labels against the teacher's own judgement.
- The tool adds questions through `python manage.py import_items file.json`, which rejects a file if any question is invalid.

## 8. Questions you may get, with answers

**Why not just use an existing adaptive system like Khan Academy or Knewton?**
They model one ability per skill. A language barrier shows up as a skill gap. Separating λ from θ is the contribution.

**How do you know λ and θ are not just confusing each other?**
Honest answer: from one question you can't. That's why the same question is asked in two languages and why the strongest language is anchored at 0. On simulated learners it beats the baseline on skill-gap accuracy and false positives, but I haven't validated on real children.

**Why only 40% on four classes?**
Four labels, few answers per child, and noisy guessing (four-choice questions). The decision that matters most to a teacher is whether there is a skill gap, and that is where the model improves (69% vs 64%). Probes raise confidence where the system is unsure.

**Why Elo and not IRT, BKT or deep learning?**
Elo is simple, updates after every answer, works with very little data, and the result is explainable to a teacher. Deep models need far more data than I have.

**Isn't the simulation circular, since you chose the learner rules?**
Partly, yes. That's why RQ2 is described as depending on assumptions. The accuracy test (labels vs known truth) is less circular than the learning-gain test.

**Does the child need to log in?**
No. Students use a name plus a class code or class level. Teachers and admin have accounts. This keeps it easy for young children, but it means student identity is only a first name. A real deployment would need proper consent and privacy handling.

**How is the data protected?**
Teachers see only their own classes, passwords are hashed by Django, sessions use CSRF protection, and the admin can export or delete learner data. It's a prototype, not audited for production use.

**Why Classes 1 to 10?**
So one tool covers a whole school. Question difficulty is adjusted for the child's class (a Class 3 question is harder for a Class 1 child).

**What is the novelty in one line?**
Treating language confidence as a separate, shared, measured quantity, and using the cross-language twin question to tell the two causes apart.

## 9. Timeline (if they ask)

- Plan presentation: Saturday 14 November 2026.
- Build, content and testing through November.
- Pilot readiness and final report by about 15 December 2026.

## 10. Do and don't

- Do start with the problem, not the code.
- Do show the gap map; it's your clearest result.
- Do say "simulated" every time you quote a number.
- Don't claim it improves learning. You haven't shown that.
- Don't apologise for the translations; say they are drafts awaiting native review.
- Don't read the slides aloud. Use them to point.
