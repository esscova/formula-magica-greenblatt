"""
"""

from datetime import date
from formula_magica.fontes.snapshots import ArmazenamentoCSV
from formula_magica.main import main


def test_main_com_snapshot_imprime_ranking(bruto_1412, tmp_path, capsys):
    caminho = ArmazenamentoCSV(tmp_path, hoje=date(2026, 12, 14)).salvar(bruto_1412)

    main(["--snapshot", caminho, "--top", "3"])

    saida = capsys.readouterr().out
    assert "RANI3" in saida
    assert "EUCA4" in saida
    assert "DXCO3" in saida
    assert "KLBN11" not in saida #fora do top 3


def test_main_sem_filtro_de_liquidez(bruto_1412, tmp_path, capsys):
    caminho = ArmazenamentoCSV(tmp_path, hoje=date(2026, 12, 14)).salvar(bruto_1412)
    main(["--snapshot", caminho, "--sem-filtro-liquidez"])
    assert "MSPA4" in capsys.readouterr().out