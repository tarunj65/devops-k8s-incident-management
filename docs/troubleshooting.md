
# Troubleshooting and Recovery Guide

This document describes troubleshooting scenarios encountered
or deliberately simulated during the implementation of the
Incident Management Platform.

## 1. SSH Connection Timeout

### Symptoms

```text
ssh: connect to host <PUBLIC_IP> port 22: Connection timed out
```

### Diagnosis

- Verify the EC2 instance is running.
- Verify the instance public IP address.
- Check the AWS security group ingress rules.
- Check the authorized SSH source CIDR.
- Verify the subnet route table and Internet Gateway.

```bash
ssh -vvv -i ~/.ssh/devops-k8s-lab \
  ubuntu@PUBLIC_IP
```

### Root Cause

During infrastructure setup, the security group SSH source
CIDR did not match the workstation's current public IP address.

### Resolution

Update the Terraform security group configuration with
the authorized public IP address using a /32 CIDR.

```bash
terraform plan

terraform apply
```

### Verification

```bash
ssh -i ~/.ssh/devops-k8s-lab ubuntu@PUBLIC_IP

ansible k8s_cluster -m ping
```

## 2. Ansible Package Installation Failure

### Symptoms

Ansible failed while installing required system packages.

### Root Cause

The package name ca-certificates was misspelled in
the node preparation playbook.

### Resolution

Correct the package name in prepare-nodes.yml.

Execute the playbook again:

```bash
ansible-playbook playbooks/prepare-nodes.yml
```

### Verification

Confirm that the Ansible play recap reports zero failed tasks.

## 3. PostgreSQL Connection URL Failure

### Symptoms

The application could not connect to PostgreSQL using
the configured SQLAlchemy database URL.

### Root Cause

Special characters in the database password were not
URL-encoded, resulting in an incorrectly parsed connection URL.

### Resolution

Maintain separate raw and URL-encoded password values.

Generate the encoded value:

```bash
python3 -c 'from urllib.parse import quote; from getpass import getpass; print(quote(getpass("Password: "), safe=""))'
```

Use the raw password for PostgreSQL initialization and
the encoded password in the application connection URL.

### Verification

```bash
docker compose ps

docker compose logs --tail=50 api

docker compose exec api alembic current

curl -fsS http://localhost:8000/health/ready
```

A separate local database authentication failure was also
investigated. Connectivity and migration execution were
subsequently verified, although its exact root cause was
not conclusively established.

## 4. Jenkins Test Workspace Issue

### Symptoms

A Docker-based test container could not correctly access
the Jenkins workspace through a host bind mount.

### Root Cause

Jenkins was running inside a Docker container with a named
volume, while the Docker daemon resolved bind-mount paths
relative to the host filesystem.

### Resolution

Transfer the required source files into the temporary test
container using a tar stream instead of mounting the
Jenkins workspace directly.

```bash
tar -cf - app tests requirements.txt migrations alembic.ini \
  | docker run --rm -i python:3.12-slim \
      sh -c '
        set -eu
        mkdir -p /workspace
        tar -xf - -C /workspace
        cd /workspace
        pip install --no-cache-dir -r requirements.txt
        export DATABASE_URL="sqlite:///./test.db"
        python -m pytest -v
      '
```

### Verification

Confirm that the Jenkins Test stage completes successfully.

## 5. Jenkins Kubernetes API Connection Failure

### Symptoms

```text
The connection to the server 127.0.0.1:6443 was refused
```

The CI stages completed, but the Kubernetes deployment
stage could not communicate with the API server.

### Root Cause

The SSH tunnel providing local access to the Kubernetes
API server was disconnected.

### Diagnosis

```bash
ss -lntp | grep 6443

kubectl get nodes
```

### Resolution

Re-establish the SSH tunnel using the current control-plane
public and private IP addresses.

Verify the Jenkins kubeconfig is valid and that its
ServiceAccount token has not expired.

Trigger the pipeline again.

### Verification

