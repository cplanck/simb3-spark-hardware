# SIMB3 main board V6.0: MCU, watchdog, LoRa and sensor-interface design

Paper design, 2026-11-17. No CAD has been drawn. Companion to [requirements.md](requirements.md) and
[parts-candidates.md](parts-candidates.md). Power rails, bucks, the input OR-ing and the main-voltage sense are
in [design-power.md](design-power.md), which was written in parallel; section 1.9 reconciles the two. This file
only says what the MCU side needs from those blocks.

## How to read this

- A figure with a source in brackets was read from that document today. Sources are listed at the end.
- **UNVERIFIED** means I did not open a document that states it. Treat it as a lead.
- "My arithmetic" means a number I calculated from datasheet figures; the inputs are cited, the result is mine.
- JLCPCB stock and prices are from the parts API on 2026-11-17.
- Net names are proposals. Resistor values are exact where the text says so.

## Findings that change the design direction

1. **The pin list does not fit without merging.** The ESP32-S3-WROOM-1 exposes 36 GPIOs [WROOM Table 3-1]. USB,
   the boot strap and a spare UART pair take 5, leaving 31. The signals asked for need 36 (38 with a separate
   GNSS bus), plus 5 optional inputs. Section 1 closes the gap with five merges and two option pins; each is a
   decision you can reverse only by giving something else up.
2. **No I2C device may be unpowered while the bus is pulled high.** Three datasheets forbid a high level on
   the bus pins of an unpowered part: BMP581 ("can permanently damage the device") [BMP581 4.2], INA226 (SCL
   absolute maximum is VS + 0.3 V) [INA226 5.1], and MAX-M10S ("PIOs must not be driven" with VCC and V_IO at
   0 V) [M10S 3.2]. So the pull-ups go to +3V3_SW, the same rail as the sensors, not to the always-on rail,
   and the GNSS needs either its own bus or an isolator (section 5.1). A device on the always-on rail, as the
   INA226 is in design-power.md, is fine.
3. **The MAX14611 level shifter is effectively out of stock** (10 pieces, $5.07). It is not needed: the ESP32
   can switch a UART receiver between pins in software, so the shared receive wire of V5.1 disappears
   (section 5.2). The Maxbotix can also run from 3.3 V, which would remove the need for the 5 V rail to read it.
4. **The switched bucks turn ON when their EN pin floats** [TPS62933 pin table; TPS54302 the same]. The ESP32
   pins float during reset, so the pull-downs on EN_5V and EN_12V are mandatory, and the 12 V enable becomes
   active-high (V5.1 was active-low). design-power.md reaches the same conclusion.
5. **Main-battery loss cannot wake the board.** design-power.md makes "main present" an analogue reading that
   is only valid while the sense switch is on, so there is no logic line to wake on. The board learns that
   main is gone at its next timed wake. GPIO2, an RTC pin that could have taken a main-present wake line, drives
   the sense switch instead.
6. **GNSS backup current comes out of the coin cell.** In hardware backup the MAX-M10S draws 32 µA from V_BCKP
   with VCC and V_IO off [M10S Table 16]. That empties a small coin cell in weeks to months. Power-block question.
7. **The WS2812B is outside its datasheet on a 3.3 V rail.** Supply range is 3.5 to 5.3 V and it is
   characterised at -20 to +70 C [WS2812B]. The logic level is fine (section 5.5). It works on V5.1 by your
   experience; treat it as a bench indicator only.
8. **LoRa module: Ebyte E22-900M22S**, because it has a TCXO and a stated sleep current. Its footprint is not in
   the KiCad library; dimensions are in section 4.
9. **The GNSS/Iridium antenna switch (PE4259) has no GPIO.** If it needs a control line, derive it from
   IRI_ONOFF. I have not seen that part of the V5.1 schematic (UNVERIFIED).
10. **Module variant is locked to N8 (or N8R2).** GPIO35, 36 and 37 are used here; they do not exist on the
    octal-PSRAM variants (R8, R16V) [WROOM Table 3-1 note b].

---

## 1. ESP32-S3-WROOM-1-N8 pin assignment

### 1.1 Facts the assignment is built on

| Fact | Source |
|---|---|
| Strapping pins: GPIO0 (weak pull-up), GPIO46 and GPIO45 (weak pull-down), GPIO3 (floating). Sampled at reset, held 3 ms after EN rises. | WROOM Tables 4-1, 4-2 |
| Download mode needs GPIO0 = 0 and GPIO46 = 0. SPI boot needs GPIO0 = 1. | WROOM Table 4-3 |
| GPIO45 = 1 at reset selects 1.8 V for the flash supply. The N8 flash is 3.3 V, so GPIO45 must be low at reset. | WROOM Table 4-4 |
| GPIO3 is ignored unless an eFuse is burnt. Default JTAG is over USB. | WROOM Table 4-5 |
| USB: GPIO19 = D-, GPIO20 = D+. UART0: GPIO43 = TXD, GPIO44 = RXD, both with weak pull-up at and after reset. | WROOM Table 3-1; S3 Table 2-1 |
| Weak pull-up and pull-down are 45 kΩ typical. Input high threshold is 0.75 x VDD (2.475 V), low is 0.25 x VDD. Absolute input maximum is VDD + 0.3 V: no pin is 5 V tolerant. | S3 Table 5-4 |
| Power-up glitches, about 60 µs each. **Low-level** (pin drives low): GPIO1 to 14, GPIO15, 16, 17, 18. **High-level** (pin drives high): GPIO18, 19, 20 only. | S3 Table 2-2 |
| After reset GPIO39 (MTCK) has its weak pull-up on. GPIO0, 43, 44 have pull-ups; GPIO45, 46 pull-downs. Everything else floats. | S3 Table 2-1 |
| In download mode the ROM drives GPIO40 HIGH, GPIO39 LOW, GPIO38 LOW; GPIO21, 41, 42 become inputs. | HDG Table 12 |
| Only GPIO0 to 21 (the VDD3P3_RTC domain) can be controlled in deep sleep, and only those can wake the chip. | HDG 1.3.10; IDF sleep modes |
| ADC1 is GPIO1 to 10. ADC2 is GPIO11 to 20 and cannot be used with Wi-Fi. Add 100 nF at an ADC pin. | S3 4.2.2.1; HDG 1.3.11 |
| GPIO26 to 32 are the module's flash. GPIO33, 34 are not brought out. GPIO35 to 37 are free on N8 and N8R2 only. | S3 2.3.4; WROOM Table 3-1 |
| An optional 32.768 kHz crystal goes on GPIO15 and 16. | HDG 1.3.5 |

### 1.2 Rules used

1. Every rail or radio enable is **active-high with an external pull-down**. A low-level glitch or a floating
   pin then means "off". No enable goes on GPIO18 (high glitch), GPIO40 (high in download mode), or a pin with
   a default pull-up, except GPIO39, which gets a strong pull-down.
2. The off state in reset and in deep sleep comes from **resistors, not firmware**. A watchdog reset therefore
   power-cycles every peripheral.
3. Signals that must be held or must wake the chip in deep sleep go on GPIO0 to 21.
4. A pin that feeds a device on a switched rail is driven low or set to input before that rail goes off.
5. Any pin wired to another device's push-pull output gets a 1 kΩ series resistor.

### 1.3 The five merges that make it fit

| Merge | What is given up |
|---|---|
| BOOT button is also the user button (GPIO0). | Holding it during reset enters download mode. It can still wake the board from sleep. |
| Top-string one-wire data and RS-485 RO share GPIO5. | Nothing in practice: the string is one type or the other. Firmware keeps /RE high in one-wire mode. Proven on the C3 board (GPIO2). |
| "Main battery present" and "battery voltage" are one ADC pin (GPIO1), as design-power.md section 8 proposes. | No wake on loss of main (finding 5). |
| GNSS shares the sensor I2C bus through a two-FET isolator instead of having its own bus. | Two transistors and two resistors instead of two GPIOs. |
| Status LED sits on GPIO43 (UART0 TX), which is also the spare-UART TX pad. | The LED flickers with the ROM boot log and with any spare-UART traffic. |

