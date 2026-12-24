"""
SAÍDA EM HTML
"""
from __future__ import annotations
from html import escape
from pathlib import Path
import pandas as pd
from ..core.contrato import Saida

MODELO = """
<!doctype html>
    <html lang="pt-BR">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Fórmula Mágica — Ranking</title>
            <style>
                body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:56rem;padding:0 1rem;color:#1b1b1b}}
                table{{border-collapse:collapse;width:100%}}
                th,td{{padding:.5rem .75rem;border-bottom:1px solid #ddd;text-align:right}}
                th:nth-child(-n+2),td:nth-child(-n+2){{text-align:left}}
                th{{background:#f4f4f4}}
            </style>
        </head>
        <body>
            <h1>Fórmula Mágica de Greenblatt</h1>
            <p>Menor pontuação = melhor (posição em ROIC + posição em earnings yield).</p>
            <table>
                <thead>
                    <tr>{cabecalho}</tr>
                </thead>
                <tbody>{linhas}</tbody>
            </table>
        </body>
    </html>
"""

ROTULOS = ["Papel", "Empresa", "ROIC", "Earnings yield", "Pos. ROIC", "Pos. EY", "Pontuação"]


class SaidaHTML(Saida):
    def __init__(self, caminho: str | Path = "ranking.html"):
        self.caminho = Path(caminho)

    def exibir(self, ranking: pd.DataFrame) -> None:
        cabecalho = "".join(f"<th>{r}</th>" for r in ROTULOS)
        linhas = ""
        for _, l in ranking.iterrows():
            celulas = [
                escape(str(l["papel"])), escape(str(l["empresa"])),
                f"{l['roic'] * 100:.2f}%", f"{l['earnings_yield'] * 100:.2f}%",
                int(l["pos_roic"]), int(l["pos_ey"]), int(l["pontuacao"]),
            ]
            linhas += "<tr>" + "".join(f"<td>{c}</td>" for c in celulas) + "</tr>"
        self.caminho.write_text(MODELO.format(cabecalho=cabecalho, linhas=linhas), encoding="utf-8")
