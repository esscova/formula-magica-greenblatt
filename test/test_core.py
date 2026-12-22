"""
TESTES EM CALCULOS DE INDICADORES E RANKING
"""
import pytest
from formula_magica.core.indicadores import calcular_indicadores
from formula_magica.core.ranking import ranquear_formula_magica

PAPEIS_VALIDOS = ["RANI3", "EUCA4", "DXCO3", "KLBN11", "SUZB3"]


def montar_ranking(bruto, top_n=20):
    """Ajudante: escolhe as 5 empresas válidas, calcula indicadores e ranqueia."""
    validos = bruto[bruto["papel"].isin(PAPEIS_VALIDOS)]
    return ranquear_formula_magica(calcular_indicadores(validos), top_n)


def test_ranking_ordem_e_pontuacao(bruto_1412):
    r = montar_ranking(bruto_1412)
    assert list(r["papel"]) == ["RANI3", "EUCA4", "DXCO3", "KLBN11", "SUZB3"]
    assert list(r["pontuacao"]) == [3, 3, 6, 8, 10]


def test_ranking_desempate_pelo_maior_roic(bruto_1412):
    r = montar_ranking(bruto_1412)
    assert r.loc[0, "pontuacao"] == r.loc[1, "pontuacao"] # empatam
    assert r.loc[0, "roic"] > r.loc[1, "roic"] #RANI3 tem mais ROIC


def test_ranking_respeita_top_n(bruto_1412):
    r = montar_ranking(bruto_1412, top_n=2)
    assert list(r["papel"]) == ["RANI3", "EUCA4"]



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