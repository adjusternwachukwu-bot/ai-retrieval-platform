# Lessons Learned

Real problems encountered while building this system, how they were solved, and what I would do differently.

---

## What Broke

### Docker daemon not running
**Problem:** First `docker run` failed because Colima (the Docker VM on macOS) had a stale lock on its disk image. The VM process had crashed previously but left its state file claiming the disk was in use.

**Fix:** `colima stop -f` to force-clear the lock, then `colima start` to boot cleanly.

**Takeaway:** On macOS without Docker Desktop, the VM layer adds a failure mode that doesn't exist on Linux. Always check `colima status` before assuming Docker is available.

---

### Qdrant health check failed in Docker Compose
**Problem:** The Qdrant container kept reporting as unhealthy, which blocked the API container from starting (it had `depends_on: condition: service_healthy`).

**Root cause:** The health check used `curl`, but the Qdrant Docker image is minimal — it ships with neither `curl` nor `wget`. The health check command silently failed every time.

**Fix:** Switched to a bash TCP check: `bash -c 'echo > /dev/tcp/localhost/6333'`. No external tools needed.

**Takeaway:** Never assume a container has standard utilities. Always verify what's in the image before writing health checks.

---

### Missing Python dependency in Docker build
**Problem:** The API container crashed on startup with `ModuleNotFoundError: No module named 'pydantic_settings'`. The module was installed in the local venv but wasn't in `requirements.txt` when the Docker image was built.

**Fix:** Ran `pip freeze > requirements.txt` after installing the package, then rebuilt the image.

**Takeaway:** Always regenerate `requirements.txt` before building Docker images. Better yet, use a CI step that validates the container starts before pushing.

---

### k3d cluster unresponsive under load
**Problem:** After deploying both Docker Compose services AND the k3d cluster simultaneously, `kubectl` commands started timing out with `TLS handshake timeout`. The Mac mini was running 10+ containers competing for CPU and memory.

**Fix:** Stopped the Docker Compose stack (`docker-compose down`) to free resources. The k3d cluster recovered immediately.

**Takeaway:** Local Kubernetes clusters share resources with everything else on the machine. On a Mac mini with 8GB RAM, running k3d alongside other containers requires careful resource management. In production, this isn't an issue — nodes have dedicated resources.

---

### Ollama model name mismatch
**Problem:** The RAG query endpoint returned a 404 from Ollama. The config specified `llama3.2` but the actual model tag was `llama3.2:3b`.

**Fix:** Checked `ollama list`, updated the config to match the exact tag.

**Takeaway:** LLM model names are not standardized. Always verify the exact model identifier from `ollama list` or `curl localhost:11434/api/tags`.

---

### Qdrant collection missing in Kubernetes
**Problem:** After deploying to k3d, the first ingest request failed with `Collection 'documents' doesn't exist`. The collection was created in the Docker Compose Qdrant instance, not the Kubernetes one.

**Fix:** The FastAPI lifespan event creates the collection on startup, but the first pod's startup raced with the first request. Restarting the deployment triggered clean lifespan initialization.

**Takeaway:** Stateful services need initialization guarantees. In production, use an init container or migration job to ensure the database schema exists before the API accepts traffic.

---

## What I Would Improve Next

### CI/CD Pipeline
The current workflow is manual: build, import, deploy. A GitHub Actions pipeline would automate testing, image builds, and deployment on every merge to main.

### Authentication
The API has no auth. Any production deployment needs at minimum API key validation, ideally OAuth2 with scoped permissions.

### Init Containers
Replace the lifespan-based collection creation with a Kubernetes init container that runs database migrations before the API pod starts. This separates concerns and prevents race conditions.

### Resource Tuning
The embedding model (~100MB) loads into memory per worker process. With 2 workers per pod and 2 pods, that's 4 copies of the model. A shared model server or a sidecar pattern would reduce memory usage.

### Persistent Monitoring
Prometheus and Grafana currently use ephemeral storage. A cluster restart loses all metrics history. Adding PersistentVolumeClaims for both would preserve data across restarts.

### Multi-Environment Terraform
The current Terraform config is single-environment. Using Terraform workspaces or separate `.tfvars` files for dev/staging/production would prevent accidentally modifying production infrastructure.

---

## Key Principles Reinforced

1. **Containers are not VMs.** Don't assume tools exist. Don't assume state persists. Build for ephemerality.

2. **Health checks matter.** A pod that reports healthy but can't serve requests is worse than a pod that's down — at least a down pod gets restarted.

3. **Local != Production.** What works on `localhost` breaks in containers because of networking, DNS, file paths, and resource limits. Test in containers early.

4. **Observability is not optional.** Without metrics, you're debugging blind. Adding Prometheus instrumentation to FastAPI was one line of code but provided immediate visibility into request patterns and latency.

5. **Infrastructure as Code eliminates drift.** Running `terraform apply` produces the same environment every time. No more "it works on my cluster" problems.
