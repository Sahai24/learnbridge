import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("learn", "0007_test_learner_alter_test_classroom_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="item",
            name="classroom",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="items",
                to="learn.classroom",
            ),
        ),
        migrations.CreateModel(
            name="BookChunk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order", models.PositiveIntegerField()),
                ("text", models.TextField()),
                ("embedding", models.JSONField(blank=True, null=True)),
                ("embed_model", models.CharField(blank=True, default="", max_length=64)),
                (
                    "chapter",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="chunks",
                        to="learn.chapter",
                    ),
                ),
            ],
            options={
                "ordering": ["chapter", "order"],
                "indexes": [models.Index(fields=["chapter", "order"], name="learn_bookc_chapter_order_idx")],
            },
        ),
    ]
