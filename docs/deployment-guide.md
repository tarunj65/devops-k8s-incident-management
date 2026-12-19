
# Deployment Guide

This guide describes the deployment of the Incident Management
Platform locally and on a self-managed Kubernetes cluster
hosted on AWS EC2.

Execute commands from the repository root unless otherwise stated.

## 1. Prerequisites

Install and configure the following tools on your workstation:

- Git
- Python 3.12
- Docker Engine
- Docker Compose
- AWS CLI
- Terraform
- Ansible
- kubectl
- Helm
- OpenSSH client

An AWS account and Docker Hub account are required for cloud
deployment and container image publishing.

The AWS credentials must have sufficient permissions to provision
the infrastructure defined in the Terraform configuration.

AWS resources may incur charges.

## 2. Clone the Repository

```bash
git clone https://github.com/tarunj65/devops-k8s-incident-management.git

cd devops-k8s-incident-management
```

## 3. Local Application Deployment

### Configure Environment Variables

```bash
cp .env.example .env
chmod 600 .env
```

Set a local PostgreSQL password in `.env`.

If the password contains special characters, generate its
URL-encoded representation using Python:

```bash
python3 -c 'from urllib.parse import quote; from getpass import getpass; print(quote(getpass("Password: "), safe=""))'
```

Set POSTGRES_PASSWORD_ENCODED to the encoded value.

Update DATABASE_URL using the encoded password for application
execution outside Docker.

Do not commit the actual .env file.

### Start Docker Containers

```bash
docker compose up -d --build

docker compose ps
```

### Execute Database Migrations

```bash
docker compose exec api alembic upgrade head

docker compose exec api alembic current
```

### Verify the Application

```bash
curl -fsS http://localhost:8000/

curl -fsS http://localhost:8000/health/live

curl -fsS http://localhost:8000/health/ready

curl -fsS http://localhost:8000/incidents
```

Swagger documentation:

http://localhost:8000/docs

Prometheus metrics:

http://localhost:8000/metrics

### Stop the Local Environment

```bash
docker compose down
```

The PostgreSQL named volume is preserved unless explicitly removed.

## 4. Run Automated Tests

Create a Python virtual environment:

```bash
python3 -m venv .venv

source .venv/bin/activate

pip install -r requirements.txt
```

Execute the tests using SQLite:

```bash
DATABASE_URL="sqlite:///./test.db" python -m pytest -v
```

The test suite covers application endpoints, incident CRUD
operations, validation, error handling and metrics exposure.

## 5. Provision AWS Infrastructure

### Configure AWS Authentication

Configure AWS CLI credentials using an appropriate AWS identity.

```bash
aws configure

aws sts get-caller-identity
```

Never commit AWS credentials.

### Generate an SSH Key Pair

If a suitable key pair does not already exist:

```bash
ssh-keygen -t ed25519 \
  -f ~/.ssh/devops-k8s-lab \
  -C "devops-k8s-lab"
```

Protect the private key:

```bash
chmod 600 ~/.ssh/devops-k8s-lab
```

Only the public key is provided to Terraform.

### Configure Terraform

```bash
cd terraform

cp terraform.tfvars.example terraform.tfvars
```

Example configuration:

```hcl
aws_region   = "ap-south-1"
project_name = "devops-k8s-incident-management"
environment  = "dev"
```

Review variables.tf and ec2.tf for additional required variables,
SSH key configuration and infrastructure settings.

Configure the SSH ingress CIDR using your authorized public
IP address with a /32 prefix.

### Provision Infrastructure

```bash
terraform init

terraform fmt -check

terraform validate

terraform plan

terraform apply
```

Review the proposed resources before approving the deployment.

Retrieve the instance addresses:

```bash
terraform output
```

Return to the repository root:

```bash
cd ..
```

## 6. Configure Kubernetes Nodes Using Ansible

Create the local inventory:

```bash
cp ansible/inventory/hosts.ini.example \
   ansible/inventory/hosts.ini
```

Replace the placeholders with the public IP addresses
returned by Terraform.

```ini
[control_plane]
k8s-control ansible_host=CONTROL_PLANE_PUBLIC_IP

[workers]
k8s-worker ansible_host=WORKER_PUBLIC_IP

[k8s_cluster:children]
control_plane
workers
```

Run Ansible from its configuration directory:

```bash
cd ansible

ansible k8s_cluster -m ping
```

Execute the node preparation playbooks:

```bash
ansible-playbook playbooks/prepare-nodes.yml

ansible-playbook playbooks/install-containerd.yml

ansible-playbook playbooks/install-kubernetes.yml

ansible-playbook playbooks/initialize-control-plane.yml

ansible-playbook playbooks/join-worker.yml

ansible-playbook playbooks/prepare-storage.yaml
```

Return to the repository root:

```bash
cd ..
```

## 7. Install Calico Networking

Connect to the control-plane EC2 instance:

```bash
ssh -i ~/.ssh/devops-k8s-lab \
  ubuntu@CONTROL_PLANE_PUBLIC_IP
```

