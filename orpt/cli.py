"""orpt CLI - parse OpenROAD reports and render dashboards."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from orpt.diff import compute_diff, render_diff_dashboard
from orpt.html_render import render_dashboard
from orpt.parsers.openroad import parse_reports_dir

app = typer.Typer(
    name="orpt",
    help="OpenROAD PPA report parser and dashboard generator",
    no_args_is_help=True,
)
console = Console()


@app.command()
def parse(
    reports_dir: Path = typer.Argument(..., help="Directory with OpenROAD reports"),
    out: Path = typer.Option(Path("ppa.json"), "--out", "-o", help="Output JSON path"),
    design: str = typer.Option(None, "--design", "-d", help="Override design name"),
):
    """Parse reports → JSON."""
    console.print(f"[bold blue]Scanning[/bold blue] {reports_dir}")
    try:
        report = parse_reports_dir(reports_dir, design=design)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    _print_summary(report)

    out.write_text(report.model_dump_json(indent=2))
    console.print(f"\n[bold green]Wrote[/bold green] {out}")


@app.command()
def html(
    reports_dir: Path = typer.Argument(None, help="Directory with OpenROAD reports"),
    input_json: Path = typer.Option(None, "--input", "-i", help="Use parsed JSON instead"),
    out: Path = typer.Option(Path("dashboard.html"), "--out", "-o", help="Output HTML path"),
    design: str = typer.Option(None, "--design", "-d", help="Override design name"),
):
    """Render dashboard.html from reports."""
    if input_json:
        from orpt.schema.report import PPAReport
        report = PPAReport.model_validate_json(input_json.read_text())
        console.print(f"[bold blue]Loaded[/bold blue] {input_json}")
    elif reports_dir:
        console.print(f"[bold blue]Scanning[/bold blue] {reports_dir}")
        try:
            report = parse_reports_dir(reports_dir, design=design)
        except FileNotFoundError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            raise typer.Exit(1)
    else:
        console.print("[bold red]Error:[/bold red] need either reports_dir or --input")
        raise typer.Exit(1)

    _print_summary(report)

    try:
        size = render_dashboard(report, out)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        console.print("[yellow]Hint:[/yellow] run `pnpm build` in frontend/ first")
        raise typer.Exit(1)

    console.print(
        f"\n[bold green]Wrote[/bold green] {out} "
        f"([cyan]{size / 1024:.1f} KB[/cyan])"
    )
    console.print(f"[dim]Open it: file://{out.resolve()}[/dim]")


def _print_summary(report) -> None:
    t = Table(title=f"PPA Summary - {report.design}", show_header=True)
    t.add_column("Metric", style="cyan")
    t.add_column("Value", style="white")

    def fmt(v, unit=""):
        if v is None:
            return "[dim]N/A[/dim]"
        return f"{v} {unit}".strip()

    t.add_row("WNS", fmt(report.timing.wns, "ns"))
    t.add_row("TNS", fmt(report.timing.tns, "ns"))
    t.add_row("Setup vios", str(report.timing.setup_violations))
    t.add_row("Hold vios", str(report.timing.hold_violations))
    t.add_row("Fmax", fmt(report.timing.fmax, "MHz"))
    t.add_row("Power", fmt(report.power.total, "W"))
    t.add_row("Area", fmt(report.area.total, "um²"))
    t.add_row("Instances", str(report.area.instance_count or "N/A"))
    t.add_row("Critical paths", str(len(report.timing.critical_paths)))
    console.print(t)

    for w in report.warnings:
        console.print(f"[yellow]warning:[/yellow] {w}")


@app.command()
def diff(
    baseline_dir: Path = typer.Argument(..., help="Baseline reports directory"),
    current_dir: Path = typer.Argument(..., help="Current reports directory"),
    out: Path = typer.Option(Path("diff.html"), "--out", "-o", help="Output diff HTML"),
):
    """Compare two runs and render diff dashboard."""
    console.print(f"[bold blue]Baseline:[/bold blue] {baseline_dir}")
    try:
        baseline = parse_reports_dir(baseline_dir)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    console.print(f"[bold blue]Current:[/bold blue] {current_dir}")
    try:
        current = parse_reports_dir(current_dir)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    diff_data = compute_diff(baseline, current)

    try:
        size = render_diff_dashboard(diff_data, out)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    console.print(f"\n[bold green]Wrote[/bold green] {out} ([cyan]{size / 1024:.1f} KB[/cyan])")
    console.print(f"[dim]Open it: file://{out.resolve()}[/dim]")


if __name__ == "__main__":
    app()
