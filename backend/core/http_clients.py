import httpx
from core.config import settings
from core.logger import logger

_hr_client: httpx.AsyncClient | None = None
_idm_client: httpx.AsyncClient | None = None


def _tls_verify() -> bool | str:
    """Вернуть путь к CA или True для проверки TLS."""
    if settings.CERT_PATH:
        return settings.CERT_PATH
    return True


def init_hr_client() -> None:
    """Создать переиспользуемый HTTP-клиент для HR API."""
    global _hr_client
    if _hr_client is not None:
        return
    # verify=False: внутренний HR API без доверенного CA; осознанное отключение проверки TLS.
    _hr_client = httpx.AsyncClient(
        verify=False,
        timeout=10.0,
        limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
    )


def get_hr_client() -> httpx.AsyncClient:
    """Вернуть уже созданный HR-клиент."""
    if _hr_client is None:
        raise RuntimeError("HR HTTP-клиент не инициализирован. Вызовите init_hr_client() при старте.")
    return _hr_client


def init_idm_client() -> None:
    """Создать переиспользуемый HTTP-клиент для IDM (роли приложения)."""
    global _idm_client
    if _idm_client is not None:
        return
    _idm_client = httpx.AsyncClient(
        verify=_tls_verify(),
        timeout=10.0,
        limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
    )


def get_idm_client() -> httpx.AsyncClient:
    """Вернуть уже созданный клиент IDM."""
    if _idm_client is None:
        raise RuntimeError("IDM HTTP-клиент не инициализирован. Вызовите init_idm_client() при старте.")
    return _idm_client


def init_all_clients() -> None:
    """Инициализировать все внешние HTTP-клиенты."""
    init_hr_client()
    init_idm_client()


async def close_all_clients() -> None:
    """Закрыть все HTTP-клиенты (при завершении приложения)."""
    global _hr_client, _idm_client

    if _hr_client is not None:
        await _hr_client.aclose()
        _hr_client = None
        logger.info("HR клиент закрыт")

    if _idm_client is not None:
        await _idm_client.aclose()
        _idm_client = None
        logger.info("IDM клиент закрыт")