Install the Calico operator:

```bash
kubectl create -f \
  https://raw.githubusercontent.com/projectcalico/calico/v3.33.0/manifests/tigera-operator.yaml
```

Wait for the Installation CRD:

```bash
kubectl wait \
  --for=condition=Established \
  crd/installations.operator.tigera.io \
  --timeout=120s
```

Create /tmp/calico-custom-resources.yaml:

```yaml
apiVersion: operator.tigera.io/v1
kind: Installation
metadata:
  name: default
spec:
  calicoNetwork:
    ipPools:
      - blockSize: 26
        cidr: 192.168.0.0/16
        encapsulation: IPIP
        natOutgoing: Enabled
        nodeSelector: all()
---
apiVersion: operator.tigera.io/v1
kind: APIServer
metadata:
  name: default
spec: {}
```

The Calico network CIDR must match the kubeadm cluster
configuration.

Apply the configuration:

```bash
kubectl apply -f /tmp/calico-custom-resources.yaml

kubectl wait --for=condition=Ready nodes \
  --all --timeout=300s

kubectl get nodes -o wide

kubectl get pods -A

kubectl get tigerastatus
```

Exit the SSH session.

## 8. Configure Secure Local Kubernetes Access

Set the instance addresses on your local workstation:

```bash
CONTROL_PUBLIC_IP=$(terraform -chdir=terraform output -raw control_plane_public_ip)

CONTROL_PRIVATE_IP=$(terraform -chdir=terraform output -raw control_plane_private_ip)
```

Copy the administrator kubeconfig:

```bash
mkdir -p ~/.kube
chmod 700 ~/.kube

scp -i ~/.ssh/devops-k8s-lab \
  "ubuntu@${CONTROL_PUBLIC_IP}:/home/ubuntu/.kube/config" \
  ~/.kube/incident-lab-config

chmod 600 ~/.kube/incident-lab-config
```

Configure local API access while preserving TLS verification:

```bash
kubectl --kubeconfig="$HOME/.kube/incident-lab-config" \
  config set-cluster kubernetes \
  --server=https://127.0.0.1:6443 \
  --tls-server-name="$CONTROL_PRIVATE_IP"
```

Open the SSH tunnel:

```bash
ssh -i ~/.ssh/devops-k8s-lab \
  -N \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -L "127.0.0.1:6443:${CONTROL_PRIVATE_IP}:6443" \
  "ubuntu@${CONTROL_PUBLIC_IP}"
```

Keep this terminal running.

In a separate terminal:

```bash
export KUBECONFIG="$HOME/.kube/incident-lab-config"

kubectl get nodes
```

The Kubernetes API server does not need to be exposed
directly to the public internet.

## 9. Deploy the Application to Kubernetes

### Create Namespace and Configuration

```bash
kubectl apply -f kubernetes/namespace.yaml

kubectl apply -f kubernetes/configmap.yaml

bash scripts/create-k8s-secrets.sh
```

Enter a strong database password when prompted.

### Configure Persistent Storage

Identify the worker node:

```bash
kubectl get nodes -o wide
```

Label the worker node containing the PostgreSQL storage directory:

```bash
kubectl label node WORKER_NODE_NAME \
  storage-role=postgres --overwrite
```

Replace WORKER_NODE_NAME with the actual Kubernetes node name.

Create the storage resources:

```bash
kubectl apply -f kubernetes/storage/storageclass.yaml

kubectl apply -f kubernetes/storage/postgres-pv.yaml
```

### Deploy PostgreSQL

```bash
kubectl apply -f kubernetes/postgres/service.yaml

kubectl apply -f kubernetes/postgres/statefulset.yaml

kubectl rollout status statefulset/postgres \
  -n incident-management --timeout=300s
```

Verify storage allocation:

```bash
kubectl get pv

kubectl get pvc -n incident-management
```

### Execute Database Migrations

```bash
kubectl apply -f kubernetes/jobs/alembic-migration.yaml

kubectl wait --for=condition=complete \
  job/alembic-migration \
  -n incident-management --timeout=360s

kubectl logs job/alembic-migration \
  -n incident-management
```

### Deploy FastAPI

```bash
kubectl apply -f kubernetes/fastapi/deployment.yaml

kubectl apply -f kubernetes/fastapi/service.yaml

kubectl rollout status deployment/fastapi \
  -n incident-management --timeout=300s
```

Verify the workloads:

```bash
kubectl get deployments,statefulsets,pods,svc,jobs \
  -n incident-management
```

The FastAPI Deployment should have two available replicas.

### Access the Application

```bash
kubectl port-forward svc/fastapi \
  8000:8000 -n incident-management
```

Access Swagger at:

http://localhost:8000/docs

## 10. Configure Jenkins CI/CD

### Start Jenkins

```bash
cd jenkins

printf 'DOCKER_GID=%s\n' \
  "$(stat -c '%g' /var/run/docker.sock)" > .env

docker compose up -d --build

docker compose ps
```

Access Jenkins:

http://localhost:8080

For a new Jenkins installation, retrieve the initial administrator
password locally:

