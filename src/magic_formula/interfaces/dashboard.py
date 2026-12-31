"""
DASHBOARD COM STREAMLIT
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from magic_formula.application.run_screening import ScreeningService
from magic_formula.domain.engine import compute_spearman_correlation
from magic_formula.domain.models import ScreeningParams, ScreeningResult
from magic_formula.infrastructure.fundamentus_adapter import FundamentusAdapter
from magic_formula.infrastructure.sqlite_repository import SqliteSnapshotRepository

DEFAULT_DB_PATH = Path("data/magic_formula.db")

PLOT_BG = "#1e293b"
PAPER_BG = "#0f172a"
GRID_COLOR = "#334155"
TEXT_COLOR = "#f1f5f9"
MUTED_COLOR = "#94a3b8"
CYAN = "#38bdf8"
GREEN = "#22c55e"
AMBER = "#f59e0b"
SLATE = "#64748b"

def _build_service(db_path: Path = DEFAULT_DB_PATH) -> tuple[ScreeningService, SqliteSnapshotRepository]:
    provider = FundamentusAdapter()
    repository = SqliteSnapshotRepository(db_path=db_path)
    service = ScreeningService(
        provider=provider,
        repository=repository,
        source_name=provider.source_name,
    )
    return service, repository

def _apply_base_layout(fig: go.Figure, title: str, height: int = 500) -> go.Figure:
    fig.update_layout(
        title=title,
        height=height,
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=TEXT_COLOR),
        legend=dict(bgcolor=PAPER_BG, bordercolor=GRID_COLOR, borderwidth=1),
        margin=dict(l=40, r=20, t=55, b=40),
    )
    fig.update_xaxes(gridcolor=GRID_COLOR, linecolor=GRID_COLOR, zerolinecolor=GRID_COLOR)
    fig.update_yaxes(gridcolor=GRID_COLOR, linecolor=GRID_COLOR, zerolinecolor=GRID_COLOR)
    return fig

def _chart_ey_vs_roic(result: ScreeningResult) -> go.Figure:
    df = result.ranked_universe.copy()
    top_tickers = set(result.top_n["ticker"])

    df["grupo"] = df["ticker"].map(
        lambda t: f"Top {len(result.top_n)} Fórmula Mágica" if t in top_tickers else "Demais elegíveis"
    )
    df["ey_pct"] = df["earnings_yield"] * 100
    df["roic_pct"] = df["roic"] * 100
    df["liq_m"] = df["liquidity_2m"] / 1_000_000

    fig = px.scatter(
        df,
        x="roic_pct",
        y="ey_pct",
        color="grupo",
        color_discrete_map={
            f"Top {len(result.top_n)} Fórmula Mágica": CYAN,
            "Demais elegíveis": SLATE,
        },
        hover_name="ticker",
        hover_data={
            "rank_final": True,
            "score_magic": True,
            "price": ":.2f",
            "ev_ebit": ":.2f",
            "ey_pct": ":.2f",
            "roic_pct": ":.2f",
            "liq_m": ":.1f",
            "grupo": False,
        },
        labels={
            "roic_pct": "ROIC (%)",
            "ey_pct": "Earnings Yield (%)",
            "rank_final": "Posição",
            "score_magic": "Score",
            "price": "Cotação (R$)",
            "ev_ebit": "EV/EBIT",
            "liq_m": "Liq. 2m (R$ M)",
        },
    )

    fig.update_traces(marker=dict(size=10, line=dict(width=0.8, color=TEXT_COLOR)))

    if result.universe_roic_median is not None:
        fig.add_vline(
            x=result.universe_roic_median * 100,
            line_dash="dash",
            line_color=AMBER,
            annotation_text="Mediana ROIC",
            annotation_position="top right",
        )
    if result.universe_ey_median is not None:
        fig.add_hline(
            y=result.universe_ey_median * 100,
            line_dash="dash",
            line_color=GREEN,
            annotation_text="Mediana EY",
            annotation_position="bottom right",
        )

    return _apply_base_layout(
        fig,
        f"Earnings Yield vs ROIC — Universo Elegível ({len(df)} empresas)",
        height=540,
    )

def _chart_score_composition(result: ScreeningResult) -> go.Figure:
    plot_df = result.top_n.iloc[::-1]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=plot_df["ticker"],
            x=plot_df["rank_ey"],
            name="Posição Earnings Yield",
            orientation="h",
            marker_color=CYAN,
        )
    )
    fig.add_trace(
        go.Bar(
            y=plot_df["ticker"],
            x=plot_df["rank_roic"],
            name="Posição ROIC",
            orientation="h",
            marker_color=GREEN,
            text=plot_df["score_magic"].astype(int),
            textposition="outside",
        )
    )
    fig.update_layout(barmode="stack", xaxis_title="Soma das posições (menor = melhor)", yaxis_title="Ação")
    return _apply_base_layout(
        fig,
        f"Composição da Pontuação Combinada — Top {len(plot_df)}",
        height=max(420, len(plot_df) * 26 + 120),
    )

def _chart_top_vs_medians(result: ScreeningResult) -> go.Figure:
    plot_df = result.top_n.iloc[::-1]

    fig = make_subplots(
        rows=1,
        cols=2,
        shared_yaxes=True,
        subplot_titles=("Earnings Yield (%)", "ROIC (%)"),
    )

    fig.add_trace(
        go.Bar(
            y=plot_df["ticker"],
            x=plot_df["earnings_yield"] * 100,
            orientation="h",
            name="Earnings Yield (%)",
            marker_color=CYAN,
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            y=plot_df["ticker"],
            x=plot_df["roic"] * 100,
            orientation="h",
            name="ROIC (%)",
            marker_color=GREEN,
        ),
        row=1,
        col=2,
    )

    if result.universe_ey_median is not None:
        fig.add_vline(
            x=result.universe_ey_median * 100,
            line_dash="dash",
            line_color=AMBER,
            row=1,
            col=1,
        )
    if result.universe_roic_median is not None:
        fig.add_vline(
            x=result.universe_roic_median * 100,
            line_dash="dash",
            line_color=AMBER,
            row=1,
            col=2,
        )

    return _apply_base_layout(
        fig,
        f"Top {len(plot_df)} frente às medianas do universo (linhas âmbar)",
        height=max(420, len(plot_df) * 26 + 120),
    )

def _chart_correlation(result: ScreeningResult) -> go.Figure | None:
    corr = compute_spearman_correlation(result.ranked_universe)
    if corr.empty:
        return None

    labels_map = {
        "earnings_yield": "Earnings Yield",
        "roic": "ROIC",
        "roe": "ROE",
        "ebit_margin": "Margem EBIT",
        "pl": "P/L",
        "p_vp": "P/VP",
        "dividend_yield": "Div. Yield",
        "net_debt_equity": "Dív.Líq/PL",
    }
    labels = [labels_map.get(c, c) for c in corr.columns]

    fig = px.imshow(
        corr.values,
        x=labels,
        y=labels,
        zmin=-1,
        zmax=1,
        color_continuous_scale="RdBu",
        text_auto=".2f",
        aspect="auto",
    )
    return _apply_base_layout(fig, "Correlação de Spearman na Amostra Elegível", height=520)

def _format_table_for_display(df: pd.DataFrame) -> pd.DataFrame:
    display = pd.DataFrame(
        {
            "Rank": df["rank_final"],
            "Papel": df["ticker"],
            "Cotação (R$)": df["price"].round(2),
            "EV/EBIT": df["ev_ebit"].round(2),
            "Earnings Yield (%)": (df["earnings_yield"] * 100).round(2),
            "ROIC (%)": (df["roic"] * 100).round(2),
            "Rank EY": df["rank_ey"],
            "Rank ROIC": df["rank_roic"],
            "Score": df["score_magic"],
            "P/L": df["pl"].round(2) if "pl" in df.columns else None,
            "Div. Yield (%)": (df["dividend_yield"] * 100).round(2)
            if "dividend_yield" in df.columns
            else None,
            "Dív.Líq/PL": df["net_debt_equity"].round(2)
            if "net_debt_equity" in df.columns
            else None,
            "Liq. 2m (R$ M)": (df["liquidity_2m"] / 1_000_000).round(2),
        }
    )
    return display.dropna(axis=1, how="all")

def main() -> None:
    st.set_page_config(
        page_title="Fórmula Mágica B3",
        page_icon="📈",
        layout="wide",
    )

    service, repository = _build_service()
    
    st.title("Fórmula Mágica de Joel Greenblatt aplicada à B3")
    st.caption("Ranqueamento quantitativo combinando Earnings Yield (1 / EV/EBIT) e ROIC.")

    with st.sidebar:
        st.image(Path("assets/cartola.jpg"))
        st.header("Configurações")

        saved_snapshots = repository.list_snapshots()
        snapshot_dates = [str(item["snapshot_date"]) for item in saved_snapshots]
        today_str = date.today().isoformat()
        date_options = ["Hoje (cache/coleta)"] + [d for d in snapshot_dates if d != today_str]
        if today_str in snapshot_dates:
            date_options = [f"Hoje ({today_str} - salvo)"] + [
                d for d in snapshot_dates if d != today_str
            ]

        selected_date_label = st.selectbox("Snapshot de dados", options=date_options)

        min_liq_millions = st.slider(
            "Liquidez média mínima (R$ milhões/dia)",
            min_value=0.1,
            max_value=20.0,
            value=1.0,
            step=0.1,
        )
        top_n = st.slider("Tamanho da carteira (Top N)", min_value=5, max_value=40, value=20, step=1)
        only_positive_equity = st.checkbox("Exigir Patrimônio Líquido > 0", value=True)

        force_refresh = st.button("Atualizar dados do Fundamentus", width='stretch')
        st.info(
            "Setores excluídos na coleta: Água/Saneamento, Energia, Gás, "
            "Holdings, Financeiros, Seguros e Securitizadoras."
        )

    params = ScreeningParams(
        min_liquidity=min_liq_millions * 1_000_000.0,
        top_n=top_n,
        only_positive_equity=only_positive_equity,
    )

    chosen_date: date | None = None
    if not selected_date_label.startswith("Hoje") and not force_refresh:
        chosen_date = date.fromisoformat(selected_date_label)

    with st.spinner("Processando indicadores da B3..."):
        try:
            result = service.execute(
                params=params,
                force_refresh=force_refresh,
                snapshot_date=chosen_date,
            )
        except Exception as exc:
            st.error(f"Erro ao executar o screening: {exc}")
            st.stop()

    st.caption(
        f"Fonte: **{result.source}** | Coletado em: **{result.collected_at:%d/%m/%Y %H:%M}**"
    )

    # KPIs principais
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Empresas elegíveis",
        f"{result.funnel.unique_companies}",
        f"de {result.funnel.raw_count} papéis coletados",
        border=True
    )

    if result.ranked_universe.empty:
        st.warning("Nenhuma empresa atendeu aos filtros selecionados. Reduza a liquidez mínima.")
        st.stop()

    u_ey = (result.universe_ey_median or 0.0) * 100
    t_ey = (result.top_n_ey_median or 0.0) * 100
    u_roic = (result.universe_roic_median or 0.0) * 100
    t_roic = (result.top_n_roic_median or 0.0) * 100

    col2.metric(
        f"Mediana EY (Top {len(result.top_n)})",
        f"{t_ey:.2f}%",
        f"+{t_ey - u_ey:.2f} p.p. vs universo ({u_ey:.2f}%)",
        border=True
    )
    col3.metric(
        f"Mediana ROIC (Top {len(result.top_n)})",
        f"{t_roic:.2f}%",
        f"+{t_roic - u_roic:.2f} p.p. vs universo ({u_roic:.2f}%)",
        border=True
    )

    leader = result.top_n.iloc[0]
    col4.metric(
        "1ª Colocada",
        str(leader["ticker"]),
        f"Score {int(leader['score_magic'])} | EY {leader['earnings_yield'] * 100:.1f}%",
        border=True
    )

    #tabelas e exportação
    tab_top, tab_all, tab_charts, tab_corr, tab_funil = st.tabs(
        [
            f"Top {len(result.top_n)}",
            f"Universo Elegível ({len(result.ranked_universe)})",
            "Gráficos da Estratégia",
            "Correlação",
            "Detalhamento de Filtros"
        ]
    )

    with tab_top:
        top_display = _format_table_for_display(result.top_n)
        st.dataframe(top_display, width='stretch', hide_index=True)
        csv_top = top_display.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        st.download_button(
            "Baixar Top N (CSV)",
            data=csv_top,
            file_name=f"magic_formula_top_{len(result.top_n)}.csv",
            mime="text/csv",
        )

    with tab_all:
        all_display = _format_table_for_display(result.ranked_universe)
        st.dataframe(all_display, width='stretch', hide_index=True)
        csv_all = all_display.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        st.download_button(
            "Baixar Universo Completo (CSV)",
            data=csv_all,
            file_name="magic_formula_universo.csv",
            mime="text/csv",
        )

    with tab_charts:
        st.plotly_chart(_chart_ey_vs_roic(result), width='stretch')
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(_chart_score_composition(result), width='stretch')
        with c2:
            st.plotly_chart(_chart_top_vs_medians(result), width='stretch')

    with tab_corr:
        corr_fig = _chart_correlation(result)
        if corr_fig is not None:
            st.plotly_chart(corr_fig, width='stretch')
        else:
            st.info("Indicadores insuficientes para calcular a matriz de correlação.")
    with tab_funil:
            funnel_df = pd.DataFrame(
                [
                    ("Papéis coletados", result.funnel.raw_count),
                    ("Após exclusão setorial", result.funnel.after_sector_exclusion),
                    (f"Após liquidez (>= R$ {params.min_liquidity:,.0f})", result.funnel.after_liquidity),
                    ("Após indicadores válidos (> 0)", result.funnel.after_valid_indicators),
                    ("Empresas únicas no ranking", result.funnel.unique_companies),
                ],
                columns=["Etapa", "Quantidade"],
            )
            st.dataframe(funnel_df, width='stretch', hide_index=True)

    st.divider()
    st.caption(
        "Aviso: esta aplicação tem finalidade estritamente educacional e não constitui recomendação de investimento. "
        "O ROIC utilizado segue a definição publicada pelo Fundamentus."
    )

if __name__ == "__main__":
    main()