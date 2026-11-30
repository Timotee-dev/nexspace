"""UNIMED's Computer Science and Information Technology are one department: rename it and let students
pick either course of study. URLs (the slug) stay the same."""
from django.db import migrations

NEW_NAME = "Computer Science and Information Technology"
PROGRAMMES = "Computer Science\nInformation Technology"


def forwards(apps, schema_editor):
    Department = apps.get_model("academics", "Department")
    Space = apps.get_model("spaces", "Space")
    for dept in Department.objects.filter(name__iexact="Computer Science"):
        dept.name = NEW_NAME
        if not dept.programmes:
            dept.programmes = PROGRAMMES
        dept.save(update_fields=["name", "programmes"])
        Space.objects.filter(department=dept, kind="department", name__iexact="Computer Science").update(name=NEW_NAME)


class Migration(migrations.Migration):
    dependencies = [
        ("academics", "0003_department_programmes"),
        ("spaces", "0003_space_category"),
    ]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
