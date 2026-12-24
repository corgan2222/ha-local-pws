"""Setup through the user interface."""

import asyncio
import errno
from typing import Any

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import probatio

from .const import (
    CONF_FORECAST_ENTITY,
    CONF_WC_ID,
    CONF_WC_KEY,
    CONF_WU_ID,
    CONF_WU_KEY,
    DEFAULT_PORT,
    DOMAIN,
)
from .coordinator import LocalPwsConfigEntry

_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_CREDENTIALS = ((CONF_WU_ID, CONF_WU_KEY), (CONF_WC_ID, CONF_WC_KEY))


def _forecast_selector(exclude: list[str]) -> EntitySelector:
    return EntitySelector(
        EntitySelectorConfig(domain="weather", exclude_entities=exclude)
    )


async def _port_error(port: int) -> str | None:
    """Return why the port cannot be opened, or None."""
    try:
        server = await asyncio.get_running_loop().create_server(
            asyncio.Protocol, "0.0.0.0", port
        )
    except OSError as err:
        denied = err.errno in (errno.EACCES, errno.EPERM)
        return "port_denied" if denied else "port_in_use"
    server.close()
    await server.wait_closed()
    return None


class LocalPwsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the credentials that are entered in the station."""

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: LocalPwsConfigEntry,
    ) -> LocalPwsOptionsFlow:
        """Offer the forecast source as an option."""
        return LocalPwsOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up the station."""
        return await self._form("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the settings."""
        return await self._form("reconfigure", user_input)

    async def _form(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        entry = (
            self._get_reconfigure_entry() if self.source == SOURCE_RECONFIGURE else None
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            # Drop empty fields and stray spaces from copy and paste.
            data = {
                key: value.strip() if isinstance(value, str) else value
                for key, value in user_input.items()
            }
            data = {key: value for key, value in data.items() if value != ""}
            if entry:
                # The form never shows a stored key. Empty means unchanged.
                for id_field, key_field in _CREDENTIALS:
                    if id_field in data and data[id_field] == entry.data.get(id_field):
                        data.setdefault(key_field, entry.data[key_field])
            errors = await self._validate(data, entry)
            if not errors:
                if entry:
                    return self.async_update_reload_and_abort(entry, data=data)
                source = data.pop(CONF_FORECAST_ENTITY, None)
                return self.async_create_entry(
                    title="Weather station",
                    data=data,
                    options={CONF_FORECAST_ENTITY: source} if source else {},
                )

        fields: dict[Any, Any] = {
            probatio.Optional(CONF_WU_ID): TextSelector(),
            probatio.Optional(CONF_WU_KEY): _PASSWORD,
            probatio.Optional(CONF_WC_ID): TextSelector(),
            probatio.Optional(CONF_WC_KEY): _PASSWORD,
            probatio.Required(CONF_PORT, default=DEFAULT_PORT): cv.port,
        }
        suggested = user_input or {}
        if entry is None:
            fields[probatio.Optional(CONF_FORECAST_ENTITY)] = _forecast_selector([])
        elif user_input is None:
            keys = {key_field for _, key_field in _CREDENTIALS}
            suggested = {k: v for k, v in entry.data.items() if k not in keys}
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(fields), suggested
            ),
            errors=errors,
        )

    async def _validate(
        self, data: dict[str, Any], entry: LocalPwsConfigEntry | None
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        for id_field, key_field in _CREDENTIALS:
            if (id_field in data) != (key_field in data):
                missing = key_field if id_field in data else id_field
                errors[missing] = "incomplete"
        if not errors and CONF_WU_ID not in data and CONF_WC_ID not in data:
            errors["base"] = "no_service"
        # A running listener of ours already holds the current port.
        ours = (
            entry is not None
            and entry.state is ConfigEntryState.LOADED
            and entry.data[CONF_PORT] == data[CONF_PORT]
        )
        if not ours and (error := await _port_error(data[CONF_PORT])):
            errors[CONF_PORT] = error
        return errors


class LocalPwsOptionsFlow(OptionsFlowWithReload):
    """Choose where the forecast comes from."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the only page."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        own_entities = [
            item.entity_id
            for item in er.async_entries_for_config_entry(
                er.async_get(self.hass), self.config_entry.entry_id
            )
        ]
        schema = probatio.Schema(
            {probatio.Optional(CONF_FORECAST_ENTITY): _forecast_selector(own_entities)}
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, self.config_entry.options
            ),
        )
