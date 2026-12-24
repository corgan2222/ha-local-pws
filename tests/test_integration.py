"""The integration inside a real Home Assistant."""

import asyncio
from datetime import timedelta
import logging
import socket
from time import monotonic
from unittest.mock import patch

import aiohttp
from aiohttp import web
from aiohttp.test_utils import make_mocked_request
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.local_pws.const import DOMAIN
from custom_components.local_pws.diagnostics import async_get_config_entry_diagnostics
from custom_components.local_pws.server import StationServer

WU = "/weatherstation/updateweatherstation.php?ID=wu-id&PASSWORD=wu-secret"
WC = "/v01/set/wid/wc-id/key/wc-secret"
WEATHER = "weather.weather_station"
SOURCE = "weather.source"


@pytest.fixture
def port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def config(port: int) -> dict:
    return {
        "wunderground_id": "wu-id",
        "wunderground_key": "wu-secret",
        "weathercloud_id": "wc-id",
        "weathercloud_key": "wc-secret",
        "port": port,
    }


@pytest.fixture
async def entry(hass: HomeAssistant, config: dict):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Weather station",
        data=config,
        options={"forecast_entity": SOURCE},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry
    if entry.state is config_entries.ConfigEntryState.LOADED:
        await hass.config_entries.async_unload(entry.entry_id)


async def send(hass: HomeAssistant, port: int, path: str) -> tuple[int, str]:
    async with (
        aiohttp.ClientSession() as session,
        session.get(f"http://127.0.0.1:{port}{path}") as response,
    ):
        result = response.status, await response.text()
        assert ("Content-Length" not in response.headers) == (
            path.startswith("/v01") and response.status == 200
        )
    await hass.async_block_till_done()
    return result


async def test_upload_creates_entities(hass, entry, port) -> None:
    assert hass.states.get(WEATHER).state == "unavailable"
    assert await send(hass, port, f"{WU}&tempf=41.5&humidity=80") == (200, "success\n")
    assert await send(hass, port, f"{WC}/temp/99/heat/53") == (200, "200")

    # Wunderground wins, Weathercloud adds what is missing
    assert hass.states.get("sensor.weather_station_temperature").state == "5.28"
    assert hass.states.get("sensor.weather_station_heat_index").state == "5.3"
    assert hass.states.get("sensor.weather_station_pressure") is None
    attributes = hass.states.get(WEATHER).attributes
    assert (attributes["temperature"], attributes["humidity"]) == (5.3, 80)


@pytest.mark.parametrize(
    "path",
    [
        WU.replace("wu-secret", "wrong"),
        WU.replace("wu-id", "wrong"),
        WU.replace("wu-secret", "%C3%A4"),
        "/weatherstation/updateweatherstation.php?tempf=1",
        WC.replace("wc-secret", "wrong"),
    ],
)
async def test_wrong_credentials(hass, entry, port, caplog, path) -> None:
    extra = "/temp/53" if path.startswith("/v01") else "&tempf=41.5"
    for _ in range(2):
        assert (await send(hass, port, path + extra))[0] == 401
    assert hass.states.get(WEATHER).state == "unavailable"
    assert caplog.text.count("do not match the configuration") == 1
    assert "secret" not in caplog.text


async def test_unused_service_is_rejected(hass, config, port) -> None:
    del config["weathercloud_id"], config["weathercloud_key"]
    entry = MockConfigEntry(domain=DOMAIN, data=config)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert (await send(hass, port, "/v01/set/temp/53"))[0] == 401
    assert (await send(hass, port, f"{WC}/temp/53"))[0] == 401
    await hass.config_entries.async_unload(entry.entry_id)


async def test_silence_makes_unavailable(hass, entry, port) -> None:
    await send(hass, port, f"{WU}&tempf=41.5")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=29))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.weather_station_temperature").state == "5.28"
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.weather_station_temperature").state == "unavailable"
    assert hass.states.get(WEATHER).state == "unavailable"
    await send(hass, port, f"{WU}&tempf=50")
    assert hass.states.get("sensor.weather_station_temperature").state == "10.0"


async def test_reload_keeps_sensors_and_port(hass, entry, port) -> None:
    await send(hass, port, f"{WU}&tempf=41.5")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.weather_station_temperature").state == "unavailable"
    await send(hass, port, f"{WU}&tempf=50")
    assert hass.states.get("sensor.weather_station_temperature").state == "10.0"
    assert (
        len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 2
    )


