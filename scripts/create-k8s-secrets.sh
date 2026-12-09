
#!/usr/bin/env bash

set -euo pipefail

NAMESPACE="incident-management"

read -r -s -p "Enter PostgreSQL password: " POSTGRES_PASSWORD
echo

if [[ -z "$POSTGRES_PASSWORD" ]]; then
    echo "Error: Password cannot be empty."
    exit 1
fi

export POSTGRES_PASSWORD

python3 - <<'PY' | kubectl apply -f -
import os
import json
import base64
from urllib.parse import quote

password = os.environ["POSTGRES_PASSWORD"]
encoded_password = quote(password, safe="")

database_url = (
    f"postgresql+psycopg://incident_user:"
    f"{encoded_password}@postgres:5432/incident_db"
)

def encode(value):
    return base64.b64encode(value.encode()).decode()

secrets = {
    "apiVersion": "v1",
    "kind": "List",
    "items": [
        {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {
                "name": "incident-db-secret",
                "namespace": "incident-management"
            },
            "type": "Opaque",
            "data": {
                "POSTGRES_PASSWORD": encode(password)
            }
        },
        {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {
                "name": "incident-api-secret",
                "namespace": "incident-management"
            },
            "type": "Opaque",
            "data": {
                "DATABASE_URL": encode(database_url)
            }
        }
    ]
}

print(json.dumps(secrets))
PY

unset POSTGRES_PASSWORD

echo "Kubernetes Secrets configured successfully."

