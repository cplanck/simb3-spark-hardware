# Feasibility study: Iridium Certus 9704 as an alternative to the 9603 on SIMB3 main board V6.0

Research only, 2026-11-17. Nothing in the schematic was changed. Figures come from the pages cited in
square brackets (list in section 9), opened on that date. Anything I could not open or that the page did
not state is marked UNVERIFIED. Estimates of mine are marked "estimate".

## 1. Short answer

**Feasible, as an either/or alternative to the 9603, on a cable, with one extra header pin.**

- The Ground Control RockBLOCK 9704 (SMA version) is the only carrier found that a small company can buy
  off the shelf, that exposes the modem's own serial port, and that fits the head pocket.
- The +5V switched rail is more than enough: the RockBLOCK takes 4.0 to 5.3 V at 0.5 A maximum and supplies
  its own transmit bursts from on-board supercapacitors.
- The six-pin add-on header J106 is **one signal short**. The RockBLOCK needs a "booted" status line back
  to the MCU; its documentation says ignoring that handshake may damage the module. Since the board is not
  laid out yet, widening J106 from 6 to 8 pins costs nothing.
- Three things could still stop it, and none is a board-design matter: a published **cold-temperature
  problem** with some 9704 modules, the **energy cost of charging the supercapacitors** before every
  message, and an installation rule against **other transmitters in the same housing** (the board has LoRa).
- Firmware and back end both change: no AT commands, a JSON protocol at 230400 baud, and messages arrive
  in Ground Control's Cloudloop rather than by SBD delivery.

## 2. Carriers for the 9704

| Carrier | Price, availability | Size, mounting | Host interface | Suitable? |
|---|---|---|---|---|
| **RockBLOCK 9704 SMA** (Ground Control; SparkFun WRL-29226) | $279.95 at SparkFun; the page shows both "In stock" and "Backorder" `[SF-SMA]` | 48 x 52 x 16 mm, under 35 g. No screw holes: "notched edge for slot-mounting", or Ground Control's mounting-box accessory `[GC-SPEC]` `[GC-INST]` | 3.3 V UART wired **directly** to the modem (Iridium's JSPR protocol), 16-pin 0.1 in header, or USB-C | **Yes. The one to plan for.** |
| RockBLOCK 9704 Patch | $274.95, in stock at SparkFun `[SF-ANT]`. Ground Control store about $299, sold out (search snippet, UNVERIFIED) | 72 x 72 mm (95 mm with cable exit) x 16.5 mm, 4 mm holes `[GC-SPEC]` | Same as SMA | No: too wide for most of the pocket, and its patch antenna would be inside the head |
| RockBLOCK Plus 9704 | Not on the page | IP68 sealed unit with its own antenna and a u-blox MAX-M10S; dimensions not on the page `[GC-PLUS]` | Two RS-232 ports (modem at 230400, GNSS at 9600) on an 8-core cable, 7 to 30 V supply | Possible as an external "antenna unit", but needs RS-232 drivers and a pack-voltage feed the main board does not have. Not pursued |
| RockBLOCK Pro OEM | Not on the page | 104 x 65 x 29 mm, 108 g `[GC-OEM]` | **Wrapped**: RS-232 or RS-485, Ground Control's own serial API, on-board processor and GNSS; 5 to 30 V; sleep under 75 mW | No: too big, too hungry in sleep |
| Blues Starnote for Iridium | Not on the page | 42 x 42 mm M.2 card `[BLUES]` | **Wrapped**: only works behind a Blues Notecard on a Notecarrier XI; host talks to the Notecard over I2C | No: needs two more boards; 10 kB out, 340 bytes in |
| Iridium Certus 9704 Developer Kit | $499 (search results; store page refused my request, UNVERIFIED) | Arduino-style "Launch Pad" board | Development board | No: reported as "not approved for commercial deployment" (UNVERIFIED) |
| Bare 9704 module | Listed at $176 by one reseller (search snippet only, UNVERIFIED); MetOcean sells on quote `[MET]` | 42.0 x 31.5 x 3.9 mm LGA, 9.7 g `[IR-UG]` | 3.5 to 4.5 V, 1.8 or 3.3 V logic | Out of scope (owner cannot buy it). Needs a controlled-impedance RF layout and its own power stage |

"Or equivalent" therefore means, today, the RockBLOCK 9704 SMA. The other 9704 products either wrap the
modem behind their own processor or do not fit.

## 3. Electrical comparison

