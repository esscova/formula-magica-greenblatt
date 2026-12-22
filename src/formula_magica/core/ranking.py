"""
RANKING DA FORMULA

Soma a posição em ROIC com a posição em earnings yield; menor soma vence.
Desempate por maior ROIC (escolha do projeto, não faz parte da fórmula original).
"""

from __future__ import annotations
import pandas as pd
from .contrato import COLUNAS_RANKING

def ranquear_formula_magica(df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    df = df.copy()
    df["pos_roic"] = df["roic"].rank(ascending=False, method="min")
    df["pos_ey"] = df["earnings_yield"].rank(ascending=False, method="min")
    df["pontuacao"] = df["pos_roic"] + df["pos_ey"]
    ordenado = df.sort_values(["pontuacao", "roic"], ascending=[True, False]).head(top_n)
    return ordenado[COLUNAS_RANKING].reset_index(drop=True)