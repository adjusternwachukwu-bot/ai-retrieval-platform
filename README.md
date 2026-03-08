# AI Retrieval Platform

A production-grade Retrieval Augmented Generation (RAG) system built with modern infrastructure practices. Users query documents through a FastAPI service that retrieves relevant context from a vector database and generates AI-powered answers.

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Client     │────▶│  FastAPI Service  │────▶│  Ollama LLM │
│  (REST API)  │◀────│  (Python 3.12)   │◀────│  (llama3.2) │
└─────────────┘     └────────┬─────────┘     └─────────────┘
                             │
                    ┌────────▼─────────┐
                    │  Qdrant Vector   │
                    │    Database      │
                    │ (Cosine Search)  │
                    └──────────────────┘
```

### Infrastructure Layer

```
┌──────────────────────────────────────────────────┐
│                  Kubernetes (k3d)                 │
│  ┌────────────┐ ┌────────────┐ ┌──────────────┐ │
│  │ API Pod x2 │ │ Qdrant Pod │ │ Prometheus   │ │
│  │ (HPA 2-5)  │ │ (Stateful) │ │ + Grafana    │ │
│  └────────────┘ └────────────┘ └──────────────┘ │
├──────────────────────────────────────────────────┤
│              Docker Containers                    │
├──────────────────────────────────────────────────┤
│         Terraform (DigitalOcean IaC)             │
└──────────────────────────────────────────────────┘
```

## Tech Stack

| Layer              | Technology                        |
|--------------------|-----------------------------------|
| API Framework      | FastAPI + Uvicorn                 |
| Language           | Python 3.12                       |
| LLM                | Ollama (local) / OpenAI (cloud)   |
| Vector Database    | Qdrant                            |
| Embeddings         | sentence-transformers (MiniLM)    |
| Containerization   | Docker + Docker Compose           |
| Orchestration      | Kubernetes (k3d local / DO cloud) |
| Infrastructure     | Terraform (DigitalOcean)          |
| Monitoring         | Prometheus + Grafana              |
| Autoscaling        | HPA (CPU-based, 2-5 replicas)    |

## Quick Start

### Prerequisites

- Python 3.12+
- Docker
- kubectl
- k3d
- Terraform
- Helm
- Ollama (with llama3.2:3b model)

### Local Development

```bash
# Clone and setup
git clone https://github.com/YOUR_USERNAME/ai-retrieval-platform.git
cd ai-retrieval-platform
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start Qdrant
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant

# Run API
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Docker Compose

```bash
docker-compose up -d
# API available at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

### Kubernetes Deployment

```bash
# Create cluster
k3d cluster create ai-retrieval --port "8080:80@loadbalancer" --agents 2

# Import image
docker build -t ai-retrieval-platform-api:latest .
k3d image import ai-retrieval-platform-api:latest -c ai-retrieval

# Deploy
kubectl apply -f k8s/base/

# Install monitoring
helm install monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace \
  -f k8s/monitoring/values.yaml

# Access API
kubectl port-forward -n ai-retrieval svc/ai-retrieval-api 9000:80
```

### Terraform (Cloud Deployment)

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your DigitalOcean token

terraform init
terraform plan
terraform apply
```

## API Endpoints

### `POST /api/v1/ingest`
Ingest a document into the vector database.

```bash
curl -X POST http://localhost:8000/api/v1/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Your document text here...",
    "metadata": {"source": "manual", "topic": "example"}
  }'
```

**Response:**
```json
{
  "document_id": "uuid",
  "chunks": 3,
  "message": "Document ingested successfully into 3 chunks"
}
```

### `POST /api/v1/query`
Query documents with RAG-powered answers.

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Kubernetes?", "top_k": 3}'
```

**Response:**
```json
{
  "answer": "AI-generated answer based on retrieved documents...",
  "sources": [
    {
      "content": "Retrieved chunk text...",
      "score": 0.85,
      "metadata": {"source": "k8s-docs"}
    }
  ],
  "model": "llama3.2:3b",
  "tokens_used": 150
}
```

### `GET /api/v1/health`
System health check for all components.

### `GET /metrics`
Prometheus metrics endpoint for monitoring.

## Project Structure

```
ai-retrieval-platform/
├── app/
│   ├── api/
│   │   └── routes.py          # FastAPI endpoints
│   ├── models/
│   │   └── schemas.py         # Pydantic request/response models
│   ├── services/
│   │   ├── llm_service.py     # LLM integration (Ollama/OpenAI)
│   │   └── vector_service.py  # Qdrant + embeddings
│   ├── config.py              # Environment configuration
│   └── main.py                # FastAPI app with lifespan events
├── docker/
├── k8s/
│   ├── base/
│   │   ├── namespace.yaml     # K8s namespace
│   │   ├── api.yaml           # API Deployment + Service + HPA
│   │   ├── qdrant.yaml        # Qdrant StatefulSet + Service
│   │   └── ingress.yaml       # Ingress routing
│   └── monitoring/
│       ├── values.yaml        # Helm values for Prometheus stack
│       └── servicemonitor.yaml # Prometheus scrape config
├── terraform/
│   ├── main.tf                # DigitalOcean K8s + VPC + Registry
│   ├── variables.tf           # Input variables
│   ├── outputs.tf             # Cluster outputs
│   └── terraform.tfvars.example
├── Dockerfile                 # Multi-stage production build
├── docker-compose.yml         # Local multi-container setup
├── requirements.txt
└── README.md
```

## How It Works

1. **Document Ingestion**: Text is chunked (500 words, 50 overlap), embedded using `all-MiniLM-L6-v2` (384 dimensions), and stored in Qdrant with metadata.

2. **Query Processing**: User question is embedded with the same model, then cosine similarity search retrieves the top-k most relevant chunks.

3. **Answer Generation**: Retrieved chunks are assembled into context and sent to the LLM with the user's question. The model generates an answer grounded in the retrieved documents.

4. **Infrastructure**: The entire system runs in Kubernetes with horizontal pod autoscaling. Prometheus collects metrics and Grafana provides dashboards. Terraform manages cloud infrastructure as code.

## Monitoring

- **Prometheus**: Scrapes `/metrics` every 15s, tracks request latency, throughput, and error rates
- **Grafana**: Pre-configured dashboards for K8s cluster health, pod metrics, and API performance
- **Health endpoint**: `/api/v1/health` reports LLM and vector DB connectivity

Access Grafana:
```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
# Login: admin / admin
```

## Configuration

Environment variables (set via `.env` or K8s env):

| Variable         | Default                      | Description              |
|------------------|------------------------------|--------------------------|
| LLM_PROVIDER     | ollama                       | ollama or openai         |
| OLLAMA_BASE_URL  | http://localhost:11434       | Ollama endpoint          |
| OLLAMA_MODEL     | llama3.2:3b                  | Ollama model name        |
| OPENAI_API_KEY   |                              | OpenAI key (if provider) |
| QDRANT_HOST      | localhost                    | Qdrant hostname          |
| QDRANT_PORT      | 6333                         | Qdrant port              |
| EMBEDDING_MODEL  | all-MiniLM-L6-v2             | Sentence transformer     |

## License

MIT