async def test_condition_and_forecast(hass, entry, port) -> None:
    calls = []

    async def get_forecasts(call):
        calls.append(call.data["type"])
        return {
            SOURCE: {
                "forecast": [
                    {
                        "datetime": "2026-12-24T12:00:00+00:00", "condition": "snowy",
                        "temperature": 50, "templow": None, "wind_speed": 10,
                        "precipitation": 1, "pressure": 29.92, "humidity": 80,
                    }
                ]
            }
        }  # fmt: skip

    await send(hass, port, f"{WU}&tempf=41.5&rainin=0")
    units = {
        "temperature_unit": "°F", "wind_speed_unit": "mph",
        "precipitation_unit": "in", "pressure_unit": "inHg",
    }  # fmt: skip
    hass.states.async_set(SOURCE, "cloudy", {"supported_features": 1, **units})
    await hass.async_block_till_done()
    state = hass.states.get(WEATHER)
    assert (state.state, state.attributes["supported_features"]) == ("cloudy", 1)

    entity = hass.data["weather"].get_entity(WEATHER)
    hass.services.async_register(
        "weather", "get_forecasts", get_forecasts,
        supports_response=SupportsResponse.ONLY,
    )  # fmt: skip
    (forecast,) = await entity.async_forecast_daily()
    assert calls == ["daily"]
    assert forecast["native_temperature"] == pytest.approx(10)
    assert forecast["native_templow"] is None
    assert forecast["native_wind_speed"] == pytest.approx(16.09, abs=0.01)
    assert forecast["native_precipitation"] == pytest.approx(25.4)
    assert forecast["native_pressure"] == pytest.approx(1013.2, abs=0.1)
    assert (forecast["condition"], forecast["humidity"]) == ("snowy", 80)

    # Measured rain overrides a dry condition, but not snow
    await send(hass, port, f"{WU}&tempf=41.5&rainin=0.1")
    assert hass.states.get(WEATHER).state == "rainy"
    hass.states.async_set(SOURCE, "snowy", {"supported_features": 1})
    await hass.async_block_till_done()
    assert hass.states.get(WEATHER).state == "snowy"
    hass.states.async_set(SOURCE, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(WEATHER).attributes["supported_features"] == 0
    assert await entity.async_forecast_daily() is None


async def test_config_flow(hass, config, port) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    async def submit(data):
        return await hass.config_entries.flow.async_configure(result["flow_id"], data)

    # Every mistake can be corrected in the same dialog
    assert (await submit({"port": port}))["errors"] == {"base": "no_service"}
    assert (await submit({"port": port, "wunderground_id": "x"}))["errors"] == {
        "wunderground_key": "incomplete"
    }
    assert (await submit({"port": port, "weathercloud_key": "x"}))["errors"] == {
        "weathercloud_id": "incomplete"
    }
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", port))
        sock.listen()
        assert (await submit(config))["errors"] == {"port": "port_in_use"}
    with patch(
        "asyncio.base_events.BaseEventLoop.create_server",
        side_effect=PermissionError(13, ""),
    ):
        assert (await submit(config))["errors"] == {"port": "port_denied"}

    created = await submit(
        config | {"wunderground_id": " wu-id ", "forecast_entity": SOURCE}
    )
    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["data"] == config
    assert created["options"] == {"forecast_entity": SOURCE}
    await hass.async_block_till_done()

    second = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert second["reason"] == "single_instance_allowed"
    await hass.config_entries.async_unload(created["result"].entry_id)


async def reconfigure(hass, entry, data):
    flow = await entry_flow(hass, entry)
    return await hass.config_entries.flow.async_configure(flow["flow_id"], data)


async def entry_flow(hass, entry):
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )


async def test_reconfigure(hass, entry, config, port) -> None:
    form = await entry_flow(hass, entry)
    assert "wu-id" in str([k.description for k in form["data_schema"].schema])
    assert "secret" not in str([k.description for k in form["data_schema"].schema])

    # An empty key stays, a cleared ID removes the service
    result = await reconfigure(hass, entry, {"port": port, "wunderground_id": "wu-id"})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data == {
        "port": port, "wunderground_id": "wu-id", "wunderground_key": "wu-secret",
    }  # fmt: skip
    assert entry.options == {"forecast_entity": SOURCE}
    assert (await send(hass, port, f"{WC}/temp/53"))[0] == 401

    # A new ID needs its key
    result = await reconfigure(hass, entry, {"port": port, "wunderground_id": "new"})
    assert result["errors"] == {"wunderground_key": "incomplete"}


