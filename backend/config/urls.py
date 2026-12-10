from django.urls import include, path

from accounts.views import me

urlpatterns = [
    path("api/me", me),
    path("api/", include("grants.api.urls")),
    path("oidc/", include("mozilla_django_oidc.urls")),
]
