import pytest
from django.urls import path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.models import Department, Role, User
from accounts.permissions import roles


@api_view(["GET", "POST"])
@permission_classes([roles(POST=("officer",))])
def officer_post_view(request):
    return Response({})


urlpatterns = [path("probe", officer_post_view)]


@pytest.mark.urls(__name__)
@pytest.mark.django_db
def test_ac_01_3_researcher_on_officer_endpoint_gets_403(client):
    department = Department.objects.create(code="D1", name="One")
    researcher = User.objects.create_user(
        "r@grantgate.test", full_name="R", role=Role.RESEARCHER, department=department
    )
    client.force_login(researcher)

    response = client.post("/probe")

    assert response.status_code == 403
    assert response.json()["error"] == "permission_denied"
    assert client.get("/probe").status_code == 200
    assert client.head("/probe").status_code == 200
