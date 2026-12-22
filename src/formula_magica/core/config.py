"""
Parametros das regras
"""

from __future__ import annotations 
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    top_n:int = 20
    excluir_setores: tuple[str,...] = ("Financeiro", "Utilidade Pública")
    usar_filtro_liquidez: bool = True
    volume_medio_minimo:float = 1_000_000