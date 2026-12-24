"""Sensors for every value the station sends."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UV_INDEX,
    UnitOfIrradiance,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfVolumetricFlux,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LocalPwsConfigEntry, StationCoordinator
from .entity import StationEntity

PARALLEL_UPDATES = 0


def _temperature(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
    )


def _humidity(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
    )


def _wind(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        suggested_display_precision=1,
    )


SENSORS = (
    _temperature("temperature"),
    _temperature("dew_point"),
    _temperature("heat_index"),
    _temperature("indoor_temperature"),
    _humidity("humidity"),
    _humidity("indoor_humidity"),
    _wind("wind_speed"),
    _wind("wind_gust"),
    SensorEntityDescription(
        key="wind_direction",
        translation_key="wind_direction",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        native_unit_of_measurement=DEGREE,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="pressure",
        translation_key="pressure",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPressure.HPA,
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="rain_rate",
        translation_key="rain_rate",
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="rain_today",
        translation_key="rain_today",
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="uv_index",
        translation_key="uv_index",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UV_INDEX,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="solar_irradiance",
        translation_key="solar_irradiance",
        device_class=SensorDeviceClass.IRRADIANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfIrradiance.WATTS_PER_SQUARE_METER,
        suggested_display_precision=0,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LocalPwsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a sensor once the station has sent its value for the first time."""
    coordinator = entry.runtime_data
    added: set[str] = set()

    @callback
    def add(keys: set[str]) -> None:
        new = [d for d in SENSORS if d.key in keys and d.key not in added]
        added.update(d.key for d in new)
        if new:
            async_add_entities(StationSensor(coordinator, d) for d in new)

    # Sensors known from an earlier run exist right after a restart.
    add(
        {
            item.unique_id.removeprefix(f"{entry.entry_id}_")
            for item in er.async_entries_for_config_entry(
                er.async_get(hass), entry.entry_id
            )
        }
    )
    entry.async_on_unload(
        coordinator.async_add_listener(lambda: add(set(coordinator.data)))
    )
    # The port is already open, so an upload may have arrived in the meantime.
    add(set(coordinator.data))


class StationSensor(StationEntity, SensorEntity):
    """One value of the station."""

    def __init__(
        self, coordinator: StationCoordinator, description: SensorEntityDescription
    ) -> None:
        """Create the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        """Return False if the station is silent or stopped sending this value."""
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> float | None:
        """Return the latest reading."""
        return self.coordinator.data.get(self.entity_description.key)
