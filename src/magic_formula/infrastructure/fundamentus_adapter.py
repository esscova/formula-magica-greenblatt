"""
DADOS PARA O CONTRATO VIA FUNDAMENTUS E SCRAPING
"""
from __future__ import annotations

import io
import logging
import time
from datetime import datetime

import fundamentus
import pandas as pd
import requests

from magic_formula.domain.cleaner import sanitize_snapshot_dataframe
from magic_formula.domain.models import MarketSnapshot

logger = logging.getLogger(__name__)

DEFAULT_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.fundamentus.com.br/resultado.php",
    "Connection": "close",
}

class FundamentusAdapter:
    """Adaptador de coleta de dados fundamentalistas via Fundamentus."""

    source_name = "fundamentus"
    sector_url_template = "https://www.fundamentus.com.br/resultado.php?setor={sector_id}"

    def __init__(
        self,
        request_delay: float = 3.0,
        timeout: float = 15.0,
        max_retries: int = 3,
        session: requests.Session | None = None,
    ) -> None:
        self.request_delay = request_delay
        self.timeout = timeout
        self.max_retries = max_retries
        self._session = session or requests.Session()

    def _fetch_sector_tickers(self, sector_id: int) -> list[str]:
        url = self.sector_url_template.format(sector_id=sector_id)

        for attempt in range(1, self.max_retries + 1):
            resp = self._session.get(url, headers=DEFAULT_HEADERS, timeout=self.timeout)
            resp.raise_for_status()

            if resp.text.strip():
                tables = pd.read_html(io.StringIO(resp.text), decimal=",", thousands=".")
                if tables and "Papel" in tables[0].columns:
                    tickers = tables[0]["Papel"].astype(str).str.strip().str.upper().tolist()
                    logger.info("Setor %2d: %d papéis coletados", sector_id, len(tickers))
                    return tickers

            wait = 5.0 * attempt if self.request_delay > 0 else 0.0
            logger.warning(
                "Setor %2d: resposta vazia na tentativa %d/%d; aguardando %.1fs",
                sector_id,
                attempt,
                self.max_retries,
                wait,
            )
            if wait > 0:
                time.sleep(wait)

        raise RuntimeError(
            f"Não foi possível obter os papéis do setor {sector_id} após {self.max_retries} tentativas."
        )

    def _fetch_excluded_tickers(self, excluded_sectors: tuple[int, ...]) -> set[str]:
        excluded_tickers: set[str] = set()
        for idx, sector_id in enumerate(excluded_sectors):
            excluded_tickers.update(self._fetch_sector_tickers(sector_id))
            if self.request_delay > 0 and idx < len(excluded_sectors) - 1:
                time.sleep(self.request_delay)
        return excluded_tickers

    def fetch_snapshot(self, excluded_sectors: tuple[int, ...]) -> MarketSnapshot:
        logger.info("Coletando tabela geral de indicadores do Fundamentus...")
        df_raw = fundamentus.get_resultado_raw()

        if df_raw.empty:
            raise RuntimeError("A consulta ao Fundamentus retornou uma base vazia.")

        excluded_tickers = (
            self._fetch_excluded_tickers(excluded_sectors) if excluded_sectors else set()
        )

        tickers = df_raw.index.astype(str).str.strip().str.upper()

        canonical_df = pd.DataFrame(
            {
                "ticker": tickers,
                "price": df_raw["Cotação"].values,
                "ev_ebit": df_raw["EV/EBIT"].values,
                "roic": df_raw["ROIC"].values,
                "liquidity_2m": df_raw["Liq.2meses"].values,
                "equity": df_raw["Patrim. Líq"].values,
                "sector_excluded": tickers.isin(excluded_tickers),
                "roe": df_raw["ROE"].values,
                "ebit_margin": df_raw["Mrg Ebit"].values,
                "pl": df_raw["P/L"].values,
                "p_vp": df_raw["P/VP"].values,
                "dividend_yield": df_raw["Div.Yield"].values,
                "net_debt_equity": df_raw["Dív.Líq/ Patrim."].values,
            }
        )

        cleaned_df = sanitize_snapshot_dataframe(canonical_df)

        return MarketSnapshot(
            source=self.source_name,
            collected_at=datetime.now().astimezone(),
            data=cleaned_df,
        )