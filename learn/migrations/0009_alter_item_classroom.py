import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("learn", "0008_bookchunk_item_classroom"),
    ]

    operations = [
        migrations.AlterField(
            model_name="item",
            name="classroom",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="items",
                to="learn.classroom",
            ),
        ),
    ]
