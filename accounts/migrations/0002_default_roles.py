from django.db import migrations

from accounts.constants import DEFAULT_ROLES


def create_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for role in DEFAULT_ROLES:
        Role.objects.update_or_create(code=role["code"], defaults={"label": role["label"], "rank": role["rank"]})


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]

    operations = [migrations.RunPython(create_roles, migrations.RunPython.noop)]
