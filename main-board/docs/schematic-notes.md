# SIMB3 main board V6.0: schematic notes

Schematic capture of 2026-11-17, built by `tools/make_v60.py` from [design-power.md](design-power.md),
[design-mcu.md](design-mcu.md), the owner decisions given with the task, and the V5.2 sheets in `ref-v5.2/`.
No PCB layout has been done.

How to read this: "checked" means a check was run today and is named. **UNVERIFIED** means it was not checked
against a manufacturer document or a part. Arithmetic marked "mine" is calculated here from the cited figures.

## 1. What was built

| File | Sheet | Origin |
|---|---|---|
| `simb3-main-board-pcb-v6.0.kicad_sch` | Root: one box per sheet, signals joined by name | new |
| `regulators.kicad_sch` | TPS62177 (+3.3V), TPS62933F (+5V), TPS62933 (+12V) | new |
| `power-input.kicad_sch` | Battery terminals, backup reserve switch, diode-OR, TVS, panel switch terminal, shunt, INA226, main and backup taps, MAIN_OK, USB bench supply | new |
| `mcu.kicad_sch` | ESP32-S3-WROOM-1-N8, reset and boot buttons, USB-C, USBLC6 | new |
| `expander.kicad_sch` | TCA9539 16-bit I/O expander, status LED, spare expander pads | new (owner addition) |
| `watchdog.kicad_sch` | TPL5010 | new |
| `lora.kicad_sch` | E22-900M22S and its power gate | new |
| `air-sensors.kicad_sch` | SHT40, BMP581 | new |
| `maxbotix.kicad_sch` | Maxbotix terminal, supply jumper, clamp; blue LED PWM driver and terminal; piezo buzzer | new |
| `testpads.kicad_sch` | UART0 console pads (GPIO43 / 44), Qwiic connector, four M3 holes | new |
| `iridium.kicad_sch` | 9603N as V5.1, plus the unpopulated modem add-on header | V5.2 drawing, edited |
| `gnss.kicad_sch` | MAX-M10S, coin cell, PE4259, SMA, U.FL as V5.1, plus GNSS power switch and I2C isolator | V5.2 drawing, edited |
| `controller-port.kicad_sch` | MAX3491 receive-only port, bias, TVS, screw terminal J9 | V5.2 drawing, edited |
| `adc.kicad_sch` | ADS1115 pyranometer inputs | V5.2 drawing, edited |
| `top-string.kicad_sch` | SP3485 top string, JP3, J17, TPS22917 switched 3.3 V rail, I2C pull-ups | V5.2 drawing, edited |

Other outputs: `docs/simb3-main-board-v6.0-schematic.pdf` (15 pages), `docs/schematic-pages/page-01.png` to `page-15.png` (110 dpi), `docs/schematic-netlist.txt` (every net
with its pins, every component with pin-to-net), `docs/bom-jlc.json` (JLCPCB answer per LCSC number),
`tools/check_v60.py` (the checks below), footprints `lib/buoy_node.pretty/E22-900M22S.kicad_mod` and
`Bosch_BMP581_LGA-10_2x2mm.kicad_mod` and `USB_C_Receptacle_HRO_TYPE-C-31-M-06_Vertical.kicad_mod` (generated),
`SW_Push_1P1T_XKB_TS-1187A.kicad_mod` (a copy of the KiCad stock footprint pointing at a stand-in body), and
`Iridium_9603`, `HRS_U.FL-R-SMT-1_10_` (copied out of the V5.2 board file, because their libraries are not on this
machine). Stand-in STEP boxes `lib/3d/TYPE-C-31-M-06_block.step` (8.94 x 3.16 x 9.3 mm) and `TS-1187A_block.step`
(5.1 x 5.1 x 1.5 mm) are made by the generator with FreeCAD. No longer referenced by any symbol, left in place:
`Molex_26013115`, `MiniFitJr_2POS`, the SKRTLAE010 and TYPE-C-31-M-12 footprints and their STEP files.

Since the coordinator's edit the screw terminals, vertical USB-C, E22, BMP581 and the buzzer use footprints downloaded
with easyeda2kicad (`lib/easyeda/easyeda.pretty`, fixed up by `tools/fix_easyeda.py`); the hand-drawn E22, BMP581 and
USB-C footprints in `lib/buoy_node.pretty` are no longer referenced.

New parts are numbered from 101 (R101, C101, U101 ...) so they cannot collide with the references kept on the
carried-over sheets. The references in design-power.md (R1 to R27, U1 to U6) are therefore not the references
on the schematic; each part's Description field says what it is.

### Checks run on the final files

| Check | Result |
|---|---|
| `kicad-cli sch erc --severity-all` | 21 violations, all library-link warnings (15 `lib_symbol_mismatch`, 6 `lib_symbol_issues`). Zero others. |
| Footprint exists and has a pad for every symbol pin (`tools/check_v60.py`, reads each `.kicad_mod`) | 240 components against 54 footprint files, 0 problems (the checker now reads `fp-lib-table`, so the `easyeda` library is found) |
| Every net read against the design documents | Done by reading `schematic-netlist.txt` net by net. Findings are in section 9. |
| JLCPCB lookup of every LCSC number on a fitted BOM part | All found; stock and type in section 8 |
| Every sheet label appears on at least two sheets | Yes (the generator prints any that do not) |

Pin types corrected in embedded symbols rather than hidden: TPS22917 QOD set to passive where it is tied to
VOUT (LoRa, GNSS, switched rail), SP3485 and MAX3491 RO set to tri-state, MAX-M10S V_BCKP passive, PE4259 supply
pins power inputs (the last three as on V5.2).

