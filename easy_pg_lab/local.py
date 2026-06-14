from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from rich.console import Console

from .config import DOCKER_DIR, LabConfig

console = Console()


def _compose_file(minimal: bool) -> Path:
    name = "docker-compose.minimal.yml" if minimal else "docker-compose.yml"
    return DOCKER_DIR / name


def _run(args: list[str], env: dict[str, str], check: bool = True) -> subprocess.CompletedProcess:
    merged = {**os.environ, **env}
    return subprocess.run(args, env=merged, check=check)


def up(cfg: LabConfig, minimal: bool = False) -> None:
    compose = _compose_file(minimal)
    env = cfg.as_env()

    console.print(f"[bold green]Starting easy-pg-lab[/] (profile: {'minimal' if minimal else 'full'})")
    console.print(f"  Postgres {cfg.postgres.version} · password: {cfg.postgres.password}")
    if not minimal:
        console.print("  + replica · pgBouncer · prometheus_exporter · Prometheus · Grafana")

    _run(
        ["docker", "compose", "-f", str(compose), "up", "-d", "--remove-orphans"],
        env=env,
    )

    _wait_for_primary(cfg)
    print_status(cfg, minimal)


def down(cfg: LabConfig, minimal: bool = False, volumes: bool = False) -> None:
    compose = _compose_file(minimal)
    args = ["docker", "compose", "-f", str(compose), "down"]
    if volumes:
        args.append("-v")
    _run(args, env=cfg.as_env())
    console.print("[bold red]Lab stopped.[/]" + (" Volumes removed." if volumes else ""))


def status(cfg: LabConfig, minimal: bool = False) -> None:
    compose = _compose_file(minimal)
    _run(["docker", "compose", "-f", str(compose), "ps"], env=cfg.as_env(), check=False)


def print_status(cfg: LabConfig, minimal: bool) -> None:
    console.print("\n[bold]Lab is up.[/]")
    console.print(f"  [cyan]Primary[/]        postgresql://postgres:{cfg.postgres.password}@localhost:5432/lab")
    if not minimal:
        console.print(f"  [cyan]Replica[/]        postgresql://postgres:{cfg.postgres.password}@localhost:5433/lab")
        console.print(f"  [cyan]pgBouncer[/]      postgresql://postgres:{cfg.postgres.password}@localhost:6432/lab")
        console.print("  [cyan]Prometheus[/]     http://localhost:9090")
        console.print("  [cyan]Grafana[/]        http://localhost:3000  (admin/admin)")
        console.print("\n  Run [bold]easy-pg-lab dashboards import[/] to load Postgres dashboards into Grafana.")


def connect(cfg: LabConfig, replica: bool = False, pgbouncer: bool = False) -> None:
    if pgbouncer:
        host, port = "localhost", 6432
    elif replica:
        host, port = "localhost", 5433
    else:
        host, port = "localhost", 5432

    os.execvp(
        "psql",
        ["psql", f"postgresql://postgres:{cfg.postgres.password}@{host}:{port}/lab"],
    )


def stress(cfg: LabConfig, clients: int = 10, duration: int = 60, scale: int = 50) -> None:
    console.print(f"[bold]Running pgbench[/]: {clients} clients, {duration}s, scale={scale}")
    console.print("  (Initializing pgbench schema in lab database...)")

    init_cmd = [
        "pgbench", "-i", "-s", str(scale),
        f"postgresql://postgres:{cfg.postgres.password}@localhost:5432/pgbench",
    ]
    subprocess.run(init_cmd, check=False)

    bench_cmd = [
        "pgbench",
        "-c", str(clients),
        "-T", str(duration),
        "-P", "10",
        "--report-per-command",
        f"postgresql://postgres:{cfg.postgres.password}@localhost:5432/pgbench",
    ]
    subprocess.run(bench_cmd, check=True)


def import_dashboards(grafana_url: str = "http://localhost:3000") -> None:
    import urllib.request
    import json

    DASHBOARD_IDS = [14114, 12485]  # PostgreSQL Database, PostgreSQL Statistics

    for dash_id in DASHBOARD_IDS:
        console.print(f"  Importing Grafana dashboard {dash_id}...")
        api_url = f"https://grafana.com/api/dashboards/{dash_id}/revisions/latest/download"
        try:
            with urllib.request.urlopen(api_url, timeout=10) as resp:
                dashboard_json = json.loads(resp.read())

            payload = json.dumps({
                "dashboard": {**dashboard_json, "id": None, "uid": None},
                "overwrite": True,
                "folderId": 0,
                "inputs": [{"name": "DS_PROMETHEUS", "type": "datasource", "pluginId": "prometheus", "value": "Prometheus"}],
            }).encode()

            req = urllib.request.Request(
                f"{grafana_url}/api/dashboards/import",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Basic " + __import__("base64").b64encode(b"admin:admin").decode(),
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                console.print(f"    [green]✓[/] {result.get('title', dash_id)} → {grafana_url}{result.get('importedUrl','')}")
        except Exception as exc:
            console.print(f"    [yellow]Warning:[/] Could not import dashboard {dash_id}: {exc}")
            console.print(f"    Import manually at {grafana_url}/dashboard/import using ID {dash_id}")


def _wait_for_primary(cfg: LabConfig, timeout: int = 60) -> None:
    import socket

    deadline = time.time() + timeout
    console.print("  Waiting for primary to accept connections", end="")
    while time.time() < deadline:
        try:
            with socket.create_connection(("localhost", 5432), timeout=1):
                console.print(" [green]✓[/]")
                return
        except OSError:
            console.print(".", end="", flush=True)
            time.sleep(2)
    console.print(" [yellow]timed out — check docker compose logs[/]")
