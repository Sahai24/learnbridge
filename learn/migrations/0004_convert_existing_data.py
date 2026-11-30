from django.db import migrations

LANGS = ["en", "hi", "kn"]
OLD_SKILLS = ["place", "add", "sub", "mul"]


def _skill(s):
    return s if "." in s else f"maths.{s}"


def _keys(d):
    return {_skill(k): v for k, v in (d or {}).items()}


def _item_key(old):
    skill, idx = old.split("-")
    return f"maths.{skill}.g4.{idx}"


def convert(apps, schema_editor):
    """Existing data is Class 4 maths in the old layout: move it to the new one without losing anything."""
    Item = apps.get_model("learn", "Item")
    Learner = apps.get_model("learn", "Learner")
    Override = apps.get_model("learn", "Override")
    Response = apps.get_model("learn", "Response")

    for it in Item.objects.all():
        if isinstance(it.options, list):
            strs = [str(o) for o in it.options]
            it.answer = it.options.index(it.answer) if it.answer in it.options else 0
            it.options = {l: list(strs) for l in LANGS}
        it.subject, it.topic, it.grade_min, it.grade_max = "maths", f"maths.{it.skill}", 4, 4
        it.key = f"maths.{it.skill}.g4.{it.idx:02d}"
        it.save()

    for r in Response.objects.select_related("item"):
        if r.chosen is not None:
            opts = r.item.options.get("en", [])
            r.chosen = opts.index(str(r.chosen)) if str(r.chosen) in opts else None
            r.save(update_fields=["chosen"])

    for L in Learner.objects.all():
        st = L.state or {}
        for k in ("theta", "n_skill", "bsum"):
            if k in st:
                st[k] = _keys(st[k])
        plan = []
        for s, idx, lang in (L.plan or []):
            plan.append([_skill(s), 0 if idx == 4 else 1 if idx == 5 else "p0", lang])
        pending = None
        if L.pending:
            pending = dict(L.pending, item=_item_key(L.pending["item"]), subject="maths")
        L.tracks = {"maths": {
            "phase": L.phase, "plan": plan, "plan_pos": L.plan_pos, "probes": L.probes, "probes_by": {},
            "practice_counts": _keys(L.practice_counts), "summary_seen": L.summary_seen,
            "twins": {f"maths.{s}": f"maths.{s}.g4.04" for s in OLD_SKILLS},
            "skills": [f"maths.{s}" for s in OLD_SKILLS]}}
        L.grade, L.subject, L.state, L.labels, L.pending = 4, "maths", st, _keys(L.labels), pending
        if L.mode:
            m = L.mode
            L.mode = {"subject": "maths", "skill": _skill(m["skill"]), "lang": m["lang"], "level": m["level"], "grade": 4}
        L.save()

    for o in Override.objects.all():
        o.skill = _skill(o.skill)
        o.save(update_fields=["skill"])


class Migration(migrations.Migration):
    """Step 2 of 3: carry the existing Class 4 maths data over to the new layout."""

    dependencies = [("learn", "0003_multi_subject_schema")]
    operations = [migrations.RunPython(convert, migrations.RunPython.noop)]
