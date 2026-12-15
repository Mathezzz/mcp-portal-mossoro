"""Configurações centralizadas do MCP Portal da Transparência de Mossoró/RN."""

from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

TZ_SAO_PAULO = ZoneInfo("America/Sao_Paulo")

EPUBLICA_BASE_URL = (
    "https://transparencia.e-publica.net:443/epublica-portal/rest/mossoro/api/v1"
)
SAPL_URL = (
    "https://sistema.mossoro.rn.leg.br/relatorios_administrativos/protocolo/protocolo_index_html"
)
SAPL_SESSOES_URL = (
    "https://sistema.mossoro.rn.leg.br/consultas/sessao_plenaria/sessao_plenaria_index_html"
)
SAPL_SESSAO_DETALHE_URL = (
    "https://sistema.mossoro.rn.leg.br/consultas/sessao_plenaria/sessao_plenaria_mostrar_proc"
)
OBRAS_URL = "https://prefeiturademossoro.com.br/transparencia/obras"
EMENDAS_URL = "https://prefeiturademossoro.com.br/transparencia/receitas/emendas"

LIMITE_MAX_LISTAGEM = 200
LIMITE_MAX_RECEITAS = 500

MENSAGEM_SEM_REGISTROS = (
    "Não foram encontrados dados para este tópico no período solicitado no Portal da "
    "Transparência da Prefeitura de Mossoró. Informe ao usuário que não há dados "
    "disponíveis e que a divulgação dos dados é responsabilidade da prefeitura."
)

MENSAGEM_SEM_MATERIAS_SAPL = (
    "Não foram encontradas matérias no período solicitado no SAPL da Câmara Municipal de Mossoró."
)


class Settings(BaseSettings):
    """Configurações carregadas de variáveis de ambiente e arquivo .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mcp_transport: str = "stdio"
    host: str = "0.0.0.0"
    port: int = 8080

    request_timeout_seconds: float = 60.0
    cache_ttl_seconds: int = 300
    cache_max_size: int = 128
    rate_limit_per_minute: int = 60

    log_format: str = "auto"
    log_level: str = "INFO"
    log_dir: str = "logs"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retorna instância singleton das configurações."""
    return Settings()
