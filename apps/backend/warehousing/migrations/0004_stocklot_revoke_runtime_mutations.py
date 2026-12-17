from django.db import migrations


def revoke_stocklot_mutations(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agriflow_app') "
            "THEN GRANT SELECT, INSERT ON warehousing_stocklot TO agriflow_app; "
            "REVOKE UPDATE, DELETE ON warehousing_stocklot FROM agriflow_app; "
            # Referencing tables take FOR KEY SHARE locks on the lot during
            # insert, and PostgreSQL requires UPDATE on at least one column
            # for that row-lock clause. Grant UPDATE only on the non-business
            # timestamp; the trigger below still rejects every row update.
            "GRANT UPDATE (updated_at) ON warehousing_stocklot TO agriflow_app; "
            "END IF; END $$"
        )
        cursor.execute(
            "CREATE OR REPLACE FUNCTION warehousing_stocklot_immutable() "
            "RETURNS trigger LANGUAGE plpgsql AS $$ "
            "BEGIN RAISE EXCEPTION 'Stock lots are immutable after creation' "
            "USING ERRCODE = 'insufficient_privilege'; END; $$"
        )
        cursor.execute("DROP TRIGGER IF EXISTS stocklot_immutable ON warehousing_stocklot")
        cursor.execute(
            "CREATE TRIGGER stocklot_immutable BEFORE UPDATE OR DELETE "
            "ON warehousing_stocklot FOR EACH ROW "
            "EXECUTE FUNCTION warehousing_stocklot_immutable()"
        )


def restore_stocklot_mutations(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("DROP TRIGGER IF EXISTS stocklot_immutable ON warehousing_stocklot")
        cursor.execute("DROP FUNCTION IF EXISTS warehousing_stocklot_immutable()")
        cursor.execute(
            "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agriflow_app') "
            "THEN GRANT SELECT, INSERT, UPDATE, DELETE ON warehousing_stocklot TO agriflow_app; "
            "END IF; END $$"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("warehousing", "0003_stocklot_unique_per_receipt"),
    ]

    operations = [
        migrations.RunPython(revoke_stocklot_mutations, restore_stocklot_mutations),
    ]
