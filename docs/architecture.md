
# System Architecture

## 1. Architecture Overview

The Incident Management Platform demonstrates an end-to-end
DevOps workflow for deploying, managing and monitoring a
containerized FastAPI application on a self-managed Kubernetes
cluster hosted on AWS EC2.

Infrastructure is provisioned using Terraform, server configuration
is automated using Ansible, and application delivery is managed
through Jenkins.

```mermaid
flowchart TD
    DEV[Developer] --> GIT[GitHub Repository]

    subgraph LOCAL["Local Workstation"]
        TF[Terraform]
        ANS[Ansible]
        JEN[Jenkins CI/CD]
        KUB[kubectl]
    end

    GIT --> JEN
    JEN --> HUB[Docker Hub]

    subgraph AWS["AWS Cloud"]
        subgraph VPC["VPC - 10.0.0.0/16"]
            subgraph SUBNET["Public Subnet - 10.0.1.0/24"]

                subgraph CP["EC2 - Control Plane"]
                    API[Kubernetes API Server]
                    ETCD[etcd]
                    SCH[Scheduler]
                    CM[Controller Manager]
                end

                subgraph WK["EC2 - Worker Node"]
                    subgraph APP["Incident Management Namespace"]
                        SVC[FastAPI ClusterIP Service]
                        P1[FastAPI Pod 1]
                        P2[FastAPI Pod 2]
                        JOB[Alembic Migration Job]
                        DBS[PostgreSQL Service]
                        DB[PostgreSQL StatefulSet]
                        PVC[Persistent Volume Claim]
                        PV[Local Persistent Volume]

                        SVC --> P1
                        SVC --> P2
                        P1 --> DBS
                        P2 --> DBS
                        JOB --> DBS
                        DBS --> DB
                        DB --> PVC
                        PVC --> PV
                    end
                end
            end
        end
    end

    TF -->|Provision infrastructure| VPC
    ANS -->|Configure servers| CP
    ANS -->|Configure servers| WK
    JEN -->|SSH tunnel and RBAC| API
    KUB -->|SSH tunnel| API
    API -->|Manage workloads| WK
    HUB -->|Pull container images| P1
    HUB -->|Pull container images| P2
    HUB -->|Pull migration image| JOB
```

## 2. Infrastructure Architecture

- AWS VPC with CIDR 10.0.0.0/16.
- Public subnet with CIDR 10.0.1.0/24.
- Internet Gateway and public route table.
- Security group restricting SSH access to an authorized IP.
- Two Ubuntu EC2 t3.medium instances.
- One Kubernetes control-plane node.
- One Kubernetes worker node.
- Containerd container runtime.
- Calico container networking.
- Terraform-managed infrastructure lifecycle.
- Ansible-based server configuration and cluster bootstrap.

## 3. Application Architecture

The application consists of:

- FastAPI REST API for incident management.
- Two FastAPI replicas managed by a Kubernetes Deployment.
- PostgreSQL database managed by a StatefulSet.
- ClusterIP Services for internal communication.
- Local Persistent Volume and Persistent Volume Claim.
- Alembic database migrations executed through Kubernetes Jobs.
- Kubernetes ConfigMaps and Secrets.
- Startup, readiness and liveness probes.
- CPU and memory requests and limits.

## 4. CI/CD Pipeline Architecture

```mermaid
flowchart TD
    A[Developer pushes source code] --> B[GitHub Repository]
    B --> C[Manually triggered Jenkins build]
    C --> D[Checkout source code]
    D --> E[Run Pytest tests]
    E --> F{Tests passed?}

    F -->|No| X[Pipeline failed]
    F -->|Yes| G[Build Docker image]

    G --> H[Tag image with build number and Git SHA]
    H --> I[Publish image to Docker Hub]
    I --> J{Deployment enabled?}

    J -->|No| K[CI completed]
    J -->|Yes| L[Execute Alembic migration Job]

    L --> M{Migration successful?}
    M -->|No| X
    M -->|Yes| N[Update Kubernetes Deployment]

    N --> O[Monitor rolling update]
    O --> P{Rollout successful?}

    P -->|Yes| Q[Verify deployed image and workloads]
    P -->|No| R[Investigate deployment failure]

    Q --> S[Pipeline successful]
    R --> T[Manual rollback if required]
```

The Jenkins pipeline supports continuous integration independently
of the deployment environment.

Kubernetes deployment is controlled through the DEPLOY_TO_K8S
build parameter. Database migrations must complete successfully
before the application Deployment is updated.

## 5. Monitoring Architecture

```mermaid
flowchart LR
    subgraph APP["Application Namespace"]
        P1[FastAPI Pod 1]
        P2[FastAPI Pod 2]
        SVC[FastAPI Service]
        P1 --- SVC
        P2 --- SVC
    end

    subgraph MON["Monitoring Namespace"]
        SM[ServiceMonitor]
        OP[Prometheus Operator]
        PROM[Prometheus]
        GRAF[Grafana]
        CM[Dashboard ConfigMap]
        KSM[kube-state-metrics]
        NE[Node Exporter]

        SM --> OP
        OP -->|Configure scraping| PROM
        PROM -->|Scrape metrics| KSM
        PROM -->|Scrape metrics| NE
        GRAF -->|PromQL queries| PROM
        CM -->|Dashboard provisioning| GRAF
    end

    SM -->|Select Service| SVC
    PROM -->|Scrape /metrics| P1
    PROM -->|Scrape /metrics| P2
    USER[Operator] -->|Local port-forward| GRAF
```

The monitoring stack is deployed using the
kube-prometheus-stack Helm chart.

FastAPI exposes application metrics through the /metrics endpoint.
Prometheus discovers the application targets using a ServiceMonitor.

Grafana dashboards are provisioned through a Kubernetes ConfigMap
and display:

- Application scrape availability.
- Available application replicas.
- HTTP request rate.
- HTTP 5xx error percentage.
- P95 request latency.
- Requests grouped by HTTP status.
- Requests currently in progress.
- Container restart counts.

## 6. Security Architecture

- SSH access restricted through AWS security groups.
- Kubernetes API accessed through an SSH tunnel.
- Kubernetes API TLS certificate verification.
- Namespace-scoped Jenkins ServiceAccount and RBAC.
- Short-lived Kubernetes ServiceAccount tokens.
- Jenkins-managed registry and Kubernetes credentials.
- Kubernetes Secrets for database connection configuration.
- Non-root FastAPI containers.
- Disabled privilege escalation and dropped Linux capabilities.
- Sensitive local configuration excluded from Git.

## 7. Reliability and Recovery

The following recovery scenarios were implemented and tested:

- Automatic replacement of a deleted FastAPI Pod.
- PostgreSQL data persistence across Pod replacement.
- Failed rolling deployment caused by an invalid image tag.
- Manual rollback to the previously working application image.
- Restoration of healthy application replicas after rollback.
- Prometheus target discovery following Pod replacement.

## 8. Architectural Limitations

This project is a production-oriented learning environment,
not a production-ready high-availability platform.

- A single control-plane node is used.
- Both FastAPI replicas run on a single worker node.
- PostgreSQL uses node-local persistent storage.
- PostgreSQL data does not survive destruction of its underlying
  EC2 storage.
- Monitoring data is ephemeral.
- Alertmanager and default alerting rules are disabled.
- Application access is provided through local port-forwarding.
- Deployment rollback is manual.
- Database migrations are not automatically rolled back.
- Jenkins uses the host Docker socket in a trusted lab environment.
- Kubernetes Secrets are not an external secrets-management solution.
- AWS infrastructure is destroyed after practice sessions to
  minimize cloud costs.