Not connected to a GPIO by default: LoRa NRESET and watchdog WAKE (both jumpered to the option pins, see 1.6),
USB_PRESENT (see 1.6), Iridium network-available, INA226 alert, regulator power-good, GNSS timepulse, Maxbotix
pin 4. Each ends at a labelled pad beside the option pins.

### 1.4 Pin table

"Reset" is the state the hardware guarantees while EN is low and until firmware runs. "Deep sleep" is the state
needed, and how it is obtained. PD = pull-down, PU = pull-up, to the rail named.

| Mod. pin | GPIO | Net | Dir | Reset | Deep sleep | Why this pin |
|---|---|---|---|---|---|---|
| 1, 40, 41 | - | GND | | | | |
| 2 | - | +3V3 (always on) | | | | 22 µF + 100 nF at the pin [WROOM Fig. 9-1] |
| 3 | - | EN | in | Low for about 0.4 s after power-up (watchdog), then RC | High | Section 2 |
| 4 | 4 | CTRL_RX (MAX3491 RO, 1 kΩ series) | in | Floating input | Input; can wake on a start bit | RTC pin. Low glitch at power-up fights RO for 60 µs, hence the 1 kΩ. |
| 5 | 5 | TOP_RO_OW (SP3485 RO, or one-wire data; 2.2 kΩ PU to +3V3_SW) | in / open-drain | Low (rail off) | Low (rail off); pin isolated | Shared, see 1.3. |
| 6 | 6 | TOP_nRE (100 kΩ PU to +3V3_SW) | out | Follows +3V3_SW: receiver disabled whenever the rail is up and firmware is not | Low; pin isolated | Low glitch is harmless, rail is off at power-up. |
| 7 | 7 | TOP_DE (100 kΩ PD) | out | Low: driver off | Low | |
| 8 | 15 | OPT_A: default LORA_NRST | out | Floating; module unpowered | Low | Option pin, see 1.6. Crystal pin XTAL_32K_P. |
| 9 | 16 | OPT_B: default WDT_WAKE (1 kΩ series) | in | Input | Input; wake source | Option pin, see 1.6. Crystal pin XTAL_32K_N. |
| 10 | 17 | LORA_EN (100 kΩ PD) | out | Low: LoRa unpowered | Low by PD. Hold high only if LoRa must listen while the MCU sleeps. | RTC pin so it can be held. Low glitch only. |
| 11 | 18 | MAXB_RX (10 kΩ series, Schottky clamp to +3V3) | in | Input | Input, isolated | The only use found for GPIO18: its 60 µs high glitch is harmless behind 10 kΩ. |
| 12 | 8 | EN_12V (10 kΩ PD) | out | Low: 12 V off | Low by PD. Can be held high if the controller port must stay powered. | RTC pin so it can be held. Low glitch only. |
| 13 | 19 | USB_D- | | USB | | Fixed. |
| 14 | 20 | USB_D+ | | USB | | Fixed. |
| 15 | 3 | WDT_DONE (100 kΩ PD) | out | Low | Low; pulsed by the wake stub | RTC pin so the wake stub can drive it. The PD also gives the GPIO3 strap a defined level. |
| 16 | 46 | EN_3V3SW (100 kΩ PD) | out | Low: sensor rail off | Low (pin floats, PD holds) | Strap wants low; an enable with a pull-down gives exactly that. No capacitor on this net. |
| 17 | 9 | LORA_RXEN (100 kΩ PD) | out | Low | Low, or held high with LORA_EN | RTC pin. |
| 18 | 10 | LORA_NSS (100 kΩ PU to the LoRa rail) | out | Follows the LoRa rail | Low when LoRa is off | FSPICS0, the native SPI2 pin [WROOM Table 3-1]. |
| 19 | 11 | LORA_MOSI | out | Floating | Low | FSPID. |
| 20 | 12 | LORA_SCK | out | Floating | Low | FSPICLK. |
| 21 | 13 | LORA_MISO | in | Floating | Input | FSPIQ. |
| 22 | 14 | LORA_DIO1 (100 kΩ PD) | in | Low | Input; possible wake source | RTC pin. |
| 23 | 21 | REG_SLEEP (to TPS62177 SLEEP; 470 kΩ PU to +3.3V in design-power.md) | out | High by the pull-up: normal mode | **Low, held** | The only free RTC pin with no power-up glitch. Section 2.4. |
| 24 | 47 | TOP_DI (SP3485 DI, 100 kΩ PD) | out | Low | Low | No glitch. |
| 25 | 48 | NEOPIXEL (330 Ω series, 100 kΩ PD) | out | Low | Low | No glitch. |
| 26 | 45 | GNSS_EN (10 kΩ PD) | out | Low: GNSS off | Low | Strap must be low at reset. Strong PD, high-impedance load only, no capacitor. |
| 27 | 0 | BOOT / USER button (10 kΩ PU to +3V3, switch to GND) | in | High | Input with PU; wake source | Strap. No capacitor [HDG 1.3.9]. |
| 28 | 35 | I2C_SDA (2.2 kΩ PU to +3V3_SW) | i/o | Low (rail off) | Low (rail off); pin floats | No glitch, no default pull. N8 / N8R2 only. |
| 29 | 36 | I2C_SCL (2.2 kΩ PU to +3V3_SW) | out | Low (rail off) | Low (rail off); pin floats | As above. |
| 30 | 37 | LORA_BUSY | in | Floating | Input | N8 / N8R2 only. |
| 31 | 38 | EN_5V (10 kΩ PD) | out | Low: 5 V off | Low | Driven low in download mode. |
| 32 | 39 | IRI_ONOFF (**3.3 kΩ PD**) | out | About 0.23 V: modem off | Low | Default pull-up is on after reset; 3.3 kΩ against 45 kΩ gives 0.23 V, under the modem's 0.5 V off level [9603 Table 7]. Driven low in download mode. |
| 33 | 40 | BLUE_LED (connector, series resistor as V5.1) | out | Off | Off | Goes HIGH in download mode: an LED is the only safe load. |
| 34 | 41 | IRI_TX to 9603 DF_S_TX (100 kΩ PD) | out | Low | Low | Input in download mode. |
| 35 | 42 | IRI_RX from 9603 DF_S_RX (1 kΩ series) | in | Floating | Input | Input in download mode. |
| 36 | 44 | SPARE_RX pad (UART0 RXD); USB_PRESENT through 1 MΩ by jumper | in | Weak pull-up | Floating | Recovery UART, see 2.5. USB_PRESENT, see 1.6. |
| 37 | 43 | STATUS_LED (active-low: +3V3, LED, 1 kΩ, pin) and SPARE_TX pad (UART0 TXD) | out | High: LED off; flickers with the ROM log | Off | ROM prints here at every boot. |
| 38 | 2 | MEAS_EN: main-voltage and INA226 sense switch (100 kΩ PD) | out | Low: switch off | Low | Low glitch only, no default pull. ADC1_CH1 if ever needed as an input instead. |
| 39 | 1 | MAIN_SENSE: battery voltage and main-present (100 kΩ series and 100 nF, in design-power.md) | analogue in | Input | Input, isolated | ADC1_CH0: works with Wi-Fi on. |

All 36 GPIOs are assigned. There are no unassigned spares; the "spare" pads are GPIO15, 16, 43 and 44.

### 1.5 Pins that could switch something on by themselves, and what stops them

| Pin | Hazard | Prevention |
|---|---|---|
| GPIO38 EN_5V, GPIO8 EN_12V | Buck EN pins float high: a floating ESP32 pin would turn the rail on. | **10 kΩ to GND** at each regulator EN (R9, R15 in design-power.md, sized to hold off even against a 45 kΩ pull-up). |
| GPIO39 IRI_ONOFF | 45 kΩ pull-up is on after every reset. | **3.3 kΩ to GND.** 1 mA while the modem is on. |
| GPIO45 GNSS_EN | High at reset would set the flash supply to 1.8 V and the board would not boot. | **10 kΩ to GND**, nothing else on the net. |
| GPIO46 EN_3V3SW | High at reset with BOOT held blocks download mode. | **100 kΩ to GND**; TPS22917 ON also has its own 750 kΩ pull-down [TPS22917]. |
| GPIO17 LORA_EN, GPIO9 LORA_RXEN, GPIO2 MEAS_EN | Floating at reset. | **100 kΩ to GND** each. |
| GPIO40 | Driven high for the whole of download mode. | LED only. Never an enable. |
| GPIO18 | 60 µs high-level output at power-up. | Input behind 10 kΩ only. Never an enable. |
| GPIO43 | UART idle-high and ROM boot text. | LED and pad only. |
| GPIO1 to 17 | 60 µs low-level output at power-up. | Harmless for active-high enables. 1 kΩ series where the pin meets another output (GPIO4, GPIO16). |
| GPIO3 WDT_DONE | Floating strap; a rising edge here kicks the watchdog. | **100 kΩ to GND.** |
| GPIO7 TOP_DE, GPIO47 TOP_DI, GPIO41 IRI_TX, GPIO48 NEOPIXEL | Floating into a part that may be unpowered. | **100 kΩ to GND** each. |

