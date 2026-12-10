#!/bin/bash
# Load test against the running production stack, with k6 in a container on its network.
# Usage (repository root): bash tests/load/run.sh
set -euo pipefail
value() { grep "^$1=" .env | cut -d= -f2-; }
ip() { docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$1"; }

https_port=$(value HTTPS_PORT)
oidc_port=$(value OIDC_PORT)
# The script keeps the public "localhost" names and connects to the containers directly.
hosts="{\"localhost:${https_port}\":\"$(ip grantgate-proxy):443\",\"localhost:${oidc_port}\":\"$(ip grantgate-oidc):8080\"}"

MSYS_NO_PATHCONV=1 docker run --rm -i --name grantgate-k6 --network grantgate_default \
  -e BASE_URL="https://localhost:${https_port}" -e HOSTS="$hosts" \
  -e SEED_PASSWORD="$(value SEED_PASSWORD)" \
  grafana/k6 run - < tests/load/k6-script.js
