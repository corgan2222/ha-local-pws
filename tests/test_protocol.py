"""Conversion of real uploads (credentials replaced)."""

import pytest

from custom_components.local_pws.protocol import (
    WEATHERCLOUD,
    WUNDERGROUND,
    convert,
    split_path,
)


def test_wunderground() -> None:
    raw = {
        "baromin": "29.92", "tempf": "41.5", "humidity": "80", "dewptf": "35.7",
        "rainin": "0.1", "dailyrainin": "1", "winddir": "141", "windspeedmph": "10",
        "windgustmph": "0.4", "UV": "3", "solarRadiation": "12.5",
    }  # fmt: skip
    assert convert(WUNDERGROUND, raw) == {
        "pressure": 1013.21, "temperature": 5.28, "humidity": 80, "dew_point": 2.06,
        "rain_rate": 2.54, "rain_today": 25.4, "wind_direction": 141,
        "wind_speed": 16.09, "wind_gust": 0.64, "uv_index": 3, "solar_irradiance": 12.5,
    }  # fmt: skip


def test_weathercloud() -> None:
    raw = split_path(
        "wid/demo/key/demo/bar/10130/temp/-53/hum/80/wdir/141/wspd/10/dew/21/heat/53"
        "/rainrate/5/rain/12/uvi/30/solarrad/11"
    )
    assert raw["wid"] == "demo"
    assert convert(WEATHERCLOUD, raw) == {
        "pressure": 1013, "temperature": -5.3, "humidity": 80, "wind_direction": 141,
        "wind_speed": 3.6, "dew_point": 2.1, "heat_index": 5.3, "rain_rate": 0.5,
        "rain_today": 1.2, "uv_index": 3, "solar_irradiance": 1.1,
    }  # fmt: skip


@pytest.mark.parametrize("value", ["-9999", "nan", "inf", "", "x"])
def test_unusable_values_are_dropped(value: str) -> None:
    assert convert(WUNDERGROUND, {"tempf": value}) == {}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("tempf", "-998"),
        ("humidity", "101"),
        ("humidity", "-1"),
        ("winddir", "361"),
        ("baromin", "0"),
        ("rainin", "-1"),
        ("dailyrainin", "-5"),
        ("UV", "-3"),
        ("windspeedmph", "9999"),
    ],
)
def test_implausible_values_are_dropped(field: str, value: str) -> None:
    assert convert(WUNDERGROUND, {field: value, "dewptf": "50"}) == {"dew_point": 10}
