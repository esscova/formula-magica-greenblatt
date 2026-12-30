from __future__ import annotations

from pathlib import Path

import pandas as pd


def export_dataframe(df: pd.DataFrame, output_path: Path | str) -> Path:
    """Exporta o ranking para CSV ou JSON conforme a extensão informada."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        df.to_csv(path, index=False, sep=";", decimal=",", encoding="utf-8-sig")
    elif suffix == ".json":
        df.to_json(path, orient="records", indent=2, force_ascii=False)
    else:
        raise ValueError(f"Formato não suportado: '{suffix}'. Use .csv ou .json.")

    return path