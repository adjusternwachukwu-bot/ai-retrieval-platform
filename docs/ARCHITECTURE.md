# Architecture Document

## System Overview

The AI Retrieval Platform is a Retrieval Augmented Generation (RAG) system designed to answer user questions by combining vector similarity search with large language model generation. The architecture follows production patterns including containerization, orchestration, infrastructure as code, and observability.

## Data Flow

```
User Question
     │
     ▼
┌─────────────┐
│  FastAPI     │──── POST /api/v1/query
│  Gateway     │
└──────┬──────┘
       │
  ┌────▼────┐
  │ Embed   │  sentence-transformers/all-MiniLM-L6-v2
  │ Query   │  384-dimension vector
  └────┬────┘
       │
  ┌────▼──────────┐
  │ Qdrant Vector │  Cosine similarity search
  │ Database      │  Returns top-k chunks with scores
  └────┬──────────┘
       │
  ┌────▼────────┐
  │ Context     │  Assemble retrieved chunks
  │ Builder     │  into LLM prompt
  └────┬────────┘
       │
  ┌────▼────────┐
  │ LLM Engine  │  Ollama (local) or OpenAI (cloud)
  │ Generation  │  Grounded answer from context
  └────┬────────┘
       │
       ▼
  JSON Response
  (answer + sources + metadata)
```

## Component Details

### API Service (FastAPI)
- Async Python 3.12 with Uvicorn ASGI server
- 2 worker processes per container
- Pydantic v2 for request/response validation
- Prometheus instrumentation for metrics
- Health checks for readiness/liveness probes

### Vector Database (Qdrant)
- Deployed as a StatefulSet with persistent storage
- Cosine distance metric for similarity scoring
- Documents chunked at 500 words with 50-word overlap
- Metadata stored alongside vectors for filtering

### LLM Integration
- Pluggable provider: Ollama (local, free) or OpenAI (cloud)
- System prompt constrains answers to retrieved context
- Temperature 0.3 for factual consistency
- Token usage tracked per request

### Embedding Model
- all-MiniLM-L6-v2 (22M parameters, 384 dimensions)
- Loaded once at startup (singleton pattern)
- Same model for document ingestion and query embedding

## Infrastructure

### Docker
- Multi-stage Dockerfile optimized for layer caching
- Embedding model pre-downloaded in build step
- Non-root user for security
- Health check built into image

### Kubernetes
- Namespace isolation (ai-retrieval)
- API: Deployment with 2 replicas, HPA scaling to 5 at 70% CPU
- Qdrant: StatefulSet with PVC for data persistence
- Services: ClusterIP for internal communication
- Ingress: External traffic routing

### Terraform
- DigitalOcean provider
- Managed Kubernetes cluster with autoscaling node pool (1-3 nodes)
- VPC for network isolation
- Container registry for image storage
- Firewall rules for HTTP/HTTPS/K8s API

### Monitoring
- Prometheus: ServiceMonitor scraping /metrics at 15s intervals
- Grafana: Dashboards for cluster health, pod metrics, API latency
- Node exporters on all cluster nodes
- kube-state-metrics for K8s object tracking

## Scaling Strategy

| Component | Strategy | Min | Max | Trigger |
|-----------|----------|-----|-----|---------|
| API Pods  | HPA      | 2   | 5   | CPU 70% |
| K8s Nodes | Cluster Autoscaler | 1 | 3 | Pod scheduling pressure |
| Qdrant    | Vertical (manual) | 1 | 1 | Storage/memory |

## Security Considerations

- Non-root containers
- Namespace isolation
- VPC networking in cloud deployment
- Firewall rules limiting ingress
- Sensitive config via environment variables (not hardcoded)
- Container image scanning recommended for production
