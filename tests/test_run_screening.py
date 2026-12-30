from datetime import datetime
import pandas as pd

from magic_formula.application.run_screening import ScreeningService
from magic_formula.domain.models import MarketSnapshot, ScreeningParams
from magic_formula.infrastructure.sqlite_repository import SqliteSnapshotRepository

class FakeProvider:
    def __init__(self) -> None:
        self.calls = 0

    def fetch_snapshot(self, excluded_sectors: tuple[int, ...]) -> MarketSnapshot:
        self.calls += 1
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
        return MarketSnapshot(
            source="fake",
            collected_at=datetime.now().astimezone(),
            data=df,
        )

def test_screening_service_uses_daily_cache_unless_refresh_requested(tmp_path) -> None:
    provider = FakeProvider()
    repo = SqliteSnapshotRepository(db_path=tmp_path / "cache.db")
    service = ScreeningService(provider=provider, repository=repo, source_name="fake")

    params = ScreeningParams(min_liquidity=1_000_000.0, top_n=10)

    first = service.execute(params=params)
    second = service.execute(params=params)

    assert provider.calls == 1
    assert first.top_n["ticker"].tolist() == ["LREN3"]
    assert second.top_n["ticker"].tolist() == ["LREN3"]

    service.execute(params=params, force_refresh=True)
    assert provider.calls == 2