# ADK Code Security Compliance Analyzer - Kind Deployment Makefile

# Configuration
REGISTRY ?= localhost:5002
NAMESPACE ?= compliance
CLUSTER_NAME ?= kubeapp
API_IMAGE ?= $(REGISTRY)/compliance-api:latest
UI_IMAGE ?= $(REGISTRY)/compliance-ui:latest

# Colors for output
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

.PHONY: help setup-kind build-images push-images deploy clean destroy logs status

# Default target
help:
	@echo "$(GREEN)ADK Code Security Compliance Analyzer - Kind Deployment$(NC)"
	@echo ""
	@echo "$(YELLOW)Available targets:$(NC)"
	@echo "  setup-kind      - Create Kind cluster with local registry"
	@echo "  build-images    - Build Docker images for API and UI"
	@echo "  push-images     - Push images to local registry"
	@echo "  deploy          - Deploy application to Kind cluster"
	@echo "  deploy-ingress  - Deploy with NGINX ingress (recommended)"
	@echo "  deploy-istio    - Deploy with Istio ingress (optional)"
	@echo "  status          - Show deployment status"
	@echo "  logs            - Show logs from pods"
	@echo "  port-forward    - Forward ports for local access"
	@echo "  clean           - Remove application from cluster"
	@echo "  destroy         - Destroy Kind cluster and registry"
	@echo "  help            - Show this help message"

# Setup Kind cluster with local registry
setup-kind:
	@echo "$(GREEN)Setting up Kind cluster with local registry...$(NC)"
	@if kind get clusters | grep -q $(CLUSTER_NAME); then \
		echo "$(YELLOW)Cluster $(CLUSTER_NAME) already exists$(NC)"; \
	else \
		echo "$(GREEN)Creating Kind cluster...$(NC)"; \
		kind create cluster --name $(CLUSTER_NAME) --config kind-config.yaml; \
	fi
	@echo "$(GREEN)Starting local registry...$(NC)"
	@docker run -d --name registry --restart=always -p 5002:5000 registry:2 || true
	@echo "$(GREEN)Registry setup complete!$(NC)"
	@echo "$(YELLOW)Note: For existing clusters, you may need to manually configure registry access$(NC)"
	@echo "$(GREEN)Kind cluster setup complete!$(NC)"

# Build Docker images
build-images:
	@echo "$(GREEN)Building API image...$(NC)"
	docker build -t $(API_IMAGE) ./backend
	@echo "$(GREEN)Building UI image...$(NC)"
	docker build -t $(UI_IMAGE) ./ui
	@echo "$(GREEN)Images built successfully!$(NC)"

# Push images to local registry
push-images:
	@echo "$(GREEN)Pushing images to local registry...$(NC)"
	docker push $(API_IMAGE)
	docker push $(UI_IMAGE)
	@echo "$(GREEN)Images pushed successfully!$(NC)"

# Deploy application to Kind cluster
deploy:
	@echo "$(GREEN)Deploying application to Kind cluster...$(NC)"
	@kubectl apply -f k8s/ns.yaml
	@kubectl apply -f k8s/api-deploy.yaml
	@kubectl apply -f k8s/ui-deploy.yaml
	@echo "$(GREEN)Deployment complete!$(NC)"
	@echo "$(YELLOW)Waiting for pods to be ready...$(NC)"
	@kubectl wait --for=condition=ready pod -l app=api -n $(NAMESPACE) --timeout=300s
	@kubectl wait --for=condition=ready pod -l app=ui -n $(NAMESPACE) --timeout=300s
	@echo "$(GREEN)All pods are ready!$(NC)"

# Deploy with NGINX ingress (recommended)
deploy-ingress:
	@echo "$(GREEN)Installing NGINX Ingress Controller...$(NC)"
	@kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
	@echo "$(YELLOW)Waiting for NGINX Ingress Controller to be ready...$(NC)"
	@kubectl wait --namespace ingress-nginx --for=condition=ready pod --selector=app.kubernetes.io/component=controller --timeout=300s
	@echo "$(GREEN)Deploying application with NGINX Ingress...$(NC)"
	@kubectl apply -f k8s/ns.yaml
	@kubectl apply -f k8s/api-deploy.yaml
	@kubectl apply -f k8s/ui-deploy.yaml
	@kubectl apply -f k8s/ingress.yaml
	@echo "$(GREEN)NGINX Ingress deployment complete!$(NC)"
	@echo "$(YELLOW)Add 'compliance.local' to your /etc/hosts file pointing to 127.0.0.1$(NC)"
	@echo "$(YELLOW)Application will be available at: http://compliance.local$(NC)"

