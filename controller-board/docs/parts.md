# Buoy node part selection

Checked 2026-11-04 against the JLCPCB parts API and LCSC. Full list with prices is in [bom.md](bom.md).

## Key parts

| Block | Part | LCSC | Library | JLC stock | Why |
|---|---|---|---|---|---|
| Buck | TPS562201DDCR | C90061 | Extended | 536,217 | Far better stock than AP63203WU-7 (114) or MP2315GJ-Z (880). TI gives the 3.3 V design directly. See margin note below. |
| Inductor | SWPA4030S3R3MT, 3.3 µH | C15269 | Extended | 21,889 | Value from TI table 7-2. Isat 3.6 A against a 1.68 A peak at 16 V in, 1 A out. |
| MCU | ESP32-C3-MINI-1-N4 | C2838502 | Extended | 19,208 | Specified. Symbol and footprint are Espressif's official ones. |
| Transceiver | MAX3491ESD-TUDI | C53286104 | Extended | 2,422 | Genuine MAX3491ESD+ is out of stock. See risk below. |
| USB-C | HRO TYPE-C-31-M-12 | C165948 | Extended | 159,104 | 16-pin USB 2.0, footprint in the KiCad library. |
| USB ESD | USBLC6-2SC6 | C7519 | Extended | 44,678 | Specified. |
| RS-485 TVS | PSM712-LF-T7 | C32677 | **Basic** | 119,733 | SM712 equivalent in the Basic library. |
| Reverse FET | AO3401A | C15127 | **Basic** | 1,637,792 | Specified. |
| Vgs clamp | BZT52C10, 10 V | C173431 | Extended | 269,942 | 10 V instead of the handoff's 12 V. See below. |
| Bulk cap | Samyoung MVK 47 µF 25 V | C165624 | Extended | 2,470 | Electrolytic on purpose: its ESR damps cable ringing at hot-plug. |
| Main board cable | Molex 26013115 Mini-Fit Jr, right angle | C587080 | Extended | 2,799 | Same part as main board J9. |
| Sounder TX clamp (D4), USB power (D5) | 1N5819WS, Schottky | C191023 | **Basic** | 3,088,618 | With R14 = 10k, keeps GPIO20 in spec if the sounder TX is 5 V. |
| Sounder, I2C (J3, J5) | Phoenix MPT 0,5/4-2,54 (1725672), screw | C3816889 | Extended | 557 | Raw wire, 2.54 mm pitch, exact KiCad footprint and 3D model. |
| Leak probes (J4, J6, J7) | JST SM02B-GHS-TB, side entry | C189893 | Extended | 11,042 | Blue Robotics SOS probes plug straight in. Side entry because a board sits directly above. |
| Leak probe ESD | SRV05-4 | C13612 | Extended | 68,566 | One array protects all three lines. |
| Buttons (SW1, SW2) | Alps SKRTLAE010, side-actuated | C110293 | Extended | 35,712 | Pressed from the board edge, because a board sits directly above this one. |

All resistors, ceramic capacitors, buttons and the LED are Basic parts.

| Temperature and humidity | Sensirion SHT40-AD1B-R2 | C2909890 | Extended | 16,438 | Replaces the BME280, populated. I2C address 0x44, one chip for both readings. |

## Changes from the handoff

| Handoff | This design | Reason |
|---|---|---|
| 12 V sense divider 100k / 33k | 100k / 18k | 33k puts 3.97 V on the ADC at 16 V, above the 3.3 V rail and the handoff's own 2.5 V limit. 18k gives 2.44 V. |
| 12 V Zener on the FET gate | 10 V Zener | AO3401A Vgs is rated ±12 V (AOS datasheet). A 12 V Zener with tolerance can exceed that. |
| SM712 | PSM712 | Basic library part. |
| Feedback "per datasheet" | 33k / 10k | Gives 3.30 V from the 0.768 V reference. 33k is a Basic part, and is closer to 3.30 V than TI's 33.2k (3.32 V). |
| GPIO2 left free | 10k pull-up added, still no peripheral | The strap must be high for download mode. A resistor costs nothing and avoids relying on a floating pin. |
| Divider footprint on sounder TX only | Also unpopulated 5 V drive on sounder RX (U5, U6, R17) | DFRobot publishes no logic levels and recommends a 5 V controller. The board has no 5 V rail, so a 5 V finding would otherwise force a respin. Remove it if testing shows 3.3 V works. |
| USB for flashing only, VBUS unconnected | VBUS feeds the buck through D5 | Bench power and flashing without a 12 V supply. |
| TC2030 Tag-Connect | Removed | Not being potted for now. USB-C programs the board; UART0 stays on TP4 and TP5. |
| JST XH on J3 to J5 | Phoenix screw terminals | Peripherals use raw wire. |
| Top-press buttons | Side-actuated SKRTLAE010 | Something sits directly above the board. |
| Optional BME280 (DNP) | SHT40, populated | BME parts have been unobtainable. Pressure is dropped; J5 stays available for a wired-in sensor. |
| 10k water contacts, shared Phoenix terminal | 100k pull-up, 1k + 10nF, ADC read, three JST-GH sockets | 10k is marginal in salt water. Each probe stays independent, so stacked probes show water rising. |

