from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG_FILE = Path("easy-pg-lab.yml")
DOCKER_DIR = Path(__file__).parent.parent / "docker"


@dataclass
class PgConfig:
    version: str = "16"
    password: str = "postgres"
    shared_buffers: str = "256MB"
    work_mem: str = "16MB"


@dataclass
class PgBouncerConfig:
    pool_size: int = 20
    pool_mode: str = "transaction"


@dataclass
class MonitoringConfig:
    enabled: bool = True


@dataclass
class AwsConfig:
    region: str = "us-east-1"
    instance_class: str = "db.t3.medium"
    engine_version: str = "16.1"
    db_subnet_group: str = ""
    vpc_security_group_ids: list[str] = field(default_factory=list)


@dataclass
class LabConfig:
    postgres: PgConfig = field(default_factory=PgConfig)
    pgbouncer: PgBouncerConfig = field(default_factory=PgBouncerConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    aws: AwsConfig = field(default_factory=AwsConfig)

    @classmethod
    def load(cls) -> "LabConfig":
        if not CONFIG_FILE.exists():
            return cls()
        with CONFIG_FILE.open() as f:
            raw = yaml.safe_load(f) or {}
        cfg = cls()
        if pg := raw.get("postgres"):
            cfg.postgres = PgConfig(**{k: v for k, v in pg.items() if hasattr(PgConfig, k)})
        if pb := raw.get("pgbouncer"):
            cfg.pgbouncer = PgBouncerConfig(**{k: v for k, v in pb.items() if hasattr(PgBouncerConfig, k)})
        if mon := raw.get("monitoring"):
            cfg.monitoring = MonitoringConfig(**{k: v for k, v in mon.items()})
        if aws := raw.get("aws"):
            cfg.aws = AwsConfig(**{k: v for k, v in aws.items() if hasattr(AwsConfig, k)})
        return cfg

    def save(self) -> None:
        data = {
            "postgres": {
                "version": self.postgres.version,
                "password": self.postgres.password,
                "shared_buffers": self.postgres.shared_buffers,
                "work_mem": self.postgres.work_mem,
            },
            "pgbouncer": {
                "pool_size": self.pgbouncer.pool_size,
                "pool_mode": self.pgbouncer.pool_mode,
            },
            "monitoring": {"enabled": self.monitoring.enabled},
            "aws": {
                "region": self.aws.region,
                "instance_class": self.aws.instance_class,
                "engine_version": self.aws.engine_version,
            },
        }
        with CONFIG_FILE.open("w") as f:
            yaml.dump(data, f, default_flow_style=False)

    def as_env(self) -> dict[str, str]:
        return {
            "PG_VERSION": self.postgres.version,
            "PG_PASSWORD": self.postgres.password,
        }
