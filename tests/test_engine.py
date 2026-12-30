from datetime import datetime, timezone

import pandas as pd
import pytest

from magic_formula.domain.engine import compute_spearman_correlation, run_magic_formula
from magic_formula.domain.models import MarketSnapshot, ScreeningParams


def _build_sample_snapshot() -> MarketSnapshot:
    rows = [
        # Setor excluído (deve sair na etapa 1)
        {
            "ticker": "ITUB4",
            "price": 32.0,
            "ev_ebit": 5.0,
            "roic": 0.20,
            "liquidity_2m": 500_000_000.0,
            "equity": 180_000_000_000.0,
            "sector_excluded": True,
        },
        # Baixa liquidez (deve sair na etapa 2)
        {
            "ticker": "BAIX3",
            "price": 10.0,
            "ev_ebit": 2.0,
            "roic": 0.30,
            "liquidity_2m": 500_000.0,
            "equity": 100_000_000.0,
            "sector_excluded": False,
        },
        # Cotação zerada (deve sair na etapa 2)
        {
            "ticker": "ZERO3",
            "price": 0.0,
            "ev_ebit": 2.0,
            "roic": 0.30,
            "liquidity_2m": 5_000_000.0,
            "equity": 100_000_000.0,
            "sector_excluded": False,
        },
        # EV/EBIT negativo (deve sair na etapa 3)
        {
            "ticker": "AALR3",
            "price": 1.5,
            "ev_ebit": -3.16,
            "roic": 0.15,
            "liquidity_2m": 2_000_000.0,
            "equity": 100_000_000.0,
            "sector_excluded": False,
        },
        # Patrimônio líquido negativo (deve sair na etapa 3)
        {
            "ticker": "NEGQ3",
            "price": 5.0,
            "ev_ebit": 4.0,
            "roic": 0.15,
            "liquidity_2m": 2_000_000.0,
            "equity": -50_000_000.0,
            "sector_excluded": False,
        },
        # Duplicata mesma empresa: PETR3 (menor liquidez -> removida) e PETR4 (mantida)
        {
            "ticker": "PETR3",
            "price": 45.0,
            "ev_ebit": 3.0,
            "roic": 0.22,
            "liquidity_2m": 400_000_000.0,
            "equity": 500_000_000_000.0,
            "sector_excluded": False,
        },
        {
            "ticker": "PETR4",
            "price": 42.0,
            "ev_ebit": 3.2, # EY = 0.3125 -> rank_ey = 2
            "roic": 0.22, # rank_roic = 2 -> score = 4
            "liquidity_2m": 2_200_000_000.0,
            "equity": 500_000_000_000.0,
            "sector_excluded": False,
        },
        # Empresa #1 esperada: LREN3 (EY = 0.50 -> rank_ey = 1; ROIC = 0.24 -> rank_roic = 1 -> score = 2)
        {
            "ticker": "LREN3",
            "price": 8.58,
            "ev_ebit": 2.0,
            "roic": 0.24,
            "liquidity_2m": 231_000_000.0,
            "equity": 10_000_000_000.0,
            "sector_excluded": False,
        },
        # Empate no score_magic = 6 entre EMP13 (rank_ey=3, rank_roic=3) e EMP23?
        # criar um empate clássico:
        # VALE3: EV/EBIT = 4.0 (EY = 0.25 -> rank_ey = 3), ROIC = 0.16 (rank_roic = 4) -> score = 7
        # LEVE3: EV/EBIT = 5.0 (EY = 0.20 -> rank_ey = 4), ROIC = 0.20 (rank_roic = 3) -> score = 7
        # Como ambos têm score = 7, LEVE3 deve ficar à frente de VALE3 por ter maior ROIC (0.20 > 0.16).
        {
            "ticker": "VALE3",
            "price": 54.84,
            "ev_ebit": 4.0,
            "roic": 0.16,
            "liquidity_2m": 1_200_000_000.0,
            "equity": 200_000_000_000.0,
            "sector_excluded": False,
        },
        {
            "ticker": "LEVE3",
            "price": 32.38,
            "ev_ebit": 5.0,
            "roic": 0.20,
            "liquidity_2m": 21_000_000.0,
            "equity": 2_000_000_000.0,
            "sector_excluded": False,
        },
    ]

    return MarketSnapshot(
        source="synthetic-test",
        collected_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
        data=pd.DataFrame(rows),
    )


