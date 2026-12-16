"""Backfill Phase 4 permissions onto existing system roles (ADR-0014)."""

from django.db import migrations

NEW_PERMISSIONS = [
    "inventory.view",
    "inventory.manage",
    "inventory.adjust",
    "warehouse.view",
    "warehouse.manage",
]

ROLE_PERMISSIONS = {
    "owner": NEW_PERMISSIONS,
    "administrator": NEW_PERMISSIONS,
    "manager": ["inventory.view", "inventory.adjust", "warehouse.view", "warehouse.manage"],
    "warehouse_officer": ["inventory.view", "inventory.manage", "warehouse.view"],
    "logistics_officer": ["inventory.view"],
    "analyst": ["inventory.view"],
    "general_member": ["inventory.view"],
    "finance_officer": [],
    "procurement_officer": [],
    "field_agent": [],
}

TABLE = "organizations_rolepermission"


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


def backfill(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        for role in Role.objects.all().iterator():
            for permission in ROLE_PERMISSIONS.get(role.system_key or "", []):
                RolePermission.objects.get_or_create(
                    organisation_id=role.organisation_id, role=role, permission=permission
                )

    _with_rls_disabled(schema_editor, run)


def unbackfill(apps, schema_editor):
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        RolePermission.objects.filter(permission__in=NEW_PERMISSIONS).delete()

    _with_rls_disabled(schema_editor, run)


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0003_phase3_permissions"),
    ]

    operations = [
        migrations.RunPython(backfill, unbackfill),
    ]
