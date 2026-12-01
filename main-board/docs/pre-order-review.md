# SIMB3 main board V6.0: independent pre-order review

Review of 2026-11-17, read-only, by a reviewer who did not design the board. Status: complete for the schematic
and the footprint pin mapping; the layout, the Gerbers and the placement file were not reviewed (section C).

**Result: no mistake was found that would stop a first batch working.** Every IC pinout, every polarised part and
every carried-over circuit checked out against a manufacturer document or against the V5.1 board file. Seven
findings follow; none is unfixable on the bench, and three are worth a change before ordering because the change
is free now.

Sources used: `build/v60.xml` (authoritative; `docs/schematic-netlist.txt` was compared with it by script and
has the same 200 nets and pins), `build/fp.json`, the footprint libraries, the V5.1 board file
`../simb3-main-board-pcb-v5.2/ref-v5.1/simb3-main-board-pcb-v5.1.kicad_pcb` (pad nets as fabricated; the `.net`
file in that folder is from an older project and was not used), the V5.1 BOM spreadsheet, and the datasheets named
in each row.

## A. Findings, ranked

| # | Finding | Severity | Way out on the bench | Confidence | Evidence | Smallest fix |
|---|---|---|---|---|---|---|
| 1 | **Modem socket is 0.5 mm lower than V5.1's.** A2 is now SS4-10-3.00 (C5337023); V5.1 used SS4-10-3.50. With the modem's ST4-10-2.50 header the board-to-board height is 5.50 mm, not 6.00 mm. Standoffs or spacers carried over from V5.1 (the guide's 6 mm spacer) would hold the modem 0.5 mm short of seated on a 0.4 mm pitch connector. | Could stop Iridium (poor or no contact) if 6 mm hardware is used; no effect with the right hardware | Yes: fit 5.5 mm spacers | Height verified; contact margin not (Samtec gives no wipe figure in the sheet found) | Samtec SS4 sheet F-224 mated-height table: SS4 -3.00 with ST4 -2.50 = 5.50 mm, SS4 -3.50 = 6.00 mm. Iridium guide 3.1.1 names the 3.00 part in text, but figure 3 labels "SAMTEC SS4-10-3.5" and figure 5 "6.0 BOARD TO BOARD HEIGHT" with a 4.5 x 2.7 x 6 spacer. Footprint property MPN still says 3.50. | Either order the 3.50 socket as on V5.1, or buy 5.5 mm standoffs with the boards. Also: JLCPCB had 9 of the 3.00 part. |
| 2 | **Load switches turn on at full speed into 10 uF and more.** U16 (sensor rail), U111 (LoRa) and U115 (GNSS) have CT open. C39 10 uF sits directly on +3.3V SW (on V5.1 it was on the always-on rail), and the LoRa rail has C142 10 uF plus the module's own capacitors. The source is now a 0.5 A buck with about 60 uF, not V5.1's 3 A module. | Suspected: a dip on +3.3V each time EN_3V3SW or LORA_EN goes high; worst case a brown-out reset of the ESP32, certain to be worse if the rail is switched while REG_SLEEP is still low (15 mA mode) | Yes: firmware (REG_SLEEP high before switching a rail); remove C39 (C41 behind FB1 still decouples the ADC); or bodge 1 nF from pin 4 to pin 1 | Datasheet figures verified; the size of the dip is my estimate, not measured | TPS22917 SLVSDW8B 7.6: CT open at 3.6 V, slew 44 mV/us, rise time 65 us. 10 uF x 44 mV/us = 0.44 A for C39 alone, about 0.9 A for 20 uF. TPS62177 current limit 0.8 to 1.2 A, 15 mA in sleep mode (SLVSB35C 7.5). Charge sharing alone, 9 uF from 60 uF: 3.3 V falls to about 2.9 V. Netlist: U16.4, U111.4, U115.4 unconnected; C39.1 on +3.3V SW. | Add a capacitor footprint from CT (pin 4) to VIN (pin 1) on U16 and U111, fit 1 nF: TI gives 1.6 us/pF, so about 1.6 ms rise and about 40 mA inrush. Bench test either way: scope +3.3V while EN_3V3SW and LORA_EN rise. |
| 3 | **Blue LED FET Q106 is a 2N7002 driven at 3.3 V.** The part is only specified at 5 V and 10 V gate drive and its threshold can be 2.5 V. | Degrades: LEDs dim or uneven on a high-threshold part, more so in the cold. Not a functional failure on a typical part | Yes: swap the SOT-23 for a logic-level N-FET | Verified against the exact part's sheet; already flagged by the designer (bench test 22) | JSCJ 2N7002 (C8545): Vth 1.0 / 1.6 / 2.5 V at 250 uA; RDS(on) 7 ohm max at VGS = 5 V, 50 mA; nothing given below 5 V. Load is about 40 mA (5 V, R157 47 ohm, two blue LEDs). | Change Q106 to a logic-level SOT-23 N-FET with the same 1 G, 2 S, 3 D pinout (for example AO3400A) before ordering. Q107 (buzzer, 3 mA) and Q103 / Q105 (microamps) are fine as they are. |
| 4 | **Sequencing that only firmware enforces.** Not faults, but each one misbehaves or back-feeds if firmware gets it wrong: (a) EN_3V3SW must be high before IRI_ONOFF and through the whole Iridium session, because the antenna switch is powered from the switched rail; (b) IRI_TX must be low or high-impedance whenever +5V is off, or it back-feeds the modem through DF_S_TX; (c) nothing on the expander (GNSS_EN, MEAS_EN, LORA_EN, TOP_nRE, status LED) can change with the sensor rail off, because the I2C pull-ups are on it; (d) the BMP581 interrupt must never be enabled, because INT is tied to ground; (e) REG_SLEEP must be high before any load is switched on. | Firmware | Firmware | Verified | (a) PE4259: "Voltage on any DC input: VDD + 0.3 V" max; R174 100k limits the current if it happens. Its truth table 5/6 also shows that with pin 6 low and CTRL high the part runs in complementary mode, RFC to RF1, so a mistake still points the antenna at the modem. (d) Bosch BST-BMP581-DS004-13 table 28 note a: "GND connection is allowed, as long as the IRQ pin is not activated"; INT_CONFIG reset value 0x35 has int_en = 0. (e) TPS62177: 15 mA in sleep mode. | None on the board. All five are in the designer's notes except that (d) is only in design-mcu.md; copy it to the firmware list. |
| 5 | **GNSS time-pulse LED loads the safe-boot strap** (carried over from V5.1). MAX-M10S pin 4 is also SAFEBOOT_N; R48 1k and red LED D6 to ground hold it at roughly 1.7 V at start-up, which is neither a guaranteed high nor a guaranteed low. | Outside the datasheet, but V5.1 has the same 1k and a red LED and works in the field. Watch item only | Yes: remove D6, or raise R48 | Verified against the datasheet; field evidence says it works | u-blox MAX-M10S data sheet table 9 note 15 and integration manual 3.2.3.3: "Make sure this pin has no load that could pull it low at startup." Table 13: Vil 0.63 V max, Vih 0.68 x V_IO = 2.24 V min, pull-up 8 to 40 k. V5.1 BOM: D6 = LTST-C190KRKT (red), R48 1k. V6.0: D6 = Everlight 16-213SDRC (red, same AlInGaP type). | None needed. If a board ever comes up with a silent GNSS, lift D6 first. R48 10k would put it beyond doubt at the cost of a dim LED. |
| 6 | **Watchdog resets an unprogrammed or stalled board about once an hour.** R146 124k selects 1 h; the TPL5010 pulls EN low for 320 ms if DONE (GPIO3) was not pulsed. A reset during a long bench session or mid-flash is possible. | Cosmetic on the bench | Yes: cut JP104 for bench work, or have firmware pulse DONE | Verified | TPL5010 SNAS651A resistor table: 124.91k = 1 h; 8.3.3: RSTn asserted if DONE is not received 20 ms before the next WAKE; tRSTn 320 ms; RSTn open drain (pin 6), low during power-on. EN sits at 3.3 x 1k / 11k = 0.3 V during the pulse. | None. Know that JP104 exists. |
| 7 | **Backup battery reversed while main is connected over-stresses Q101's gate.** Gate sits at about 16 V (main 18 V through D102 and the 1M / 10M divider), source at -9.6 V: 25.6 V gate to source against a 20 V limit. The designer's table covers main reversed, not backup reversed. | Non-core. Could damage Q101; the diode-OR still protects the rails | Yes: replace Q101 or bridge JP102 | Verified (arithmetic from the netlist and the AOS limit) | AO3407A VGS +/-20 V. Netlist: Q101.1 to R114 / R115, Q101.2 to BKUP_IN+ (J102.1). | Optional: a 15 V zener gate to source on Q101. Otherwise a wiring note at J102. |

Counts: 7 findings. 0 that stop the board as drawn; 1 mechanical that could stop Iridium with the wrong spacers;
2 that degrade (one suspected, one known); 1 firmware-only group; 3 minor.

Change before ordering, in order of value: finding 1 (decide socket or spacers), finding 2 (two capacitor
footprints), finding 3 (one part number).

## B. Checked and found correct

### Power and flashing

| Item | Result | Source |
|---|---|---|
| Input path | J101.1 to D101 anode, D101 cathode to VIN_OR; backup through Q101 (source at the battery, drain to D103) so the body diode blocks while off; TVS D105 cathode on VIN_OR; J110 in series, JP110 open across it; shunt R117 between VIN_SW and VSYS; USB D104 into VIN_SW (after the switch) | Netlist; PMEG6030ELP, SMAJ20A listings |
| INA226 | DGS pins 1 A1, 2 A0, 3 Alert, 4 SDA, 5 SCL, 6 VS, 7 GND, 8 VBUS, 9 IN-, 10 IN+; IN+ on the supply side, IN- on the load side; address 0x40 | TI INA226 pin table |
| Battery taps | AO3401A gate sees half the pack: 9 V at 18 V against a 12 V limit; divider 10k / 1.5k gives 2.35 V at 18 V on ADC1 pins GPIO1 / GPIO2 | AOS AO3401A Rev 3.1 (VGS +/-12 V) |
| TPS62177 (3.3 V) | Pins 1 PGND, 2 VIN, 3 EN, 4 NC, 5 FB, 6 AGND, 7 PG, 8 SLEEP, 9 SW, 10 VOS. FB and NC to ground as TI recommends for the fixed part; EN to VIN is allowed (limit VIN + 0.3 V); SLEEP pulled to the output, not VIN (7 V pin); the internal SLEEP pull-down is about 2.4 MOhm (1.4 uA at 3.3 V), so R101 470k gives 2.7 V against a 0.9 V threshold: normal mode at reset. 10 uH, 22 uF as recommended. UVLO 4.6 V rising | TI SLVSB35C sections 6, 7.5, 8.4.4, 9.2.2 |
| TPS62933F (5 V), TPS62933 (12 V) | Pins 1 RT, 2 EN, 3 VIN, 4 GND, 5 SW, 6 BST, 7 SS, 8 FB; both are SS-pin variants. RT open = 500 kHz. EN floats high by itself, so the 10k pull-downs are what keep the rails off in reset. Dividers 52.5k / 10k and 140k / 10k are exactly the rows of TI's table for 5 V and 12 V. SS 100 nF = 14.5 ms (must not float). BST 100 nF, 0 ohm. 10 uH against TI's 6.8 and 12 uH: 0.72 A ripple at 18 V in, inductor saturates at 5.5 A | TI SLUSEA4D tables 7-1, 10-2, sections 8.5, 10.2.2 |
| USB bench supply | AP2112K pins 1 VIN, 2 GND, 3 EN, 5 VOUT; TPS22917 U106 blocks reverse current at all times, so the battery-fed +3.3V does not back-feed the LDO | Diodes AP2112; TPS22917 "Always-ON true reverse current blocking", 1 uA max |
| ESP32 module | All 41 pins match Espressif's table; footprint identical to KiCad's stock one. LCSC C2913198 is the N8 (no PSRAM), so GPIO35 / 36 / 37 are free. No flash pin used | ESP32-S3-WROOM-1 datasheet; JLCPCB listing |
| Strapping pins | GPIO0: 10k up, button to ground. GPIO45: only the FET gate through 100 ohm and 10k to ground: low, 3.3 V flash. GPIO46: 10k to ground and a load-switch input that does not pull up: low. GPIO3: 100k to ground, only matters with eFuses burnt | Datasheet table 4-1, 4-3, 4-4 |
| EN | 10k / 1 uF as Espressif's reference; reset button; watchdog open drain through 1k; expander RESET on the same node | Netlist; TPL5010 |
| USB | D- to GPIO19 (module pin 13), D+ to GPIO20 (pin 14), not swapped; CC1 and CC2 each 5.1k to ground; USBLC6 pins 1 / 6 on D-, 3 / 4 on D+, 2 GND, 5 VBUS | Netlist; ST USBLC6-2 |
| ADC, wake, console | Analogue inputs only on GPIO1, GPIO2 (ADC1). Wake sources on RTC pins: GPIO0 button, 16 watchdog, 17 MAIN_OK, 14 LoRa, 6 add-on, 4 controller RX. UART0 TXD0 / RXD0 on TP103 / TP104 as a fall-back for flashing | Netlist |

### Iridium

| Item | Result | Source |
|---|---|---|
| Socket footprint | `lib/buoy_node.pretty/Iridium_9603` is pad-for-pad the footprint on the V5.1 board (20 pads, odd pins one row, even the other, pin 1 / 2 at x = +1.8, the two 5.25 mm holes in the same place), and every pad carries the same signal as on V5.1. No mirror risk has been introduced | V5.1 board file, A2 |
| Pin functions | 1, 2 +5V; 3, 4 GND; 5 ON/OFF; 6 DF_S_TX (input to the modem) from GPIO41 through JP2; 7 DF_S_RX (output) to GPIO42 through JP4 and 1k; 8, 15, 18 GND; 13 RTS and 14 DTR to ground; 19, 20 to LEDs through 330 ohm (4 mA against a 5 mA limit) | Iridium 9603 guide table 7, page 18 |
| Add-on jumpers | Default positions leave the 9603 on GPIO41 / 42 / 39; the header is unfitted | Netlist JP107 to JP109 |
| ON/OFF | 3.3 V drive against a 2.0 V threshold; 2.5k to ground holds it off in reset | Guide table 7 |
| 5 V supply | 3 A regulator against 1.3 A peak; 470 uF polymer + 100 uF + 44 uF against "not more than 0.2 V droop for an 8.3 ms, 1.5 A burst" | Guide section 3.2, table 9 |
| Antenna switch | PE4259 pins 1 RF1 (U.FL to the modem), 2 GND, 3 RF2 (GNSS), 4 CTRL, 5 RFC (SMA), 6 VDD: same nets as V5.1. CTRL high selects RF1. R174 100k in series is harmless to a CMOS input | pSemi PE4259 tables 5, 7; V5.1 board |

### GNSS

| Item | Result | Source |
|---|---|---|
| MAX-M10S pins | Same 18 pad nets as V5.1 except the supply, now behind U115; VIO_SEL open = 3.3 V | u-blox data sheet table 9 |
| Backup supply | Cell positive on the holder legs (pads 1), negative on the centre pad, as V5.1; charge path D5 anode on the switched rail, cathode through 3.3k | V5.1 board, BT1 and D5 |
| I2C isolators | BSS138 gate on the GNSS rail, source on the module side with 10k, drain on the bus: off and reverse-biased when the GNSS rail is off | Diodes BSS138 (Vth 0.5 to 1.5 V) |

### Peripherals

| Item | Result | Source |
|---|---|---|
| Controller port | MAX3491 (Tudi) has the Maxim pinout: 2 RO, 3 /RE, 4 DE, 5 DI, 6 / 7 GND, 11 B, 12 A, 13 / 14 VCC. DE and DI grounded: receive only. /RE is the inverse of EN_12V. Bias: A up through 510, B down through 510, only while enabled. J9: 1 +12V, 2 GND, 3 B, 4 A, as V5.1. PSM712 lines on pins 1, 2, ground on pin 3 | Tudi sheet page 3; ProTek PSM712 (pins 1, 2 positive at 12 V, pin 3 common); NC7WZ14 pin use as on the V5.1 board |
| Top string | SP3485 pins 1 RO, 2 /RE, 3 DE, 4 DI, 5 GND, 6 A, 7 B, 8 VCC. RO (an output) goes to GPIO5, DI (an input) comes from GPIO47, DE from GPIO7, /RE from the expander with a pull-up so RO is off by default and cannot fight the one-wire line. JP3 and J17 wired as V5.1 | MaxLinear SP3485; V5.1 board |
| Maxbotix | J104: 1 supply, 2 serial, 4 ground, as V5.1. 10k and a Schottky to +3.3V: 0.14 mA into the clamp at 5 V | Netlist |
| Blue LED | J105 pin 1 is LED+ from +5V through 47 ohm, pin 2 is the switched LED-: as specified | Netlist |
| Buzzer | Piezo with 1k across it, low-side FET, off at reset | Netlist |
| SHT40, BMP581 | SHT40 1 SDA, 2 SCL, 3 VDD, 4 VSS. BMP581 pin names per Bosch table 28; the footprint's pin order (anticlockwise from the pin-1 corner in top view: 1, 2 on one side, 3 to 5, 6, 7, 8 to 10) matches Bosch figure 30 once mirrored from bottom view; CSB high = I2C; SDO low = 0x46; 100 nF on each supply | Sensirion SHT4x 5.4; Bosch BST-BMP581-DS004-13 |
| I2C | 0x40, 0x42, 0x44, 0x46, 0x48, 0x74: no clash. 2.2k pull-ups. With the rail off both lines sit low through the pull-ups; the two always-on parts (INA226, TCA9539) only see inputs at ground | Netlist; datasheets |
| Qwiic J111 | 1 GND, 2 3V3 (switched), 3 SDA, 4 SCL; pad order equals KiCad's stock JST SH footprint | Netlist; KiCad library |

### Footprints and polarised parts

- Board pads against the netlist: every numbered pad of all 238 components carries the netlist's net, and every
  board footprint has the same pads as its library file (script over `build/fp.json` and `build/v60.xml`).
- SOT-23 FETs, by the exact LCSC part: 2N7002 (JSCJ, C8545) prints "1. GATE 2. SOURCE 3. DRAIN"; BSS138 (Diodes,
  C40912), AO3401A (C15127) and AO3407A (C15155) show the drain on the single-lead side. All nine FETs (Q101 to Q109) are 1 G, 2 S,
  3 D in the netlist.
- Diodes and LEDs: pad 1 is the cathode on every KiCad diode and LED footprint used, and the netlist has pin 1 as
  K on all thirteen (D2, D3, D5, D6, D101 to D109). Polymer capacitor C113 pad 1 is positive and is on +5V.
- USB-C vertical: row A runs A1 to A12 left to right, row B runs B12 to B1 beneath it: the Type-C receptacle
  front-view order, which is what the top view of a vertical part shows. Not mirrored.
- TPS62177 on KiCad's DQC footprint, TPS62933 on SOT-583-8, TPL5010 on TSOT-23-6, TPS22917 on SOT-23-6 (1 VIN,
  2 GND, 3 ON, 4 CT, 5 QOD, 6 VOUT), TCA9539 on TSSOP-24: package and numbering agree with each TI sheet.
