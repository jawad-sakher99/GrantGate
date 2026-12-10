"""Print the local Keycloak realm, so its users always match the seed accounts."""

import json
import uuid

from django.core.management.base import BaseCommand

from grants import seed_data


def realm():
    users = []
    for name, _role, _department in seed_data.accounts():
        email = f"{name}@grantgate.test"
        users.append(
            {
                # Fixed, so recreating Keycloak keeps the bindings made at first sign-in.
                "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, email)),
                "username": name,
                "enabled": True,
                "email": email,
                "emailVerified": True,
                "firstName": name,
                "lastName": "Test",
                "credentials": [{"type": "password", "value": "${SEED_PASSWORD}"}],
            }
        )
    client = {
        "clientId": "grantgate",
        "enabled": True,
        "publicClient": False,
        "secret": "${OIDC_CLIENT_SECRET}",
        "standardFlowEnabled": True,
        "directAccessGrantsEnabled": False,
        "redirectUris": [
            "http://localhost:${WEB_PORT}/*",
            "http://localhost:${API_PORT}/*",
            "${PUBLIC_URL}/*",  # the HTTPS address of the production stack
        ],
        "attributes": {"post.logout.redirect.uris": "+", "pkce.code.challenge.method": "S256"},
    }
    return {"realm": "grantgate", "enabled": True, "clients": [client], "users": users}


class Command(BaseCommand):
    help = "Print the Keycloak realm JSON."

    def handle(self, *args, **options):
        self.stdout.write(json.dumps(realm(), indent=2))
