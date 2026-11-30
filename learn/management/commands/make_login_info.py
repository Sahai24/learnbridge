import secrets
import string

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from learn.models import Classroom

TEMPLATE = """# LearnBridge login information

**Local use only. Do not commit, post or share this file.** It is listed in `.gitignore` and `.dockerignore`.
Open the app at {url} (change the address if you run it elsewhere).

## Students (no account, no password)

Students do not have accounts. They type a first name and either a class code or their school class.

1. Open {url}/learn
2. Type a first name, then pick a class **or** type a class code
3. With a class code the teacher can see the student; the class code also sets the student's school class

| Class code | School class | Teacher | Notes |
|---|---|---|---|
{class_rows}

The students on the demo classes are simulated. Anyone who starts with a code is added to that class.

## Teacher

| | |
|---|---|
| Address | {url}/teacher/login |
| Username | `{teacher_user}` |
| Password | `{teacher_pw}` |
| Their class | {teacher_class} |

Other teachers sign up themselves at {url}/teacher/register with the **teacher code** `{teacher_code}`.

**Demo teacher (no password):** on the home page press **Open the demo class**. It shows the simulated classes DEMO01 and DEMO07.

## Super admin

| | |
|---|---|
| Address | {url}/teacher/login (it opens {url}/manage) |
| Username | `{admin_user}` |
| Password | {admin_pw} |

## Changing these

* Reset the teacher password: `python manage.py make_login_info` (a new password is written here each time).
* Set the admin password: `python manage.py bootstrap_admin --username admin --password YOUR-PASSWORD`.
* On a deployed server none of this applies: set `ADMIN_USERNAME`, `ADMIN_PASSWORD` and `TEACHER_CODE` in its settings.
"""


def random_password(n=12):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))


class Command(BaseCommand):
    help = "Create a sample teacher account and class, and write LOGIN_INFO.md with student, teacher and admin sign-in details."

    def add_arguments(self, parser):
        parser.add_argument("--url", default="http://127.0.0.1:8000")
        parser.add_argument("--output", default="", help="where to write the file (default: docs/LOGIN_INFO.md)")
        parser.add_argument("--admin-password", default="", help="written into the file as-is (it cannot be read back from the database)")

    def handle(self, *args, **opts):
        User = get_user_model()
        teacher, _ = User.objects.get_or_create(username="teacher1")
        pw = random_password()
        teacher.set_password(pw)
        teacher.is_active = True
        teacher.save()
        sample, _ = Classroom.objects.get_or_create(teacher=teacher, name="Class 5A (sample)", defaults={"grade": 5})
        rows = [f"| `{c.code}` | Class {c.grade} | {c.teacher.username} | {c.name}"
                f"{', simulated learners' if c.is_demo else ''} |"
                for c in Classroom.objects.order_by("-is_demo", "grade", "name")]
        admin = User.objects.filter(is_superuser=True).first()
        text = TEMPLATE.format(
            url=opts["url"].rstrip("/"), class_rows="\n".join(rows), teacher_user=teacher.username, teacher_pw=pw,
            teacher_class=f"{sample.name}, code `{sample.code}`", teacher_code=settings.TEACHER_CODE or "(sign-up is off)",
            admin_user=admin.username if admin else "(none yet: run bootstrap_admin)",
            admin_pw=f"`{opts['admin_password']}`" if opts["admin_password"] else "(set when it was created; reset it with bootstrap_admin)")
        from pathlib import Path
        path = Path(opts["output"]) if opts["output"] else settings.BASE_DIR / "docs" / "LOGIN_INFO.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf8")
        self.stdout.write(f"Wrote {path}")
