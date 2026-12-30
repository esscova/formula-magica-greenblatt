"""
PERSISTÊNCIAS DE SNAPSHOTS EM DUAS TABELAS: METADADOS E DADOS
"""
from __future__ import annotations
import sqlite3
from datetime import date, datetime
from pathlib import Path
import pandas as pd
from magic_formula.domain.models import MarketSnapshot

class SqliteSnapshotRepository:
    """Repositório SQLite para cache diário e histórico de snapshots."""

    def __init__(self, db_path: Path | str = Path("data/magic_formula.db")) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_date TEXT NOT NULL,
                    source TEXT NOT NULL,
                    collected_at TEXT NOT NULL,
                    row_count INTEGER NOT NULL,
                    UNIQUE(snapshot_date, source)
                );

                CREATE TABLE IF NOT EXISTS snapshot_rows (
                    snapshot_id INTEGER NOT NULL,
                    ticker TEXT NOT NULL,
                    price REAL,
                    ev_ebit REAL,
                    roic REAL,
                    liquidity_2m REAL,
                    equity REAL,
                    sector_excluded INTEGER NOT NULL,
                    roe REAL,
                    ebit_margin REAL,
                    pl REAL,
                    p_vp REAL,
                    dividend_yield REAL,
                    net_debt_equity REAL,
                    FOREIGN KEY (snapshot_id) REFERENCES snapshots(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_snapshot_rows_snapshot_id
                    ON snapshot_rows(snapshot_id);
                """
            )

    def save(self, snapshot: MarketSnapshot) -> None:
        snapshot_date = snapshot.collected_at.date().isoformat()
        collected_at = snapshot.collected_at.isoformat()

        df_to_save = snapshot.data.copy()
        df_to_save["sector_excluded"] = df_to_save["sector_excluded"].astype(int)

        with self._connect() as conn:
            conn.execute(
                "DELETE FROM snapshots WHERE snapshot_date = ? AND source = ?",
                (snapshot_date, snapshot.source),
            )
            cursor = conn.execute(
                """
                INSERT INTO snapshots (snapshot_date, source, collected_at, row_count)
                VALUES (?, ?, ?, ?)
                """,
                (snapshot_date, snapshot.source, collected_at, len(df_to_save)),
            )
            snapshot_id = cursor.lastrowid
            df_to_save["snapshot_id"] = snapshot_id
            df_to_save.to_sql("snapshot_rows", conn, if_exists="append", index=False)

    def _load_rows(self, conn: sqlite3.Connection, snapshot_id: int) -> pd.DataFrame:
        df = pd.read_sql_query(
            """
            SELECT
                ticker, price, ev_ebit, roic, liquidity_2m, equity,
                sector_excluded, roe, ebit_margin, pl, p_vp,
                dividend_yield, net_debt_equity
            FROM snapshot_rows
            WHERE snapshot_id = ?
            """,
            conn,
            params=(snapshot_id,),
        )
        df["sector_excluded"] = df["sector_excluded"].astype(bool)
        return df

    def load_by_date(self, snapshot_date: date, source: str) -> MarketSnapshot | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, collected_at
                FROM snapshots
                WHERE snapshot_date = ? AND source = ?
                """,
                (snapshot_date.isoformat(), source),
            ).fetchone()

            if row is None:
                return None

            snapshot_id, collected_at_str = row
            df = self._load_rows(conn, snapshot_id)

        return MarketSnapshot(
            source=source,
            collected_at=datetime.fromisoformat(collected_at_str),
            data=df,
        )

    def load_latest(self, source: str) -> MarketSnapshot | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, collected_at
                FROM snapshots
                WHERE source = ?
                ORDER BY snapshot_date DESC, id DESC
                LIMIT 1
                """,
                (source,),
            ).fetchone()

            if row is None:
                return None

            snapshot_id, collected_at_str = row
            df = self._load_rows(conn, snapshot_id)

        return MarketSnapshot(
            source=source,
            collected_at=datetime.fromisoformat(collected_at_str),
            data=df,
        )

    def list_snapshots(self) -> list[dict[str, str | int]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT snapshot_date, source, collected_at, row_count
                FROM snapshots
                ORDER BY snapshot_date DESC, id DESC
                """
            ).fetchall()

        return [
            {
                "snapshot_date": r[0],
                "source": r[1],
                "collected_at": r[2],
                "row_count": r[3],
            }
            for r in rows
        ]