# SIMB3 main board V6.0: candidate parts

Checked 2026-11-17. This is a parts comparison only; nothing here is a design.

## How to read this

- **Stock, price, library type** come from the JLCPCB parts API on 2026-11-17. Prices are USD at the 10+ tier unless another tier is shown. Every part below is **Extended** unless marked **Basic**.
- **Verified** column:
  - **yes** = I opened the manufacturer datasheet PDF from the manufacturer's site and read the figure from its table.
  - **yes (LCSC copy)** = I read the manufacturer's datasheet PDF as mirrored by LCSC, because the manufacturer site would not serve it.
  - **no** = I could not open a datasheet. Figures in that row are from memory and must be checked before use.
- analog.com timed out on every attempt, so **LTC2946, LTC4412 and MAX14830 are unverified**. Sensirion's site also refused, so SHT40 figures are not quoted.
- "Iq" figures are the datasheet's IC quiescent current. Real no-load input current of a finished rail also includes feedback dividers, EN pull-ups and capacitor leakage, so it needs a bench measurement.

## Findings that change the design direction

1. **The old always-on 3.3 V module was the sleep-current problem.** The LMZ12003 datasheet gives 1 mA typical non-switching input current and 25 µA in shutdown. The recommended replacement is 4.8 µA (sleep mode) or 22 µA (normal mode).
2. **Only one fixed-3.3 V, sub-10 µA, 24 V+ buck is actually in stock: TPS62177.** The LMR36506 fixed-3.3 V version (the one with the 4 to 6.5 µA no-load figure) has 6 pieces; the LMR436xx family is effectively out of stock. The adjustable LMR36506 that is in stock draws 17 µA.
3. **Other parts can dominate sleep current once the regulator is fixed.** From the datasheets: MAX-M10S hardware backup is 32 µA and software standby 46 µA; INA226 VBUS pin is 830 kΩ (about 22 µA at 18 V if that still applies in power-down, which the datasheet does not state); each switched buck leaks about 2 µA when disabled; an LM74700 ideal-diode controller draws 80 µA when enabled. Each of these is larger than or comparable to the 3.3 V regulator's own Iq.
4. **An ideal-diode controller costs more energy than it saves on this board.** A Schottky loses about 2% during the short active periods and nothing in sleep. The controllers checked draw 80 to 150 µA continuously.
5. **A UART bridge may not be needed.** The MAX-M10S has an I2C port (datasheet section 5.2) as well as UART. Moving GNSS to I2C and the console to native USB leaves the three hardware UARTs for Iridium and the two RS-485 ports.
6. **INA228 (the natural LTC2946 replacement with energy accumulation) has zero stock** at JLCPCB. INA226 is plentiful but does not accumulate energy; PAC1934 does and has 474 in stock.
7. **BME280 has 1 piece in stock.** BMP581 plus the existing SHT40 is cheaper and available.
8. **ESP32-S3 modules with 8 MB octal PSRAM (the common N16R8) are rated only to 65 C and lose GPIO35 to 37.** Not a cold problem, but there is no reason to pick them.
9. **The proven 3.3 µH inductor (C15269) does not match the higher-voltage bucks.** TPS54302's datasheet table calls for 10 µH at 5 V and 15 µH at 12 V; TPS62177 is specified with 10 µH. New inductors are needed.

---

## 1. ESP32-S3 module

| Part | LCSC | Stock | Price | Size (mm) | Flash / PSRAM | Antenna | Temp | Verified |
|---|---|---|---|---|---|---|---|---|
| ESP32-S3-WROOM-1-N8 | C2913198 | 6,487 | $4.25 | 18.0 x 25.5 x 3.1 | 8 MB / none | PCB | -40 to 85 C | yes |
| ESP32-S3-WROOM-1-N8R2 | C2913204 | 11,309 | $4.01 | 18.0 x 25.5 x 3.1 | 8 MB / 2 MB quad | PCB | -40 to 85 C | yes |
| ESP32-S3-WROOM-1-N16R8 | C2913202 | 9,671 | $4.71 | 18.0 x 25.5 x 3.1 | 16 MB / 8 MB octal | PCB | -40 to **65 C** | yes |
| ESP32-S3-WROOM-1U-N8 | C2980297 | 861 | $4.13 | 18.0 x 19.2 x 3.2 | 8 MB / none | U.FL | -40 to 85 C | yes |
| ESP32-S3-WROOM-1U-N16 | C2980298 | 3,123 | $4.72 | 18.0 x 19.2 x 3.2 | 16 MB / none | U.FL | -40 to 85 C | yes |
| ESP32-S3-MINI-1-N8 | C2913206 | 17,197 | $4.17 | 15.4 x 20.5 x 2.4 | 8 MB / none | PCB | -40 to 85 C | yes |
| ESP32-S3-MINI-1U-N8 | C2980299 | 2,811 | $4.25 | 15.4 x 15.4 x 2.4 | 8 MB / none | U.FL | -40 to 85 C | yes |

