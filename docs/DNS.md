# Redirect the uploads in your router

[Deutsch](DNS_DE.md) | [Back to the README](../README.md)

The station sends its readings to two fixed names. Your DNS server has to answer both names with the IP address of Home Assistant:

- `rtupdate.wunderground.com`
- `api.weathercloud.net`

This guide uses `192.168.1.10` as the address of Home Assistant. Replace it with your own.

## Before you start

1. Give Home Assistant a fixed IP address.
2. Find out which DNS server the station uses. In most homes it is the router.
3. Look up your system below:

| System | Can it redirect single names? |
|---|---|
| [FRITZ!Box](#fritzbox) | Only together with AdGuard Home or Pi-hole |
| [AdGuard Home](#adguard-home) | Yes |
| [Pi-hole](#pi-hole) | Yes |
| [pfSense](#pfsense) | Yes |
| [OPNsense](#opnsense) | Yes |
| [OpenWrt](#openwrt) | Yes |
| [UniFi](#unifi) | Yes, with a UniFi gateway |
| [MikroTik](#mikrotik) | Yes |
| [ASUS](#asus) | With Asuswrt-Merlin, otherwise together with AdGuard Home or Pi-hole |
| [Teltonika](#teltonika) | Yes |
| [Telekom Speedport](#telekom-speedport) | Only together with AdGuard Home or Pi-hole |

Menu names change between firmware versions. The paths were looked up in December 2026.

## FRITZ!Box

FRITZ!OS documents no function to redirect single names. You need a second DNS server in your network. If you run Home Assistant OS, the AdGuard Home app is the shortest way.

**Step 1: Set up AdGuard Home**

1. Install the app **AdGuard Home** in Home Assistant and start it.
2. Enter fixed DNS servers from the internet in the network settings of Home Assistant. Do not enter the FRITZ!Box there.
3. Create the two redirects as described under [AdGuard Home](#adguard-home).
4. In AdGuard Home, do not use the FRITZ!Box as upstream server if you choose way B. Both would ask each other in a loop.

**Step 2, way A (recommended): the FRITZ!Box hands out AdGuard Home**

1. Open **Home Network > Network > Network Settings**.
2. Choose **Change Advanced Network Settings** and open **IPv4**. On older versions, open the additional settings and choose **IPv4 Settings**.
3. In the section **DHCP**, enter the address of AdGuard Home as **Local DNS server**.
4. Choose **Apply**.
5. Unplug the station for ten seconds, so that it asks for the new settings.

All devices now use AdGuard Home. If it is switched off, name resolution fails in the whole home network. The box may no longer open as `fritz.box`. Use its IP address then, by default `192.168.178.1`.

**Step 2, way B: the FRITZ!Box asks AdGuard Home**

1. Open **Internet > Account Information > DNS Server**.
2. Choose **Use other DNSv4 servers** and enter the address of AdGuard Home in both fields.
3. Open **Home Network > Network > Network Settings > Change Advanced Network Settings > DNS Filter**.
4. Under **DNS Rebind Protection**, add both names as exceptions. Otherwise the box drops answers that point into your own network.
5. Choose **Apply**, restart the box and unplug the station for ten seconds.

**Guest network:** do not connect the station to it. The guest network is separated from the home network, so the station cannot reach Home Assistant.

## AdGuard Home

1. Open **Filters > DNS rewrites**.
2. Choose **Add DNS rewrite**.
3. Enter `rtupdate.wunderground.com` and the address `192.168.1.10`.
4. Repeat this for `api.weathercloud.net`.

Newer versions have a switch for each entry and one for all rewrites. Both must be on.

If AdGuard Home runs on the same machine as Home Assistant, its web interface must not use port 80. The Home Assistant app leaves port 80 free by default.

## Pi-hole

For version 6:

1. Open **Settings > Local DNS Records**.
2. Enter `rtupdate.wunderground.com` as **Domain** and `192.168.1.10` as **IP**, then add the entry.
3. Repeat this for `api.weathercloud.net`.

If Pi-hole runs on the same machine as Home Assistant, move its web interface away from port 80.

## pfSense

1. Open **Services > DNS Resolver > General Settings**.
2. Under **Host Overrides**, choose **Add** and create these two entries:

| Host | Domain | IP Address |
|---|---|---|
| `rtupdate` | `wunderground.com` | `192.168.1.10` |
| `api` | `weathercloud.net` | `192.168.1.10` |

3. Choose **Save**, then **Apply Changes**.

## OPNsense

1. Open **Services > Unbound DNS > Overrides**.
2. Add two host overrides with the type **A**:

| Host | Domain | IP |
|---|---|---|
| `rtupdate` | `wunderground.com` | `192.168.1.10` |
| `api` | `weathercloud.net` | `192.168.1.10` |

3. Choose **Save**, then **Apply**.

If you use Dnsmasq as DNS server, create the entries under **Services > Dnsmasq DNS & DHCP > Hosts**.

## OpenWrt

1. Open **Network > DNS > DNS Records > Hostnames**. Up to version 24.10 the menu is called **Network > DHCP and DNS**.
2. Add both names with the address `192.168.1.10`.
3. Choose **Save & Apply**.

Or on the command line:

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

You need a UniFi gateway, and the station must use it as DNS server.

1. In Network 9.4, open **Settings > Policy Table > Create New Policy > DNS**. In Network 9.3, open **Settings > Policy Engine > DNS**.
2. Create a record of the type **Host (A)** for each of the two names with the address `192.168.1.10`.

## MikroTik

In the terminal of RouterOS 7:

```
/ip/dns/static/add name=rtupdate.wunderground.com address=192.168.1.10
/ip/dns/static/add name=api.weathercloud.net address=192.168.1.10
/ip/dns/set allow-remote-requests=yes
/ip/dns/cache/flush
```

`allow-remote-requests` lets the router answer DNS queries. The default firewall blocks queries from the internet. If you use your own firewall rules, block port 53 (UDP and TCP) from the internet.

## ASUS

**Original firmware:** ASUS documents no function for single names. Run AdGuard Home or Pi-hole:

1. Create the redirects there.
2. Open **LAN > DHCP Server** in the router and enter the address of that server under **DNS Server**.
3. Turn off **Advertise router's IP**, if your firmware offers it.
4. Choose **Apply**.

**Asuswrt-Merlin:**

1. Under **Administration > System**, turn on the custom scripts and configs for JFFS and turn on SSH.
2. Create the file `/jffs/configs/hosts.add` with this content:

```
192.168.1.10 rtupdate.wunderground.com
192.168.1.10 api.weathercloud.net
```

3. Restart the router.

Keep the ending `.add`. A file without it replaces the complete configuration of the firmware.

## Teltonika

For RutOS, for example on the RUT200:

1. Open **Network > DNS**.
2. Under **Static addresses**, add both names with the address `192.168.1.10`.
3. Save the settings.

This only works if the station gets the Teltonika as its DNS server. If the device is a pure access point, the DNS server of your main router counts.

## Telekom Speedport

According to user reports, a Speedport always hands out itself as DNS server. Turn off its DHCP server and let AdGuard Home or Pi-hole do this job. Create the redirects there.

## Check the redirect

1. Run both commands on a computer in the same network:

```
nslookup rtupdate.wunderground.com
nslookup api.weathercloud.net
```

Both must answer with the address of Home Assistant.

2. Unplug the station for ten seconds. Until it restarts, it keeps using the old address.
3. Wait two minutes. The sensors appear in Home Assistant.

## If it does not work

- **`nslookup` shows a different address:** the computer uses another DNS server. Disconnect it from the network and connect it again. Turn off "secure DNS" in the browser and VPN programs on this computer for the test.
- **`nslookup` is right, but no values arrive:** unplug the station again. Check that it is not in the guest network.
- **It works only sometimes:** your router hands out a second DNS server, for example a public one. Remove it. Devices may use either of the two.
- **`nslookup` also shows an IPv6 address:** your DNS server passes on an answer from the internet. The tested station only uses IPv4, so this does no harm there.
