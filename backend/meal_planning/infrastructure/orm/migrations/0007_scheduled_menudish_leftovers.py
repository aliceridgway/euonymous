# Generated manually for leftovers flag on meal–dish links.

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("meal_planning_infra_orm", "0006_shopping_lists"),
    ]

    operations = [
        migrations.AddField(
            model_name="scheduledmealdish",
            name="leftovers",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="menumealdish",
            name="leftovers",
            field=models.BooleanField(default=False),
        ),
    ]
