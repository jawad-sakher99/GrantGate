import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from audit.models import AuditEntry
from grants import rules
from grants.services import screening, submission

pytestmark = pytest.mark.django_db

PDF = b"%PDF-1.4 invented"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture
def pi(make_user):
    return make_user("pi")


@pytest.fixture
def proposal(pi, open_call):
    return submission.submit(pi, open_call, title="T", abstract="A", requested_budget=1)


def upload(client, user, proposal, name="plan.pdf", content=PDF):
    client.force_login(user)
    return client.post(
        f"/api/proposals/{proposal.pk}/attachment", {"file": SimpleUploadedFile(name, content)}
    )


def test_pi_attaches_and_the_officer_downloads(client, pi, officer, proposal, media):
    assert upload(client, pi, proposal).json()["has_attachment"] is True

    client.force_login(officer)
    response = client.get(f"/api/proposals/{proposal.pk}/attachment")

    assert b"".join(response.streaming_content) == PDF
    assert response["Content-Disposition"] == f'attachment; filename="proposal-{proposal.pk}.pdf"'
    assert "plan" not in str(list(media.rglob("*.pdf")))
    assert AuditEntry.objects.filter(action="proposal.attached").exists()


@pytest.mark.parametrize(
    "name,content,error",
    [
        ("plan.docx", PDF, "not_a_pdf"),
        ("plan.pdf", b"<html>", "not_a_pdf"),
        ("plan.pdf", PDF + b"0" * rules.MAX_ATTACHMENT_BYTES, "file_too_large"),
    ],
)
def test_only_small_real_pdfs(client, pi, proposal, name, content, error):
    assert upload(client, pi, proposal, name, content).json()["error"] == error
    proposal.refresh_from_db()
    assert not proposal.attachment


def test_replacing_removes_the_old_file(
    client, pi, proposal, media, django_capture_on_commit_callbacks
):
    upload(client, pi, proposal)
    with django_capture_on_commit_callbacks(execute=True):
        upload(client, pi, proposal)

    assert len(list(media.rglob("*.pdf"))) == 1


def test_only_the_pi_attaches_and_only_before_screening(client, pi, officer, open_call, make_user):
    co, stranger = make_user("co"), make_user("stranger")
    proposal = submission.submit(
        pi, open_call, title="T", abstract="A", requested_budget=1, coinvestigators=[co.pk]
    )

    assert upload(client, co, proposal).json()["error"] == "not_the_pi"
    assert upload(client, stranger, proposal).status_code == 404
    client.force_login(stranger)
    assert client.get(f"/api/proposals/{proposal.pk}/attachment").status_code == 404

    screening.accept(officer, proposal.pk)
    assert upload(client, pi, proposal).json()["error"] == "invalid_state"
    assert client.post(f"/api/proposals/{proposal.pk}/attachment").json()["error"] == "no_file"
    assert client.get(f"/api/proposals/{proposal.pk}/attachment").status_code == 404
