"""Merge the independent Phase 5 and Phase 6 organisation migration branches."""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0006_emaildomain_rls"),
        ("organizations", "0006_restore_warehouse_officer_operations"),
    ]

    operations = []
