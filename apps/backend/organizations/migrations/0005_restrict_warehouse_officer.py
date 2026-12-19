"""Remove Phase 4 warehouse permissions from warehouse_officer.

The Phase 6 role boundary intentionally leaves warehouse_officer with
catalogue.view and aggregation.view only. Update existing organisation
system-role rows as well as the SYSTEM_ROLES template.
"""

from django.db import migrations

TABLE = "organizations_rolepermission"
ALLOWED = {"catalogue.view", "aggregation.view"}
REMOVED = {"member.list", "inventory.view", "inventory.manage", "warehouse.view"}


def _with_rls_disabled(schema_editor, fn):
    if schema_editor.connection.vendor != "postgresql":
        fn()
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"ALTER TABLE {TABLE} DISABLE ROW LEVEL SECURITY")
    try:
        fn()
    finally:
        with schema_editor.connection.cursor() as cursor:
            cursor.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {TABLE} FORCE ROW LEVEL SECURITY")


def restrict_warehouse_officer(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        role_ids = Role.objects.filter(system_key="warehouse_officer").values_list("id", flat=True)
        RolePermission.objects.filter(role_id__in=role_ids).exclude(
            permission__in=ALLOWED
        ).delete()

    _with_rls_disabled(schema_editor, run)


def restore_warehouse_officer_permissions(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        for role in Role.objects.filter(system_key="warehouse_officer").iterator():
            for permission in REMOVED:
                RolePermission.objects.get_or_create(
                    organisation_id=role.organisation_id,
                    role_id=role.pk,
                    permission=permission,
                )

    _with_rls_disabled(schema_editor, run)


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0004_phase4_permissions"),
    ]

    operations = [
        migrations.RunPython(
            restrict_warehouse_officer,
            restore_warehouse_officer_permissions,
        ),
    ]
