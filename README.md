# MCP Portal da Transparência de Mossoró/RN

Servidor **MCP (Model Context Protocol)** em Python com **FastMCP** para tornar os dados públicos da Prefeitura e da Câmara Municipal de **Mossoró/RN** acessíveis a agentes de IA, entregando informações **já agregadas, validadas e prontas para explicar ao cidadão**.

> **Repositório:** `https://github.com/Mathezzz/mcp-portal-mossoro`  
> **Wiki (Documentação Técnica, Extrações e Agregações):** [Acesse a Wiki do projeto](https://github.com/Mathezzz/mcp-portal-mossoro/wiki)  
> **Licença:** MIT

---

## Principais Recursos

- **Respostas Agregadas e Seguras para Contexto**: Nenhuma tool despeja payloads brutos gigantes; cálculos de receita, despesa (sem dupla contagem), auditoria, maiores credores, licitações e contratos são consolidados antes de responder.
- **Metadados de Transparência em Toda Resposta**: Todas as tools retornam `consultado_em` (fuso `America/Sao_Paulo`), `tempo_resposta_ms`, `quantidade_registros`, `cache_hit` e `url` de origem.
- **Validação Estrita e Erros Acionáveis**: Parâmetros inválidos retornam `ToolError` claro em português indicando exatamente como corrigir.
- **Performance**: `httpx.AsyncClient` com connection pooling, chamadas paralelas (`asyncio.gather` no comparativo) e cache TTL em memória (`CACHE_TTL_SECONDS`).
- **Logs Estruturados**: Logs locais na pasta `logs/` + `stderr` (sem nunca poluir `stdout` no modo `stdio`); em produção (Cloud Run), JSON estruturado para o **Cloud Logging**.
- **Proteção LGPD**: O endpoint `/pessoal` (folha de pagamento) foi removido por LGPD e não é exposto.

---

## Catálogo MCP

### Tools (15 ferramentas)
- **Receita**: `get_receita_detalhada`, `get_receita_analise`
- **Despesa e Orçamento**: `buscar_empenhos_despesa`, `get_despesa_analise`, `get_despesa_auditoria`, `get_maiores_credores`, `get_despesa_por_funcao`, `get_despesa_por_secretaria`, `get_despesa_orcamentaria_analise`
- **Transversais**: `get_comparativo_receita_despesa`, `get_licitacoes`, `get_contratos`
- **Câmara Municipal (SAPL ao vivo)**: `get_indicacoes_vereadores`
- **Obras Públicas**: `get_obras`, `check_obra_delay`

### Resources (8 recursos)
- `mossoro://transparencia/escopo-e-limitacoes` — Regras LGPD e escopo da API
- `mossoro://camara/vereadores` — Lista de vereadores e instruções de como filtrar na tool
- `mossoro://camara/tipos-materia` — Tabela de códigos de matérias legislativas (IND, REQ, PDL etc.)
- `mossoro://cidade/pracas` — Praças de Mossoró e seus nomes populares
- `mossoro://cidade/pontos-turisticos` — Pontos turísticos e eventos culturais
- `mossoro://cidade/populacao` — Dados demográficos (IBGE)
- `mossoro://cidade/empreendimentos` — Perfil de empreendimentos locais
- `mossoro://cidade/industrias` — Principais indústrias (sal marinho, petróleo/gás, fruticultura etc.)

### Prompts (1 prompt)
- `assistente_portal_transparencia` — Instruções de roteamento, formatos de data, pt-BR, BRL e LGPD.

---

## Instalação Local (Desenvolvimento)

```powershell
git clone https://github.com/Mathezzz/mcp-portal-mossoro.git
cd mcp-portal-mossoro

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

### Rodar testes e pre-commit
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
.\.venv\Scripts\pre-commit.exe install
```

### Executar localmente
```powershell
# Modo stdio (para Claude Desktop / Codex local)
.\.venv\Scripts\python.exe -m mcp_mossoro.server --transport stdio

# Modo HTTP (stateless, porta 8080)
.\.venv\Scripts\python.exe -m mcp_mossoro.server --transport http --port 8080
```

---

## Como Instalar nos Provedores de IA

### 1. Claude (Claude Desktop e Claude Code)

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "portal-transparencia-mossoro": {
      "command": "C:\\Users\\SEU_USUARIO\\python\\mcp_portal_transparencia_mossoro\\.venv\\Scripts\\python.exe",
      "args": ["-m", "mcp_mossoro.server", "--transport", "stdio"]
    }
  }
}
```

**Claude Code (CLI)** — usando servidor remoto no Cloud Run (HTTP):
```bash
claude mcp add --transport http portal-transparencia-mossoro https://mcp-mossoro-transparencia.automaclube.com/mcp
```
Ou local via `stdio`:
```bash
claude mcp add portal-transparencia-mossoro -- C:/caminho/.venv/Scripts/python.exe -m mcp_mossoro.server --transport stdio
```

### 2. Codex (OpenAI Codex CLI)

Via CLI (servidor remoto HTTP):
```bash
codex mcp add portal-transparencia-mossoro --url https://mcp-mossoro-transparencia.automaclube.com/mcp
```
Ou no `~/.codex/config.toml` (local `stdio`):
```toml
[mcp_servers.portal-transparencia-mossoro]
command = "C:/caminho/.venv/Scripts/python.exe"
args = ["-m", "mcp_mossoro.server", "--transport", "stdio"]
```

### 3. Antigravity

No **Antigravity**, adicione o servidor MCP no arquivo de configuração `mcp_config.json` (acessível pelo painel de MCP Servers → *Manage MCP Servers* → *View raw config*):

**Modo remoto (Cloud Run / HTTP):**
```json
{
  "mcpServers": {
    "portal-transparencia-mossoro": {
      "serverUrl": "https://mcp-mossoro-transparencia.automaclube.com/mcp"
    }
  }
}
```

**Modo local (`stdio`):**
```json
{
  "mcpServers": {
    "portal-transparencia-mossoro": {
      "command": "C:\\Users\\SEU_USUARIO\\python\\mcp_portal_transparencia_mossoro\\.venv\\Scripts\\python.exe",
      "args": ["-m", "mcp_mossoro.server", "--transport", "stdio"]
    }
  }
}
```

### 4. OpenCode

No **OpenCode**, configure o servidor MCP no arquivo `opencode.json` na raiz do projeto (ou em `~/.config/opencode/opencode.json`):

**Modo remoto (Cloud Run / HTTP):**
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "portal-transparencia-mossoro": {
      "type": "remote",
      "url": "https://mcp-mossoro-transparencia.automaclube.com/mcp",
      "enabled": true
    }
  }
}
```

