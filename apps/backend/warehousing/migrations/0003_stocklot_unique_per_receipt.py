from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("warehousing", "0002_alter_inventorymovement_reversal_of"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="stocklot",
            constraint=models.UniqueConstraint(fields=("receipt",), name="unique_lot_per_receipt"),
        ),
    ]
