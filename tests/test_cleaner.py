import numpy as np
import pandas as pd
import pytest

from magic_formula.domain.cleaner import parse_numeric_series, sanitize_snapshot_dataframe


def test_parse_numeric_series_handles_br_percentages_and_decimals() -> None:
    raw = pd.Series(["17,57%", "-0.45", "1.234,50", "-", None, 0.25])
    parsed = parse_numeric_series(raw)

    assert pytest.approx(parsed.iloc[0], rel=1e-6) == 0.1757
    assert pytest.approx(parsed.iloc[1], rel=1e-6) == -0.45
    assert pytest.approx(parsed.iloc[2], rel=1e-6) == 1234.50
    assert np.isnan(parsed.iloc[3])
    assert np.isnan(parsed.iloc[4])
    assert pytest.approx(parsed.iloc[5], rel=1e-6) == 0.25


def test_sanitize_snapshot_dataframe_normalizes_tickers_and_types() -> None:
    df = pd.DataFrame(
        [
            {
                "ticker": " petr4 ",
                "price": "42.11",
                "ev_ebit": 3.21,
                "roic": "21,41%",
                "liquidity_2m": 2_251_900_000,
                "equity": 500_000_000_000,
                "sector_excluded": False,
                "net_debt_equity": "0.59",
            }
        ]
    )

    cleaned = sanitize_snapshot_dataframe(df)

    assert cleaned.loc[0, "ticker"] == "PETR4"
    assert cleaned.loc[0, "price"] == pytest.approx(42.11)
    assert cleaned.loc[0, "roic"] == pytest.approx(0.2141)
    assert cleaned.loc[0, "net_debt_equity"] == pytest.approx(0.59)
    assert cleaned["sector_excluded"].dtype == bool


def test_sanitize_snapshot_dataframe_raises_when_column_missing() -> None:
    df = pd.DataFrame([{"ticker": "LREN3", "price": 8.58}])

    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        sanitize_snapshot_dataframe(df)