TPS22917 thresholds are 1.0 V high and 0.35 V low [TPS22917], so a 45 kΩ internal pull-up would turn a load
switch on. That is why no load-switch enable is on GPIO0, 39, 43 or 44.

### 1.6 Option pins, spare pads and the 32 kHz crystal

GPIO15 and GPIO16 each go to a pad and to a three-way set of solder jumpers:

| Pin | Default (bridged) | Alternative 1 | Alternative 2 |
|---|---|---|---|
| GPIO15 | LORA_NRST | CTRL_TX: MAX3491 DI, the reserved transmit line for a two-way controller link | 32.768 kHz crystal |
| GPIO16 | WDT_WAKE | CTRL_DE: MAX3491 driver enable (47 kΩ PD at the transceiver) | 32.768 kHz crystal |

- Both defaults are conveniences. Without LORA_NRST the radio is reset by cycling LORA_EN. Without WDT_WAKE the
  watchdog is kicked on a timer (section 3.3).
- Fitting the crystal or building the two-way link costs both conveniences and nothing else.
- Crystal footprint: 3215 size, two load capacitors, not fitted. ESR must be 70 kΩ or less [HDG 1.3.5].
  C32346 (Epson, 12.5 pF, 70 kΩ, Basic, 388,764 in stock) fits that limit with no margin. Whether the crystal
  is worth fitting is an open question (section 7).
- Spare UART pair: GPIO44 (RX) and GPIO43 (TX) pads, with +3V3 and GND.
- Spare I2C: SDA, SCL, +3V3_SW and GND pads on the sensor bus. Anything attached there must be powered from
  +3V3_SW. Addresses already taken are in section 5.1.
- Optional-signal pads beside them: IRI_NETAV, INA_ALERT, PG_3V3, GNSS_PPS, MAXB_PIN4, USB_PRESENT, plus the
  alternates above.
- USB_PRESENT (design-power.md section 9) is worth connecting so firmware can stay awake while a cable is in.
  The only place left is GPIO44: a solder jumper, bridged by default, through **1 MΩ**. The resistor is
  there because GPIO44 has a 45 kΩ pull-up at reset and the same node enables the USB supply switch. Through
  1 MΩ the pull-up can lift that node, which has 56 kΩ to ground, by at most 0.17 V (my arithmetic), under
  the switch's 0.35 V low threshold. An adapter on the spare-UART RX pad overrides it harmlessly.

### 1.7 UART plan

The S3 has three UART controllers, routable to any pin [WROOM 5.2.1.1]. The console is on native USB, so all
three are free.

| Controller | Use | Pins | Baud |
|---|---|---|---|
| UART0 | Controller board, receive only | RX GPIO4 (TX GPIO15 if the link is built) | as V5.1 |
| UART1 | Iridium 9603 | TX GPIO41, RX GPIO42 | 19200 |
| UART2 | Top string RS-485, or Maxbotix, one at a time | String: TX GPIO47, RX GPIO5. Maxbotix: RX GPIO18 | string TBD; Maxbotix 9600 |

The spare pads need a controller borrowed from one of these while its device is off.

### 1.8 Layout freedom

Pins may be swapped within these groups without changing anything above: {35, 36, 37, 47, 48} for
{SDA, SCL, LORA_BUSY, TOP_DI, NEOPIXEL}; {4, 5, 6, 7} for the string and controller receive pins;
{2, 8, 9, 17} for {MEAS_EN, EN_12V, LORA_RXEN, LORA_EN}. Do not move anything onto or off GPIO0, 3, 18, 21, 38 to 46.

### 1.9 Against design-power.md

That file suggested pins "to be confirmed against the full pin map". This is the confirmation.

| Signal | design-power.md suggestion | Here | Reason |
|---|---|---|---|
| EN_5V | GPIO4 | GPIO38 | GPIO4 to 8 are needed for receive and wake-capable signals. GPIO38 has no glitch and no default pull. |
| EN_12V | GPIO5 | GPIO8 | Still an RTC pin, so it can be held on through sleep. |
| REG_SLEEP | GPIO6 | GPIO21 | RTC pin with no power-up glitch; GPIO4 to 8 drive low for 60 µs at power-up. |
| MEAS_EN | GPIO7 | GPIO2 | |
| MAIN_SENSE | GPIO8 (ADC1) | GPIO1 (ADC1) | |
| USB_PRESENT | "an ESP32 GPIO" | GPIO44 through 1 MΩ, by jumper | No pin left; see 1.6. |
| INA_ALERT, PG_3V3 | optional GPIO | pads only | No pin left. |

Two points for the power design to take from this file: the INA226 shares a bus whose pull-ups are on
+3V3_SW (finding 2), and nothing on +3.3V may be pulled up from a pin that has a default pull-up.

---

## 2. Reset, boot and USB

### 2.1 Circuit

| Net | Parts and connections |
|---|---|
| EN | 10 kΩ to +3V3. 1 µF to GND. RESET button (SKRTLAE010, C110293) to GND. Watchdog RSTn through 1 kΩ and solder jumper JP_WDT (section 3). Short trace [HDG 1.3.3]. |
| GPIO0 | 10 kΩ to +3V3. BOOT/USER button (SKRTLAE010) to GND. No capacitor. |
| GPIO45, 46, 3 | Pull-downs from section 1.5. No pull-ups, no capacitors. |
| 3V3 pin | 22 µF + 100 nF within a few millimetres of module pin 2. |
| USB-C | HRO TYPE-C-31-M-12 (C165948, 512,051 in stock). CC1 and CC2 each 5.1 kΩ to GND. Both D+ pins joined, both D- pins joined. Shield to GND. |
| USB ESD | USBLC6-2SC6 (C7519, 38,001 in stock) across D+ and D-, its pin 5 to VBUS with 100 nF. Place at the connector. |
| D+, D- | Connector to USBLC6 to module: D+ to GPIO20, D- to GPIO19. A series footprint on each line at the module, fitted with 0 Ω; a capacitor footprint to GND on each, not fitted [HDG 1.3.13]. 90 Ω differential, over continuous ground [HDG 1.4.8]. |
| VBUS | To the power block (design-power.md section 9). |

### 2.2 Compared with the C3 aux board

| Item | C3 board (mcu.kicad_sch, usb.kicad_sch) | V6.0 | Why different |
|---|---|---|---|
| EN | R6 10 kΩ, C9 1 µF, SW1 to GND | Same, plus watchdog RSTn | Espressif gives the same 10 kΩ / 1 µF for the S3 [WROOM section 9]. |
| Boot strap | GPIO9, 10 kΩ pull-up, SW2 | **GPIO0**, 10 kΩ pull-up, button | Different strap pin on the S3. |
| Other straps | GPIO8 and GPIO2 pulled high | GPIO46 and GPIO45 must be **low**; GPIO3 don't-care | S3 straps have the opposite sense. Do not copy the C3 pull-ups. |
| USB pins | D- GPIO18, D+ GPIO19 | D- GPIO19, D+ GPIO20 | |
| USB series parts | None | 0 Ω footprints, capacitors not fitted | Espressif asks for the footprints; 0 Ω keeps the proven behaviour. |
| CC, ESD, connector | 5.1 kΩ x2, USBLC6-2SC6, TYPE-C-31-M-12, C10 100 nF | Same | Reused. |
| Module decoupling | 10 µF + 100 nF | 22 µF + 100 nF | S3 reference circuit; Wi-Fi peak is 355 mA. |
| UART0 | Test pads TP4, TP5 | Pads on GPIO43, 44 | Espressif recommends keeping UART download available [HDG 1.5]. |
| VBUS | Schottky into the buck input | LDO and switch, in design-power.md section 9 | TPS62177 needs 4.75 V in. |
| Antenna | Overhangs the board edge | Same rule | See 2.6. |