9603 figures are from design-power.md section 6.2 (Iridium 9603 Developer's Guide). RockBLOCK figures are
from `[GC-HW]`, `[GC-SPEC]` and `[GC-PWR]`.

| Point | 9603 (today) | RockBLOCK 9704 SMA | V6.0 provides | Enough? |
|---|---|---|---|---|
| Supply | 5.0 V +/- 0.2 V (9603N +/- 0.5 V) | V_IN+ 4.0 to 5.3 V; or V_BATT 3.6 to 4.5 V (no reverse protection) | +5V switched, about 4.85 to 5.15 V | **Yes** |
| Peak current from the rail | 1.3 to 1.5 A for 8.3 ms | 0.5 A maximum; supercap charge limited to about 460 mA. Bursts come from the supercapacitors | Designed for 2 A | **Yes, with a large margin** |
| Burst profile at the modem | 8.3 ms bursts | 8.27 ms burst every 90 ms `[IR-UG]`; peak current not published | n/a | n/a |
| Bulk capacitance on the host | 470 uF + 100 uF at the socket | None asked for | Present anyway | Yes |
| Start-up time | Seconds | About **40 s** from V_IN+ (charging supercaps), about 25 s from V_BATT | | Firmware |
| Transmit / idle / sleep power | 0.73 W average / 0.17 W / off | 1.4 W / 60 mW (85 mW with GNSS pass-through) / under 5 mW with LEDs cut | | See section 5 |
| Logic levels | 3.3 V | Inputs: high 2.0 to 3.6 V, low under 0.4 V. Outputs: 2.9 to 3.4 V | 3.3 V GPIO | **Yes** |
| UART | 19200 baud, AT commands | **230400** baud, 8N1 (framing stated for the Plus version), no flow-control lines on the header | ESP32 UART, 100 ohm series on RX | **Yes** (firmware) |
| Power control | On/off pin, high = on | I_EN, high = run, with pull-up to the input supply and 10k in series | Pin 6: IRI_ONOFF (2.5k to GND, so held off by default) or ADDON_EN | **Yes** |
| Boot status | None needed | **I_BTD** output, high = booted. Start-up and shut-down must wait on it | **Nothing** | **No: one input missing** |
| Other lines | Network available, ring (not used) | /P_EN (supercap charge enable), GPS_EN (GNSS pass-through), XMT_G (transmitting), wake in/out, RF sync. All may be left open | Nothing | Optional: one spare output is worth having |
| Connector | Samtec board-to-board socket | 16-pin 0.1 in male header (single or double row not stated: UNVERIFIED), USB-C, U.FL (GNSS out), SMA | 1x6 0.1 in header | Cable needed either way |
| Antenna | Board SMA through the PE4259 switch | **Its own SMA**. Certified only with Maxtena 100-00003-02 (ACC-HELANT-9704), cable loss 0 to 0.5 dB, 1 m LMR240 maximum `[GC-ANT]` | Board SMA is not used | See below |
| GNSS | Separate MAX-M10S sharing the antenna through the switch | No receiver. A gated U.FL output passes the antenna signal to an external receiver; tested with a MAX-M10S; costs about 25 mW and needs the RockBLOCK powered | MAX-M10S, U.FL J14 | See below |

Pinout of the 16-pin header `[GC-HW]`: 1 GND, 2 I_SYN, 3 I_EN, 4 GND, 5 GPS_EN, 6 /P_EN, 7 I_BTD, 8 XMT_G,
9 I_WK_I, 10 GND, 11 I_WK_O, 12 V_BATT, 13 TXD (out), 14 RXD (in), 15 V_IN+, 16 V_IN-. (One search summary
gave pin 4 as an analogue supercap-voltage output; the hardware page as I read it says GND. Check the
drawing before making a harness.)

**What is missing on J106, exactly:**

1. **One MCU input for I_BTD.** The documented sequence is: inputs low or high-impedance, apply power,
   raise I_EN, wait for I_BTD high, then start the UART. To stop: stop talking, lower I_EN, wait for I_BTD
   low, then remove power. "Skipping this may damage the module."
2. Nothing else is required. A second spare output (for /P_EN or GPS_EN) is optional.
3. Pin 3 (+3.3V always on) is not used by the RockBLOCK.

**Two rules the firmware must respect, which the hardware can make easier:**

- No voltage on the RockBLOCK's inputs while it is not booted. A UART TX pin idles high, so the MCU must
  hold TX low or floating until I_BTD rises. In the alternate jumper position the TX pin is GPIO43, which
  prints the ROM boot log at every reset whether or not the modem is powered: a poor choice for this modem.
- Do not connect USB-C and the 16-pin serial lines at the same time (shared port, may damage the unit).

**Antenna and GNSS.** With a RockBLOCK the buoy antenna screws into the RockBLOCK, not the main board, so
the MAX-M10S loses its antenna unless (a) the RockBLOCK's U.FL pass-through is cabled to the main board, or
(b) GNSS gets its own antenna. Option (a) only works while the +5V rail is up and the RockBLOCK has power,
so every GNSS fix would also pay for the modem's start-up. I did not confirm from schematic-notes.md whether
J14 can feed the MAX-M10S directly with the PE4259 out of the path; that needs a look at the GNSS sheet.
The existing SIMB3 antenna is not Ground Control's certified antenna; what that means for network approval
is an open question (Blues states that changing the antenna can lead Iridium to block a device `[BLUES]`).

## 4. Protocol, firmware and service

| Topic | 9603 / SBD | 9704 / IMT |
|---|---|---|
| Serial protocol | AT commands, 19200 baud | JSPR: JSON documents over the UART at 230400 baud `[GC-LIB]` |
| Message size | 340 bytes out, 270 in | Up to 100 kB each way; minimum billed 25 bytes `[GC-PRICE]` |
| Addressing | One mailbox per modem | Every message goes through a numbered **topic**, provisioned by the airtime provider. Ground Control's default is the Cloudloop "RAW" topic, 244 |
| First use | Works once activated | New or changed provisioning needs 10 to 30 minutes with a good sky view |
| Session | Roughly 10 to 20 s | Ramp-up 5 to 12 s, then data at 4.8 kbps; small messages typically under 10 s end to end `[GC-IMT]` |
| Delivery | E-mail or direct IP to your server | Lands in Ground Control's Cloudloop; pulled by API or forwarded to your system `[GC-IMT]` |

**Library.** Ground Control publishes an MIT-licensed C library (also Python) at
`github.com/rock7/RockBLOCK-9704` `[GC-LIB]`. It supports Arduino and lists the Arduino Nano ESP32 (an
ESP32-S3) as tested. Points for the port:

- Default build holds two 100 kB buffers (about 230 kB RAM). `IMT_PAYLOAD_SIZE` shrinks this; set to 100
  bytes it needs about 20 kB. The WROOM-1-N8 has no extra RAM, so size the buffer to the buoy's message.
- Messages over 1447 bytes are sent in segments, each due within 300 ms of the modem asking. Do not block
  the UART task during a send.
- A blocking send can take about 2 minutes; an asynchronous API with `rbPoll()` exists.
- The library's power-pin handling is written for Linux GPIO; on the ESP32 the I_EN / I_BTD sequence is
  the firmware's job.
- Iridium's own JSPR specification was not found in public; the library source is the practical reference.

**Airtime (Ground Control, USD, excluding tax) `[GC-PRICE]`.**

| Plan | Monthly | Data | Notes |
|---|---|---|---|
| Prepaid | $15.00 | Packs: 64 kB $29 ($0.45/kB), 512 kB $210, 2 MB $760 | Packs last 12 months, pooled across devices, 25-byte minimum per session |
| Post-paid 0 kB | $17.00 | $0.50 per kB | 3-month commitment |
| Post-paid 50 kB | $25.00 | 50 kB, then $0.50/kB | |
| Post-paid 250 kB | $34.00 | 250 kB, then $0.30/kB | |
| Post-paid 500 kB | $42.00 | 500 kB, then $0.30/kB | |

Ground Control's own guidance: IMT is cheaper than SBD above about 10 kB per month, SBD is cheaper below.
Example (my assumption of 300 bytes hourly): 216 kB per month, so the $34 plan. SBD prices were not on the
pages I opened; compare against the owner's current SBD bill.

## 5. Power and energy per message

| | 9603 | RockBLOCK 9704 |
|---|---|---|
| Rail current | 1.3 to 1.5 A pulses, 145 mA average in transmit, 34 mA idle | Under 0.5 A, flat |
| Energy for one short message | About 5 to 15 J (estimate: 20 s at 0.17 to 0.73 W) | Transmit and idle part: about 5 to 20 J (estimate: 10 to 15 s near 1.4 W plus boot). **Plus the supercap charge**, up to about 90 J if the 460 mA limit is held for the full 40 s (upper bound, estimate) |
| Between messages | Rail off: zero | Rail off: zero, but the supercaps then recharge next time. Left on in sleep: under 5 mW, which is about 0.3 mA at 18 V, many times the board's sleep target |
| On the 9 V backup cell | Must deliver the 1.3 to 1.5 A pulses (open bench question 3 in requirements.md) | About 0.3 A from the cell for 40 s. Much easier on a cold lithium 9 V |

Not published anywhere I found, and needing a bench measurement: the supercapacitor value and the real
charge energy; how long the supercaps hold charge with the rail off (if hours, hourly messages cost far
less); energy per message at realistic message sizes; behaviour at -40 C; peak current if the supercaps are
removed (Ground Control documents a "direct battery" modification on board revision 2B and later, fed at
3.6 to 4.5 V through a separate two-pin connector).

Plainly: per message the RockBLOCK may use several times the energy of the 9603 unless the supercaps stay
charged between messages. This is the main technical unknown, and a Joulescope settles it in an afternoon.

## 6. Mechanical

Pocket: about 132 mm long, 82.5 mm wide tapering to 58 mm, 44 mm deep.

- RockBLOCK 9704 SMA, 48 x 52 x 16 mm: fits in plan anywhere in the pocket, including the narrow end
  (52 mm across leaves 3 mm each side there; better placed toward the wide end).
- It cannot sit beside the main board if the board fills the pocket floor, so it goes **above** the board:
  board, standoffs, RockBLOCK, with the SMA lead and the 16-way cable leaving sideways. 44 mm of depth looks
  sufficient but must be checked in the 3D model against the tallest parts (inductors, 470 uF capacitor,
  terminals, the 9603 socket if still fitted).
- No screw holes on the SMA version. It needs a small printed or machined cradle that grips the notched
  edges, fixed to the main board's M3 holes or to the head.
- Connection is by cable, not a direct plug: the RockBLOCK has a 16-pin header and J106 is a different
  size. A 100 mm harness with crimp housings on both ends is the plain answer.
- The coax from the RockBLOCK's SMA to the bulkhead must stay within 0.5 dB total loss for the certified
  configuration.

## 7. Recommendation

### Cheap provisions, ranked by value for cost

| # | Provision | Cost | Why |
|---|---|---|---|
| 1 | **Widen J106 to 1x8. Pin 7: BOOTED input** to a spare MCU pin (GPIO6 or GPIO15, not GPIO45), 100k to GND and a series resistor | One pin, two resistors | Without it the documented start-up and shut-down handshake cannot be done. This is the only real gap |
| 2 | **Pin 8: one spare output** from the expander (P10 to P17 are free) | One pin | Drives /P_EN (hold off supercap charging) or GPS_EN if the bench shows either is useful |
| 3 | **Point the alternate UART jumpers at the second spare UART (GPIO40 / GPIO9) instead of GPIO43 / GPIO44** | Net change only | GPIO43 prints the boot log into an unpowered modem input, which the RockBLOCK forbids; this also keeps USB_PRESENT on GPIO44 |
| 4 | Series resistor footprint (0 ohm fitted) on the header TX line | One 0603 | Lets a current-limiting value be fitted if firmware cannot guarantee TX stays low before boot |
| 5 | Keep a clear zone of about 55 x 60 mm over low parts, near two M3 holes, for the cradle | Placement only | Avoids discovering at layout that the tallest parts sit where the RockBLOCK must go |
| 6 | A way to feed the MAX-M10S from the U.FL alone, bypassing the antenna switch (check what J14 already does) | Possibly nothing; at most one 0 ohm option | Needed only if GNSS is to share the RockBLOCK's antenna. Lower value: a separate GNSS antenna avoids it |

The +5V rail needs no change. Its voltage, current, soft start and bulk capacitors all suit the RockBLOCK
as they are. Keep the rule that nothing is hot-plugged into a live +5V rail.

### Mistakes to avoid baking in now

- A footprint for the bare 9704 module. It cannot be bought, needs 3.5 to 4.5 V, and Iridium's layout rules
  tie the modular approval to a specific RF track and connector.
- A RockBLOCK-specific 16-pin connector or mounting holes on the main board. Ground Control's pages say
  the design "may change without notice" and already mention board revisions.
- A dedicated 3.7 V or 4.2 V rail for V_BATT or the direct-battery modification. Wait for the bench result.
- Removing or rearranging the 9603 socket, the antenna switch or the SMA to suit the 9704.
- Relying on the RockBLOCK's GNSS pass-through as the only GNSS antenna path.

### Both modems fitted together

Electrically possible on V6.0 with the alternate jumpers and item 3 above, and useful on the bench for a
side-by-side trial. Not worth supporting in the field:

- Each modem needs its own antenna (or another RF switch); the 9704 cannot share the board's switched SMA.
- Both hang on the one +5V rail, so each is powered whenever the other is, wasting the 9603's idle current
  or the RockBLOCK's supercap charge.
- Ground Control's installation page says no other transmitter may share the housing with the RockBLOCK
  9704 `[GC-INST]`. A 9603 beside it breaks that rule. So, read strictly, does the board's LoRa radio:
  that needs an answer from Ground Control whichever way the modem question goes.

Treat the two as alternatives chosen at build time: 9603 on its socket, or RockBLOCK on J106 with the 9603
left off.

## 8. Open questions and what settles them

| # | Question | How to settle |
|---|---|---|
| 1 | **Cold.** MetOcean's 9704 page carries an advisory that "certain" 9704 modules do not operate reliably "near or below 0 C", with cold-rated replacements expected March to May 2026 `[MET]`. The module's stated range is -40 to +85 C. Are RockBLOCKs on sale now built with the fixed modules? | Ask Ground Control in writing, with a date code. Then a freezer test to -40 C. This decides whether the idea is worth any more effort for an ice buoy |
| 2 | Energy per message including supercap charging, and how long the supercaps hold charge with the rail off | Buy one RockBLOCK 9704 SMA and an airtime plan; Joulescope on the +5V feed |
| 3 | Does the LoRa transmitter in the same housing void the RockBLOCK's certified installation? | Ask Ground Control |
| 4 | Can the existing buoy antenna and cable be used, or only the Maxtena helical within 0.5 dB? | Ask Ground Control; measure the present cable loss at 1.62 GHz |
| 5 | GNSS antenna: pass-through from the RockBLOCK, or a separate antenna? | Decide after question 2 (pass-through needs the modem powered) |
| 6 | Is delivery through Cloudloop acceptable, or is another IMT provider with direct delivery wanted? Other providers were not surveyed | Owner decision; quote from the current SBD provider |
| 7 | Monthly data volume, which decides whether IMT is cheaper than SBD (break-even about 10 kB per month per Ground Control) | From current message sizes and rates |
| 8 | Header details: single or double row, and pin 4's function | Dimensional drawing on `[GC-HW]`, or the part in hand |
| 9 | Stack height in the pocket and the cradle design | 3D check against the head model once the board outline is fixed |
| 10 | Start-up from the 9 V backup cell at low temperature (0.3 A for 40 s instead of 1.5 A pulses) | Bench, alongside requirements.md open item 3 |

Not verified in this study: the 9704's peak supply current, the JSPR specification itself, the Ground
Control store price and stock (the store refused my requests), the developer kit's terms, the bare-module
reseller listing, and Iridium's own product page (refused). The Iridium user-guide figures were read from
a third-party copy of document IRDM-5202-UDOC-005 v2.0, in which units were missing from several tables.

## 9. Sources

- `[GC-HW]` https://docs.groundcontrol.com/iot/rockblock-9704/hardware (reviewed by them 2025-06-30)
- `[GC-SPEC]` https://docs.groundcontrol.com/iot/rockblock-9704/specification
- `[GC-PWR]` https://docs.groundcontrol.com/Power/Compare
- `[GC-INST]` https://docs.groundcontrol.com/iot/rockblock-9704/installation
- `[GC-ANT]` https://docs.groundcontrol.com/iot/rockblock-9704/antenna
- `[GC-IMT]` https://docs.groundcontrol.com/iot/rockblock-9704/imt
- `[GC-PLUS]` https://docs.groundcontrol.com/iot/rockblock-9704/rb-plus-9704
- `[GC-OEM]` https://www.groundcontrol.com/product/rockblock-pro-oem/
- `[GC-PRICE]` https://groundcontrol.com/products/iridium-messaging-transport-imt-pricing/
- `[GC-LIB]` https://github.com/rock7/RockBLOCK-9704
- Product page: https://www.groundcontrol.com/product/rockblock-9704/
- `[SF-SMA]` https://www.sparkfun.com/rockblock-9704-sma.html
- `[SF-ANT]` https://www.sparkfun.com/rockblock-9704-patch-antenna.html
- `[BLUES]` https://dev.blues.io/datasheets/starnote-datasheet/starnote-for-iridium/
- `[MET]` https://metocean.com/products/9704-transceiver/
- `[IR-UG]` Iridium 9704 User Guide IRDM-5202-UDOC-005 v2.0, third-party copy:
  https://manuals.plus/iridium/9704-satellite-iot-developer-kit-manual.pdf
- 9603 figures: design-power.md section 6.2. Header and pins: schematic-notes.md section 6.4.
