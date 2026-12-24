<p align="center">
  <img src="images/hero.webp" alt="Lokale Wetterstation für Home Assistant: eine 7-in-1-Wetterstation mit Display" width="860">
</p>

<p align="center"><a href="../README.md">English</a></p>

Viele günstige WLAN-Wetterstationen können ihre Werte nur unverschlüsselt an Wunderground und Weathercloud schicken. Diese Integration nimmt die Meldungen stattdessen in Home Assistant entgegen. Die Messwerte bleiben in deinem Netz. Du brauchst weder MQTT noch ein Konto in der Cloud.

<p align="center">
  <img src="images/data-flow_de.svg" alt="Die Station fragt deinen DNS-Server nach Wunderground, bekommt die Adresse von Home Assistant und sendet ihre Messwerte dorthin statt ins Internet" width="860">
</p>

## Was du bekommst

<p align="center">
  <img src="images/weather.webp" alt="Wetter-Entität mit den Messwerten der Station und einer Tagesvorhersage" width="64.5%">
  <img src="images/sensors.webp" alt="Liste aller Sensoren der Station" width="33.3%">
</p>

- **Eine Wetter-Entität** mit den Messwerten deiner Station. Vorhersage und Wetterlage (sonnig, bewölkt usw.) kommen von einer vorhandenen Wetter-Entität, zum Beispiel Met.no. Misst die Station Regen, wechselt die Wetterlage auf regnerisch.
- **Einen Sensor für jeden Wert, den die Station sendet:** Temperatur, Taupunkt, Hitzeindex, Luftfeuchtigkeit, Luftdruck, Windgeschwindigkeit, Böen, Windrichtung, Regenrate, Regen heute, UV-Index, Sonnenstrahlung, Innentemperatur und Innenluftfeuchtigkeit.
- **Schutz vor fremden Daten.** Angenommen werden nur Meldungen aus dem lokalen Netz mit richtiger ID und richtigem Schlüssel. Unplausible Werte wie -9999 werden verworfen.

## Voraussetzungen

- Home Assistant 2026.10 oder neuer
- Port 80 ist auf dem Home-Assistant-Rechner frei. Die meisten Stationen können keinen anderen Port benutzen.
- Ein DNS-Server im Netz, der einzelne Namen umleiten kann, zum Beispiel AdGuard Home, Pi-hole, pfSense oder OpenWrt

> [!WARNING]
> Gib Port 80 niemals für das Internet frei. Die Station überträgt ID und Schlüssel im Klartext.

## 1. Installieren

Über HACS (heißt seit Home Assistant 2026.11 Marketplace):

1. Öffne das Menü oben rechts und wähle **Benutzerdefinierte Repositories**.
2. Trage `https://github.com/corgan2222/ha-local-pws` mit dem Typ **Integration** ein.
3. Lade **Local Weather Station** herunter und starte Home Assistant neu.

Von Hand: Kopiere den Ordner `custom_components/local_pws` nach `/config/custom_components/` und starte Home Assistant neu.

## 2. Einrichten

Öffne **Einstellungen > Geräte & Dienste > Integration hinzufügen** und wähle **Local Weather Station**.

| Feld | Bedeutung |
|---|---|
| Wunderground Stations-ID | Die Stations-ID, die in der Station eingetragen ist |
| Wunderground Stations-Schlüssel | Der Stations-Schlüssel, der in der Station eingetragen ist |
| Weathercloud ID | Die Weathercloud ID, die in der Station eingetragen ist |
| Weathercloud Schlüssel | Der Weathercloud Schlüssel, der in der Station eingetragen ist |
| Port | Der Port, der die Meldungen annimmt, normalerweise 80 |
| Quelle der Vorhersage | Freiwillig. Eine vorhandene Wetter-Entität, die Vorhersage und Wetterlage liefert |

Einer der beiden Dienste reicht. Sind beide eingetragen, hat Wunderground Vorrang. Weathercloud ergänzt fehlende Werte wie den Hitzeindex.

