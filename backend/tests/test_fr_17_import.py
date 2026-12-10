import pytest
from django.core.management import call_command

from accounts.models import Department, Role
from audit.models import AuditEntry

pytestmark = pytest.mark.django_db

CSV = (
    "email,department_code,department_name\n"
    "a@grantgate.test,CS,Computer Science\n"
    "ghost@grantgate.test,CS,Computer Science\n"
    "b@grantgate.test,D1,Renamed\n"
    "b@grantgate.test,,\n"
)


def test_fr_17_updates_skips_unknown_and_repeats_without_change(client, make_user):
    a, b = make_user("a"), make_user("b")
    client.force_login(make_user("admin", Role.ADMIN))

    def post():
        return client.post(
            "/api/admin/departments/import", {"csv": CSV}, content_type="application/json"
        ).json()

    first = post()
    entries = AuditEntry.objects.count()
    second = post()

    assert (first["updated_users"], first["changed_departments"]) == (1, 2)
    assert [row["line"] for row in first["skipped"]] == [3, 5]
    assert "ghost@grantgate.test" in first["skipped"][0]["reason"]
    a.refresh_from_db()
    assert a.department.code == "CS" and Department.objects.get(code="D1").name == "Renamed"
    assert b.email
    assert (second["updated_users"], second["changed_departments"]) == (0, 0)
    assert AuditEntry.objects.count() == entries


def test_bad_header_and_duplicate_name_change_nothing(client, make_user):
    make_user("a")
    client.force_login(make_user("admin", Role.ADMIN))
    url = "/api/admin/departments/import"

    bad = client.post(url, {"csv": "who,where\nx,y\n"}, content_type="application/json")
    clash = client.post(
        url,
        {"csv": "email,department_code,department_name\na@grantgate.test,NEW,D1\n"},
        content_type="application/json",
    )

    assert bad.json()["error"] == "bad_header"
    assert "already called" in clash.json()["skipped"][0]["reason"]
    assert not Department.objects.filter(code="NEW").exists()


def test_command_reads_a_file(tmp_path, make_user, capsys):
    make_user("a")
    file = tmp_path / "hr.csv"
    file.write_text("\ufeff" + CSV, encoding="utf-8")

    call_command("import_departments", str(file))

    assert "users updated: 1" in capsys.readouterr().out