### 2.3 Flashing

- Normal: plug in USB and flash. esptool resets the chip into download mode through the built-in USB
  controller. This stops working if firmware disables USB, reuses GPIO19/20, or is in deep sleep [HDG 1.5].
- Always works: hold BOOT, tap RESET, release BOOT.
- In download mode the blue LED is on (GPIO40 high) and every rail is off.

### 2.4 Regulator sleep-mode pin

The circuit is in design-power.md section 5.7: SLEEP has a 470 kΩ pull-up to +3.3V, so a floating pin means
normal mode, and a jumper there forces normal mode permanently. The MCU side is:

- REG_SLEEP is on **GPIO21**: an RTC pin, so it can be held low through deep sleep, with no pull and no
  glitch at reset.
- Firmware drives it low and holds it as the last act before sleep. On a full wake the wake stub
  (section 3.3) drives it high before the bootloader runs. On a watchdog-kick wake, which lasts milliseconds,
  the stub leaves it low.
- Until the stub runs the ESP32 is drawing boot current from a regulator in sleep mode (15 mA guaranteed).
  The datasheet says the part can "deliver temporarily more than 15 mA ... to allow micro controllers to wake
  up and drive the sleep signal High", and returns to normal mode by itself if the output falls far enough
  [TPS62177 8.4.4]. This is the requirements' open item 4: bench test.
- Do not wire the regulator's power-good to EN: a power-good dip during that wake would reset the ESP32 and
  loop.

### 2.5 Recovery UART

GPIO43/44 pads are UART0, where the ROM prints and listens in download mode. The 1 kΩ LED on GPIO43 does not
interfere.

### 2.6 Module placement

Put the antenna end of the module outside the board edge, or cut the board away under and beside it, and keep
15 mm clear of the housing and other parts in all directions [HDG 1.4.7]. Wi-Fi is bench-only, so a compromise
here costs range on the bench, not in the field.

---

## 3. External watchdog

### 3.1 Parts compared

| Part | LCSC | Stock | Price | Supply current | Longest timeout | Verdict |
|---|---|---|---|---|---|---|
| **TI TPL5010DDCR** | C473912 | 69,248 | $0.35 | 35 nA typ, 50 nA max at 2.5 V, 25 C [TPL5010 7.5] | 7200 s | **Use.** |
| TI TPS3435 (stocked: ...CAKAG... -Q1) | C32712897 | 836 | $2.26 | 250 nA typ [TPS3435] | 1.6 s x 4 = 6.4 s for the stocked option; 640 s is the family ceiling [TPS3435 7.3.1.4] | Reject. Would have to be disabled (WD-EN) for the whole sleep, so it could not catch a failure to wake. |
| TI TPS3435JFMAF (WSON-6) | C43695301 | 216 | $2.30 | 250 nA | 50 s x 2 | Reject, same reason, thin stock. |
| ST STWD100NYWY3F | C46043 | 26,358 | $0.39 | 13 µA typ, 26 max [STWD100] | 1.6 s | Reject: microamps and short. |
| Maxim MAX6369KA | C128613 | 6,178 | $1.94 | 8 µA (JLCPCB listing; datasheet not opened, UNVERIFIED) | UNVERIFIED | Reject on current. |

Nothing in stock has both nanoamp current and a timeout longer than a 4-hour sleep. The TPL5010's 2-hour
ceiling is handled in firmware (3.3).

### 3.2 How the TPL5010 behaves [TPL5010 sections 7.5, 8.3, 8.4]

- A resistor from DELAY/M_RST to GND, read once at power-up, sets the interval tIP (100 ms to 7200 s).
- At the start of each interval it pulses WAKE high (20 ms, or until DONE arrives).
- DONE is a rising edge from the MCU. One is needed in every interval; only the first in an interval counts.
- If an interval passes with no DONE, RSTn goes low for 320 ms at the start of the next one. RSTn is
  open-drain.
- RSTn is also low during power-on and while the resistor is being read (about 100 ms), then for one reset
  pulse, so the ESP32 is held in reset for roughly 0.4 s after the 3.3 V rail comes up.
- Pulling DELAY/M_RST to VDD for 20 ms is a manual reset and restarts the interval.

Consequence: a dead MCU is reset between one and two intervals after its last kick.

### 3.3 Coexisting with a 4-hour sleep

The watchdog cannot be told to wait 4 hours, so the ESP32 kicks it during sleep without fully starting:

1. Deep sleep is entered with a timer wake no longer than 45 minutes.
2. On wake, a **deep-sleep wake stub** runs before the bootloader. Espressif's example measures 2.7 ms from
   wake to stub [IDF wake stub]. The stub pulses WDT_DONE (an RTC pin, GPIO3), counts the wake in RTC memory
   and, unless the real wake time has come, goes back to sleep.
3. After a fixed number of stub wakes the stub must let the chip boot normally whatever the clock says, so a
   stub bug cannot hide a hang.
4. While awake, the main supervisory loop (not a timer interrupt) pulses WDT_DONE every few minutes.

Any 59-minute window then contains a kick. The ESP32's own RTC watchdog and task watchdog remain the fast
defence against ordinary hangs; the TPL5010 is the last resort for a chip that never wakes or never boots.

Energy, my arithmetic: assume 15 ms awake at 50 mA per stub wake (both assumed, to be measured). That is
0.75 mC every 45 minutes, about 0.3 µA average. A full boot instead of a stub would be of order 0.4 s at 40 mA,
about 6 µA average, which is why the stub is worth writing. The stub going straight back to sleep is shown in
Espressif's `deep_sleep_wake_stub` example; I did not read its API (UNVERIFIED).

With WDT_WAKE bridged to GPIO16 the stub can be driven by the watchdog's own WAKE pulse instead of the ESP32's
timer, which makes the wake-up independent of the ESP32's RTC. It is optional: if the RTC timer failed, the
missing kick would cause a reset anyway. Note that WAKE is active-high and the button wakes on low; mixing
levels needs ext0 for one and ext1 for the other [IDF sleep modes].

### 3.4 Recommended circuit, exact values

| Ref | Value | Connection |
|---|---|---|
| U_WDT | TPL5010DDCR, C473912 | VDD (1) to +3V3 always-on; GND (2) |
| C | 100 nF X7R | VDD to GND at the part [TPL5010 section 10] |
| R_EXT | **124 kΩ 1 %**, 0603 (C22788, 232,683 in stock) | DELAY/M_RST (3) to GND. Nothing else on this pin but a test pad. |
| R_EXT_TEST | footprint in parallel position, not fitted | Fit **22 kΩ** instead of 124 kΩ for a 1-minute interval on the bench [TPL5010 Table 3: 22.02 kΩ = 1 min]. |
| R | 100 kΩ | DONE (4) to GND. DONE also to GPIO3. |
| R | 1 kΩ | WAKE (5) to the GPIO16 option jumper |
| R | **1 kΩ** | RSTn (6) to JP_WDT |
| JP_WDT | solder jumper, bridged by default, with a cut line | to EN. Cut or open to defeat the watchdog. |
| EN pull-up, capacitor | 10 kΩ, 1 µF | Already in section 2.1; the 10 kΩ is RSTn's pull-up. |

Interval, my arithmetic from the datasheet's equation and coefficients (T > 1000 s set: a = 0.3177,
b = -136.2571, c = 34522.468; the same formula reproduces the datasheet's 124.91 kΩ = 3600 s):

- 124.0 kΩ gives **3541 s (59.0 min)**.
- With 1 % resistor tolerance: 3460 to 3622 s. Oscillator tolerance adds 0.5 %, and 100 to 400 ppm/C over
  temperature [TPL5010 7.5].
- Kick no less often than every 45 minutes: that leaves margin for the ESP32's uncalibrated sleep clock.

