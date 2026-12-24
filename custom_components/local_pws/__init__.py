"""Receive a personal weather station locally instead of through the cloud."""

from homeassistant.const import CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN
from .coordinator import LocalPwsConfigEntry, StationCoordinator
from .server import StationServer

PLATFORMS = [Platform.SENSOR, Platform.WEATHER]


async def async_setup_entry(hass: HomeAssistant, entry: LocalPwsConfigEntry) -> bool:
    """Open the port and set up the entities."""
    coordinator = StationCoordinator(hass, entry)
    entry.runtime_data = coordinator
    server = StationServer(coordinator)
    try:
        await server.start()
    except OSError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="port_unavailable",
            translation_placeholders={
                "port": str(entry.data[CONF_PORT]),
                "error": str(err),
            },
        ) from err
    entry.async_on_unload(server.stop)
    coordinator.async_start_timer()
    entry.async_on_unload(coordinator.async_stop_timer)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LocalPwsConfigEntry) -> bool:
    """Unload the entities. The port is closed by async_on_unload."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
