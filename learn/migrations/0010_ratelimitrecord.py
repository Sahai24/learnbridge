from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("learn", "0009_alter_item_classroom"),
    ]

    operations = [
        migrations.CreateModel(
            name="RateLimitRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key_hash", models.CharField(db_index=True, max_length=64)),
                ("scope", models.CharField(db_index=True, max_length=32)),
                ("account_hash", models.CharField(blank=True, db_index=True, default="", max_length=64)),
                ("failures", models.PositiveIntegerField(default=0)),
                ("first_failure", models.DateTimeField(blank=True, null=True)),
                ("locked_until", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("updated", models.DateTimeField(auto_now=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["key_hash", "scope"], name="unique_ratelimit_key_scope"),
                ],
                "indexes": [
                    models.Index(fields=["key_hash", "scope"], name="learn_ratel_key_has_9f7f49_idx"),
                    models.Index(fields=["account_hash"], name="learn_ratel_account_f83a42_idx"),
                    models.Index(fields=["locked_until"], name="learn_ratel_locked__2251ee_idx"),
                ],
            },
        ),
    ]
