"""
REGRA DE ENTRADA
"""

from __future__ import annotations
from typing import Protocol
from magic_formula.domain.models import MarketSnapshot


class MarketDataProvider(Protocol):
    """Contrato para qualquer fonte externa (Fundamentus, CVM, CSV, API)."""

    def fetch_snapshot(self, excluded_sectors: tuple[int, ...]) -> MarketSnapshot:
        ...