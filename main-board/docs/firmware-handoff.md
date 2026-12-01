# SIMB3 main board V6.0: firmware hand-off

Written 2026-11-17 for the agent (or person) who ports the SIMB3 firmware to this board. It is self-contained for
writing firmware; the design documents it draws on are listed at the end.

## 1. What this board is, and its name

- **Hardware name: SIMB3 main board V6.0.** Use exactly "V6.0" for the hardware revision everywhere in firmware
  (version strings, build targets, telemetry, file and folder names), so firmware and hardware stay tied together. The top
  silkscreen reads `SIMB3 MAIN V6.0`; the back reads `SIMB3 MAIN BOARD V6.0`. KiCad project: `simb3-main-board-pcb-v6.0`.
- It replaces main board V5.1 (SAMD21). The MCU is now an **ESP32-S3-WROOM-1-N8** (8 MB flash, no PSRAM). The board mounts flat in
  the buoy head, above the panel power switch.
- **Status:** eight boards were ordered from JLCPCB on 2026-11-17 (ten bare boards, eight assembled). Nothing has been built or
  bench-tested. Every statement below about behaviour is from the schematic and datasheets, not from measurement.
- Existing firmware (SAMD21, read-only reference for behaviour): `~/code/cryosphere/simb3-embedded-code` (PlatformIO).

## 2. What must work first (the owner's priority order)

Bring-up and firmware effort should follow this order; each step depends on the ones before it.

1. **Power and flashing.** Rails come up; firmware loads over the native USB (GPIO19/20). Fallback: UART0 console on test pads
   TP103 (TX, GPIO43) and TP104 (RX, GPIO44).
2. **Iridium 9603N** transmit and receive (UART on GPIO41/42, ON/OFF on GPIO39, 5 V rail).
3. **GNSS** (u-blox MAX-M10S on I2C 0x42).
4. **Peripherals:** RS-485 to the controller board with switched 12 V; the top temperature string (RS-485 or one-wire);
   Maxbotix at 5 V; the blue LEDs; air temperature, humidity and pressure.
5. **Not core** (do after the above, and never let them break it): LoRa, the Qwiic connector, the buzzer, the modem add-on
   header (cellular or Iridium 9704), Wi-Fi and Bluetooth (lab use only).

Radios are never on together: GNSS, then LoRa, then Iridium.

## 3. Differences from V5.1 that change firmware

| Area | V5.1 | V6.0 |
|---|---|---|
| MCU | SAMD21 | ESP32-S3; deep sleep with RTC wake sources; any GPIO can be UART TX or RX except where noted in section 5 |
| Sleep current | about 1 mA (estimate) | about 15 µA target (estimate): firmware must switch everything off as listed in section 7 |
| Many on/off lines | MCU pins | **TCA9539 port expander at I2C 0x74**, reachable only while the switched 3.3 V rail is on |
| Supply | one pack | main pack (18 V maximum) plus a 9 V lithium backup; `MAIN_OK` wakes the board when main is lost so it can send one "main power lost" message |
| Watchdog | timer chip | TPL5010, about one hour; firmware must pulse `WDT_DONE` |
| Blue LED | MCU pin | two LEDs in parallel, 5 V through 47 Ω, PWM on GPIO15, needs the 5 V rail on |
| New | | LoRa (E22-900M22S, SX1262), buzzer (4 kHz piezo on GPIO45), Qwiic I2C connector, on-board SHT40 and BMP581, 8-pin modem add-on header |
| Removed | NeoPixel, external flash chip, external air-temperature connector, Maxbotix level shifter | |

## 4. Rules that will break things if ignored

These are the sequencing rules from the schematic (full list in section 8). The ones most likely to bite:

- **`REG_SLEEP` high before switching on any rail or load.** In sleep mode the 3.3 V regulator supplies only 15 mA.
- **`EN_3V3SW` high, then wait about 5 ms, before any I2C traffic, any expander write, or `IRI_ONOFF` high.** The I2C pull-ups,
  the expander's bus, the sensors, the Qwiic connector and the antenna switch are all on that rail.
- **`EN_5V` high before the modem, the Maxbotix (default jumper) or the blue LEDs.** Keep `IRI_TX` low or floating while 5 V is off.
- **Never enable the BMP581 interrupt** (its INT pin is grounded).
- **GPIO45 (buzzer) is a boot strap:** it must be low at reset and must never have its pull-up enabled. GPIO0 is BOOT; GPIO46 is `EN_3V3SW`.
- **Expander outputs persist through deep sleep** and reset only with the ESP32's EN line: set them to their sleep values before sleeping.
- **An unprogrammed board is reset by the watchdog about once an hour.** For bench work cut solder jumper JP104 (WDT).
- **On USB power alone the 5 V rail is about 4.6 V (estimate),** the bottom of the 9603N's range: test the modem from a battery or bench supply.

## 5. ESP32 module pins on the ordered board

Read from the netlist of the board that was ordered (module pin number, net). Section 6 gives each pin's function, direction and
reset state.

