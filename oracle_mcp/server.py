import os
import re
import json
from typing import Any

import oracledb
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

ORACLE_USER = os.getenv("ORACLE_USER", "")
ORACLE_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
ORACLE_DSN = os.getenv("ORACLE_DSN", "")
ORACLE_MAX_ROWS = int(os.getenv("ORACLE_MAX_ROWS", "500"))

# Thin mode is the default in python-oracledb — no Oracle Client installation needed.

mcp = FastMCP("oracle-readonly")

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|MERGE|EXECUTE|EXEC|CALL)\b",
    re.IGNORECASE,
)
_ALLOWED_START = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)


def _get_connection() -> oracledb.Connection:
    return oracledb.connect(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN)


def _rows_to_dicts(cursor: oracledb.Cursor) -> list[dict[str, Any]]:
    if cursor.description is None:
        return []
    cols = [d[0] for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


@mcp.tool()
def list_schemas() -> str:
    """Lista todos os schemas/usuários acessíveis no banco Oracle."""
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT username, account_status, created "
                "FROM all_users "
                "ORDER BY username"
            )
            rows = _rows_to_dicts(cur)
    return json.dumps(rows, default=str)


@mcp.tool()
def list_tables(schema: str) -> str:
    """Lista todas as tabelas de um schema Oracle.

    Args:
        schema: Nome do schema (owner) a consultar (case-insensitive).
    """
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT table_name, num_rows, last_analyzed "
                "FROM all_tables "
                "WHERE owner = :owner "
                "ORDER BY table_name",
                owner=schema.upper(),
            )
            rows = _rows_to_dicts(cur)
    return json.dumps(rows, default=str)


@mcp.tool()
def describe_table(schema: str, table: str) -> str:
    """Descreve as colunas de uma tabela Oracle: nome, tipo de dado e nullable.

    Args:
        schema: Nome do schema (owner) da tabela.
        table: Nome da tabela a descrever.
    """
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT column_name, data_type, data_length, data_precision, "
                "       data_scale, nullable, column_id "
                "FROM all_tab_columns "
                "WHERE owner = :owner AND table_name = :table_name "
                "ORDER BY column_id",
                owner=schema.upper(),
                table_name=table.upper(),
            )
            rows = _rows_to_dicts(cur)
    if not rows:
        return json.dumps({"error": f"Table {schema}.{table} not found or not accessible."})
    return json.dumps(rows, default=str)


@mcp.tool()
def execute_query(query: str, max_rows: int = ORACLE_MAX_ROWS) -> str:
    """Executa uma query SELECT somente leitura no banco Oracle.

    Apenas instruções SELECT e WITH são permitidas. DDL e DML são bloqueados.

    Args:
        query: Instrução SQL SELECT a executar.
        max_rows: Número máximo de linhas a retornar (padrão: 500).
    """
    # Security: must start with SELECT or WITH
    if not _ALLOWED_START.match(query):
        return json.dumps({
            "error": "Apenas queries SELECT ou WITH são permitidas."
        })

    # Security: block dangerous keywords
    match = _FORBIDDEN.search(query)
    if match:
        return json.dumps({
            "error": f"Palavra-chave proibida detectada: '{match.group()}'. "
                     "Apenas consultas SELECT são permitidas."
        })

    # Clamp max_rows to a safe upper bound
    max_rows = min(max_rows, ORACLE_MAX_ROWS)

    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            if cur.description is None:
                return json.dumps({"error": "Query did not return a result set."})
            cols = [d[0] for d in cur.description]
            raw = cur.fetchmany(max_rows + 1)
            truncated = len(raw) > max_rows
            rows = [dict(zip(cols, row)) for row in raw[:max_rows]]

    result: dict[str, Any] = {
        "row_count": len(rows),
        "truncated": truncated,
        "rows": rows,
    }
    return json.dumps(result, default=str)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
