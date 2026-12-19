"""Enable tenant RLS on organisation email-domain ownership records."""
from django.db import migrations

TABLE = "organizations_emaildomain"
ORG = "NULLIF(current_setting('app.current_org', true), '')::uuid"


def enable_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
        cursor.execute(f"ALTER TABLE {TABLE} FORCE ROW LEVEL SECURITY")
        cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {TABLE}")
        cursor.execute(
            f"CREATE POLICY tenant_isolation ON {TABLE} "
            f"USING (organisation_id = {ORG}) WITH CHECK (organisation_id = {ORG})"
        )
        cursor.execute(
            "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agriflow_app') "
            f"THEN GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLE} TO agriflow_app; "
            "END IF; END $$"
        )


def disable_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {TABLE}")
        cursor.execute(f"ALTER TABLE {TABLE} DISABLE ROW LEVEL SECURITY")


class Migration(migrations.Migration):
    dependencies = [("organizations", "0005_emaildomain")]
    operations = [migrations.RunPython(enable_rls, disable_rls)]
