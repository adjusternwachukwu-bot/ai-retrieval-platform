# AI Infrastructure Platform

## Overview

A production-style AI infrastructure platform that accepts user queries, retrieves relevant context from a vector database, and returns AI-generated responses through a containerized API service deployed on Kubernetes with full observability.

This is not a tutorial demo. It is a working system built with the same tools, patterns, and deployment workflows used in production AI infrastructure at scale.

## Tech Stack

- **Python 3.12** — application runtime
- **FastAPI** — async API framework
- **Docker** — containerization
- **Kubernetes** — container orchestration
- **Terraform** — infrastructure as code
- **DigitalOcean** — cloud infrastructure target
- **Qdrant** — vector database
- **Ollama / OpenAI** — LLM providers
- **sentence-transformers** — embedding generation
- **Prometheus** — metrics collection
- **Grafana** — monitoring dashboards

## Architecture

```
User Request
     │
     ▼
┌─────────────────┐
│  FastAPI Service │  ← Receives query via REST API
└────────┬────────┘
         │
    ┌────▼────────┐
    │  Embed Query │  ← sentence-transformers/all-MiniLM-L6-v2
    │  (384 dims)  │     converts question to vector
    └────┬────────┘
         │
    ┌────▼──────────┐
    │ Qdrant Vector │  ← Cosine similarity search
    │   Database    │     returns top-k relevant chunks
    └────┬──────────┘
         │
    ┌────▼──────────┐
    │ LLM Generator │  ← Ollama (local) or OpenAI (cloud)
    │               │     generates answer from context
    └────┬──────────┘
         │
         ▼
   JSON Response
   (answer + sources + model + token count)
```

**Infrastructure layer:**

```
┌─────────────────────────────────────────────────────┐
│                 Kubernetes Cluster                    │
│                                                       │
│  ┌──────────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ API Pods (x2)│  │  Qdrant  │  │  Prometheus   │  │
│  │  HPA: 2→5    │  │ Stateful │  │  + Grafana    │  │
│  │  CPU target  │  │   Set    │  │  + Exporters  │  │
│  └──────────────┘  └──────────┘  └───────────────┘  │
│                                                       │
├───────────────────────────────────────────────────────┤
│              Docker Containers                        │
├───────────────────────────────────────────────────────┤
│        Terraform (DigitalOcean IaC)                   │
└───────────────────────────────────────────────────────┘
```

## Features

- **AI query handling** — ingest documents, ask questions, get grounded AI answers with source citations
- **Retrieval augmented workflow** — documents chunked, embedded, and stored in vector space for semantic search
- **Containerized deployment** — multi-stage Dockerfile with cached layers, non-root user, built-in health checks
- **Kubernetes orchestration** — Deployment with HPA autoscaling, StatefulSet with persistent storage, service discovery
- **Infrastructure as Code** — Terraform provisions a complete cloud environment (K8s cluster, VPC, container registry, firewall)
- **Monitoring and observability** — Prometheus scrapes application and cluster metrics, Grafana provides dashboards

## Project Structure

```
ai-retrieval-platform/
├── app/                          # Application code
│   ├── api/
│   │   └── routes.py             # API endpoints (query, ingest, health)
│   ├── models/
│   │   └── schemas.py            # Pydantic request/response schemas
│   ├── services/
│   │   ├── llm_service.py        # LLM integration (Ollama + OpenAI)
│   │   └── vector_service.py     # Qdrant client, embeddings, chunking
│   ├── config.py                 # Environment-based configuration
│   └── main.py                   # FastAPI app with lifecycle + metrics
│
├── k8s/                          # Kubernetes manifests
│   ├── base/
│   │   ├── namespace.yaml        # Resource isolation
│   │   ├── api.yaml              # Deployment + Service + HPA
│   │   ├── qdrant.yaml           # StatefulSet + PVC + Service
│   │   └── ingress.yaml          # External traffic routing
│   └── monitoring/
│       ├── values.yaml           # Helm chart config for Prom stack
│       └── servicemonitor.yaml   # Prometheus scrape target
│
├── terraform/                    # Infrastructure as Code
│   ├── main.tf                   # K8s cluster, VPC, registry, firewall
│   ├── variables.tf              # Configurable inputs
│   ├── outputs.tf                # Cluster endpoint, kubeconfig
│   └── terraform.tfvars.example  # Example configuration
│
├── docs/
│   └── ARCHITECTURE.md           # Detailed architecture document
│
├── Dockerfile                    # Production container image
├── docker-compose.yml            # Local multi-service stack
├── requirements.txt              # Python dependencies
└── README.md
```

## Deployment Workflow

### 1. Local Development

