# I Built a Production AI Infrastructure Platform From Scratch. Here's What I Learned.

Most AI projects stop at "it works on my laptop." I wanted to go further.

I built a complete AI Retrieval Platform — from the Python API to Kubernetes orchestration to cloud infrastructure provisioning — using the same tools and patterns that production AI systems run on.

Here's the stack, the architecture, and the lessons that broke things along the way.

---

## What It Does

Users send questions through a REST API. The system retrieves relevant documents from a vector database using semantic similarity search, then generates an AI-powered answer grounded in those documents.

This pattern is called Retrieval Augmented Generation (RAG), and it's how most enterprise AI systems deliver accurate, source-backed responses instead of hallucinated guesses.

## The Stack

- **Python 3.12 + FastAPI** for the async API layer
- **Qdrant** as the vector database for semantic search
- **sentence-transformers** for generating document embeddings
- **Ollama** for local LLM inference (with OpenAI as a cloud fallback)
- **Docker** for containerization with multi-stage builds
- **Kubernetes** for orchestration with autoscaling
- **Terraform** for cloud infrastructure as code on DigitalOcean
- **Prometheus + Grafana** for monitoring and observability

## How It Works

1. Documents are ingested through the API, chunked into segments, embedded into 384-dimensional vectors, and stored in Qdrant.
2. When a user asks a question, the query is embedded with the same model, and cosine similarity finds the most relevant document chunks.
3. Those chunks are assembled into context and sent to the LLM alongside the user's question. The model generates an answer strictly from the provided context.
4. The response includes the AI answer, the source documents with relevance scores, and token usage metadata.

## The Infrastructure

The API runs as a Kubernetes Deployment with 2 replicas and a Horizontal Pod Autoscaler that scales to 5 pods when CPU hits 70%. Qdrant runs as a StatefulSet with persistent storage so vector data survives pod restarts.

Terraform provisions the cloud environment: a managed Kubernetes cluster with autoscaling nodes, a VPC for network isolation, a container registry, and firewall rules.

Prometheus scrapes application metrics every 15 seconds. Grafana provides dashboards for request latency, pod health, and cluster resources.

## What Broke (and What I Learned)

**Health checks failed silently.** The Qdrant container doesn't ship with curl or wget. My Docker Compose health check was failing every time, but the error was invisible. I switched to a raw TCP check using bash built-ins. Lesson: never assume containers have standard tools.

**Local Kubernetes ran out of resources.** Running Docker Compose alongside a k3d cluster on a Mac mini put 10+ containers on 8GB of RAM. kubectl commands started timing out. Lesson: local K8s shares resources with everything — plan accordingly.

**Model names are not obvious.** The LLM config said `llama3.2` but Ollama needed `llama3.2:3b`. A silent 404 deep in the RAG pipeline. Lesson: always verify exact model identifiers from the runtime.

**The embedding model loaded four times.** Two workers per pod, two pods — four copies of a 100MB model in memory. It worked, but it's wasteful. A shared model server or sidecar would be the production fix.

## Why This Matters

Infrastructure engineering is where AI stops being a demo and starts being a product. Building this system taught me that:

- Containers are not VMs. Build for ephemerality.
- Health checks are the difference between a healthy cluster and a broken one that looks healthy.
- Observability is not a nice-to-have. Without Prometheus metrics, I was debugging blind.
- Infrastructure as Code eliminates "it works on my cluster" problems.

The repo is public: https://github.com/adjusternwachukwu-bot/ai-retrieval-platform

---

*Building at the intersection of AI and infrastructure. Open to Senior AI Infrastructure and DevOps roles.*
