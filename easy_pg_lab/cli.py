from __future__ import annotations

import typer
from rich.console import Console

from . import __version__
from .config import CONFIG_FILE, LabConfig
from . import local

app = typer.Typer(
    name="easy-pg-lab",
    help="One command to stand up a production-realistic PostgreSQL lab environment.",
    add_completion=False,
)
console = Console()


def _load_cfg() -> LabConfig:
    return LabConfig.load()


@app.command()
def up(
    minimal: bool = typer.Option(False, "--minimal", help="Start only Postgres (no replica, monitoring, or pooler)"),
    aws: bool = typer.Option(False, "--aws", help="Provision Aurora Postgres on AWS via Terraform"),
) -> None:
    """Start the lab environment."""
    cfg = _load_cfg()
    if not CONFIG_FILE.exists():
        cfg.save()
        console.print(f"[dim]Created {CONFIG_FILE} — edit to customize.[/]")
    if aws:
        from . import terraform
        terraform.up(cfg)
    else:
        local.up(cfg, minimal=minimal)


@app.command()
def down(
    minimal: bool = typer.Option(False, "--minimal"),
    volumes: bool = typer.Option(False, "--volumes", "-v", help="Also remove Docker volumes (deletes all data)"),
) -> None:
    """Stop the lab environment."""
    cfg = _load_cfg()
    local.down(cfg, minimal=minimal, volumes=volumes)


@app.command()
def status(
    minimal: bool = typer.Option(False, "--minimal"),
) -> None:
    """Show running containers and their status."""
    cfg = _load_cfg()
    local.status(cfg, minimal=minimal)


@app.command()
def connect(
    replica: bool = typer.Option(False, "--replica", help="Connect to the replica (port 5433)"),
    pgbouncer: bool = typer.Option(False, "--pgbouncer", help="Connect via pgBouncer (port 6432)"),
) -> None:
    """Open a psql session into the lab database."""
    cfg = _load_cfg()
    local.connect(cfg, replica=replica, pgbouncer=pgbouncer)


@app.command()
def stress(
    clients: int = typer.Option(10, "--clients", "-c", help="Concurrent clients"),
    duration: int = typer.Option(60, "--duration", "-T", help="Duration in seconds"),
    scale: int = typer.Option(50, "--scale", "-s", help="pgbench scale factor"),
) -> None:
    """Run a pgbench workload against the primary."""
    cfg = _load_cfg()
    local.stress(cfg, clients=clients, duration=duration, scale=scale)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", help="Print version and exit"),
) -> None:
    if version:
        console.print(f"easy-pg-lab {__version__}")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


dashboards_app = typer.Typer(help="Manage Grafana dashboards.")
app.add_typer(dashboards_app, name="dashboards")


@dashboards_app.command("import")
def dashboards_import(
    grafana_url: str = typer.Option("http://localhost:3000", "--grafana-url"),
) -> None:
    """Import curated Postgres dashboards from grafana.com into the running Grafana instance."""
    local.import_dashboards(grafana_url=grafana_url)
