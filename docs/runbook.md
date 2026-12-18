# Runbook

Every alert in `platform/observability/slo-rules.yaml` links to a section here.
First step for any alert: open **Grafana → Skyforge / Service Overview** and the **Argo CD** UI.

## OrdersApiErrorBudgetFastBurn
**Meaning:** 5xx ratio is 14.4× the 0.1% budget over both 1 h and 5 min. At this pace the 30-day budget is gone in about 2 days.
1. Was there a deploy in the last hour? `kubectl argo rollouts get rollout orders-api -n skyforge-prod`
   - Canary in progress → `kubectl argo rollouts abort orders-api -n skyforge-prod` (traffic returns to stable).
   - Already promoted → revert the image-bump commit in `k8s/overlays/prod`; Argo CD rolls back.
2. No deploy → check Redis: `kubectl -n skyforge-prod get pods -l app.kubernetes.io/name=redis` and `/readyz` failures in logs.
3. Post an incident note with the error-budget figure from the dashboard.

## OrdersApiErrorBudgetSlowBurn
Same checks as above with less urgency; open a ticket and review within the working day.

## OrdersApiHighLatency
1. Check HPA: `kubectl -n skyforge-prod get hpa orders-api` — at max replicas? Raise `maxReplicas` in the prod overlay.
2. Check pending pods: `kubectl get pods -A --field-selector=status.phase=Pending` — if pending, inspect Karpenter logs and NodePool limits.
3. Check Redis latency: `redis-cli --latency` from a debug pod.

## OrderQueueBacklog
1. `kubectl -n skyforge-prod get scaledobject order-worker` — is it `READY` and `ACTIVE`?
2. Workers at `maxReplicaCount` (30)? Raise it, or look for a slow dependency in worker logs.
3. Workers crash-looping? See PodCrashLooping.

## PodCrashLooping
1. `kubectl -n <ns> describe pod <pod>` and `kubectl -n <ns> logs <pod> --previous`.
2. Kyverno denial or policy report? `kubectl get policyreport -A`.
3. OOMKilled → raise the memory limit in the overlay through a pull request (never `kubectl edit`; Argo CD will revert it).

## Break-glass
Argo CD self-heals drift, so manual changes are reverted. For an emergency change:
`kubectl -n argocd patch application skyforge-prod --type merge -p '{"spec":{"syncPolicy":null}}'`,
fix, then commit the same change to Git and re-enable auto-sync.
