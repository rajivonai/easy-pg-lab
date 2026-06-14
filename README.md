# easy-pg-lab

One command to stand up a production-realistic PostgreSQL environment for testing.

```bash
easy-pg-lab up              # primary + replica + pgBouncer + monitoring
easy-pg-lab up --minimal    # just postgres
easy-pg-lab up --aws        # Aurora Postgres via Terraform
easy-pg-lab stress          # run pgbench workload
easy-pg-lab connect         # psql into primary
easy-pg-lab connect --replica
easy-pg-lab down
```

## What you get

| Service | Port | Purpose |
|---|---|---|
| Postgres primary | 5432 | Read/write |
| Postgres replica | 5433 | Hot standby (streaming replication) |
| pgBouncer | 6432 | Transaction-mode connection pooler → primary |
| postgres_exporter | 9187 | Prometheus metrics |
| Prometheus | 9090 | Metrics storage |
| Grafana | 3000 | Dashboards (admin/admin) |

The primary is pre-configured with:
- `pg_stat_statements` loaded
- Streaming replication ready (replica connects automatically)
- A `lab` database with a sample schema for benchmarking
- Tunable config via `easy-pg-lab.yml`

## Requirements

- Docker & Docker Compose v2
- Python 3.11+
- For `--aws`: Terraform 1.5+, AWS credentials

## Install

```bash
pip install easy-pg-lab
# or from source:
git clone https://github.com/rajivonai/easy-pg-lab && cd easy-pg-lab
pip install -e .
```

## Configuration

`easy-pg-lab.yml` (created on first `up`):

```yaml
postgres:
  version: "16"
  password: postgres
  shared_buffers: 256MB
  work_mem: 16MB

pgbouncer:
  pool_size: 20
  pool_mode: transaction   # transaction | session | statement

monitoring:
  enabled: true

aws:
  region: us-east-1
  instance_class: db.t3.medium
  engine_version: "16.1"
```

## Grafana dashboards

After `easy-pg-lab up`, browse to http://localhost:3000 (admin/admin). Run:

```bash
easy-pg-lab dashboards import   # imports dashboards 14114 + 12485 from grafana.com
```

## Part of the rajivonai polyglot database toolkit

See [rajivonai.com](https://rajivonai.com) | [pg-advisor](https://github.com/rajivonai/pg-advisor) | [skills](https://github.com/rajivonai/skills)
