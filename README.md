
# End-to-End DevOps Kubernetes Incident Management Platform

![AWS](https://img.shields.io/badge/AWS-EC2-FF9900)
![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA)
![Ansible](https://img.shields.io/badge/Ansible-Automation-EE0000)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Orchestration-326CE5)
![Docker](https://img.shields.io/badge/Docker-Containers-2496ED)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939)
![Prometheus](https://img.shields.io/badge/Prometheus-Monitoring-E6522C)
![Grafana](https://img.shields.io/badge/Grafana-Observability-F46800)

## Project Overview

An end-to-end DevOps portfolio project demonstrating the
provisioning, deployment, automation, monitoring and recovery
of a containerized Incident Management REST API on a
self-managed Kubernetes cluster hosted on AWS EC2.

The project implements the complete application delivery
lifecycle, from infrastructure provisioning and configuration
management to automated testing, container image publishing,
Kubernetes deployment and application observability.

It also demonstrates practical troubleshooting through
controlled deployment failures, Kubernetes self-healing
and application rollback.

## Project Objectives

- Provision cloud infrastructure using Infrastructure as Code.
- Automate Linux server configuration using Ansible.
- Build a self-managed Kubernetes cluster on AWS EC2.
- Containerize and deploy a database-backed REST API.
- Implement an end-to-end Jenkins CI/CD pipeline.
- Manage database migrations and persistent storage.
- Monitor application and infrastructure metrics.
- Validate deployment reliability and recovery mechanisms.
- Implement security-conscious infrastructure practices.
- Minimize cloud costs through infrastructure lifecycle management.

## Key Features

- FastAPI-based Incident Management REST API.
- PostgreSQL database with SQLAlchemy ORM.
- Alembic database schema migrations.
- 14 automated application tests.
- Docker-based application packaging.
- Terraform-managed AWS infrastructure.
- Ansible-based Kubernetes node configuration.
- Two-node Kubernetes cluster using kubeadm.
- Kubernetes Deployment with two application replicas.
- PostgreSQL StatefulSet with persistent local storage.
- Parameterized Jenkins CI/CD pipeline.
- Versioned Docker images published to Docker Hub.
- Prometheus application and infrastructure monitoring.
- Automated Grafana dashboard provisioning.
- Kubernetes health probes and resource constraints.
- Namespace-scoped Jenkins RBAC.
- Tested self-healing and manual deployment rollback.

## System Architecture

```mermaid
flowchart TD
    DEV[Developer] --> GIT[GitHub]
    GIT --> JEN[Jenkins CI/CD]
    JEN --> HUB[Docker Hub]

    TF[Terraform] --> AWS[AWS Infrastructure]
    ANS[Ansible] --> K8S

    subgraph AWS["AWS VPC"]
        subgraph K8S["Self-managed Kubernetes Cluster"]
            CP[EC2 Control Plane]

            subgraph WK["EC2 Worker Node"]
                SVC[FastAPI Service]
                P1[FastAPI Replica 1]
                P2[FastAPI Replica 2]
                DB[PostgreSQL StatefulSet]
                PV[Persistent Storage]
                JOB[Alembic Migration Job]

                SVC --> P1
                SVC --> P2
                P1 --> DB
                P2 --> DB
                JOB --> DB
                DB --> PV
            end

            subgraph MON["Monitoring"]
                PROM[Prometheus]
                GRAF[Grafana]
                GRAF --> PROM
            end

            CP --> WK
            PROM --> P1
            PROM --> P2
        end
    end

    JEN -->|SSH tunnel and RBAC| CP
    HUB --> P1
    HUB --> P2
    HUB --> JOB
```

For detailed infrastructure, CI/CD and monitoring architecture,
see [Architecture Documentation](docs/architecture.md).

## Technology Stack

| Category | Technologies |
|---|---|
| Cloud Infrastructure | AWS EC2, VPC, Security Groups, EBS |
| Infrastructure as Code | Terraform |
| Configuration Management | Ansible |
| Operating System | Ubuntu 24.04 LTS |
| Containerization | Docker, Docker Compose |
| Container Runtime | containerd |
| Container Orchestration | Kubernetes, kubeadm |
| Container Networking | Calico |
| CI/CD | Jenkins |
| Container Registry | Docker Hub |
| Application | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Database Migrations | Alembic |
| Testing | Pytest |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Kubernetes Package Management | Helm |
| Version Control | Git, GitHub |
| Automation | Bash, Python |

## Repository Structure

```text
devops-k8s-incident-management/
├── app/
│   ├── api/
│   ├── core/
│   ├── models/
│   ├── schemas/
│   └── main.py
├── ansible/
│   ├── inventory/
│   ├── playbooks/
│   └── ansible.cfg
├── docs/
│   ├── architecture.md
│   └── screenshots/
├── jenkins/
│   ├── Dockerfile
│   └── docker-compose.yaml
├── kubernetes/
│   ├── fastapi/
│   ├── jobs/
│   ├── monitoring/
│   ├── postgres/
│   ├── rbac/
│   ├── storage/
│   ├── configmap.yaml
│   └── namespace.yaml
├── migrations/
├── scripts/
├── terraform/
├── tests/
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── Jenkinsfile
├── requirements.txt
└── README.md
```

## Application Overview

The Incident Management API provides functionality for creating,
retrieving, updating and deleting IT incident records.

Each incident contains information such as its title, description,
category, priority, status and creation timestamp.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application information |
| GET | /incidents | Retrieve all incidents |
| POST | /incidents | Create an incident |
| GET | /incidents/{id} | Retrieve a specific incident |
| PUT | /incidents/{id} | Update an incident |
| DELETE | /incidents/{id} | Delete an incident |
| GET | /health/live | Application liveness |
| GET | /health/ready | Application and database readiness |
| GET | /metrics | Prometheus metrics |
| GET | /docs | Swagger API documentation |

## Infrastructure Provisioning

Terraform provisions the AWS infrastructure required to host
the Kubernetes cluster.

### AWS Resources

- Virtual Private Cloud: 10.0.0.0/16.
- Public subnet: 10.0.1.0/24.
- Internet Gateway.
- Public route table and subnet association.
- Security group with restricted SSH access.
- EC2 SSH key pair.
- Two Ubuntu t3.medium EC2 instances.
- 20 GiB gp3 root storage per instance.

The infrastructure is deployed in the AWS Mumbai region
(ap-south-1).

Terraform outputs provide the instance addresses required
for Ansible configuration and Kubernetes administration.

## Configuration Management

Ansible automates the preparation and configuration of the
Kubernetes nodes.

The playbooks perform the following operations:

1. Install required system packages.
2. Disable swap.
3. Configure required Linux kernel modules.
4. Configure networking and IP forwarding.
5. Install and configure containerd.
6. Install Kubernetes components.
7. Initialize the Kubernetes control plane.
8. Join the worker node to the cluster.
9. Prepare PostgreSQL local persistent storage.

Calico provides Kubernetes Pod networking.

## Kubernetes Deployment

The application is deployed in the incident-management namespace.

| Resource | Purpose |
|---|---|
| Deployment | Manage two FastAPI replicas |
| StatefulSet | Manage PostgreSQL |
| ClusterIP Service | Internal application and database communication |
| Headless Service | PostgreSQL StatefulSet network identity |
| ConfigMap | Non-sensitive application configuration |
| Secret | Database credentials and connection URL |
| StorageClass | Local persistent storage configuration |
| PersistentVolume | Node-local PostgreSQL storage |
| PersistentVolumeClaim | Database storage allocation |
| Job | Alembic database migrations |
| ServiceAccount | Jenkins deployment identity |
| Role and RoleBinding | Namespace-scoped deployment permissions |

### Reliability Configuration

- Two FastAPI replicas.
- RollingUpdate deployment strategy.
- Maximum unavailable replicas: 0.
- Maximum additional replicas during rollout: 1.
- Startup, readiness and liveness probes.
- CPU and memory requests and limits.
- Persistent PostgreSQL storage across Pod replacement.

## CI/CD Pipeline

The Jenkins pipeline automates application testing, image
building, publishing and optional Kubernetes deployment.

```mermaid
flowchart LR
    A[Checkout] --> B[Pytest]
    B --> C[Docker Build]
    C --> D[Docker Hub]
    D --> E{Deploy enabled?}
    E -->|No| F[CI Complete]
    E -->|Yes| G[Database Migration]
    G --> H[Kubernetes Deployment]
    H --> I[Rollout Verification]
```

### Pipeline Stages

1. Checkout source code from GitHub.
2. Execute automated Pytest tests.
3. Build the application Docker image.
4. Generate a versioned image tag.
5. Authenticate to Docker Hub using Jenkins credentials.
6. Publish the Docker image.
7. Execute an Alembic migration Job when deployment is enabled.
8. Update the Kubernetes Deployment.
9. Verify rollout completion and deployed image.
10. Clean temporary build resources.

Docker images follow this naming convention:

```text
ci-<build-number>-<git-short-sha>
```

The DEPLOY_TO_K8S build parameter allows CI builds to run
without requiring an active AWS Kubernetes cluster.

Deployment builds are manually triggered through Jenkins.

### Docker Hub Repository

[Incident Management API Images](https://hub.docker.com/r/tarunjuneja06/incident-management-api)

## Monitoring and Observability

The monitoring stack is deployed using Helm and the
kube-prometheus-stack chart.

### Monitoring Components

- Prometheus.
- Prometheus Operator.
- Grafana.
- Node Exporter.
- kube-state-metrics.
- FastAPI Prometheus instrumentation.
- Kubernetes ServiceMonitor.

Prometheus automatically discovers FastAPI metrics targets
through the ServiceMonitor resource.

The custom Grafana dashboard is stored as JSON in the
repository and provisioned through a Kubernetes ConfigMap.

### Application Metrics

| Metric | Purpose |
|---|---|
| Scrape availability | Verify Prometheus target accessibility |
| Available replicas | Monitor application replica availability |
| HTTP request rate | Measure incoming request traffic |
| HTTP 5xx error percentage | Identify server-side errors |
| P95 request latency | Monitor application response performance |
| Requests by HTTP status | Analyze response status distribution |
| Requests in progress | Observe concurrent request activity |
| Container restarts | Identify container instability |

## Failure Simulation and Recovery

Controlled failure scenarios were performed to validate
Kubernetes recovery behavior.

| Scenario | Result |
|---|---|
| FastAPI Pod deletion | Replacement Pod created automatically |
| PostgreSQL Pod deletion | Database records persisted |
| Invalid container image deployment | Image pull failure detected |
| Failed rolling deployment | Existing healthy replicas remained available |
| Manual deployment rollback | Previous working image restored |
| Application health verification | Successful |
| Prometheus target recovery | Successful |

The rollback test restored the original application image
and returned the Deployment to two available replicas.

## Security Implementation

- Restricted SSH ingress through AWS security groups.
- Kubernetes API access through an SSH tunnel.
- Kubernetes API TLS verification.
- Namespace-scoped Jenkins ServiceAccount and RBAC.
- Short-lived Kubernetes ServiceAccount tokens.
- Jenkins-managed deployment and registry credentials.
- Kubernetes Secrets for database configuration.
- Non-root application containers.
- Disabled privilege escalation.
- Dropped Linux container capabilities.
- CPU and memory resource constraints.
- Sensitive local files excluded from version control.
- Terraform state and saved plans excluded from Git.

## Deployment Guide

For step-by-step environment setup, infrastructure provisioning,
application deployment, CI/CD configuration and monitoring,
see the [Deployment Guide](docs/deployment-guide.md).

## Troubleshooting

For practical troubleshooting scenarios, diagnostic commands
and recovery procedures, see the
[Troubleshooting Guide](docs/troubleshooting.md).

## Implementation Screenshots

### 1. AWS Infrastructure

![AWS Infrastructure](docs/screenshots/01-aws-infrastructure.png)

### 2. Kubernetes Cluster

![Kubernetes Cluster](docs/screenshots/02-kubernetes-cluster.png)

### 3. FastAPI Swagger Documentation

![FastAPI Swagger](docs/screenshots/03-fastapi-swagger.png)

### 4. PostgreSQL Persistent Storage

![Persistent Storage](docs/screenshots/04-persistent-storage.png)

### 5. Successful Jenkins CI/CD Pipeline

![Jenkins Pipeline](docs/screenshots/05-jenkins-cicd.png)

### 6. Prometheus Application Targets

![Prometheus Targets](docs/screenshots/06-prometheus-targets.png)

### 7. Grafana Observability Dashboard

![Grafana Dashboard](docs/screenshots/07-grafana-dashboard.png)

### 8. Failed Deployment Simulation

![Failed Deployment](docs/screenshots/08-failed-deployment.png)

### 9. Successful Deployment Rollback

![Deployment Rollback](docs/screenshots/09-deployment-rollback.png)

## Architectural Limitations

This project is a production-oriented DevOps learning
environment rather than a production-ready platform.

- The Kubernetes cluster has a single control-plane node.
- Both application replicas run on one worker node.
- PostgreSQL uses node-local persistent storage.
- Database data does not survive destruction of its
  underlying EC2 storage.
- Monitoring data is ephemeral.
- Alertmanager and default alerting rules are disabled.
- Application access is provided through local port-forwarding.
- Application rollback is manual.
- Database migrations are not automatically rolled back.
- Jenkins uses the host Docker socket in a trusted lab environment.

## Future Enhancements

- Multi-node Kubernetes high availability.
- AWS EBS CSI driver or Amazon RDS integration.
- Ingress controller and HTTPS configuration.
- Horizontal Pod Autoscaling.
- Prometheus alerting and Alertmanager integration.
- Centralized application logging.
- Container vulnerability scanning.
- External secrets management.
- GitOps-based continuous deployment.
- Automated deployment rollback strategies.

## Infrastructure Cleanup

The AWS infrastructure is provisioned temporarily for
implementation and testing to minimize cloud costs.

After completing a practice session:

```bash
cd terraform
terraform plan -destroy
terraform destroy
terraform state list
```

The infrastructure was successfully destroyed after the final
implementation and recovery verification.

## Project Status

Core implementation and recovery testing completed.

The project demonstrates hands-on experience across the
application development, infrastructure automation, CI/CD,
container orchestration, monitoring and troubleshooting
stages of the DevOps lifecycle.

The repository includes infrastructure code, configuration
management playbooks, application source code, Kubernetes
manifests, pipeline configuration and implementation evidence.

## Author

Tarun

Computer Science Engineering Graduate

DevOps | Cloud Engineering | Infrastructure Automation

[GitHub Profile](https://github.com/tarunj65)

