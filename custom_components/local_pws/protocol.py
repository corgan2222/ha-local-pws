"""Convert station uploads to metric values. No Home Assistant imports."""

from collections.abc import Callable, Mapping

WUNDERGROUND = "wunderground"
WEATHERCLOUD = "weathercloud"

type _Table = dict[str, tuple[str, Callable[[float], float]]]


def _same(value: float) -> float:
    return value


def _tenth(value: float) -> float:
    return value / 10


def _f_to_c(value: float) -> float:
    return (value - 32) / 1.8


def _mph_to_kmh(value: float) -> float:
    return value * 1.609344


def _inch_to_mm(value: float) -> float:
    return value * 25.4


# Field sent by the station -> (our key, conversion)
_WUNDERGROUND: _Table = {
    "tempf": ("temperature", _f_to_c),
    "dewptf": ("dew_point", _f_to_c),
    "humidity": ("humidity", _same),
    "baromin": ("pressure", lambda v: v * 33.8639),
    "winddir": ("wind_direction", _same),
    "windspeedmph": ("wind_speed", _mph_to_kmh),
    "windgustmph": ("wind_gust", _mph_to_kmh),
    "rainin": ("rain_rate", _inch_to_mm),
    "dailyrainin": ("rain_today", _inch_to_mm),
    "UV": ("uv_index", _same),
    "solarRadiation": ("solar_irradiance", _same),
    "solarradiation": ("solar_irradiance", _same),
    "indoortempf": ("indoor_temperature", _f_to_c),
    "indoorhumidity": ("indoor_humidity", _same),
}
# Weathercloud sends tenths (temp/53 = 5.3 °C), wind in tenths of m/s
_WEATHERCLOUD: _Table = {
    "temp": ("temperature", _tenth),
    "dew": ("dew_point", _tenth),
    "heat": ("heat_index", _tenth),
    "hum": ("humidity", _same),
    "bar": ("pressure", _tenth),
    "wdir": ("wind_direction", _same),
    "wspd": ("wind_speed", lambda v: v * 0.36),
    "wspdhi": ("wind_gust", lambda v: v * 0.36),
    "rainrate": ("rain_rate", _tenth),
    "rain": ("rain_today", _tenth),
    "uvi": ("uv_index", _tenth),
    "solarrad": ("solar_irradiance", _tenth),
    "tempin": ("indoor_temperature", _tenth),
    "humin": ("indoor_humidity", _same),
}
# Anything outside these limits is a sensor fault or a "no reading" value such
# as -9999. Our key -> (lowest, highest) plausible value
_LIMITS = {
    "temperature": (-100, 100),
    "dew_point": (-100, 100),
    "heat_index": (-100, 100),
    "indoor_temperature": (-100, 100),
    "humidity": (0, 100),
    "indoor_humidity": (0, 100),
    "pressure": (500, 1100),
    "wind_direction": (0, 360),
    "wind_speed": (0, 500),
    "wind_gust": (0, 500),
    "rain_rate": (0, 2000),
    "rain_today": (0, 2000),
    "uv_index": (0, 30),
    "solar_irradiance": (0, 2000),
}
_TABLES = {WUNDERGROUND: _WUNDERGROUND, WEATHERCLOUD: _WEATHERCLOUD}


def convert(service: str, raw: Mapping[str, str]) -> dict[str, float]:
    """Return the known, plausible values of an upload in metric units."""
    values: dict[str, float] = {}
    for field, (key, func) in _TABLES[service].items():
        try:
            value = round(func(float(raw[field])), 2)
        except KeyError, ValueError:
            continue
        lowest, highest = _LIMITS[key]
        # Also false for NaN and infinity
        if lowest <= value <= highest:
            values[key] = value
    return values


def split_path(path: str) -> dict[str, str]:
    """Turn the Weathercloud path "wid/abc/key/def/temp/53" into a dict."""
    parts = path.strip("/").split("/")
    return dict(zip(parts[::2], parts[1::2], strict=False))
