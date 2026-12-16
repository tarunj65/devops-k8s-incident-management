
#!/usr/bin/env bash

set -euo pipefail

umask 077

export KUBECONFIG="$HOME/.kube/incident-lab-config"

OUTPUT="$HOME/.kube/incident-jenkins-config"

kubectl apply -f kubernetes/rbac/

python3 - "$OUTPUT" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

output = Path(sys.argv[1])

namespace = "incident-management"
service_account = "jenkins-deployer"

admin_config = json.loads(
    subprocess.check_output(
        [
            "kubectl", "config", "view",
            "--raw", "--minify", "--flatten",
            "-o", "json"
        ],
        text=True
    )
)

cluster = admin_config["clusters"][0]["cluster"]

token = subprocess.check_output(
    [
        "kubectl", "create", "token",
        service_account,
        "-n", namespace,
        "--duration=24h"
    ],
    text=True
).strip()

config = {
    "apiVersion": "v1",
    "kind": "Config",
    "clusters": [
        {
            "name": "incident-cluster",
            "cluster": cluster
        }
    ],
    "users": [
        {
            "name": service_account,
            "user": {
                "token": token
            }
        }
    ],
    "contexts": [
        {
            "name": "jenkins-context",
            "context": {
                "cluster": "incident-cluster",
                "user": service_account,
                "namespace": namespace
            }
        }
    ],
    "current-context": "jenkins-context"
}

output.touch(mode=0o600, exist_ok=True)
output.chmod(0o600)
output.write_text(json.dumps(config, indent=2))

print(f"Jenkins kubeconfig created: {output}")
PY

echo "Verifying Jenkins permissions..."

kubectl --kubeconfig="$OUTPUT" auth can-i \
    patch deployment/fastapi \
    -n incident-management

kubectl --kubeconfig="$OUTPUT" auth can-i \
    create jobs \
    -n incident-management

kubectl --kubeconfig="$OUTPUT" auth can-i \
    get secrets \
    -n incident-management

echo "Kubeconfig generation completed."

