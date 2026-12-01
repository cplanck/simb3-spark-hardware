# ERC notes and review checklist

Run 2026-11-04 with KiCad 9.0.4: `kicad-cli sch erc --severity-all`.

## ERC result: 0 errors, 0 warnings

## Other checks run

- **Netlist:** an independent script tested the exported netlist against the checklist below. All netlist checks passed.
- **Footprints:** all 68 load, and every symbol pin has a matching pad.
- **Schematic to PCB parity:** 0 issues from `kicad-cli pcb drc --schematic-parity`.
- **PCB DRC:** no courtyard overlaps or copper-to-edge violations. Remaining: unrouted nets, 8 hole-clearance flags from the SKRTLAE010 land pattern (see parts.md risk 5), and 6 cosmetic silkscreen flags.

## Review checklist

Status key: Pass means checked in the netlist or by calculation. Assumed and Not done are explained on the line.

| Item | Status | Evidence |
|---|---|---|
| GPIO8 high, GPIO9 high at reset, nothing driving them; GPIO2 free | Pass | R8 and R7 pull-ups. GPIO8 net is U2 and R8 only. GPIO9 adds only SW2. GPIO2 has only R9 (added). |
| No peripheral on GPIO18/19; D+ is GPIO19 | Pass | Nets carry only U2, J2, U4. |
| EN has 10k / 1 µF; 3V3 has 10 µF + 0.1 µF | Pass for values | R6, C9, C7, C8. "Within a few mm" is a layout job, noted on the sheet. |
| Feedback gives 3.3 V; inductor matches table | Pass | 0.768 V x (1 + 33k/10k) = 3.30 V. TI table 7-2: 3.3 µH, 20 to 68 µF. Fitted 2 x 22 µF, Isat 3.6 A vs 1.68 A peak. |
| Every IC VCC has 0.1 µF | Pass | U1 C3, U2 C8, U3 C11 and C12, U4 C10. DNP: U5 C13 and C14, U6 C15. U7 has C17 (populated). |
| DE and /RE high, RO floating, Y/Z to cable | Pass | U3 pins 3 and 4 on +3.3V. Pin 2 unconnected. Pins 9 and 10 to J1. |
| Cable connector matches main board pin for pin | **Assumed** | J1 is the same Molex header as main board v5.1 J9: 1 = 12V, 2 = GND, 3 = B, 4 = A, with Y to A and Z to B. Holds only for a straight 1:1 cable. Confirm the real cable. |
| 120 Ω across pair; TVS both lines to GND | Pass | R13, D3. |
| Sounder VCC on 12 V; TX protected | Pass | J3 pin 1 on +12V. R14 = 10k in series, D4 clamps GPIO20 to +3.3V. R15 stays DNP. |
| 12 V sense under 2.5 V at 16 V | Pass after fix | 16 x 18 / 118 = 2.44 V. The handoff's 33k would give 3.97 V. |
| FET orientation | Pass | Q1 drain to VIN_RAW, source to +12V, body diode blocks reverse. |
| Antenna keep-out on MCU sheet and PCB | Pass | Sheet note, PCB comment text, and a keep-out zone in the footprint. |
| ERC zero errors, warnings listed | Pass | 0 errors, 0 warnings. |
| No part out of stock at LCSC, date recorded | **Exception** | C14663 shows 0 at LCSC retail, about 37.5 million at JLCPCB. C15269 has no LCSC data, 21,889 at JLCPCB. Details in [bom.md](bom.md). |
| `idf.py build`; host NMEA tests | Not done | Firmware has not been started. |

## Main-board findings

These come from main board v5.1 and differ from the handoff or affect bring-up. Nothing on the main board was changed.

