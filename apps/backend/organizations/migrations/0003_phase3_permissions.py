"""Backfill Phase 3 permissions onto existing system roles (ADR-0013).

Mirrors organizations/migrations/0002_phase3 pattern: on PostgreSQL the
role-permission table is FORCE RLS, so RLS is disabled on that one table
for the migration only and re-enabled immediately after.
"""

from django.db import migrations

NEW_PERMISSIONS = [
    "procurement.view",
    "procurement.manage",
    "aggregation.view",
    "aggregation.manage",
]

ROLE_PERMISSIONS = {
    "owner": NEW_PERMISSIONS,
    "administrator": NEW_PERMISSIONS,
    "manager": ["procurement.view", "aggregation.view"],
    "procurement_officer": ["procurement.view", "procurement.manage", "aggregation.view"],
    "field_agent": ["procurement.view", "aggregation.view", "aggregation.manage"],
    "warehouse_officer": ["aggregation.view"],
    "finance_officer": [],
    "logistics_officer": ["aggregation.view"],
    "analyst": ["procurement.view", "aggregation.view"],
    "general_member": ["procurement.view", "aggregation.view"],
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
            wanted = ROLE_PERMISSIONS.get(role.system_key or "", [])
            for permission in wanted:
                RolePermission.objects.get_or_create(
                    organisation_id=role.organisation_id,
                    role=role,
                    permission=permission,
                )

    _with_rls_disabled(schema_editor, run)


def unbackfill(apps, schema_editor):
    RolePermission = apps.get_model("organizations", "RolePermission")

    def run():
        RolePermission.objects.filter(permission__in=NEW_PERMISSIONS).delete()

    _with_rls_disabled(schema_editor, run)


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0002_phase2_permissions"),
    ]

    operations = [
        migrations.RunPython(backfill, unbackfill),
    ]