**Kein Konto?** Denk dir ID und Schlüssel selbst aus, zum Beispiel `MEINESTATION` und einen Schlüssel aus Buchstaben und Ziffern. Trage in der Station und in Home Assistant dieselben Werte ein. Home Assistant prüft nur, ob sie übereinstimmen. Ob deine Station erfundene Werte annimmt, hängt vom Modell ab.

## 3. Meldungen umleiten

Diese beiden Namen müssen auf die IP-Adresse von Home Assistant zeigen:

- `rtupdate.wunderground.com`
- `api.weathercloud.net`

**[Schritt-für-Schritt-Anleitung für deinen Router](DNS_DE.md):** FRITZ!Box, AdGuard Home, Pi-hole, pfSense, OPNsense, OpenWrt, UniFi, MikroTik, ASUS, Teltonika und Speedport.

Prüfe die Umleitung an einem Rechner im selben Netz. Es muss die Adresse von Home Assistant erscheinen:

```
nslookup rtupdate.wunderground.com
```

Mach die Station danach für zehn Sekunden stromlos. Bis zum Neustart benutzt sie die alte Adresse weiter.

Die Umleitung gilt für alle Geräte, die diesen DNS-Server benutzen. Andere Programme erreichen die beiden Adressen dann nicht mehr.

## Einstellungen ändern

Öffne **Einstellungen > Geräte & Dienste > Local Weather Station** und wähle **Konfigurieren**. Dort änderst du IDs, Schlüssel, Port und die Quelle der Vorhersage.

- Gespeicherte Schlüssel werden nicht angezeigt. Lass einen Schlüssel leer, damit er bleibt.
- Nutzt du einen Dienst nicht mehr, leere seine ID.

Die Änderungen gelten sofort. Die Sensoren sind mit der nächsten Meldung wieder da.

## Wie die Daten aktualisiert werden

Die Station bestimmt, wann sie sendet. Die getestete Station sendet alle 65 Sekunden an Wunderground und etwa alle 12 Minuten an Weathercloud. Nach einem Neustart sind die Entitäten bis zur nächsten Meldung nicht verfügbar. Kommt 30 Minuten lang nichts an, sind alle Entitäten nicht verfügbar. Home Assistant protokolliert auf der Stufe `info`, wenn die Station verstummt und wenn sie sich zurückmeldet.

## Was die Station sendet

Beide Dienste bekommen fast dieselben Messwerte über unverschlüsseltes HTTP, aber in verschiedenen Formaten:

| | Wunderground | Weathercloud |
|---|---|---|
| Adresse | `rtupdate.wunderground.com` | `api.weathercloud.net` |
| Abstand bei der getesteten Station | 65 Sekunden | etwa 12 Minuten |
| Die Werte stehen in | der Abfrage, als `name=wert` | dem Pfad, als `/name/wert` |
| Einheiten | imperial, mit Dezimalpunkt | metrisch, als ganze Zahlen, die meisten in Zehnteln |
| ID und Schlüssel | `ID` und `PASSWORD` | `wid` und `key` |
| Erwartete Antwort | `success` | `200` |

Eine Meldung an Wunderground:

```
GET /weatherstation/updateweatherstation.php?ID=STATIONID&PASSWORD=KEY&dateutc=2026-12-24+12%3A00%3A00&baromin=29.92&tempf=41.5&humidity=80&dewptf=35.7&rainin=0&dailyrainin=0&winddir=141&windspeedmph=0.8&windgustmph=0.4&UV=0&solarRadiation=0
```

Eine Meldung an Weathercloud. `temp/53` bedeutet 5,3 °C:

```
GET /v01/set/wid/ID/key/KEY/bar/10130/temp/53/hum/80/wdir/141/wspd/4/dew/21/heat/53/rainrate/0/rain/0/uvi/0/solarrad/0
```

Die Integration liest diese Felder und rechnet sie in metrische Einheiten um. Home Assistant zeigt sie in den Einheiten an, die du eingestellt hast.