def test_run_magic_formula_funnel_deduplication_and_tiebreak() -> None:
    snapshot = _build_sample_snapshot()
    params = ScreeningParams(min_liquidity=1_000_000.0, top_n=3)

    result = run_magic_formula(snapshot, params)

    # check contagem sequencial do funil
    assert result.funnel.raw_count == 10
    assert result.funnel.after_sector_exclusion == 9
    assert result.funnel.after_liquidity == 7
    assert result.funnel.after_valid_indicators == 5
    assert result.funnel.unique_companies == 4

    # PETR3 deve ter sido removida em favor da PETR4 (mais líquida)
    tickers_ranked = result.ranked_universe["ticker"].tolist()
    assert "PETR3" not in tickers_ranked
    assert "PETR4" in tickers_ranked

    # Ordem esperada: LREN3 (score 2), PETR4 (score 4), LEVE3 (score 7, ROIC 0.20), VALE3 (score 7, ROIC 0.16)
    assert tickers_ranked == ["LREN3", "PETR4", "LEVE3", "VALE3"]
    assert result.ranked_universe["score_magic"].tolist() == [2, 4, 7, 7]
    assert result.ranked_universe["rank_final"].tolist() == [1, 2, 3, 4]

    # Top 3 respeita top_n=3
    assert result.top_n["ticker"].tolist() == ["LREN3", "PETR4", "LEVE3"]

    # Medianas calculadas corretamente
    # Universo elegível EY: [0.50, 0.3125, 0.20, 0.25] -> mediana = (0.3125 + 0.25)/2 = 0.28125
    assert result.universe_ey_median == pytest.approx(0.28125)
    # Top 3 ROIC: [0.24, 0.22, 0.20] -> mediana = 0.22
    assert result.top_n_roic_median == pytest.approx(0.22)


def test_run_magic_formula_empty_after_filters() -> None:
    df = pd.DataFrame(
        [
            {
                "ticker": "LOWL3",
                "price": 10.0,
                "ev_ebit": 5.0,
                "roic": 0.15,
                "liquidity_2m": 100.0,
                "equity": 100_000.0,
                "sector_excluded": False,
            }
        ]
    )
    snapshot = MarketSnapshot(
        source="synthetic-test",
        collected_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
        data=df,
    )

    result = run_magic_formula(snapshot)

    assert result.funnel.unique_companies == 0
    assert result.ranked_universe.empty
    assert result.top_n.empty
    assert result.universe_ey_median is None
    assert result.top_n_roic_median is None


def test_ranking_uses_min_method_on_indicator_ties() -> None:
    df = pd.DataFrame(
        [
            {
                "ticker": "AAA3",
                "price": 10.0,
                "ev_ebit": 2.0, # EY = 0.50 -> rank 1
                "roic": 0.20, # rank 2
                "liquidity_2m": 5_000_000.0,
                "equity": 10_000_000.0,
                "sector_excluded": False,
            },
            {
                "ticker": "BBB3",
                "price": 10.0,
                "ev_ebit": 2.0,# EY = 0.50 -> empate rank 1
                "roic": 0.30, # rank 1
                "liquidity_2m": 5_000_000.0,
                "equity": 10_000_000.0,
                "sector_excluded": False,
            },
            {
                "ticker": "CCC3",
                "price": 10.0,
                "ev_ebit": 4.0, # EY = 0.25 -> method='min' pula para rank 3
                "roic": 0.10, # rank 3
                "liquidity_2m": 5_000_000.0,
                "equity": 10_000_000.0,
                "sector_excluded": False,
            },
        ]
    )
    snapshot = MarketSnapshot(
        source="synthetic-test",
        collected_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
        data=df,
    )

    result = run_magic_formula(snapshot)
    ranked = result.ranked_universe.set_index("ticker")

    assert ranked.loc["BBB3", "rank_ey"] == 1
    assert ranked.loc["AAA3", "rank_ey"] == 1
    assert ranked.loc["CCC3", "rank_ey"] == 3


def test_compute_spearman_correlation_uses_available_columns() -> None:
    snapshot = _build_sample_snapshot()
    result = run_magic_formula(snapshot)

    corr = compute_spearman_correlation(result.ranked_universe)
    assert list(corr.columns) == ["earnings_yield", "roic"]
    assert corr.loc["earnings_yield", "earnings_yield"] == pytest.approx(1.0)