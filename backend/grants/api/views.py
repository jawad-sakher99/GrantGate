from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.models import Role
from accounts.permissions import roles
from grants.models import Call
from grants.services import calls as call_service

from .serializers import CallInput, CallOutput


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