- Kubernetes API connectivity restored.
- Database migration Job completed.
- FastAPI Deployment updated.
- Jenkins pipeline completed successfully.

## 6. Kubernetes Pod Self-Healing

### Objective

Verify that the Kubernetes Deployment controller automatically
replaces a deleted application Pod.

### Test Procedure

```bash
kubectl get pods -n incident-management -l app=fastapi
```

Select one application Pod:

```bash
POD_NAME=$(kubectl get pods \
  -n incident-management \
  -l app=fastapi \
  -o jsonpath='{.items[0].metadata.name}')
```

Delete the selected Pod:

```bash
kubectl delete pod "$POD_NAME" \
  -n incident-management
```

Observe recovery:

```bash
kubectl get pods \
  -n incident-management -l app=fastapi -w
```

### Verification

```bash
kubectl rollout status deployment/fastapi \
  -n incident-management --timeout=180s

kubectl get deployment fastapi \
  -n incident-management
```

### Result

The Deployment controller created a replacement Pod and
restored the desired number of application replicas.

This demonstrates Pod-level self-healing, not worker-node
high availability.

## 7. PostgreSQL Persistent Storage Verification

### Objective

Verify that database records survive PostgreSQL Pod replacement.

### Test Procedure

Create an incident using the FastAPI Swagger interface.

Verify the incident exists.

Delete the PostgreSQL Pod:

```bash
kubectl delete pod postgres-0 \
  -n incident-management
```

Wait for the StatefulSet to recover:

```bash
kubectl rollout status statefulset/postgres \
  -n incident-management --timeout=300s
```

Verify the storage resources:

```bash
kubectl get pv

kubectl get pvc -n incident-management
```

Re-establish the application port-forward if necessary
and retrieve the previously created incident.

### Result

The database records persisted because the replacement
PostgreSQL Pod reused its persistent volume.

The local persistent volume does not protect data against
destruction of the underlying EC2 storage.

## 8. Failed Kubernetes Rolling Deployment

### Objective

Validate deployment failure detection and application recovery.

### Save the Working Image

```bash
GOOD_IMAGE=$(kubectl get deployment fastapi \
  -n incident-management \
  -o jsonpath='{.spec.template.spec.containers[0].image}')

echo "$GOOD_IMAGE"
```

### Simulate a Failed Deployment

Run this test only in the controlled lab environment.

```bash
kubectl set image deployment/fastapi \
  fastapi=tarunjuneja06/incident-management-api:invalid-test-tag \
  -n incident-management
```

### Symptoms

```text
ErrImagePull
ImagePullBackOff
```

### Diagnosis

```bash
kubectl get pods -n incident-management

kubectl describe deployment fastapi \
  -n incident-management

kubectl get events -n incident-management \
  --sort-by=.metadata.creationTimestamp
```

Inspect the failing Pod:

```bash
kubectl describe pod FAILED_POD_NAME \
  -n incident-management
```

Check rollout status:

```bash
kubectl rollout status deployment/fastapi \
  -n incident-management --timeout=60s
```

### Root Cause

The Deployment referenced a container image tag that
did not exist in Docker Hub.

### Reliability Behavior

The Deployment uses the RollingUpdate strategy with:

- maxSurge: 1
- maxUnavailable: 0

The new Pod failed to start while the existing healthy
replicas remained available.

### Resolution

Restore the previous working Deployment revision:

```bash
kubectl rollout undo deployment/fastapi \
  -n incident-management

kubectl rollout status deployment/fastapi \
  -n incident-management --timeout=180s
```

### Verification

```bash
RESTORED_IMAGE=$(kubectl get deployment fastapi \
  -n incident-management \
  -o jsonpath='{.spec.template.spec.containers[0].image}')

if [ "$GOOD_IMAGE" = "$RESTORED_IMAGE" ]; then
    echo "Rollback verification: PASSED"
else
    echo "Rollback verification: FAILED"
fi
```

Inspect the workloads and deployment history:

```bash
kubectl get deployments,statefulsets,pods \
  -n incident-management

kubectl rollout history deployment/fastapi \
  -n incident-management
```

