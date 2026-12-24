"""Diagnostics without IDs and keys."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_WC_ID, CONF_WC_KEY, CONF_WU_ID, CONF_WU_KEY
from .coordinator import LocalPwsConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: LocalPwsConfigEntry
) -> dict[str, Any]:
    """Return the configuration and the latest values."""
    return {
        "config": async_redact_data(
            entry.data, {CONF_WC_ID, CONF_WC_KEY, CONF_WU_ID, CONF_WU_KEY}
        ),
        "options": dict(entry.options),
        "receiving": entry.runtime_data.last_update_success,
        "values": entry.runtime_data.data,
    }
