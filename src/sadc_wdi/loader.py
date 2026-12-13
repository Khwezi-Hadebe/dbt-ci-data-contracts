"""Load the raw CSV files into Postgres (schema `raw` by default).

Raw tables keep every column as text, exactly as downloaded, plus a `_loaded_at`
timestamp that dbt uses for source freshness. Typing and cleaning happen in dbt.
Each load replaces the table contents inside a single transaction.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
from psycopg import sql

from sadc_wdi.raw_files import RAW_TABLES, RawTable, read_rows


def create_table_statement(schema: str, table: RawTable) -> sql.Composed:
    column_defs: list[sql.Composable] = [
        sql.SQL("{} text").format(sql.Identifier(col)) for col in table.columns
    ]
    column_defs.append(sql.SQL("_loaded_at timestamptz not null default now()"))
    return sql.SQL("create table if not exists {}.{} ({})").format(
        sql.Identifier(schema), sql.Identifier(table.name), sql.SQL(", ").join(column_defs)
    )


def load_table(conn: psycopg.Connection, schema: str, table: RawTable, csv_path: Path) -> int:
    """Replace the contents of one raw table with the rows in `csv_path`."""
    rows = read_rows(csv_path, table)
    target = sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table.name))
    columns = sql.SQL(", ").join(sql.Identifier(col) for col in table.columns)

    conn.execute(create_table_statement(schema, table))
    conn.execute(sql.SQL("truncate table {}").format(target))
    with conn.cursor().copy(sql.SQL("copy {} ({}) from stdin").format(target, columns)) as copy:
        for row in rows:
            copy.write_row(row)
    return len(rows)


def load_all(conninfo: str, raw_dir: Path, schema: str = "raw") -> dict[str, int]:
    """Load every raw table from `raw_dir`; return row counts per table."""
    missing = [t.file_name for t in RAW_TABLES if not (raw_dir / t.file_name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing raw files in {raw_dir}: {missing}. Run the download.")

    counts: dict[str, int] = {}
    with psycopg.connect(conninfo) as conn, conn.transaction():
        conn.execute(sql.SQL("create schema if not exists {}").format(sql.Identifier(schema)))
        for table in RAW_TABLES:
            counts[table.name] = load_table(conn, schema, table, raw_dir / table.file_name)
    return counts
