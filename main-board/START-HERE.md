# SIMB3 main board V6.0: start here when the boards arrive

Written 2026-11-17, the day the boards were ordered, for whoever opens this in two weeks having forgotten the details.

## First results, 2026-11-30 (two boards, USB power only, at home)

Flashed from a browser (Espressif esptool-js) with the single-file images in `firmware-bins/`.

- **Working on both boards:** USB flashing through the vertical USB-C, the ESP32-S3 (8 MB flash), BOOT and RESET, buzzer, port expander, switched 3.3 V rail, GNSS receiver (NMEA stream), LoRa radio on SPI, SHT40, BMP581 (835 hPa in Denver), ADS1115, top-string driver loop-back, controller receiver, battery taps, status LED. Bring-up `selftest`: board 2 gave 26 PASS, 0 FAIL.
- **Board 1 defect:** the INA226 power monitor U104 does not answer at 0x40. Board 2's does, so it is a one-off solder or part fault. Mark that board.
- **GNSS through the antenna:** 6 satellites after 70 to 95 s outdoors on board 2 (test stopped before a fix). So the SMA, antenna switch IC1 and the 50 ohm trace pass signal, and IC1 and U17 are the right way round.
- **Not yet tested:** rail voltages with a meter, battery power at 12 and 18 V, Iridium, a completed GNSS fix, the controller link, Maxbotix, LEDs, top string, pyranometers, deep sleep and sleep current, Bluetooth, and the other six boards.

## Bench results, 2026-12-01 (board 2, at the shop)

- **Power:** bench supply on MAIN, all three rails correct at 12 V and 18 V (+3.3V SW, +5V, +12V).
- **Iridium 9603N:** powers up and answers AT; model, firmware and IMEI 301434061840350 read back. Serial lines are the right way round. Signal 0 indoors: `iri csq` and `iri send` still owed outdoors.
- **First head-unit assembly (board 1, outdoors, Denver, 2026-12-02):** GNSS fix in about 35 s from cold, 6 satellites, HDOP 1.68 (39 48.886 N, 104 57.617 W). Iridium 9603N (IMEI 301434061840350): signal wandered 0 to 2 of 5; `iri send` failed its first session with MO status 32 (no network service) and **delivered on the second** (MO status 0, MOMSN 0). So the whole RF chain works: SMA, antenna switch IC1 in both positions, U.FL J14, pigtail and modem. Check the message at the delivery end.
- **9 V backup (board 1):** `batt` reads main 13.95 V and backup 8.83 V (both taps correct; they read 0 mV when off). MAIN_OK falls to 0 the moment main is removed and returns to 1 when it is restored. With main off and USB unplugged, the 9 V battery alone holds +3.3V at J106 pin 3: the backup path works. On the backup alone (main off; USB connected but outranked by the 8.8 V battery), +5V measured 4.998 V at J106 pin 1, and the 9603N powered up and answered AT (model, firmware, IMEI); the battery went from 8.79 V to 8.66 V with the modem on and idle. Still owed: one `iri send` outdoors on the 9 V backup with a meter on the battery (it should stay above about 7 V through the transmit burst), the hand-over voltage, and wake-on-main-lost.
- **Board triage:** all eight boards through `selftest`; seven clean. Board 1's INA226 U104 is dead (powered, grounded, I2C pins connected, silent at every address, even under pressure): replace it. Board 1 kept for bench use. Table: `bench-logs/README.md`.
- **Controller link:** controller board (MAC e8:f6:0a:26:73:18, bench build) on J9: 85 good frames, 0 CRC errors, controller sees 12.1 V.

## What was ordered

- **JLCPCB, 2026-11-17, about $1,300.** Ten bare boards, eight assembled on both sides. Four layers, 1.6 mm, blue. Three-day shipping; expected in the first week of December.
- **The board:** ESP32-S3 main board for the buoy head, replacing V5.1 (SAMD21). About 4.70 x 3.19 in, 240 parts.
- **Nothing has been built or tested.** Everything known about it comes from the schematic, datasheets and one independent design review.

## Buy or prepare before they arrive

