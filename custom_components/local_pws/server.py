"""HTTP listener that stands in for the weather services."""

from collections.abc import Mapping
import hmac
from ipaddress import ip_address
import logging

from aiohttp import HttpVersion11, web
from aiohttp.http_exceptions import HttpProcessingError
from homeassistant.const import CONF_PORT

from .const import CONF_WC_ID, CONF_WC_KEY, CONF_WU_ID, CONF_WU_KEY
from .coordinator import StationCoordinator
from .protocol import WEATHERCLOUD, WUNDERGROUND, convert, split_path

_LOGGER = logging.getLogger(__name__)
_HTTP_LOGGER = logging.getLogger(f"{__name__}.http")


def _drop_request(record: logging.LogRecord) -> bool:
    """Keep the station key out of the log.

    aiohttp logs the complete request line of a request that it cannot parse.
    """
    if record.exc_info and isinstance(record.exc_info[1], HttpProcessingError):
        record.exc_info = None
    return True


_HTTP_LOGGER.addFilter(_drop_request)


def _same_secret(expected: str, received: str) -> bool:
    return hmac.compare_digest(expected.encode(), received.encode(errors="replace"))


class StationServer:
    """Accept uploads from the local network with the configured ID and key."""

    def __init__(self, coordinator: StationCoordinator) -> None:
        """Prepare the routes."""
        self._coordinator = coordinator
        self._config = coordinator.config_entry.data
        self._warned: set[tuple[str, str]] = set()
        app = web.Application()
        app.router.add_get(
            "/weatherstation/updateweatherstation.php",
            self._wunderground,
            allow_head=False,
        )
        app.router.add_get("/v01/set/{values:.+}", self._weathercloud, allow_head=False)
        # No access log: the URLs contain the station keys.
        self._runner = web.AppRunner(
            app, access_log=None, logger=_HTTP_LOGGER, shutdown_timeout=1
        )

    async def start(self) -> None:
        """Open the port. Raises OSError if that is not possible."""
        await self._runner.setup()
        try:
            await web.TCPSite(self._runner, "0.0.0.0", self._config[CONF_PORT]).start()
        except OSError:
            await self._runner.cleanup()
            raise

    async def stop(self) -> None:
        """Close the port."""
        await self._runner.cleanup()

    async def _wunderground(self, request: web.Request) -> web.Response:
        raw = request.query
        self._check(
            request,
            WUNDERGROUND,
            (CONF_WU_ID, raw.get("ID", "")),
            (CONF_WU_KEY, raw.get("PASSWORD", "")),
        )
        self._receive(WUNDERGROUND, raw)
        return web.Response(text="success\n")

    async def _weathercloud(self, request: web.Request) -> web.Response:
        raw = split_path(request.match_info["values"])
        self._check(
            request,
            WEATHERCLOUD,
            (CONF_WC_ID, raw.get("wid", "")),
            (CONF_WC_KEY, raw.get("key", "")),
        )
        self._receive(WEATHERCLOUD, raw)
        response = web.Response(text="200", content_type="text/html")
        # Tested with a BL602 based station: it repeats the upload three times
        # unless the answer is chunked like that of the real service.
        if request.version >= HttpVersion11:
            response.enable_chunked_encoding()
        return response

    def _check(
        self, request: web.Request, service: str, *pairs: tuple[str, str]
    ) -> None:
        """Reject public addresses, unused services and wrong credentials."""
        if not request.remote or not ip_address(request.remote).is_private:
            self._warn_once(request, service, "the sender is not in the local network")
            raise web.HTTPForbidden
        if all(
            bool(self._config.get(name)) and _same_secret(self._config[name], value)
            for name, value in pairs
        ):
            return
        self._warn_once(request, service, "ID or key do not match the configuration")
        raise web.HTTPUnauthorized

    def _warn_once(self, request: web.Request, service: str, reason: str) -> None:
        if (service, reason) not in self._warned:
            self._warned.add((service, reason))
            _LOGGER.warning(
                "Rejected %s upload from %s: %s (reported once until the next reload)",
                service,
                request.remote,
                reason,
            )

    def _receive(self, service: str, raw: Mapping[str, str]) -> None:
        self._coordinator.async_receive(service, convert(service, raw))
