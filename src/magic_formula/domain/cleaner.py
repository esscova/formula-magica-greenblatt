"""
SCRIPT PARA SANITIZACAO DE NUMERICOS
"""
from __future__ import annotations
from typing import Any
import numpy as np
import pandas as pd

from magic_formula.domain.models import OPTIONAL_NUMERIC_COLUMNS, REQUIRED_COLUMNS


def _parse_single_number(value: Any) -> float:
    """Converte strings numéricas (BR/US/percentual) ou números em float."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan

    if isinstance(value, (int, float, np.number)):
        return float(value)

    text = str(value).strip()
    if text in {"", "-", "N/A", "nan", "None"}:
        return np.nan

    is_percent = text.endswith("%")
    if is_percent:
        text = text[:-1].strip()

    # padrao BR :: 1.000,00 -> 1000.00
    if "," in text:
        text = text.replace(".", "").replace(",", ".")

    try:
        number = float(text)
    except ValueError:
        return np.nan

    return number / 100.0 if is_percent else number


def parse_numeric_series(series: pd.Series) -> pd.Series:
    """Converte uma Series potencialmente textual em float64."""
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)
    return series.map(_parse_single_number).astype(float)


def sanitize_snapshot_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza tipos e strings das colunas do contrato canônico."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes para limpeza: {missing}")

    cleaned = df.copy()
    cleaned["ticker"] = cleaned["ticker"].astype(str).str.strip().str.upper()
    cleaned["sector_excluded"] = cleaned["sector_excluded"].fillna(False).astype(bool)

    numeric_cols = ["price", "ev_ebit", "roic", "liquidity_2m", "equity"]
    for col in OPTIONAL_NUMERIC_COLUMNS:
        if col in cleaned.columns:
            numeric_cols.append(col)

    for col in numeric_cols:
        cleaned[col] = parse_numeric_series(cleaned[col])

    return cleaned