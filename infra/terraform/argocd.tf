# Argo CD, then a single root Application. From here on, Git is the source of truth.
resource "helm_release" "argocd" {
  namespace        = "argocd"
  create_namespace = true
  name             = "argo-cd"
  repository       = "https://argoproj.github.io/argo-helm"
  chart            = "argo-cd"
  version          = "7.7.10"
  wait             = true

  values = [yamlencode({
    global     = { tolerations = [{ key = "CriticalAddonsOnly", operator = "Exists" }] }
    configs    = { params = { "server.insecure" = true } }
    server     = { metrics = { enabled = true } }
    controller = { metrics = { enabled = true } }
  })]

  depends_on = [helm_release.karpenter]
}

resource "helm_release" "root_app" {
  namespace  = "argocd"
  name       = "root"
  repository = "https://argoproj.github.io/argo-helm"
  chart      = "argocd-apps"
  version    = "2.0.2"

  values = [yamlencode({
    applications = {
      root = {
        namespace  = "argocd"
        project    = "default"
        finalizers = ["resources-finalizer.argocd.argoproj.io"]
        source = {
          repoURL        = var.gitops_repo_url
          targetRevision = "main"
          path           = "gitops/argocd"
          directory      = { recurse = true }
        }
        destination = { server = "https://kubernetes.default.svc", namespace = "argocd" }
        syncPolicy  = { automated = { prune = true, selfHeal = true } }
      }
    }
  })]

  depends_on = [helm_release.argocd]
}
