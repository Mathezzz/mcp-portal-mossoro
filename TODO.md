# TODO — Desenvolvimento MCP Portal da Transparência de Mossoró/RN

Checklist enumerado de acompanhamento. Marque `[x]` ao concluir cada etapa para permitir retomada imediata em caso de pausa.

## Etapas

- [x] **1. Fundação do repositório (`chore/repo-setup`)**
  - `.venv`, `pyproject.toml`, `.gitignore`, `.env.example`, `LICENSE`, `AGENTS.md`, `.pre-commit-config.yaml`, `scripts/check_secrets.py`, `scripts/run_tests.py`, fixtures em `tests/fixtures/`, instalação de dependências e hook do pre-commit.
- [x] **2. Núcleo, Logger, Modelos e Cliente HTTP (`feat/core-http-models`)**
  - `config.py`, `logging_config.py` (pasta `logs/` local + JSON estruturado Cloud Logging em `stderr`), `models.py` (validação estrita + `ToolError` + envelope `consultado_em` / `tempo_resposta_ms` / `quantidade_registros`), `http_client.py` (`httpx.AsyncClient`, retry, fallback encoding, cache TTL em memória) e `tests/test_models_validation.py`.
- [x] **3. Tools de Receita (`feat/tools-receita`)**
  - `services/common.py`, `services/receita.py`, `tools/receita.py` (`get_receita_detalhada`, `get_receita_analise`) e `tests/test_receita_tools.py`.
- [x] **4. Tools de Despesa e Orçamento (`feat/tools-despesa`)**
  - `services/despesa.py`, `services/orcamento.py`, `tools/despesa.py` (`buscar_empenhos_despesa`, `get_despesa_analise`, `get_despesa_auditoria`, `get_maiores_credores`, `get_despesa_por_funcao`, `get_despesa_por_secretaria`, `get_despesa_orcamentaria_analise`) e `tests/test_despesa_tools.py`.
- [x] **5. Tools Transversais (`feat/tools-transversais`)**
  - `services/licitacoes.py`, `services/contratos.py`, `tools/transversais.py` (`get_comparativo_receita_despesa` em paralelo, `get_licitacoes` agregada, `get_contratos` agregada) e `tests/test_transversais_tools.py`.
- [x] **6. Tools de Vereadores — SAPL (`feat/tools-vereadores`)**
  - `services/sapl.py`, `tools/vereadores.py` (`get_indicacoes_vereadores` com filtro opcional por vereador) e `tests/test_vereadores_tools.py`.
- [x] **7. Tools de Obras Públicas (`feat/tools-obras`)**
  - `services/obras.py`, `tools/obras.py` (`get_obras`, `check_obra_delay`) e `tests/test_obras_tools.py`.
- [x] **8. MCP Resources e Prompts (`feat/resources-prompts`)**
  - `resources/transparencia.py` (`escopo-e-limitacoes`, `vereadores` com instruções de consulta, `tipos-materia`), `resources/cidade.py` (`pracas`, `pontos-turisticos`, `populacao`, `empreendimentos`, `industrias`), `prompts/transparencia.py` e `tests/test_resources_prompts.py`.
- [x] **9. Servidor FastMCP, Rate Limit, Cloud Run e README (`feat/server-cloudrun-docs`)**
  - `server.py` (stdio + HTTP stateless, rate limit por IP, `/ok`), `Dockerfile`, `cloudrun/deploy.ps1` (`--max-instances=2`, `--concurrency=80`), `cloudrun/env.example`, `README.md` (instalação Claude/Codex + TODO Antigravity/OpenCode) e validação final.
- [ ] **10. Wiki do GitHub (Pós-publicação)**
  - Criar páginas na GitHub Wiki explicando o funcionamento detalhado do projeto, arquitetura, fluxo de agregação, exemplos de uso e troubleshooting.
- [ ] **11. Resource individual de vereadores (Roadmap futuro)**
  - Criar resource `mossoro://camara/vereadores/{cod_parlamentar}` com biografia e dados completos extraídos de `https://sistema.mossoro.rn.leg.br/consultas/parlamentar/biografia/biografia_index_html?cod_parlamentar=<id>`.
- [ ] **12. Matérias de sessão plenária no SAPL (Roadmap futuro)**
  - Explorar e mapear a página `https://sistema.mossoro.rn.leg.br/consultas/sessao_plenaria/agenda_sessao_plen_mostrar_proc?cod_sessao_plen=1320&dat_sessao=15/12/2026` para futura tool/resource de pautas de sessão.
- [ ] **13. Votação nominal por vereador em projetos (Roadmap futuro)**
  - Explorar e identificar no SAPL qual página/link expõe como cada vereador votou em determinado projeto de lei/matéria.
