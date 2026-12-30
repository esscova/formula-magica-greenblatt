"""
INTERFACE CLI
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from magic_formula.application.run_screening import ScreeningService
from magic_formula.domain.models import ScreeningParams, ScreeningResult
from magic_formula.infrastructure.exporters import export_dataframe
from magic_formula.infrastructure.fundamentus_adapter import FundamentusAdapter
from magic_formula.infrastructure.sqlite_repository import SqliteSnapshotRepository

app = typer.Typer(
    name="magic-formula",
    help="Fórmula Mágica de Joel Greenblatt aplicada à B3.",
    no_args_is_help=True,
)
console = Console()


def _configure_logging(verbose: bool) -> None:
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def _build_service(db_path: Path) -> ScreeningService:
    provider = FundamentusAdapter()
    repository = SqliteSnapshotRepository(db_path=db_path)
    return ScreeningService(provider=provider, repository=repository, source_name=provider.source_name)


def _render_result(result: ScreeningResult, show_full: bool) -> None:
    funnel = result.funnel
    console.print(
        f"\n[bold cyan]Fórmula Mágica B3[/bold cyan] | Fonte: [bold]{result.source}[/bold] "
        f"| Coleta: [bold]{result.collected_at:%Y-%m-%d %H:%M}[/bold]\n"
    )

    funnel_table = Table(title="Funil de Elegibilidade", show_header=True, header_style="bold magenta")
    funnel_table.add_column("Etapa")
    funnel_table.add_column("Quantidade", justify="right")
    funnel_table.add_row("Papéis coletados", str(funnel.raw_count))
    funnel_table.add_row("Após exclusão setorial", str(funnel.after_sector_exclusion))
    funnel_table.add_row(
        f"Após liquidez (>= R$ {result.params.min_liquidity:,.0f})",
        str(funnel.after_liquidity),
    )
    funnel_table.add_row("Após indicadores válidos (> 0)", str(funnel.after_valid_indicators))
    funnel_table.add_row("Empresas únicas no ranking", f"[bold green]{funnel.unique_companies}[/bold green]")
    console.print(funnel_table)

    if result.ranked_universe.empty:
        console.print("[yellow]Nenhuma empresa atendeu aos filtros informados.[/yellow]")
        return

    u_ey = (result.universe_ey_median or 0.0) * 100
    u_roic = (result.universe_roic_median or 0.0) * 100
    t_ey = (result.top_n_ey_median or 0.0) * 100
    t_roic = (result.top_n_roic_median or 0.0) * 100

    console.print(
        f"\nMedianas Universo -> EY: [cyan]{u_ey:.2f}%[/cyan] | ROIC: [green]{u_roic:.2f}%[/green]"
    )
    console.print(
        f"Medianas Top {len(result.top_n)}    -> EY: [cyan]{t_ey:.2f}%[/cyan] | ROIC: [green]{t_roic:.2f}%[/green]\n"
    )

    df_display = result.ranked_universe if show_full else result.top_n
    title = "Ranking Completo" if show_full else f"Top {len(result.top_n)} Fórmula Mágica"

    ranking_table = Table(title=title, show_header=True, header_style="bold cyan")
    ranking_table.add_column("#", justify="right")
    ranking_table.add_column("Papel", style="bold")
    ranking_table.add_column("Cotação", justify="right")
    ranking_table.add_column("EV/EBIT", justify="right")
    ranking_table.add_column("Earnings Yield", justify="right", style="cyan")
    ranking_table.add_column("ROIC", justify="right", style="green")
    ranking_table.add_column("Score", justify="right", style="yellow")
    ranking_table.add_column("P/L", justify="right")
    ranking_table.add_column("Liq. 2m (R$ M)", justify="right")

    for _, row in df_display.iterrows():
        pl_str = f"{row['pl']:.2f}" if pd_notna(row.get("pl")) else "-"
        ranking_table.add_row(
            str(int(row["rank_final"])),
            str(row["ticker"]),
            f"{row['price']:.2f}",
            f"{row['ev_ebit']:.2f}",
            f"{row['earnings_yield'] * 100:.2f}%",
            f"{row['roic'] * 100:.2f}%",
            str(int(row["score_magic"])),
            pl_str,
            f"{row['liquidity_2m'] / 1_000_000:.1f}",
        )

    console.print(ranking_table)
    console.print(
        "\n[dim]Aviso: estudo educacional, não constitui recomendação de investimento.[/dim]\n"
    )


def pd_notna(value: object) -> bool:
    import pandas as pd

    return bool(pd.notna(value))


@app.command()
def run(
    min_liq: float = typer.Option(1_000_000.0, "--min-liq", help="Liquidez mínima diária (R$)."),
    top: int = typer.Option(20, "--top", min=1, help="Quantidade de ações no Top N."),
    refresh: bool = typer.Option(False, "--refresh", help="Ignora o cache do dia e coleta novamente."),
    snapshot_date: str | None = typer.Option(
        None, "--date", help="Data de snapshot salvo (YYYY-MM-DD)."
    ),
    full: bool = typer.Option(False, "--full", help="Exibe todas as empresas elegíveis."),
    export: Path | None = typer.Option(None, "--export", help="Exporta ranking (.csv ou .json)."),
    db_path: Path = typer.Option(Path("data/magic_formula.db"), "--db", help="Caminho do SQLite."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Exibe logs detalhados."),
) -> None:
    """Executa o ranqueamento da Fórmula Mágica."""
    _configure_logging(verbose)
    params = ScreeningParams(min_liquidity=min_liq, top_n=top)
    service = _build_service(db_path)

    parsed_date = date.fromisoformat(snapshot_date) if snapshot_date else None
    result = service.execute(params=params, force_refresh=refresh, snapshot_date=parsed_date)

    _render_result(result, show_full=full)

    if export is not None:
        df_to_export = result.ranked_universe if full else result.top_n
        saved_path = export_dataframe(df_to_export, export)
        console.print(f"[green]Arquivo exportado em:[/green] {saved_path}")


@app.command()
def collect(
    refresh: bool = typer.Option(True, "--refresh/--no-refresh", help="Força nova coleta."),
    db_path: Path = typer.Option(Path("data/magic_formula.db"), "--db", help="Caminho do SQLite."),
    verbose: bool = typer.Option(True, "--verbose/--quiet", help="Exibe logs de coleta."),
) -> None:
    """Coleta e salva o snapshot do dia no SQLite."""
    _configure_logging(verbose)
    params = ScreeningParams()
    service = _build_service(db_path)
    snapshot = service.collect_today(params=params, force_refresh=refresh)
    console.print(
        f"[green]Snapshot salvo com sucesso:[/green] {len(snapshot.data)} papéis em {snapshot.collected_at:%Y-%m-%d %H:%M}"
    )


@app.command()
def history(
    db_path: Path = typer.Option(Path("data/magic_formula.db"), "--db", help="Caminho do SQLite."),
) -> None:
    """Lista os snapshots históricos salvos no SQLite."""
    repo = SqliteSnapshotRepository(db_path=db_path)
    items = repo.list_snapshots()

    if not items:
        console.print("[yellow]Nenhum snapshot salvo ainda.[/yellow]")
        return

    table = Table(title="Snapshots Salvos", show_header=True, header_style="bold cyan")
    table.add_column("Data")
    table.add_column("Fonte")
    table.add_column("Coletado em")
    table.add_column("Papéis", justify="right")

    for item in items:
        table.add_row(
            str(item["snapshot_date"]),
            str(item["source"]),
            str(item["collected_at"]),
            str(item["row_count"]),
        )
    console.print(table)


if __name__ == "__main__":
    app()