1. **Transceiver enable wiring differs from the handoff.** On U3, /RE is on ~ENABLE_12V and DE is on its inverse through U5, so they are not tied together. With 12 V on, the driver is enabled but Y and Z are unconnected, so the main board still cannot transmit. The node design is unaffected.
2. **SERIAL_2_IN is shared.** U3, U15, U19 and the Maxbotix path (through R4) all connect to it. U15 and U19 have enables pulled low, which turns their receivers on unless firmware drives them high. Check for contention at bring-up if the depth stream looks corrupted.
3. **The SEN0599 needs water.** DFRobot's documentation says it must be in water to return data, and it outputs 0 otherwise. Plan bench tests around that.

## Parked for firmware

The newest sounder code found is `SIMB3_BRAIN_V4` (2023), which may not be what runs on v5.1. It parses `$SDDPT` and `$SDMTW` but not `$SDDBT`. It stops reading only when depth and water temperature are both non-zero, otherwise it waits out a 20 s timeout. `$SDDPT` also needs all three fields, or its parser reads past the end of the sentence. None of this changes the board unless you decide to add a real water temperature sensor, which would need a connector added before layout.

## Board setup and routing

- First-pass autorouted with a custom script. DRC: 0 errors, 0 unconnected. 2 silkscreen warnings remain at J5. All SMD reference labels are visible; a few are 0.8 mm text to fit.
- Not reviewed by a person yet, and DRC does not check electrical quality. Check the buck loop and USB before ordering.
- 2 layers, GND pours on top and bottom, stitched with vias.
- Net classes: Power (+12V, +3.3V, GND, VIN_RAW, +3V3_BUCK, BUCK_SW) 0.5 mm track, 0.15 mm clearance, 0.8/0.4 mm via. USB (USB_D_P, USB_D_N) 0.2 mm track, 0.15 mm clearance, 0.2 mm gap, 0.5/0.25 mm via. Default 0.2 mm track, 0.15 mm clearance, 0.6/0.3 mm via.
- Board minimums: 0.15 mm track and clearance, 0.45/0.25 mm via, 0.2 mm hole clearance, 0.45 mm hole to hole, 0.3 mm copper to edge. Confirm against the fab's limits.
- buoy-node.kicad_dru holds one scoped exception: SKRTLAE010's own locating holes sit about 0.10 mm from its pads. This is not resolved; see parts.md risk 5.
- USB D+ and D- are not length matched as a pair, routed by the autorouter.
- Vias are kept off SMD pads by rule, relaxed only for nets that could not otherwise connect. Remaining overlaps need rework before ordering: U3.14, U3.5, U8.5, C12.1, U2.20, U2.21, U2.8, TP6 (hole on pad); R18.1, R20.1, C14.1, R12.2 (edge touches).

## Labels

- Front: RESET, BOOT, USB, W1 LOW, W2, W3 HIGH, wire names at J3 and J5, pin list at J1, net names on test pads.
- Back-side legend: full wiring and flashing steps. SEN0599 colours are from DFRobot's wiki.

## Leak probes

- W1 = J4 = GPIO1, W2 = J6 = GPIO3, W3 = J7 = GPIO4, each read on ADC1. Blue Robotics SOS probes (12 in: BR-100487) plug straight in.
- Mount the lowest probe on W1 so firmware can report rising water. **Not bench tested:** see parts.md risk 8.

## Before layout

- Firmware note: `$PBUOY` temperature now comes from the SHT40. Pressure stays an empty field unless a sensor is added at J5.
- Confirm the SHT40 pinout and keep it clear of conformal coat (parts.md risk 6).

- Confirm the cable wiring. The Tudi transceiver pinout is checked against its datasheet (parts.md risk 1).
- Check the L1 land pattern.
- Board is 66 mm (2.6 in) round with a flat for the antenna. Confirm the 58 mm M3 hole circle against the enclosure.
- Confirm the J1 inset with a real mating plug (parts.md risk 4).
- J6 (Tag-Connect) was removed at your request: the board will not be potted for now and USB-C is the programming path. UART0 stays on TP4 and TP5.
- The PCB is placed, not routed, see [board-arrangement-3d.png](board-arrangement-3d.png). Clusters are PCB groups (Ctrl+U to ungroup).
- The sheets use short stubs and net labels rather than drawn wires. They are electrically checked but can be tidied by hand.
