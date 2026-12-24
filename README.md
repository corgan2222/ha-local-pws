<p align="center">
  <img src="custom_components/local_pws/brand/icon.png" alt="" width="128">
</p>

<h1 align="center">Local Weather Station for Home Assistant</h1>

<p align="center">
  <a href="https://www.home-assistant.io"><img alt="Home Assistant 2026.10 or newer" src="https://img.shields.io/badge/Home%20Assistant-2026.10%2B-41BDF5.svg"></a>
  <a href="custom_components/local_pws/quality_scale.yaml"><img alt="Quality scale: silver, self-assessed" src="https://img.shields.io/badge/quality%20scale-silver%20(self--assessed)-C0C0C0.svg"></a>
  <img alt="Languages: English and German" src="https://img.shields.io/badge/i18n-EN%20%2F%20DE-success.svg">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green.svg"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=corgan2222&repository=ha-local-pws&category=integration"><img alt="Add repository to HACS" src="https://my.home-assistant.io/badges/hacs_repository.svg"></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=local_pws"><img alt="Add integration" src="https://my.home-assistant.io/badges/config_flow_start.svg"></a>
</p>

<p align="center"><a href="docs/README_DE.md">Deutsche Anleitung</a></p>

Many inexpensive Wi-Fi weather stations can only send their readings to Wunderground and Weathercloud, unencrypted. This integration receives those uploads in Home Assistant instead. The readings stay in your network. You need neither MQTT nor a cloud account.

## What you get

- **A weather entity** with the readings of your station. The forecast and the condition (sunny, cloudy and so on) come from an existing weather entity such as Met.no. If the station measures rain, the condition changes to rainy.
- **A sensor for every value the station sends:** temperature, dew point, heat index, humidity, pressure, wind speed, gusts, wind direction, rain rate, rain today, UV index, solar irradiance, indoor temperature and indoor humidity.
- **Protection against foreign data.** Only uploads from the local network with the correct ID and key are accepted. Implausible values such as -9999 are dropped.

## Requirements

- Home Assistant 2026.10 or newer
- Port 80 is free on the Home Assistant machine. Most stations cannot use another port.
- A DNS server in your network that can redirect single names, for example AdGuard Home, Pi-hole, pfSense or OpenWrt

> [!WARNING]
> Never forward port 80 from the internet. The station sends its ID and key in plain text.

## 1. Install

With HACS (called Marketplace since Home Assistant 2026.11):

1. Open the menu at the top right and choose **Custom repositories**.
2. Enter `https://github.com/corgan2222/ha-local-pws` with the type **Integration**.
3. Download **Local Weather Station** and restart Home Assistant.

By hand: copy the folder `custom_components/local_pws` to `/config/custom_components/` and restart Home Assistant.

## 2. Set up

Go to **Settings > Devices & services > Add integration** and choose **Local Weather Station**.

| Field | Meaning |
|---|---|
| Wunderground station ID | The station ID that is entered in the station |
| Wunderground station key | The station key that is entered in the station |
| Weathercloud ID | The Weathercloud ID that is entered in the station |
| Weathercloud key | The Weathercloud key that is entered in the station |
| Port | The port that receives the uploads, normally 80 |
| Forecast source | Optional. An existing weather entity that provides forecast and condition |

One of the two services is enough. With both, Wunderground takes precedence and Weathercloud fills in missing values such as the heat index.

## 3. Redirect the uploads

These two names must point to the IP address of Home Assistant:

- `rtupdate.wunderground.com`
- `api.weathercloud.net`

**[Step-by-step guide for your router](docs/DNS.md):** FRITZ!Box, AdGuard Home, Pi-hole, pfSense, OPNsense, OpenWrt, UniFi, MikroTik, ASUS, Teltonika and Speedport.

Check the redirect on a computer in the same network. It must show the address of Home Assistant:

```
nslookup rtupdate.wunderground.com
```

Then unplug the station for ten seconds. Until it restarts, it keeps using the old address.

The redirect applies to every device that uses this DNS server. Other programs can no longer reach the two addresses.

## Change settings

- **Forecast source:** open the integration and choose **Configure**.
- **ID, key and port:** open the menu of the entry and choose **Reconfigure**. Stored keys are not shown. Leave a key empty to keep it, or clear an ID to stop using that service.

## How data is updated

The station decides when it sends. The tested station sends to Wunderground every 65 seconds and to Weathercloud about every 12 minutes. After a restart, the entities stay unavailable until the next upload. If nothing arrives for 30 minutes, all entities become unavailable. Home Assistant logs when the station falls silent and when it returns, at the level `info`.

## Troubleshooting

| What you see | Cause |
|---|---|
| Log: "ID or key do not match" | The ID or key differs from the one in the station, or the station uses a service that you left empty in Home Assistant |
| Log: "the sender is not in the local network" | The upload came from a public address. Check that port 80 is not open to the internet |
| "Port 80 cannot be opened" | Another program uses the port, for example a proxy or the web interface of AdGuard Home |
| Nothing in the log, no values | The redirect does not work, the station still uses the old address, or it uses another DNS server |
| Some sensors are unavailable | The station sends no value or an implausible one |

For a bug report, attach the diagnostics file of the integration. It contains neither ID nor key.

## Known limitations

- One station per Home Assistant.
- Tested with a 7-in-1 display based on the BL602. Other stations that upload to Wunderground or Weathercloud over plain HTTP should work.
- Stations that upload over HTTPS do not work.
- Wind speed and rain have not been checked with real wind and rain yet. Wunderground defines its rain rate as the rain of the last hour, so the weather entity can show rain for up to an hour too long if the station follows this definition.
- If Home Assistant runs in Docker with a bridge network, every upload seems to come from the local network. The check of the sender address has no effect then. The check of ID and key still works.

## Remove

1. Delete the entry under **Settings > Devices & services > Local Weather Station**.
2. Remove the integration in HACS, or delete the folder `/config/custom_components/local_pws`.
3. Restart Home Assistant.
4. Delete the two DNS redirects and unplug the station for ten seconds. It then sends to the original services again.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Author and license

Created by [Stefan Knaak](https://github.com/corgan2222). Released under the [MIT License](LICENSE).

This project is not affiliated with Weather Underground or Weathercloud.