async def test_reconfigure_port(hass, entry, config, port) -> None:
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", 0))
        sock.listen()
        new_port = sock.getsockname()[1]
        result = await reconfigure(hass, entry, config | {"port": new_port})
        assert result["errors"] == {"port": "port_in_use"}
    result = await reconfigure(hass, entry, config | {"port": new_port})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert (await send(hass, new_port, f"{WU}&tempf=50"))[0] == 200


async def test_reconfigure_while_port_is_taken(hass, config, port) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=config)
    entry.add_to_hass(hass)
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", port))
        sock.listen()
        await hass.config_entries.async_setup(entry.entry_id)
        result = await reconfigure(hass, entry, config)
    assert result["errors"] == {"port": "port_in_use"}


async def test_options(hass, entry, config, port) -> None:
    options = hass.config_entries.options

    async def submit(data):
        flow = await options.async_init(entry.entry_id)
        result = await options.async_configure(flow["flow_id"], data)
        await hass.async_block_till_done()
        return result

    form = await options.async_init(entry.entry_id)
    fields = form["data_schema"].schema
    assert fields["forecast_entity"].config["exclude_entities"] == [WEATHER]
    shown = str([key.description for key in fields])
    assert "wu-id" in shown
    assert SOURCE in shown
    assert "secret" not in shown

    # Mistakes are reported and change nothing
    result = await submit({"port": port, "wunderground_id": "new"})
    assert result["errors"] == {"wunderground_key": "incomplete"}
    assert (await submit({"port": port}))["errors"] == {"base": "no_service"}
    assert entry.data == config

    # Only the forecast source changes, empty keys stay
    ids = {"wunderground_id": "wu-id", "weathercloud_id": "wc-id"}
    result = await submit({"port": port, "forecast_entity": "weather.other"} | ids)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.data == config
    assert entry.options == {"forecast_entity": "weather.other"}

    # Only a key changes, the listener uses it at once
    await submit(
        {
            "port": port,
            "wunderground_key": "changed",
            "forecast_entity": "weather.other",
        }
        | ids
    )
    assert entry.data == config | {"wunderground_key": "changed"}
    assert (await send(hass, port, f"{WU}&tempf=50"))[0] == 401
    new = WU.replace("wu-secret", "changed")
    assert (await send(hass, port, f"{new}&tempf=50"))[0] == 200

    # A cleared source is removed
    await submit({"port": port} | ids)
    assert entry.options == {}
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_port_in_use_retries(hass, config, port) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=config)
    entry.add_to_hass(hass)
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", port))
        sock.listen()
        await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.SETUP_RETRY


async def test_diagnostics_hide_credentials(hass, entry, port) -> None:
    await send(hass, port, f"{WU}&tempf=41.5")
    result = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "5.28" in result
    for secret in ("wu-id", "wu-secret", "wc-id", "wc-secret"):
        assert secret not in result


@pytest.mark.parametrize("remote", ["8.8.8.8", None])
async def test_public_address_is_rejected(hass, entry, remote) -> None:
    request = make_mocked_request("GET", f"{WU}&tempf=41.5").clone(remote=remote)
    with pytest.raises(web.HTTPForbidden):
        await StationServer(entry.runtime_data)._wunderground(request)
    assert entry.runtime_data.data == {}


@pytest.mark.parametrize(
    "request_line",
    [
        b"GET /?ID=wu-id&PASSWORD=wu-secret&dateutc=2026-12-24 12:00:00 HTTP/1.1",
        b"GET /?PASSWORD=wu-secret\xff\xfe HTTP/1.1",
        b"GET /?PASSWORD=wu-secret" + b"x" * 9000 + b" HTTP/1.1",
        b"wu-secret",
    ],
    ids=["space", "not utf-8", "too long", "garbage"],
)  # fmt: skip
async def test_broken_request_does_not_log_the_key(
    hass, entry, port, caplog, request_line
) -> None:
    caplog.set_level(logging.DEBUG)
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(request_line + b"\r\nHost: x\r\nConnection: close\r\n\r\n")
    await reader.read()
    writer.close()
    assert "wu-secret" not in caplog.text