Datasheets: [WROOM-1 / 1U v1.8](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf), [MINI-1 / 1U](https://www.espressif.com/sites/default/files/documentation/esp32-s3-mini-1_mini-1u_datasheet_en.pdf).

Facts from the WROOM-1 datasheet:

- **Deep sleep:** 7 µA typical with RTC memory on and RTC peripherals off; 8 µA with RTC peripherals on; 1 µA with EN held low. Light sleep is 240 µA, plus 40 µA for 2 MB PSRAM or 140 µA for 8 MB PSRAM. The datasheet does not state a PSRAM adder for deep sleep.
- **Wi-Fi TX peak:** 355 mA (802.11b, 20.5 dBm). BLE TX peak 344 mA at 20 dBm.
- **Hardware UARTs:** three (UART0, UART1, UART2), any pins via the GPIO matrix.
- **Native USB:** GPIO19 = D-, GPIO20 = D+.
- **Strapping pins to avoid or treat carefully:** GPIO0 (boot mode, weak pull-up), GPIO46 (boot mode, weak pull-down), GPIO45 (VDD_SPI voltage, weak pull-down, must not be pulled high at reset), GPIO3 (JTAG source, floating).
- **Octal-PSRAM modules (R8, R16V):** GPIO35, 36, 37 are used internally and unavailable.
- **Default console:** U0TXD = GPIO43, U0RXD = GPIO44.
- **Antenna keep-out:** the 1U is 6.3 mm shorter than the WROOM-1, which is the PCB-antenna section (18 mm wide). The datasheet marks that section as the keep-out zone and defers placement rules to the ESP32-S3 Hardware Design Guidelines, which I did not open. Any clearance figure beyond the antenna section itself is unverified. The 1U and MINI-1U have no keep-out.
- WROOM-1 and WROOM-1U share one pin layout per the datasheet's pin diagram note.

**Recommendation: ESP32-S3-WROOM-1-N8 (C2913198), on a footprint that also accepts the N8R2 and the 1U.** No PSRAM removes one unknown from the deep-sleep budget, and castellated pads are easier to inspect than the MINI's bottom-only pads. If the enclosure is metal or the antenna must sit away from the Iridium and GNSS antennas, use the WROOM-1U-N16 (the 1U-N8 has only 861 in stock). The trade-off is board area: 18 x 25.5 mm plus an antenna section at a board edge, against 15.4 x 15.4 mm for a MINI-1U.

---

## 2. Always-on 3.3 V buck

Target: 6 to 18 V in, rated 24 V or more, about 0.5 A peak, microamp quiescent.

| Part | LCSC | Stock | Price | Package | VIN operating / abs max | Iout | Quiescent (datasheet condition) | Shutdown | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|
| TPS62177DQCR (fixed 3.3 V) | C91241 | 9,991 | $0.48 | WSON-10 2x3 | 4.75 to 28 V / 30 V | 0.5 A | **4.8 µA typ, 10 max** in sleep mode; 22 µA typ, 36 max normal. EN high, no load, not switching, typical at VIN = 12 V | 1.5 µA typ | TA -40 to 85 C | yes |
| TPS62933DRLR (adjustable) | C3200405 | 5,793 | $0.37 | SOT-583 | 3.8 to 30 V / 32 V | 3 A | 12 µA typ non-switching, EN = 5 V | 2 µA typ | TJ -40 to 150 C | yes |
| LMR36506R3RPER (fixed 3.3 V) | C3190188 | **6** | $4.08 | VQFN-9 2x2 | 3 to 65 V / 70 V | 0.6 A | **6.5 µA typ input current in regulation, no load, VIN = 13.5 V**; 4 µA at 24 V | 0.5 µA typ at 13.5 V | TJ -40 to 150 C | yes |
| LMR36506RRPER (adjustable) | C2870127 | 1,746 | $1.29 | VQFN-9 2x2 | 3 to 65 V / 70 V | 0.6 A | 17 µA typ non-switching at 13.5 V (adjustable version has no bias pin) | 0.5 µA typ | TJ -40 to 150 C | yes |
| AP63203WU-7 (fixed 3.3 V) | C780769 | 467 | $1.20 | TSOT-23-6 | 3.8 to 32 V / 35 V | 2 A | 22 µA typ | 1 µA typ | TA -40 to 85 C | yes |

Datasheets: [TPS62177](https://www.ti.com/lit/ds/symlink/tps62177.pdf), [TPS62933](https://www.ti.com/lit/ds/symlink/tps62933.pdf), [LMR36506](https://www.ti.com/lit/ds/symlink/lmr36506.pdf), [AP6320x](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf).

Rejected: TPS562201 (17 V), TPS629210 (17 V), LM5165 (150 mA, almost no stock), LMR43610 / LMR43606 (out of stock or $9+), LT8606 / LT8607 (under 50 pieces).

Notes on the TPS62177:

- The 4.8 µA figure needs the SLEEP pin driven low. In sleep mode the guaranteed output current is 15 mA. The datasheet says the part "can deliver temporarily more than 15 mA while still in sleep mode, to allow micro controllers to wake up and drive the sleep signal High". Whether an ESP32-S3 boot fits inside "temporarily" is not something the datasheet answers; it needs a bench test. With SLEEP tied to VOUT the part simply runs at 22 µA.
- High-side switch resistance is 850 mΩ typical at VIN of 6 V or more, so full-load efficiency is modest. That is the accepted trade.
- 0.5 A is the limit. ESP32 TX alone peaks at 355 mA.
- It is specified with a 10 µH inductor.

**Recommendation: TPS62177DQCR.** It is the only fixed-output part here with single-digit-microamp quiescent, real stock and a 28 V rating, and it costs $0.48. The trade-off is the 0.5 A ceiling and the sleep-pin handshake. If the 3.3 V rail must carry more than about 0.4 A (Wi-Fi plus GNSS plus RS-485 drivers at once), use TPS62933 at 12 µA instead.

---

## 3. Switched 5 V buck for the Iridium modem

Target: 2 A or more, bursts of 1.3 to 1.5 A, off most of the time.

| Part | LCSC | Stock | Price | Package | VIN operating / abs max | Iout | Iq on | Shutdown | Control | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TPS54302DDCR | C311983 | 70,784 | $0.20 (50+) | TSOT-23-6 | 4.5 to 28 V / 30 V | 3 A | 45 µA | 2 µA typ | Peak current mode, 400 kHz, pulse skip | TJ -40 to 125 C | yes |
| TPS62933DRLR | C3200405 | 5,793 | $0.37 | SOT-583 | 3.8 to 30 V / 32 V | 3 A | 12 µA | 2 µA typ | Peak current mode, 200 kHz to 2.2 MHz, PFM | TJ -40 to 150 C | yes |
| TPS563300DRLR | C5219249 | 10,565 | $0.43 | SOT-583 | 3.8 to 28 V / 30 V | 3 A | 20 µA | 2 µA typ | Peak current mode, 98% max duty | TJ -40 to 150 C | yes |
| LMR33630ADDAR | C841384 | 25,915 | $0.53 | SOIC-8 EP | 3.8 to 36 V / 38 V | 3 A | 24 µA | 5 µA typ | Peak current mode, 400 kHz | TJ -40 to 125 C | yes |
| AP63205WU-7 (fixed 5 V) | C2071056 | 62,557 | $0.37 | TSOT-23-6 | 3.8 to 32 V / 35 V | **2 A** | 22 µA | 1 µA typ | Peak current mode, 500 kHz, PFM | TA -40 to 85 C | yes |

Datasheets: [TPS54302](https://www.ti.com/lit/ds/symlink/tps54302.pdf), [TPS563300](https://www.ti.com/lit/ds/symlink/tps563300.pdf), [LMR33630](https://www.ti.com/lit/ds/symlink/lmr33630.pdf).

**Recommendation: TPS54302DDCR.** It has 3 A of headroom over the 1.5 A burst, the deepest stock, the lowest price and a hand-reworkable SOT-23-6. The trade-off is that I did not find a stated maximum duty cycle in its datasheet, so its behaviour when the 9 V backup sags towards 5.5 V is not documented; TPS62933 and TPS563300 both document 98% duty with frequency foldback. If the last-message-on-backup case is the priority, use TPS62933 here as well. The AP63205 needs no feedback divider but 2 A is too close to the burst current. Datasheet-recommended inductor for TPS54302 at 5 V is 10 µH.

No transient-response numbers are quoted because I did not read the load-step plots closely enough to compare parts. Bulk capacitance at the modem will matter more than the choice between these controllers.

---

## 4. Switched 12 V rail for cabled sensors

Target: 0.5 to 1 A. Input may be below 12 V on the 9 V backup.

| Part | LCSC | Stock | Price | Package | VIN operating / abs max | Iout | Iq on / shutdown | What it does with VIN below 12 V | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|
| TPS62933DRLR (buck) | C3200405 | 5,793 | $0.37 | SOT-583 | 3.8 to 30 V / 32 V | 3 A | 12 µA / 2 µA | Extends on-time, folds frequency down to about 140 kHz, up to 98% duty. Output follows VIN minus resistive drop, unregulated | TJ -40 to 150 C | yes |
| LMR51610XDBVR (buck) | C20539658 | 8,139 | $0.52 | SOT-23-6 | 4 to 65 V / 70 V | 1 A | 26.5 µA / 0.8 µA | 98% maximum duty; output follows VIN | TJ -40 to 150 C | yes |
| TPS54302DDCR (buck) | C311983 | 70,784 | $0.20 (50+) | TSOT-23-6 | 4.5 to 28 V / 30 V | 3 A | 45 µA / 2 µA | Maximum duty not found in datasheet | TJ -40 to 125 C | yes |
| L78M12ABDT-TR (linear) | C61534 | 22,187 | $0.23 (50+) | DPAK | 35 V abs max | 0.5 A | 6 mA / no enable pin | Dropout 2 V typ, so about 7 V out from 9 V in | TJ -40 to 125 C | yes (LCSC copy) |
| MIC29201-12WU (V5.1 part) | C641221 | **0** | n/a | TO-263-5 | 26 V operating / 60 V abs | **0.4 A** | 140 µA at 1 mA load, 13 mA at 400 mA | Low-dropout: follows VIN closely (40 mV typ at light load) | TJ -40 to 125 C | yes (LCSC copy) |

Datasheets: [LMR516xx](https://www.ti.com/lit/ds/symlink/lmr51606.pdf); L78M and MIC29201 read from LCSC copies.

Note: the V5.1 LDO is a 400 mA part, so the old 12 V rail could never supply the 0.5 to 1 A asked for here. At 18 V in it also burned a third of the power as heat. A linear regulator at 1 A and 18 V in would dissipate 6 W, which rules out the L78M12.

**Is a buck acceptable? Yes, given the rail is not needed on backup.** Below about 12.5 V in, any of these bucks stops regulating and passes roughly VIN through, which is the same thing the old LDO did. It does no harm provided firmware keeps the rail disabled when on backup. The same droop will happen if the main pack sags below about 12.5 V when cold or near end of life, so the sensors' minimum supply voltage matters.

**Recommendation: TPS62933DRLR.** It is the candidate whose low-dropout behaviour is actually documented, it is rated 30 V, and 3 A leaves margin for cable inrush. The trade-off is a small SOT-583 package. Using it on the 5 V rail too would cut one BOM line.

---

## 5. Power / energy monitor on the battery input

| Part | LCSC | Stock | Price | Package | Bus voltage max / abs | Accumulates energy? | Supply current | Shutdown | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|
| INA226AIDGSR | C49851 | 57,037 | $0.56 | VSSOP-10 | 36 V / 40 V | No (instantaneous V, I, P) | 330 µA typ, 420 max | 0.5 µA typ, 2 max | -40 to 125 C | yes |
| PAC1934T-I/JQ | C623960 | 474 | $2.97 | UQFN-16 4x4 | 32 V | **Yes**, 48-bit, four channels | 585 µA at 1024 samples/s; 16 µA at 8 samples/s with four channels | 5 µA sleep; 0.1 µA power-down | -40 C minimum | yes (LCSC copy) |
| INA228AIDGSR | C2887910 | **0** | n/a | VSSOP-10 | 85 V | Yes (energy and charge) | 640 µA typ | 2.8 µA typ, 5 max | -40 to 125 C | yes |
| INA219AIDR | C138706 | 4,209 | $0.76 | SOIC-8 | **26 V** (also abs max) | No | 0.7 mA typ | 6 µA typ | -40 to 125 C | yes |
| LTC2946 (V5.1 part) | C683700 | 7 | $12.52 | MSOP-16 | not confirmed | Yes | not confirmed | not confirmed | not confirmed | **no** |

Datasheets: [INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf), [INA228](https://www.ti.com/lit/ds/symlink/ina228.pdf), [INA219](https://www.ti.com/lit/ds/symlink/ina219.pdf); PAC1934 from LCSC copy. The LTC2946 datasheet could not be opened.

Caveats:

- **INA226 VBUS input impedance is 830 kΩ.** At 18 V that is about 22 µA. The datasheet gives the 0.1 µA power-down leakage for the shunt inputs but does not say whether the VBUS divider is disconnected in power-down. Measure it, or plan for VBUS to be sensed after a switch.
- **INA226 does not integrate.** Firmware has to sum power while awake. Nothing is measured during sleep, and microamp sleep currents are far below what a 20 mΩ shunt can resolve anyway.
- INA219's 26 V absolute maximum leaves little margin above 18 V.

**Recommendation: INA226AIDGSR, powered down between measurements.** It is a twentieth of the LTC2946's price with 57,000 in stock and 0.5 µA in power-down. The trade-off is losing hardware energy accumulation. If accumulated energy across sleep periods matters, PAC1934 is the in-stock part that does it, and its four channels could also watch the 5 V and 12 V rails, at the cost of 16 µA while sampling slowly.

---

## 6. Barometric pressure sensor

| Part | LCSC | Stock | Price | Package | Range | Accuracy (datasheet) | Standby current | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|
| BMP581 (Bosch) | C5362283 | 9,864 | $2.04 | LGA-10 2x2 | 300 to 1250 hPa | Absolute +/-0.3 hPa (300 to 1100 hPa, -5 to 65 C) and +/-0.75 hPa over the full temperature range per the spec table (I did not confirm whether these are typical or maximum); front page states +/-0.5 hPa max | 0.55 µA deep standby at 25 C; 1.3 µA at 1 Hz | -40 to 85 C | yes |
| DPS368XTSA1 (Infineon) | C3232508 | 10,783 | $3.52 | VLGA-8 2x2.5 | 300 to 1200 hPa | Absolute +/-1 hPa; relative +/-0.06 hPa | 0.5 µA standby; 1.7 µA at 1 Hz | -40 to 85 C | yes (LCSC copy) |
| BMP388 (Bosch) | C779278 | 10,271 | $6.22 | LGA-10 2x2 | 300 to 1250 hPa | Absolute +/-0.5 hPa (300 to 1100 hPa, -20 to 65 C) | 2 µA sleep; 3.4 µA at 1 Hz | -40 to 85 C | yes |
| BME280 (V5.1 part) | C92489 | **1** | $8.13 | LGA-8 2.5x2.5 | 300 to 1100 hPa | not re-read | 0.1 µA sleep | -40 to 85 C | yes |
| ICP-20100 (TDK) | C5343527 | 16,376 | $1.58 | LGA-10 | not checked | not checked | not checked | not checked | **no** |

Datasheets: [BMP581](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp581-ds004.pdf), [BMP388](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp388-ds001.pdf), [BME280](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf); DPS368 from LCSC copy.

No single pressure, temperature and humidity part is sensibly in stock: BME280 has 1 piece; BME680 (1,949) and BME688 (4,432) cost $9 to $10 and add a gas heater nobody asked for.

**Recommendation: BMP581 alongside the existing SHT40-AD1B (C2909890, 13,467 in stock, $1.55).** The pair costs $3.59 against $8.13 for an unobtainable BME280, with better pressure accuracy. The DPS368 is the alternative worth a look for a buoy: its datasheet claims IPx8 (50 m for one hour), which may matter if condensation reaches the board, at the cost of looser absolute accuracy.

---

## 7. Diode-OR of main (18 V) and 9 V backup, with reverse-polarity protection

| Option | Part | LCSC | Stock | Price | Rating | Forward loss | Quiescent / leakage | Reverse-polarity protection | Verified |
|---|---|---|---|---|---|---|---|---|---|
| Plain Schottky | SS34 (MDD), SMA, **Basic** | C8678 | 2,597,574 | $0.035 | 40 V, 3 A, -55 to 125 C | 0.55 V max at 3 A | No supply current. Reverse leakage 0.5 mA **max** at 25 C at rated voltage | Yes, inherent | yes (LCSC copy) |
| Plain Schottky | SS54 (MDD), SMA, **Basic** | C22452 | 1,622,099 | $0.045 | 40 V, 5 A | lower than SS34 at the same current (table not read in full) | similar class | Yes | partly |
| Ideal-diode controller plus N-FET | LM74700QDBVRQ1 | C2941042 | 12,794 | $2.46 plus FET | 3.2 to 65 V, blocks to -65 V, -40 to 125 C | Regulates 20 mV | **80 µA typ, 130 max** enabled; 0.9 µA typ with EN low (FET body diode then conducts like an ordinary diode) | Yes | yes |
| Ideal-diode controller plus N-FET | LM5050MKX-1/NOPB | C473393 | 31,940 | $0.69 plus FET | 5 to 75 V | not read | 100 µA typ at 12 V on VS, plus IN pin current | not confirmed | yes (current only) |
| Ideal-diode controller plus P-FET | DZDH0401DW-7 | C3235552 | 16,297 | $0.85 plus FET | 40 V max input, 50 V reverse | not read | 147 µA operating in the datasheet's example circuit | Yes per datasheet | yes |
| Ideal-diode controller plus P-FET | LTC4412ES6#TRPBF | C514442 | 3,225 | $2.85 plus FET | from memory: 2.5 to 28 V | from memory: about 20 mV | from memory: about 11 µA | from memory: yes | **no** |

Datasheets: [LM74700-Q1](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf), [LM5050-1](https://www.ti.com/lit/ds/symlink/lm5050-1.pdf), [DZDH0401DW](https://www.diodes.com/assets/Datasheets/DZDH0401DW.pdf). LM66200 was checked and rejected (5.5 V maximum).

Loss comparison, using my own arithmetic rather than datasheet figures:

- **Active, on main:** a 1.5 A, 5 V burst is about 0.46 A from an 18 V pack at 90% converter efficiency. Assuming about 0.4 V across an SS34 at that current (I did not read the forward curve; the table only gives 0.55 V max at 3 A), the diode loses about 0.18 W, roughly 2% of the energy drawn. An ideal diode would lose about 10 mW.
- **Sleep:** the Schottky costs nothing. An enabled LM74700 costs 80 µA, which is several times the entire sleeping board. It only makes sense if its EN pin is driven low during sleep.
- **Active, on backup:** at 9 V the same burst is about 0.95 A, so the Schottky drop is about 4 to 5% of the backup's energy, and it eats into headroom as the 9 V cell sags.

Backup-battery leakage while main is present:

- With diode-OR, the backup's diode is reverse-biased by up to 9 V. Its reverse leakage flows **into** the backup cell as a small charging current; it does not drain it. The SS34 guarantee is only 0.5 mA maximum at 25 C and 40 V; real leakage at 9 V and in the cold will be far lower, but the datasheet does not guarantee a small number.
- A primary lithium 9 V cell should not be charged. Whether a few microamps matters is a question for the cell's datasheet, which I have not seen.
- An ideal-diode controller on the backup leg is powered from the backup battery, so an enabled LM74700 there would drain it at 80 µA.

**Recommendation: two SS34 Schottkys (Basic part, one per input).** They give reverse-polarity protection on both inputs for seven cents, draw nothing in sleep, and the 2% active loss is small next to the microamps a controller would add. The trade-off is 0.4 V of lost headroom on the backup and an unguaranteed leakage into the backup cell, which should be measured cold and warm. If that leakage turns out to matter, a P-FET ideal diode on the backup leg only (LTC4412 class) is the thing to evaluate, after its datasheet has been read properly.

---

## 8. More UARTs

| Part | LCSC | Stock | Price | Package | Host bus | Channels | FIFO | Supply / sleep | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|
| SC16IS752IPW,128 (NXP) | C57156 | 4,466 | $5.88 | TSSOP-28 | I2C 400 kbit/s or SPI 4 Mbit/s | 2, plus 8 GPIO | 64 bytes | 2.5 or 3.3 V; sleep under 30 µA at 3.3 V; 2.0 mA max operating | -40 to 95 C | yes |
| WK2132-ISSG (WeiKai) | C401039 | 517 | $2.36 | SSOP-16 | I2C, SPI or UART | 2 | 256 bytes | 2.5 to 5 V; auto-sleep exists, current not found in datasheet | datasheet states -45 to 85 C | partly (LCSC copy, Chinese) |
| WK2124-ISSG (WeiKai) | C86332 | 3,701 | $3.63 | SSOP-20 | SPI only | 4 | 256 bytes | 2.5 to 5 V; sleep current not found | datasheet states -45 to 85 C | partly (LCSC copy, Chinese) |
| CH9434A (WCH) | C39831286 | 3,464 | $2.44 | QFN-48 5x5 | SPI up to 20 Mbit/s | 4 | TX 1536, RX 2048 bytes | **sleep is 4.8 mA** | not found | partly (LCSC copy, Chinese) |
| MAX14830ETM+T | C2653202 | 1,721 | $12.48 | TQFN-48 7x7 | I2C or SPI | 4 | not confirmed | not confirmed | not confirmed | **no** |

Other SC16IS7xx variants are effectively out of stock: SC16IS750 (62, QFN only), SC16IS740 (under 100), SC16IS762 (5).

Datasheet: [SC16IS752 / SC16IS762](https://www.nxp.com/docs/en/data-sheet/SC16IS752_SC16IS762.pdf).

All of these need a crystal or clock and should sit on switched 3.3 V so they cost nothing in sleep. The CH9434A's 4.8 mA "sleep" makes that mandatory.

**Recommendation: first try not to need one.** V5.1's serial devices are Iridium, GNSS and two RS-485 ports. With the console on native USB and the MAX-M10S on its I2C port, three hardware UARTs are enough. If a bridge is still needed, use **SC16IS752IPW**: it is the only one here with a complete English datasheet, a stated -40 C rating and a stated sleep current. The trade-off is price ($5.88 for two ports); WK2132 is less than half that but its datasheet gives no current figures and stock is thin.

---

## 9. Load switches for switched 3.3 V sensor power

| Part | LCSC | Stock | Price | Package | VIN | Imax / Ron | Iq on | Off leakage | Extras | Temp | Verified |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TPS22917DBVR | C2681320 | 19,055 | $0.28 (50+) | SOT-23-6 | 1 to 5.5 V | 2 A / 80 mΩ | **0.5 µA typ** | **10 nA typ, 100 nA max** to 85 C | Reverse-current blocking, adjustable rise and discharge | -40 to 125 C | yes |
| TPS22919DCKR | C2149796 | 16,186 | $0.10 (50+) | SC-70-6 | 1.6 to 5.5 V | 1.5 A / 90 mΩ | 8 µA typ | not read | Short-circuit protected, fixed discharge | TA -40 to 105 C | yes |
| TPS22918DBVR | C131941 | 66,406 | $0.25 (50+) | SOT-23-6 | 1 to 5.5 V | 2 A / 52 mΩ | 8.3 µA typ at 3.3 V | not read | Adjustable rise | -40 to 105 C | yes |
| SY6280AAC (Silergy) | C55136 | 97,153 | $0.07 (50+) | SOT-23-5 | 2.4 to 5.5 V | resistor-set limit | 25 µA typ | 0.1 µA typ, 1 max | Programmable current limit | TA -40 to 85 C | yes (LCSC copy) |
| AO3401A P-FET, **Basic** | C15127 | 1,431,328 | $0.064 (50+) | SOT-23 | 30 V Vds (not re-read) | not re-read | none | not re-read | Bench-proved on the C3 board; no slew control or protection | not re-read | no |

Datasheets: [TPS22917](https://www.ti.com/lit/ds/symlink/tps22917.pdf), [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf), [TPS22918](https://www.ti.com/lit/ds/symlink/tps22918.pdf).

**Recommendation: keep TPS22917DBVR.** It is in stock, cheap, and its 0.5 µA on-state and 10 nA off-state currents are the right numbers for this board; the 8 µA of the TPS22918 and TPS22919 would be spent whenever a sensor rail is on. For rails where a short on a cable is plausible, TPS22919 adds short-circuit protection. AO3401A is the fallback for rails where slew rate does not matter.

---

## 10. Other V5.1 parts

| V5.1 part | JLCPCB status | Suggested | LCSC | Stock | Price | Note |
|---|---|---|---|---|---|---|
| ATSAMD21G18A-AU | C78624, 812 in stock, $3.05 | ESP32-S3-WROOM-1-N8 | C2913198 | 6,487 | $4.25 | See section 1 |
| LMZ12003 x2 | C187916, **13 in stock**, $8.22 each | TPS62177 and TPS54302 | | | | 20 V maximum input, 1 mA quiescent |
| MAX-M10S | C4153167, 639 in stock, $10.63 | Keep | | | | I2C port frees a UART. Backup current is 32 µA hardware, 46 µA software standby. Quectel L76K (C2916234, 3,126, $3.86) and ATGM336H (C90770, 4,130, $2.90) are cheaper and share the footprint size, but I did not read their datasheets |
| MAX3491 | | MAX3491ESD-TUDI | C53286104 | 2,412 | $0.89 | Already bench-proved. Its datasheet lists a shutdown mode; current not read |
| SP3485 | | SP3485EN-L/TR, **Basic** | C8963 | 374,651 | $0.18 (20+) | Supply current is 1 to 2 mA with no load and there is no shutdown figure, so it must sit on switched 3.3 V |
| USB, ESD, TVS | | TYPE-C-31-M-12 (C165948), USBLC6-2SC6 (C7519), PSM712 (C32677, **Basic**) | | 512,103 / 38,283 / 120,335 | $0.15 / $0.12 / $0.27 | All reused, all in stock |
| Inductor SWPA4030S3R3MT | C15269, 17,341 in stock | New 10 µH and 15 µH parts needed | | | | 3.3 µH does not match the datasheet values for these bucks. Not selected here |

---

## Rough per-board cost: old power and sensing parts against recommended

Prices are JLCPCB list at the tiers shown above, excluding passives, inductors and assembly fees.

| Function | V5.1 part | V5.1 cost | V6.0 recommended | V6.0 cost |
|---|---|---|---|---|
| 3.3 V always-on | LMZ12003 | $8.22 | TPS62177 | $0.48 |
| 5 V switched | LMZ12003 | $8.22 | TPS54302 | $0.20 |
| 12 V switched | MIC29201-12 | no JLCPCB stock; price unknown | TPS62933 | $0.37 |
| Power monitor | LTC2946 | $12.52 | INA226 | $0.56 |
| Environment | BME280 | $8.13 | BMP581 + SHT40 | $3.59 |
| Input OR-ing | n/a | | SS34 x2 | $0.07 |
| **Total** | | **about $37 plus the LDO** | | **about $5.30** |

Three new inductors will add back roughly a dollar (not priced, since none were selected). JLCPCB also charges a one-off fee per Extended part type per order; I did not look that fee up. The recommended list has five Extended power parts where the old one had four.

MCU for reference: ATSAMD21G18A-AU $3.05 against ESP32-S3-WROOM-1-N8 $4.25.

---

## Open questions for the owner

1. **Is Wi-Fi or BLE used in the field, or only on the bench?** It sets the 3.3 V peak current (355 mA TX), whether 0.5 A from the TPS62177 is enough, and whether a PCB antenna or U.FL module is wanted.
2. **Total 3.3 V peak load:** ESP32 plus GNSS (100 mA inrush per its datasheet) plus RS-485 drivers plus sensors. If it exceeds about 0.4 A, the always-on buck should be TPS62933 at 12 µA rather than TPS62177.
3. **Is the MAX-M10S V_BCKP kept alive during sleep?** At 32 µA it would be the largest sleep load on the board.
4. **How many serial ports are really needed at once?** If GNSS can move to I2C and the console to USB, no UART bridge is needed.
5. **Does accumulated energy have to be measured in hardware across sleep**, as the LTC2946 did, or is firmware integration while awake acceptable? That decides INA226 against PAC1934.
6. **Can the 9 V lithium cell deliver the burst?** Roughly 1 A at the cell for a 1.5 A, 5 V Iridium burst, more as it sags, and worse at -40 C. I have no datasheet for the cell.
7. **Can the 9 V cell tolerate microamps of reverse (charging) leakage** through a Schottky for months? Needs the cell datasheet and a cold and warm leakage measurement.
8. **What is the minimum supply the 12 V cabled sensors accept?** The 12 V rail will droop with any of these regulators once the pack falls below about 12.5 V.
9. **Is the 24 V input margin firm?** TPS62177 and TPS54302 are 28 V operating and 30 V absolute maximum, which meets it; nothing here was chosen on the assumption it could be relaxed.
10. **Pressure sensor exposure:** is the sensor vented to outside air where it can get wet? If so the IPx8 DPS368 may be worth its looser accuracy.

## What I could not confirm

- LTC2946, LTC4412 and MAX14830 datasheets (analog.com unreachable). Every electrical figure for them above is from memory or absent.
- SHT40 datasheet (not fetched; part is reused on the owner's bench experience).
- ESP32-S3 antenna keep-out dimensions beyond the module's own antenna section; they live in the Hardware Design Guidelines.
- Deep-sleep current contribution of the module PSRAM.
- Schottky forward drop at 0.5 to 1 A and reverse leakage at 9 V (only table maxima were read).
- Maximum duty cycle of the TPS54302.
- Whether the INA226 VBUS divider is disconnected in power-down.
- Sleep currents for the WK2132 and WK2124, and the temperature rating of the CH9434A.
- Transient-response comparison between the 5 V buck candidates.
- ICP-20100, L76K and ATGM336H electrical data, and AO3401A ratings (not re-read).
- JLCPCB's Extended-part fee.
