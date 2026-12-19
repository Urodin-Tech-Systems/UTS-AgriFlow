"""Restore day-to-day stock handling permissions to warehouse officers.

Warehouse officers may receive, issue and transfer stock. Stock adjustments
and warehouse configuration remain manager-controlled.
"""

from django.db import migrations

RESTORED = {
    "inventory.view",
    "inventory.manage",
    "warehouse.view",
}


def restore_permissions(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        for role in Role.objects.filter(system_key="warehouse_officer").iterator():
            for permission in RESTORED:
                RolePermission.objects.get_or_create(
                    organisation_id=role.organisation_id,
                    role_id=role.pk,
                    permission=permission,
                )

    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cursor:
            cursor.execute("ALTER TABLE organizations_rolepermission DISABLE ROW LEVEL SECURITY")
        try:
            run()
        finally:
            with schema_editor.connection.cursor() as cursor:
                cursor.execute("ALTER TABLE organizations_rolepermission ENABLE ROW LEVEL SECURITY")
                cursor.execute("ALTER TABLE organizations_rolepermission FORCE ROW LEVEL SECURITY")
    else:
        run()


def remove_restored_permissions(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        role_ids = Role.objects.filter(system_key="warehouse_officer").values_list("id", flat=True)
        RolePermission.objects.filter(role_id__in=role_ids, permission__in=RESTORED).delete()

    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cursor:
            cursor.execute("ALTER TABLE organizations_rolepermission DISABLE ROW LEVEL SECURITY")
        try:
            run()
        finally:
            with schema_editor.connection.cursor() as cursor:
                cursor.execute("ALTER TABLE organizations_rolepermission ENABLE ROW LEVEL SECURITY")
                cursor.execute("ALTER TABLE organizations_rolepermission FORCE ROW LEVEL SECURITY")
    else:
        run()


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0005_restrict_warehouse_officer"),
    ]

    operations = [
        migrations.RunPython(restore_permissions, remove_restored_permissions),
    ]
