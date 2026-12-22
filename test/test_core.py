"""
TESTE DE CALCULO DE INDICADORES
"""

import pytest
from formula_magica.core.indicadores import calcular_indicadores

def test_indicadores_formulas(bruto_1412):
    #entrada: só a linha da RANI3
    rani = bruto_1412[bruto_1412["papel"] == "RANI3"]

    #rodar
    resultado = calcular_indicadores(rani)
    l = resultado.iloc[0] #primeira/única linha

    #comparar com o esperado
    assert l["passivo_circulante"] == pytest.approx(500.0)
    assert l["capital_empregado"] == pytest.approx(1000.0)
    assert l["roic"] == pytest.approx(0.182614)
    assert l["earnings_yield"] == pytest.approx(0.1360)