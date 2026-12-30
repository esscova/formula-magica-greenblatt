from datetime import date, datetime, timezone
import pandas as pd

from magic_formula.domain.models import MarketSnapshot
from magic_formula.infrastructure.sqlite_repository import SqliteSnapshotRepository


def test_sqlite_repository_saves_and_loads_snapshot(tmp_path) -> None:
    repo = SqliteSnapshotRepository(db_path=tmp_path / "test.db")
    df = pd.DataFrame(
        [
            {
                "ticker": "LREN3",
                "price": 8.58,
                "ev_ebit": 2.05,
                "roic": 0.2379,
                "liquidity_2m": 231_684_000.0,
                "equity": 10_000_000_000.0,
                "sector_excluded": False,
                "roe": 0.25,
                "ebit_margin": 0.12,
                "pl": 5.91,
                "p_vp": 1.50,
                "dividend_yield": 0.1097,
                "net_debt_equity": -0.11,
            }
        ]
    )
    snapshot = MarketSnapshot(
        source="fundamentus",
        collected_at=datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc),
        data=df,
    )

    repo.save(snapshot)

    loaded = repo.load_by_date(date(2026, 12, 30), "fundamentus")
    assert loaded is not None
    assert len(loaded.data) == 1
    assert loaded.data.loc[0, "ticker"] == "LREN3"
    assert loaded.data["sector_excluded"].dtype == bool

    latest = repo.load_latest("fundamentus")
    assert latest is not None
    assert len(repo.list_snapshots()) == 1