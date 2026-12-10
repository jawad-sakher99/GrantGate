from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.response import Response


@ensure_csrf_cookie
@api_view(["GET"])
def me(request):
    user = request.user
    department = user.department
    return Response(
        {
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "department": department and {"code": department.code, "name": department.name},
        }
    )
