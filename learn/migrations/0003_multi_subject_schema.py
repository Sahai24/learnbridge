from django.db import migrations, models


class Migration(migrations.Migration):
    """Step 1 of 3: add the fields for classes 1 to 10 and several subjects."""

    dependencies = [("learn", "0002_learner_mode")]

    operations = [
        migrations.AlterModelOptions(name="item", options={"ordering": ["subject", "topic", "grade_min", "difficulty"]}),
        migrations.AddField(model_name="classroom", name="grade",
                            field=models.PositiveSmallIntegerField(default=4, choices=[(g, f"Class {g}") for g in range(1, 11)])),
        migrations.AlterField(model_name="item", name="key", field=models.CharField(max_length=64, unique=True)),
        migrations.AddField(model_name="item", name="subject", field=models.CharField(default="maths", max_length=16, db_index=True)),
        migrations.AddField(model_name="item", name="topic", field=models.CharField(default="", max_length=40, db_index=True)),
        migrations.AddField(model_name="item", name="grade_min", field=models.PositiveSmallIntegerField(default=4)),
        migrations.AddField(model_name="item", name="grade_max", field=models.PositiveSmallIntegerField(default=4)),
        migrations.AlterField(model_name="item", name="text_en", field=models.TextField(blank=True)),
        migrations.AlterField(model_name="item", name="text_hi", field=models.TextField(blank=True)),
        migrations.AlterField(model_name="item", name="text_kn", field=models.TextField(blank=True)),
        migrations.AddField(model_name="learner", name="grade",
                            field=models.PositiveSmallIntegerField(default=4, choices=[(g, f"Class {g}") for g in range(1, 11)])),
        migrations.AddField(model_name="learner", name="subject", field=models.CharField(default="maths", max_length=16)),
        migrations.AddField(model_name="learner", name="tracks", field=models.JSONField(default=dict)),
        migrations.AlterField(model_name="override", name="skill", field=models.CharField(max_length=40)),
    ]
