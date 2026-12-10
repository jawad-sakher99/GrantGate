from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.models import Role, User
from accounts.permissions import roles
from grants.models import Call
from grants.services import calls as call_service
from grants.services import submission

from .serializers import CallInput, CallOutput, PersonOutput, ProposalInput, ProposalOutput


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


@api_view(["GET"])
@permission_classes([roles(GET=(Role.RESEARCHER,))])
def researchers(request):
    """For the co-investigator picker."""
    others = User.objects.filter(role=Role.RESEARCHER).exclude(pk=request.user.pk)
    return Response(
        PersonOutput(others.select_related("department").order_by("full_name"), many=True).data
    )
