"""
TESTES DO NUCLEO
"""
import pytest
from formula_magica.core.indicadores import calcular_indicadores
from formula_magica.core.ranking import ranquear_formula_magica
from conftest import FonteFalsa
from formula_magica.core.contrato import (
    COLUNAS_RANKING, Armazenamento, Saida, validar_fonte,
)
from formula_magica.core.servico import executar, gerar_ranking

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


def test_ranking_de_referencia(bruto_1412):
    r = gerar_ranking(FonteFalsa(bruto_1412))
    assert list(r["papel"]) == ["RANI3", "EUCA4", "DXCO3", "KLBN11", "SUZB3"]
    assert list(r["pontuacao"]) == [3, 3, 6, 8, 10]
    assert list(r.columns) == COLUNAS_RANKING


def test_fonte_fora_do_contrato_falha_com_mensagem_clara(bruto_1412):
    with pytest.raises(ValueError, match="fora do contrato"):
        validar_fonte(bruto_1412.drop(columns=["ebit"]))

def test_executar_chama_saidas_e_armazenamento(bruto_1412):
    chamadas = {"saida": [], "arm": []}

    class SaidaFalsa(Saida):
        def exibir(self, ranking):
            chamadas["saida"].append(len(ranking))

    class ArmazenamentoFalso(Armazenamento):
        def salvar(self, df):
            chamadas["arm"].append(len(df)) #guarda o BRUTO, sem filtros
            return "x"

    executar(FonteFalsa(bruto_1412), [SaidaFalsa(), SaidaFalsa()], armazenamento=ArmazenamentoFalso())

    assert chamadas["saida"] == [5, 5] #2 saídas, 5 linhas cada
    assert chamadas["arm"] == [len(bruto_1412)] #salvou as 9 linhas brutas