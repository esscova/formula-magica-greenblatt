"""
ORQUESTRA O FLUXO USANDO AS PORTAS MARKETDATAPROVIDER E SNAPSHOTREPOSITORY
"""

from __future__ import annotations
import logging
from datetime import date

from magic_formula.domain.engine import run_magic_formula
from magic_formula.domain.models import MarketSnapshot, ScreeningParams, ScreeningResult
from magic_formula.ports.data_provider import MarketDataProvider
from magic_formula.ports.repository import SnapshotRepository

logger = logging.getLogger(__name__)

class ScreeningService:
    """Caso de uso principal: coleta/cache do snapshot e execução do ranking."""

    def __init__(
        self,
        provider: MarketDataProvider,
        repository: SnapshotRepository | None = None,
        source_name: str = "fundamentus",
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.source_name = source_name

    def collect_today(self, params: ScreeningParams, force_refresh: bool = False) -> MarketSnapshot:
        today = date.today()

        if self.repository is not None and not force_refresh:
            cached = self.repository.load_by_date(today, self.source_name)
            if cached is not None:
                logger.info("Snapshot carregado do cache (%s).", today.isoformat())
                return cached

        snapshot = self.provider.fetch_snapshot(params.excluded_sectors)
        if self.repository is not None:
            self.repository.save(snapshot)
            logger.info("Snapshot salvo no repositório (%s).", snapshot.collected_at.date())

        return snapshot

    def execute(
        self,
        params: ScreeningParams | None = None,
        force_refresh: bool = False,
        snapshot_date: date | None = None,
    ) -> ScreeningResult:
        active_params = params or ScreeningParams()

        if snapshot_date is not None:
            if self.repository is None:
                raise ValueError("Repositório necessário para consultar snapshot por data.")
            snapshot = self.repository.load_by_date(snapshot_date, self.source_name)
            if snapshot is None:
                raise FileNotFoundError(
                    f"Nenhum snapshot encontrado para {snapshot_date.isoformat()}."
                )
        else:
            snapshot = self.collect_today(active_params, force_refresh=force_refresh)

        return run_magic_formula(snapshot, active_params)