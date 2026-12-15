"""Cliente HTTP assíncrono com retry, fallback de encoding e cache TTL em memória."""

import asyncio
import json
import time
from typing import Any

import httpx
from cachetools import TTLCache
from fastmcp.exceptions import ToolError

from mcp_mossoro.config import EPUBLICA_BASE_URL, get_settings
from mcp_mossoro.logging_config import get_logger

logger = get_logger("mcp_mossoro.http")

_MAX_RETRIES = 3
_RETRY_STATUS_EPUBLICA = {404, 429, 500, 502, 503, 504}
_RETRY_STATUS_SCRAPER = {429, 500, 502, 503, 504}

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR, pt;q=0.9",
}


def decode_response_text(response: httpx.Response) -> str:
    """Decodifica payload tentando UTF-8 com fallback para ISO-8859-1."""
    raw = response.content
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("iso-8859-1", errors="replace")


def _extract_http_error_message(response: httpx.Response) -> str:
    text = decode_response_text(response)
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list) and parsed:
            parsed = parsed[0]
        if isinstance(parsed, dict) and "mensagem" in parsed:
            return str(parsed["mensagem"])
        return str(parsed)[:300]
    except (json.JSONDecodeError, TypeError):
        return text[:300]


class PortalHttpClient:
    """Cliente HTTP compartilhado com pool de conexões e cache TTL."""

    def __init__(self) -> None:
        settings = get_settings()
        self._timeout = settings.request_timeout_seconds
        self._cache: TTLCache[tuple[Any, ...], Any] = TTLCache(
            maxsize=settings.cache_max_size,
            ttl=settings.cache_ttl_seconds,
        )
        self._cache_lock = asyncio.Lock()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self._timeout),
                follow_redirects=True,
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            )
        return self._client

    async def close(self) -> None:
        """Fecha o cliente HTTP subjacente."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()

    def clear_cache(self) -> None:
        """Limpa o cache em memória."""
        self._cache.clear()

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        retry_statuses: set[int],
    ) -> httpx.Response:
        client = await self._get_client()
        last_exc: Exception | None = None
        last_response: httpx.Response | None = None

        for attempt in range(_MAX_RETRIES):
            try:
                response = await client.request(
                    method,
                    url,
                    params=params,
                    data=data,
                    headers=headers,
                )
                if response.status_code in retry_statuses and attempt < _MAX_RETRIES - 1:
                    wait_s = 0.5 * (attempt + 1)
                    logger.warning(
                        "Resposta HTTP transitória, tentando novamente",
                        extra={
                            "url": url,
                            "status_code": response.status_code,
                            "attempt": attempt + 1,
                            "wait_s": wait_s,
                        },
                    )
                    await asyncio.sleep(wait_s)
                    continue
                last_response = response
                break
            except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exc = exc
                if attempt < _MAX_RETRIES - 1:
                    wait_s = 0.5 * (attempt + 1)
                    logger.warning(
                        "Erro de rede/timeout, tentando novamente",
                        extra={"url": url, "error": str(exc), "attempt": attempt + 1},
                    )
                    await asyncio.sleep(wait_s)
                    continue
                raise ToolError(
                    f"Falha de comunicação com o portal ({type(exc).__name__}): {exc}. "
                    "O portal pode estar temporariamente indisponível; tente novamente em instantes."
                ) from exc

        assert last_response is not None
        if last_response.status_code >= 400:
            detail = _extract_http_error_message(last_response)
            raise ToolError(
                f"Erro HTTP {last_response.status_code} ao consultar {url}: {detail}"
            )
        return last_response

    async def fetch_epublica(
        self,
        endpoint: str,
        params: dict[str, Any],
    ) -> tuple[dict[str, Any], str, bool]:
        """Consulta endpoint JSON da API e-Publica com cache TTL."""
        clean_params = {k: v for k, v in params.items() if v is not None}
        cache_key = ("GET", endpoint, tuple(sorted(clean_params.items())))

        async with self._cache_lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            payload, final_url = cached
            return payload, final_url, True

        url = f"{EPUBLICA_BASE_URL}/{endpoint.lstrip('/')}"
        t0 = time.perf_counter()
        response = await self._request_with_retry(
            "GET",
            url,
            params=clean_params,
            headers={"Accept-Language": "pt-BR, pt;q=0.9"},
            retry_statuses=_RETRY_STATUS_EPUBLICA,
        )
        text = decode_response_text(response)
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ToolError(
                f"A API e-Publica retornou um payload inválido (não-JSON) para '{endpoint}'."
            ) from exc

        final_url = str(response.url)
        async with self._cache_lock:
            self._cache[cache_key] = (payload, final_url)

        logger.info(
            "Consulta e-Publica concluída",
            extra={
                "endpoint": endpoint,
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "cache_hit": False,
            },
        )
        return payload, final_url, False

    async def fetch_html(
        self,
        method: str,
        url: str,
        *,
        referer: str,
        data: dict[str, Any] | None = None,
    ) -> tuple[str, str, bool]:
        """Busca HTML (SAPL ou Obras) com headers de navegador e cache TTL."""
        cache_key = (
            method.upper(),
            url,
            tuple(sorted((data or {}).items())),
        )
        async with self._cache_lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            html_text, final_url = cached
            return html_text, final_url, True

        headers = {**_BROWSER_HEADERS, "Referer": referer}
        response = await self._request_with_retry(
            method.upper(),
            url,
            data=data,
            headers=headers,
            retry_statuses=_RETRY_STATUS_SCRAPER,
        )
        html_text = decode_response_text(response)
        final_url = str(response.url)
        async with self._cache_lock:
            self._cache[cache_key] = (html_text, final_url)
        return html_text, final_url, False


_http_client: PortalHttpClient | None = None


def get_http_client() -> PortalHttpClient:
    """Retorna singleton do cliente HTTP."""
    global _http_client
    if _http_client is None:
        _http_client = PortalHttpClient()
    return _http_client