1. **Modem standoffs, 5.5 mm.** The modem socket is the 3.00 mm Samtec part (SS4-10-3.00-L-D-K-TR), not V5.1's 3.50. V5.1's 6 mm standoffs will hold the connector 0.5 mm short of seated. The 5.5 mm figure was read from a poor copy of Samtec's table: **confirm it on Samtec's SS4/ST4 mated-height drawing before buying.**
2. **Coin cells** for the GNSS backup holder (6.8 mm cell, Keystone 2998 holder).
3. **A current-limited bench supply** and a 9 V lithium battery for the backup input.
4. **Printed parts:** the enclosure work around this board (board raised above the panel switch, tongue slot, hood over the buzzer and air sensors).
5. **Quick-disconnect flags** for the panel switch's 0.110 in tabs, or plan to solder.

## Bring-up priorities, in order

Each step is pointless until the one before it works. Detailed commands and pass criteria are in `docs/mainboard-v6.0/bench-checklist.md` in the `simb3-spark` repository.

1. **Unpowered checks.** No shorts from each rail to ground. Coin-cell holder polarity with a meter (outer tabs positive, centre negative by the schematic; it could not be verified from the footprint). Cut solder jumper **JP104 (WDT)** on bench boards, or the watchdog resets an unprogrammed board about once an hour.
2. **Power.** Current-limited supply on MAIN, bridge or fit the panel switch (jumper JP110 bypasses it). 3.3 V should come up alone; 5 V and 12 V stay off until firmware turns them on.
3. **Flash it.** Native USB on the vertical USB-C, BOOT and RESET buttons beside it. Fallback: the console serial pads TP103 (TX) and TP104 (RX) on the back.
4. **Iridium.** Fit a 9603N on the 5.5 mm standoffs. Test from a battery or bench supply, not USB alone (5 V sits near the bottom of the modem's range on USB).
5. **GNSS.**
6. **Controller board:** RS-485 and switched 12 V on the CONTROLLER terminal.
7. **Maxbotix (5 V), blue LEDs, battery sensing and the main-power-lost wake, pyranometers, top string.**
8. **Everything else:** air sensors, watchdog, sleep current, buzzer, Qwiic, LoRa.

## What is most likely to bite

| Risk | How it shows | Way out |
|---|---|---|
| Modem not seated (wrong standoffs) | Iridium dead or intermittent | 5.5 mm standoffs |
| Switched 3.3 V rail must be on before I2C, the port expander, or the Iridium on/off line | Nothing on I2C answers; modem antenna path dead | Firmware order (the bring-up firmware enforces it) |
| 3.3 V regulator in its low-power mode cannot start the ESP32 or loads | Resets when a rail turns on | Jumper JP101 (NO SLEEP); firmware raises REG_SLEEP first |
| Vertical USB-C footprint never fitted to a real part | Cannot flash over USB | Console pads TP103/TP104 |
| Antenna switch IC1 or GNSS receiver U17 placed 180 degrees out (both were turned late; the preview could not show pin 1 clearly) | No GPS, no Iridium signal | Lift and turn with hot air |
| Backup takes over at the wrong main voltage (calculated 7.6 to 9.4 V) | Backup drains, or no hand-over | Jumper JP102 bypasses the reserve switch |
| GNSS status LED loads a start-up pin on the u-blox (V5.1 has the same circuit and works) | GNSS silent at start-up | Lift LED D6 |
| Blue LEDs dim | Dim | Change R157 (47 ohm sets about 40 mA for the pair); the transistor is already the logic-level part |

Things that must not be conformal coated: the humidity sensor, the barometer, the buzzer.

## Decisions made on order day, and why

- **ESP32-S3 in the head, not the tube.** V5.1 plus the controller board covers near-term builds, so there was room for a bigger step.
- **No switch window.** The board sits above the panel switch; wires go round the edge.
- **Front terminals** (MAXBOTIX, LED, SWITCH) set in from the front edge with low parts in front of them; nothing tall in the wire path.
- **Blue LEDs:** two in parallel, 5 V through one resistor, PWM from GPIO15 so they can fade. The 5 V rail must be on to light them.
- **Buzzer** under the tongue, outside the housing, facing down. Passive piezo, loudest near 4 kHz.
- **Qwiic connector** on the front edge for add-on I2C devices, on the switched 3.3 V rail.
- **Only four test pads** (console TX/RX and two spare expander pins). Rule: no test pad for a net already reachable on an exposed pad or connector. Where to probe each removed net is in `docs/schematic-notes.md` section 6.10.
- **Modem socket 3.00 mm** because JLCPCB had nine in stock and Iridium's guide names it.
- **Design-review changes taken:** logic-level LED and buzzer transistors; slow-start capacitors on two power switches.
- **Controller link stays one-way** (decided 2026-11-18): the main board powers the controller board and listens; the controller board only talks. Both boards are hard-wired that way. Two-way would need changes on both boards and a 6-way terminal; the umbilical's six spare conductors already allow for it.
- **Not done, on purpose:** six layers; pyranometers moved to a Qwiic adapter; cellular or Iridium 9704 modem (connector and jumpers reserved only).

## Where everything is

Hardware lives in this folder (Dropbox, with the other PCB projects). Spark firmware lives in its own git repository, `~/code/cryosphere/simb3-spark`. The link between them is the name: hardware **V6.0** here, build targets named for V6.0 there, and `docs/firmware-handoff.md` here is the contract the firmware is written against.

| What | Where |
|---|---|
| This project (KiCad files exactly as ordered, scripts, docs) | this folder; see `README.md` |
| Files sent to JLCPCB | `Fabrication/` |
| Firmware hand-off: pin map, the 22 firmware rules, bench tests | `docs/firmware-handoff.md` |
| Full design notes and open questions | `docs/schematic-notes.md` |
| Independent pre-order review (7 findings, none blocking) | `docs/pre-order-review.md` |
| **Wiring diagrams** (umbilical, power, sensors, antennas, bench), seven printable sheets | `docs/wiring/wiring.html`, sheets `docs/wiring/sheet-A.png` to `sheet-F.png`, one row per wire in `docs/wiring/wiring-table.md` |
| Schematic PDF | `docs/simb3-main-board-v6.0-schematic.pdf` |
| STEP model | `docs/cad/` |
| **SIMB3 Spark firmware** (main board V6.0 and controller board): bring-up builds, bench procedure, wiring sheets | `~/code/cryosphere/simb3-spark` (git repository created 2026-11-18; start with its `README.md`) |
| SAMD21 firmware for main board V5.1 and earlier, for reference | `~/code/cryosphere/simb3-embedded-code` |
| The autorouter | `~/code/cryosphere/board-router` |

## Open on order day

- Umbilical: ONE cable, hull to head, Tensility 30-00531 (DigiKey 839-30-00531-ND), six wires: RED battery +, BLACK battery -, ORANGE controller +12 V, BROWN controller ground, GREEN A, BLUE B; four spares cut back. The controller board gets no separate ground wire to battery minus in the hull. At the pack the umbilical ends in a female 2-position Molex that plugs onto the pack's male one, no fuse (decided 2026-11-18); it is Mini-Fit Jr (housing 39-01-2020) and black goes in the cavity next to the latch, the house convention. Meter the pack before crimping to confirm it follows the convention. Crimp sockets: Molex 39-00-0046 (reel) or 39-00-0047 (loose). The controller board is `simb3-spark-aux-board-v0`, not the empty `temp-string-controller-pcb-v0` folder.
- Top-string A and B are on opposite pins on the controller board's string terminal and on this board's TOP STRING terminal.

- Sleep current (about 15 uA estimated, against about 1 mA estimated on V5.1) is unmeasured on both boards. Joulescope both.
- The 50 ohm antenna traces assume JLCPCB's standard 7628 four-layer stack-up, which was left on "no requirement" at order time. Check the production file they sent back, if one was requested.
- The board-router repository had uncommitted changes on order day (the router improvements that routed this board). Make sure they were committed before relying on it again.
- **Next revision (from the 2026-12 bench work):** ship JP3 (OW/485) bridged for **RS-485** (2-3), since most strings will be RS-485 string boards, and fix its silkscreen, which reads opposite to its pads. Give the PYRANOMETER inputs a ground reference (a GND screw and a resistor from each negative input to ground). Consider an RS-485 default for the `top_string_bus` setting to match.
- Name on the silkscreen is `SIMB3 MAIN V6.0` (top) and `SIMB3 MAIN BOARD V6.0` (back). Cameron said this is not his usual form; fix the text in `tools/silk.py` for the next revision.
