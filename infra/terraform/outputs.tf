output "alb_dns_name" {
  value       = aws_lb.this.dns_name
  description = "ALB DNS name"
}

output "ecr_api" {
  value       = aws_ecr_repository.api.repository_url
  description = "ECR repository URL for API"
}

output "ecr_web" {
  value       = aws_ecr_repository.web.repository_url
  description = "ECR repository URL for Web"
}

output "ecr_worker" {
  value       = aws_ecr_repository.worker.repository_url
  description = "ECR repository URL for Worker"
}

output "ecr_keycloak" {
  value       = aws_ecr_repository.keycloak.repository_url
  description = "ECR repository URL for Keycloak"
}

output "rds_endpoint" {
  value       = aws_db_instance.postgres.address
  description = "RDS endpoint host"
}

output "internal_shared_secret" {
  value       = local.internal_secret
  description = "Generated/used internal secret (store securely)"
  sensitive   = true
}

output "keycloak_admin_user" {
  value       = local.keycloak_admin_user
  description = "Keycloak admin username"
}

output "keycloak_admin_password" {
  value       = local.keycloak_admin_password
  description = "Keycloak admin password (store securely)"
  sensitive   = true
}

output "web_url" {
  value       = "https://${var.domain_name}/"
  description = "Public Web URL"
}

output "api_url" {
  value       = "https://${var.domain_name}/api"
  description = "Public API base URL"
}

output "keycloak_url" {
  value       = "https://${var.domain_name}/auth"
  description = "Public Keycloak base URL"
}
