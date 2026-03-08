# Resume Bullets

## Project: AI Infrastructure Platform

### For "Projects" Section

**AI Infrastructure Platform** | Python, FastAPI, Docker, Kubernetes, Terraform, Qdrant
- Designed and deployed a production-grade RAG system that retrieves documents from a vector database and generates AI-powered responses via a containerized FastAPI service
- Built Kubernetes deployment with Horizontal Pod Autoscaler (2-5 replicas at 70% CPU threshold) and StatefulSet with persistent storage for the vector database
- Authored Terraform infrastructure-as-code provisioning a managed Kubernetes cluster, VPC, container registry, and firewall rules on DigitalOcean
- Implemented full observability stack with Prometheus metrics collection (15s scrape interval) and Grafana dashboards for request latency, pod health, and cluster resources
- Containerized the application with multi-stage Docker builds, pre-cached embedding models, non-root execution, and built-in health checks

### For "Experience" Section (if framing as independent work)

**AI Infrastructure Engineer** | Independent Project
- Architected an end-to-end AI retrieval system processing document ingestion, vector embedding (384-dim sentence-transformers), semantic search, and LLM-powered answer generation
- Deployed microservices on Kubernetes with autoscaling, liveness/readiness probes, and namespace isolation, reducing cold start time from 30s to under 5s through Docker layer optimization
- Provisioned cloud infrastructure using Terraform with VPC networking, managed K8s clusters, and automated firewall configuration
- Integrated Prometheus and Grafana monitoring, exposing HTTP request metrics, error rates, and resource utilization across all cluster nodes

### Individual Bullet Options (mix and match)

- Built a RAG pipeline that chunks documents, generates embeddings, stores vectors in Qdrant, and retrieves context for LLM-powered answers with source attribution
- Designed Kubernetes manifests for a multi-service AI platform: API Deployment with HPA, vector database StatefulSet with PVC, Ingress routing, and ServiceMonitor for Prometheus
- Wrote Terraform HCL provisioning a DigitalOcean Kubernetes cluster with autoscaling node pools, VPC isolation, container registry, and firewall rules
- Reduced Docker image cold start by pre-downloading the embedding model during build, cutting first-request latency from 30+ seconds to under 5
- Implemented pluggable LLM backend supporting both local inference (Ollama) and cloud APIs (OpenAI) with configurable provider switching via environment variables

---

## Recruiter-Friendly Explanation

"I built an AI system where you can upload documents and ask questions about them. The system finds the most relevant information using a vector database — think of it as semantic Google for your documents — then uses an AI model to write an answer based on what it found.

The engineering part is everything around that: I containerized it with Docker, deployed it on Kubernetes with automatic scaling, wrote the cloud infrastructure as code with Terraform, and added monitoring with Prometheus and Grafana so you can see how the system is performing in real time.

It's the same stack that companies like Anthropic, OpenAI, and major tech companies use for their AI infrastructure. I built it end-to-end to demonstrate I can own the full lifecycle from code to deployment to observability."
