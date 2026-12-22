"""
TESTES DA SELEÇÃO DE UNIVERSO
"""

from formula_magica.core.config import Config
from formula_magica.core.filtros import preparar_universo, uma_acao_por_empresa


def test_universo_com_config_padrao(bruto_1412):
    u = preparar_universo(bruto_1412, Config())
    papeis = set(u["papel"])
    assert "KLBN4" not in papeis #classe duplicada da Klabin
    assert "MSPA4" not in papeis #sem liquidez
    assert "EUCA3" not in papeis #sem liquidez
    assert "BBAS3" not in papeis #setor excluído
    assert len(u) == 5


def test_sem_filtro_de_liquidez_mantem_papeis_iliquidos(bruto_1412):
    u = preparar_universo(bruto_1412, Config(usar_filtro_liquidez=False))
    assert "MSPA4" in set(u["papel"])


def test_uma_acao_por_empresa_mantem_a_mais_liquida(bruto_1412):
    klbn = bruto_1412[bruto_1412["papel"].isin(["KLBN11", "KLBN4"])]
    r = uma_acao_por_empresa(klbn)
    assert list(r["papel"]) == ["KLBN11"] #vol 9e6 > 3e6


def test_universo_calcula_indicadores(bruto_1412):
    u = preparar_universo(bruto_1412, Config())
    assert "roic" in u.columns
    assert "earnings_yield" in u.columns