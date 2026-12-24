"""
TABELA DE SAÍDA NO TERMINAL
"""

from __future__ import annotations
import pandas as pd
from ..core.contrato import Saida

class SaidaTerminal(Saida):
    def __init__(self, escrever=print):
        self._escrever = escrever

    def exibir(self, ranking: pd.DataFrame) -> None:
        t = ranking.copy()
        t["roic"] = (t["roic"] * 100).map("{:.2f}%".format)
        t["earnings_yield"] = (t["earnings_yield"] * 100).map("{:.2f}%".format)
        for c in ("pos_roic", "pos_ey", "pontuacao"):
            t[c] = t[c].astype(int)
        self._escrever(t.to_string(index=False))
