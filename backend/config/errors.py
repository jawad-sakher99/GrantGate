from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from grants.rules import RuleViolation


def exception_handler(exc, context):
    """Every API error has the shape {"error": code, "message": text}."""
    if isinstance(exc, RuleViolation):
        return Response({"error": exc.code, "message": exc.message}, status=exc.status)
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    if isinstance(data, dict) and "detail" in data:
        detail = data["detail"]
        response.data = {"error": getattr(detail, "code", "error"), "message": str(detail)}
    elif isinstance(data, dict):  # field errors from a serializer
        message = " ".join(
            f"{field}: {' '.join(str(e) for e in errors) if isinstance(errors, list) else errors}"
            for field, errors in data.items()
        )
        response.data = {"error": "invalid", "message": message}
    return response
