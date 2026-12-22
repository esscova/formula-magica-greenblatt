"""
SELEÇÃO DE QUAIS PAPÉIS ENTRAM NO RANKING
"""

from __future__ import annotations
import pandas as pd

from .config import Config
from .contrato import CAMPOS_OBRIGATORIOS
from .indicadores import calcular_indicadores


def uma_acao_por_empresa(df: pd.DataFrame) -> pd.DataFrame:
    """Classes ON/PN/UNT da mesma empresa trazem os mesmos números contábeis.
    Mantém a mais líquida (maior volume_medio_2m)."""
    return (
        df.sort_values("volume_medio_2m", ascending=False)
        .drop_duplicates(subset=["ebit", "ativo_total"], keep="first")
        .reset_index(drop=True)
    )


def preparar_universo(df: pd.DataFrame, config: Config) -> pd.DataFrame:
    df = df.copy()

    if config.excluir_setores:
        padrao = "|".join(config.excluir_setores)
        df = df[~df["setor"].fillna("").str.contains(padrao, case=False)]

    if config.usar_filtro_liquidez:
        df = df[df["volume_medio_2m"] >= config.volume_medio_minimo]

    df = df.dropna(subset=CAMPOS_OBRIGATORIOS)
    df = df[
        (df["liquidez_corrente"] > 0)
        & (df["ativo_circulante"] > 0)
        & (df["valor_firma"] > 0)
    ]
    df = uma_acao_por_empresa(df)
    df = calcular_indicadores(df)
    return df[df["capital_empregado"] > 0].reset_index(drop=True)
