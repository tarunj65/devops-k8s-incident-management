
#!/usr/bin/env python3

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

OUTPUT = (
    ROOT
    / "kubernetes"
    / "monitoring"
    / "dashboards"
    / "fastapi-observability.json"
)

DATASOURCE = {
    "type": "prometheus",
    "uid": "prometheus",
}

APP = 'namespace="incident-management",service="fastapi"'

panels = []


def add_panel(
    title,
    description,
    query,
    panel_type,
    unit,
    x,
    y,
    width,
    height,
    legend="",
):
    panel = {
        "id": len(panels) + 1,
        "title": title,
        "description": description,
        "type": panel_type,
        "datasource": DATASOURCE,
        "gridPos": {
            "x": x,
            "y": y,
            "w": width,
            "h": height,
        },
        "targets": [
            {
                "refId": "A",
                "datasource": DATASOURCE,
                "expr": query,
                "legendFormat": legend,
                "editorMode": "code",
                "instant": panel_type == "stat",
                "range": panel_type != "stat",
            }
        ],
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "decimals": 2,
            },
            "overrides": [],
        },
        "options": {},
    }

    if panel_type == "stat":
        panel["options"] = {
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "fields": "",
                "values": False,
            },
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "auto",
        }

    else:
        panel["options"] = {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": True,
            },
            "tooltip": {
                "mode": "multi",
                "sort": "none",
            },
        }

    panels.append(panel)
    return panel


# Panel 1: Prometheus scrape availability

availability = add_panel(
    "FastAPI Scrape Availability",
    "Percentage of discovered FastAPI targets "
    "that Prometheus can successfully scrape.",
    f"100 * avg(up{{{APP}}})",
    "stat", "percent",
    0, 0, 8, 4,
)

availability["fieldConfig"]["defaults"]["thresholds"] = {
    "mode": "absolute",
    "steps": [
        {"color": "red", "value": None},
        {"color": "orange", "value": 50},
        {"color": "green", "value": 100},
    ],
}


# Panel 2: Available replicas

replicas = add_panel(
    "Available Application Replicas",
    "Number of available FastAPI Deployment replicas.",
    'kube_deployment_status_replicas_available'
    '{namespace="incident-management",deployment="fastapi"}',
    "stat", "none",
    8, 0, 8, 4,
)

replicas["fieldConfig"]["defaults"]["decimals"] = 0

replicas["fieldConfig"]["defaults"]["thresholds"] = {
    "mode": "absolute",
    "steps": [
        {"color": "red", "value": None},
        {"color": "orange", "value": 1},
        {"color": "green", "value": 2},
    ],
}


# Panel 3: HTTP 5xx error rate

errors = add_panel(
    "HTTP Server Error Rate",
    "Percentage of observed HTTP requests "
    "returning 5xx responses over five minutes.",
    f'100 * (sum(rate(http_requests_total'
    f'{{{APP},status="5xx"}}[5m])) or vector(0)) '
    f'/ sum(rate(http_requests_total{{{APP}}}[5m]))',
    "stat", "percent",
    16, 0, 8, 4,
)

errors["fieldConfig"]["defaults"]["thresholds"] = {
    "mode": "absolute",
    "steps": [
        {"color": "green", "value": None},
        {"color": "orange", "value": 1},
        {"color": "red", "value": 5},
    ],
}


# Panel 4: HTTP request rate

add_panel(
    "HTTP Request Rate",
    "Average HTTP requests per second "
    "across FastAPI replicas.",
    f"sum(rate(http_requests_total{{{APP}}}[5m]))",
    "timeseries", "reqps",
    0, 4, 12, 8,
    "Requests/sec",
)


# Panel 5: P95 request latency

add_panel(
    "P95 Request Latency",
    "Estimated 95th percentile HTTP request duration.",
    f"histogram_quantile(0.95, sum by (le) "
    f"(rate(http_request_duration_highr_seconds_bucket"
    f"{{{APP}}}[5m])))",
    "timeseries", "s",
    12, 4, 12, 8,
    "P95 latency",
)


# Panel 6: Requests grouped by status

add_panel(
    "Requests by HTTP Status",
    "HTTP request rate grouped by response status class.",
    f"sum by (status) "
    f"(rate(http_requests_total{{{APP}}}[5m]))",
    "timeseries", "reqps",
    0, 12, 12, 8,
    "{{status}}",
)


# Panel 7: Concurrent requests

add_panel(
    "HTTP Requests in Progress",
    "Number of HTTP requests currently being processed.",
    f"sum(http_requests_inprogress{{{APP}}})",
    "timeseries", "none",
    12, 12, 12, 8,
    "Active requests",
)


# Panel 8: Container restarts

add_panel(
    "Container Restarts",
    "Cumulative container restart counts grouped by Pod.",
    'sum by (pod) (kube_pod_container_status_restarts_total'
    '{namespace="incident-management"})',
    "timeseries", "none",
    0, 20, 24, 7,
    "{{pod}}",
)


dashboard = {
    "id": None,
    "uid": "incident-management-observability",
    "title": "Incident Management API - Observability",
    "description": (
        "Application and Kubernetes workload monitoring "
        "for the Incident Management API."
    ),
    "tags": [
        "devops",
        "kubernetes",
        "fastapi",
        "prometheus",
    ],
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "refresh": "15s",
    "timezone": "browser",
    "time": {
        "from": "now-15m",
        "to": "now",
    },
    "templating": {"list": []},
    "annotations": {"list": []},
    "panels": panels,
}

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

OUTPUT.write_text(
    json.dumps(dashboard, indent=2) + "\n",
    encoding="utf-8",
)

print(f"Dashboard generated: {OUTPUT}")
print(f"Total panels: {len(panels)}")

