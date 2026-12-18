variable "name" {
  description = "Cluster and resource name prefix"
  type        = string
  default     = "skyforge"
}

variable "environment" {
  description = "Environment name (dev or prod)"
  type        = string
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "eu-west-1"
}

variable "kubernetes_version" {
  description = "EKS control plane version"
  type        = string
  default     = "1.31"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.40.0.0/16"
}

variable "single_nat_gateway" {
  description = "One NAT gateway (cheap, dev) instead of one per AZ (resilient, prod)"
  type        = bool
  default     = true
}

variable "system_node_instance_types" {
  description = "Instance types for the small managed node group that runs Karpenter and core add-ons"
  type        = list(string)
  default     = ["m7g.large"]
}

variable "gitops_repo_url" {
  description = "Git repository Argo CD reconciles from"
  type        = string
  default     = "https://github.com/your-org/skyforge.git"
}

variable "github_repository" {
  description = "owner/repo allowed to assume the CI role through GitHub OIDC"
  type        = string
  default     = "your-org/skyforge"
}
