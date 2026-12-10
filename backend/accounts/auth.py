import time
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import SuspiciousOperation
from mozilla_django_oidc.auth import OIDCAuthenticationBackend
from rest_framework.authentication import SessionAuthentication


class GrantGateOIDCBackend(OIDCAuthenticationBackend):
    """Signs in users that already exist in GrantGate; it never creates one."""

    def verify_token(self, token, **kwargs):
        # The library checks signature and nonce; issuer, audience and expiry are checked here.
        payload = super().verify_token(token, **kwargs)
        audience = payload.get("aud") or []
        if isinstance(audience, str):
            audience = [audience]
        if (
            payload.get("iss") != settings.OIDC_OP_ISSUER
            or settings.OIDC_RP_CLIENT_ID not in audience
            or payload.get("exp", 0) <= time.time()
        ):
            raise SuspiciousOperation("ID token issuer, audience or expiry is invalid.")
        return payload

    def filter_users_by_claims(self, claims):
        nobody = self.UserModel.objects.none()
        sub = claims.get("sub")
        if not sub:
            return nobody
        bound = self.UserModel.objects.filter(oidc_sub=sub)
        if bound.exists():
            return bound
        email = claims.get("email")
        if not email or claims.get("email_verified") is not True:
            return nobody
        # First sign-in: only a user that is not yet bound to another identity.
        return self.UserModel.objects.filter(email__iexact=email, oidc_sub__isnull=True)

    def update_user(self, user, claims):
        if user.oidc_sub is None:
            user.oidc_sub = claims["sub"]
            user.save(update_fields=["oidc_sub"])
        return user


def provider_logout(request):
    """Also end the session at the identity provider."""
    query = {"post_logout_redirect_uri": request.build_absolute_uri("/")}
    id_token = request.session.get("oidc_id_token")
    if id_token:
        query["id_token_hint"] = id_token
    return f"{settings.OIDC_OP_LOGOUT_ENDPOINT}?{urlencode(query)}"


class SessionAuth(SessionAuthentication):
    def authenticate_header(self, request):
        return "Session"  # makes DRF answer 401, not 403, when nobody is signed in