Why 1 kΩ on RSTn: the open drain has to discharge the 1 µF. 1 kΩ limits the peak to 3.3 mA, inside the part's
5 mA pin limit [TPL5010 7.1]. EN then sits at about 0.3 to 0.4 V, under the 0.825 V reset threshold
[S3 Table 5-4], and discharges in a few milliseconds, against a 320 ms pulse and a 50 µs requirement
[WROOM Table 4-6]. After release EN crosses 0.75 x VDD about 14 ms later (my arithmetic, 10 kΩ x 1 µF).

Why 1 hour and not 2: a hang costs between one and two intervals with whatever was on still on. One hour
halves that for one extra stub wake per hour. 169 kΩ would give 7116 s if you prefer fewer wakes.

Supply current: 35 nA, against microamps for the TLC555 circuit. The 124 kΩ resistor carries current only
during the 100 ms power-up reading.

### 3.5 Power-up and flashing

- Power-up: EN is held low for about 0.4 s by RSTn, then the RC. This is a longer and cleaner power-on reset
  than the RC alone.
- A watchdog reset is a full EN reset: RTC memory is lost and firmware cannot tell it from power-on.
- Flashing with firmware running: the reset comes at the end of the first interval that has no kick, so there
  is always at least one full interval, 57 minutes or more, after the last kick. A flash takes a minute or two.
- Flashing a blank or broken module: the watchdog resets it every 59 minutes. A flash that happens to straddle
  that moment fails and is simply repeated. For long bench sessions open JP_WDT.
- The RESET button does not restart the watchdog interval. Wiring the button to the watchdog's manual-reset
  input instead would, but then JP_WDT would also disable the button, so the button stays on EN as on the C3
  board.

---

## 4. LoRa

### 4.1 Module choice

| | **Ebyte E22-900M22S** | Ai-Thinker Ra-01SH |
|---|---|---|
| LCSC, stock, price | C411293, 1,376, $7.37 | C2764087, 3,160, $4.58 |
| Chip | SX1262 | SX1262 |
| Frequency range | 850 to 930 MHz [E22 2.2]: covers 868 and 915 | "803MHz~930MHz" on the features page, but the same datasheet's electrical table says "Working frequency 410~525 MHz" [Ra-01SH]. The document is not reliable. |
| Reference | **32 MHz TCXO**, powered from DIO3 [E22 4.1, 4.2] | Crystal (schematic shows a 4-pad crystal on XTA/XTB) [Ra-01SH section 5] |
| RF switch | RXEN and TXEN pins, both active-high; TXEN may be tied to DIO2 [E22 section 3, 4.1] | Switch driven from DIO2 through an on-module inverter; RXEN and TXEN pins also brought out [Ra-01SH section 5] |
| Sleep current | 2 µA [E22 2.2] | Not stated; "standby 1.6 mA" only |
| Supply | 1.8 to 3.7 V operating, 3.3 V recommended; damage above 3.7 V [E22 2.1, 2.2] | 2.7 to 3.6 V |
| TX / RX current | 119 mA / 6.8 mA | 140 mA max / 4.2 mA min |
| Antenna | IPEX (U.FL) socket on the module, and pad 21 [E22] | IPEX socket, or pad 1 |
| Size | 14.0 x 20.0 x 3.0 mm, 22 pads at 1.27 mm | 16 x 17 x 3.2 mm, 16 pads at 2.0 mm |
| KiCad footprint | None in the library | `RF_Module:Ai-Thinker-Ra-01-LoRa` is the same family outline; match to the Ra-01SH drawing UNVERIFIED |

**Recommendation: E22-900M22S.** Semtech says a TCXO "may be required" in "environments with extreme
temperature variation" [SX1262 4.1.4], which describes this buoy, and the E22 is the one with a TCXO and a
datasheet that states its sleep current. The cost is $2.80 more, thinner stock and a footprint to draw. The
two modules are not footprint-compatible, so there is no drop-in fallback. Other stocked options were worse:
E22-900M30S (1 W, 650 mA), E22-900MM22S (255 in stock), Silicontra SX1262TR4-GC (180), RFM95 and Seeed
Wio-SX1262 (0).

SX1262 itself: 1.8 to 3.7 V, 150 to 960 MHz, sleep 160 nA cold / 600 nA with configuration kept
[SX1262 Tables 3-3, 3-5, 3-7].

### 4.2 Connections

| E22 pad | Name | Connect to |
|---|---|---|
| 1 to 5, 10, 11, 12, 20, 22 | GND | Ground |
| 6 | RXEN | GPIO9, 100 kΩ PD |
| 7 | TXEN | Pad 8 (DIO2) only. Not to the MCU. |
| 8 | DIO2 | Pad 7 |
| 9 | VCC | +3V3_LORA, with 10 µF + 100 nF at the pad |
| 13 | DIO1 | GPIO14, 100 kΩ PD |
| 14 | BUSY | GPIO37 |
| 15 | NRST | Option jumper to GPIO15, and a test pad |
| 16 | MISO | GPIO13 |
| 17 | MOSI | GPIO11 |
| 18 | SCK | GPIO12 |
| 19 | NSS | GPIO10, 100 kΩ PU to +3V3_LORA |
| 21 | ANT | See 4.5 |

Firmware sets DIO2 as the RF-switch control and DIO3 as the TCXO supply. The TCXO voltage is not in the Ebyte
datasheet; 1.8 V is what open-source projects use for this module (UNVERIFIED).

### 4.3 Power-gate it

Yes, with a TPS22917 (C2681320, 19,050 in stock) from +3V3, enabled by LORA_EN. Sleep current alone (2 µA)
would not justify it. The reasons are:

- After any reset the radio is guaranteed off. An ungated SX1262 left in receive by a crashed firmware would
  draw 6.8 mA until someone re-initialised it.
- It is the hardware half of "radios never on together".
- It gives a reset when the NRST line is not wired.

Cost: with the rail off, firmware must hold NSS, SCK, MOSI and RXEN low. The NSS pull-up goes to +3V3_LORA, not
+3V3, for the same reason.

### 4.4 E22-900M22S footprint

From the datasheet drawing [E22 section 3]. Origin at the module centre, top view, IPEX socket at the lower
left, units mm.

- Body 14.0 x 20.0 (tolerance 0.1), height 3.0.
- Castellated pads on the two 20 mm edges, pitch 1.27. Module pad on the underside: 0.90 long (inward from
  the edge) x 0.80 wide; castellation hole 0.50.
- Left edge (x = -7.0), top to bottom: pads 12 to 19, then a gap, then 20, 21, 22.
- Right edge (x = +7.0), top to bottom: pads 11 down to 4, then a gap, then 3, 2, 1.
- First pad centre 2.00 from the top edge; the gap between pads 19 and 20 (and 4 and 3) is 5.57 centre to
  centre; last pad centre 1.00 from the bottom edge. Check: 2.00 + 7 x 1.27 + 5.57 + 2 x 1.27 + 1.00 = 20.00.

| y (mm) | Left pad (x = -7.0) | Right pad (x = +7.0) |
|---|---|---|
| +8.00 | 12 GND | 11 GND |
| +6.73 | 13 DIO1 | 10 GND |
| +5.46 | 14 BUSY | 9 VCC |
| +4.19 | 15 NRST | 8 DIO2 |
| +2.92 | 16 MISO | 7 TXEN |
| +1.65 | 17 MOSI | 6 RXEN |
| +0.38 | 18 SCK | 5 GND |
| -0.89 | 19 NSS | 4 GND |
| -6.46 | 20 GND | 3 GND |
| -7.73 | 21 ANT | 2 GND |
| -9.00 | 22 GND | 1 GND |

The datasheet gives no board land pattern. Suggested land, my choice: 1.8 x 0.8 mm centred on the module edge
(x from 6.1 to 7.9), which leaves 0.9 mm outside the body for a fillet. Ground pour under the module on the
top layer and no other tracks under it [E22 4.1]. Check the first assembled board against a physical module
before ordering quantity.

### 4.5 Antenna

- The module has both an IPEX socket and pad 21. Whether both are live at once, or a link on the module selects
  one, is not in the datasheet (UNVERIFIED; inspect a sample).
- **Recommended: use the module's own IPEX socket with a short cable to an adhesive flexible 868/915 MHz
  antenna** stuck vertically to the inside of the head wall, as far from the Iridium and GNSS antennas as the
  head allows. No RF trace on the board, no matching work, and the band choice (868 or 915) becomes a choice
  of antenna, not of board. No specific antenna part has been checked (UNVERIFIED); it is bought and fitted
  by hand.
