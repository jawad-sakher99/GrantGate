from rest_framework.permissions import IsAuthenticated


def roles(**by_method):
    """Limit methods to roles, e.g. roles(POST=("officer",)). Other methods need a session only."""

    class HasRole(IsAuthenticated):
        def has_permission(self, request, view):
            if not super().has_permission(request, view):
                return False
            allowed = by_method.get("GET" if request.method == "HEAD" else request.method)
            return allowed is None or request.user.role in allowed

    return HasRole
