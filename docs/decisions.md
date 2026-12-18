# Design decisions

**ADR-1 · Argo CD with app-of-apps + ApplicationSets.** One root Application owns everything; an ApplicationSet renders one Application per environment. Adding an environment is one list entry. Flux would also work; Argo CD was chosen for its UI and its wide adoption.

**ADR-2 · Kustomize for the workload, Helm for third-party add-ons.** The app is small and owned in-house, so plain YAML with overlays stays readable. Upstream charts are consumed through Argo CD multi-source Applications with values in Git.

**ADR-3 · Karpenter instead of Cluster Autoscaler.** Karpenter picks instance types per pending pod (Spot, Graviton), provisions in seconds and consolidates. The managed node group is kept tiny for Karpenter itself.

**ADR-4 · KEDA for the worker, HPA for the API.** CPU is a poor signal for a queue consumer; queue length is the real demand. KEDA also allows scale-to-zero.

**ADR-5 · Canary with automated analysis.** Argo Rollouts shifts 20% → 50% → 100% through ingress-nginx and aborts if the Prometheus success rate drops below 99%. Bad releases roll back without a human.

**ADR-6 · Policy as code at admission.** Kyverno policies are YAML, testable with the Kyverno CLI in CI, and verify cosign signatures natively.

**ADR-7 · Pod Identity over IRSA for new roles.** EKS Pod Identity needs no OIDC trust policy per role and is simpler to rotate; IRSA is kept only where an add-on still expects it (EBS CSI).
