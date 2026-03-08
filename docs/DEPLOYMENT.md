# Deployment Guide

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | `brew install python@3.12` |
| Docker | 29+ | [colima](https://github.com/abiosoft/colima) or Docker Desktop |
| kubectl | 1.31+ | `brew install kubectl` |
| k3d | 5.8+ | `brew install k3d` |
| Terraform | 1.5+ | `brew install terraform` |
| Helm | 4.0+ | `brew install helm` |
| Ollama | latest | [ollama.ai](https://ollama.ai) |

Pull the LLM model before starting:
```bash
ollama pull llama3.2:3b
```

---

## 1. Local Development

The fastest way to run the system for development and testing.

```bash
# Clone
git clone https://github.com/adjusternwachukwu-bot/ai-retrieval-platform.git
cd ai-retrieval-platform

# Python environment
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start Qdrant in Docker
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 qdrant/qdrant

# Start Ollama (if not already running)
ollama serve &

# Run the API
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Test it:
```bash
# Health check
curl http://localhost:8000/api/v1/health

# Ingest a document
curl -X POST http://localhost:8000/api/v1/ingest \
  -H "Content-Type: application/json" \
  -d '{"content": "Your document text here.", "metadata": {"source": "test"}}'

# Query
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What does the document say?", "top_k": 3}'
```

Swagger UI available at: http://localhost:8000/docs

---

## 2. Docker Compose

Run the full stack in containers with one command.

```bash
docker-compose up -d
```

This starts:
- **ai-retrieval-api** on port 8000 — the FastAPI service
- **ai-retrieval-qdrant** on port 6333 — the vector database

The API container connects to Qdrant over the Docker bridge network and reaches Ollama on the host via `host.docker.internal`.

```bash
# Verify
docker-compose ps

# View logs
docker-compose logs -f api

# Tear down
docker-compose down
```

To rebuild after code changes:
```bash
docker-compose build api
docker-compose up -d
```

---

## 3. Terraform (Cloud Infrastructure)

Terraform provisions a production-ready environment on DigitalOcean.

**What it creates:**
- Managed Kubernetes cluster (2 nodes, autoscaling 1-3)
- VPC (10.10.0.0/16) for network isolation
- Container registry for Docker images
- Firewall rules (HTTP, HTTPS, K8s API only)
- Project resource grouping

```bash
cd terraform

# Configure
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — add your DigitalOcean API token

# Initialize providers
terraform init

# Preview changes
terraform plan

# Create infrastructure
terraform apply

# Get kubeconfig for the new cluster
terraform output -raw kubeconfig > ~/.kube/do-ai-retrieval.yaml
export KUBECONFIG=~/.kube/do-ai-retrieval.yaml
```

To destroy (stop billing):
```bash
terraform destroy
```

**Estimated cost:** ~$24/month for the minimal 2-node cluster. Spin up only when demonstrating.

---

## 4. Kubernetes Deployment

### Local (k3d)

```bash
# Create cluster with 2 worker agents
k3d cluster create ai-retrieval \
  --port "8080:80@loadbalancer" \
  --agents 2

# Build and import the API image
docker build -t ai-retrieval-platform-api:latest .
k3d image import ai-retrieval-platform-api:latest -c ai-retrieval

# Deploy all resources
kubectl apply -f k8s/base/namespace.yaml
kubectl apply -f k8s/base/qdrant.yaml
kubectl apply -f k8s/base/api.yaml
kubectl apply -f k8s/base/ingress.yaml

# Wait for pods
kubectl get pods -n ai-retrieval -w

# Access the API
kubectl port-forward -n ai-retrieval svc/ai-retrieval-api 9000:80
# API now at http://localhost:9000
```

### Monitoring Stack

```bash
# Add Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus + Grafana
helm install monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace \
  -f k8s/monitoring/values.yaml

# Deploy ServiceMonitor for API scraping
kubectl apply -f k8s/monitoring/servicemonitor.yaml

# Access Grafana
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
# Login: admin / admin
```

### Verify Everything

```bash
# All pods should be Running
kubectl get pods -A

# HPA should show CPU metrics
kubectl get hpa -n ai-retrieval

# Prometheus targets (check API is being scraped)
kubectl port-forward -n monitoring svc/prometheus-monitoring-kube-prometheus-prometheus 9090:9090
# Visit http://localhost:9090/targets
```

### Clean Up

```bash
# Delete cluster
k3d cluster delete ai-retrieval

# Or just stop it (preserves state)
k3d cluster stop ai-retrieval
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `ollama` | `ollama` or `openai` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.2:3b` | Model for generation |
| `OPENAI_API_KEY` | _(empty)_ | Required if provider is openai |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |
| `QDRANT_HOST` | `localhost` | Qdrant hostname |
| `QDRANT_PORT` | `6333` | Qdrant REST port |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence transformer model |
