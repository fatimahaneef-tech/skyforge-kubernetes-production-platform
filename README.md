<p align="center">
  <img src="docs/assets/banner.svg" alt="Skyforge: production-grade, secure GitOps platform on Amazon EKS" width="100%">
</p>

<p align="center">
  <img alt="Kubernetes" src="https://img.shields.io/badge/Kubernetes-1.31-326CE5?logo=kubernetes&logoColor=white">
  <img alt="Amazon EKS" src="https://img.shields.io/badge/Amazon%20EKS-Karpenter-FF9900?logo=amazonwebservices&logoColor=white">
  <img alt="Terraform" src="https://img.shields.io/badge/Terraform-IaC-7B42BC?logo=terraform&logoColor=white">
  <img alt="Argo CD" src="https://img.shields.io/badge/GitOps-Argo%20CD-EF7B4D?logo=argo&logoColor=white">
  <img alt="Sigstore" src="https://img.shields.io/badge/Supply%20chain-cosign%20%2B%20SBOM-2E7D32?logo=sigstore&logoColor=white">
  <img alt="Prometheus" src="https://img.shields.io/badge/SLOs-Prometheus%20%2B%20Grafana-E6522C?logo=prometheus&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue">
</p>

<p align="center">
  <b>One <code>git push</code> → tested, scanned, signed, deployed with a canary, watched by SLOs, and scaled from zero.</b>
</p>

---

## Why this project exists

Most Kubernetes portfolio projects stop at `kubectl apply`. Real platform teams are hired for what comes after: **GitOps, infrastructure as code, supply-chain security, autoscaling that saves money, and observability tied to SLOs.**

Skyforge is a complete, production-shaped platform built around exactly those skills. It runs a small but real event-driven shop (storefront → orders API → Redis queue → workers) on Amazon EKS, and everything — the cluster, the add-ons, the policies, the dashboards and the app — is declared in this repository.

| What teams hire for | Where it is in Skyforge |
|---|---|
| Kubernetes in production | Hardened workloads, PDBs, topology spread, probes, PSA `restricted`, default-deny NetworkPolicies |
| Infrastructure as Code | Terraform: VPC, EKS 1.31, Karpenter, Pod Identity, GitHub OIDC, Argo CD bootstrap |
| GitOps / CD | Argo CD app-of-apps, ApplicationSets per environment, sync waves, self-healing |
| DevSecOps | Trivy gate, SBOM + provenance, keyless cosign, Kyverno signature verification, policy tests in CI |
| Reliability / SRE | Canary releases with automated Prometheus analysis, multi-window burn-rate SLO alerts, runbook |
| Cost (FinOps) | Karpenter Spot + Graviton + consolidation, KEDA scale-to-zero, multi-arch images |
| Platform engineering | Golden-path repo layout, reusable overlays, Renovate-driven upgrades |

---

## Table of contents

