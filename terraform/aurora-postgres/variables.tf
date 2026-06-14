variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "cluster_identifier" {
  description = "Aurora cluster identifier"
  type        = string
  default     = "easy-pg-lab"
}

variable "engine_version" {
  description = "Aurora PostgreSQL engine version"
  type        = string
  default     = "16.1"
}

variable "instance_class" {
  description = "DB instance class"
  type        = string
  default     = "db.t3.medium"
}

variable "instance_count" {
  description = "Number of DB instances (1 writer + N-1 readers)"
  type        = number
  default     = 1
}

variable "master_username" {
  description = "Master DB username"
  type        = string
  default     = "postgres"
}

variable "master_password" {
  description = "Master DB password"
  type        = string
  sensitive   = true
}

variable "database_name" {
  description = "Name of the initial database"
  type        = string
  default     = "lab"
}

variable "db_subnet_group_name" {
  description = "Name of an existing DB subnet group"
  type        = string
}

variable "vpc_security_group_ids" {
  description = "List of VPC security group IDs"
  type        = list(string)
}

variable "enable_performance_insights" {
  description = "Enable Aurora Performance Insights"
  type        = bool
  default     = true
}

variable "backup_retention_period" {
  description = "Automated backup retention in days"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Tags applied to all resources"
  type        = map(string)
  default = {
    Project   = "easy-pg-lab"
    ManagedBy = "terraform"
  }
}
