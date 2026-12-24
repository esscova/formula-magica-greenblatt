"""
TESTE DE PLUGINS
"""
from datetime import date
from formula_magica.fontes.snapshots import ArmazenamentoCSV, FonteSnapshot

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