variable "aws_region" {
  description = "AWS region for deploying SatyaScan v2 infrastructure"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Base name for all AWS resources"
  type        = string
  default     = "satyascan-v2"
}

variable "github_repo" {
  description = "GitHub repository allowed to assume the OIDC deploy role (owner/repo)"
  type        = string
  default     = "Vidit2406/SatyaScan-v2"
}

variable "image_tag" {
  description = "Immutable container image tag deployed to ECS"
  type        = string
  default     = "initial"
}

variable "vpc_id" {
  description = "Target VPC ID for the ECS service security group"
  type        = string
  default     = "vpc-00000000000000000"
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for ECS Fargate tasks (no public IP exposure)"
  type        = list(string)
  default     = ["subnet-00000000000000001", "subnet-00000000000000002"]
}

variable "allowed_ingress_cidrs" {
  description = "Internal CIDR blocks allowed to reach port 8000 (e.g., ALB/VPC CIDR)"
  type        = list(string)
  default     = ["10.0.0.0/16"]
}

variable "task_cpu" {
  description = "Fargate task CPU units (1024 = 1 vCPU)"
  type        = number
  default     = 1024
}

variable "task_memory" {
  description = "Fargate task memory in MiB (2048 MiB for PyTorch CPU inference)"
  type        = number
  default     = 2048
}