### Observed Result

- Original image: ci-5-0be86c2d
- Restored image: ci-5-0be86c2d
- Rollback verification: PASSED
- FastAPI replicas available: 2/2
- PostgreSQL replicas ready: 1/1
- Current application container restarts: 0

The image tag references the original Jenkins build commit
before the repository history was rewritten.

Application rollback does not automatically reverse
database schema migrations.

### Implementation Evidence

![Failed Deployment](screenshots/08-failed-deployment.png)

![Successful Rollback](screenshots/09-deployment-rollback.png)

## 9. Prometheus Target Discovery Troubleshooting

### Symptoms

FastAPI metrics are missing or a Prometheus target is DOWN.

### Diagnosis

Check the application Pods and Service:

```bash
kubectl get pods,svc -n incident-management

kubectl get svc fastapi \
  -n incident-management --show-labels
```

Check the ServiceMonitor:

```bash
kubectl get servicemonitor fastapi-monitor \
  -n monitoring -o yaml
```

Verify the following:

- ServiceMonitor namespace selector.
- Service label selector.
- Named Service port.
- Metrics endpoint path.
- Application Pod readiness.
- Prometheus target discovery configuration.

Check the metrics endpoint using an active port-forward:

```bash
curl -fsS http://localhost:8000/metrics
```

### Verification

Execute the PromQL query:

```promql
up{namespace="incident-management",service="fastapi"}
```

Both current application targets should return 1.

After Pod replacement, Prometheus should discover the
replacement target automatically.

## 10. Accidental Terraform Plan Commit

### Incident

A Terraform saved plan was accidentally committed to the
public GitHub repository.

An additional unintended local file was also identified
during the repository review.

### Risk

Terraform plan files may contain infrastructure details,
resource attributes and sensitive variable values.

Deleting a file from the latest commit does not remove
its historical versions.

### Resolution

- Backed up uncommitted documentation and screenshots.
- Inspected the affected files locally.
- Created a separate mirror clone.
- Removed the unwanted file paths using git-filter-repo.
- Verified rewritten Git history and repository integrity.
- Updated affected remote branches using explicit
  force-with-lease operations.
- Created a fresh local clone.
- Updated .gitignore to exclude Terraform saved plans.

### Verification

```bash
git log --all --oneline -- terraform/tfplan

git rev-list --objects --all | grep 'terraform/tfplan$'

git check-ignore -v terraform/tfplan

git fsck --full
```

### Lessons Learned

- Review staged files before committing.
- Never commit Terraform state or saved plans.
- Use explicit git add commands for sensitive projects.
- Treat actual exposed credentials as compromised.
- Revoke or rotate exposed secrets when necessary.
- Understand that rewriting Git history cannot remove
  previously downloaded or cached copies.

## 11. Operational Troubleshooting Commands

| Command | Purpose |
|---|---|
| kubectl get pods -A | Inspect cluster workload status |
| kubectl describe pod | Investigate Pod configuration and events |
| kubectl logs | Inspect application container logs |
| kubectl logs --previous | Inspect logs from a previous container instance |
| kubectl get events | Review Kubernetes events |
| kubectl rollout status | Monitor deployment progress |
| kubectl rollout history | Inspect deployment revisions |
| kubectl rollout undo | Restore a previous Deployment revision |
| kubectl get pv,pvc | Inspect persistent storage |
| kubectl auth can-i | Verify Kubernetes permissions |
| docker compose logs | Inspect local container logs |
| terraform plan | Review infrastructure changes |
| terraform state list | Inspect Terraform-managed resources |
| ansible k8s_cluster -m ping | Verify Ansible connectivity |
| ss -lntp | Inspect listening TCP sockets |
| curl -v | Investigate HTTP connectivity |

## Conclusion

The implementation demonstrates practical troubleshooting
across cloud infrastructure, Linux configuration management,
containerization, CI/CD, Kubernetes networking, persistent
storage, application deployment and observability.

