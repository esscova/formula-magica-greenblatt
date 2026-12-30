"""
LOGICA DA FORMULA MAGICA
"""
from __future__ import annotations
import pandas as pd

from magic_formula.domain.cleaner import sanitize_snapshot_dataframe
from magic_formula.domain.models import (
    FunnelStats,
    MarketSnapshot,
    ScreeningParams,
    ScreeningResult,
)

CORRELATION_COLUMNS: tuple[str, ...] = (
    "earnings_yield",
    "roic",
    "roe",
    "ebit_margin",
    "pl",
    "p_vp",
    "dividend_yield",
    "net_debt_equity",
)


def exclude_sectors(df: pd.DataFrame) -> pd.DataFrame:
    return df[~df["sector_excluded"]].copy()

def filter_liquidity(df: pd.DataFrame, min_liquidity: float) -> pd.DataFrame:
    return df[(df["liquidity_2m"] >= min_liquidity) & (df["price"] > 0)].copy()

def filter_valid_indicators(
    df: pd.DataFrame,
    only_positive_equity: bool = True,
) -> pd.DataFrame:
    mask = (df["ev_ebit"] > 0) & (df["roic"] > 0)
    if only_positive_equity:
        mask = mask & (df["equity"] > 0)
    return df[mask].copy()

def deduplicate_companies(df: pd.DataFrame) -> pd.DataFrame:
    """Mantém apenas o papel mais líquido de cada companhia (prefixo de 4 caracteres)."""
    if df.empty:
        return df.copy()

    dedup = df.copy()
    dedup["company_code"] = dedup["ticker"].str[:4]
    dedup = dedup.sort_values(
        by=["liquidity_2m", "ticker"],
        ascending=[False, True],
        kind="mergesort",
    )
    return dedup.drop_duplicates(subset=["company_code"], keep="first").copy()

def rank_magic_formula(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula Earnings Yield e aplica a pontuação combinada de Greenblatt."""
    if df.empty:
        empty = df.copy()
        for col in ("earnings_yield", "rank_ey", "rank_roic", "score_magic", "rank_final"):
            empty[col] = pd.Series(dtype=float if col == "earnings_yield" else int)
        return empty

    ranked = df.copy()
    ranked["earnings_yield"] = 1.0 / ranked["ev_ebit"]
    ranked["rank_ey"] = ranked["earnings_yield"].rank(ascending=False, method="min").astype(int)
    ranked["rank_roic"] = ranked["roic"].rank(ascending=False, method="min").astype(int)
    ranked["score_magic"] = ranked["rank_ey"] + ranked["rank_roic"]

    # desempate: menor score_magic -> maior ROIC -> ticker alfabético (determinístico)
    ranked = ranked.sort_values(
        by=["score_magic", "roic", "ticker"],
        ascending=[True, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    ranked["rank_final"] = range(1, len(ranked) + 1)

    return ranked

def compute_spearman_correlation(ranked_df: pd.DataFrame) -> pd.DataFrame:
    """Calcula matriz de correlação de Spearman para indicadores disponíveis."""
    available = [col for col in CORRELATION_COLUMNS if col in ranked_df.columns]
    if len(available) < 2 or ranked_df.empty:
        return pd.DataFrame()
    return ranked_df[available].astype(float).corr(method="spearman")

def _safe_median(series: pd.Series) -> float | None:
    if series.empty or series.dropna().empty:
        return None
    return float(series.median())

def run_magic_formula(
    snapshot: MarketSnapshot,
    params: ScreeningParams | None = None,
) -> ScreeningResult:
    """Executa o pipeline completo da Fórmula Mágica sobre um MarketSnapshot."""
    active_params = params or ScreeningParams()

    df_clean = sanitize_snapshot_dataframe(snapshot.data)
    raw_count = len(df_clean)

    df_sectors = exclude_sectors(df_clean)
    after_sector_exclusion = len(df_sectors)

    df_liquid = filter_liquidity(df_sectors, active_params.min_liquidity)
    after_liquidity = len(df_liquid)

    df_valid = filter_valid_indicators(
        df_liquid,
        only_positive_equity=active_params.only_positive_equity,
    )
    after_valid_indicators = len(df_valid)

    df_unique = deduplicate_companies(df_valid)
    unique_companies = len(df_unique)

    ranked_universe = rank_magic_formula(df_unique)
    top_n_df = ranked_universe.head(active_params.top_n).copy()

    funnel = FunnelStats(
        raw_count=raw_count,
        after_sector_exclusion=after_sector_exclusion,
        after_liquidity=after_liquidity,
        after_valid_indicators=after_valid_indicators,
        unique_companies=unique_companies,
    )

    return ScreeningResult(
        source=snapshot.source,
        collected_at=snapshot.collected_at,
        params=active_params,
        funnel=funnel,
        ranked_universe=ranked_universe,
        top_n=top_n_df,
        universe_ey_median=_safe_median(ranked_universe["earnings_yield"]),
        universe_roic_median=_safe_median(ranked_universe["roic"]),
        top_n_ey_median=_safe_median(top_n_df["earnings_yield"]),
        top_n_roic_median=_safe_median(top_n_df["roic"]),
    )