| Module pin | Net |
|---|---|
| 1 | `GND` |
| 2 | `+3.3V` |
| 3 | `/EN` |
| 4 | `/CTRL_RX` |
| 5 | `/TOP_RO_OW` |
| 6 | `/ADDON_STATUS` |
| 7 | `/TOP_DE` |
| 8 | `/BLUE_LED` |
| 9 | `/WDT_WAKE` |
| 10 | `/MAIN_OK` |
| 11 | `/MAXB_RX` |
| 12 | `/EN_12V` |
| 13 | `Net-(U107-USB_D-)` |
| 14 | `Net-(U107-USB_D+)` |
| 15 | `/WDT_DONE` |
| 16 | `/EN_3V3SW` |
| 17 | `/SPARE2_RX` |
| 18 | `/LORA_NSS` |
| 19 | `/LORA_MOSI` |
| 20 | `/LORA_SCK` |
| 21 | `/LORA_MISO` |
| 22 | `/LORA_DIO1` |
| 23 | `/REG_SLEEP` |
| 24 | `/TOP_DI` |
| 25 | `/ADDON_EN` |
| 26 | `/BUZZER` |
| 27 | `Net-(U107-IO0)` |
| 28 | `/I2C_SDA` |
| 29 | `/I2C_SCL` |
| 30 | `/LORA_BUSY` |
| 31 | `/EN_5V` |
| 32 | `/IRI_ONOFF` |
| 33 | `/SPARE2_TX` |
| 34 | `/IRI_TX` |
| 35 | `/IRI_RX` |
| 36 | `/SPARE_RX` |
| 37 | `/SPARE_TX` |
| 38 | `/BKUP_SENSE` |
| 39 | `/MAIN_SENSE` |
| 40 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |
| 41 | `GND` |

## 6. Pin functions, expander, enables and I2C addresses

Extracted unchanged from `docs/schematic-notes.md` on 2026-11-17.

### ESP32-S3-WROOM-1-N8 pin table as built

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

### I/O expander (owner addition)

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

### Enable and control lines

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

### I2C address table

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

## 7. Circuits firmware has to understand

Extracted unchanged from `docs/schematic-notes.md` on 2026-11-17.

### MAIN_OK wake line (decision 7)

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

### Backup voltage tap (decision 8)

A copy of the main tap: Q104 AO3401A from BKUP_IN+ (taken before the reserve switch, so the cell can be read
whether or not it is in use), R129 10k / R130 1.5k, R131 100k and C129 100 nF to **BKUP_SENSE on GPIO2
(ADC1_CH1)**. 9.5 V reads 1.24 V. Both taps share MEAS_EN, but **each has its own 2N7002** (Q103, Q105).
Sharing one driver, as design-power.md open question 5 suggested, would join the two gate dividers at the
floating drain: 1.88 MOhm between an 18 V main and the 9 V cell, which would half turn on the main tap and
push 4.8 uA into a primary cell (mine).

### Modem add-on header (owner addition, widened to 8 pins)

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

### Maxbotix terminal J104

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

### Blue LED PWM driver and buzzer (owner requirement, 2026-11-17)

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

### Qwiic / STEMMA QT connector (owner request, 2026-11-17)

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

### Test pads (trimmed 2026-11-17)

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

## 8. Firmware rules (complete list)

Extracted unchanged from `docs/schematic-notes.md` section 13.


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

## 9. Bench tests and open questions

Extracted unchanged from `docs/schematic-notes.md` sections 12 and 11. Nothing here has been run.

### Bench tests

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

### Open questions for the owner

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

## 10. Where everything is

All paths are inside the board's project folder (`simb3-main-board-pcb-v6.0`).

| What | File |
|---|---|
| Schematic (PDF) | `docs/simb3-main-board-v6.0-schematic.pdf` |
| Netlist, human-readable | `docs/schematic-netlist.txt` |
| Full design notes (this document's source) | `docs/schematic-notes.md` |
| MCU design study, including the porting notes in its section 7 | `docs/design-mcu.md` |
| Power design study, including the sleep-current budget | `docs/design-power.md` |
| Independent pre-order design review | `docs/pre-order-review.md` |
| Iridium 9704 add-on study | `docs/study-iridium-9704.md` |
| Requirements and decisions | `docs/requirements.md` |
| The board as ordered | `simb3-main-board-pcb-v6.0.kicad_pcb`, `Fabrication/` |

## 11. Known hardware cautions for whoever brings the boards up

- Modem standoffs must be 5.5 mm (the socket is the 3.00 mm Samtec part), not V5.1's 6 mm. Confirm on Samtec's drawing.
- The coin-cell holder's polarity could not be verified from the footprint: check with a meter before fitting a cell (outer tabs
  positive, centre pad negative, by the schematic).
- The humidity sensor, the barometer and the buzzer must not be conformal coated.
- The blue-LED and buzzer transistors are AO3400A; the 47 Ω resistor R157 sets LED brightness (about 40 mA for the pair).
- The GNSS status LED (D6, through R48) loads a start-up pin of the MAX-M10S; V5.1 has the same circuit and works. If GNSS is ever
  silent at start-up, lift D6.