## Risks to review

1. **Transceiver pinout checked; part is untested.** The Tudi datasheet's SOP-14 pin table matches the schematic pin for pin (2 RO, 3 /RE, 4 DE, 5 DI, 6-7 GND, 9 Y, 10 Z, 11 B, 12 A, 13-14 VCC), checked 2026-11-04. It is still a second-source part with no bench history here. Its pin 1 rotation still needs checking in the JLCPCB preview. Fallback: SP3485EN-L/TR (C8963), a Basic part with 360,709 in stock that the main board already uses, though it needs a schematic change to the 8-pin half-duplex package.
2. **Buck input margin is thin.** TPS562201 is rated 17 V recommended and 19 V absolute, against a 16 V design limit. The main board's 12 V comes from a regulated LDO, so normal operation is safe. The exposure is hot-plugging a live cable, or a high bench supply. The MP2315GJ-Z (24 V) is the alternative if you want more margin; its stock is 880.
3. **Inductor footprint is a close match, not exact.** L1 uses KiCad's `L_Changjiang_FNR4030S` pads, which are the same 4 x 4 mm size, with the real Sunlord 3D model. Check the pads against Sunlord's land pattern.
4. **J1 inset is an estimate.** The mouth sits 6 mm inside the rim for the mating plug. I found no mated-length drawing for the 39-01-2040 housing, so check it with a real plug or Molex's drawing.
5. **Switch hole clearance.** SKRTLAE010's locating holes sit closer to its pads than KiCad's default 0.25 mm rule. This comes from the Alps land pattern. Confirm against JLCPCB's limits.
6. **SHT40 pinout checked.** Sensirion's datasheet section 5.4 gives 1 SDA, 2 SCL, 3 VDD, 4 VSS, matching the schematic (checked 2026-11-04).
7. **SHT40 3D model is missing.** KiCad has the footprint but no model.
8. **Leak probes are untested.** Wet resistance is calculated, not measured, and Blue Robotics publishes none. Bench test a real probe in 35 g/L salt water (room temperature and near 0 C) and tap water, with 100k pull-up, then dry it and re-measure in humid air to see residue. Firmware thresholds come from this.
9. **SEN0599 TX logic level is still unmeasured.** DFRobot publishes none. The 2025-09-30 test sketch (`DFRobotSEN0599_Test`) wired the sensor straight to a 3.3 V Feather M0 with the sensor on USB 5 V, which is the same RX and TX wiring as this board's default. Cameron confirms that test returned good distances, so 3.3 V drive on the sensor's RX is proven. It does not show the TX level, because a 5 V signal would also read correctly through the SAMD21's clamp diodes, and it never ran the sensor at 12 V. The board no longer depends on the answer: R14 (10k) and D4 (1N5819WS, GPIO20 to +3.3V) hold GPIO20 near 3.5 V if TX is 5 V, inside the ESP32's VDD + 0.3 V limit, and pass a 3.3 V TX unchanged. A divider could not cover both, because 0.75 x VDD (2.475 V) is the guaranteed input high. The 3.5 V figure assumes about 0.2 V forward drop at 0.14 mA, which I could not confirm because the diode datasheet would not download; measure it at TP5 on the bench.
10. **USB powers the board at reduced voltage.** D5 (1N5819WS) feeds VBUS into the +12V rail, so the buck runs from about 4.65 V, above TI's 4.5 V minimum and 4.3 V maximum wake-up. The forward drop is estimated, not measured. With a weak USB port at 4.75 V it could fall to about 4.4 V: under the 4.5 V minimum, still above wake-up. The +12V rail, and so the sounder at J3, also sits near 4.65 V on USB, below the sounder's 5 V minimum. Q1 turns on from its grounded gate, so about 4.65 V also appears on J1 pin 1: unplug J1 if the main board's 12 V is off. Bulk capacitance on that rail (C1 47 uF plus C2 and C3) exceeds USB's 10 uF plug-in guideline, so a port may complain on plug-in; test on the bench.