Datasheet pin checks done today, by downloading the manufacturer PDF and reading the pin table: TPS62177 (DQC),
TPS62933/F (DRL), INA226 (DGS), AP2112K (SOT-25), TPS22917 (DBV), TPL5010 (DDC), SHT4x, BMP581, USBLC6-2SC6,
2N7002, BSS138, AO3407A, AO3401A (these two by the lettered package drawing only, the sheets carry no pin
numbers), ESP32-S3-WROOM-1 table 3-1 (all 41 pins), E22-900M22S (22 pads), PMEG6030ELP, TCA9539 (PW), PE4259,
HRO TYPE-C-31-M-06 (all 24 pins against the drawing's table). No
difference from the design documents was found. Not re-checked: every part on the carried-over sheets (section 10).

## 2. ESP32-S3-WROOM-1-N8 pin table as built

Every module pin number below was checked against the KiCad symbol by the generator (it asserts the pin name)
and against the Espressif module datasheet v1.8 table 3-1.

| Module pin | GPIO | Net | Dir | Pull on the board | State in reset | State in deep sleep |
|---|---|---|---|---|---|---|
| 1, 40, 41 | - | GND | | | | |
| 2 | - | +3.3V | | 22 uF + 100 nF | | |
| 3 | - | EN | in | 10k to +3.3V, 1 uF, RESET button, watchdog through 1k and JP104; also the expander RESET | Low about 0.4 s after power-up | High |
| 27 | 0 | BOOT / USER button | in | 10k to +3.3V | High | Input, wake on low |
| 39 | 1 | MAIN_SENSE (ADC1_CH0) | analogue in | 100k series, 100 nF | 0 V (tap off) | 0 V |
| 38 | 2 | **BKUP_SENSE (ADC1_CH1)** | analogue in | 100k series, 100 nF | 0 V (tap off) | 0 V |
| 15 | 3 | WDT_DONE | out | 100k to GND | Low | Low, pulsed by the wake stub |
| 4 | 4 | CTRL_RX | in | 1k series from MAX3491 RO | Floating (RO is off while 12 V is off) | Floating |
| 5 | 5 | TOP_RO_OW | in / open drain | 2.2k to +3.3V SW | Low (rail off) | Low (rail off) |
| 6 | 6 | **ADDON_STATUS** from add-on header pin 7 (RTC, ADC1_CH5) | in | R166 1k series, R167 100k to GND | Low | Input, possible wake |
| 7 | 7 | TOP_DE | out | 10k to GND | Low | Low |
| 12 | 8 | EN_12V | out | 10k to GND | Low: 12 V off | Low, or held high |
| 17 | 9 | **SPARE2_RX pad** (second spare UART; also the add-on RX alternate; RTC, ADC1_CH8) | in | none | Floating | Floating |
| 18 | 10 | LORA_NSS | out | 100k to +3V3_LORA | Follows the LoRa rail | Low |
| 19 | 11 | LORA_MOSI | out | none | Floating | Low |
| 20 | 12 | LORA_SCK | out | none | Floating | Low |
| 21 | 13 | LORA_MISO | in | none | Floating | Input |
| 22 | 14 | LORA_DIO1 | in | 100k to GND | Low | Input, possible wake |
| 8 | 15 | **BLUE_LED** (LEDC PWM; RTC pin) | out | R158 100 ohm to the gate of Q106, R159 100k gate to GND | Low: LEDs off | Low: LEDs off |
| 9 | 16 | WDT_WAKE | in | 1k series from TPL5010 WAKE | Input | Input, wake on high |
| 10 | 17 | **MAIN_OK** (RTC wake) | in | 10M from MAIN_IN+, 4.7M to GND, BAS70H to +3.3V | Follows the main pack | Input, wake on low |
| 11 | 18 | MAXB_RX | in | 10k series, 1N5819WS to +3.3V | Input | Input |
| 13 | 19 | USB_D- | | 0 ohm series, DNP capacitor | USB | |
| 14 | 20 | USB_D+ | | 0 ohm series, DNP capacitor | USB | |
| 23 | 21 | REG_SLEEP | out | 470k to +3.3V | High: normal mode | Low, held |
| 28 | 35 | I2C_SDA | i/o | 2.2k to +3.3V SW | Low (rail off) | Low (rail off) |
| 29 | 36 | I2C_SCL | out | 2.2k to +3.3V SW | Low (rail off) | Low (rail off) |
| 30 | 37 | LORA_BUSY | in | none | Floating | Input |
| 31 | 38 | EN_5V | out | 10k to GND | Low: 5 V off | Low |
| 32 | 39 | IRI_ONOFF | out | 3.3k (R42) in parallel with 10k (R50) to GND | About 0.17 V: modem off | Low |
| 33 | 40 | **SPARE2_TX pad** (second spare UART; also the add-on TX alternate). Driven HIGH in download mode | out | none | Floating | Floating |
| 34 | 41 | IRI_TX | out | 100k to GND | Low | Low |
| 35 | 42 | IRI_RX | in | 1k series from the modem | Floating | Input |
| 26 | 45 | **BUZZER** (tone output). Strap: must be low at reset | out | R161 100 ohm to the gate of Q107, R162 10k gate to GND | Low: silent | Low |
| 16 | 46 | EN_3V3SW | out | 10k to GND (R31) | Low: sensor rail off | Low |
| 24 | 47 | TOP_DI | out | 100k to GND | Low | Low |
| 25 | 48 | **ADDON_EN** (modem add-on pin 6 alternate) | out | 100k to GND | Low | Low |
| 36 | 44 | SPARE_RX pad (UART0 RXD); USB_PRESENT through JP103 and 1M | in | none | Weak pull-up | Floating |
| 37 | 43 | SPARE_TX pad (UART0 TXD). Prints the ROM boot log | out | none | High | Floating |

All 36 GPIOs are used. **Spare pins that remain: no free ESP32 GPIO. The first spare UART pair GPIO43 / GPIO44
(pads TP103, TP104; GPIO44 shares USB_PRESENT through JP103), the second pair GPIO40 / GPIO9 (no pads: reach them
on pin 3 of the add-on jumpers JP109 and JP108) as long as the add-on jumpers stay in the default position, and
expander pins P01 (pad TP101) and P11 (pad TP102); P12 to P17 are not brought out.** Bold rows differ from design-mcu.md section 1.4. What moved, and why:

| GPIO | design-mcu.md | As built | Reason |
|---|---|---|---|
| 2 | MEAS_EN | BKUP_SENSE | Owner decision 8 needs an ADC1 pin. MEAS_EN went to the expander. |
| 6 | TOP_nRE | ADDON_STATUS | TOP_nRE went to the expander; the freed RTC pin takes the add-on modem's ready line. |
| 9 | LORA_RXEN | SPARE2_RX | LORA_RXEN went to the expander; second spare UART asked for. |
| 15 | option pin (LORA_NRST, CTRL_TX or crystal) | spare pad | LORA_NRST went to the expander. Option jumpers removed (section 9). |
| 16 | option pin (WDT_WAKE, CTRL_DE or crystal) | WDT_WAKE only | Option jumpers removed. |
| 17 | LORA_EN | MAIN_OK | Owner decision 7 needs an RTC pin. LORA_EN went to the expander. This is the swap asked for: a non-wake function left an RTC pin. |
| 40 | BLUE_LED | SPARE2_TX | The blue LED is now on GPIO15. GPIO40 is high in download mode, harmless on an idle-high UART TX pad. |
| 15 | option pin | BLUE_LED | PWM for the blue LEDs (owner requirement). |
| 43 | STATUS_LED and SPARE_TX | SPARE_TX only | Owner decision 1. |
| 45 | GNSS_EN | spare pad with 10k pull-down | GNSS_EN went to the expander. Not used for ADDON_EN because an add-on board pulling it high at reset would select 1.8 V flash and stop the boot. |
| 48 | NEOPIXEL | ADDON_EN | No NeoPixel. The status LED that owner decision 1 put here moved on to the expander when the expander was added. |

## 3. I/O expander (owner addition)

**TCA9539PWR** (TI, TSSOP-24, LCSC C131972, 3,553 in stock, Extended, $1.22), I2C address **0x74** (A1 = A0 =
GND). Chosen over TCA6416ARTWR (C182336, 32,809 in stock, $0.82, QFN, standby 1.5 uA typ / 7 max at 3.6 to
5.5 V, two supply pins) and PCA9539PW (NXP, C129516, 25,446 in stock, $1.28; its datasheet was not opened).
PCA9539PW is pin-compatible by part family and is the fallback if stock runs out (UNVERIFIED: NXP sheet not read).

Read from TI SCPS202C (TCA9539, revised May 2016):

- Pins (PW): 1 INT, 2 A1, 3 RESET, 4 to 11 P00 to P07, 12 GND, 13 to 20 P10 to P17, 21 A0, 22 SCL, 23 SDA, 24 VCC.
- Standby supply current, I/O as inputs, fSCL = 0: 0.9 uA typ, 2.2 uA max at 3.6 V with inputs at VCC; 0.9 uA
  typ, **4 uA max with inputs at GND**. About 0.25 uA typ at an 18 V pack (x 0.26, design-power.md section 12).
- SDA and SCL sitting low: allowed. The recommended low-level input range is -0.5 V to 0.3 x VCC and the
  standby current is specified with the inputs at GND. The part stays powered from +3.3V, so nothing is
  back-fed. Not stated in the datasheet: how the bus state machine treats both lines falling together when
  the sensor rail switches off. A stray START cannot write a register without clocks, and the STOP when the
  rail comes back resets the interface (my reading, UNVERIFIED on a part: bench test 14).
- RESET low returns all registers to default: all 16 pins inputs. It is tied to EN, so a watchdog reset, the
  RESET button and power-up all release every expander output. EN sits at about 0.3 to 0.4 V during a watchdog
  reset (1k against 10k), under the 0.99 V low threshold.
- Outputs source 10 mA and sink 25 mA per pin.

| Expander pin | Net | Pull on the board (state after any reset) | Was on |
|---|---|---|---|
| P00 (4) | STATUS_LED: 1k, red LED to GND, active high | 100k to GND: off | GPIO43, then GPIO48 |
| P01 (5) | Spare: test pad TP101 (was the blue LED until it moved to GPIO15 for PWM) | none | |
| P02 (6) | LORA_EN | 100k to GND: LoRa unpowered | GPIO17 |
| P03 (7) | LORA_RXEN | 100k to GND | GPIO9 |
| P04 (8) | LORA_NRST | none on the board (as in design-mcu.md); the module's own pull-up. Radio is unpowered anyway | GPIO15 option |
| P05 (9) | GNSS_EN | 10k to GND: GNSS off | GPIO45 |
| P06 (10) | MEAS_EN | 100k to GND: taps off | GPIO2 |
| P07 (11) | TOP_nRE | 10k to +3.3V SW: receiver off whenever the rail is up | GPIO6 |
| P10 (13) | ADDON_AUX to add-on header pin 8 | R168 100k to GND | |
| P11 (14) | Spare: test pad TP102 | none | |
| P12 to P17 (15 to 20) | Not connected (no-connect flags; pads dropped for routing space) | none | |
| INT (1) | Not connected (no-connect flag; pad dropped on purpose) | none. Open drain: needs a pull-up if ever used | |

**Consequence the owner should know about:** the expander is on the sensor I2C bus, whose pull-ups are on
+3.3V SW. Nothing on the expander can be changed unless EN_3V3SW is high. That includes the status LED,
LORA_EN and GNSS_EN. With the rail up, the SP3485 alone draws 0.8 to 2 mA (design-mcu.md 5.2). Outputs
keep their state when the rail goes off again. See open question 3.

## 4. Enable and control lines

"Sleep" is ESP32 deep sleep. Expander outputs hold whatever firmware last wrote, because the expander stays
powered; the entry in the sleep column is what firmware should leave there.

| Net | Drives | Active | Driven by | Pull resistor | In reset | In deep sleep |
|---|---|---|---|---|---|---|
| EN_5V | U102 TPS62933F EN | high | ESP32 GPIO38 | R103 10k to GND | Off | Off |
| EN_12V | U103 TPS62933 EN; U5 inverter, which makes the MAX3491 /RE and the bias enable | high | ESP32 GPIO8 | R109 10k to GND | Off | Off, or held high by RTC hold |
| EN_3V3SW | U16 TPS22917 ON (sensor rail, I2C pull-ups) | high | ESP32 GPIO46 | R31 10k to GND, plus the 750k inside the switch | Off | Off |
| IRI_ONOFF | 9603 pin 5; PE4259 CTRL through R174 100k | high | ESP32 GPIO39 | R42 3.3k and R50 10k to GND | Off (0.17 V) | Off |
| REG_SLEEP | U101 TPS62177 SLEEP | high = normal | ESP32 GPIO21 | R101 470k to +3.3V; JP101 forces normal | Normal mode | Low, held: sleep mode |
| WDT_DONE | U110 TPL5010 DONE | rising edge | ESP32 GPIO3 | R149 100k to GND | Low | Low; pulsed by the wake stub |
| TOP_DE | U15 SP3485 DE | high | ESP32 GPIO7 | R39 10k to GND | Driver off | Driver off |
| ADDON_EN | Add-on header pin 6, alternate jumper position only | high | ESP32 GPIO48 | R170 100k to GND | Low | Low |
| ADDON_AUX | Add-on header pin 8 | add-on defined | Expander P10 | R168 100k to GND | Low | Write low |
| ADDON_STATUS | ESP32 GPIO6 (input) from add-on header pin 7 through R166 1k | high = modem ready | The add-on | R167 100k to GND | Low | Low; possible wake source |
| LORA_EN | U111 TPS22917 ON | high | Expander P02 | R151 100k to GND | LoRa unpowered | Write low before sleep, or leave high to listen |
| LORA_RXEN | E22 RXEN | high | Expander P03 | R154 100k to GND | Low | Write low |
| LORA_NRST | E22 NRST | low = reset | Expander P04 | none | Input (floating into an unpowered module) | Write low or input; never high with LORA_EN low |
| GNSS_EN | U115 TPS22917 ON | high | Expander P05 | R171 10k to GND | GNSS off | Write low |
| MEAS_EN | Q103, Q105 gates (main and backup taps) | high | Expander P06 | R132 100k to GND | Taps off | Write low |
| TOP_nRE | U15 SP3485 /RE | low = receive | Expander P07 | R51 10k to +3.3V SW | Receiver off when the rail is up | Input or high |
| STATUS_LED | D108 | high | Expander P00 | R144 100k to GND | Off | Write low |
| BLUE_LED | Q106 gate: switches J105 pin 2 (LED-) to ground. LEDs light only with EN_5V high | high, PWM | ESP32 GPIO15 | R159 100k gate to GND | Off | Off |
| BUZZER | Q107 gate: switches the piezo LS101 | tone (square wave) | ESP32 GPIO45 | R162 10k gate to GND (also the strap pull-down) | Silent | Silent |
| USB_PRESENT | U106 TPS22917 ON; GPIO44 through JP103 and 1M | high | VBUS through 33k / 56k | R136 56k to GND | Off without a cable | Off without a cable |
| MAIN_OK | ESP32 GPIO17 (input) | high = main present | Main pack through 10M | R134 4.7M to GND | Follows the pack | Wake source on low |
| WDT RSTn | EN through R148 1k and JP104 | low | TPL5010 open drain | R137 10k to +3.3V on EN | | |
| U101 EN | TPS62177 enable | high | Tied to VSYS | | Always on | Always on |

## 5. I2C address table

One bus, GPIO35 SDA and GPIO36 SCL, 2.2k (R177, R178) to +3.3V SW.

| Address | Device | Supply | How the address is set |
|---|---|---|---|
| 0x40 | U104 INA226 | +3.3V always on | A1 = A0 = GND |
| 0x42 | U17 MAX-M10S, behind the two-FET isolator (Q108, Q109) | +3V3_GNSS (from +3.3V SW through U115) | Fixed default |
| 0x44 | U113 SHT40-AD1B | +3.3V SW | Fixed by part number |
| 0x46 | U114 BMP581 | +3.3V SW through 10 ohm | SDO to GND (0x47 if SDO were high) |
| 0x48 | U14 ADS1115 | +3.3V SW (was +3.3V on V5.1) | ADDR to GND through R37 |
| **0x74** | U109 TCA9539 | +3.3V always on | A1 = A0 = GND (0x75 to 0x77 by strapping) |

No clashes. The ADS1115 also answers the general-call address.

## 6. Circuits added by owner decision

### 6.1 Backup reserve switch (decision 6, gate diode added after review)

Q101 AO3407A, source to BKUP_IN+, drain to the anode of D103. Gate: MAIN_IN+ through **D102 1N4148W** (anode
to MAIN_IN+) and R114 1M, and R115 10M to ground. JP102 (open) across source and drain bypasses the switch.

AO3407A, read from the AOS datasheet Rev 5.1: VGS(th) -1.4 V min, -1.9 V typ, -2.4 V max (magnitudes, at
250 uA), VGS limit +/-20 V, VDS -30 V, gate leakage 100 nA max. 1N4148W (C81598, Basic, 3.0 million in stock):
the JLCPCB listing gives 1 uA maximum reverse current at 75 V; its datasheet was not opened. The forward drop
at the 1.6 uA this network carries is about 0.35 V at 25 C and about 0.5 V at -40 C (my extrapolation from the
usual 1N4148 curve, UNVERIFIED).

Worst-case gate-source voltage (mine):

| Case | Gate | Source | VGS |
|---|---|---|---|
| Main reversed (-18 V), backup 9.6 V | D102 blocks; gate = -(leakage x 10M). About -0.25 V at a typical 25 nA; -10 V if the diode leaked its full listed 1 uA | +9.6 V | **-9.9 V typical; -19.6 V at the listed leakage maximum** |
| Main absent, backup 9.6 V | 0 V | +9.6 V | -9.6 V |
| Main 18 V, backup 9.6 V | (18 - 0.35) x 10/11 = 16.0 V | +9.6 V | +6.4 V |
| Main 18 V, backup missing or flat | 16.0 V | 0 V at the least | +16.0 V |

No case exceeds +/-20 V, so nothing beyond the diode was added. The reversed case rests on the diode's
leakage: 1 uA is the listing's figure at 75 V and the diode here sees under 20 V, but there is no margin left
if a part really leaked 1 uA, and leakage rises with temperature. Bench test 1b measures it.

Hand-over: the switch starts to conduct (250 uA) when the main pack falls to
1.1 x (backup voltage - |Vth|) + diode drop. With 0.35 V for the diode:

| Backup cell voltage | Vth -1.4 V (earliest) | Vth -1.9 V (typical) | Vth -2.4 V (latest) |
|---|---|---|---|
| 9.0 V | main below 8.7 V | 8.2 V | 7.6 V |
| 9.5 V (fresh cell, UNVERIFIED figure) | 9.3 V | 8.7 V | 8.2 V |
| 9.6 V | 9.4 V | 8.8 V | 8.3 V |

- In the cold the diode adds about another 0.15 V to every figure.
- It is fully on (the 78 mOhm maximum is specified at -4.5 V) once main is below about 5.3 V with a 9.0 V
  cell, and always when main is unplugged (gate at 0 V).
- Between those points the FET is partly on. That is acceptable because while main is still above the backup
  less a diode drop the diode-OR takes the load from main anyway.
- **Current drawn from the main pack by this network: (18 - 0.35) / 11 MOhm = 1.60 uA at 18 V, 0.79 uA at
  9 V.** Nothing is drawn from the backup cell.
- With a fresh cell and an early-threshold FET the hand-over starts **above** main's 9 V end of life. See open
  question 2.

### 6.2 MAIN_OK wake line (decision 7)

**The suggested values (10M, BAT54 clamp, 22M to ground) do not work.** With main gone the node has to fall
below 0.25 x VDD = 0.825 V. The ESP32-S3 input leakage is 50 nA max (datasheet v2.2 table 5-4), which alone
is 1.1 V across 22M. A BAT54 leaks about 0.3 to 0.4 uA at 3 V and 25 C (read from the curve in the Nexperia
Rev. 5 sheet; 2 uA max at 25 V), which would hold the node high for good.

As built: **R133 10M** from MAIN_IN+ to the node, **R134 4.7M** to ground, **D106 BAS70H** (low-leakage
Schottky, SOD-123F, C426766) from the node to +3.3V, node to **GPIO17** (RTC pin).

| Condition | Node voltage (mine) | Requirement |
|---|---|---|
| Main 9 V | 2.88 V, or 2.72 V with 50 nA of pin leakage against it | High needs 2.475 V |
| Main 18 V | Clamped: 3.3 V plus the BAS70 drop at about 0.7 uA | Input maximum is VDD + 0.3 V |
| Main gone (0 V, or unplugged) | Leakage x 4.7M. 50 nA pin + a few nA diode = about 0.26 V | Low needs under 0.825 V; that allows 175 nA |

- **Current from the main pack: 1.45 uA at 18 V, 0.61 uA at 9 V.** About 0.7 uA of it goes into the +3.3V
  rail at 18 V, which is far below the rail's own load.
- Clamp voltage: the BAS70 curve I could read (Diodes Inc DS11007) stops at 0.1 mA (0.3 V). At 0.7 uA it
  should be near 0.2 V at 25 C and nearer 0.3 V at -40 C (my extrapolation, UNVERIFIED). That puts the node at
  the VDD + 0.3 V figure in the cold. Bench test 12.
- Clamp leakage: Diodes Inc gives 100 nA max at 50 V, 25 C, and the curve shows 3 to 4 nA at 3 V; about
  120 nA at 75 C. The stocked part is Nexperia BAS70H, whose datasheet could not be opened today (the site
  refused the download): UNVERIFIED for the actual part.
- **Limit when the main pack is unplugged rather than flat:** MAIN_IN+ then floats on 6.3 MOhm to ground (this
  divider in parallel with the reserve-switch gate network) and D101's reverse leakage from the backup-fed
  rail pulls it up. MAIN_OK stays low while that leakage is under about 0.4 uA. PMEG6030ELP is 20 nA typ at
  10 V and 25 C, about 3 uA at 85 C (design-power.md), so the line is good in the cold and at room temperature
  and would read high on a hot bench (above roughly 55 C, my estimate). The MEAS_EN tap reading remains the
  authoritative check.
- Between about 2.6 V and 7.7 V of main the node sits between the logic thresholds. Firmware should treat
  MAIN_OK as "present above 9 V, absent below 2.5 V" and use the ADC tap in between.

### 6.3 Backup voltage tap (decision 8)

A copy of the main tap: Q104 AO3401A from BKUP_IN+ (taken before the reserve switch, so the cell can be read
whether or not it is in use), R129 10k / R130 1.5k, R131 100k and C129 100 nF to **BKUP_SENSE on GPIO2
(ADC1_CH1)**. 9.5 V reads 1.24 V. Both taps share MEAS_EN, but **each has its own 2N7002** (Q103, Q105).
Sharing one driver, as design-power.md open question 5 suggested, would join the two gate dividers at the
floating drain: 1.88 MOhm between an 18 V main and the 9 V cell, which would half turn on the main tap and
push 4.8 uA into a primary cell (mine).

### 6.4 Modem add-on header (owner addition, widened to 8 pins)

J106, 1x08 2.54 mm header, do-not-populate, not in the BOM, on the Iridium sheet.

| Pin | Signal | Default jumper position (bridged 1-2) | Alternate (cut, bridge 2-3) |
|---|---|---|---|
| 1 | +5V (switched modem rail, EN_5V) | | |
| 2 | GND | | |
| 3 | +3.3V (always on) | | |
| 4 | UART TX from the MCU, through R165 0 ohm | JP109: IRI_TX (GPIO41) | SPARE2_TX (GPIO40) |
| 5 | UART RX to the MCU, through R169 100 ohm | JP108: IRI_RX (GPIO42, joined on the MCU side of the 1k) | SPARE2_RX (GPIO9) |
| 6 | Modem on/off | JP107: IRI_ONOFF (GPIO39) | ADDON_EN (GPIO48, R170 100k to GND) |
| 7 | ADDON_STATUS, modem "booted / ready" output | To GPIO6 (RTC pin) through R166 1k, R167 100k to GND. No jumper | |
| 8 | ADDON_AUX | From expander P10, R168 100k to GND. No jumper | |

- With only the 9603 fitted the header is open and adds nothing but a stub to each line: no contention.
- If both were fitted by mistake on the default jumpers, the two RX drivers meet through 1k + 100 ohm: about
  3 mA, no damage. They would also share the on/off line and both hear the MCU's TX.
- Running both modems at once needs the alternate position on all three jumpers; that uses the second spare
  UART pair (GPIO40 / GPIO9), which is then no longer spare.
- The alternates are on the second pair, not GPIO43 / 44, because GPIO43 prints the ROM boot log at every
  reset and would drive an unpowered modem input.
- **GPIO40 is driven high for the whole of download mode.** With the TX jumper in the alternate position the
  add-on's power must be off while flashing (EN_5V is low in download mode, so a modem powered from pin 1 is
  off; one powered from pin 3, the always-on rail, is not).
