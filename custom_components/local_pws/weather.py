"""Weather entity: measured values plus the forecast of another weather entity."""

from homeassistant.components.weather import (
    ATTR_CONDITION_HAIL,
    ATTR_CONDITION_LIGHTNING,
    ATTR_CONDITION_LIGHTNING_RAINY,
    ATTR_CONDITION_POURING,
    ATTR_CONDITION_RAINY,
    ATTR_CONDITION_SNOWY,
    ATTR_CONDITION_SNOWY_RAINY,
    SERVICE_GET_FORECASTS,
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.components.weather import (
    DOMAIN as WEATHER_DOMAIN,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import (
    async_track_entity_registry_updated_event,
    async_track_state_change_event,
)
from homeassistant.util.unit_conversion import (
    DistanceConverter,
    PressureConverter,
    SpeedConverter,
    TemperatureConverter,
)

from .const import CONF_FORECAST_ENTITY
from .coordinator import LocalPwsConfigEntry, StationCoordinator
from .entity import StationEntity

PARALLEL_UPDATES = 0

_WET = {
    ATTR_CONDITION_HAIL,
    ATTR_CONDITION_LIGHTNING_RAINY,
    ATTR_CONDITION_POURING,
    ATTR_CONDITION_RAINY,
    ATTR_CONDITION_SNOWY,
    ATTR_CONDITION_SNOWY_RAINY,
}
_FORECASTS = (
    WeatherEntityFeature.FORECAST_DAILY
    | WeatherEntityFeature.FORECAST_HOURLY
    | WeatherEntityFeature.FORECAST_TWICE_DAILY
)
# Forecast field -> (converter, unit attribute of the source, our native unit)
_CONVERT = {
    **dict.fromkeys(
        ("temperature", "templow", "apparent_temperature", "dew_point"),
        (TemperatureConverter, "temperature_unit", UnitOfTemperature.CELSIUS),
    ),
    **dict.fromkeys(
        ("wind_speed", "wind_gust_speed"),
        (SpeedConverter, "wind_speed_unit", UnitOfSpeed.KILOMETERS_PER_HOUR),
    ),
    "pressure": (PressureConverter, "pressure_unit", UnitOfPressure.HPA),
    "precipitation": (
        DistanceConverter,
        "precipitation_unit",
        UnitOfPrecipitationDepth.MILLIMETERS,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LocalPwsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the weather entity."""
    async_add_entities([StationWeather(entry.runtime_data)])


class StationWeather(StationEntity, WeatherEntity):
    """The station as a weather entity."""

    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS

    def __init__(self, coordinator: StationCoordinator) -> None:
        """Create the entity."""
        super().__init__(coordinator, "weather")
        self._source_id: str | None = coordinator.config_entry.options.get(
            CONF_FORECAST_ENTITY
        )

    async def async_added_to_hass(self) -> None:
        """Follow the forecast source."""
        await super().async_added_to_hass()
        if self._source_id:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, self._source_id, self._source_changed
                )
            )
            self.async_on_remove(
                async_track_entity_registry_updated_event(
                    self.hass, self._source_id, self._source_registry_changed
                )
            )

    @callback
    def _source_registry_changed(
        self, event: Event[er.EventEntityRegistryUpdatedData]
    ) -> None:
        """Keep the forecast when the user renames the source."""
        if event.data["action"] != "update" or "entity_id" not in event.data["changes"]:
            return
        entry = self.coordinator.config_entry
        self.hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, CONF_FORECAST_ENTITY: event.data["entity_id"]},
        )
        self.hass.config_entries.async_schedule_reload(entry.entry_id)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Also refresh open forecast views, not every new forecast changes a state."""
        super()._handle_coordinator_update()
        self.coordinator.config_entry.async_create_task(
            self.hass, self.async_update_listeners(None)
        )

    async def _source_changed(self, event: Event[EventStateChangedData]) -> None:
        self.async_write_ha_state()
        await self.async_update_listeners(None)

    @property
    def _source(self) -> State | None:
        if not self._source_id:
            return None
        state = self.hass.states.get(self._source_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return None
        return state

    @property
    def supported_features(self) -> WeatherEntityFeature:
        """Offer the forecasts that the source offers."""
        if (source := self._source) is None:
            return WeatherEntityFeature(0)
        return (
            WeatherEntityFeature(source.attributes.get(ATTR_SUPPORTED_FEATURES, 0))
            & _FORECASTS
        )

    @property
    def condition(self) -> str | None:
        """Use the condition of the source, unless the station measures rain."""
        source = self._source
        condition = source.state if source and source.state != STATE_UNKNOWN else None
        if self.coordinator.data.get("rain_rate", 0) > 0 and condition not in _WET:
            if condition == ATTR_CONDITION_LIGHTNING:
                return ATTR_CONDITION_LIGHTNING_RAINY
            return ATTR_CONDITION_RAINY
        return condition

    @property
    def native_temperature(self) -> float | None:
        """Return the temperature."""
        return self.coordinator.data.get("temperature")

    @property
    def native_dew_point(self) -> float | None:
        """Return the dew point."""
        return self.coordinator.data.get("dew_point")

    @property
    def humidity(self) -> float | None:
        """Return the humidity."""
        return self.coordinator.data.get("humidity")

    @property
    def native_pressure(self) -> float | None:
        """Return the pressure."""
        return self.coordinator.data.get("pressure")

    @property
    def native_wind_speed(self) -> float | None:
        """Return the wind speed."""
        return self.coordinator.data.get("wind_speed")

    @property
    def native_wind_gust_speed(self) -> float | None:
        """Return the wind gust speed."""
        return self.coordinator.data.get("wind_gust")

    @property
    def wind_bearing(self) -> float | None:
        """Return the wind direction."""
        return self.coordinator.data.get("wind_direction")

    @property
    def uv_index(self) -> float | None:
        """Return the UV index."""
        return self.coordinator.data.get("uv_index")

    async def async_forecast_daily(self) -> list[Forecast] | None:
        """Return the daily forecast of the source."""
        return await self._forecast("daily")

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        """Return the hourly forecast of the source."""
        return await self._forecast("hourly")

    async def async_forecast_twice_daily(self) -> list[Forecast] | None:
        """Return the twice daily forecast of the source."""
        return await self._forecast("twice_daily")

    async def _forecast(self, kind: str) -> list[Forecast] | None:
        """Read the source's forecast and convert it back to our native units."""
        if (source := self._source) is None:
            return None
        try:
            response = await self.hass.services.async_call(
                WEATHER_DOMAIN,
                SERVICE_GET_FORECASTS,
                {ATTR_ENTITY_ID: self._source_id, "type": kind},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError:
            return None
        items = (response or {}).get(self._source_id, {}).get("forecast") or []
        return [_to_native(item, source) for item in items]


def _to_native(item: dict, source: State) -> Forecast:
    result = {}
    for key, value in item.items():
        if key not in _CONVERT:
            result[key] = value
            continue
        converter, unit_attribute, unit = _CONVERT[key]
        if value is not None:
            value = converter.convert(
                value, source.attributes.get(unit_attribute, unit), unit
            )
        result[f"native_{key}"] = value
    return result
