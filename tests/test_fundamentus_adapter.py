from unittest.mock import MagicMock
import pandas as pd
from magic_formula.infrastructure.fundamentus_adapter import FundamentusAdapter

def test_fundamentus_adapter_maps_columns_and_excluded_sectors(monkeypatch) -> None:
    df_raw = pd.DataFrame(
        {
            "Cotação": [8.58, 32.00],
            "P/L": [5.91, 8.10],
            "P/VP": [1.50, 1.90],
            "Div.Yield": [0.1097, 0.065],
            "EV/EBIT": [2.05, 0.0],
            "Mrg Ebit": [0.12, 0.0],
            "ROIC": [0.2379, 0.0],
            "ROE": [0.25, 0.21],
            "Liq.2meses": [231_684_000.0, 400_000_000.0],
            "Patrim. Líq": [10_000_000_000.0, 180_000_000_000.0],
            "Dív.Líq/ Patrim.": ["-0.11", "0.00"],
        },
        index=pd.Index(["LREN3", "ITUB4"], name="papel"),
    )

    monkeypatch.setattr("fundamentus.get_resultado_raw", lambda: df_raw)

    fake_response = MagicMock()
    fake_response.text = "<table><tr><th>Papel</th></tr><tr><td>ITUB4</td></tr></table>"
    fake_response.raise_for_status = MagicMock()

    fake_session = MagicMock()
    fake_session.get.return_value = fake_response

    adapter = FundamentusAdapter(request_delay=0.0, session=fake_session)
    snapshot = adapter.fetch_snapshot(excluded_sectors=(20,))

    assert snapshot.source == "fundamentus"
    assert list(snapshot.data["ticker"]) == ["LREN3", "ITUB4"]
    assert list(snapshot.data["sector_excluded"]) == [False, True]
    assert snapshot.data.loc[0, "net_debt_equity"] == -0.11