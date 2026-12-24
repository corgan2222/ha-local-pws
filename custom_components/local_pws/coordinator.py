"""Holds the latest readings of the station."""

from datetime import datetime
import logging
from time import monotonic

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, STALE_AFTER
from .protocol import WEATHERCLOUD, WUNDERGROUND

_LOGGER = logging.getLogger(__name__)

type LocalPwsConfigEntry = ConfigEntry[StationCoordinator]


class StationCoordinator(DataUpdateCoordinator[dict[str, float]]):
    """The station pushes its data, a timer detects when it falls silent."""

    config_entry: LocalPwsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: LocalPwsConfigEntry) -> None:
        """Start without data, so entities are unavailable until the first upload."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN)
        self.data = {}
        self.last_update_success = False
        self._received: dict[str, tuple[float, dict[str, float]]] = {}
        self._silence_logged = False
        self._cancel_timer: CALLBACK_TYPE | None = None

    async def _async_update_data(self) -> dict[str, float]:
        """Answer a manual refresh. The station cannot be asked for data."""
        if not self.last_update_success:
            raise UpdateFailed("The station has not sent any data")
        return self.data

    @callback
    def async_start_timer(self) -> None:
        """Wait for the next upload.

        The coordinator's own timer is not used, because it stops when the user
        turns off polling for the config entry.
        """
        self.async_stop_timer()
        self._cancel_timer = async_call_later(
            self.hass,
            STALE_AFTER,
            HassJob(self._async_silent, cancel_on_shutdown=True),
        )

    @callback
    def async_stop_timer(self) -> None:
        """Stop waiting."""
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def _async_silent(self, _now: datetime) -> None:
        """Mark the entities as unavailable."""
        self._cancel_timer = None
        _LOGGER.info("The weather station has sent no data for %s", STALE_AFTER)
        self._silence_logged = True
        self.last_update_success = False
        self.async_update_listeners()

    @callback
    def async_receive(self, service: str, values: dict[str, float]) -> None:
        """Merge an upload. Wunderground wins, Weathercloud fills the gaps."""
        now = monotonic()
        self._received[service] = (now, values)
        merged: dict[str, float] = {}
        for name in (WEATHERCLOUD, WUNDERGROUND):
            received, data = self._received.get(name, (0.0, {}))
            if now - received < STALE_AFTER.total_seconds():
                merged |= data
        if self._silence_logged:
            _LOGGER.info("The weather station is sending data again")
            self._silence_logged = False
        self.async_start_timer()
        self.async_set_updated_data(merged)