- Board option at no cost: bring pad 21 out on a short 50 Ω trace through an unfitted pi network to a pad for
  a quarter-wave wire (86 mm at 868 MHz, 82 mm at 915 MHz, free-space figures, my arithmetic) or to the KiCad
  footprint `RF_Antenna:Texas_SWRA416_868MHz_915MHz`. A printed antenna needs tuning on a network analyser in
  the real housing, so it is the fallback, not the plan.
- The antenna must not be inside a metal enclosure [E22 4.1]. Never transmit without an antenna attached.

---

## 5. Interfaces

### 5.1 I2C

One bus, GPIO35 SDA and GPIO36 SCL, pulled up with **2.2 kΩ to +3V3_SW**.

| Address | Device | How the address is set | Source |
|---|---|---|---|
| 0x40 | INA226 | A1 = GND, A0 = GND | INA226 Table 6-2 |
| 0x42 | MAX-M10S | Fixed default | M10S Table 18 |
| 0x44 | SHT40-AD1B (or -AD1F) | Fixed by part number; -BD1B is 0x45 | SHT4x p.1 |
| 0x46 | BMP581 | SDO to GND (0x47 if SDO to VDDIO; must not float) | BMP581 5.6 |
| 0x48 | ADS1115 | ADDR to GND | ADS1115 Table 7-2 |

No clashes. Two things to avoid: the INA226 can be strapped to 0x42 (A0 = SDA) or 0x44 (A1 = VS), which would
collide; and the ADS1115 also answers the general-call address. Free for spare-pad devices: anything else.

Pull-up value: 2.2 kΩ sinks 1.5 mA, inside every device's rating (SHT4x minimum is 390 Ω [SHT4x Table 3]). At
an assumed 100 pF of bus it gives a rise time of about 190 ns, good for 400 kHz (my arithmetic, using
Sensirion's t = 0.8473 x R x C). The 10 kΩ in Sensirion's example circuit would limit this bus to 100 kHz.

Rail rule (finding 2): ADS1115, SHT40, BMP581 and the pull-ups all take their supply from +3V3_SW. The INA226
is on the always-on +3.3V in design-power.md, which is allowed: it is never unpowered. With the sensor rail
off it sees both bus lines low, which is not a valid transaction. Its alert pull-up goes to +3.3V. Firmware
releases SDA and SCL (input, no pull-up) before switching the rail off.

GNSS on the same bus:

- GNSS VCC and V_IO come from a second TPS22917, GNSS_EN on GPIO45, **fed from +3V3_SW**, so the GNSS can never
  be powered while the bus is unpowered.
- Between the bus and the GNSS, one N-channel FET per line (the standard two-FET level-shifter circuit): gate
  to the GNSS rail, source to the GNSS pin, drain to the bus, 10 kΩ from each source to the GNSS rail. With the
  GNSS rail at 0 V both FETs are off and the GNSS pins are not driven, which is what the u-blox datasheet
  requires. That this circuit isolates when the low side is unpowered is standard practice; I did not open a
  reference for it (UNVERIFIED). Use a low-threshold part such as BSS138 (C40912, 380,847 in stock; threshold
  not read from a datasheet, UNVERIFIED), not a 2N7002, because the gate drive is only about 2.7 V.
- GNSS TXD, RXD, EXTINT and TIMEPULSE go to pads. No GNSS enable other than GNSS_EN is needed.
- If two GPIOs are ever freed, a separate GNSS bus is simpler than the FETs.

### 5.2 Top string, Maxbotix and the shared receive line

**The shared wire goes away.** On V5.1 four transmitters met on one receive pin and relied on firmware to
enable one at a time. On the ESP32 each source has its own pin and firmware points UART2's receiver at one of
them. Two outputs can never fight because they never touch.

Top string (SP3485, C8963, Basic, 374,650 in stock), powered from +3V3_SW because it draws 0.8 to 2 mA with no
load [SP3485]:

| SP3485 pin | Net | Default |
|---|---|---|
| RO | GPIO5 (also the one-wire line) | High-impedance when /RE is high [SP3485: three-state at RE = VCC] |
| /RE | GPIO6 | 100 kΩ PU to +3V3_SW: receiver off until firmware enables it |
| DE | GPIO7 | 100 kΩ PD: driver off |
| DI | GPIO47 | 100 kΩ PD |

One-wire option (DS28EA00 chain): data on GPIO5 as an open-drain pin, **2.2 kΩ to +3V3_SW**. The DS28EA00
allows 0.3 to 2.2 kΩ and a 3.0 to 5.5 V pull-up voltage [DS28EA00]; 2.2 kΩ is also what the C3 board used
(R28). The connector-side jumper that selects one-wire or RS-485 stays as designed for V5.2. In one-wire mode
firmware leaves /RE high; the pull-up then holds it so even before firmware runs.

Maxbotix (HRXL-MaxSonar-WR):

- **Drop the MAX14611.** Its serial output goes through **10 kΩ in series to GPIO18, with a 1N5819WS (C191023,
  Basic) from GPIO18 to +3V3**. This is the arrangement on the C3 board's sounder input (R14, D4). It passes a
  3.3 V signal unchanged and clamps a 5 V one to about 3.5 V, inside the ESP32's VDD + 0.3 V limit. The clamp
  voltage rests on an assumed 0.2 V diode drop at 0.15 mA, which the C3 notes also flag as unmeasured.
- A two-resistor divider is not used because it would not work if the sensor is run from 3.3 V.
- The sensor is specified from 2.7 to 5.5 V, and needs 2.8 V or more at -40 C; it draws 2.3 mA average
  (49 mA peak) at 3.3 V and 3.1 mA (98 mA peak) at 5 V [HRXL]. So it can run from +3V3_SW, with its output
  then at 3.3 V. Provide a jumper for its supply: +5V (as V5.1, default) or +3V3_SW. Running from 3.3 V means
  the 5 V buck need not start for a snow-depth reading. Whether range suffers is a bench question.
- TTL models (MB738x) idle high; RS232 models (MB736x) are the same levels inverted [HRXL]. The ESP32 UART can
  invert its receiver in software, so either works.
- Pin 4 (ranging start/stop) has an internal pull-up and may be left open [HRXL]. It goes to a pad. Switching
  the sensor's supply is the enable.

Controller port (MAX3491): RO through 1 kΩ to GPIO4. The transmit side is reserved on the option pins (1.6).
If the MAX3491 can be unpowered while the ESP32 is awake, nothing here drives its pins, so no rule is needed.

### 5.3 Iridium 9603

From the Iridium developer's guide (the copy I could open is Revision 2.1 Draft 3; check against a current
one):

| Signal | 9603 pin | ESP32 | Levels |
|---|---|---|---|
| DF_S_TX (data into the modem) | 6 | GPIO41 | Modem input high is 2.0 V minimum, 5.5 V maximum. ESP32 output is fine. |
| DF_S_RX (data out of the modem) | 7 | GPIO42 via 1 kΩ | Modem output high is guaranteed only to **2.4 V**; the ESP32 guarantees a high only above **2.475 V**. A 75 mV shortfall on paper. Into a CMOS input the real level should be near 3.3 V. Measure it. |
| ON/OFF | 5 | GPIO39, 3.3 kΩ PD | On at 2.0 V or more, off at 0.5 V or less. |
| NETWORK AVAILABLE | 19 | pad only | 3.3 V output, high = available. |

- Default 19200 baud. The modem starts when power is applied and ON/OFF is high.
- Before switching off: send the flush command (AT*F), take ON/OFF low, and do not re-apply power until 2 s
  after the supply has reached 0 V.
- Firmware must take GPIO41 low before the 5 V rail is removed, or it back-feeds the unpowered modem.

### 5.4 Enables: what each one expects

