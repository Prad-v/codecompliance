# ADK Code Security Compliance Analyzer (GKE-ready)

AI-assisted code security & compliance analyzer (Google ADK-ready) with FastAPI backend and React UI.

- Accepts repo URL (GitHub/GitLab/Bitbucket). Token optional.
- Language detection, Semgrep auto rules, Bandit (Python), and simple FIPS-like signal scanner.
- Mappings from findings -> compliance requirements (sample FIPS-ish mapping included).
- Docker Compose for local dev; Kubernetes manifests for GKE (with optional Istio).
- Default DB: SQLite (file). Set `DATABASE_URL` to Postgres to switch.

> **Note on FIPS 140-3**: True FIPS is *module* certification. This app flags code-level **signals** of non-conformance and checks for usage of validated modules where detectable.

## Quickstart (Local)

```bash
# 0) Prereqs: Docker (or Python 3.11 + Node 20 if running without containers)

# 1) Run with Docker Compose
docker compose up --build

# UI: http://localhost:5173  (Nginx serving Vite build)
# API: http://localhost:8000/api/health
```

## Dev (without Docker)
```bash
# Backend (dev)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn services.api.main:app --reload --port 8000

# UI (dev)
cd ../ui
npm install
npm run dev  # opens Vite server (defaults to 5173)
```

## API
- `GET  /api/health`
- `POST /api/scans` JSON body: `{ "repo_url": "<https://...>", "token": "<optional>", "branch": "<optional>", "standards": ["FIPS-140-3","OWASP-ASVS","NIST-800-53"] }`
- `GET  /api/scans`
- `GET  /api/scans/:id`

## Ship on GKE (minimal)
```bash
# build/push
docker build -t gcr.io/<PROJECT>/compliance-api:latest backend
docker build -t gcr.io/<PROJECT>/compliance-ui:latest ui
docker push gcr.io/<PROJECT>/compliance-api:latest
docker push gcr.io/<PROJECT>/compliance-ui:latest

# deploy
kubectl apply -f k8s/ns.yaml
kubectl apply -f k8s/api-deploy.yaml
kubectl apply -f k8s/ui-deploy.yaml
# optional (Istio)
kubectl apply -f k8s/istio.yaml
```

## Deploy on Kind (Local Kubernetes)

### Prerequisites
- Docker
- Kind (Kubernetes in Docker)
- kubectl

### Quick Deployment
```bash
# Full deployment pipeline (recommended)
make all

# Or step by step:
make setup-kind      # Create Kind cluster with local registry
make build-images    # Build Docker images
make push-images     # Push to local registry
make deploy-ingress  # Deploy with NGINX ingress
```

### Access the Application
After deployment, you can access the application in several ways:

1. **Port Forwarding (simplest):**
   ```bash
   make port-forward
   # UI: http://localhost:8080
   # API: http://localhost:8081
   ```

2. **NGINX Ingress (recommended):**
   ```bash
   # Add to /etc/hosts (macOS/Linux) or C:\Windows\System32\drivers\etc\hosts (Windows)
   echo "127.0.0.1 compliance.local" | sudo tee -a /etc/hosts
   
   # Access at: http://compliance.local
   ```

### Management Commands
```bash
make status        # Show deployment status
make logs          # View application logs
make clean         # Remove application (keep cluster)
make destroy       # Destroy Kind cluster completely
make help          # Show all available commands
```

## Notes
- Backend installs `semgrep` and `bandit`. If not available at runtime, the API skips those tools gracefully.
- Extend rules in `backend/compliance/rules/` and mappings in `backend/compliance/mappings/`.
