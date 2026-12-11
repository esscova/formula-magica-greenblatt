from abc import ABC, abstractmethod
import fundamentus
import pandas as pd

class IndicadoresFinanceirosAbs(ABC):
    
    @abstractmethod
    def recuperar_lista_acoes_por_setor(self, setor_id:int) -> list:
        pass
    
    @abstractmethod
    def recuperar_indicadores_por_papel(self, papel: str) -> dict:
        pass

    @abstractmethod
    def recuperar_indicadores_por_setor(self, papeis: list[str]) -> pd.DataFrame:
        pass

class Fundamentus(IndicadoresFinanceirosAbs):
    def __init__(self):
        self.CAMPOS_OBRIGATORIOS:list = ["cotacao", "valor_mercado", "valor_firma", "ebit",
                                         "patrimonio_liquido", "divida_liquida", "divida_bruta",
                                         "disponibilidades", "ativo_total", "ativo_circulante", "liquidez_corrente",
                                         ]
        
    def recuperar_lista_acoes_por_setor(self, setor_id: int) -> list:
        return fundamentus.list_papel_setor(setor_id)

    def recuperar_indicadores_por_papel(self, papel: str) -> dict:
        """Retorna os indicadores de um papel no contrato interno do projeto."""
        bruto = fundamentus.get_papel(papel)
        linha = bruto.iloc[0]
        registro = {
            "papel": papel,
            "empresa": str(linha["Empresa"]),
            "setor": linha["Setor"],
            "cotacao": float(linha["Cotacao"]),
            "valor_mercado": float(linha["Valor_de_mercado"]),
            "valor_firma": float(linha["Valor_da_firma"]),
            "ebit": float(linha["EBIT_12m"]),
            "patrimonio_liquido": float(linha["Patrim_Liq"]),
            "divida_liquida": float(linha["Div_Liquida"]),
            "divida_bruta": float(linha["Div_Bruta"]),
            "disponibilidades": float(linha["Disponibilidades"]),
            "ativo_total": float(linha["Ativo"]),
            "ativo_circulante": float(linha["Ativo_Circulante"]),
            "liquidez_corrente": float(linha["Liquidez_Corr"])/100,
            "volume_medio_2m": float(linha["Vol_med_2m"]),
        }
        faltando = [c for c in self.CAMPOS_OBRIGATORIOS if pd.isna(registro[c])]
        if faltando:
            raise ValueError(f"{papel}: campos ausentes {faltando}")
        return registro

    def recuperar_indicadores_por_setor(self, papeis: list[str]) -> pd.DataFrame:
        linhas, falhas = [], []
        for t in papeis:
            try:
                linhas.append(self.recuperar_indicadores_por_papel(t))
            except Exception as e:
                falhas.append((t, str(e)))
        df = pd.DataFrame(linhas)
        df["data_coleta"] = pd.Timestamp.today().normalize()
        print(f"Coletados: {len(df)} | Falhas: {len(falhas)} | Total do setor: {len(papeis)}")
        if falhas:
            print(pd.DataFrame(falhas, columns=["papel", "erro"]).to_string(index=False))
        return df

def main():
    from pathlib import Path

    fundamentus = Fundamentus()
    setor = 21
    tickers = fundamentus.recuperar_lista_acoes_por_setor(setor)
    snapshot = fundamentus.recuperar_indicadores_por_setor(tickers)
    filepath = Path('../dados/raw')
    filepath.mkdir(parents=True, exist_ok=True)
    snapshot.to_csv(filepath/'raw.csv', encoding='utf-8', index=False)
    print(f'CSV salvo em: {filepath}')

if __name__ == '__main__':
    main()