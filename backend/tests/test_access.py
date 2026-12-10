"""NFR-03: every API endpoint refuses anonymous callers and the wrong role."""

import pytest
from django.urls import get_resolver

from accounts.models import Role

pytestmark = pytest.mark.django_db

# (method, url, roles that may call it; None means any signed-in user)
ENDPOINTS = [
    ("get", "/api/me", None),
    ("get", "/api/calls", None),
    ("post", "/api/calls", {Role.OFFICER}),
    ("get", "/api/calls/1", None),
    ("get", "/api/calls/1/proposals", {Role.OFFICER, Role.DEAN}),
    ("post", "/api/calls/1/proposals", {Role.RESEARCHER}),
    ("get", "/api/calls/1/decision", {Role.DEAN}),
    ("get", "/api/calls/1/report", {Role.OFFICER, Role.DEAN}),
    ("post", "/api/calls/1/decision", {Role.DEAN}),
    ("get", "/api/proposals", None),
    ("get", "/api/proposals/1", None),
    ("get", "/api/proposals/1/reviews", {Role.RESEARCHER}),
    ("get", "/api/proposals/1/attachment", None),
    ("post", "/api/proposals/1/attachment", {Role.RESEARCHER}),
    ("post", "/api/proposals/1/accept", {Role.OFFICER}),
    ("post", "/api/proposals/1/return", {Role.OFFICER}),
    ("post", "/api/proposals/1/resubmit", {Role.RESEARCHER}),
    ("get", "/api/researchers", {Role.RESEARCHER}),
    ("get", "/api/assignments", None),
    ("post", "/api/admin/departments/import", {Role.ADMIN}),
    ("post", "/api/assignments/1/cancel", {Role.OFFICER}),
    ("get", "/api/assignments/1/review", {Role.RESEARCHER}),
    ("put", "/api/assignments/1/review", {Role.RESEARCHER}),
    ("get", "/api/proposals/1/candidates", {Role.OFFICER}),
    ("post", "/api/proposals/1/assignments", {Role.OFFICER}),
]


@pytest.mark.parametrize("method,url,allowed", ENDPOINTS)
def test_anonymous_gets_401(client, method, url, allowed):
    assert getattr(client, method)(url).status_code == 401


@pytest.mark.parametrize(
    "method,url,role",
    [(m, u, r) for m, u, allowed in ENDPOINTS if allowed for r in Role.values if r not in allowed],
)
def test_wrong_role_gets_403(client, make_user, method, url, role):
    client.force_login(make_user("someone", role))
    assert getattr(client, method)(url).status_code == 403


def test_every_api_route_is_listed_above():
    def routes(patterns, prefix=""):
        for pattern in patterns:
            route = prefix + str(pattern.pattern)
            if hasattr(pattern, "url_patterns"):
                yield from routes(pattern.url_patterns, route)
            elif route.startswith("api/"):
                yield "/" + route

    listed = {url.replace("/1", "/<int:pk>", 1) for _, url, _ in ENDPOINTS}
    assert set(routes(get_resolver().url_patterns)) == listed