- Pin 3 is the always-on rail: an add-on must not draw sleep current from it.
- ADDON_AUX is on the expander, so it can change only while EN_3V3SW is high.

### 6.5 Maxbotix terminal J104

| Pin | Signal | On the board |
|---|---|---|
| 1 | Sensor supply | JP105: +5V (default) or +3.3V SW; C147 1 uF |
| 2 | Sensor serial output (sensor pin 5) | R156 10k series, D109 1N5819WS clamp to +3.3V, then MAXB_RX on GPIO18 |
| 3 | **Sensor pin 4, ranging start/stop. Reserved for future use** | Nothing on the board: no pad, no pull, no GPIO (no-connect flag). Reach it at the screw terminal |
| 4 | GND | |

Pin 3 is pulled high inside the sensor to the sensor's own supply, which is 5 V by default. It must never be
driven above that supply, and it must not be wired straight to a 3.3 V GPIO: if it is ever used, give it the
same 10k series resistor and Schottky clamp to +3.3V as pin 2 (for reading), or drive it open-drain (for
holding it low to stop ranging).

### 6.8 Blue LED PWM driver and buzzer (owner requirement, 2026-11-17)

**Blue LEDs.** Two blue LEDs in parallel in the cable, no resistor in the cable, on the 2-way terminal J105.

| J105 pin | Signal |
|---|---|
| 1 | LED+: +5V through **R157 47 ohm, 1206** |
| 2 | LED-: switched to ground by **Q106 AO3400A**. **It is no longer ground** |

- Gate of Q106 from **BLUE_LED on GPIO15** through R158 100 ohm, R159 100k gate to ground (off in reset and sleep).
- Current: (5 V - about 3.1 V) / 47 ohm = about 40 mA for the pair, about 20 mA each if they share equally.
  R157 sets the brightness; it dissipates 75 mW (1206, 250 mW). Two LEDs in parallel on one resistor share
  according to their forward voltages, which nothing here controls.
- **The LEDs light only while +5V is up (EN_5V high)**, so the 5 V buck runs for as long as they are on.
- Q106 is an AO3400A (changed from 2N7002 after the pre-order review, section 6.11): 48 mOhm maximum at a
  2.5 V gate, so it drops about 2 mV at 40 mA from a 3.3 V GPIO.
- GPIO15 drives low for 60 microseconds at power-up, which is harmless here.

**Buzzer.** LS101 Murata **PKLCS1212E40A1-R1** (LCSC C441747, 1,634 in stock, Extended, $1.28): passive piezo
sounder, 12 x 12 x 3 mm. Read from the Murata specification sheet (LCSC copy): operating temperature -40 to
+85 C, sound pressure 75 dB minimum at +/-1.5 Vo-p, 4 kHz square wave, maximum input +/-12.5 Vo-p.

- LS101 between the supply node and the drain of **Q107 AO3400A**; **R160 1k** in parallel with it; gate from
  **BUZZER on GPIO45** through R161 100 ohm; **R162 10k** gate to ground, which is also the GPIO45 strap
  pull-down (the strap sees 10.1k to ground).
- Supply node by **JP106**, 3-pad solder jumper: bridged 1-2 = +3.3V always on (default), 2-3 = +5V (louder,
  needs EN_5V).
- On 3.3 V the piezo sees a 0 to 3.3 V square wave, about the datasheet's test level. R160 draws 3.3 mA while
  the FET is on (1.65 mA average during a tone), nothing when silent.
- Footprint and 3D model from easyeda2kicad (`easyeda:BUZ-SMD_PKLCS1212E40A1-R1`), pads 1 and 2 match the
  symbol; polarity does not matter. Not fit-checked.
- Other stocked options seen: PKMCS0909E4000-R1 (C910763, 9 x 9 mm, -40 to +85 C, 65 dB, 1,236 in stock);
  PKLCS1212E4001-R1 (C113159, 84 dB, 3,632 in stock) is only rated -20 to +70 C.

### 6.9 Qwiic / STEMMA QT connector (owner request, 2026-11-17)

**J111 "QWIIC I2C"**: JST **SM04B-SRSS-TB(LF)(SN)** (LCSC C160404, 13,988 in stock, Extended, $0.215), SH series,
4-pin, 1.0 mm pitch, horizontal surface mount. On the test-pad sheet in its own box.

