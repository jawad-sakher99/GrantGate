import json
import time
from datetime import UTC, date, datetime

import pytest
from django.core.exceptions import SuspiciousOperation
from django.core.management import call_command
from django.db import IntegrityError
from mozilla_django_oidc.auth import OIDCAuthenticationBackend

from accounts.auth import GrantGateOIDCBackend
from accounts.models import Role, User
from grants import clock, config

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed", accounts_only=True)
    call_command("seed", accounts_only=True)  # running twice must change nothing
    return User.objects.get(email="researcher001@grantgate.test")


def test_ac_01_1_first_sign_in_gives_one_role_and_one_department(client, seeded):
    backend = GrantGateOIDCBackend()
    claims = {"sub": "abc", "email": seeded.email, "email_verified": True}
    user = backend.update_user(backend.filter_users_by_claims(claims).get(), claims)
    client.force_login(user)

    body = client.get("/api/me").json()

    assert body["role"] == "researcher"
    assert body["department"]["code"] == "D03"
    # From then on the subject identifies the user, and no other subject can take it over.
    assert backend.filter_users_by_claims({"sub": "abc"}).get() == user
    assert not backend.filter_users_by_claims({**claims, "sub": "other"}).exists()


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "x", "email": "stranger@grantgate.test", "email_verified": True},
        {"sub": "x", "email": "researcher001@grantgate.test", "email_verified": False},
        {"email": "researcher001@grantgate.test", "email_verified": True},
    ],
)
def test_unknown_or_unverified_identity_is_not_signed_in(seeded, claims):
    assert not GrantGateOIDCBackend().filter_users_by_claims(claims).exists()


def test_ac_01_2_no_session_gets_401_and_stores_nothing(client):
    response = client.get("/api/me")

    assert response.status_code == 401
    assert response.json()["error"] == "not_authenticated"
    assert not User.objects.exists()
    assert not client.session.keys()


@pytest.mark.parametrize("bad", [{"iss": "http://evil.test"}, {"aud": "another"}, {"exp": 1}])
def test_id_token_with_wrong_issuer_audience_or_expiry_is_rejected(monkeypatch, settings, bad):
    good = {"iss": settings.OIDC_OP_ISSUER, "aud": "grantgate", "exp": time.time() + 60}
    backend = GrantGateOIDCBackend()
    monkeypatch.setattr(OIDCAuthenticationBackend, "verify_token", lambda *a, **k: good)
    assert backend.verify_token(b"t") == good

    monkeypatch.setattr(OIDCAuthenticationBackend, "verify_token", lambda *a, **k: good | bad)
    with pytest.raises(SuspiciousOperation):
        backend.verify_token(b"t")


def test_database_requires_a_department_except_for_admin():
    with pytest.raises(IntegrityError):
        User.objects.create_user("x@grantgate.test", full_name="X", role=Role.OFFICER)


def test_logout_also_ends_the_provider_session(client, seeded, settings):
    client.force_login(seeded)

    response = client.post("/oidc/logout/")

    assert response.url.startswith(settings.OIDC_OP_LOGOUT_ENDPOINT)


def test_call_rules_file_is_loaded(settings):
    assert config.load_call_rules() == json.loads(settings.CALL_RULES_PATH.read_text())


def test_today_is_the_amman_date(monkeypatch):
    monkeypatch.setattr(
        "django.utils.timezone.now", lambda: datetime(2026, 1, 1, 22, 30, tzinfo=UTC)
    )
    assert clock.today() == date(2026, 1, 2)


def test_run_reminders_runs_once():
    call_command("run_reminders", once=True)
