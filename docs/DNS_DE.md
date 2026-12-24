# Meldungen im Router umleiten

[English](DNS.md) | [Zurück zur Anleitung](README_DE.md)

Die Station sendet ihre Werte an zwei feste Namen. Dein DNS-Server muss beide Namen mit der IP-Adresse von Home Assistant beantworten:

- `rtupdate.wunderground.com`
- `api.weathercloud.net`

Diese Anleitung verwendet `192.168.1.10` als Adresse von Home Assistant. Ersetze sie durch deine eigene.

## Bevor du anfängst

1. Gib Home Assistant eine feste IP-Adresse.
2. Finde heraus, welchen DNS-Server die Station benutzt. Meistens ist es der Router.
3. Such dein System heraus:

| System | Kann es einzelne Namen umleiten? |
|---|---|
| [FRITZ!Box](#fritzbox) | Nur zusammen mit AdGuard Home oder Pi-hole |
| [AdGuard Home](#adguard-home) | Ja |
| [Pi-hole](#pi-hole) | Ja |
| [pfSense](#pfsense) | Ja |
| [OPNsense](#opnsense) | Ja |
| [OpenWrt](#openwrt) | Ja |
| [UniFi](#unifi) | Ja, mit einem UniFi-Gateway |
| [MikroTik](#mikrotik) | Ja |
| [ASUS](#asus) | Mit Asuswrt-Merlin, sonst zusammen mit AdGuard Home oder Pi-hole |
| [Teltonika](#teltonika) | Ja |
| [Telekom Speedport](#telekom-speedport) | Nur zusammen mit AdGuard Home oder Pi-hole |

Menünamen ändern sich mit der Firmware. Die Pfade wurden im Dezember 2026 nachgeschlagen.

## FRITZ!Box

FRITZ!OS dokumentiert keine Funktion, die einzelne Namen umleitet. Du brauchst einen zweiten DNS-Server im Netz. Läuft bei dir Home Assistant OS, ist die App AdGuard Home der kürzeste Weg.

**Schritt 1: AdGuard Home einrichten**

1. Installiere in Home Assistant die App **AdGuard Home** und starte sie.
2. Trage in den Netzwerkeinstellungen von Home Assistant feste DNS-Server aus dem Internet ein. Trage dort nicht die FRITZ!Box ein.
3. Lege die beiden Umleitungen an, wie unter [AdGuard Home](#adguard-home) beschrieben.
4. Wählst du Weg B, darf AdGuard Home die FRITZ!Box nicht als Upstream-Server benutzen. Beide würden sich sonst im Kreis fragen.

**Schritt 2, Weg A (empfohlen): Die FRITZ!Box verteilt AdGuard Home**

1. Öffne **Heimnetz > Netzwerk > Netzwerkeinstellungen**.
2. Wähle **Erweiterte Netzwerkeinstellungen ändern** und öffne **IPv4**. Klappe bei älteren Versionen die weiteren Einstellungen auf und wähle **IPv4-Einstellungen**.
3. Trage im Abschnitt **DHCP** die Adresse von AdGuard Home als **Lokaler DNS-Server** ein.
4. Klick auf **Übernehmen**.
5. Mach die Station für zehn Sekunden stromlos, damit sie die neuen Einstellungen abholt.

Alle Geräte benutzen jetzt AdGuard Home. Ist es ausgeschaltet, funktioniert die Namensauflösung im ganzen Heimnetz nicht. Die Box lässt sich unter Umständen nicht mehr über `fritz.box` öffnen. Nimm dann ihre IP-Adresse, ab Werk `192.168.178.1`.

**Schritt 2, Weg B: Die FRITZ!Box fragt AdGuard Home**

1. Öffne **Internet > Zugangsdaten > DNS-Server**.
2. Wähle **Andere DNSv4-Server verwenden** und trage in beide Felder die Adresse von AdGuard Home ein.
3. Öffne **Heimnetz > Netzwerk > Netzwerkeinstellungen > Erweiterte Netzwerkeinstellungen ändern > DNS-Filter**.
4. Trage unter **DNS-Rebind-Schutz** beide Namen als Ausnahme ein. Die Box verwirft sonst Antworten, die ins eigene Netz zeigen.
5. Klick auf **Übernehmen**, starte die Box neu und mach die Station für zehn Sekunden stromlos.

**Gastnetz:** Verbinde die Station nicht damit. Das Gastnetz ist vom Heimnetz getrennt, die Station erreicht Home Assistant von dort nicht.

## AdGuard Home

1. Öffne **Filter > DNS-Rewrites**. Ältere Versionen nennen den Punkt **DNS-Umschreibungen**.
2. Wähle **DNS-Rewrite hinzufügen**.
3. Trage `rtupdate.wunderground.com` und die Adresse `192.168.1.10` ein.
4. Wiederhole das für `api.weathercloud.net`.

Neuere Versionen haben einen Schalter je Eintrag und einen für alle Einträge. Beide müssen eingeschaltet sein.

Läuft AdGuard Home auf demselben Rechner wie Home Assistant, darf seine Weboberfläche nicht Port 80 benutzen. Die App für Home Assistant lässt Port 80 ab Werk frei.

## Pi-hole

Für Version 6:

1. Öffne **Settings > Local DNS Records**.
2. Trage `rtupdate.wunderground.com` als **Domain** und `192.168.1.10` als **IP** ein und füge den Eintrag hinzu.
3. Wiederhole das für `api.weathercloud.net`.

Läuft Pi-hole auf demselben Rechner wie Home Assistant, lege seine Weboberfläche auf einen anderen Port als 80.

## pfSense

1. Öffne **Services > DNS Resolver > General Settings**.
2. Wähle unter **Host Overrides** den Knopf **Add** und lege diese zwei Einträge an:

| Host | Domain | IP Address |
|---|---|---|
| `rtupdate` | `wunderground.com` | `192.168.1.10` |
| `api` | `weathercloud.net` | `192.168.1.10` |

3. Klick auf **Save**, danach auf **Apply Changes**.

## OPNsense

1. Öffne **Services > Unbound DNS > Overrides**.
2. Lege zwei Host-Einträge vom Typ **A** an:

| Host | Domain | IP |
|---|---|---|
| `rtupdate` | `wunderground.com` | `192.168.1.10` |
| `api` | `weathercloud.net` | `192.168.1.10` |

3. Klick auf **Save**, danach auf **Apply**.

Benutzt du Dnsmasq als DNS-Server, lege die Einträge unter **Services > Dnsmasq DNS & DHCP > Hosts** an.

## OpenWrt

1. Öffne **Netzwerk > DNS > DNS-Einträge > Rechnernamen**. Bis Version 24.10 heißt das Menü auf Englisch **Network > DHCP and DNS**.
2. Trage beide Namen mit der Adresse `192.168.1.10` ein.
3. Klick auf **Speichern & Anwenden**.

Oder auf der Kommandozeile:

```sh
uci add dhcp domain
uci set dhcp.@domain[-1].name='rtupdate.wunderground.com'
uci set dhcp.@domain[-1].ip='192.168.1.10'
uci add dhcp domain
uci set dhcp.@domain[-1].name='api.weathercloud.net'
uci set dhcp.@domain[-1].ip='192.168.1.10'
uci commit dhcp
service dnsmasq restart
```

## UniFi

Du brauchst ein UniFi-Gateway, und die Station muss es als DNS-Server benutzen.

1. Öffne in Network 9.4 **Settings > Policy Table > Create New Policy > DNS**. In Network 9.3 ist es **Settings > Policy Engine > DNS**.
2. Lege für jeden der beiden Namen einen Eintrag vom Typ **Host (A)** mit der Adresse `192.168.1.10` an.

## MikroTik

Im Terminal von RouterOS 7:

```
/ip/dns/static/add name=rtupdate.wunderground.com address=192.168.1.10
/ip/dns/static/add name=api.weathercloud.net address=192.168.1.10
/ip/dns/set allow-remote-requests=yes
/ip/dns/cache/flush
```

Mit `allow-remote-requests` beantwortet der Router DNS-Anfragen. Die Firewall blockiert ab Werk Anfragen aus dem Internet. Benutzt du eigene Firewall-Regeln, sperre Port 53 (UDP und TCP) aus dem Internet.

## ASUS

**Originale Firmware:** ASUS dokumentiert keine Funktion für einzelne Namen. Betreibe AdGuard Home oder Pi-hole:

1. Lege dort die Umleitungen an.
2. Öffne im Router **LAN > DHCP Server** und trage unter **DNS Server** die Adresse dieses Servers ein.
3. Schalte **Advertise router's IP** aus, falls deine Firmware den Punkt anbietet.
4. Klick auf **Apply**.

**Asuswrt-Merlin:**

1. Schalte unter **Administration > System** die eigenen Skripte und Konfigurationen für JFFS sowie SSH ein.
2. Lege die Datei `/jffs/configs/hosts.add` mit diesem Inhalt an:

```
192.168.1.10 rtupdate.wunderground.com
192.168.1.10 api.weathercloud.net
```

3. Starte den Router neu.

Behalte die Endung `.add`. Eine Datei ohne sie ersetzt die komplette Konfiguration der Firmware.

## Teltonika

Für RutOS, zum Beispiel auf dem RUT200:

1. Öffne **Network > DNS**.
2. Trage unter **Static addresses** beide Namen mit der Adresse `192.168.1.10` ein.
3. Speichere die Einstellungen.

Das wirkt nur, wenn die Station den Teltonika als DNS-Server bekommt. Ist das Gerät ein reiner Access Point, zählt der DNS-Server deines Hauptrouters.

## Telekom Speedport

Nach Berichten von Nutzern verteilt ein Speedport immer sich selbst als DNS-Server. Schalte seinen DHCP-Server aus und lass AdGuard Home oder Pi-hole diese Aufgabe übernehmen. Lege dort die Umleitungen an.

## Umleitung prüfen

1. Führe beide Befehle an einem Rechner im selben Netz aus:

```
nslookup rtupdate.wunderground.com
nslookup api.weathercloud.net
```

Beide müssen die Adresse von Home Assistant nennen.

2. Mach die Station für zehn Sekunden stromlos. Bis zum Neustart benutzt sie die alte Adresse weiter.
3. Warte zwei Minuten. Die Sensoren erscheinen in Home Assistant.

## Wenn es nicht klappt

- **`nslookup` zeigt eine andere Adresse:** Der Rechner benutzt einen anderen DNS-Server. Trenne ihn vom Netz und verbinde ihn neu. Schalte für den Test „Sicheres DNS“ im Browser und VPN-Programme auf diesem Rechner aus.
- **`nslookup` stimmt, aber es kommen keine Werte:** Mach die Station noch einmal stromlos. Prüfe, dass sie nicht im Gastnetz ist.
- **Es klappt nur manchmal:** Dein Router verteilt einen zweiten DNS-Server, zum Beispiel einen öffentlichen. Entferne ihn. Geräte dürfen jeden der beiden benutzen.
- **`nslookup` zeigt zusätzlich eine IPv6-Adresse:** Dein DNS-Server gibt eine Antwort aus dem Internet weiter. Die getestete Station benutzt nur IPv4, dort stört das nicht.
