"""Backfill Phase 2 permissions onto existing system roles (ADR-0012).

New organisations receive the permissions from
``organizations.permissions.SYSTEM_ROLES`` at creation. Organisations
created before Phase 2 hold persisted RolePermission rows, so this data
migration adds the Phase 2 catalogue permissions to each system role.

On PostgreSQL the role-permission table is FORCE RLS, so a migration
running without tenant context cannot see existing rows. RLS is
temporarily disabled on that one table for the duration of this
migration (owner-only DDL operation) and re-enabled immediately after;
tenant tables are never touched by application code in this state.
"""

from django.db import migrations

# system_key -> Phase 2 permissions to add (mirrors SYSTEM_ROLES)
NEW_PERMISSIONS = [
    "catalogue.view",
    "producer.view",
    "producer.manage",
    "production.view",
    "production.manage",
]

ROLE_PERMISSIONS = {
    "owner": NEW_PERMISSIONS,
    "administrator": NEW_PERMISSIONS,
    "manager": ["catalogue.view", "producer.view", "production.view"],
    "procurement_officer": ["catalogue.view", "producer.view"],
    "field_agent": NEW_PERMISSIONS,
    "warehouse_officer": ["catalogue.view"],
    "finance_officer": [],
    "logistics_officer": [],
    "analyst": ["catalogue.view", "producer.view", "production.view"],
    "general_member": ["catalogue.view", "producer.view", "production.view"],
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
        ("organizations", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(backfill, unbackfill),
    ]
