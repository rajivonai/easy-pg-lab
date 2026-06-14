terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

# ── Cluster parameter group ───────────────────────────────────────────────────

resource "aws_rds_cluster_parameter_group" "this" {
  name        = "${var.cluster_identifier}-params"
  family      = "aurora-postgresql${split(".", var.engine_version)[0]}"
  description = "easy-pg-lab Aurora PostgreSQL cluster parameters"

  parameter {
    name  = "shared_preload_libraries"
    value = "pg_stat_statements,auto_explain"
  }
  parameter {
    name  = "pg_stat_statements.track"
    value = "all"
  }
  parameter {
    name  = "log_min_duration_statement"
    value = "500"
  }
  parameter {
    name  = "log_lock_waits"
    value = "1"
  }
  parameter {
    name  = "auto_explain.log_min_duration"
    value = "1000"
  }
  parameter {
    name  = "auto_explain.log_analyze"
    value = "1"
  }
  parameter {
    name  = "track_io_timing"
    value = "1"
  }

  tags = var.tags
}

# ── Aurora cluster ─────────────────────────────────────────────────────────────

resource "aws_rds_cluster" "this" {
  cluster_identifier              = var.cluster_identifier
  engine                          = "aurora-postgresql"
  engine_version                  = var.engine_version
  database_name                   = var.database_name
  master_username                 = var.master_username
  master_password                 = var.master_password
  db_subnet_group_name            = var.db_subnet_group_name
  vpc_security_group_ids          = var.vpc_security_group_ids
  db_cluster_parameter_group_name = aws_rds_cluster_parameter_group.this.name

  backup_retention_period = var.backup_retention_period
  preferred_backup_window = "03:00-04:00"

  # Storage I/O optimization — eliminates I/O cost surprises in lab
  storage_type = "aurora-iopt1"

  skip_final_snapshot = true
  deletion_protection = false

  enabled_cloudwatch_logs_exports = ["postgresql"]

  tags = var.tags
}

# ── DB instances ──────────────────────────────────────────────────────────────

resource "aws_rds_cluster_instance" "this" {
  count = var.instance_count

  identifier         = "${var.cluster_identifier}-${count.index}"
  cluster_identifier = aws_rds_cluster.this.id
  instance_class     = var.instance_class
  engine             = aws_rds_cluster.this.engine
  engine_version     = aws_rds_cluster.this.engine_version

  performance_insights_enabled = var.enable_performance_insights

  auto_minor_version_upgrade = true

  tags = merge(var.tags, {
    Role = count.index == 0 ? "writer" : "reader"
  })
}
