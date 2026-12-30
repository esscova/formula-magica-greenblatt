
"""
CONTRATO DO DOMINIO
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

# Setores excluídos no estudo original:
# 2: Água e Saneamento, 
# 14: Energia Elétrica, 
# 17: Gás, 
# 18: Holdings Diversificadas,
# 20: Intermediários Financeiros, 
# 31: Previdência e Seguros,
# 35: Securitizadoras de Recebíveis,
#  37: Serviços Financeiros Diversos

DEFAULT_EXCLUDED_SECTORS: tuple[int, ...] = (2, 14, 17, 18, 20, 31, 35, 37)

# contrato mínimo que qualquer fonte de dados deve entregar ao domínio
REQUIRED_COLUMNS: tuple[str, ...] = (
    "ticker",
    "price",
    "ev_ebit",
    "roic",
    "liquidity_2m",
    "equity",
    "sector_excluded",
)

# campos complementares usadas na análise/correlação :: se fornecidas pela fonte
OPTIONAL_NUMERIC_COLUMNS: tuple[str, ...] = (
    "roe",
    "ebit_margin",
    "pl",
    "p_vp",
    "dividend_yield",
    "net_debt_equity",
)


@dataclass(frozen=True)
class ScreeningParams:
    """Parâmetros configuráveis para execução da Fórmula Mágica."""

    min_liquidity: float = 1_000_000.0
    top_n: int = 20
    excluded_sectors: tuple[int, ...] = DEFAULT_EXCLUDED_SECTORS
    only_positive_equity: bool = True

    def __post_init__(self) -> None:
        if self.min_liquidity < 0:
            raise ValueError("min_liquidity deve ser maior ou igual a zero.")
        if self.top_n < 1:
            raise ValueError("top_n deve ser pelo menos 1.")


@dataclass(frozen=True)
class MarketSnapshot:
    """Retrato padronizado do mercado vindo de qualquer MarketDataProvider."""

    source: str
    collected_at: datetime
    data: pd.DataFrame

    def __post_init__(self) -> None:
        missing = [col for col in REQUIRED_COLUMNS if col not in self.data.columns]
        if missing:
            raise ValueError(
                f"Snapshot inválido: colunas obrigatórias ausentes: {missing}"
            )


@dataclass(frozen=True)
class FunnelStats:
    """Contagem sequencial de papéis em cada etapa de filtragem."""

    raw_count: int
    after_sector_exclusion: int
    after_liquidity: int
    after_valid_indicators: int
    unique_companies: int


@dataclass(frozen=True)
class ScreeningResult:
    """Resultado consolidado da execução da Fórmula Mágica."""

    source: str
    collected_at: datetime
    params: ScreeningParams
    funnel: FunnelStats
    ranked_universe: pd.DataFrame
    top_n: pd.DataFrame
    universe_ey_median: float | None
    universe_roic_median: float | None
    top_n_ey_median: float | None
    top_n_roic_median: float | None