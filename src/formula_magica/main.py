"""Ponto de composição: o ÚNICO arquivo que conhece fontes e saídas concretas.

Para trocar a fonte ou adicionar uma saída, mexa aqui (e só aqui).
"""
from __future__ import annotations

import argparse

from .core.config import Config
from .core.servico import executar
from .fontes.fundamentus import FonteFundamentus
from .fontes.snapshots import ArmazenamentoCSV, FonteSnapshot
from .saidas.terminal import SaidaTerminal


def montar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="formula-magica", description="Fórmula Mágica (B3)")
    p.add_argument("--setor", type=int, default=21, help="id do setor no Fundamentus (21 = Madeira e Papel)")
    p.add_argument("--snapshot", help="usar um CSV salvo em vez de coletar do site")
    p.add_argument("--html", metavar="ARQUIVO", help="também gerar uma página HTML")
    p.add_argument("--salvar", action="store_true", help="guardar a coleta bruta em dados/snapshots")
    p.add_argument("--pasta-snapshots", default="dados/snapshots")
    p.add_argument("--top", type=int, default=20)
    p.add_argument("--sem-filtro-liquidez", action="store_true")
    return p


def main(argv: list[str] | None = None) -> None:
    a = montar_parser().parse_args(argv)
    config = Config(top_n=a.top, usar_filtro_liquidez=not a.sem_filtro_liquidez)

    fonte = FonteSnapshot(a.snapshot) if a.snapshot else FonteFundamentus(setor_id=a.setor)
    saidas = [SaidaTerminal()]
    armazenamento = ArmazenamentoCSV(a.pasta_snapshots) if (a.salvar and not a.snapshot) else None

    executar(fonte, saidas, config, armazenamento)


if __name__ == "__main__":
    main()
