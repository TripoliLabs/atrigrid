# Installing the first gateway

The plan for putting the Dragino DLOS8N on a rooftop and testing it with one bare node
(T-Beam V1.2, no sensors). The gateway gets its internet from the building's router over
Ethernet and its power from a PoE injector.

Hand-out for the electrician, one page each:

| English | Arabic |
|---------|--------|
| [wiring-en.png](wiring-en.png) | [wiring-ar.png](wiring-ar.png) |

## What the electrician does

- **Power:** building router → PoE injector (data in) → one Cat6 cable up to the gateway.
  The injector stays indoors, in a dry place.
- **Injector:** IEEE 802.3af or 802.3at, 48 V. A "passive" 12 V or 24 V injector will not work.
- **Cable:** outdoor Cat6, 100% copper (no CCA). Unshielded (UTP) is fine. The whole run,
  router to gateway, is at most 100 m.
- **Routing:** keep the cable 10–20 cm from electrical cables, cross them at a right angle,
  never in the same pipe, and away from the solar inverter.
- **Mounting, option A (our case):** a metal pole bolted tight to the solar panel frame,
  metal on metal, with the gateway at least 1 m above the panels. The frame must be
  connected to earth: ask the solar installer.
- **Mounting, option B:** a wooden pole, with an earth wire (copper, 16 mm²) from the
  gateway bracket down to earth.
- **Water:** let the cable dip before it enters the gateway, and seal the cable gland.

We chose not to fit a surge protector for now. The earthed pole carries a strike to
earth, and the worst case is losing the gateway and the injector. Add one later if
storms prove a problem. A metal pole with no earth is worse than none.

## At home, before going

The gateway runs at home on its own power adapter, with Ethernet from the home router.

1. **Gateway settings** (web page on its WiFi hotspot, `10.130.1.1`, or the IP the router
   gave it):
   - internet (WAN): automatic (DHCP), not a fixed address, so the building's router can
     give it one;
   - LoRaWAN → Semtech UDP: the netcup server's address, port 1700;
   - frequency plan: EU868.
2. **Production ChirpStack** (netcup, through the SSH tunnel in
   [production-deployment.md](../production-deployment.md)): check it is deployed and up,
   then add the gateway (Gateway EUI is printed on it) and the node.
3. **Node keys:** the node was flashed with a DevEUI, JoinEUI and AppKey for the local
   ChirpStack. They are not in the repo. If they can be found, register the node in
   production with the same keys and no reflash. If not, create new keys in production
   and reflash ([firmware/README.md](../../firmware/README.md), "LoRaWAN keys").
4. **Test:** press reset on the node with `pio device monitor` open. The log shows
   `new OTAA join` then `uplink sent`, and ChirpStack shows the join and the uplink.
5. **Power cut:** unplug the gateway, plug it back in, and check it comes back online in
   ChirpStack by itself.
6. **Pack:** laptop (PlatformIO and `usbipd` working), node, its antenna (never power the
   node without it), USB cable, gateway. A phone hotspot lets the laptop reach ChirpStack
   on site.

## On the roof

1. The PoE injector replaces the power adapter; nothing else changes. The gateway should
   show as online in ChirpStack within a few minutes.
2. Walk the node, on the laptop over USB, to where it will be installed and press reset.
   Each reset makes it join and send at once.
3. Read the signal of that uplink in ChirpStack:

   | | RSSI | SNR |
   |---|---|---|
   | Good | better than −100 dBm | above 0 dB |
   | OK | −100 to −115 dBm | −10 to 0 dB |
   | Weak | below −115 dBm | below −10 dB |

   If it is weak, move the node higher or out of the building's shadow and try again.
   A node 10–20 m below the gateway is fine: the antenna is weakest straight down, but
   the signal to spare at that distance is large.

The bare node has no sensors, so it sends battery-only heartbeats. Ingestion does not
store those as readings, so nothing appears on the dashboard's map: check ChirpStack's
device events and the dashboard's Network page instead.

Not tested on the day: solar and battery life, real sensor readings, behaviour in rain.

## Open points

- The building's router loses power in a power cut, and the gateway loses internet with
  it. A data SIM in the gateway (it has a 4G modem) would act as a backup.
- The DLOS8N's input ratings differ between Dragino's datasheet and its manual; check the
  label before buying an injector.