| Net | Load | Active | Note |
|---|---|---|---|
| EN_5V | Switched 5 V buck EN | High | Floats on = must have the 10 kΩ PD. |
| EN_12V | Switched 12 V buck EN | High | **Polarity changed from V5.1.** |
| EN_3V3SW | TPS22917 ON | High | Sensors, I2C pull-ups, SP3485, NeoPixel, one-wire pull-up, and the GNSS switch's input. |
| MEAS_EN | 2N7002 gate of the sense switch | High | Wait 50 ms before reading (design-power.md 8.2). |
| GNSS_EN | TPS22917 ON | High | Only effective with EN_3V3SW on. |
| LORA_EN | TPS22917 ON | High | From the always-on rail. |
| REG_SLEEP | TPS62177 SLEEP | High = normal | Section 2.4. |
| IRI_ONOFF | 9603 pin 5 | High | |

### 5.5 NeoPixel and LEDs

- Logic margin: WS2812B needs 0.7 x its own supply for a high, which is 2.31 V on a 3.3 V rail; the ESP32
  guarantees 2.64 V [WS2812B; S3 Table 5-4]. Margin 0.33 V. The level is not the problem.
- The supply is: 3.3 V is under the 3.5 V minimum (finding 7). Blue is the colour most likely to fail in the
  cold. Powering it from 5 V instead would break the logic level (3.5 V needed). Keep it on +3V3_SW as V5.1
  and do not rely on it. SK6812MINI-E (C5149201, 196,295 in stock) is an alternative whose datasheet I did
  not open (UNVERIFIED).
- 330 Ω in series at the ESP32 and 100 nF at the LED.
- Status LED (GPIO43) and blue LED (GPIO40) are plain LEDs on the always-on rail and work at any temperature.

### 5.6 Battery voltage and main-present

Both come from one pin, MAIN_SENSE on GPIO1 (ADC1_CH0), through the switched divider in design-power.md
section 8: 18 V reads 2.35 V, inside the ADC's 0 to 2.9 V range at maximum attenuation, where the stated
error is 50 mV [HDG 1.3.11]. Firmware raises MEAS_EN (GPIO2), waits, reads, and lowers it. "Main present" is
that reading against a threshold. The INA226 gives the accurate figure.

### 5.7 Keeping the radios apart

Radios are used one at a time. What enforces it:

- Reset state: GNSS, LoRa and Iridium are all off by pull-down. Wi-Fi and BLE are off until firmware starts
  them.
- Firmware order in the field: GNSS on, fix, **GNSS_EN low**; then LORA_EN high, exchange, **LORA_EN low**;
  then EN_5V and IRI_ONOFF. Field builds never start Wi-Fi or BLE.
- GNSS must be off before the Iridium transmits if they share an antenna path through the PE4259 (finding 9).
- REG_SLEEP must be high (normal mode) before any radio or rail is enabled.

---

## 6. SHT40 and BMP581 on the tongue

### 6.1 Circuits

**SHT40-AD1B-R2** (C2909890, 13,462 in stock, $1.55), DFN-4 1.5 x 1.5 mm:

| Pin | Name | Connect to |
|---|---|---|
| 1 | SDA | I2C_SDA |
| 2 | SCL | I2C_SCL |
| 3 | VDD | +3V3_SW, 100 nF to GND at the pin |
| 4 | VSS | GND |

Address 0x44, fixed. Supply 1.08 to 3.6 V, idle 0.1 µA typical, 350 µA while measuring [SHT4x Table 3, 5.4,
Fig. 1]. KiCad footprint `Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad`. Do not solder
the centre pad and put no copper under the part other than its four pads [SHT4x 5.3].

Consider **SHT40-AD1F-R2** (C7461846, 2,191 in stock, $2.43) instead. By Sensirion's naming the F suffix is
the version with a protective membrane over the opening; the datasheet revision I opened lists only the
uncovered "B" version, so this is UNVERIFIED. Same footprint and address.

**BMP581** (C5362283, 9,864 in stock, $2.04), LGA-10 2.0 x 2.0 x 0.75 mm:

| Pin | Name | Connect to |
|---|---|---|
| 1 | VDDIO | +3V3_SW, 100 nF |
| 2 | SCK | I2C_SCL |
| 3, 8, 9 | VSS | GND |
| 4 | SDI | I2C_SDA |
| 5 | SDO | GND: address 0x46 |
| 6 | CSB | VDDIO: selects I2C |
| 7 | INT | GND, and leave the interrupt disabled in firmware |
| 10 | VDD | +3V3_SW, 100 nF |

[BMP581 Table 28, Fig. 26, section 6.2.] Put 10 Ω in series with the supply to both pins: Bosch asks for it
when the supply can rise faster than 10 µs [BMP581 6.2.5], and it costs nothing. There is no matching footprint
in the KiCad library; draw it from Bosch's Figure 32, which I did not read numerically (UNVERIFIED). Bosch
asks for no vias, tracks or solder mask under the part [BMP581 8.2].

### 6.2 What matters on the tongue

From the datasheets:

- Self-heating is negligible. The SHT40 dissipates about 1.2 mW for the roughly 10 ms of a measurement; even
  if that were continuous, its 297 K/W to ambient would give 0.3 K, and a single reading gives far less (my
  arithmetic from [SHT4x Tables 3, 5.5]). The BMP581 runs at microamps.
- The SHT40's heater is different: up to about 75 mA, for removing condensation, limited to 5 % duty, and
  readings are invalid while it runs [SHT4x 4.8]. It is useful here after riming or spray. The 3.3 V regulator
  must be in normal mode first.
- The SHT40 keeps working in condensing conditions, but reads nothing useful while liquid water sits on it
  [SHT4x 4.8].
- Temperature response time depends on the board under the sensor [SHT4x note 9].
- Soldering shifts the BMP581's offset slightly; Bosch calls this reversible and not cumulative
  [BMP581 8.4.1].
- BMP581 absolute accuracy is specified for -5 to 65 C in the tighter figure and is looser over the full
  range (parts-candidates.md).

Engineering judgement, not from a datasheet (UNVERIFIED):

- **Heat from the board is the real error, not self-heating.** Place both sensors at the far tip. Cut slots
  across the root of the tongue so only two narrow bridges carry the four tracks. No ground pour on the
  tongue; thin tracks. Keep the regulators, the ESP32 and the modem socket away from the root.
- **Read the air sensors first** after waking, before the radios and bucks have warmed the board.
- **Sunlight on a bare tongue will read high.** In still air and full sun a board can sit several degrees
  above air temperature. The tongue needs shade with airflow, a small shield or louvred cap. This is a
  mechanical question for the head design and the largest risk to the air-temperature number.
- **Conformal coating:** coat the tongue for corrosion, but keep coating and its solvent off both sensors,
  with about 2 mm clear all round. The SHT40's opening and the vent in the BMP581's lid must stay open. Mask
  them during coating; coating vapour can also shift a humidity sensor, so let it cure fully before sealing
  the head. Sensirion's handling instructions were not opened.
- **Orientation:** mount so the sensor openings face down or sideways, so meltwater and spray drain away
  rather than pool. Leave no pocket around them where ice can bridge.
- The pressure sensor does not need to be in moving air. If the head is vented, it could sit on the main board
  instead and leave the tongue to the SHT40. If the head is sealed, it must be outside.

---

## 7. Firmware changes forced by the hardware

1. Every pin number. No SERCOM setup, no `pinPeripheral`.
2. **12 V enable is active-high** (was active-low).
3. Console is native USB. Iridium moves to UART1. The V5.1 "Serial2 shared bus" becomes UART2 re-pointed
   between GPIO5 (string) and GPIO18 (Maxbotix); the controller port gets UART0.
4. GNSS is read over I2C at 0x42, not a UART. It was not connected at all on V5.1.
5. Watchdog: no more pulse-the-555. One rising edge on GPIO3 at least every 45 minutes, including through
   deep sleep by a wake stub.
6. Sleep is ESP32 deep sleep: every wake is a cold boot. State lives in RTC memory, and anything that must
   survive a watchdog or button reset lives in flash.
7. First thing at boot: drive REG_SLEEP high. Last thing before sleep: drive it low and hold it.
8. Rail discipline: use I2C only with +3V3_SW on; before any rail goes off, take the pins that feed it low
   (I2C, top-string DI and DE, NeoPixel, Iridium TX, LoRa NSS/SCK/MOSI/RXEN).
9. Sensors: BME280 (0x77) becomes SHT40 (0x44) plus BMP581 (0x46). LTC2945 (0x6F) becomes INA226 (0x40), with
   energy summed in firmware while awake. ADS1115 is unchanged at 0x48.
