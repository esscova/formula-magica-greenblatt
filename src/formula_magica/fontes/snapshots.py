"""
SNAPSHOTS EM CSV

A biblioteca fundamentus não tem histórico; o histórico se forma guardando
uma foto por data. Hoje em CSV;
"""
from __future__ import annotations
from datetime import date
from pathlib import Path
import pandas as pd

from ..core.contrato import Armazenamento, Fonte

class ArmazenamentoCSV(Armazenamento):
    def __init__(self, pasta: str | Path = "dados/snapshots", hoje: date | None = None):
        self.pasta = Path(pasta)
        self.hoje = hoje

    def salvar(self, df: pd.DataFrame) -> str:
        self.pasta.mkdir(parents=True, exist_ok=True)
        data = (self.hoje or date.today()).isoformat()
        copia = df.copy()
        copia["data_coleta"] = data
        caminho = self.pasta / f"snapshot_{data}.csv"
        copia.to_csv(caminho, index=False)
        return str(caminho)

    def listar(self) -> list[Path]:
        return sorted(self.pasta.glob("snapshot_*.csv"))


class FonteSnapshot(Fonte):
    """Fonte que lê um snapshot salvo: reprocessa sem ir ao site."""

    def __init__(self, caminho: str | Path):
        self.caminho = Path(caminho)

    def obter(self) -> pd.DataFrame:
        return pd.read_csv(self.caminho)
