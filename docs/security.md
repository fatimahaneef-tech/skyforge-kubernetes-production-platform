# Security model

| Layer | Control | Where |
|---|---|---|
| Supply chain | Images built in CI only, multi-arch, with SBOM + SLSA provenance | `.github/workflows/ci-apps.yaml` |
| Supply chain | Trivy blocks fixable HIGH/CRITICAL CVEs; results go to GitHub code scanning | `ci-apps.yaml` |
| Supply chain | Keyless cosign signatures (GitHub OIDC → Sigstore); prod only admits images signed by this repo's workflow on `main` | `platform/kyverno-policies/verify-image-signatures.yaml` |
| Admission | Kyverno enforces requests/limits, pinned tags, non-root, read-only root FS, probes | `platform/kyverno-policies/` |
| Pod | Pod Security Admission `restricted` on app namespaces; `seccomp: RuntimeDefault`; all capabilities dropped | `k8s/overlays/*/namespace.yaml` |
| Network | Default-deny NetworkPolicies; only ingress → web/api, api/worker → Redis, monitoring → scrape | `k8s/base/networkpolicies.yaml` |
| Secrets | No secrets in Git for prod: External Secrets + AWS Secrets Manager via EKS Pod Identity | `k8s/overlays/prod/external-secret.yaml`, `infra/terraform/iam.tf` |
| Identity | CI → AWS with short-lived GitHub OIDC tokens; no long-lived access keys | `infra/terraform/iam.tf` |
| Nodes | IMDSv2 required, hop limit 1, encrypted gp3 volumes | `platform/karpenter/nodepools.yaml` |
| Change control | Prod changes only through reviewed pull requests; Argo CD self-heals drift | `gitops/argocd/apps/skyforge.yaml` |
| IaC | `terraform validate`, tflint and Checkov on every infra PR | `.github/workflows/ci-infra.yaml` |

**Known trade-offs.** The CI Terraform role uses `AdministratorAccess` to keep the demo simple; scope it with a permissions boundary in a real account. The dev overlay uses a throwaway Redis password from a `secretGenerator`, which is fine for a disposable cluster and never used in prod.