10. The W25Q16 SPI flash is gone; storage is a partition of the module's own flash.
11. Buttons: the ROM-search button is now the BOOT/USER button on GPIO0.
12. Only the top string exists at the head. The air-temperature and bottom-string one-wire pins are gone.
13. One-wire and RS-485 for the top string share GPIO5; keep /RE high in one-wire mode.
14. New: SX1262 driver with DIO2 as RF switch, DIO3 as TCXO supply, RXEN on GPIO9, and reset by power cycle
    unless the option jumper is fitted.
15. No pin is 5 V tolerant. ADC readings use the ESP32's calibration and ADC1 only.
16. Field builds must not start Wi-Fi or BLE.
17. Wake sources: timer, GPIO0 low, and optionally WDT_WAKE high. There is no wake on loss of main power;
    check MAIN_SENSE at every wake.
18. Stay awake while USB_PRESENT (GPIO44) is high, or flashing needs the BOOT and RESET buttons.
19. Main voltage and presence: raise MEAS_EN, wait 50 ms, read MAIN_SENSE and the INA226, lower MEAS_EN.

---

## 8. Open questions and bench tests

### For you to decide

1. **Pin merges (1.3).** Is the BOOT button acceptable as the user button? Is a status LED that flickers with
   the boot log acceptable? Is it acceptable that losing main power does not wake the board (finding 5)? A
   wake would need a logic-level main-present line and one of the option pins.
2. **32 kHz crystal: fit or not?** Without it the sleep timer runs from the ESP32's internal oscillator,
   whose drift over temperature I could not find a figure for (UNVERIFIED). Fitting it uses both option pins.
   How accurately must the buoy wake?
3. **Watchdog interval:** 1 hour (124 kΩ) as proposed, or 2 hours (169 kΩ)?
4. **LoRa band and antenna:** 868 or 915, and is an adhesive flex antenna on the head wall acceptable?
5. **Maxbotix supply:** stay on 5 V, or move to 3.3 V so the 5 V buck is not needed for a reading? Which
   model number is fitted (TTL or RS232 output)?
6. **Air-sensor shading:** what covers the tongue? Is the head vented or sealed (decides where the BMP581
   goes)? Membrane SHT40 or plain?
7. **GNSS backup:** is a coin cell that the GNSS drains at 32 µA acceptable, or should V_BCKP be fed some
   other way, or left unpowered?
8. **Antenna switch:** how is the PE4259 controlled on V5.1, and does it need a line from the MCU?
9. **MAX3491:** which rail powers it on the V5.2 design, and is its receiver-enable pin controlled?
10. **How often are sensors read compared with GNSS fixes?** If the same every wake, the GNSS switch and
    isolator could be dropped and the GNSS run straight from +3V3_SW.

### Bench tests

| # | Test | Pass condition |
|---|---|---|
| 1 | ESP32 wake from deep sleep with REG_SLEEP held low until the wake stub raises it, at room temperature and cold, on a Joulescope | Wakes every time; 3.3 V stays above about 3.0 V. Otherwise close the always-normal jumper. |
| 2 | Watchdog with 22 kΩ fitted: stop kicking | Reset 1 to 2 minutes later; all rails off during the reset. |
| 3 | Wake-stub kick: charge per kick, and sleep current with the stub running | Average added current under 1 µA. |
| 4 | Flash over USB with the watchdog connected, firmware running and module blank | No mid-flash reset inside one interval. |
| 5 | Scope every enable (EN_5V, EN_12V, EN_3V3SW, GNSS_EN, LORA_EN, MEAS_EN, IRI_ONOFF) and the USB_PRESENT node through power-up, RESET, a watchdog reset and download mode | None rises above its off threshold. IRI_ONOFF stays under 0.5 V. |
| 6 | 9603 DF_S_RX high level at GPIO42 | Above 2.6 V. |
| 7 | Maxbotix output at GPIO18 with the sensor on 5 V, and again on 3.3 V | High between 2.6 and 3.6 V; readings good at both; compare range. |
| 8 | I2C at 400 kHz with all five devices; rise time | Under 300 ns. GNSS pins at 0 V when GNSS_EN is low. |
| 9 | Current into +3V3_SW and +3V3_LORA with the rail off and the board awake | No back-feed: rail under 0.3 V. |
| 10 | E22: fit check on the footprint; TCXO start at -40 C; current asleep and gated | Link works cold; gated current under 0.1 µA. |
| 11 | NeoPixel at -30 C on 3.3 V | Note which colours still light. |
| 12 | Air temperature on the tongue against a reference, board idle and after an Iridium session, indoors and in sun | Sets the read order and the shield design. |
| 13 | Deep-sleep current of the whole MCU block | Compare with the 7 µA module figure [WROOM Table 6-7] plus the regulator. |

---

## Sources opened

| Tag | Document |
|---|---|
| WROOM | Espressif, ESP32-S3-WROOM-1 / WROOM-1U Datasheet v1.8. https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf |
| S3 | Espressif, ESP32-S3 Series Datasheet v2.2. https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf |
| HDG | Espressif, ESP Hardware Design Guidelines, ESP32-S3, "Release master", fetched 2026-11-17. https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/ |
| IDF sleep modes | ESP-IDF stable, ESP32-S3, Sleep Modes. https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/sleep_modes.html |
| IDF wake stub | ESP-IDF stable, ESP32-S3, Deep-sleep Wake Stubs. https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/deep-sleep-stub.html |
| TPL5010 | TI SNAS651A, Sept 2018. https://www.ti.com/lit/ds/symlink/tpl5010.pdf |
| TPS3435 | TI SNVSCF7A, Aug 2024. https://www.ti.com/lit/ds/symlink/tps3435.pdf |
| STWD100 | ST DocID014134 Rev 8, LCSC copy for C46043 |
| E22 | Ebyte E22-900M22S User Manual, LCSC copy for C411293 |
| Ra-01SH | Ai-Thinker Ra-01SH Specification V1.1, LCSC copy for C2764087 |
| SX1262 | Semtech SX1261/2 Data Sheet Rev 1.1, LCSC copy for C191341 |
| SHT4x | Sensirion SHT4x Datasheet Version 2, July 2021, LCSC copy for C2909890 |
| BMP581 | Bosch BST-BMP581-DS004-13. https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp581-ds004.pdf |
| M10S | u-blox MAX-M10S Data sheet UBX-20035208 R03 |
| INA226 | TI INA226 datasheet. https://www.ti.com/lit/ds/symlink/ina226.pdf |
| ADS1115 | TI ADS111x datasheet. https://www.ti.com/lit/ds/symlink/ads1115.pdf |
| TPS62177 | TI SLVSB35C. https://www.ti.com/lit/ds/symlink/tps62177.pdf |
| TPS22917 | TI TPS22917 datasheet. https://www.ti.com/lit/ds/symlink/tps22917.pdf |
| TPS54302, TPS62933 | TI datasheets, EN pin descriptions only |
| SP3485 | MaxLinear/Exar SP3485 datasheet, LCSC copy |
| DS28EA00 | Maxim DS28EA00 datasheet (Farnell copy 2079266.pdf) |
| HRXL | MaxBotix HRXL-MaxSonar-WR/WRC datasheet, document 11500. https://cdn.shopify.com/s/files/1/0550/8091/0899/files/11500.pdf |
| WS2812B | Worldsemi WS2812B datasheet (Adafruit copy). The stocked part is the -V6 revision, whose datasheet I did not open. |
| 9603 | Iridium 9603 SBD Transceiver Product Developers Guide, **Revision 2.1 Draft 3** (SparkFun copy). An old revision. |
| C3 board | `simb3-spark-aux-board-v0`: docs/parts.md, docs/erc-notes.md, mcu.kicad_sch, usb.kicad_sch |
| V5.1 | `simb3-embedded-code/v3-complete-pin-reference.md` |

Not opened, and so behind every UNVERIFIED above: MAX14611, MAX6369, BSS138, SK6812MINI-E, SHT40-AD1F and
WS2812B-V6 datasheets; Sensirion and Bosch handling instructions; Bosch's land-pattern figure; any flex
antenna datasheet; the V5.2 schematic; the ESP-IDF wake-stub example source; a current-revision 9603 guide.