- [Architecture](#architecture)
- [Commit to production](#commit-to-production)
- [Three layers of autoscaling](#three-layers-of-autoscaling)
- [Repository layout](#repository-layout)
- [Run it](#run-it)
- [Verified](#verified)
- [Security](#security)
- [Observability and SLOs](#observability-and-slos)
- [Cost](#cost)
- [Design decisions](#design-decisions)
- [Roadmap](#roadmap)

---

## Architecture

<p align="center"><img src="docs/diagrams/architecture.png" alt="Skyforge architecture on AWS: Route 53, NLB, ingress-nginx, storefront, orders-api, Redis, KEDA-scaled workers, Argo CD, Prometheus, Grafana, Karpenter Spot and Graviton nodes, Secrets Manager" width="92%"></p>

> Editable version: [`docs/diagrams/skyforge.drawio`](docs/diagrams/skyforge.drawio) — open it at [app.diagrams.net](https://app.diagrams.net) (two pages: Architecture, GitOps delivery).

**Request path.** Shoppers hit Route 53 → an internet-facing NLB → ingress-nginx. `/` goes to the **storefront**; `/api` goes to **orders-api**, which validates the order, stores it, and pushes its ID onto a Redis list. **order-worker** pods pull from that list and fulfil orders. KEDA watches the list length and scales workers from 0/1 up to 30.

**Control path.** Terraform creates the network, the cluster, Karpenter and Argo CD, then hands over to Git: Argo CD reconciles every add-on (ingress-nginx, cert-manager, kube-prometheus-stack, KEDA, Argo Rollouts, Kyverno, External Secrets) and both app environments from this repository.

```mermaid
sequenceDiagram
    autonumber
    participant U as Shopper
    participant I as ingress-nginx
    participant A as orders-api
    participant R as Redis
    participant K as KEDA
    participant W as order-worker
    U->>I: POST /api/orders
    I->>A: route /api (stable or canary)
    A->>R: SET order:{id}, LPUSH orders:queue
    A-->>U: 202 Accepted {id, status: queued}
    K->>R: poll LLEN orders:queue
    K->>W: scale 0 → N (1 pod per 20 orders)
    W->>R: BRPOP orders:queue
    W->>R: SET order:{id} status=fulfilled
    U->>A: GET /api/orders/{id}
    A-->>U: {status: fulfilled}
```

---

## Commit to production

<p align="center"><img src="docs/diagrams/gitops-flow.png" alt="Pipeline: commit, pytest and hadolint, multi-arch build, Trivy gate, SBOM and cosign signing, GHCR, dev overlay auto-commit, prod promotion PR, Argo CD, Kyverno signature check, Argo Rollouts canary, Prometheus analysis" width="100%"></p>

1. **Test** — `pytest` for both services, `hadolint` for every Dockerfile.
2. **Build** — Buildx builds `linux/amd64` + `linux/arm64` images with SBOM and max-mode provenance.
3. **Scan** — Trivy fails the build on fixable HIGH/CRITICAL CVEs and uploads SARIF to GitHub code scanning.
4. **Sign** — cosign signs each image digest keylessly with the workflow's GitHub OIDC identity.
5. **Deploy dev** — a bot commits the new tag to `k8s/overlays/dev`; Argo CD syncs it within minutes.
6. **Promote prod** — the same tag arrives as a pull request on `k8s/overlays/prod`. Merging is the release.
7. **Admit** — Kyverno rejects any prod pod whose image was not signed by this repo's `main` workflow.
8. **Canary** — Argo Rollouts sends 20% then 50% of traffic to the new version; a Prometheus analysis aborts and rolls back if the success rate drops below 99%.

Infrastructure follows the same idea: `ci-infra.yaml` runs `fmt`, `validate`, tflint and Checkov on every pull request, and plans/applies through a GitHub OIDC role (no stored AWS keys).

---

## Three layers of autoscaling

<p align="center"><img src="docs/diagrams/autoscaling.png" alt="HPA scales orders-api on CPU, KEDA scales order-worker on queue length, Karpenter adds Spot and Graviton nodes for pending pods" width="88%"></p>

| Layer | Tool | Signal | Range |
|---|---|---|---|
| API pods | HPA | CPU 65% | 3 → 20 (prod) |
| Worker pods | KEDA | Redis list length, 1 pod per 20 orders | 1 → 30 (prod), **0** → 20 (dev) |
| Nodes | Karpenter | Pending pods | Spot first, Graviton or x86, consolidated after 1 min |

---

## Repository layout

```text
skyforge/
├── apps/                         # the workload
│   ├── storefront/               #   static UI on nginx-unprivileged
│   ├── orders-api/               #   FastAPI + Prometheus metrics + tests
│   └── order-worker/             #   queue consumer, graceful SIGTERM + tests
├── k8s/
│   ├── base/                     # Rollout, Deployments, HPA, KEDA, PDB, NetworkPolicies, Ingress, ServiceMonitors
│   └── overlays/{dev,prod}/      # per-environment sizing, secrets strategy, hosts
├── gitops/
│   ├── bootstrap/root-app.yaml   # app of apps
│   ├── argocd/                   # AppProjects, platform add-ons (sync waves), ApplicationSets
│   └── values/                   # Helm values for every add-on
├── platform/
│   ├── kyverno-policies/         # admission policies incl. cosign verification
│   ├── karpenter/                # NodePool + EC2NodeClass
│   ├── observability/            # SLO recording/alerting rules, Grafana dashboard
│   └── cluster-config/           # ClusterIssuer, ClusterSecretStore
├── infra/terraform/              # VPC, EKS, Karpenter, Argo CD, IAM (OIDC + Pod Identity)
├── .github/workflows/            # ci-apps, ci-k8s, ci-infra
├── tests/policies/               # Kyverno CLI fixtures (a pod that must be rejected)
├── local/                        # kind cluster + one-command local stack
└── docs/                         # diagrams (.png + .drawio), runbook, security, cost, ADRs
```

---

## Run it

### Option A · Laptop (kind, about 5 minutes)

```bash
make up          # kind cluster, builds images, installs ingress-nginx, KEDA, Rollouts, Prometheus, Redis, the app
echo "127.0.0.1 skyforge-dev.example.com" | sudo tee -a /etc/hosts
open http://skyforge-dev.example.com:8080
make load        # 500 orders → watch KEDA scale order-worker
make down
```

Without Kubernetes: `docker compose up --build`, then open http://localhost:8080.

### Option B · AWS (EKS)

```bash
cd infra/terraform
cp envs/backend.hcl.example envs/dev.backend.hcl     # your S3 state bucket + lock table
terraform init -backend-config=envs/dev.backend.hcl
terraform apply -var-file=envs/dev.tfvars            # ~20 min: VPC, EKS, Karpenter, Argo CD, root app
$(terraform output -raw kubeconfig_command)
kubectl -n argocd get applications                   # everything else syncs from Git
```

Before the first apply, replace `your-org` with your GitHub user or organisation (`grep -rl your-org . | xargs sed -i 's/your-org/<you>/g'`) and create the secret `skyforge/prod/redis` in AWS Secrets Manager.

---

## Verified

Everything below was run against this exact repository:

| Check | Tool | Result |
|---|---|---|
| Unit tests | pytest | 6 passed (API: create, read, validation, metrics; worker: fulfil, idle/stop) |
| End-to-end | orders-api + order-worker + real Redis 7 | 20 orders queued → 20 fulfilled, queue drained to 0, metrics exported, graceful SIGTERM |
| Kubernetes schemas | kubeconform (strict, K8s 1.31 + CRD schemas for Rollouts, KEDA, Karpenter, Kyverno, Argo CD, ESO, Prometheus Operator) | **85 / 85 valid** |
| Admission policies | Kyverno CLI | dev + prod workloads: 16 pass, 0 fail · deliberately bad pod: rejected by all 4 rules |
| Workflows | actionlint | clean |
| Dockerfiles | hadolint | clean |
| Terraform | `fmt -check` | clean (`validate` runs in CI, where the provider registry is reachable) |

`make test`, `make validate` and `make lint` reproduce these locally; `ci-k8s.yaml` runs the same checks on every pull request.

---

## Security

Highlights (full table in [`docs/security.md`](docs/security.md)):

- **Signed supply chain:** SBOM + provenance on every image, keyless cosign signatures, and Kyverno that only admits images signed by this repo's `main` workflow in prod.
- **Hardened by default:** PSA `restricted`, non-root, read-only root filesystem, all capabilities dropped, seccomp `RuntimeDefault`, no service-account tokens mounted.
- **Zero-trust network:** default-deny ingress and egress, with explicit allows only.
- **No static credentials:** GitHub → AWS via OIDC; External Secrets reads AWS Secrets Manager via EKS Pod Identity.

---

## Observability and SLOs

**SLO:** orders-api availability **99.9%** over 30 days (error budget 0.1%).

| Alert | Fires when | Severity |
|---|---|---|
| OrdersApiErrorBudgetFastBurn | error ratio > 14.4× budget over 1 h **and** 5 min | critical |
| OrdersApiErrorBudgetSlowBurn | error ratio > 6× budget over 6 h **and** 1 h | warning |
| OrdersApiHighLatency | p95 > 300 ms for 10 min | warning |
| OrderQueueBacklog | > 500 orders waiting for 10 min | warning |
| PodCrashLooping | > 3 restarts in 15 min | warning |

Each alert links to its section in the [runbook](docs/runbook.md). The Grafana dashboard **Skyforge / Service Overview** (availability, error budget left, orders/min, queue depth, RPS by status, p50/p95/p99, worker throughput, replicas, CPU) is loaded automatically from `platform/observability/grafana-dashboard.yaml`.

---

## Cost

Spot + Graviton through Karpenter, consolidation of under-used nodes, KEDA scale-to-zero in dev, multi-arch images, enforced resource requests and a single NAT gateway in dev. Details: [`docs/cost.md`](docs/cost.md).

---

## Design decisions

Short ADRs in [`docs/decisions.md`](docs/decisions.md): Argo CD app-of-apps, Kustomize vs Helm, Karpenter vs Cluster Autoscaler, KEDA vs HPA for queues, canary analysis, Kyverno, Pod Identity vs IRSA.

---

## Roadmap

- [ ] OpenTelemetry traces + Grafana Tempo, logs with Loki
- [ ] Multi-cluster: second region with Argo CD cluster generator
- [ ] GPU NodePool and an LLM inference service behind the same platform
- [ ] OpenCost per-namespace cost reports
- [ ] Chaos experiments (node termination, Redis failover) with LitmusChaos

---

<p align="center"><sub>Built with Kubernetes, Terraform, Argo CD, Karpenter, KEDA, Argo Rollouts, Kyverno, Sigstore, Trivy, Prometheus and Grafana · MIT licensed</sub></p>
