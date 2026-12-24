# Lokale Wetterstation für Home Assistant

[English](../README.md)

Viele günstige WLAN-Wetterstationen können ihre Werte nur unverschlüsselt an Wunderground und Weathercloud schicken. Diese Integration nimmt die Meldungen stattdessen in Home Assistant entgegen. Die Messwerte bleiben in deinem Netz. Du brauchst weder MQTT noch ein Konto in der Cloud.

## Was du bekommst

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

- **Quelle der Vorhersage:** Öffne die Integration und wähle **Konfigurieren**.
- **ID, Schlüssel und Port:** Öffne das Menü des Eintrags und wähle **Neu konfigurieren**. Gespeicherte Schlüssel werden nicht angezeigt. Lass einen Schlüssel leer, damit er bleibt. Leere eine ID, wenn du den Dienst nicht mehr nutzt.

## Wie die Daten aktualisiert werden

Die Station bestimmt, wann sie sendet. Die getestete Station sendet alle 65 Sekunden an Wunderground und etwa alle 12 Minuten an Weathercloud. Nach einem Neustart sind die Entitäten bis zur nächsten Meldung nicht verfügbar. Kommt 30 Minuten lang nichts an, sind alle Entitäten nicht verfügbar. Home Assistant protokolliert auf der Stufe `info`, wenn die Station verstummt und wenn sie sich zurückmeldet.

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
- Windgeschwindigkeit und Regen sind noch nicht mit echtem Wind und Regen geprüft. Wunderground versteht unter der Regenrate den Regen der letzten Stunde. Hält sich die Station daran, zeigt die Wetter-Entität bis zu eine Stunde zu lang Regen an.
- Läuft Home Assistant in Docker mit einem Bridge-Netz, scheint jede Meldung aus dem lokalen Netz zu kommen. Die Prüfung der Absenderadresse wirkt dann nicht. ID und Schlüssel werden weiter geprüft.

## Entfernen

1. Lösche den Eintrag unter **Einstellungen > Geräte & Dienste > Local Weather Station**.
2. Entferne die Integration in HACS oder lösche den Ordner `/config/custom_components/local_pws`.
3. Starte Home Assistant neu.
4. Lösche die beiden DNS-Umleitungen und mach die Station für zehn Sekunden stromlos. Danach sendet sie wieder an die ursprünglichen Dienste.

## Autor und Lizenz

Entwickelt von [Stefan Knaak](https://github.com/corgan2222). Veröffentlicht unter der [MIT-Lizenz](../LICENSE).

Dieses Projekt gehört nicht zu Weather Underground oder Weathercloud.
