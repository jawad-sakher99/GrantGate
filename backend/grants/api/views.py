from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from accounts.models import Role, User
from accounts.permissions import roles
from grants import rules
from grants.models import Assignment, Call
from grants.services import assignment as assignment_service
from grants.services import calls as call_service
from grants.services import decision as decision_service
from grants.services import imports, reports, screening, submission
from grants.services import reviews as review_service

from .serializers import (
    AssignInput,
    AssignmentForOfficer,
    CallInput,
    CallOutput,
    DecisionInput,
    ImportInput,
    PersonOutput,
    PiReviewOutput,
    ProposalInput,
    ProposalOutput,
    ReturnInput,
    ReviewInput,
    ReviewTask,
)


def validated(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


@api_view(["GET", "POST"])
@permission_classes([roles(POST=(Role.OFFICER,))])
def calls(request):
    if request.method == "POST":
        call = call_service.open_call(request.user, **validated(CallInput, request))
        return Response(CallOutput(call).data, status=201)
    return Response(CallOutput(Call.objects.order_by("-deadline", "-id"), many=True).data)


@api_view(["GET"])
def call_detail(request, pk):
    return Response(CallOutput(get_object_or_404(Call, pk=pk)).data)


def proposal_data(request, proposals, many=False):
    return ProposalOutput(proposals, many=many, context={"request": request}).data


def visible(request):
    return (
        submission.visible_proposals(request.user)
        .select_related("call", "pi__department")
        .prefetch_related("coinvestigators__user__department")
        .order_by("submitted_at", "id")
    )


@api_view(["GET", "POST"])
@permission_classes([roles(GET=(Role.OFFICER, Role.DEAN), POST=(Role.RESEARCHER,))])
def call_proposals(request, pk):
    call = get_object_or_404(Call, pk=pk)
    if request.method == "POST":
        proposal = submission.submit(request.user, call, **validated(ProposalInput, request))
        return Response(proposal_data(request, proposal), status=201)
    return Response(proposal_data(request, visible(request).filter(call=call), many=True))


@api_view(["GET"])
def proposals(request):
    queryset = visible(request)
    if request.query_params.get("mine"):
        queryset = queryset.filter(pi=request.user)
    return Response(proposal_data(request, queryset, many=True))


@api_view(["GET"])
def proposal_detail(request, pk):
    return Response(proposal_data(request, get_object_or_404(visible(request), pk=pk)))


@api_view(["GET", "POST"])
@permission_classes([roles(POST=(Role.RESEARCHER,))])
@parser_classes([MultiPartParser])
def attachment(request, pk):
    proposal = get_object_or_404(visible(request), pk=pk)
    if request.method == "POST":
        upload = request.FILES.get("file")
        if upload is None:
            raise rules.RuleViolation("no_file", "Choose a PDF file.")
        submission.attach(request.user, pk, upload)
        return Response(proposal_data(request, visible(request).get(pk=pk)), status=201)
    if not proposal.attachment:
        raise Http404
    return FileResponse(
        proposal.attachment.open("rb"),
        as_attachment=True,
        filename=f"proposal-{proposal.pk}.pdf",
        content_type="application/pdf",
    )


@api_view(["GET"])
@permission_classes([roles(GET=(Role.RESEARCHER,))])
def researchers(request):
    """For the co-investigator picker."""
    others = User.objects.filter(role=Role.RESEARCHER).exclude(pk=request.user.pk)
    return Response(
        PersonOutput(others.select_related("department").order_by("full_name"), many=True).data
    )


def acted_on(request, pk, action, **data):
    """Run a service on a proposal the caller can see; anything else is 404."""
    get_object_or_404(visible(request), pk=pk)
    action(request.user, pk, **data)
    return Response(proposal_data(request, visible(request).get(pk=pk)))


@api_view(["POST"])
@permission_classes([roles(POST=(Role.OFFICER,))])
def accept(request, pk):
    return acted_on(request, pk, screening.accept)


@api_view(["POST"])
@permission_classes([roles(POST=(Role.OFFICER,))])
def send_back(request, pk):
    return acted_on(request, pk, screening.send_back, **validated(ReturnInput, request))


@api_view(["POST"])
@permission_classes([roles(POST=(Role.RESEARCHER,))])
def resubmit(request, pk):
    return acted_on(request, pk, screening.resubmit, **validated(ProposalInput, request))


@api_view(["GET"])
@permission_classes([roles(GET=(Role.OFFICER,))])
def candidates(request, pk):
    proposal = get_object_or_404(visible(request), pk=pk)
    assignments = proposal.assignments.select_related("reviewer").order_by("id")
    return Response(
        {
            "reviewers_per_proposal": proposal.call.reviewers_per_proposal,
            "load_limit": proposal.call.load_limit,
            "assignments": AssignmentForOfficer(assignments, many=True).data,
            "candidates": assignment_service.candidates(proposal),
        }
    )


@api_view(["POST"])
@permission_classes([roles(POST=(Role.OFFICER,))])
def assignments(request, pk):
    get_object_or_404(visible(request), pk=pk)
    created = assignment_service.assign(
        request.user, pk, validated(AssignInput, request)["reviewer"]
    )
    return Response(AssignmentForOfficer(created).data, status=201)


@api_view(["GET"])
def my_assignments(request):
    mine = (
        Assignment.objects.filter(reviewer=request.user, status__in=Assignment.ACTIVE)
        .select_related("proposal")
        .order_by("due_date", "id")
    )
    return Response(ReviewTask(mine, many=True).data)


@api_view(["GET", "PUT"])
@permission_classes([roles(GET=(Role.RESEARCHER,), PUT=(Role.RESEARCHER,))])
def review(request, pk):
    get_object_or_404(Assignment, pk=pk)
    if request.method == "PUT":
        data = validated(ReviewInput, request)
        return Response(ReviewTask(review_service.submit_review(request.user, pk, **data)).data)
    return Response(ReviewTask(review_service.own_assignment(request.user, pk)).data)


@api_view(["POST"])
@permission_classes([roles(POST=(Role.OFFICER,))])
def cancel_assignment(request, pk):
    get_object_or_404(Assignment, pk=pk)
    return Response(AssignmentForOfficer(assignment_service.cancel_overdue(request.user, pk)).data)


@api_view(["GET", "POST"])
@permission_classes([roles(GET=(Role.DEAN,), POST=(Role.DEAN,))])
def decide(request, pk):
    get_object_or_404(Call, pk=pk)
    if request.method == "POST":
        decision_service.decide(request.user, pk, validated(DecisionInput, request).get("awards"))
    return Response(decision_service.preview(Call.objects.get(pk=pk)))


@api_view(["GET"])
@permission_classes([roles(GET=(Role.RESEARCHER,))])
def proposal_reviews(request, pk):
    proposal = get_object_or_404(visible(request), pk=pk)
    reviews = review_service.reviews_for_pi(request.user, proposal)
    return Response(PiReviewOutput(reviews, many=True).data)


@api_view(["GET"])
@permission_classes([roles(GET=(Role.OFFICER, Role.DEAN))])
def call_report(request, pk):
    return Response(reports.call_report(get_object_or_404(Call, pk=pk)))


@api_view(["POST"])
@permission_classes([roles(POST=(Role.ADMIN,))])
def import_departments(request):
    text = validated(ImportInput, request)["csv"]
    return Response(imports.import_departments(request.user, text))
