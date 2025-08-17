#!/bin/bash

# Configure Kind cluster to access local registry
echo "Configuring Kind cluster to access local registry..."

# Get the Kind cluster name
CLUSTER_NAME=${1:-kubeapp}

# Create a ConfigMap to configure containerd to use the local registry
kubectl create configmap registry-config --from-file=registry.yaml -n kube-system 2>/dev/null || true

# Create registry.yaml for containerd configuration
cat > registry.yaml <<EOF
configs:
  "localhost:5002":
    tls:
      insecure_skip_verify: true
EOF

# Apply the configuration
kubectl create configmap registry-config --from-file=registry.yaml -n kube-system --dry-run=client -o yaml | kubectl apply -f -

# Restart the containerd service in the Kind node
echo "Restarting containerd in Kind node..."
docker exec ${CLUSTER_NAME}-control-plane systemctl restart containerd

echo "Registry configuration complete!"
echo "You may need to restart the pods to pick up the new registry configuration."