# Deploy with Istio ingress (optional)
deploy-istio:
	@echo "$(GREEN)Installing Istio...$(NC)"
	@istioctl install --set profile=demo -y
	@echo "$(GREEN)Deploying application with Istio...$(NC)"
	@kubectl apply -f k8s/ns.yaml
	@kubectl label namespace $(NAMESPACE) istio-injection=enabled
	@kubectl apply -f k8s/api-deploy.yaml
	@kubectl apply -f k8s/ui-deploy.yaml
	@kubectl apply -f k8s/istio.yaml
	@echo "$(GREEN)Istio deployment complete!$(NC)"

# Show deployment status
status:
	@echo "$(GREEN)Cluster Status:$(NC)"
	@kubectl cluster-info
	@echo ""
	@echo "$(GREEN)Namespace Status:$(NC)"
	@kubectl get all -n $(NAMESPACE)
	@echo ""
	@echo "$(GREEN)Pod Status:$(NC)"
	@kubectl get pods -n $(NAMESPACE) -o wide
	@echo ""
	@echo "$(GREEN)Service Status:$(NC)"
	@kubectl get svc -n $(NAMESPACE)

# Show logs from pods
logs:
	@echo "$(GREEN)API Logs:$(NC)"
	@kubectl logs -f deployment/api -n $(NAMESPACE) --tail=50 || true
	@echo ""
	@echo "$(GREEN)UI Logs:$(NC)"
	@kubectl logs -f deployment/ui -n $(NAMESPACE) --tail=50 || true

# Port forward for local access
port-forward:
	@echo "$(GREEN)Starting port forwarding...$(NC)"
	@echo "$(YELLOW)UI will be available at: http://localhost:8080$(NC)"
	@echo "$(YELLOW)API will be available at: http://localhost:8081$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to stop port forwarding$(NC)"
	@kubectl port-forward -n $(NAMESPACE) svc/ui 8080:80 &
	@kubectl port-forward -n $(NAMESPACE) svc/api 8081:80 &
	@wait

# Clean up application (keep cluster)
clean:
	@echo "$(YELLOW)Removing application from cluster...$(NC)"
	@kubectl delete -f k8s/ui-deploy.yaml --ignore-not-found=true
	@kubectl delete -f k8s/api-deploy.yaml --ignore-not-found=true
	@kubectl delete -f k8s/ingress.yaml --ignore-not-found=true
	@kubectl delete -f k8s/istio.yaml --ignore-not-found=true
	@kubectl delete -f k8s/ns.yaml --ignore-not-found=true
	@echo "$(GREEN)Application removed!$(NC)"

# Destroy Kind cluster and registry
destroy:
	@echo "$(RED)Destroying Kind cluster and registry...$(NC)"
	@kind delete cluster --name $(CLUSTER_NAME) || true
	@docker stop registry || true
	@docker rm registry || true
	@echo "$(GREEN)Cleanup complete!$(NC)"

# Full deployment pipeline
all: setup-kind build-images push-images load-images deploy
	@echo "$(GREEN)Full deployment complete!$(NC)"
	@echo "$(YELLOW)Run 'make port-forward' to access the application$(NC)"

# Load images into Kind cluster
load-images:
	@echo "$(GREEN)Loading images into Kind cluster...$(NC)"
	@kind load docker-image $(API_IMAGE) --name $(CLUSTER_NAME)
	@kind load docker-image $(UI_IMAGE) --name $(CLUSTER_NAME)
	@echo "$(GREEN)Images loaded successfully!$(NC)"

# Quick local development with Docker Compose
local:
	@echo "$(GREEN)Starting local development with Docker Compose...$(NC)"
	docker compose up --build

# Stop local development
local-stop:
	@echo "$(YELLOW)Stopping local development...$(NC)"
	docker compose down

# Show cluster info
info:
	@echo "$(GREEN)Kind Clusters:$(NC)"
	@kind get clusters
	@echo ""
	@echo "$(GREEN)Docker Images:$(NC)"
	@docker images | grep compliance || echo "No compliance images found"
	@echo ""
	@echo "$(GREEN)Registry Status:$(NC)"
	@docker ps | grep registry || echo "Registry not running"
