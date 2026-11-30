import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("learn", "0006_books_tests_generated"),
    ]

    operations = [
        migrations.AddField(
            model_name="test",
            name="learner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="self_tests",
                to="learn.learner",
            ),
        ),
        migrations.AlterField(
            model_name="test",
            name="classroom",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tests",
                to="learn.classroom",
            ),
        ),
        migrations.AddConstraint(
            model_name="test",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("classroom__isnull", False),
                    ("learner__isnull", False),
                    _connector="OR",
                ),
                name="test_has_classroom_or_learner",
            ),
        ),
    ]
