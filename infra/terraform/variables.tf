variable "aws_region" {
  type        = string
  description = "AWS region"
  default     = "me-central-1"
}

variable "project_name" {
  type        = string
  description = "Project name prefix"
  default     = "wiqayah-os"
}

variable "environment" {
  type        = string
  description = "Environment name"
  default     = "prod"
}

variable "domain_name" {
  type        = string
  description = "Public domain name that points to the ALB (e.g. wiqayah.example.com)"
}

variable "certificate_arn" {
  type        = string
  description = "ACM certificate ARN for domain_name"
}

variable "vpc_id" {
  type        = string
  description = "Existing VPC ID"
}

variable "public_subnet_ids" {
  type        = list(string)
  description = "Public subnet IDs (for ALB)"
}

variable "private_subnet_ids" {
  type        = list(string)
  description = "Private subnet IDs (for ECS tasks, RDS, EFS). If you don't have private subnets, you may reuse public_subnet_ids and set assign_public_ip=true."
}

variable "assign_public_ip" {
  type        = bool
  description = "Assign public IPs to ECS tasks (only if using public subnets)"
  default     = false
}

variable "image_tag" {
  type        = string
  description = "Docker image tag deployed to ECS (e.g. a git sha or v1.0.0)"
  default     = "latest"
}

variable "db_instance_class" {
  type        = string
  description = "RDS instance class"
  default     = "db.t4g.medium"
}

variable "db_allocated_storage" {
  type        = number
  description = "RDS allocated storage (GB)"
  default     = 50
}

variable "db_username" {
  type        = string
  description = "RDS master username"
  default     = "wiqayah"
}

variable "db_password" {
  type        = string
  description = "RDS master password"
  sensitive   = true
}

variable "db_name" {
  type        = string
  description = "Initial database name"
  default     = "wiqayah"
}

variable "web_desired_count" {
  type        = number
  description = "Web desired count"
  default     = 2
}

variable "api_desired_count" {
  type        = number
  description = "API desired count"
  default     = 2
}

variable "keycloak_desired_count" {
  type        = number
  description = "Keycloak desired count"
  default     = 1
}

variable "worker_desired_count" {
  type        = number
  description = "Worker desired count"
  default     = 1
}

variable "internal_shared_secret" {
  type        = string
  description = "Internal shared secret used by worker -> api. If empty, a random secret will be generated."
  default     = ""
  sensitive   = true
}

variable "default_tenant_id" {
  type        = string
  description = "Default tenant UUID"
  default     = "00000000-0000-0000-0000-000000000001"
}

variable "enable_dev_seed" {
  type        = bool
  description = "Enable demo seed endpoints (should be false in production)"
  default     = false
}

variable "cors_allow_origins" {
  type        = string
  description = "CORS allow origins (comma separated)"
  default     = ""
}

variable "keycloak_admin_user" {
  type        = string
  description = "Keycloak admin username"
  default     = "admin"
}

variable "keycloak_admin_password" {
  type        = string
  description = "Keycloak admin password. If empty, a random password will be generated."
  default     = ""
  sensitive   = true
}
