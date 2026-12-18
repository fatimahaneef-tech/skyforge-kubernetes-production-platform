#!/usr/bin/env bash
# Local run of the whole stack on kind: Argo CD-free, so it starts in a few minutes on a laptop.
# Needs: docker, kind, kubectl, helm, kustomize.
set -euo pipefail
cd "$(dirname "$0")/.."

kind create cluster --config local/kind-config.yaml || true

for svc in storefront orders-api order-worker; do
  docker build -t "ghcr.io/your-org/skyforge-${svc}:1.0.0" "apps/${svc}"
  kind load docker-image --name skyforge "ghcr.io/your-org/skyforge-${svc}:1.0.0"
done

kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/kind/deploy.yaml
helm repo add kedacore https://kedacore.github.io/charts
helm repo add argo https://argoproj.github.io/argo-helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
helm upgrade --install keda kedacore/keda -n keda --create-namespace --wait
helm upgrade --install argo-rollouts argo/argo-rollouts -n argo-rollouts --create-namespace --wait
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack -n monitoring --create-namespace \
  --set grafana.sidecar.dashboards.searchNamespace=ALL --wait

kubectl wait -n ingress-nginx --for=condition=ready pod -l app.kubernetes.io/component=controller --timeout=180s
kustomize build k8s/overlays/dev | kubectl apply --server-side -f -
helm upgrade --install redis bitnami/redis -n skyforge-dev -f gitops/values/redis-dev.yaml --wait
kubectl apply -k platform/observability

echo
echo "Skyforge is up:  add '127.0.0.1 skyforge-dev.example.com' to /etc/hosts, then open http://skyforge-dev.example.com:8080"
echo "Load test:       make load"
echo "Grafana:         kubectl -n monitoring port-forward svc/kube-prometheus-stack-grafana 3000:80"