- E22-900M22S (non-core): pin names 1 to 22 match Ebyte's table. Pad positions were not compared with Ebyte's
  drawing; its rail is off by default, so an error there cannot load a core rail at reset.

## C. Not verified, and why

1. **Layout, routing, Gerbers and the placement file.** The files in `fab/quote-2026-11-17` are marked "not for
   manufacture": 19 nets unrouted, antenna traces missing, and the placement rotations "not yet checked against
   JLCPCB's preview". A correct schematic is still lost by one diode or FET placed 180 degrees out. Check every
   polarised part in JLCPCB's preview before paying.
2. **Physical fit** of the EasyEDA footprints (KF128 terminals, vertical USB-C, buzzer, E22) and pad sizes
   generally. I checked numbering and handedness, not dimensions.
3. **The HRO TYPE-C-31-M-06 drawing.** I could not fetch it. The footprint was checked against the USB Type-C pin
   order instead.
4. **Stability of the 5 V regulator with 470 uF + 100 uF behind the ferrite.** TI's table lists 20 uF typical and
   says large values "can adversely affect the start-up behavior ... as well as the loop stability". Likely fine
   with a polymer part's ESR, but not calculated. Bench: load-step the rail before trusting it with the modem.
5. **+5V on USB alone** is about 4.6 V (VBUS less D104 less dropout), at the bottom of the 9603N's 4.5 to 5.5 V.
   Test the modem on a battery or bench supply, not on USB.
6. **Iridium leakage into the GNSS input** during transmit (carried over): PE4259 isolation is 30 dB at 1 GHz,
   the modem transmits about 32 dBm, and MAX-M10S allows 0 dBm at RF_IN. Same circuit as V5.1, which works.
7. **Samtec contact wipe**, so I cannot say whether 0.5 mm of lost engagement (finding 1) still makes contact.
8. **ESP32-S3 brown-out threshold**, so finding 2 is a risk, not a prediction.
9. Reverse-polarity behaviour beyond finding 7, sleep currents, and everything the designer's notes already list
   as unverified.
