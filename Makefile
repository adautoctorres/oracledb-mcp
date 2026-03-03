VENV       := .venv
PYTHON     := $(VENV)/bin/python
PIP        := $(VENV)/bin/pip
ENTRY      := $(VENV)/bin/oracledb-mcp
MCP_NAME   := oracledb-mcp
MCP_SCOPE  := project

include .env
export ORACLE_USER ORACLE_PASSWORD ORACLE_DSN ORACLE_MAX_ROWS

.PHONY: install run mcp-add mcp-remove mcp-status mcp-reinstall

## Cria o virtualenv e instala as dependências
install:
	python3 -m venv $(VENV)
	$(PIP) install -e .
	# Corrige o shebang do entry point para apontar ao venv correto
	sed -i "1s|.*|#!$(CURDIR)/$(PYTHON)|" $(ENTRY)

## Executa o servidor MCP diretamente (útil para testes)
run:
	$(PYTHON) -m oracledb_mcp.server

## Registra o servidor no Claude Code (escopo: project → .mcp.json)
mcp-add:
	claude mcp add $(MCP_NAME) \
		-s $(MCP_SCOPE) \
		-e ORACLE_USER=$(ORACLE_USER) \
		-e ORACLE_PASSWORD=$(ORACLE_PASSWORD) \
		-e "ORACLE_DSN=$(ORACLE_DSN)" \
		-e ORACLE_MAX_ROWS=$(ORACLE_MAX_ROWS) \
		-- $(CURDIR)/$(ENTRY)

## Remove o servidor do Claude Code
mcp-remove:
	claude mcp remove $(MCP_NAME) -s $(MCP_SCOPE)

## Exibe status do servidor registrado
mcp-status:
	claude mcp get $(MCP_NAME)

## Remove e re-registra o servidor (útil após reinstalar dependências)
mcp-reinstall: mcp-remove mcp-add
