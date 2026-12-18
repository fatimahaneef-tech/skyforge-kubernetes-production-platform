output "cluster_name" {
  value = module.eks.cluster_name
}

output "kubeconfig_command" {
  value = "aws eks update-kubeconfig --region ${var.region} --name ${module.eks.cluster_name}"
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_terraform.arn
}

output "argocd_port_forward" {
  value = "kubectl -n argocd port-forward svc/argo-cd-argocd-server 8080:80"
}