| Pin | Qwiic signal | Net |
|---|---|---|
| 1 | GND | GND |
| 2 | 3.3 V | **+3.3V SW** (switched by U16, EN_3V3SW) |
| 3 | SDA | I2C_SDA (GPIO35) |
| 4 | SCL | I2C_SCL (GPIO36) |
| 5, 6 | Mounting tabs | GND |

- It is on the existing sensor bus, the one with the 2.2k pull-ups R177 / R178. It is now also the probe point for
  SDA and SCL. The
  pull-ups are on +3.3V SW, the same rail as pin 2, so nothing needed changing.
- **A plugged-in device is powered only while EN_3V3SW is high** and draws nothing in sleep. The rail switch
  U16 (TPS22917) is rated 2 A; the connector is rated 1.0 A per contact (JST SH data sheet). The real limit is
  the 0.5 A of the 3.3 V regulator shared with everything else.
- Footprint and 3D model from easyeda2kicad: `easyeda:CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN`. Pad check: its
  pads 1 to 4 are at the same positions as KiCad's own `JST_SH_SM04B-SRSS-TB_1x04-1MP` footprint (pin 1 at
  x = -1.5 with the contacts at the top), the pad sizes match the JST "side entry" layout (0.6 x 1.55 and
  1.2 x 1.8 mm), and its two mounting pads are numbered 5 and 6, which the symbol ties to ground. The Qwiic
  order (1 GND, 2 3.3 V, 3 SDA, 4 SCL) is the published convention; I did not check it against a cable.
- **Addresses already on the bus** (a Qwiic device must not use one): 0x40 INA226, 0x42 MAX-M10S (only while
  GNSS_EN is high), 0x44 SHT40, 0x46 BMP581, 0x48 ADS1115, 0x74 TCA9539; the ADS1115 also answers the
  general-call address 0x00. Common breakouts that would clash at their default address: INA219, HTU21D,
  Si7021 and PCA9685 (0x40), SHT3x / SHT4x (0x44), TMP102, ADS1015 / ADS1115 and PCF8591 (0x48).
- Most Qwiic boards carry their own pull-ups (commonly 2.2k or 4.7k). Each one fitted goes in parallel with
  the board's 2.2k: one 4.7k board makes 1.5k (2.2 mA), which is fine; several, or 2.2k ones, will pass the
  3 mA the I2C standard allows a device to sink. Cut the pull-up jumpers on added boards.
- Hot-plugging a device onto the live rail will dip +3.3V SW; plug in with the rail off.

### 6.10 Test pads (trimmed 2026-11-17)

Cameron's rule: a net that can already be reached on an exposed pad, terminal or connector gets no test pad.
Four pads remain:

| Pad | Net | Why it stays |
|---|---|---|
| TP103 | SPARE_TX, GPIO43 (UART0 TXD) | The ROM boot log: the only way to see it if USB fails |
| TP104 | SPARE_RX, GPIO44 (UART0 RXD) | UART download if USB fails |
| TP101 | EXP_P01, spare expander pin | Not reachable otherwise |
| TP102 | EXP_P11, spare expander pin | Not reachable otherwise |

Removed, with the place to probe instead. Each "probe at" was checked in the netlist (`docs/schematic-netlist.txt`):

| Removed pad | Probe at | Netlist check |
|---|---|---|
| 3V3 | Add-on header J106 pin 3 | +3.3V includes J106.3 (also JP106 pad 1) |
| 3V3 SW | Top-string terminal J17 pin 1; Qwiic J111 pin 2 | +3.3V SW includes J17.1 and J111.2 |
| 5V | Add-on header J106 pin 1 | +5V includes J106.1 (also JP105 pad 1, JP106 pad 3) |
| 12V | Controller terminal J9 pin 1 | +12V includes J9.1 |
| VSYS | Shunt R117, the regulator-side pad | VSYS includes R117.2 |
| GND (two pads) | Pin 2 of J101, J102; pin 4 of J17, J104; mounting holes | all on GND |
| SDA, SCL | Qwiic J111 pins 3 and 4 | I2C_SDA includes J111.3, I2C_SCL includes J111.4 |
| RESET | Reset button SW101 | EN includes SW101.1 |
| TX2 GPIO40 | Add-on jumper JP109, pad 3 | SPARE2_TX is JP109.3 and the module pin only |
| RX2 GPIO9 | Add-on jumper JP108, pad 3 | SPARE2_RX is JP108.3 and the module pin only |
| EXP_INT | Expander U109 pin 1 only (removed on purpose; no-connect flag) | not reachable on a pad |
| PG_3V3 | R102, the end away from +3.3V | U101.7 and R102 (pull-up kept) |
| INA_ALERT | R120, the end away from +3.3V | U104.3 and R120 (pull-up kept) |
| WDT_DELAY | R146 or the R147 pads | U110.3, R146, R147 |
| MAXB_PIN4 | Screw terminal J104 pin 3 | J104.3 only, no-connect flag |
| EXP_P12 to EXP_P17 | Expander pins 15 to 20; not practical. Use P01 or P11 | no-connect flags |

All of the expected probe points were found; no pad had to be kept. Two cautions: J106 is not fitted, so 3V3
and 5V are reached on its bare through-hole pads; and the second UART pair is reached on a 1 mm solder-jumper
pad, which is a probe point, not somewhere to solder a cable.

### 6.11 Changes from the pre-order review (docs/pre-order-review.md), approved 2026-11-17

No existing reference changed; the netlist differs from the routed one only by the lines below (checked with
`tools/netdiff.py`: 197 of 200 nets identical, +3.3V gains C149.2 and C150.2, the two CT pins gain a capacitor).

**Finding 3 (closed): Q106 and Q107 are now AO3400A** (LCSC C20917, Basic, 1,172,025 in stock), same SOT-23
footprint. From the Alpha & Omega AO3400A datasheet, Rev 3, December 2011 (LCSC copy for C20917):

- RDS(on) is specified at VGS = 2.5 V, ID = 3 A: 24 mOhm typical, 48 mOhm maximum (also 32 mOhm at 4.5 V).
- VGS(th) 0.65 / 1.05 / 1.45 V at 250 uA. VGS limit +/-12 V. VDS 30 V.
- Pin order: the datasheet's SOT23 top view letters the single lead D and the two leads on the other side G
  (beside the pin-1 dot) and S. That is 1 gate, 2 source, 3 drain in standard SOT-23 numbering, the same as the
  symbol and footprint in use. The sheet letters the leads; it does not print pin numbers.
- The other 2N7002s (Q103, Q105, the tap drivers, microamps) stay, as the review says.

**Finding 2 (closed for U16 and U111): slow-start capacitors.** From TI TPS22917 SLVSDW8B: pin 4 CT, "Connect
capacitor from this pin to VIN"; section 9.3.2, "A capacitor to VIN on the CT pin sets the slew rate of VOUT";
CT voltage rating 7 V. The 3.6 V rows of the switching table give 1.6 us/pF rise time, 3.8 us/pF turn-on time and
a slew constant of 1900 (mV/us) x pF; with CT open the slew is 44 mV/us and the rise time 65 us.

| Switch | Capacitor | Rail capacitance (nominal, from the netlist) | Rise time, 1 nF | Peak inrush, 1 nF | Peak inrush, CT open |
|---|---|---|---|---|---|
| U16, +3.3V SW | **C149** 1 nF 0402, CT to +3.3V | C39 10 uF + C41 10 uF (behind bead FB1) + C40, C144, C145, C146 0.4 uF = 20.4 uF | 1.6 ms (turn-on 3.8 ms) | 1.9 mV/us x 20.4 uF = **39 mA** | 0.90 A |
| U111, +3V3_LORA | **C150** 1 nF 0402, CT to +3.3V | C142 10 uF + C143 0.1 uF = 10.1 uF, plus whatever is inside the E22 | 1.6 ms (turn-on 3.8 ms) | **19 mA**, plus 1.9 mA per uF inside the module | 0.44 A |

- Part: FH 0402B102K500NT, 1 nF 50 V X7R 0402, LCSC C1523, Basic, 4.2 million in stock. There was no 1 nF on the
  BOM; this adds one line.
- These are the table's 3.6 V figures used at 3.3 V; TI's 1.8 V row is slower still, so the real rise is not
  faster than 1.6 ms. Anything plugged into the Qwiic connector or the top-string terminal adds 1.9 mA per uF.
- Firmware must now wait about 5 ms after raising EN_3V3SW or LORA_EN before using the rail (it was 0.2 ms).
- **U115 (GNSS rail) was left with CT open.** Its rail has C148 1 uF plus the MAX-M10S's own decoupling, so the
  step is about 44 mA, not most of an amp, and it draws from the 20 uF already charged on +3.3V SW behind U16's
  80 mOhm rather than straight from the regulator. The capacitance inside the MAX-M10S was not read from a
  u-blox document (UNVERIFIED); bench test 27 covers it.
- The reviewer's firmware rule still applies and is in the list: REG_SLEEP high before any rail is switched.

**Finding 4 (recorded): firmware-only sequencing.** All five rules are now in section 13: (a) rule 2a, (b) new
rule 22 (it was only in design-mcu.md 5.3), (c) rule 2, (d) new rule 19, (e) new rule 20.

