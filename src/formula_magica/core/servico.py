"""
SERVICO DA APLICACAO
"""

from __future__ import annotations
import pandas as pd

from .config import Config
from .contrato import Armazenamento, Fonte, Saida, validar_fonte
from .filtros import preparar_universo
from .ranking import ranquear_formula_magica


def gerar_ranking(fonte: Fonte, config: Config | None = None) -> pd.DataFrame:
    config = config or Config()
    bruto = fonte.obter()
    validar_fonte(bruto)
    universo = preparar_universo(bruto, config)
    return ranquear_formula_magica(universo, config.top_n)


def executar(
    fonte: Fonte,
    saidas: list[Saida],
    config: Config | None = None,
    armazenamento: Armazenamento | None = None,
) -> pd.DataFrame:
    """Fluxo completo. O snapshot guarda o dado BRUTO (filtros se aplicam depois)."""
    config = config or Config()
    bruto = fonte.obter()
    validar_fonte(bruto)
    if armazenamento is not None:
        armazenamento.salvar(bruto)
    ranking = ranquear_formula_magica(preparar_universo(bruto, config), config.top_n)
    for saida in saidas:
        saida.exibir(ranking)
    return ranking