```bash
docker exec incident-jenkins \
  cat /var/jenkins_home/secrets/initialAdminPassword
```

Complete the Jenkins setup and install the required Pipeline,
Git and Credentials Binding plugins.

Return to the repository root:

```bash
cd ..
```

### Configure Docker Hub Credentials

Create a Docker Hub access token with the permissions
required to publish images.

Add the credentials in Jenkins:

- Kind: Username with password
- ID: dockerhub-credentials
- Username: Docker Hub username
- Password: Docker Hub access token

If using a different Docker Hub account, update the image
repository in Jenkinsfile and the Kubernetes manifests.
Ensure the initial application image is available in the registry.

### Configure Kubernetes Credentials

Ensure the SSH tunnel is active and the namespace exists.

```bash
bash scripts/create-jenkins-kubeconfig.sh
```

The script creates namespace-scoped RBAC resources and
a kubeconfig using a short-lived ServiceAccount token.

Add the generated kubeconfig to Jenkins:

- Kind: Secret file
- ID: kubernetes-kubeconfig
- File: ~/.kube/incident-jenkins-config

Regenerate the credentials when the token expires or the
Kubernetes cluster is recreated.

### Create the Jenkins Pipeline

Create a Pipeline job with the following configuration:

- Job name: incident-management-cicd
- Definition: Pipeline script from SCM
- SCM: Git
- Repository URL:
  https://github.com/tarunj65/devops-k8s-incident-management.git
- Branch: main
- Script Path: Jenkinsfile

Use the feature branch instead of main if testing
unmerged changes.

### Execute the Pipeline

For continuous integration only:

DEPLOY_TO_K8S = false

For continuous integration and Kubernetes deployment:

DEPLOY_TO_K8S = true

The pipeline performs automated testing, Docker image
building, image publishing, database migration,
application deployment and rollout verification.

An active Kubernetes cluster and SSH tunnel are required
only when Kubernetes deployment is enabled.

## 11. Install Monitoring and Observability

Run the monitoring installation script:

```bash
bash scripts/install-monitoring.sh
```

The script installs the pinned kube-prometheus-stack Helm
chart, creates the FastAPI ServiceMonitor and provisions
the custom Grafana dashboard.

Verify the monitoring resources:

```bash
helm list -n monitoring

kubectl get pods -n monitoring

kubectl get servicemonitors -n monitoring

kubectl get configmap fastapi-observability-dashboard \
  -n monitoring --show-labels
```

### Access Prometheus

```bash
kubectl port-forward \
  svc/monitoring-kube-prometheus-prometheus \
  9090:9090 -n monitoring
```

Open:

http://localhost:9090

Verify application scrape targets using PromQL:

```promql
up{namespace="incident-management",service="fastapi"}
```

Both FastAPI targets should return 1.

### Access Grafana

In another terminal:

```bash
kubectl port-forward svc/monitoring-grafana \
  3000:80 -n monitoring
```

Retrieve the Grafana administrator password locally:

```bash
kubectl get secret monitoring-grafana \
  -n monitoring \
  -o jsonpath='{.data.admin-password}' | base64 -d

echo
```

Open:

http://localhost:3000

Locate the dashboard:

Incident Management API - Observability

Dashboard URL:

http://localhost:3000/d/incident-management-observability

### Generate Application Traffic

```bash
kubectl run traffic-generator \
  -n incident-management \
  --image=busybox:1.36 \
  --restart=Never \
  --command -- sh -c '
    for i in $(seq 1 180); do
      wget -q -O /dev/null http://fastapi:8000/ || exit 1
      wget -q -O /dev/null http://fastapi:8000/incidents || exit 1
      sleep 1
    done
  '
```

Check the traffic-generator Pod status and inspect the
Grafana dashboard.

Remove the temporary Pod after the test:

```bash
kubectl delete pod traffic-generator \
  -n incident-management
```

## 12. Infrastructure Cleanup

Save required screenshots and implementation evidence.

Stop all kubectl port-forwarding sessions and SSH tunnels.

Destroy the Terraform-managed AWS infrastructure:

```bash
cd terraform

terraform plan -destroy

terraform destroy

terraform state list

terraform plan -destroy
```

The Terraform state list should be empty after successful
destruction.

Review the AWS console for remaining billable resources.

PostgreSQL data and monitoring history stored on the
destroyed EC2 infrastructure will be lost.

Optionally stop the local Jenkins environment:

```bash
cd ../jenkins

docker compose stop
```

The Jenkins named volume preserves its configuration,
credentials and build history.

## 13. Security Notes

- Never commit Terraform state or saved plan files.
- Never commit SSH private keys or Kubernetes credentials.
- Store Docker Hub credentials in Jenkins.
- Restrict SSH access to authorized IP addresses.
- Keep Kubernetes API TLS verification enabled.
- Review screenshots for sensitive information before publishing.
- Rotate or revoke credentials if accidental exposure occurs.
- Treat Docker socket access as privileged access.
- Use this architecture as a controlled learning environment.

