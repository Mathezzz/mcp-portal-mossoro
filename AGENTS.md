# AGENTS.md

Guia de contexto e desenvolvimento para agentes de IA e contribuidores do **MCP Portal da Transparência de Mossoró/RN** (`mcp-portal-transparencia-mossoro`).

## Visão Geral

Servidor **MCP (Model Context Protocol)** em Python usando **FastMCP** para tornar os dados públicos do Portal da Transparência da Prefeitura de Mossoró/RN e do SAPL da Câmara Municipal acessíveis a agentes de IA (Claude, Codex, entre outros), com respostas agregadas, rápidas e amigáveis para explicar números ao cidadão.

Especificação técnica de referência: [MCP_PORTAL_TRANSPARENCIA_SPEC.md](MCP_PORTAL_TRANSPARENCIA_SPEC.md).

## Arquitetura

- `src/mcp_mossoro/config.py`: configurações via variáveis de ambiente (`.env`).
- `src/mcp_mossoro/logging_config.py`: logs locais em `logs/` + `stderr`, e logs JSON estruturados em `stderr` no Cloud Run (Cloud Logging). **Nunca** escrever logs em `stdout` (corrompe transporte `stdio`).
- `src/mcp_mossoro/http_client.py`: `httpx.AsyncClient` com retry automático, fallback de encoding (`utf-8` → `iso-8859-1`) e cache TTL em memória.
- `src/mcp_mossoro/models.py`: schemas Pydantic v2, validadores de data (`MM/AAAA`, `DD/MM/AAAA`), envelope padrão (`consultado_em`, `tempo_resposta_ms`, `quantidade_registros`, `resultados_truncados`, `cache_hit`, `url`) e conversão de erros para `ToolError` acionáveis.
- `src/mcp_mossoro/services/`: camada pura de extração, validação contábil (anti-dupla contagem), agregação e auditoria.
- `src/mcp_mossoro/tools/`: ferramentas MCP expostas com `readOnlyHint=True`.
- `src/mcp_mossoro/resources/`: resources MCP (escopo LGPD, lista de vereadores com instruções de uso, tipos de matéria e contexto socioeconômico/turístico de Mossoró).
- `src/mcp_mossoro/prompts/`: prompts MCP com regras de roteamento, pt-BR e LGPD.
- `src/mcp_mossoro/server.py`: servidor FastMCP (`stdio` e `streamable-http` stateless com rate limit por IP e `/ok`).

## Fluxo Git Obrigatório

1. **Branch isolada por entrega**: toda nova funcionalidade, ferramenta, resource, correção ou documentação deve ser desenvolvida em uma branch isolada (`feat/<nome>`, `fix/<nome>`, `chore/<nome>`, `docs/<nome>`).
2. **Merge sem fast-forward (`--no-ff`)**: ao finalizar e validar os testes, fazer merge na `main` com `git merge --no-ff <branch>` e mensagem explicativa.
3. **Mensagens de commit descritivas (sem `--signoff`)**: não usar `git commit -s` / `--signoff` (o autor já é registrado no commit). Todo commit e merge deve conter **título claro** e **corpo descrevendo a feature implementada** (ex.: `git commit -m "feat: ..." -m "Descrição detalhada do que foi implementado..."`).
4. **Acompanhamento do `TODO.md`**: após concluir cada etapa, marcar `[x]` no `TODO.md`.

## Testes e Pre-commit

- Ambiente virtual obrigatório: `.venv` na raiz do projeto.
- Rodar testes manualmente:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests -v
  ```
- Toda tool deve ter **pelo menos 1 teste automatizado** (com mocks/fixtures offline) validando retorno agregado, metadados (`consultado_em`, `tempo_resposta_ms`, `quantidade_registros`) e validação de erros de entrada.
- Hooks de `.pre-commit-config.yaml` bloqueiam `.env`/segredos e executam `pytest` antes de cada commit.

## Convenções e Regras de Negócio

- **Idioma**: todas as mensagens, descrições de tools e erros em **português brasileiro (pt-BR)**.
- **Agregação primeiro**: nunca retornar payloads brutos gigantes para o LLM; agregar/resumir antes de responder e respeitar `_LIMITE_MAX_LISTAGEM = 200` e `_LIMITE_MAX_RECEITAS = 500`.
- **LGPD**: o endpoint `/pessoal` foi removido por LGPD — **nunca** implementar nem sugerir consultas de salários ou folha de pagamento.
- **Sem banco de dados**: esta versão utiliza apenas as fontes HTTP ao vivo (e-Publica, SAPL da Câmara e página de Obras da Prefeitura) com cache TTL em memória.
