"""
FUNDAMENTUS

Fonte: biblioteca `fundamentus` (site fundamentus.com.br).

Este é o ÚNICO arquivo que conhece os nomes de colunas do Fundamentus.
Ele traduz tudo para o contrato do núcleo (core/contrato.py).

"""

from __future__ import annotations
import re
import time
import unicodedata
import pandas as pd
from ..core.contrato import COLUNAS_FONTE, Fonte

MAPEAMENTO = {
    "papel": ["Papel"],
    "empresa": ["Empresa"],
    "setor": ["Setor"],
    "cotacao": ["Cotacao"],
    "valor_mercado": ["Valor_de_mercado"],
    "valor_firma": ["Valor_da_firma"],
    "ebit": ["EBIT_12m", "EBIT"],
    "patrimonio_liquido": ["Patrim_Liq", "Patrimonio_Liquido"],
    "divida_liquida": ["Div_Liquida"],
    "divida_bruta": ["Div_Bruta"],
    "disponibilidades": ["Disponibilidades"],
    "ativo_total": ["Ativo"],
    "ativo_circulante": ["Ativo_Circulante"],
    "liquidez_corrente": ["Liquidez_Corr"],
    "volume_medio_2m": ["Vol_med_2m"],
}

TEXTO = {"papel", "empresa", "setor"}


def _norm(nome: str) -> str:
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def percentual_para_float(valor) -> float:
    """'4.4%' -> 4.4 ; número ou texto numérico -> float ; inválido -> NaN."""
    if valor is None:
        return float("nan")
    texto = str(valor).strip().replace("%", "")
    try:
        return float(texto)
    except ValueError:
        return float("nan")


def _achar(colunas, candidatos: list[str]):
    por_norm = {_norm(c): c for c in colunas}
    for cand in candidatos:
        if _norm(cand) in por_norm:
            return por_norm[_norm(cand)]
    return None


def traduzir(bruto: pd.DataFrame) -> pd.DataFrame:
    """DataFrame do get_papel() (uma ou várias linhas) -> contrato do núcleo."""
    saida = pd.DataFrame(index=bruto.index)
    ausentes = []
    for destino, candidatos in MAPEAMENTO.items():
        origem = _achar(bruto.columns, candidatos)
        if origem is None:
            ausentes.append(f"{destino} (procurei {candidatos})")
            continue
        serie = bruto[origem]
        saida[destino] = serie.astype(str) if destino in TEXTO else serie.map(percentual_para_float)
    if ausentes:
        raise ValueError(
            "Colunas do Fundamentus não encontradas: " + "; ".join(ausentes)
            + f". Colunas disponíveis: {list(bruto.columns)}"
        )
    #fundamentus entrega liquidez corrente em percentual (146 = 1,46).
    saida["liquidez_corrente"] = saida["liquidez_corrente"] / 100
    return saida[COLUNAS_FONTE].reset_index(drop=True)


class FonteFundamentus(Fonte):
    """Coleta todos os papéis de um setor (ou de um conjunto de papéis)."""

    def __init__(self, setor_id: int | None = 21, papeis: list[str] | None = None,
                 cliente=None, pausa: float = 0.3):
        self.setor_id = setor_id
        self.papeis = papeis
        self.pausa = pausa
        self._cliente = cliente #permitir injetar um falso nos testes

    @property
    def cliente(self):
        if self._cliente is None:
            import fundamentus  # import tardio::só precisa estar instalado quem usa esta fonte
            self._cliente = fundamentus
        return self._cliente

    def _listar(self) -> list[str]:
        if self.papeis:
            return list(self.papeis)
        lista = self.cliente.list_papel_setor(self.setor_id)
        return list(lista)

    def obter(self) -> pd.DataFrame:
        linhas, falhas = [], []
        for papel in self._listar():
            try:
                bruto = self.cliente.get_papel(papel)
                if bruto is None or len(bruto) == 0:
                    raise ValueError("resposta vazia")
                linhas.append(traduzir(bruto))
            except Exception as erro: #um papel com problema não derruba a coleta
                falhas.append((papel, str(erro)))
            if self.pausa:
                time.sleep(self.pausa)
        if not linhas:
            raise RuntimeError(f"Nenhum papel coletado. Falhas: {falhas}")
        self.falhas = falhas
        return pd.concat(linhas, ignore_index=True)
