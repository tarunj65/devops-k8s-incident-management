
#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

CHART_VERSION="$(cat kubernetes/monitoring/chart-version.txt)"

helm repo add prometheus-community \
    https://prometheus-community.github.io/helm-charts

helm repo update

helm upgrade --install monitoring \
    prometheus-community/kube-prometheus-stack \
    --version "$CHART_VERSION" \
    --namespace monitoring \
    --create-namespace \
    --values kubernetes/monitoring/values.yaml \
    --wait \
    --timeout 15m

kubectl wait \
    --for=condition=Established \
    crd/servicemonitors.monitoring.coreos.com \
    --timeout=120s

kubectl apply \
    -f kubernetes/monitoring/fastapi-servicemonitor.yaml

echo "Provisioning FastAPI Grafana dashboard..."

kubectl create configmap fastapi-observability-dashboard \
    --from-file=kubernetes/monitoring/dashboards/fastapi-observability.json \
    --namespace monitoring \
    --dry-run=client -o yaml \
    | kubectl apply -f -

kubectl label configmap fastapi-observability-dashboard \
    grafana_dashboard=1 \
    --namespace monitoring \
    --overwrite

kubectl get pods -n monitoring

kubectl get servicemonitors -n monitoring

echo "Monitoring installation completed."