**Modo local (`stdio`):**
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "portal-transparencia-mossoro": {
      "type": "local",
      "command": [
        "C:\\Users\\SEU_USUARIO\\python\\mcp_portal_transparencia_mossoro\\.venv\\Scripts\\python.exe",
        "-m",
        "mcp_mossoro.server",
        "--transport",
        "stdio"
      ],
      "enabled": true
    }
  }
}
```

---

## Deploy no Google Cloud Run

O script `cloudrun/deploy.ps1` publica o servidor público (`--allow-unauthenticated`, `--max-instances 2`, `--concurrency 80`, logs JSON para o Cloud Logging):

```powershell
powershell -ExecutionPolicy Bypass -File cloudrun/deploy.ps1 -ProjectId SEU_PROJETO_GCP
```

---

## TODO (Próximas Features)

- [x] **Antigravity**: Adicionar guia de configuração e integração nativa no README.
- [x] **OpenCode**: Adicionar guia de configuração no `opencode.json` para consumo local e remoto.
- [x] **GitHub Wiki**: Páginas publicadas na [Wiki do repositório](https://github.com/Mathezzz/mcp-portal-mossoro/wiki) explicando extrações, agregações, transparência em erros, catálogo e deploy.

---

## Exemplos de Agentes Consumidores

Veja exemplos práticos de agentes que consomem este servidor MCP em produção (via `streamable-http`) no repositório:
- **[agente-consumidor-mcp-portal-mossoro](https://github.com/Mathezzz/agente-consumidor-mcp-portal-mossoro)** — Contém implementações com **CrewAI** e **LangChain (`create_agent`)**, memória das últimas 6 mensagens e logging estruturado.

---

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](LICENSE) para mais detalhes.