```bash
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API runs locally with Qdrant in Docker and Ollama for free local inference.

### 2. Containerization

```bash
docker-compose up -d
```

Docker Compose brings up the API and Qdrant as linked containers with health checks, shared networking, and persistent volumes. The API image uses a multi-stage build with the embedding model pre-downloaded for fast cold starts.

### 3. Infrastructure Provisioning

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

Terraform creates a DigitalOcean Kubernetes cluster with autoscaling worker nodes (1-3), a VPC for network isolation, a container registry for image storage, and firewall rules limiting ingress to HTTP, HTTPS, and the K8s API.

### 4. Kubernetes Deployment

```bash
k3d cluster create ai-retrieval --port "8080:80@loadbalancer" --agents 2
docker build -t ai-retrieval-platform-api:latest .
k3d image import ai-retrieval-platform-api:latest -c ai-retrieval
kubectl apply -f k8s/base/
helm install monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace -f k8s/monitoring/values.yaml
```

The API runs as a Deployment with 2 replicas and a Horizontal Pod Autoscaler that scales to 5 pods at 70% CPU utilization. Qdrant runs as a StatefulSet with a PersistentVolumeClaim for data durability. Prometheus scrapes the API `/metrics` endpoint every 15 seconds via a ServiceMonitor.

## Monitoring

**Prometheus** collects:
- HTTP request count, latency, and size per endpoint
- Python process metrics (GC, memory, threads)
- Kubernetes pod and node health via kube-state-metrics
- Node-level CPU, memory, disk, and network via node-exporter

**Grafana** provides:
- Pre-built Kubernetes cluster dashboards
- Pod resource utilization (CPU, memory per container)
- API request rate and latency distribution
- Node health across the cluster

Access Grafana:
```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
# Login: admin / admin
```

## API Usage

**Ingest a document:**
```bash
curl -X POST http://localhost:8000/api/v1/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Kubernetes pods are the smallest deployable units...",
    "metadata": {"source": "k8s-docs"}
  }'
```

**Query with RAG:**
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are Kubernetes pods?", "top_k": 3}'
```

**Response:**
```json
{
  "answer": "Kubernetes pods are the smallest deployable units of computing...",
  "sources": [
    {
      "content": "Retrieved document chunk...",
      "score": 0.749,
      "metadata": {"source": "k8s-docs"}
    }
  ],
  "model": "llama3.2:3b",
  "tokens_used": 27
}
```

## Screenshots

### Kubernetes Resources
```
NAME                                    READY   STATUS    RESTARTS   AGE
pod/ai-retrieval-api-745b8679bd-9nml6   1/1     Running   0          29m
pod/ai-retrieval-api-745b8679bd-gnf6w   1/1     Running   0          29m
pod/qdrant-0                            1/1     Running   0          77m

deployment.apps/ai-retrieval-api   2/2     2            2           77m
statefulset.apps/qdrant            1/1                              77m

horizontalpodautoscaler.autoscaling/ai-retrieval-api-hpa
  Deployment/ai-retrieval-api   cpu: 6%/70%   2    5    2
```

### Health Check
```json
{
  "status": "healthy",
  "llm": "ok",
  "vectordb": "ok",
  "version": "1.0.0"
}
```

### Terraform Plan Output
```
Terraform will perform the following actions:

  + digitalocean_kubernetes_cluster.main    (K8s cluster with autoscaling)
  + digitalocean_vpc.main                   (VPC with 10.10.0.0/16)
  + digitalocean_container_registry.main    (Image registry)
  + digitalocean_firewall.k8s              (HTTP/HTTPS/K8s API rules)
  + digitalocean_project.main              (Resource grouping)

Plan: 6 to add, 0 to change, 0 to destroy.
```

### Monitoring Stack
```
monitoring-grafana                              3/3     Running
monitoring-kube-prometheus-operator             1/1     Running
monitoring-kube-state-metrics                   1/1     Running
monitoring-prometheus-node-exporter (x3)        1/1     Running
prometheus-monitoring-kube-prometheus            2/2     Running
```

### Prometheus Metrics (sample)
```
http_requests_total{handler="/api/v1/health", method="GET", status="2xx"} 148
http_requests_total{handler="/metrics", method="GET", status="2xx"} 19
```

## Lessons Learned

**Deployment:** Containerizing an AI service requires careful layer ordering in the Dockerfile. Pre-downloading the embedding model during build (not runtime) cuts cold start from 30+ seconds to under 5.

**Scaling:** Kubernetes HPA provides automatic horizontal scaling, but the embedding model loads per-process. Memory requests must account for model weight (~100MB) plus inference overhead per worker.

**Observability:** Adding Prometheus instrumentation to FastAPI takes one line of code but provides production-grade visibility into request patterns, latency percentiles, and error rates — critical for debugging under load.

**Reliability:** StatefulSets with PersistentVolumeClaims are essential for vector databases. Losing embedded documents means re-ingesting everything. Health checks and readiness probes prevent routing traffic to pods that are still loading models.

**Infrastructure as Code:** Terraform makes cloud infrastructure reproducible. The same `terraform apply` creates an identical environment every time, eliminating configuration drift between environments.

## Future Improvements

- **CI/CD pipeline** — GitHub Actions for automated testing, image builds, and deployment on merge
- **Authentication** — API key or OAuth2 middleware to secure endpoints
- **Alerting** — Prometheus AlertManager rules for error rate spikes and pod failures
- **Multi-environment deployment** — Terraform workspaces for dev/staging/production
- **Document management** — List, delete, and update ingested documents
- **Streaming responses** — Server-sent events for real-time LLM token streaming
- **GPU inference** — NVIDIA GPU node pools for faster embedding and generation
- **Rate limiting** — Request throttling per API key to prevent abuse

## License

MIT
