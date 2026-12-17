output "ecr_repository_url" {
  description = "AWS ECR repository URL for SatyaScan v2 API images"
  value       = aws_ecr_repository.satyascan.repository_url
}

output "github_oidc_role_arn" {
  description = "IAM Role ARN assumed by GitHub Actions via keyless OIDC"
  value       = aws_iam_role.github_actions.arn
}

output "ecs_cluster_name" {
  description = "ECS Fargate cluster name"
  value       = aws_ecs_cluster.satyascan.name
}

output "ecs_service_name" {
  description = "ECS Fargate service name"
  value       = aws_ecs_service.satyascan.name
}