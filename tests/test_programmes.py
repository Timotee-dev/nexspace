"""v0.25: Computer Science and Information Technology as one department with two courses of study;
own-level courses joined automatically; notification switches usable on phones."""
import importlib
from pathlib import Path

import pytest
from django.apps import apps as django_apps
from django.urls import reverse

from apps.academics.models import Course, Department
from apps.spaces.models import Space, SpaceMembership
from tests.conftest import PASSWORD

CSIT = "Computer Science\nInformation Technology"


@pytest.fixture
def csit(department):
    department.programmes = CSIT
    department.save()
    return department


def signup_data(department, **extra):
    data = {"account_type": "student", "full_name": "Ada Obi", "email": "ada@example.com",
            "department": department.pk, "level": 100, "password": PASSWORD, "confirm_password": PASSWORD}
    data.update(extra)
    return data


def test_rename_migration(db):
    module = importlib.import_module("apps.academics.migrations.0004_csc_and_it")
    dept = Department.objects.create(
        faculty=__import__("apps.academics.models", fromlist=["Faculty"]).Faculty.objects.create(
            university=__import__("apps.academics.models", fromlist=["University"]).University.objects.create(
                name="UNIMED", short_name="UNIMED", slug="unimed"), name="Computing", slug="computing"),
        name="Computer Science", code="CSC", slug="computer-science")
    Space.objects.create(department=dept, kind="department", name="Computer Science", slug="computer-science")
    module.forwards(django_apps, None)
    dept.refresh_from_db()
    assert dept.name == "Computer Science and Information Technology"
    assert dept.programme_list == ["Computer Science", "Information Technology"]
    assert dept.slug == "computer-science"  # links keep working
    assert Space.objects.get(kind="department").name == dept.name


def test_signup_needs_a_course_of_study(client, csit):
    page = client.get(reverse("accounts:signup")).content.decode()
    assert "Information Technology" in page and 'name="programme"' in page
    response = client.post(reverse("accounts:signup"), signup_data(csit))
    assert response.status_code == 200 and "Choose your course of study" in response.content.decode()
    client.post(reverse("accounts:signup"), signup_data(csit, programme="Information Technology"))
    from apps.accounts.models import User

    assert User.objects.get(email="ada@example.com").programme == "Information Technology"


def test_signup_rejects_made_up_programme(client, csit):
    response = client.post(reverse("accounts:signup"), signup_data(csit, programme="Medicine"))
    assert response.status_code == 200
    from apps.accounts.models import User

    assert not User.objects.filter(email="ada@example.com").exists()


def test_departments_without_programmes_dont_ask(client, department):
    assert 'name="programme"' not in client.get(reverse("accounts:signup")).content.decode()
    client.post(reverse("accounts:signup"), signup_data(department))
    from apps.accounts.models import User

    assert User.objects.get(email="ada@example.com").programme == ""


def test_onboarding_and_settings_ask_for_programme(client, make_user, csit):
    user = make_user(email="n@example.com", onboarded=False)
    client.force_login(user)
    url = reverse("accounts:onboarding") + "?step=level"
    assert "Information Technology" in client.get(url).content.decode()
    assert client.post(url, {"level": 300}).status_code == 200  # programme missing
    client.post(url, {"level": 300, "programme": "Computer Science"})
    user.refresh_from_db()
    assert user.programme == "Computer Science"
    user.onboarding_completed = True
    user.save()
    page = client.get(reverse("accounts:settings-profile")).content.decode()
    assert 'name="programme"' in page
    assert "Computer Science" in client.get(reverse("accounts:profile", args=[user.username])).content.decode()


def test_own_level_courses_are_compulsory(client, make_user, department):
    mine = Course.objects.create(department=department, code="CSC 301", title="Data", level=300, semester=1)
    other = Course.objects.create(department=department, code="CSC 201", title="Prog", level=200, semester=1)
    user = make_user(email="n@example.com", onboarded=False)
    client.force_login(user)
    page = client.get(reverse("accounts:onboarding") + "?step=spaces").content.decode()
    assert "You're in this one automatically" in page
    client.post(reverse("accounts:onboarding") + "?step=spaces", {})  # ticked nothing
    assert SpaceMembership.objects.filter(user=user, space=mine.space).exists()
    assert not SpaceMembership.objects.filter(user=user, space=other.space).exists()


def test_onboarding_says_when_level_has_no_courses(client, make_user, department):
    user = make_user(email="n@example.com", onboarded=False)
    client.force_login(user)
    assert "haven't been added yet" in client.get(reverse("accounts:onboarding") + "?step=spaces").content.decode()


def test_new_course_adds_students_of_that_level(make_user, department):
    a = make_user(email="a@example.com")             # 300 Level
    b = make_user(email="b@example.com", level=200)
    course = Course.objects.create(department=department, code="CSC 311", title="Networks", level=300, semester=1)
    members = set(SpaceMembership.objects.filter(space=course.space).values_list("user_id", flat=True))
    assert a.pk in members and b.pk not in members
    course.space.refresh_from_db()
    assert course.space.member_count == 1


def test_switches_are_sized_on_phones():
    css = (Path(__file__).resolve().parent.parent / "static/css/app.css").read_text()
    rule = css[css.index(".switch {"):css.index("}", css.index(".switch {"))]
    assert "display: inline-block" in rule