async def test_weathercloud_http_1_0(hass, entry, port) -> None:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(f"GET {WC}/temp/53 HTTP/1.0\r\n\r\n".encode())
    answer = await reader.read()
    writer.close()
    assert b"200 OK" in answer
    assert answer.endswith(b"200")


async def test_head_changes_nothing(hass, entry, port) -> None:
    async with (
        aiohttp.ClientSession() as session,
        session.head(f"http://127.0.0.1:{port}{WU}&tempf=50") as response,
    ):
        assert response.status == 405
    assert entry.runtime_data.data == {}


async def test_silence_with_polling_disabled(hass, entry, port, caplog) -> None:
    caplog.set_level(logging.INFO)
    hass.config_entries.async_update_entry(entry, pref_disable_polling=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await send(hass, port, f"{WU}&tempf=50")
    for minutes in (31, 62, 93):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=minutes))
        await hass.async_block_till_done()
    assert hass.states.get("sensor.weather_station_temperature").state == "unavailable"
    assert caplog.text.count("has sent no data") == 1
    await send(hass, port, f"{WU}&tempf=50")
    await send(hass, port, f"{WU}&tempf=50")
    assert caplog.text.count("is sending data again") == 1


async def test_manual_refresh_keeps_the_state(hass, entry, port) -> None:
    await entry.runtime_data.async_refresh()
    assert not entry.runtime_data.last_update_success
    await send(hass, port, f"{WU}&tempf=50")
    await entry.runtime_data.async_refresh()
    assert entry.runtime_data.data == {"temperature": 10}
    assert entry.runtime_data.last_update_success


async def test_old_weathercloud_values_expire(hass, entry, port) -> None:
    await send(hass, port, f"{WC}/temp/99/heat/53")
    with patch(
        "custom_components.local_pws.coordinator.monotonic",
        return_value=monotonic() + 1801,
    ):
        await send(hass, port, f"{WU}&tempf=50")
    assert entry.runtime_data.data == {"temperature": 10}
    assert hass.states.get("sensor.weather_station_heat_index").state == "unavailable"


async def test_upload_without_usable_values(hass, entry, port) -> None:
    await send(hass, port, f"{WU}&tempf=50")
    await send(hass, port, f"{WU}&tempf=-9999")
    assert hass.states.get("sensor.weather_station_temperature").state == "unavailable"


async def test_upload_during_setup_creates_sensors(hass, config) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Weather station", data=config)
    entry.add_to_hass(hass)

    async def start(server):
        server._coordinator.async_receive("wunderground", {"temperature": 10})

    with patch.object(StationServer, "start", start):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert hass.states.get("sensor.weather_station_temperature").state == "10"
    await hass.config_entries.async_unload(entry.entry_id)


async def test_rain_during_a_thunderstorm(hass, entry, port) -> None:
    hass.states.async_set(SOURCE, "lightning")
    await send(hass, port, f"{WU}&rainin=0.1")
    assert hass.states.get(WEATHER).state == "lightning-rainy"


async def test_renamed_source(hass, config) -> None:
    registry = er.async_get(hass)
    source = registry.async_get_or_create("weather", "demo", "1").entity_id
    entry = MockConfigEntry(
        domain=DOMAIN, data=config, options={"forecast_entity": source}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    registry.async_update_entity(source, name="Other")
    await hass.async_block_till_done()
    assert entry.options == {"forecast_entity": source}
    registry.async_update_entity(source, new_entity_id="weather.renamed")
    await hass.async_block_till_done()
    assert entry.options == {"forecast_entity": "weather.renamed"}
    assert entry.state is config_entries.ConfigEntryState.LOADED
    await hass.config_entries.async_unload(entry.entry_id)


async def test_other_forecasts_and_failure(hass, entry, port) -> None:
    await send(hass, port, f"{WU}&tempf=50")
    hass.states.async_set(SOURCE, "sunny", {"supported_features": 6})
    calls = []

    async def get_forecasts(call):
        calls.append(call.data["type"])
        if len(calls) > 2:
            raise HomeAssistantError
        return {SOURCE: {"forecast": None}}

    hass.services.async_register(
        "weather", "get_forecasts", get_forecasts,
        supports_response=SupportsResponse.ONLY,
    )  # fmt: skip
    entity = hass.data["weather"].get_entity(WEATHER)
    assert await entity.async_forecast_hourly() == []
    assert await entity.async_forecast_twice_daily() == []
    assert calls == ["hourly", "twice_daily"]
    assert await entity.async_forecast_daily() is None