| Wert | Wunderground | Beispiel | Weathercloud | Beispiel | In Home Assistant |
|---|---|---|---|---|---|
| Temperatur | `tempf` | 41.5 °F | `temp` | 53 | 5,3 °C |
| Taupunkt | `dewptf` | 35.7 °F | `dew` | 21 | 2,1 °C |
| Hitzeindex | – |  | `heat` | 53 | 5,3 °C |
| Luftfeuchtigkeit | `humidity` | 80 % | `hum` | 80 | 80 % |
| Luftdruck | `baromin` | 29.92 inHg | `bar` | 10130 | 1013 hPa |
| Windrichtung | `winddir` | 141° | `wdir` | 141 | 141° |
| Windgeschwindigkeit | `windspeedmph` | 22.4 mph | `wspd` | 100 | 36 km/h |
| Böen | `windgustmph` | 44.7 mph | `wspdhi` ¹ | 200 | 72 km/h |
| Regenrate | `rainin` | 0.1 in/h | `rainrate` | 25 | 2,5 mm/h |
| Regen heute | `dailyrainin` | 0.01 in | `rain` | 3 | 0,3 mm |
| UV-Index | `UV` | 2 | `uvi` | 20 | 2 |
| Sonnenstrahlung | `solarRadiation` | 7 W/m² | `solarrad` | 70 | 7 W/m² |
| Innentemperatur | `indoortempf` ¹ | 70 °F | `tempin` ¹ | 211 | 21,1 °C |
| Innenluftfeuchtigkeit | `indoorhumidity` ¹ | 43 % | `humin` ¹ | 43 | 43 % |

¹ Die getestete Station sendet dieses Feld nicht.

Unbekannte Felder werden ignoriert, ebenso die Uhrzeit der Station.

## Fehlersuche

| Was du siehst | Ursache |
|---|---|
| Protokoll: „ID or key do not match“ | ID oder Schlüssel weichen von denen in der Station ab, oder die Station nutzt einen Dienst, den du in Home Assistant leer gelassen hast |
| Protokoll: „the sender is not in the local network“ | Die Meldung kam von einer öffentlichen Adresse. Prüfe, dass Port 80 nicht für das Internet offen ist |
| „Port 80 lässt sich nicht öffnen“ | Ein anderes Programm belegt den Port, zum Beispiel ein Proxy oder die Weboberfläche von AdGuard Home |
| Nichts im Protokoll, keine Werte | Die Umleitung greift nicht, die Station benutzt noch die alte Adresse oder einen anderen DNS-Server |
| Einzelne Sensoren sind nicht verfügbar | Die Station sendet keinen oder einen unplausiblen Wert |

Hänge an eine Fehlermeldung die Diagnosedatei der Integration an. Sie enthält weder ID noch Schlüssel.

## Bekannte Einschränkungen

- Eine Station je Home Assistant.
- Getestet mit einem 7-in-1-Display auf Basis des BL602. Andere Stationen, die unverschlüsselt an Wunderground oder Weathercloud senden, sollten funktionieren.
- Stationen, die über HTTPS senden, funktionieren nicht.
- Windgeschwindigkeit und Regenmenge sind noch nicht mit einer zweiten Station verglichen. Die Einheit der Windgeschwindigkeit bei Weathercloud (Zehntel m/s) ist eine Annahme. Sie spielt nur eine Rolle, wenn du Weathercloud allein nutzt.
- Läuft Home Assistant in Docker mit einem Bridge-Netz, scheint jede Meldung aus dem lokalen Netz zu kommen. Die Prüfung der Absenderadresse wirkt dann nicht. ID und Schlüssel werden weiter geprüft.

## Entfernen

1. Lösche den Eintrag unter **Einstellungen > Geräte & Dienste > Local Weather Station**.
2. Entferne die Integration in HACS oder lösche den Ordner `/config/custom_components/local_pws`.
3. Starte Home Assistant neu.
4. Lösche die beiden DNS-Umleitungen und mach die Station für zehn Sekunden stromlos. Danach sendet sie wieder an die ursprünglichen Dienste.

## Autor und Lizenz

Entwickelt von [Stefan Knaak](https://github.com/corgan2222). Veröffentlicht unter der [MIT-Lizenz](../LICENSE).

Dieses Projekt gehört nicht zu Weather Underground oder Weathercloud.
