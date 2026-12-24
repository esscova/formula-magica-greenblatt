"""
TESTE DE PLUGINS
"""
import math
import pandas as pd
import pytest
from datetime import date

from conftest import FonteFalsa
from formula_magica.fontes.snapshots import ArmazenamentoCSV, FonteSnapshot
from formula_magica.core.contrato import COLUNAS_FONTE
from formula_magica.core.servico import gerar_ranking
from formula_magica.saidas.terminal import SaidaTerminal
from formula_magica.fontes.fundamentus import (
    FonteFundamentus, percentual_para_float, traduzir,
)


def test_listar_devolve_snapshots_em_ordem_de_data(bruto_1412, tmp_path):
    # salva primeiro o mais recente, de propósito, para provar que a ordenação funciona
    ArmazenamentoCSV(tmp_path, hoje=date(2026, 12, 21)).salvar(bruto_1412)
    ArmazenamentoCSV(tmp_path, hoje=date(2026, 12, 14)).salvar(bruto_1412)

    arm = ArmazenamentoCSV(tmp_path)
    nomes = [p.name for p in arm.listar()]

    assert nomes == ["snapshot_2026-12-14.csv", "snapshot_2026-12-21.csv"]

def test_ida_e_volta(bruto_1412, tmp_path):
    caminho = ArmazenamentoCSV(tmp_path, hoje=date(2026, 12, 14)).salvar(bruto_1412)
    lido = FonteSnapshot(caminho).obter()
    assert len(lido) == len(bruto_1412)
    assert "data_coleta" in lido.columns

def test_terminal_formata_percentuais_e_posicoes(bruto_1412):
    ranking = gerar_ranking(FonteFalsa(bruto_1412))
    linhas = []
    SaidaTerminal(escrever=linhas.append).exibir(ranking)
    texto = linhas[0]
    assert "RANI3" in texto
    assert "18.26%" in texto
    assert "13.60%" in texto
    assert "3.0" not in texto #posições saem como inteiros

def test_terminal_nao_altera_o_ranking_original(bruto_1412):
    ranking = gerar_ranking(FonteFalsa(bruto_1412))
    antes = ranking.copy()
    SaidaTerminal(escrever=lambda t: None).exibir(ranking)
    assert ranking.equals(antes)

def _bruto_fundamentus(papel="BEEF3", liquidez="146", setor="Alimentos"):
    """Imita o que get_papel() devolve: nomes do Fundamentus, valores em texto."""
    return pd.DataFrame([{
        "Papel": papel, "Empresa": "Empresa " + papel, "Setor": setor,
        "Cotacao": "10.0", "Valor_de_mercado": "5000", "Valor_da_firma": "6000",
        "EBIT_12m": "800", "Patrim_Liq": "2000", "Div_Liquida": "1000",
        "Div_Bruta": "1200", "Disponibilidades": "200", "Ativo": "9000",
        "Ativo_Circulante": "3000", "Liquidez_Corr": liquidez,
        "Vol_med_2m": "5000000",
    }])

def test_percentual_para_float():
    assert percentual_para_float("4.4%") == pytest.approx(4.4)
    assert percentual_para_float("146") == pytest.approx(146.0)
    assert math.isnan(percentual_para_float(None))
    assert math.isnan(percentual_para_float("abc"))

def test_traduzir_converte_liquidez_para_razao():
    t = traduzir(_bruto_fundamentus(liquidez="146"))
    assert list(t.columns) == COLUNAS_FONTE
    assert t.loc[0, "liquidez_corrente"] == pytest.approx(1.46)
    assert t.loc[0, "papel"] == "BEEF3"

def test_traduzir_coluna_ausente_lista_o_que_faltou():
    with pytest.raises(ValueError, match="ativo_total"):
        traduzir(_bruto_fundamentus().drop(columns=["Ativo"]))

def test_fonte_com_cliente_falso():
    class Cliente:
        def list_papel_setor(self, setor_id):
            return ["BEEF3", "SUZB3"]

        def get_papel(self, papel):
            return _bruto_fundamentus(papel=papel)

    fonte = FonteFundamentus(cliente=Cliente(), pausa=0)
    df = fonte.obter()
    assert list(df["papel"]) == ["BEEF3", "SUZB3"]
    assert fonte.falhas == []

def test_papel_com_falha_nao_derruba_a_coleta():
    class Cliente:
        def list_papel_setor(self, setor_id):
            return ["BEEF3", "RUIM3"]

        def get_papel(self, papel):
            if papel == "RUIM3":
                raise RuntimeError("site fora do ar")
            return _bruto_fundamentus(papel=papel)

    fonte = FonteFundamentus(cliente=Cliente(), pausa=0)
    df = fonte.obter()
    assert list(df["papel"]) == ["BEEF3"]
    assert fonte.falhas[0][0] == "RUIM3"