Findings 1 (socket height, coordinator's build notes), 5, 6 and 7 need no schematic change and were not touched.

### 6.6 Panel power switch (owner addition)

**J110**, 2-way screw terminal "SWITCH" (KF128-2.54-2P, C474920), in series with the whole board supply: pin 1
to the diode-OR node VIN_OR (after D101, D103, D104 and the TVS D105), pin 2 to the new net **VIN_SW**, which
carries the bulk capacitor C124, the damper footprint, the shunt R117 and so VSYS. **JP110 "SW BYPASS"**, a
2-way solder jumper across the two pins, open by default, for bench use without a switch.

The MAIN_OK divider, the reserve-switch gate network and both voltage taps are on the battery side of the
diodes and are not affected. **C124 (10 uF) and the damper footprint R116 / C125 were moved from VIN_OR to
VIN_SW**, for the reason in (2) below. Only the TVS is left on the battery side.

**(1) What still draws current with the switch open (storage).** 25 C, mine, from the figures already cited.

| Path | From | Typical | Maximum that a datasheet gives |
|---|---|---|---|
| Reserve-switch gate network (D102, R114, R115) | Main, 18 V | 1.60 uA | 1.60 uA |
| MAIN_OK: R133 10M into the clamp D106 and the dead +3.3V rail | Main, 18 V | about 1.75 uA | 1.8 uA |
| TVS D105 at 18 V, through D101 | Main | not given | 1 uA (at 20 V) |
| Main tap Q102, off | Main | not given | 1 uA (at 30 V) |
| D104 reverse, into the VBUS net | Main | about 0.03 uA | 1 uA (at 60 V) |
| D103 reverse, through Q101's body diode into the backup cell | Main | 0.02 uA | 1 uA (at 60 V) |
| **Main pack total** | | **about 3.4 uA** | **about 7.4 uA** |
| Backup tap Q104, off | Backup | not given | 1 uA |
| Reserve switch Q101, off (main present) | Backup | not given | 1 uA; it has nowhere to go but the leakages above |
| **Backup cell, main fitted** | | **nanoamps, and D103 leaks about 0.02 uA INTO it** | about 2 uA |
| Backup cell, main NOT fitted: Q101 is on and the cell feeds the TVS, D101 and D104 leakages | Backup | tens of nanoamps | about 3 uA |

- 3.4 uA is about 30 mAh a year from the main pack. With the board switched off the +3.3V rail is dead, so the
  whole of the MAIN_OK current (18 V / 10M) goes through the clamp into the dead rail instead of being split
  with R134. It is microamps into a rail with many loads and does nothing, but it is why the figure is 1.75
  and not 1.45.
- Nothing downstream of the switch draws anything: the shunt, INA226 inputs and all three regulators are on
  VIN_SW / VSYS.
- For long storage the lowest drain is with both batteries unplugged; the next best is main fitted and the
  backup unplugged.

**(2) Closing the switch onto discharged capacitors.**

- Downstream of the switch: C124 and the regulator input capacitors C101, C105, C106, C115, C116, 60 uF
  nominal, about 24 uF at 18 V with the derating assumed in design-power.md. Upstream: nothing but the TVS and
  the diode capacitance.
- Every switch-on is therefore the hot-plug event that design-power.md section 2 finding 8 describes, moved
  from "when the pack is plugged in" to "every time the switch closes", and it now happens at the switch
  contacts. The charge is small (0.4 mC, 4 mJ). The peak current is set only by the resistance of the pack,
  leads, Schottky, switch and shunt: with 0.5 ohm in total it is about 36 A for about 12 microseconds (mine).
  The Schottky's surge rating was not read (UNVERIFIED).
- With lead inductance the downstream node can ring towards twice the pack voltage. The TVS sits on the
  battery side but is connected through the closed switch at that moment, so it still clamps. The TPS62177
  limit is 30 V, as before: bench test 20.
- **Had C124 stayed upstream**, closing the switch would have dumped a charged 10 uF straight into the
  discharged downstream capacitors through the contacts with only milliohms in the way: hundreds of amps for
  under a microsecond, which is what welds small switch contacts. That is why it moved.
- **The damper belongs on the downstream side, with the capacitors it damps, and has been moved there**
  (R116 1 ohm + C125 10 uF, still not fitted). Fit it if bench test 20 shows ringing over about 26 V.
- Plugging a pack in with the switch open is now harmless: there is nothing to charge.
- Opening the switch under load: the lead inductance kicks the battery side up, where the TVS is. The
  regulators see their input fall; the bucks are off or drop out, nothing latches.
- The 9 V backup: with the switch open the board is off whatever the batteries do, so no false "main lost"
  message is possible. Closing the switch with only the backup fitted starts the board from the backup, as
  intended.

**(3) Switch rating needed.** Continuous current through the switch is at most about 1.6 A (12 V at 1 A from a
9 V pack) plus about 0.25 A for the 3.3 V rail, and 1.5 A bursts on the backup at about 5.5 V. Use a switch
rated **3 A DC or more at 24 V DC or more**, with a contact resistance of 50 mOhm or less: 50 mOhm is 75 mV at
1.5 A, which comes straight off the backup's dropout margin (design-power.md 6.6). The KF128 terminal is listed
at 8 A. A signal-level slide or tactile switch is not suitable because of the inrush in (2).

**USB with the switch open.** The USB bench path is unchanged: VBUS reaches the LDO, U106 and +3.3V directly,
so with the switch open the ESP32 still runs, flashes and talks over USB, and the sensors, LoRa, GNSS and the
expander work. What does not: +5V and +12V (no VSYS), so no Iridium and no controller port; the INA226 reads
nothing. The USB OR diode D104 now feeds VIN_SW (coordinator edit after my report), so on USB alone VSYS is held
near VBUS with the switch open as well, and the TPS62177 switch-node concern I raised is closed.

### 6.7 USB-C receptacle: vertical (owner change)

**HRO TYPE-C-31-M-06** (Korean Hroparts, LCSC C129019, 928 in stock, Extended, $0.88), 24-pin, vertical: the
plug goes in from above the board. Body 8.94 x 3.16 mm, 9.3 mm high. It has four through-hole shell legs and
two locating pegs, which is what a hand-plugged vertical connector needs. The same drawing covers
TYPE-C-31-M-07 (C530608, 463 in stock, $0.65), identical land pattern, 10.4 mm high: a drop-in alternative.
No 16-pin USB 2.0 vertical part with useful stock was found (the vertical parts JLCPCB lists besides these two
are 6-pin power-only or under 100 in stock).

- **Land pattern:** from the HRO drawing "RECOMMENDED PCB LAYOUT (TOP VIEW)" (LCSC's copy for C129019, drawn
  2021.4.20), read from a 500 dpi render of the drawing, not from text. 24 pads 0.30 mm wide at 0.50 mm pitch
  in two rows, each pad from 0.41 to 1.26 mm from the centre line (0.30 x 0.85 mm, centres at +/-0.835 mm);
  row A on top with A1 at the left, row B below with B12 at the left; four shell holes 0.70 mm in 1.10 mm pads
  at (+/-2.40, +/-2.15); a 0.65 mm peg hole at x = -3.75 and a 1.00 x 0.60 mm peg slot at x = +3.75, both
  unplated. I checked the dimension chain against pixel measurements of the drawing (pitch, 4.80, 7.50 and
  4.30 all agree). The footprint loads in KiCad and plots as drawn. **Not yet fit-checked against a part.**
- The shell pads follow the drawing: a 0.70 mm hole in a 1.10 mm pad is a 0.20 mm annular ring. Widen it if
  the board house objects; there is 0.34 mm to the nearest signal pad.
- **Pins:** all 24 checked against the table on the drawing (A1/A12/B1/B12 GND, A4/A9/B4/B9 VBUS, A5 CC1, B5
  CC2, A6/B6 D+, A7/B7 D-, A8/B8 SBU, the rest SuperSpeed). Wiring is the same USB 2.0 circuit as before; the
  eight SuperSpeed pins and two SBU pins carry no-connect flags; the shell goes to ground.
- The symbol is KiCad's `Connector:USB_C_Receptacle`.
- The footprint in use is now the easyeda2kicad download `easyeda:TYPE-C-USB-SMD_TYPE-C-31-M-06` (coordinator
  edit), with the shell pads renamed S1 by `tools/fix_easyeda.py`. The pad check passes against it. My
  hand-drawn footprint from the HRO drawing is still in `lib/buoy_node.pretty`, unused; I have not compared the two.

## 7. Sleep-current additions to design-power.md section 12

At the main pack, 18 V, 25 C. Loads on +3.3V are multiplied by 0.26 as in that section.

| Item | Typical uA | Maximum uA | Source |
|---|---|---|---|
| Reserve-switch gate network (D102, R114, R115) | 1.60 | 1.60 | mine, straight from the pack |
| MAIN_OK divider and clamp | 1.45 | 1.45 | mine, straight from the pack |
| TCA9539 standby, 0.9 uA typ / 4 uA max at 3.3 V | 0.23 | 1.0 | TI SCPS202C x 0.26. Needs every expander pin at a rail: firmware must drive the spare pins P11 to P17 low |
| TPS22917 off, three more (LoRa, sensor rail; GNSS switch is unpowered) | 0.005 | 0.05 | 10 nA typ / 100 nA max each, TI SLVSDW8B, x 0.26 |
| TPL5010 | 0.009 | 0.013 | 35 nA typ / 50 max, design-mcu.md, x 0.26 |
| Second tap (Q104, Q105 off) | not given | 1.1 | Same parts as the main tap; drawn from the backup cell, not the pack |
| PE4259 supply | 0 | 0 | Moved to +3.3V SW after review. pSemi datasheet: 9 uA typ, 20 uA max at 3 V, which would have been 2.3 to 5 uA at the pack |
| MAX3491 in shutdown, NC7WZ14 | UNVERIFIED | UNVERIFIED | As V5.2. JLCPCB lists 1 uA for the NC7WZ14 |

So the power section's "about 11 uA typical" becomes about 14.3 uA typical before the ESP32 and the
unverified line. The two owner additions on the main input cost 3.05 uA of that.

## 8. BOM summary

92 BOM lines, 212 fitted parts. 46 lines are JLCPCB Basic and 46 Extended (answers from the JLCPCB parts API on
2026-11-17, stored in `docs/bom-jlc.json`). "JLCPCB part" is the part the LCSC number resolves to today; check it
against the Value column.

| References | Qty | Value | Footprint | LCSC | JLCPCB part | Stock | Type |
|---|---|---|---|---|---|---|---|
| A2 | 1 | SS4-10-3.00-L-D-K-TR socket (9603N) | Iridium_9603 | C5337023 | SS4-10-3.00-L-D-K-TR | 9 | Extended |
| BT1 | 1 | Keystone 2998, 6.8 mm cell | BatteryHolder_Keystone_2998_1x6.8mm | C238096 | 2998 | 61 | Extended |
| C6 | 1 | 1 uF | C_0805_2012Metric | C28323 | CL21B105KBFNNNE | 4,144,192 | Basic |
| C7, C102, C107, C108, C109, C114, C117 ... (22) | 22 | 100nF | C_0603_1608Metric | C14663 | CC0603KRX7R9BB104 | 32,269,301 | Basic |
| C14 | 1 | 100uF 6.3V | C_1206_3216Metric | C15008 | CL31A107MQHNNNE | 2,286,442 | Basic |
| C39, C41 | 2 | 10 uF | C_0805_2012Metric | C15850 | CL21A106KAYNNNE | 8,957,724 | Basic |
| C40 | 1 | 0.1 uF | C_0805_2012Metric | C49678 | CC0805KRX7R9BB104 | 23,426,504 | Basic |
| C101, C105, C106, C115, C116, C124, C142 | 7 | 10uF | C_1206_3216Metric | C13585 | CL31A106KBHNNNE | 4,312,054 | Basic |
| C103, C104, C111, C112, C121, C122, C123, C134 | 8 | 22uF | C_1206_3216Metric | C12891 | CL31A226KAHNNNE | 2,635,064 | Basic |
| C113 | 1 | 470uF | CP_Elec_6.3x7.7 | C46550459 | MA10V470M6X8 | 36,523 | Extended |
| C120 | 1 | 10pF | C_0603_1608Metric | C1634 | CL10C100JB8NNNC | 1,908,616 | Basic |
| C130, C131, C133, C141, C147, C148 | 6 | 1uF | C_0603_1608Metric | C15849 | CL10A105KB8NNNC | 12,578,425 | Basic |
| C149, C150 | 2 | 1nF | C_0402_1005Metric | C1523 | 0402B102K500NT | 4,224,444 | Basic |
| D2 | 1 | SAT | LED_0805_2012Metric | C2297 | KT-0805G | 3,141,147 | Basic |
| D3 | 1 | PWR | LED_0805_2012Metric | C84256 | NCD0805R1 | 3,423,003 | Basic |
| D5, D107 | 2 | B5819W | D_SOD-123 | C8598 | B5819W SL | 716,553 | Basic |
| D6 | 1 | GPS red | LED_0402_1005Metric | C71911 | 16-213SDRC/S530-A3/TR8 | 35,640 | Extended |
| D7 | 1 | PSM712 | SOT-23 | C32677 | PSM712-LF-T7 | 121,019 | Basic |
| D101, D103, D104 | 3 | PMEG6030ELP | D_SOD-128 | C2908821 | PMEG6030ELPX | 3,243 | Extended |
| D102 | 1 | 1N4148W | D_SOD-123 | C81598 | 1N4148W | 3,048,615 | Basic |
| D105 | 1 | SMAJ20A | D_SMA | C148209 | SMAJ20A | 1,854 | Extended |
| D106 | 1 | BAS70H | D_SOD-123F | C426766 | BAS70H,115 | 202,451 | Extended |
| D108 | 1 | STATUS red | LED_0603_1608Metric | C2286 | KT-0603R | 8,630,988 | Basic |
| D109 | 1 | 1N5819WS | D_SOD-323 | C191023 | 1N5819WS | 3,730,479 | Basic |
| FB1, FB2 | 2 | 1.5k@100MHz | R_0805_2012Metric | C96710 | GZ2012D152TF | 12,425 | Extended |
| FB101 | 1 | BLM31PG330SN1L | L_1206_3216Metric | C74090 | BLM31PG330SN1L | 57,579 | Extended |
| IC1 | 1 | PE4259-63 | SOT-363_SC-70-6 | C470892 | PE4259-63 | 14,032 | Extended |
| J1, J17, J104 | 3 | KF128-2.54-4P | CONN-TH_4P-P2.54_KF128-2.54-4P | C474922 | KF128-2.54-4P | 10,398 | Extended |
| J9 | 1 | CONTROLLER KF128-2.54-4P | CONN-TH_4P-P2.54_KF128-2.54-4P | C474922 | KF128-2.54-4P | 10,398 | Extended |
| J12 | 1 | SMA 132134 | SMA_Amphenol_132134-11_Vertical | C3174425 | 132134 | 908 | Extended |
| J14 | 1 | U.FL-R-SMT-1_10_ | HRS_U.FL-R-SMT-1_10_ | C88373 | U.FL-R-SMT-1(10) | 11,807 | Extended |
| J101 | 1 | MAIN 9-18V | CONN-TH_P2.54_KF128-2.54-2P | C474920 | KF128-2.54-2P | 13,010 | Extended |
| J102 | 1 | BACKUP 9V | CONN-TH_P2.54_KF128-2.54-2P | C474920 | KF128-2.54-2P | 13,010 | Extended |
| J103 | 1 | TYPE-C-31-M-06 | TYPE-C-USB-SMD_TYPE-C-31-M-06 | C129019 | TYPE-C-31-M-06 | 928 | Extended |
| J105 | 1 | KF128-2.54-2P | CONN-TH_P2.54_KF128-2.54-2P | C474920 | KF128-2.54-2P | 13,010 | Extended |
| J110 | 1 | SWITCH KF128-2.54-2P | CONN-TH_P2.54_KF128-2.54-2P | C474920 | KF128-2.54-2P | 13,010 | Extended |
| J111 | 1 | QWIIC I2C | CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN | C160404 | SM04B-SRSS-TB(LF)(SN) | 13,713 | Extended |
| L101 | 1 | 10uH | L_Changjiang_FXL0420 | C177242 | FXL0420-100-M | 198,732 | Extended |
| L102, L103 | 2 | 10uH | L_Changjiang_FXL0630 | C167223 | FXL0630-100-M | 371,722 | Extended |
| LS101 | 1 | PKLCS1212E40A1-R1 | BUZ-SMD_PKLCS1212E40A1-R1 | C441747 | PKLCS1212E40A1-R1 | 1,634 | Extended |
| Q101 | 1 | AO3407A | SOT-23 | C15155 | AO3407A | 17,213 | Extended |
| Q102, Q104 | 2 | AO3401A | SOT-23 | C15127 | AO3401A | 1,422,167 | Basic |
| Q103, Q105 | 2 | 2N7002 | SOT-23 | C8545 | 2N7002 | 6,149,874 | Basic |
| Q106, Q107 | 2 | AO3400A | SOT-23 | C20917 | AO3400A | 1,172,025 | Basic |
| Q108, Q109 | 2 | BSS138 | SOT-23 | C40912 | BSS138-7-F | 381,279 | Extended |
| R2, R37 | 2 | 10k | R_0805_2012Metric | C17414 | 0805W8F1002T5E | 46,801,719 | Basic |
| R7, R8 | 2 | 330 | R_0603_1608Metric | C23138 | 0603WAF3300T5E | 2,580,001 | Basic |
| R9, R10, R104, R110, R141, R142, R165 | 7 | 0 | R_0603_1608Metric | C21189 | 0603WAF0000T5E | 16,470,603 | Basic |
| R31, R39, R50, R51, R103, R107, R109 ... (17) | 17 | 10k | R_0603_1608Metric | C25804 | 0603WAF1002T5E | 44,597,517 | Basic |
| R42, R49 | 2 | 3.3k | R_0603_1608Metric | C22978 | 0603WAF3301T5E | 4,188,604 | Basic |
| R45, R177, R178 | 3 | 2.2k | R_0603_1608Metric | C4190 | 0603WAF2201T5E | 4,380,060 | Basic |
| R48 | 1 | 1k | R_0402_1005Metric | C11702 | 0402WGF1001TCE | 30,460,682 | Basic |
| R52, R53 | 2 | 510 | R_0603_1608Metric | C23193 | 0603WAF5100T5E | 3,569,568 | Basic |
| R101, R121, R122, R127, R128 | 5 | 470k | R_0603_1608Metric | C23178 | 0603WAF4703T5E | 802,545 | Basic |
| R102, R120, R125, R131, R132, R144, R149 ... (18) | 18 | 100k | R_0603_1608Metric | C25803 | 0603WAF1003T5E | 14,139,951 | Basic |
| R105 | 1 | 51k | R_0603_1608Metric | C23196 | 0603WAF5102T5E | 2,539,225 | Basic |
| R106, R124, R130 | 3 | 1.5k | R_0603_1608Metric | C22843 | 0603WAF1501T5E | 2,805,016 | Basic |
| R108, R145, R148, R150, R160, R163, R166, R175 | 8 | 1k | R_0603_1608Metric | C21190 | 0603WAF1001T5E | 31,664,835 | Basic |
| R111 | 1 | 120k | R_0603_1608Metric | C25808 | 0603WAF1203T5E | 1,038,845 | Basic |
| R112 | 1 | 20k | R_0603_1608Metric | C4184 | 0603WAF2002T5E | 5,341,447 | Basic |
| R114, R143 | 2 | 1M | R_0603_1608Metric | C22935 | 0603WAF1004T5E | 5,279,929 | Basic |
| R115, R133 | 2 | 10M | R_0603_1608Metric | C7250 | 0603WAF1005T5E | 976,142 | Basic |
| R117 | 1 | 20mR | R_2512_6332Metric | C500741 | LR2512D-3W-20mR-1% | 3,262 | Extended |
| R118, R119, R155 | 3 | 10 | R_0603_1608Metric | C22859 | 0603WAF100JT5E | 5,467,889 | Basic |
| R126 | 1 | 4.7k | R_0603_1608Metric | C23162 | 0603WAF4701T5E | 14,849,123 | Basic |
| R134 | 1 | 4.7M | R_0603_1608Metric | C23163 | 0603WAF4704T5E | 111,290 | Extended |
| R135 | 1 | 33k | R_0603_1608Metric | C4216 | 0603WAF3302T5E | 2,792,791 | Basic |
| R136 | 1 | 56k | R_0603_1608Metric | C23206 | 0603WAF5602T5E | 648,091 | Basic |
| R139, R140 | 2 | 5.1k | R_0603_1608Metric | C23186 | 0603WAF5101T5E | 18,881,080 | Basic |
| R146 | 1 | 124k | R_0603_1608Metric | C22788 | 0603WAF1243T5E | 232,473 | Extended |
| R157 | 1 | 47 | R_1206_3216Metric | C17969 | 1206W4F470JT5E | 311,046 | Extended |
| R158, R161, R169 | 3 | 100 | R_0603_1608Metric | C22775 | 0603WAF1000T5E | 10,559,545 | Basic |
| SW101 | 1 | RESET | SW_Push_1P1T_XKB_TS-1187A | C318884 | TS-1187A-B-A-B | 778,366 | Basic |
| SW102 | 1 | BOOT / USER | SW_Push_1P1T_XKB_TS-1187A | C318884 | TS-1187A-B-A-B | 778,366 | Basic |
| U3 | 1 | MAX3491ESD (Tudi) | SOIC-14_3.9x8.7mm_P1.27mm | C53286104 | MAX3491ESD-TUDI | 2,412 | Extended |
| U5 | 1 | NC7WZ14P6X | SOT-363_SC-70-6 | C50793 | NC7WZ14P6X | 9,445 | Extended |
| U14 | 1 | ADS1115IDGSR | VSSOP-10_3x3mm_P0.5mm | C37593 | ADS1115IDGSR | 5,274 | Extended |
| U15 | 1 | SP3485EN-L/TR | SOIC-8_3.9x4.9mm_P1.27mm | C8963 | SP3485EN-L/TR | 374,041 | Basic |
| U16, U106, U111, U115 | 4 | TPS22917DBVR | SOT-23-6 | C2681320 | TPS22917DBVR | 18,960 | Extended |
| U17 | 1 | MAX-M10S-00B | ublox_MAX | C4153167 | MAX-M10S-00B | 590 | Extended |
| U101 | 1 | TPS62177DQCR | WSON-10-1EP_2x3mm_P0.5mm_EP0.84x2.4mm | C91241 | TPS62177DQCR | 9,991 | Extended |
| U102 | 1 | TPS62933FDRLR | SOT-583-8 | C5219272 | TPS62933FDRLR | 3,177 | Extended |
| U103 | 1 | TPS62933DRLR | SOT-583-8 | C3200405 | TPS62933DRLR | 2,687 | Extended |
| U104 | 1 | INA226AIDGSR | VSSOP-10_3x3mm_P0.5mm | C49851 | INA226AIDGSR | 54,992 | Extended |
| U105 | 1 | AP2112K-3.3TRG1 | SOT-23-5 | C51118 | AP2112K-3.3TRG1 | 26,501 | Extended |
| U107 | 1 | ESP32-S3-WROOM-1-N8 | ESP32-S3-WROOM-1 | C2913198 | ESP32-S3-WROOM-1-N8 | 5,858 | Extended |
| U108 | 1 | USBLC6-2SC6 | SOT-23-6 | C7519 | USBLC6-2SC6 | 37,551 | Extended |
| U109 | 1 | TCA9539PWR | TSSOP-24_4.4x7.8mm_P0.65mm | C131972 | TCA9539PWR | 4,527 | Extended |
| U110 | 1 | TPL5010DDCR | TSOT-23-6 | C473912 | TPL5010DDCR | 68,089 | Extended |
| U112 | 1 | E22-900M22S | WIRELM-SMD_E22-900M22S | C411293 | E22-900M22S | 1,366 | Extended |
| U113 | 1 | SHT40-AD1B-R2 | Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad | C2909890 | SHT40-AD1B-R2 | 13,450 | Extended |
| U114 | 1 | BMP581 | LGA-10_L2.0-W2.0-P0.50-TL_BMP581 | C5362283 | BMP581 | 9,787 | Extended |

A2 is the Samtec socket only (SS4-10-3.00-L-D-K-TR, see the build notes at the end). The Iridium 9603N modem
plugs into it and is fitted by the owner.

Footprints left empty (DNP, not in the table): C110 (5 V feed-forward 10 pF), R116 and C125 (hot-plug damper,
1 ohm 1206 and 10 uF), R147 (22k watchdog bench value), C136 and C137 (USB 10 pF), J106 (add-on header).

Not in the BOM (copper only or no part): the solder jumpers JP2, JP3, JP4, JP101 to JP110, test pads TP101 to
TP104, mounting holes H1 to H4.

Thin stock (under 2,000): SS4-10-3.00-L-D-K-TR socket, MAX-M10S-00B, Keystone 2998, TYPE-C-31-M-06, SMA 132134,
E22-900M22S, SMAJ20A. Through-hole parts that JLCPCB will treat as hand or wave soldered: J1, J9, J17, J101, J102,
J104, J105, J110 (KF128), J12 (SMA). The vertical USB-C J103 is surface mount with four through-hole shell legs.

## 9. Deviations from the design documents, and conflicts resolved

Rule applied: design-mcu.md wins on GPIO assignment, design-power.md wins on the power circuit, owner
decisions win over both, a datasheet wins over a document.

Conflicts between the two documents:

| # | Subject | design-power.md | design-mcu.md | As built |
|---|---|---|---|---|
| 1 | EN_5V, EN_12V, REG_SLEEP, MAIN_SENSE pins | GPIO4, 5, 6, 8 | GPIO38, 8, 21, 1 | design-mcu.md |
| 2 | MEAS_EN | GPIO7 | GPIO2 | Expander P06 (owner addition) |
| 3 | INA_ALERT, PG_3V3 | "optional GPIO" | pads only | No pad (dropped 2026-11-17 for routing space): probe INA_ALERT at R120 or U104 pin 3, PG_3V3 at R102 or U101 pin 7. Both keep their 100k pull-ups |
| 4 | USB_PRESENT | "an ESP32 GPIO" | GPIO44 through 1M and a jumper | design-mcu.md (JP103, R143) |
| 5 | Modem bulk capacitor | 470 uF polymer at the modem (C15) | not covered; owner decision 10 keeps V5.1's 100 uF | Both fitted: C113 470 uF after the bead on the regulator sheet, C14 100 uF at the modem. Leave one out if the bench test says so |
| 6 | Main present | analogue only | analogue only, no wake | Both superseded by owner decision 7 (MAIN_OK) |
| 7 | Backup measurement | optional second tap sharing Q2 | not covered | Second tap with its own driver FET (section 6.3) |

Deviations from the documents, each deliberate:

1. **Option pins, their solder jumpers and the 32 kHz crystal footprint are gone** (design-mcu.md 1.6). The
   owner additions used the pins: GPIO15 is BLUE_LED and GPIO16 is WDT_WAKE, so a 32 kHz crystal is no longer
   possible. The reserved two-way controller link
   (CTRL_TX, CTRL_DE) has no pins: MAX3491 DE and DI are tied to ground.
2. **MAIN_OK values** differ from the owner's suggestion (section 6.2), because the suggestion fails on
   leakage.
3. **Status LED is active high from the expander** (1k, red, to ground), not active low from +3.3V. An
   expander input held near but below VCC by an unlit LED raises its supply current (TI SCPS202C 9.2.1.2); with
   a pull-down the pin rests at ground. Red (KT-0603R, C2286, 1.8 to 2.4 V) because the green 0603 parts in
   stock need about 3.3 V.
4. **Blue LED**: driven from +5V through 47 ohm and a low-side AO3400A with PWM on GPIO15 (section 6.8), not
   from a logic pin as on V5.1 and in design-mcu.md. J105 pin 2 is the switched LED-, not ground.
5. **Pull values kept from the V5.2 drawing where it already had one**: TOP_DE 10k (document: 100k), TOP_nRE
   10k (100k), EN_3V3SW 10k (100k). Stronger than asked, same sense.
6. **One-wire pull-up R45 changed from 4.7k to 2.2k** and **the ADS1115 moved from +3.3V to +3.3V SW**, both
   as design-mcu.md asks. The I2C pull-ups (R177, R178, 2.2k) are new on the top-string sheet; V5.2 had them
   on the sheet that was dropped.
7. **Controller port logic changed for the active-high EN_12V.** On V5.2 the active-low enable drove the
   MAX3491 /RE directly and one inverter made the bias enable. Now EN_12V goes into the first inverter, whose
   output is /RE and also feeds the second inverter (it was unused, input grounded), whose output is the bias
   enable. No part added. The MAX3491 and the inverter stay on always-on +3.3V as on V5.2: this answers
   design-mcu.md open question 9. RO has a new 1k (R175) to GPIO4.
8. **USBLC6**: both pins of each channel are tied to the line (pins 1 and 6 on D-, pins 3 and 4 on D+), on
   the connector side of the 0 ohm series resistors, as on V5.2. The netlist does not rely on the link inside
   the part.
9. **LoRa ANT pad 21 is not connected.** The antenna goes on the module's IPEX socket, as design-mcu.md
   recommends. The optional pi network and pad were not drawn.
10. **GNSS TXD, RXD, EXTINT, TIMEPULSE pads, the IRI_NETAV pad and the MAXB "USB_PRESENT" pad of design-mcu.md
    1.6 were not added.** TIMEPULSE and network-available already drive LEDs as on V5.1. MAXB_PIN4 had a pad; it was dropped with nine others (section 6.10).
11. **GNSS power**: V_IO and VCC moved from +3.3V SW to the new +3V3_GNSS rail; the coin-cell charge path (D5,
    R49) stays on +3.3V SW as on V5.1. D5 had no part number ("0.5A/40V/420mV"); it is now B5819W (C8598). D6
    is a red 0402 LED (a green one would not light from TIMEPULSE through 1k).
    **PE4259 (IC1) supply moved from +3.3V to +3.3V SW after review.** Read from the pSemi PE4259 datasheet:
    supply current 9 uA typical, 20 uA maximum (VDD = 3 V, VCTRL = 3 V); supply 1.8 to 3.3 V; absolute maximum
    on any DC input VDD + 0.3 V. That last figure means CTRL must not be high while VDD is off, and CTRL is
    IRI_ONOFF. So: firmware must have EN_3V3SW high before IRI_ONOFF goes high, and R174 100k was added in
    series with CTRL so a mistake costs about 30 uA into the pin instead of an unlimited current. The datasheet
    says nothing about RF applied with VDD off; with the modem off there is none from the board, and a GNSS
    antenna signal is microvolts. With VDD off the switch state is undefined, which does not matter while both
    radios are off.
12. **C6 on the switched-rail input had both ends on +3.3V on V5.1 and V5.2** (it did nothing). Its top end now
    goes to ground. This is a correction to the carried-over drawing.
13. **TVS D105** uses the generic Zener symbol (pin 1 cathode to VIN_OR) so the polarity of the unidirectional
    part is explicit; KiCad's SMAJ20A symbol does not name its cathode.
14. **AO3407A uses KiCad's AO3401A symbol** (same SOT-23 pinout: 1 gate, 2 source, 3 drain); KiCad has no
    AO3407A.
15. **Footprints changed to KiCad stock ones** on carried-over parts whose V5.1 libraries are missing here:
    MAX-M10S to `RF_GPS:ublox_MAX`, PE4259 and NC7WZ14 to `SOT-363_SC-70-6`, MAX3491 to `SOIC-14_3.9x8.7mm`,
    ADS1115 to `VSSOP-10_3x3mm_P0.5mm`. Pad numbers match the symbols (checked); pad geometry against the V5.1
    custom footprints was not compared.
16. **Terminal blocks**: the V5.1 symbols had two pins per way; they now have one, numbered 1 to 4 in the same
    order (J1 pin 1 = AIN3 ... pin 4 = AIN0; J17 pin 1 = +3.3V SW, 2 = data or A, 3 = B, 4 = GND; J104 pin 1 =
    supply, 2 = serial, 3 = sensor pin 4, 4 = GND).
17. **TPL5010 footprint** is `TSOT-23-6` (the DDC package), not the symbol's default `SOT-23-6`.
18. **A2 is in the BOM as the socket only**: Samtec SS4-10-3.00-L-D-K-TR, C5337023 (coordinator edit; see the
    build notes at the end), fitted by JLCPCB. The symbol still draws the modem's pins, because the socket
    carries them one for one; the 9603N itself is fitted by the owner. V5.1 had A2 out of the BOM. Solder
    jumpers, test pads, mounting holes and the add-on header stay excluded.
19. **Mounting holes are tied to ground.** Say if they should float.
20. **Battery, panel-switch and controller-port connectors are KF128 screw terminals** (coordinator edit): J101
    main, J102 backup, J110 switch (2-way), J9 controller (4-way). The buttons are XKB TS-1187A and the
    USB-C receptacle is the vertical HRO TYPE-C-31-M-06 (section 6.7).

## 10. Not verified

- **Carried-over parts were not re-checked against datasheets**: MAX3491 (Tudi), NC7WZ14, PSM712, SP3485,
  TPS22917 U16, ADS1115, MAX-M10S, PE4259, the 9603 socket pinout, Keystone 2998, U.FL. They
  are as drawn on V5.2, which is taken as proven.
- **Footprints not checked against a part or drawing**: E22-900M22S (lands are my choice; the datasheet gives
  module pads only), BMP581 (read from the Bosch figure as an image; the figure's own two-pad pitch is drawn
  at about 0.45 mm against a stated 0.5 mm), the KF128 terminals on the Phoenix MPT land pattern (owner
  decision 3), SMA 132134 on the 132134-11 footprint (owner decision 4), the four footprints copied out of the
  V5.2 board file, the stock footprints substituted in deviation 15, the vertical USB-C (land pattern read from the HRO
  drawing as an image), the TS-1187A on the KiCad stock footprint, and the project copy of the ESP32 module
  footprint.
- **PMEG6030ELP surge current rating** for the switch-on inrush was not read.
- **BAS70H (Nexperia) leakage and forward drop**: figures are from the Diodes Inc BAS70 sheet.
- **AO3401A and AO3407A pin numbers**: the AOS sheets show G, S, D on the package drawing, not numbers. The
  usual SOT-23 numbering is assumed, as design-power.md already notes.
- **MAX3491 and NC7WZ14 sleep currents** on the always-on rail.
- **1N4148W (D102)**: reverse leakage and microamp forward drop are from the JLCPCB listing and the general
  1N4148 curve; the ST/Semtech datasheet for C81598 was not opened.
- **TCA9539 behaviour when SDA and SCL fall together** (section 3).
- **Polymer capacitor C113, ferrite FB101, shunt R117**: JLCPCB listing only, as design-power.md says.
- **9603N supply tolerance and pinout**: from the old revision of the developer's guide cited in the documents.
- **Backup cell**: no datasheet. Its open-circuit voltage sets the reserve hand-over point.
- **JLCPCB "Basic / Extended" and stock** are today's API answers and change daily.
- Everything the two design documents themselves mark UNVERIFIED still is.

## 11. Open questions for the owner

1. *(Closed by review.)* Reverse main pack on the reserve switch gate: D102 added, worst case now inside
   20 V (section 6.1).
2. **Reserve hand-over point.** With D102, 1M and 10M the backup starts to come in when main is 7.6 to 9.4 V
   depending on the FET, the cell and temperature (section 6.1). Main's stated end of life is 9 V, so a fresh
   cell with an early-threshold FET begins to share before main is finished. Raising R114 lowers the point:
   2.2M gives about 6.6 to 8.2 V for a 9.0 to 9.6 V cell (mine). Say which is wanted.
3. **Everything on the expander needs the sensor rail up to change state** (section 3). If the status LED,
   or LoRa and GNSS power, must be switchable without waking the sensor rail, the cheapest fix is a second
   pair of 10k pull-ups to +3.3V on the expander side behind a pair of isolating FETs. No ESP32 pin is left
   free for anything moved back. Not done; say if wanted.
4. **Both modem bulk capacitors (470 uF and 100 uF) are fitted.** Keep both, or only V5.1's?
5. *(Closed.)* Blue LED: two parallel LEDs, no cable resistor; now driven from +5V through R157 with PWM.
6. *(Closed by review.)* PE4259 moved to +3.3V SW. Consequence: the Iridium modem must not be switched on
   with the sensor rail off.
7. **Main, backup and switch terminals are three identical 2-way screw terminals side by side.** A battery
   wired into the switch terminal, or the two batteries swapped, is easy to do. Different pin counts, colours
   or spacing?
8. **Coin cell**: the Keystone 2998 holder (now LCSC C238096) takes a 6.8 mm cell and the circuit charges it through D5 and
   3.3k. Which cell? design-mcu.md finding 6 (32 uA backup drain) still stands.
9. **Mounting holes to ground?** (deviation 19)
10. **LoRa NRST** has no pull resistor (as designed). With the expander pin an input and the module powered,
    the module's own pull-up releases reset, which is what is wanted. Confirm on a module.
11. The open questions in design-power.md section 14 and design-mcu.md section 8 that this schematic does
    not settle: backup cell type, 18 V maximum, fuse, +3.3V load total, watchdog interval, LoRa band and
    antenna, Maxbotix model and supply, tongue shading, GNSS backup supply.

12. *(Closed.)* USB with the panel switch open: D104 now feeds VIN_SW.
13. **Panel switch**: which part? It needs 3 A DC and to stand the switch-on inrush (section 6.6).

## 12. Bench tests

The lists in design-power.md section 15 and design-mcu.md section 8 stand. Added or changed by this schematic:

| # | Test | Pass condition |
|---|---|---|
| 1 | Reserve switch: sweep main from 18 V to 0 V with a 9 V source on the backup input and a load on VSYS; record the backup current against main voltage | Backup current under 1 uA above 9 V main; takes the load below about 7 to 8.5 V |
| 1b | Main reversed (-18 V) with 9.6 V on the backup input: measure Q101 gate to source, at room temperature and at +50 C | Magnitude under 15 V |
| 2 | Reserve switch with main unplugged (not shorted), warm | Backup carries a 1.5 A burst; drop across Q101 under 0.15 V |
| 3 | Current into the backup cell with main at 18 V (D103 and Q101 leakage) | Under 0.1 uA at room temperature |
| 4 | Sleep current from the main pack, itemised: gate network 1.6 uA, MAIN_OK 1.5 uA; PE4259 contributes nothing with the sensor rail off | Within 20 % |
| 5 | MAIN_OK level at GPIO17 with main at 9, 12 and 18 V, at room temperature and at -40 C | Above 2.6 V at 9 V; not above VDD + 0.3 V at 18 V cold |
| 6 | MAIN_OK with main at 0 V, and with main unplugged and the backup fitted, at room temperature and at +50 C | Under 0.6 V |
| 7 | Wake from deep sleep on MAIN_OK falling | Wakes within the divider's time constant |
| 8 | BKUP_SENSE and MAIN_SENSE against a meter, 5 to 18 V and 6 to 9.6 V; then with the other battery removed | Within 0.4 V; no reading from the absent battery |
| 9 | Both taps off: voltage on MAIN_SENSE and BKUP_SENSE, and current between the batteries | 0 V; under 0.1 uA |
| 10 | Expander: write outputs, drop EN_3V3SW, deep sleep, wake | Outputs unchanged; sleep current rises by under 1 uA |
| 11 | Expander through RESET button, watchdog reset and download mode | All eight controlled loads go to their safe state |
| 12 | Expander supply current with P01 and P11 to P17 left as inputs, and driven low (P12 to P17 have no pad: measure the supply current only) | Shows whether firmware must drive the spare pins |
| 13 | Scope SDA and SCL (at the Qwiic connector J111 pins 3 and 4) as EN_3V3SW goes off and on with the expander holding outputs | No output changes |
| 14 | Controller port: EN_12V high and low | /RE low and bias on only with EN_12V high; sleep current of U3 + U5 with EN_12V low |
| 15 | Add-on header fitted with the 9603 also fitted, default jumpers | No damage; note it is not a supported combination |
| 16 | Status LED brightness from the expander | Visible |
| 22 | Blue LEDs: current in each LED and Q106 drain voltage at 100 % duty, at room temperature and at -40 C; fade by PWM | About 20 mA each; Q106 (AO3400A) drop under 10 mV; smooth fade. Change R157 for brightness |
| 27 | Scope +3.3V, +3.3V SW and the rail currents while EN_3V3SW, LORA_EN and GNSS_EN rise, with REG_SLEEP high and (deliberately) low | Rise about 1.6 ms on U16 and U111; +3.3V dip under 0.1 V; no reset. If GNSS_EN dips the rail, add 1 nF CT to VIN on U115 |
| 23 | Buzzer on +3.3V and on +5V at 4 kHz, at room temperature and cold | Audible through the housing; pick the supply jumper |
| 25 | Qwiic: plug a known breakout in, scan the bus, check the rise time with its pull-ups added | Device found at its address; no clash with section 5; rise time under 300 ns |
| 26 | Probe points after the pad removal (table in section 6.10): rails at J106, J17, J9 and R117; reset at SW101; PG_3V3 at R102 (design-power.md bench test 2), INA_ALERT at R120, the watchdog interval resistor at R146, Maxbotix pin 4 at J104 pin 3 | Reachable with a fine probe on the assembled board |
| 24 | Reset and download mode with the buzzer and LED circuits fitted | GPIO45 low at reset (boots every time); no sound, no light |
| 17 | Fit check: E22, BMP581, KF128 terminals, SMA, U.FL, 9603 socket, MAX-M10S, vertical USB-C (TYPE-C-31-M-06: legs, pegs and the 24 pads), TS-1187A on their footprints | Before any quantity order |
| 18 | Storage current with the panel switch open: from the main pack, and into or out of the backup cell, with and without main fitted | About 3.4 uA from main; under 0.1 uA at the backup with main fitted |
| 19 | USB with the panel switch open: VSYS voltage | Near VBUS less a diode drop (D104 is on VIN_SW) |
| 20 | Close the panel switch onto an 18 V pack and onto a bench supply through 1 m of lead, 20 times: capture VIN_SW peak and the current pulse | Under 30 V; fit the damper R116 / C125 if over about 26 V. Inspect the switch contacts |
| 21 | Plug and unplug the vertical USB-C 50 times by hand | No pad lift; shell legs soldered through |

## 13. Firmware changes forced by this schematic (beyond design-mcu.md section 7)

1. Pin map: section 2. LORA_EN, LORA_RXEN, LORA_NRST, GNSS_EN, MEAS_EN, TOP_nRE and the status LED are
   expander writes at I2C 0x74, not GPIO writes.
2. **Nothing on the expander can change unless EN_3V3SW is high.** That is the status LED,
   LORA_EN, LORA_RXEN, LORA_NRST, GNSS_EN, MEAS_EN and TOP_nRE. The I2C pull-ups are on the switched rail, so
   with it off the bus is dead. Order: EN_3V3SW high, wait for the rail, then write the expander.
   **MEAS_EN therefore needs the switched rail up to measure the batteries**, and the rail must stay up for
   the whole 50 ms settle and the readings.
2a. **EN_3V3SW must be high before IRI_ONOFF goes high and stay high until after it goes low**: the antenna
   switch (PE4259) is powered from the switched rail and IRI_ONOFF drives its control pin.
3. At every boot the expander is already in its reset state (all inputs) because its RESET is the EN line.
   Write the output register first, then the direction register, so a pin never drives the wrong level.
4. Drive the spare expander pins P11 to P17 low as outputs, so no input floats in sleep (P12 to P17 are not
   connected to anything, which is exactly why they must not be left as inputs). P10 is ADDON_AUX.
5. Before deep sleep: set every expander output to its sleep value (section 4), then release SDA and SCL and
   drop EN_3V3SW. Expander outputs persist through deep sleep; they are cleared only by a reset.
6. Never drive LORA_NRST or LORA_RXEN high while LORA_EN is low (back-feed into the unpowered module). TOP_nRE
   likewise must not be driven high with the sensor rail off: leave it as an input.
7. The status LED is active high.
8. MAIN_OK on GPIO17: enable it as a deep-sleep wake source on low level. After such a wake, confirm with
   MEAS_EN and MAIN_SENSE before sending the "main lost" message. Treat MAIN_OK as valid only above 9 V and
   below 2.5 V of main.
9. Battery reading: MEAS_EN high, wait 50 ms, read MAIN_SENSE (GPIO1), BKUP_SENSE (GPIO2) and the INA226,
   MEAS_EN low. Both use 0.1304 as the ratio.
10. There is no MCU reset line to the LoRa radio except through the expander; a power cycle of LORA_EN is the
    fallback.
11. No ESP32 GPIO is spare. GPIO6 is ADDON_STATUS (input, low when no add-on is fitted).
12. Second spare UART: TX GPIO40, RX GPIO9. **GPIO40 is driven high by the ROM throughout download mode: if
    the add-on TX jumper is in the alternate position, the add-on's power must be off while flashing.**
13. The controller-port receiver is enabled by EN_12V itself; there is no separate receiver enable.
14. A modem on the add-on header with the default jumpers is driven exactly like the 9603 (UART1 on GPIO41 /
    42, IRI_ONOFF). With the alternate jumpers it is on GPIO40 (TX) / GPIO9 (RX) with ADDON_EN on GPIO48.
    Either way its ready line is ADDON_STATUS on GPIO6 and ADDON_AUX is expander P10.
15. **Blue LEDs: EN_5V must be high, then LEDC PWM on GPIO15** (active high; any frequency above about 200 Hz
    is flicker-free, 1 kHz is a reasonable choice). They are off whenever +5V is off, whatever GPIO15 does.
    Set GPIO15 low before dropping EN_5V. The 5 V buck runs the whole time the LEDs are on.
16. **Buzzer: a 50 % square wave at 4 kHz on GPIO45** (LEDC or RMT), the frequency the Murata sheet specifies
    its sound level at; drive low when silent. Do not leave GPIO45 high: that only wastes 3.3 mA in R160.
    GPIO45 is a strap pin: never enable its internal pull-up, and it must be low through reset (R162 does that).
    With JP106 on +5V the buzzer needs EN_5V high.
17. Expander P01 is spare (pad TP101): drive it low as an output with the other spare expander pins.
18. **Qwiic connector J111: EN_3V3SW must be high to power and talk to anything plugged into it.** It shares
    the sensor bus, so keep its device's address clear of 0x40, 0x42, 0x44, 0x46, 0x48 and 0x74 (section 6.9),
    and release SDA / SCL before the rail goes off as for the on-board sensors.
19. **Never enable the BMP581 interrupt.** Its INT pin is tied to ground on the board (Bosch allows that only
    "as long as the IRQ pin is not activated"); leave INT_CONFIG at its reset value (int_en = 0). Enabling a
    push-pull interrupt would short the pin driver to ground.
20. **REG_SLEEP must be high (regulator in normal mode) before any rail or load is switched on**: the TPS62177
    supplies only 15 mA in sleep mode.
21. **Wait about 5 ms after raising EN_3V3SW or LORA_EN** before using the rail: C149 and C150 slow the two
    load switches to about 1.6 ms rise, 3.8 ms turn-on.
22. **IRI_TX (GPIO41) must be low or high-impedance whenever +5V is off**, or it back-feeds the unpowered modem
    through DF_S_TX. R164 100k holds it low when the pin floats.

## Build notes added 2026-11-17 (Cameron's decisions during the quote check)

- **Modem socket is now Samtec SS4-10-3.00-L-D-K-TR (LCSC C5337023)**, not the 3.50 part used on V5.1. It is the part named in the
  Iridium 9603 developer's guide, section 3.1.1 (the guide's drawings show the 3.5 part with 6.0 mm board-to-board and 6 mm
  spacers). With the 3.00 socket the board-to-board height is lower, believed 5.5 mm from Samtec's SS4/ST4 mated-height table
  (read from a poor copy: confirm on Samtec's drawing). **The modem standoffs must match that height**; 6 mm standoffs would hold
  the connector 0.5 mm short of seated. JLCPCB had 9 in stock on 2026-11-17, enough for the first run of 5.
- **Coin-cell holder is LCSC C238096** (Keystone 2998, same part as C6078169 but with a JLCPCB footprint and 3D model).
  Its opening direction cannot be checked from the pads: confirm it in JLCPCB's placement preview.
- JLCPCB placement file: rotations and origins are corrected per part by tools/jlc_fab.py (see fab/*/cpl-corrections.txt).
  The bottom-side rotation convention is not yet confirmed against JLCPCB's preview.
