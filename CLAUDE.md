# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MCP server that exposes read-only Oracle Database access to Claude Code via four tools: `list_schemas`, `list_tables`, `describe_table`, and `execute_query`. Uses `python-oracledb` in thin mode (no Oracle Client installation required).

## Setup & Commands

Requires a `.env` file (gitignored) with:
```
ORACLE_USER=...
ORACLE_PASSWORD=...
ORACLE_DSN=host:port/service
ORACLE_MAX_ROWS=500
```

```bash
make install      # Create .venv and install package (editable)
make run          # Run server directly (for manual testing via stdio)
make mcp-add      # Register server in Claude Code (.mcp.json, project scope)
make mcp-remove   # Unregister server
make mcp-reinstall # Re-register after reinstalling dependencies
```

**Important:** After any `make install`, the shebang in `.venv/bin/oracledb-mcp` is patched to use the absolute path of the local venv Python. If the venv is recreated manually (without `make install`), this patch is NOT applied — but it's not strictly necessary since setuptools sets the correct shebang automatically.

## Architecture

All logic lives in `oracledb_mcp/server.py`. There are no layers, no abstraction — one file with:

- `_get_connection()` — opens a fresh `oracledb.Connection` per call (no connection pool)
- `_rows_to_dicts()` — converts cursor results to `list[dict]`
- Four `@mcp.tool()` functions that open/close a connection, fetch results, and return JSON strings
- `main()` entry point calling `mcp.run()` (stdio transport, default for FastMCP)

### Security model (execute_query)

`execute_query` enforces read-only access via two regex checks before executing:
1. `_ALLOWED_START` — query must begin with `SELECT` or `WITH`
2. `_FORBIDDEN` — blocks DML/DDL keywords anywhere in the query

`max_rows` is clamped to `ORACLE_MAX_ROWS` from env to prevent runaway queries.

### Known issue: LOB columns

`json.dumps` is called **outside** the `with conn` context block. Oracle LOB objects (CLOB/BLOB) require an open connection to be read. Queries returning LOB columns may raise `DPY-1001: not connected to database` during serialization. Fix: read LOB values inside the connection block before closing.

## MCP Registration

The server is registered at project scope via `.mcp.json` (gitignored via `.mcp*`). Credentials are injected as env vars in `.mcp.json` — never hardcoded in source. To check registration: `claude mcp get oracledb-mcp`.

The server is stdio-type: it does **not** run as a persistent daemon. It starts on demand per tool call. `/mcp list` showing "failed to reconnect" is normal between calls.
