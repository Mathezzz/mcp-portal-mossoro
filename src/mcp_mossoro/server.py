"""Servidor FastMCP do Portal da Transparência de Mossoró/RN (stdio e Streamable HTTP)."""

import argparse
import time
from collections import defaultdict
from threading import Lock

import uvicorn
from fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from mcp_mossoro.config import get_settings
from mcp_mossoro.logging_config import get_logger, setup_logging
from mcp_mossoro.prompts import register_all_prompts
from mcp_mossoro.resources import register_all_resources
from mcp_mossoro.tools import register_all_tools

logger = get_logger("mcp_mossoro.server")


class IpRateLimitMiddleware(BaseHTTPMiddleware):
    """Token-bucket simples por IP para proteger o endpoint MCP público."""

    def __init__(self, app, max_per_minute: int) -> None:
        super().__init__(app)
        self.max_per_minute = max(1, max_per_minute)
        self._buckets: dict[str, tuple[float, float]] = defaultdict(
            lambda: (float(self.max_per_minute), time.monotonic())
        )
        self._lock = Lock()

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/ok", "/health"}:
            return await call_next(request)

        ip = self._client_ip(request)
        now = time.monotonic()
        with self._lock:
            tokens, last = self._buckets[ip]
            elapsed = now - last
            tokens = min(float(self.max_per_minute), tokens + elapsed * (self.max_per_minute / 60.0))
            if tokens < 1.0:
                logger.warning("Rate limit excedido", extra={"client_ip": ip, "path": request.url.path})
                return JSONResponse(
                    {
                        "error": "rate_limit_exceeded",
                        "message": (
                            f"Limite de {self.max_per_minute} requisições/minuto excedido. "
                            "Aguarde alguns segundos antes de tentar novamente."
                        ),
                    },
                    status_code=429,
                )
            self._buckets[ip] = (tokens - 1.0, now)

        return await call_next(request)


def create_mcp_server() -> FastMCP:
    """Instancia e registra tools, resources e prompts no FastMCP."""
    mcp = FastMCP(
        name="Portal da Transparência de Mossoró/RN",
        instructions=(
            "Servidor MCP para consulta rápida e agregada de receitas, despesas, orçamento, "
            "licitações, contratos, obras públicas e matérias dos vereadores (SAPL) de Mossoró/RN. "
            "Responda sempre em português brasileiro (pt-BR) e respeite a política LGPD (/pessoal indisponível)."
        ),
    )
    register_all_tools(mcp)
    register_all_resources(mcp)
    register_all_prompts(mcp)
    return mcp


def create_http_app():
    """Cria aplicação ASGI stateless para Cloud Run/Uvicorn com /ok e rate limit."""
    setup_logging()
    settings = get_settings()
    mcp = create_mcp_server()
    app = mcp.http_app(stateless_http=True)

    async def healthcheck(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "service": "mcp-portal-mossoro"})

    app.routes.insert(0, Route("/ok", healthcheck, methods=["GET"]))
    app.add_middleware(IpRateLimitMiddleware, max_per_minute=settings.rate_limit_per_minute)
    return app


app = create_http_app()


def main() -> None:
    """Ponto de entrada CLI para execução em modo stdio ou http."""
    setup_logging()
    settings = get_settings()

    parser = argparse.ArgumentParser(description="MCP Server Portal da Transparência de Mossoró/RN")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default=settings.mcp_transport,
        help="Transporte MCP ('stdio' para uso local ou 'http' para servidor web/Cloud Run).",
    )
    parser.add_argument("--host", default=settings.host, help="Host HTTP (padrão: 0.0.0.0).")
    parser.add_argument("--port", type=int, default=settings.port, help="Porta HTTP (padrão: 8080).")
    args = parser.parse_args()

    if args.transport == "http":
        logger.info("Iniciando servidor MCP HTTP", extra={"host": args.host, "port": args.port})
        uvicorn.run(create_http_app(), host=args.host, port=args.port, log_level=settings.log_level.lower())
    else:
        logger.info("Iniciando servidor MCP stdio")
        mcp = create_mcp_server()
        mcp.run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
