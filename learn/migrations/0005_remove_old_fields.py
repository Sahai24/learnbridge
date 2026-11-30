from django.db import migrations


class Migration(migrations.Migration):
    """Step 3 of 3: drop the fields that the new layout replaced."""

    dependencies = [("learn", "0004_convert_existing_data")]

    operations = [
        migrations.RemoveField(model_name="item", name="skill"),
        migrations.RemoveField(model_name="item", name="idx"),
        migrations.RemoveField(model_name="learner", name="phase"),
        migrations.RemoveField(model_name="learner", name="plan"),
        migrations.RemoveField(model_name="learner", name="plan_pos"),
        migrations.RemoveField(model_name="learner", name="probes"),
        migrations.RemoveField(model_name="learner", name="practice_counts"),
        migrations.RemoveField(model_name="learner", name="summary_seen"),
    ]
