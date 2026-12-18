# Cost engineering (FinOps)

| Lever | How Skyforge uses it | Typical effect |
|---|---|---|
| Spot capacity | Karpenter NodePool allows Spot first, On-Demand fallback; interruption queue drains nodes gracefully | Spot is often far cheaper than On-Demand for the same instance |
| Graviton (arm64) | Images are built for amd64 **and** arm64, so Karpenter can pick the cheaper Graviton nodes | Better price-performance for most stateless services |
| Consolidation | `WhenEmptyOrUnderutilized` repacks pods and removes idle nodes after 1 minute | No paying for half-empty nodes |
| Scale to zero | KEDA scales `order-worker` to 0 in dev when the queue is empty | Idle environments cost close to nothing |
| Right-sizing | Every container has requests (enforced by Kyverno); HPA targets 65–70% CPU | Predictable bin-packing |
| Cheap dev network | One NAT gateway in dev, one per AZ in prod (`single_nat_gateway`) | Avoids paying for HA where it is not needed |
| Small system pool | 2× `m7g.large` for core add-ons only; everything else on Karpenter nodes | Minimal always-on spend |

Next step for a real team: add Kubecost or OpenCost for per-namespace cost reports.
