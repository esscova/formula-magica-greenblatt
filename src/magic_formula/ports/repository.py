"""
REGRA DE ARMAZENAMENTO
"""
from __future__ import annotations
from datetime import date
from typing import Protocol
from magic_formula.domain.models import MarketSnapshot

class SnapshotRepository(Protocol):
    """Contrato para cache/armazenamento histórico de snapshots."""

    def save(self, snapshot: MarketSnapshot) -> None:
        ...

    def load_by_date(self, snapshot_date: date, source: str) -> MarketSnapshot | None:
        ...

    def load_latest(self, source: str) -> MarketSnapshot | None:
        ...