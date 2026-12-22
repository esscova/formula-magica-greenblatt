"""
DADOS SINTETICOS PARA TESTES
"""

import pandas as pd
import pytest

from formula_magica.core.contrato import COLUNAS_FONTE, Fonte

def linha(papel, roic, ey, volume=5e6, setor="Madeira e Papel", empresa=None,
          disp=50.0, ebit=None, capital=1000.0):
    """Monta uma linha de fonte coerente: capital empregado = `capital`."""
    ac, lc = 1000.0, 2.0
    pc = ac / lc
    cgl = (ac - disp) - pc
    af = capital - cgl
    at = ac + af
    ebit = roic * capital if ebit is None else ebit
    vf = ebit / ey if ey else 1000.0
    db = 200.0
    return {
        "papel": papel, "empresa": empresa or papel, "setor": setor, "cotacao": 10.0,
        "valor_mercado": vf - (db - disp), "valor_firma": vf, "ebit": ebit,
        "patrimonio_liquido": 500.0, "divida_liquida": db - disp, "divida_bruta": db,
        "disponibilidades": disp, "ativo_total": at, "ativo_circulante": ac,
        "liquidez_corrente": lc, "volume_medio_2m": volume,
    }


@pytest.fixture
def bruto_1412():
    linhas = [
        linha("RANI3", 0.182614, 0.1360),
        linha("EUCA4", 0.124054, 0.2265, volume=1.32e6),
        linha("DXCO3", 0.053935, 0.0802),
        linha("KLBN11", 0.050979, 0.0538, volume=9e6),
        linha("SUZB3", 0.047148, 0.0503),
        # duplicata de classe de ação da Klabin: mesmos EBIT e ativo, menos líquida
        {**linha("KLBN4", 0.050979, 0.0538, volume=3e6)},
        # filtrados pela liquidez
        linha("MSPA4", -0.10, -0.01, volume=155.0),
        linha("EUCA3", 0.124054, 0.2265, volume=6.6e3),
        # setor excluído
        linha("BBAS3", 0.30, 0.30, setor="Financeiro"),
    ]
    df = pd.DataFrame(linhas)[COLUNAS_FONTE]
    return df


class FonteFalsa(Fonte):
    def __init__(self, df):
        self.df = df

    def obter(self):
        return self.df.copy()