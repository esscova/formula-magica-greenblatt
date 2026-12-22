"""
CONTRATOS DO NÚCLEO
O QUE UMA FONTE DEVE ENTREGAR E O QUE UMA SAÍDA RECEBE
"""

from abc import ABC, abstractmethod
import pandas as pd

#colunas que toda fonte de dados precisa entregar
COLUNAS_FONTE = [
    "papel", "empresa", "setor", "cotacao", "valor_mercado", "valor_firma", "ebit", "patrimonio_liquido", "divida_liquida", "divida_bruta", "disponibilidades", "ativo_total", "ativo_circulante",
    "liquidez_corrente", "volume_medio_2m",
]

#campos que não podem estar vazios para cálculos
CAMPOS_OBRIGATORIOS = [
    "cotacao", "valor_mercado", "valor_firma", "ebit", "patrimonio_liquido", "divida_liquida", "divida_bruta", "disponibilidades", "ativo_total", "ativo_circulante", "liquidez_corrente",
]

#colunas para saída
COLUNAS_RANKING = [
    "papel", "empresa", "roic", "earnings_yield", "pos_roic", "pos_ey", "pontuacao",
]

#interfaces
class Fonte(ABC):
    @abstractmethod
    def obter(self) -> pd.DataFrame: 
        pass

class Saida(ABC):
    @abstractmethod
    def exibir(self, ranking:pd.DataFrame) -> None:
        pass

class Armazenamento(ABC):
    @abstractmethod
    def salvar(self, df:pd.DataFrame) -> str:
        pass

#check para buscar violações no contrato
def validar_fonte(df:pd.DataFrame) -> None:
    faltando = [c for c in COLUNAS_FONTE if c not in df.columns]
    if faltando:
        raise ValueError(f"Fonte fora do contrato. Colunas ausentes: {faltando}")