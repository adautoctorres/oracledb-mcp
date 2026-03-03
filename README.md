# oracledb-mcp

Servidor MCP (*Model Context Protocol*) que expõe acesso **somente leitura** a um banco de dados Oracle para o Claude Code. Utiliza `python-oracledb` em modo *thin* — nenhuma instalação do Oracle Client é necessária.

## Ferramentas disponíveis

| Ferramenta | Descrição |
|---|---|
| `list_schemas` | Lista todos os schemas/usuários acessíveis (`ALL_USERS`) |
| `list_tables` | Lista as tabelas de um schema (`ALL_TABLES`) |
| `describe_table` | Descreve colunas de uma tabela (`ALL_TAB_COLUMNS`) |
| `execute_query` | Executa uma query `SELECT` ou `WITH` com limite de linhas |

Apenas instruções `SELECT` e `WITH` são aceitas pelo `execute_query`. Palavras-chave de DML e DDL (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `TRUNCATE`, `MERGE`, `EXECUTE`, `EXEC`, `CALL`) são bloqueadas por regex antes da execução.

## Pré-requisitos

- Python 3.10+
- Acesso de rede ao banco Oracle
- Claude Code instalado (`claude` no PATH)

## Instalação

**1. Clone o repositório e entre no diretório:**

```bash
git clone <repo-url>
cd oracledb-mcp
```

**2. Crie o arquivo `.env` com as credenciais do banco:**

```env
ORACLE_USER=seu_usuario
ORACLE_PASSWORD=sua_senha
ORACLE_DSN=host:porta/nome_servico
ORACLE_MAX_ROWS=500
```

**3. Instale as dependências:**

```bash
make install
```

Isso cria o virtualenv em `.venv`, instala o pacote em modo editável e corrige o shebang do entry point.

**4. Registre o servidor no Claude Code:**

```bash
make mcp-add
```

O servidor é registrado no escopo de projeto (`.mcp.json`), com as credenciais injetadas como variáveis de ambiente.

## Comandos

```bash
make install       # Cria .venv e instala dependências
make run           # Executa o servidor diretamente via stdio (para testes manuais)
make mcp-add       # Registra o servidor no Claude Code (.mcp.json)
make mcp-remove    # Remove o registro do servidor
make mcp-status    # Exibe o status do servidor registrado
make mcp-reinstall # Remove e re-registra (útil após reinstalar dependências)
```

## Como funciona

O servidor utiliza transporte **stdio** (padrão do FastMCP): ele não roda como daemon em background. O Claude Code inicia o processo sob demanda a cada chamada de ferramenta e o encerra em seguida. Por isso, o `/mcp list` pode exibir "failed to reconnect" entre chamadas — esse comportamento é esperado.

As credenciais são lidas via variáveis de ambiente (`.env` local para `make run`, ou injetadas via `.mcp.json` quando chamado pelo Claude Code).

## Arquivos ignorados pelo git

```
.env          # Credenciais do banco
.venv/        # Virtualenv
.mcp*         # Configuração do MCP (contém credenciais)
```
