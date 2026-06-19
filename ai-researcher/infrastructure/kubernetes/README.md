# Kubernetes manifests for AI Researcher

This folder contains example Kubernetes manifests to deploy the `ai-researcher` API and a local Chroma vector store.

Quick apply (local / dev):

```bash
kubectl apply -f infrastructure/kubernetes/namespace.yaml
kubectl apply -f infrastructure/kubernetes/configmap.yaml
kubectl apply -f infrastructure/kubernetes/secret.example.yaml
kubectl apply -f infrastructure/kubernetes/api-deployment.yaml
kubectl apply -f infrastructure/kubernetes/api-service.yaml
kubectl apply -f infrastructure/kubernetes/chroma-deployment.yaml
kubectl apply -f infrastructure/kubernetes/chroma-service.yaml
kubectl apply -f infrastructure/kubernetes/ingress.yaml
```

Notes:
- Replace image references and secret values before applying in production.
- Use a real Ingress controller (NGINX, Traefik) and TLS certs for production.
- The Chroma manifest is a simple Deployment for development; for production use a managed vector DB or a StatefulSet with proper persistence and scaling.
