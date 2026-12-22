"""
INDICADORES DA FORMULA MAGICA

Aproximações assumidas (a fonte não traz o balanço completo):
- passivo_circulante = ativo_circulante / liquidez_corrente
- ativo_fixo_liquido = ativo_total - ativo_circulante
- todo o caixa é removido (Greenblatt remove apenas o caixa em excesso)
- dívida de curto prazo permanece dentro do passivo circulante
"""

from __future__ import annotations
import pandas as pd

def calcular_indicadores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["passivo_circulante"] = df["ativo_circulante"] / df["liquidez_corrente"]
    df["capital_giro_liquido"] = (
        (df["ativo_circulante"] - df["disponibilidades"]) - df["passivo_circulante"]
    )
    df["ativo_fixo_liquido"] = df["ativo_total"] - df["ativo_circulante"]
    df["capital_empregado"] = df["capital_giro_liquido"] + df["ativo_fixo_liquido"]
    df["roic"] = df["ebit"] / df["capital_empregado"]
    df["earnings_yield"] = df["ebit"] / df["valor_firma"]
    return df
