# SIMB3 main board V6.0: power section design

Paper design, 2026-11-17. No CAD yet. Inputs were [requirements.md](requirements.md) and
[parts-candidates.md](parts-candidates.md); every figure taken from the candidates file was re-read in the
datasheet before use.

## How to read this

- A figure followed by a tag such as `[TPS62177 EC]` was read from that datasheet (list in section 16).
  "EC" means the electrical characteristics table, "AMR" the absolute maximum ratings table.
- Figures read off a datasheet graph are marked "graph" and are good to roughly 10 to 20 percent.
- **UNVERIFIED** means I did not find it in a manufacturer document I opened. Do not rely on it.
- Stock and Basic/Extended status are from the JLCPCB parts API on 2026-11-17.
- Arithmetic that is mine, not the datasheet's, is shown so it can be checked.

## 1. Summary

| Function | Choice | LCSC | JLCPCB stock, type |
|---|---|---|---|
| +3.3V always on | TPS62177DQCR, fixed 3.3 V, 10 µH | C91241 | 9,991, Extended |
| +5V switched (Iridium) | TPS62933FDRLR (forced-continuous version), 10 µH, 500 kHz | C5219272 | 3,200, Extended |
| +12V switched (controller port) | TPS62933DRLR (same footprint, light-load mode), 10 µH, 500 kHz | C3200405 | 5,788, Extended |
| Input OR diodes, main, backup, USB | 3 x PMEG6030ELP low-leakage Schottky | C2908821 | 3,243, Extended |
| Input monitor | INA226AIDGSR, 20 mΩ shunt after the OR | C49851 | 57,027, Extended |
| Main voltage and presence sense | Switched tap (AO3401A + 2N7002) feeding INA226 VBUS and one ADC pin | C15127, C8545 | Basic |
| USB bench supply | Schottky, AP2112K-3.3, TPS22917 used as a reverse-blocking switch into +3.3V | C8598, C51118, C2681320 | Basic, Extended, Extended |
| Input clamp | SMAJ20A on the ORed input | C148209 | 1,854, Extended |

Sleep current drawn from an 18 V pack by this power section: **about 11 µA typical at 25 °C**, about 22 µA
adding up every datasheet maximum that exists (table in section 12). Each microamp of 3.3 V load elsewhere on
the board adds about 0.26 µA at the pack.

Findings that change the design direction are collected in section 2.

## 2. Findings that change the direction

1. **USB through a diode into the ORed input cannot be the bench supply.** The TPS62177 needs 4.75 V minimum
   and its rising undervoltage threshold is 4.5 to 4.7 V `[TPS62177 EC]`. VBUS less a diode drop is 3.9 to
   5.0 V. So the board needs a separate 3.3 V path from USB (section 9). The +5V and +12V rails are not
   usable from USB alone.
2. **The TPS62933 and TPS54302 enable pins turn the regulator ON when left floating.** Both have an internal
   pull-up current `[TPS62933 pin table, 9.3.6]` `[TPS54302 pin table]`. A floating ESP32 pin in deep sleep
   would switch the rail on. An external pull-down is mandatory (section 10).
3. **SS34 leakage is not guaranteed low.** The MDD datasheet's typical curve is about 1.5 µA at 25 °C and
   about 80 µA at 75 °C at the 9 V seen here, but the only guarantee is 500 µA at 25 °C `[SS34 table, Fig. 2]`.
   That current flows into the primary 9 V cell whenever main is present. PMEG6030ELP gives 20 nA typical at
   10 V and 1 µA maximum at 60 V for about 0.1 V more forward drop (section 4).
4. **A diode-OR does not keep the backup in reserve near main end of life.** The diodes pass whichever
   battery is higher. A 9 V lithium cell sits above a main pack that has sagged to 9 V, so the backup
   starts carrying the whole board, including Iridium bursts, before main is "gone". This is a property of
   the chosen topology, not a part problem. See open question 1.
5. **Capacitors cannot carry an Iridium burst; the cell must.** The 9603 guide specifies an 8.3 ms burst at
   1.5 A `[9603 3.2]`. That is 12.5 mC. Holding the 5 V rail within 0.2 V on charge alone would need about
   62,000 µF. On backup the 9 V cell therefore has to deliver about 1.3 to 1.5 A pulses at 5.9 V or more at
   its terminals (section 6.6).
6. **The plain Iridium 9603 wants 5.0 V ± 0.2 V including burst droop; the 9603N allows ± 0.5 V**
   `[9603 Table 9]`. The regulator's own tolerance uses most of ± 0.2 V. Which modem is fitted matters
   (open question 3).
7. **The INA226 on this board measures main voltage, not system voltage**, because its VBUS pin is fed from
   the switched main tap. Nothing measures the backup cell. Open question 5 offers a second tap.
8. **Hot-plugging an 18 V pack into ceramic capacitors can overshoot towards twice the pack voltage**, and
   the series Schottky then holds the peak. The TPS62177 absolute maximum is 30 V `[TPS62177 AMR]`. A TVS is
   added (section 4.5).

## 3. Architecture

```
MAIN_IN+ --+-- D1 (PMEG6030ELP) --+
           |                      |
           +-- Q1 switched tap    +-- VIN_OR --[R1 20 mΩ shunt]-- VSYS --+-- U1 TPS62177  -> +3.3V (always on)
               -> VMAIN_SW        |      |                               +-- U2 TPS62933F -> +5V_BUCK -FB1-> +5V
               -> INA226 VBUS     |      D5 SMAJ20A to GND               +-- U3 TPS62933  -> +12V
               -> MAIN_SENSE ADC  |
BKUP_IN+ ----- D2 (PMEG6030ELP) --+
VBUS ------+-- D3 (PMEG6030ELP) --+
           +-- D4 (B5819W) -- U5 AP2112K-3.3 -- U6 TPS22917 (ON from VBUS) -> +3.3V
```

Design choices at this level:

- **Shunt position.** Options: in the main lead before D1, or after the OR node. Chosen: after the OR node.
  The INA226 inputs must stay between -0.3 V and 40 V `[INA226 AMR]`, so they have to sit behind the
  reverse-polarity diodes. The shunt then measures total board current from any source.
- **Where the INA226 reads bus voltage.** Options: VSYS (after the diodes) or the main battery itself.
  Chosen: the main battery, through a switch. The requirement is to measure main and to tell that main is
  absent; VSYS cannot do either once the backup holds it up.
- **12 V lockout on backup.** Options: firmware only, or a hardware voltage lockout. Chosen: firmware only,
  with the enable pulled down by default. A voltage lockout cannot tell a fresh 9 V lithium cell (about
  9.5 V, UNVERIFIED) from a main pack near its 9 V end of life, so any threshold that blocks the backup also
  kills the controller port on a low main pack. Open question 4 gives the hardware option.

## 4. Input: OR diodes, reverse polarity, clamp

### 4.1 Diode choice

| Part | Forward drop at 1 A, 25 °C | Reverse leakage at about 10 V | Guaranteed leakage | Source |
|---|---|---|---|---|
| SS34 (MDD, Basic, C8678) | about 0.43 V (graph) | about 1.5 µA at 25 °C, about 80 µA at 75 °C, about 600 µA at 100 °C (graph) | 500 µA at 25 °C, 40 V; 5 mA at 125 °C | `[SS34 table, Fig. 2, Fig. 3]` |
| RB058LAM-60 (ROHM, C509927, 2,715) | about 0.52 V (graph) | about 0.03 µA at 25 °C, about 3 µA at 75 °C (graph) | 4 µA at 25 °C, 60 V | `[RB058LAM-60 table, curves]` |
| **PMEG6030ELP** (Nexperia, C2908821, 3,243) | 0.525 V typ, 0.585 V max | 20 nA typ at 25 °C; about 3 µA at 85 °C (graph) | 1 µA at 25 °C, 60 V | `[PMEG6030ELP Table 7, Fig. 5]` |

The SS34 datasheet has no curve below 25 °C. PMEG6030ELP has a -40 °C curve: leakage falls to picoamps and
forward drop at 1 A rises to about 0.62 V `[PMEG6030ELP Fig. 4, Fig. 5]`.

**Chosen: PMEG6030ELP for D1, D2 and D3.** One Extended part, guaranteed leakage, 60 V rating. The cost is
about 0.1 V more drop than SS34. A P-FET ideal diode on the backup leg was considered and rejected: the
simple version (gate driven from the main rail) depends on the main node being pulled down hard enough to
overcome D1's own leakage, and a version that firmware switches on could charge a primary lithium cell at
amps if firmware got it wrong.

What flows into the 9 V cell while main is present: D2 is reverse-biased by VIN_OR minus the cell voltage,
about 8 to 9 V at an 18 V main. With PMEG6030ELP that is about 20 nA typical at 25 °C, about 3 µA at 85 °C,
and far less in the cold. Whether a primary 9 V lithium cell tolerates that is the cell maker's call; I have
no cell datasheet (open question 2).

### 4.2 Voltage ratings

- Main reversed (-18 V) with backup present: D1 sees 18 V + 9 V = 27 V. Rating is 60 V.
- Backup reversed with main present: D2 sees 18 V + 9 V = 27 V. Rating is 60 V.
- A reversed battery puts no negative voltage on VIN_OR, so D5, the shunt and the INA226 are protected.

### 4.3 Dissipation

Worst steady case is +12V at 1 A from an 18 V main: about 12 W / 0.9 / 17.5 V = 0.76 A through D1, about
0.4 W. The package is rated 0.75 W on a standard footprint and 1.25 W with 1 cm² of cathode copper at 25 °C
`[PMEG6030ELP Table 5]`. Give D1 and D2 at least 1 cm² of cathode copper.

### 4.4 Parts

| Ref | Value | Package | LCSC | Notes |
|---|---|---|---|---|
| D1 | PMEG6030ELPX | SOD-128 | C2908821 | MAIN_IN+ (anode) to VIN_OR (cathode) |
| D2 | PMEG6030ELPX | SOD-128 | C2908821 | BKUP_IN+ to VIN_OR |
| D3 | PMEG6030ELPX | SOD-128 | C2908821 | VBUS to VIN_OR, see section 9 |
| D5 | SMAJ20A, unidirectional | SMA | C148209 (Littelfuse, 1,854) | VIN_OR (cathode) to GND |
| R1 | 20 mΩ, 1 %, 2512 | 2512 | C500741 (Milliohm LR2512D-3W, 3,276) | Shunt. Ratings from the JLCPCB listing only; its datasheet was not opened. Substitute the V5.1 shunt if it is a known part. |
| C1 | 10 µF, 50 V, X5R, 10 % | 1206 | C13585 (Basic) | VIN_OR to GND, at the connector side of the shunt |

### 4.5 Clamp

SMAJ20A: 20 V working voltage, 22.2 to 24.5 V breakdown at 1 mA, 32.4 V clamp at 12.3 A, 1 µA maximum
leakage at 20 V `[SMAJ table]`. Pack maximum is 18 V, so it sits below the working voltage. The 32.4 V figure
is at 12.3 A; ringing current here is a few amps, where the clamp voltage is nearer breakdown (my estimate,
no curve read). The TPS62177 limit is 30 V and the TPS62933 limit is 32 V `[AMR tables]`, so this needs the
bench test in section 15. It must sit after the diodes: a unidirectional TVS ahead of them would short a
reversed battery.

No electrolytic or polymer capacitor is placed on VSYS as a damper. Their leakage specifications are far
above this board's whole sleep budget (general property, UNVERIFIED against a specific part). A footprint
for a series RC damper (R2 1 Ω 1206 plus C2 10 µF, DNP) is provided beside C1.

## 5. +3.3V always on: TPS62177DQCR

### 5.1 Why this part

It is the only candidate with single-digit microamp quiescent current, a 28 V rating and stock. Datasheet
figures used: VIN 4.75 to 28 V, absolute maximum 30 V; quiescent 22 µA typ / 36 max normal, 4.8 µA typ / 10
max in sleep mode; shutdown 1.5 µA typ / 5 max; undervoltage lockout 4.5 / 4.6 / 4.7 V rising and 2.9 V
falling; high-side switch 850 mΩ typ / 1430 max, low-side 320 / 530 mΩ; current limit 0.8 / 1.0 / 1.2 A;
about 1 MHz in PWM `[TPS62177 EC, 8.4.2]`. Sleep-mode quiescent current against temperature is 3.8 µA at
-40 °C and 6.2 µA at 85 °C (graph) `[TPS62177 Fig. 2]`.

### 5.2 Load check

Rated output is 0.5 A. The typical maximum-output curve shows about 0.8 A `[TPS62177 Fig. 29]`, and the
minimum current limit of 0.8 A less half the ripple gives about 0.66 A worst case (my arithmetic). Known
loads: ESP32-S3 Wi-Fi transmit peak 355 mA `[WROOM Table, 802.11b 20.5 dBm]`, bench only. SX1262 at 22 dBm
is about 118 mA, UNVERIFIED (Semtech datasheet not opened). The owner should add up the field case (LoRa
transmit, GNSS, RS-485, sensors) and confirm it stays under 0.5 A.

The 1.7 V gap between the rising and falling lockout thresholds means a sagging cell cannot make this rail
chatter. Dropout is not a concern: with the switch fully on the minimum input for 3.3 V at 0.5 A is
3.3 + 0.5 x (1.43 + 0.28) = 4.2 V `[TPS62177 eq. 4]`, below the specified minimum input.

### 5.3 Inductor

At 18 V in, 1 MHz, 10 µH: ripple = 3.3 x (1 - 3.3/18) / (10 µH x 1 MHz) = 0.27 A, or 0.34 A with the
inductor 20 % low. Peak at 0.5 A load = 0.64 to 0.67 A. The inductor should not saturate at the 1.2 A
maximum current limit.

Chosen: cjiang FXL0420-100-M (C177242, 203,271 in stock, Extended), 10 µH ± 20 %, 4.4 x 4.2 x 2.0 mm,
saturation current 1.6 A (30 % inductance drop, listed as the maximum-column figure; 2.2 A typical), heating
current 1.3 A, DCR 282 mΩ maximum, rated -55 to 125 °C `[FXL table, notes 2 to 5]`. The datasheet's own
inductor list runs from 135 to 350 mΩ `[TPS62177 Table 3]`. FXL0518-100-M (155 mΩ, 2.0 A) is the lower-loss
option if 5 x 5 mm fits.

### 5.4 Capacitors and DC bias assumptions

The datasheet asks for 2.2 µF at the input and 22 µF at the output, and allows 22 to 100 µF with 10 µH,
after tolerance and DC bias of about ± 20 % `[TPS62177 Table 2, 9.2.2.2.3, 9.2.2.2.4]`.

DC bias derating assumed throughout this document (applies to every regulator below):

| Capacitor | Applied voltage | Capacitance I assumed remains | Basis |
|---|---|---|---|
| 10 µF, 50 V, X5R, 1206 (C13585) | 18 V | 40 % (4 µF) | The TPS62933 datasheet quotes 3.45 µF at 24 V for a 10 µF, 50 V, 1206 X7R part `[TPS62933 10.2.2.9]`. Samsung's own curve for C13585 not opened: UNVERIFIED. |
| 22 µF, 25 V, X5R, 1206 (C12891) | 12 V | 40 % (9 µF) | UNVERIFIED assumption |
| 22 µF, 25 V, X5R, 1206 (C12891) | 5 V | 70 % (15 µF) | UNVERIFIED assumption |
| 22 µF, 25 V, X5R, 1206 (C12891) | 3.3 V | 85 % (19 µF) | UNVERIFIED assumption |

Rule applied: rated voltage at least twice the applied DC voltage, 1206 or larger for anything 10 µF and up,
X5R or X7R only. X5R is rated to -55 °C with ± 15 % change over temperature (dielectric class definition).
These percentages should be checked against the maker's curves before layout.

### 5.5 Parts list

| Ref | Value | Package | LCSC | Notes |
|---|---|---|---|---|
| U1 | TPS62177DQCR | WSON-10, 2 x 3 mm | C91241 | |
| L1 | 10 µH, FXL0420-100-M | 4.4 x 4.2 mm | C177242 | |
| C3 | 10 µF, 50 V, X5R, 10 % | 1206 | C13585 (Basic) | Input; about 4 µF at 18 V |
| C4, C5 | 22 µF, 25 V, X5R, 10 % | 1206 | C12891 (Basic) | Output; about 38 µF in place. Two fitted to reduce droop when the MCU wakes in sleep mode. |
| C6 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | At VIN pin |
| R3 | 100 kΩ, 1 % | 0603 | C25803 (Basic) | PG pull-up to +3.3V |
| R4 | 470 kΩ, 1 % | 0603 | C23178 (Basic) | SLEEP pull-up to +3.3V |
| JP1 | Solder jumper, open | | | Closed, ties SLEEP to +3.3V (sleep mode disabled) |

The fixed-output version has no feedback divider. FB is tied to ground as the datasheet recommends
`[TPS62177 pin table, 9.2.2.1]`.

### 5.6 Pin connections (DQC package, datasheet pin numbers)

| Pin | Name | Net |
|---|---|---|
| 1 | PGND | GND |
| 2 | VIN | VSYS (C3, C6 directly to pin 1) |
| 3 | EN | VSYS. Rated to VIN + 0.3 V, leakage 5 nA typ / 300 nA max at EN = VIN `[AMR, EC]` |
| 4 | NC | GND |
| 5 | FB | GND |
| 6 | AGND | GND |
| 7 | PG | PG_3V3 (R3 to +3.3V; test point; optional GPIO) |
| 8 | SLEEP | REG_SLEEP (R4 to +3.3V; GPIO; JP1) |
| 9 | SW | SW_3V3 (L1 pin 1) |
| 10 | VOS | +3.3V, taken at C4 |
| Pad | | GND |

L1: SW_3V3 to +3.3V. Do **not** connect PG to the ESP32 reset pin: PG goes low whenever the output sags
10 % in sleep mode (section 5.7), which would reset the MCU on every wake.

### 5.7 The SLEEP pin

What the datasheet says `[TPS62177 EC, 8.4.4, pin table, AMR]`:

- High is normal operation, low is sleep mode. Thresholds: high above 0.9 V, low below 0.3 V. Maximum 7 V.
- The pin has an internal pull-down. Leakage is 1.4 µA typical at 3.3 V; no maximum is given.
- Sleep mode guarantees 15 mA. The part "can deliver temporarily more than 15 mA" so an MCU can wake and
  raise the pin. If the load stays high the output falls until PG trips (87 to 93 % of 3.3 V, so 2.87 to
  3.07 V), then the part returns to normal mode by itself and re-enters sleep mode when the load drops. TI
  calls this "not a recommended operation mode".
- Sleep mode is not entered until soft start has finished.

Options:

1. SLEEP tied to +3.3V. Never sleeps; 22 µA instead of 4.8 µA. Always safe.
2. SLEEP driven straight from a GPIO with no external resistor. A floating pin (power-up, reset, a crash)
   reads low, so the part is in sleep mode exactly when the ESP32 is booting and drawing tens of milliamps.
3. **Chosen: SLEEP pulled up to +3.3V with 470 kΩ, and the GPIO pulls it low only to sleep.**

How it behaves:

- **Power-up, reset, firmware crash, pin floating:** R4 holds SLEEP high. With the typical 1.4 µA pull-down
  the pin sits at 3.3 - 1.4 µA x 470 kΩ = 2.6 V. It stays above 0.9 V until the pull-down reaches about
  5 µA, 3.6 times typical. The regulator is in normal mode and the ESP32 boots on a full 0.5 A supply.
  This is the safe default.
- **Awake:** firmware drives the GPIO high, or leaves it as an input.
- **Going to sleep:** switch off every 3.3 V load, then drive the GPIO low as the last action before deep
  sleep, and enable RTC pad hold so it stays low. Use an RTC-capable pin with no pull at reset; GPIO4 to
  GPIO8 qualify `[ESP32-S3 Table 2-1]`. Pad hold in deep sleep is an ESP-IDF feature I did not check in the
  chip datasheet: UNVERIFIED. If the hold is lost the pin floats, R4 pulls it high, and the cost is 17 µA,
  not a brown-out.
- **Waking:** the pin is still held low while the ROM and bootloader run. Firmware must release the hold and
  drive it high as early as possible (deep-sleep wake stub). Until then the regulator relies on the
  "temporarily more than 15 mA" behaviour, and the worst outcome the datasheet describes is a dip to the PG
  threshold, 2.87 to 3.07 V, before it switches itself to normal mode. The ESP32-S3 recommended minimum is
  3.0 V `[ESP32-S3 Table 5-2]`. This is requirements open item 4 and is bench test 2.
- **Logic levels:** ESP32 output high is at least 0.8 x 3.3 = 2.64 V, above 0.9 V. Output low is specified
  as at most 0.1 x 3.3 = 0.33 V `[ESP32-S3 Table 5-4]`, which on paper is 0.03 V above the 0.3 V threshold.
  That limit is a general figure; here the pin sinks 7 µA. Confirm with a meter.
- **Cost of R4:** 3.3 V / 470 kΩ = 7 µA at 3.3 V while asleep, about 1.8 µA at an 18 V pack. Net saving of
  sleep mode is about 17 - 1.8 = 15 µA.

If the bench test shows the wake dip is a problem, close JP1. The sleep budget becomes about 27 µA and
nothing else changes.

### 5.8 Layout and things that can bite

- Input capacitor C3 tight between pins 2 and 1. Inductor close to pin 9 and straight into C4. VOS (pin 10)
  routed from C4 as a short quiet trace, away from SW `[TPS62177 11.1]`.
- Thermal pad soldered, tied to both grounds.
- Light-load behaviour: below about 135 mA (half the ripple) the part skips pulses, and in sleep mode it
  runs fixed bursts when the output falls to threshold `[TPS62177 8.4.3, 8.4.4]`. Burst rate is in the kHz
  range and varies with load. This rail feeds the GNSS and LoRa receivers. Budget for an LC or ferrite
  filter at each RF supply pin, and check GNSS C/N0 with the board asleep-adjacent loads running.
- No minimum load.
- When this part is off by undervoltage, it connects a 175 Ω discharge resistor to VOS `[TPS62177 8.3.2]`.
  This matters on USB (section 9.4).
- Output accuracy in sleep mode is -1.6 % to +2.7 % `[TPS62177 EC]`, so the rail can sit at 3.39 V.

## 6. +5V switched for the Iridium modem: TPS62933FDRLR

### 6.1 Part and variant choice

Options: TPS54302, TPS62933 (light-load pulse-frequency mode), TPS62933F (forced continuous).

| | TPS54302 | TPS62933 / TPS62933F |
|---|---|---|
| Input range | 4.5 to 28 V, 30 V abs max | 3.8 to 30 V, 32 V abs max |
| Undervoltage lockout | 4.1 V rising (3.8 to 4.4), 3.6 V falling | 3.6 V rising (3.4 to 3.8), 3.3 V falling |
| Maximum duty | "100 % duty cycle as long as the BOOT to SW voltage is greater than 2.1 V"; no minimum off time or sustained-dropout figure given `[TPS54302 6.3.10]` | 98 %: frequency folds back to about 140 kHz, 7 µs on, 140 ns off `[TPS62933 9.4.6, EC]` |
| Reference | 0.596 V, ± 2.5 % | 0.8 V, ± 1 % at 25 °C, ± 2 % over temperature |
| Soft start | Fixed 5 ms | Set by capacitor (SS versions) |
| Light load | Pulse skip below 500 mA peak | Pulse frequency mode (plain), or fixed frequency (F) |
| Frequency | 400 kHz, 290 to 510 | 500 kHz, 450 to 550 (RT floating) |

**Chosen: the TPS62933 family for both switched rails, with the F version on +5V.** Reasons: documented
dropout behaviour for the sagging-backup case, lower lockout, tighter reference, adjustable soft start for
the modem's bulk capacitor. The F version is used on +5V because the modem idles at 34 mA average
`[9603 Table 9]`, well inside the range where the plain version drops into pulse-frequency mode with
"larger output voltage ripple and variable switching frequency" `[TPS62933 9.3.2]`. The F version stays at
500 kHz at any load. It costs 125 µA of quiescent current while enabled, which is irrelevant on a switched
rail, and it has the same 2 µA shutdown current `[TPS62933 EC]`. The F version has no spread spectrum; the
plain one does `[TPS62933 9.3.10]`. Both share one footprint and pinout, so either can be fitted in either
position.

### 6.2 What the modem needs

From the Iridium 9603 Developer's Guide, Table 9 and section 3.2:

- 5.0 V ± 0.2 V including burst droop (9603); ± 0.5 V (9603N). Measured at the modem connector.
- Ripple below 40 mV peak to peak. Noise limits: 100 mV p-p from 0 to 50 kHz; 5 mV p-p at 1 MHz in a 50 kHz
  bandwidth; 10 mV p-p at 1 MHz in a 1 MHz bandwidth; 5 mV p-p above 5 MHz in a 1 MHz bandwidth.
- Transmit peak 1.3 A, transmit average 145 mA, idle average 34 mA, idle and receive peak 156 mA.
- Droop over an 8.3 ms, 1.5 A burst no more than 0.2 V (0.5 V for the 9603N).
- In-rush limited to 4 A.
- After power-off, wait more than 2 s after the rail reaches 0 V before re-applying power.

The copy I opened is revision 2.1 draft 3. A later revision exists and should be checked.

### 6.3 Feedback divider

VOUT = 0.8 V x (1 + RTOP / RBOT) `[TPS62933 eq. 1]`. The datasheet recommends 10 kΩ at the bottom and lists
52.5 kΩ / 10.0 kΩ for 5 V `[TPS62933 9.3.4, Table 10-2]`.

RTOP = 51 kΩ + 1.5 kΩ in series = 52.5 kΩ (both Basic values), RBOT = 10 kΩ:
VOUT = 0.8 x (1 + 5.25) = **5.000 V**.

Tolerance: reference 784 to 816 mV over -40 to 150 °C (± 2 %) `[TPS62933 EC]`, plus 1 % resistors (about
± 1.7 % of the 4.2 V above the reference, ± 70 mV worst case), plus FB leakage of 0.15 µA maximum in
52.5 kΩ (8 mV). Worst case about 4.82 to 5.18 V. That fits ± 0.5 V with room for droop. It does not leave
room for droop inside ± 0.2 V; a plain 9603 would need 0.1 % resistors and a measured set point.

### 6.4 Inductor

Table 10-2 gives 6.8 µH typical for 5 V at 500 kHz. I chose 10 µH for both switched rails so they share one
part, and because lower ripple helps the modem's noise limits. The ripple ratio stays inside the datasheet's
20 to 60 % window `[TPS62933 10.2.2.7]`:

- 18 V in: ripple = 5 x (18 - 5) / (18 x 10 µH x 500 kHz) = 0.72 A (24 % of 3 A). Worst case with the
  inductor 20 % low and the frequency at 450 kHz: 1.0 A.
- 9 V in: 0.44 A.
- Peak at the 2 A design load: 2.36 A nominal, 2.5 A worst case. At 1.5 A: 1.86 A.

Chosen: cjiang FXL0630-100-M (C167223, 371,498 in stock, Extended), 10 µH ± 20 %, 7.0 x 6.6 x 3.0 mm,
saturation 4.9 A (30 % drop; 5.5 A typical), heating current 3.8 A (20 °C rise), DCR 68 mΩ maximum, -55 to
125 °C `[FXL table, notes]`. Saturation is 2 times the worst-case peak. It is below the regulator's 5.8 A
maximum high-side limit `[TPS62933 EC]`; the datasheet asks "ideally" for saturation at or above the limit
and requires it above full-load peak `[TPS62933 10.2.2.7]`. A molded inductor saturates softly, and the
valley limit (2.9 to 4.5 A) bounds a short circuit. FXL0640-100-M (5.0 A, 4 mm high) is the step up.

Deviation to test: 10 µH instead of the table's 6.8 µH changes the loop. See bench test 5.

### 6.5 Capacitors, soft start, in-rush

- Input: 2 x 10 µF, 50 V, 1206 plus 100 nF at the pins. About 8 µF in place at 18 V; the datasheet example
  runs on 6.9 µF `[TPS62933 10.2.2.9]`.
- Output at the regulator: 2 x 22 µF, 25 V, 1206, about 31 µF in place. Table 10-2 asks for 20 µF typical,
  10 µF minimum effective.
- Output ripple at the regulator: 0.72 A / (8 x 500 kHz x 31 µF) = 5.8 mV p-p `[TPS62933 eq. 20]`.
- Ferrite bead FB1 between the regulator's capacitors and the modem, then bulk C at the modem. Feedback is
  taken before the bead. Bead: BLM31PG330SN1L, 33 Ω at 100 MHz, 6 A, 9 mΩ (JLCPCB listing; Murata datasheet
  not opened: UNVERIFIED). Drop at 1.5 A is 14 mV. A 0 Ω link fits the same pads.
- Bulk at the modem: 470 µF, 10 V polymer aluminium, 6.3 x 7.7 mm SMD, 20 mΩ (C46550459, 35,371 in stock;
  the listing has no datasheet link: every figure UNVERIFIED). Polymer is chosen over wet aluminium because
  wet electrolytics lose most of their capacitance and gain ESR at -40 °C (general property, UNVERIFIED for
  a specific part). Its leakage does not matter because the rail is off in sleep. Fallback with a datasheet
  I can name but did not open: 2 x TAJD227K010RNJ, 220 µF 10 V tantalum, 0.5 Ω (C8024).
- Soft start: tSS = CSS x 0.8 V / 5.5 µA `[TPS62933 eq. 6]`. CSS = 100 nF gives 14.5 ms (12.3 to 17.8 ms over
  the 4.5 to 6.5 µA range). The SS pin must not float; 6.8 nF is the minimum `[TPS62933 pin table]`.
- In-rush at enable: (31 + 470 µF) x 5 V / 14.5 ms = 0.17 A plus the modem's own input capacitance. Well
  under the modem's 4 A limit. The regulator's own current limit (4.2 to 5.8 A high side) is above 4 A, so
  the modem must never be hot-plugged into a live +5V rail.
- If the output is still charged when the rail is re-enabled, the part waits until the soft-start ramp
  passes the feedback voltage before switching `[TPS62933 9.3.7]`.
- Large output capacitance: the datasheet warns that values well above Table 10-2 "can adversely affect the
  start-up behavior of the converter as well as the loop stability" and asks for a bode plot and load-step
  test `[TPS62933 10.2.2.8]`. Bench test 5.
- Discharge: the regulator has no output discharge. R13, 1 kΩ across +5V, draws 5 mA while on and gives a
  0.5 s time constant with 500 µF. Firmware should leave at least 5 s between power-off and power-on to
  meet the modem's 2 s rule.
- A supercapacitor must not be hung directly on this rail. After soft start an under-voltage below 65 % with
  current limit active for 256 µs starts hiccup, off for 10.5 x tSS `[TPS62933 9.3.12]`.

### 6.6 Dropout on a sagging 9 V cell

Without frequency foldback the minimum input is 5 / (1 - 500 kHz x 140 ns) = 5.38 V `[TPS62933 eq. 10]`.
Below that the frequency folds back and the duty cycle can reach 7 / 7.14 = 98 %.

Minimum VSYS to hold 5.0 V, my arithmetic from datasheet resistances (high side 76 mΩ typical at 25 °C, no
maximum given; inductor 68 mΩ maximum):

VSYS_min = (VOUT + I x DCR) / 0.98 + I x RHS

| Burst current | VSYS_min for 5.0 V | Cell terminal voltage needed (adds 20 mΩ shunt and D2 at 0.55 V typ, 0.65 V at -40 °C) |
|---|---|---|
| 1.3 A | (5 + 0.088) / 0.98 + 0.099 = 5.29 V | about 5.9 to 6.0 V |
| 1.5 A | (5 + 0.102) / 0.98 + 0.114 = 5.32 V | about 5.9 to 6.0 V |
| 2.0 A | (5 + 0.136) / 0.98 + 0.152 = 5.39 V | about 6.0 to 6.1 V |

The datasheet's own dropout graph for 5 V out shows the same order `[TPS62933 Fig. 9-9]`. Below these inputs
the output follows the input down. A 9603N works to 4.5 V, which buys about another 0.5 V.

Current drawn from the cell during a 1.5 A burst at VSYS = 5.5 V: 7.5 W / 0.9 / 5.5 V = 1.5 A. So the
question for the backup is whether a 9 V lithium cell holds about 6 V at about 1.5 A for 8.3 ms, cold.
That is requirements open item 3 and bench test 6.

Chatter: the internal lockout has only 300 mV of hysteresis (3.6 V rising, 3.3 V falling). If the cell
collapses below 3.3 V under load the regulator stops, the cell recovers, and it restarts through a 14.5 ms
soft start, repeatedly. The modem will already have browned out at 4.5 V. EN is driven by the MCU, so the
programmable lockout on EN is not available. Firmware must cap the number of transmit attempts on backup.

### 6.7 Parts list

| Ref | Value | Package | LCSC | Notes |
|---|---|---|---|---|
| U2 | TPS62933FDRLR | SOT-583 (DRL-8) | C5219272 | |
| L2 | 10 µH, FXL0630-100-M | 7.0 x 6.6 mm | C167223 | |
| C7, C8 | 10 µF, 50 V, X5R | 1206 | C13585 (Basic) | Input |
| C9 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Input, directly at pins 3 and 4 `[TPS62933 10.3]` |
| C10 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Bootstrap; 16 V or more required `[TPS62933 10.2.2.5]` |
| R5 | 0 Ω | 0603 | C21189 (Basic) | In series with C10; up to 10 Ω allowed to slow the edge |
| C11 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Soft start, 14.5 ms |
| C12, C13 | 22 µF, 25 V, X5R | 1206 | C12891 (Basic) | Output |
| R6 | 51 kΩ, 1 % | 0603 | C23196 (Basic) | Feedback top, in series with R7 |
| R7 | 1.5 kΩ, 1 % | 0603 | C22843 (Basic) | |
| R8 | 10 kΩ, 1 % | 0603 | C25804 (Basic) | Feedback bottom |
| C14 | 10 pF, C0G, DNP | 0603 | C1634 (Basic) | Feed-forward footprint across R6+R7 |
| R9 | 10 kΩ, 1 % | 0603 | C25804 (Basic) | EN pull-down |
| FB1 | BLM31PG330SN1L | 1206 | C74090 | Or 0 Ω |
| C15 | 470 µF, 10 V polymer | 6.3 x 7.7 mm | C46550459 | At the modem connector |
| C16 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | At the modem connector |
| R13 | 1 kΩ, 1 % | 0603 | C21190 (Basic) | Bleed across +5V |

### 6.8 Pin connections (DRL package, datasheet pin numbers)

| Pin | Name | Net |
|---|---|---|
| 1 | RT | No connection (floating selects 500 kHz; must see more than 280 kΩ) `[TPS62933 Table 9-1]` |
| 2 | EN | EN_5V (R9 to GND; GPIO) |
| 3 | VIN | VSYS |
| 4 | GND | GND |
| 5 | SW | SW_5V (L2 pin 1; R5/C10) |
| 6 | BST | BST_5V (C10 to R5 to SW_5V) |
| 7 | SS | SS_5V (C11 to GND) |
| 8 | FB | FB_5V (R7 and R8 junction) |

L2: SW_5V to +5V_BUCK. R6 from +5V_BUCK to R7; R7 to FB_5V; R8 from FB_5V to GND. FB1 from +5V_BUCK to +5V.

## 7. +12V switched for the controller port: TPS62933DRLR

Same circuit and footprint as U2, plain (pulse-frequency) version, because the port load is unknown and may
be tens of milliamps for long periods, where forced-continuous operation wastes a few milliamps of input
current (my estimate; no no-load figure read).

### 7.1 Feedback divider

Table 10-2 gives 140 kΩ / 10 kΩ for 12 V. RTOP = 120 kΩ + 20 kΩ = 140 kΩ, RBOT = 10 kΩ:
VOUT = 0.8 x (1 + 14) = **12.00 V**. Worst case about 11.6 to 12.4 V on the same basis as section 6.3.
RTOP is above 100 kΩ, where the datasheet suggests a feed-forward capacitor `[TPS62933 10.2.2.10]`; 10 pF is
fitted.

### 7.2 Inductor

Table 10-2 gives 12 µH typical. With 10 µH at 18 V in: ripple = 12 x (18 - 12) / (18 x 10 µH x 500 kHz) =
0.80 A (27 % of 3 A); worst case 1.1 A. Peak at 1 A load: 1.4 A nominal, 1.56 A worst case, against 4.9 A
saturation. Same FXL0630-100-M.

As main falls towards 12 V the ripple shrinks (0.18 A at 13 V in), below the datasheet's rule of thumb of at
least 10 % of rated current "to avoid subharmonic oscillation" `[TPS62933 10.2.2.7]`. Bench test 5 covers
it. Below about 12.4 V in, the output follows the input at 98 % duty, less resistive drops.

### 7.3 Capacitors

Input 2 x 10 µF 50 V plus 100 nF. Output 3 x 22 µF 25 V, about 26 µF in place at 12 V against 15 µF typical
and 10 µF minimum in Table 10-2. Soft start 100 nF, 14.5 ms, to limit in-rush into an unknown cable load.

### 7.4 Parts list

| Ref | Value | Package | LCSC | Notes |
|---|---|---|---|---|
| U3 | TPS62933DRLR | SOT-583 (DRL-8) | C3200405 | |
| L3 | 10 µH, FXL0630-100-M | 7.0 x 6.6 mm | C167223 | |
| C17, C18 | 10 µF, 50 V, X5R | 1206 | C13585 (Basic) | Input |
| C19 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Input, at pins 3 and 4 |
| C20 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Bootstrap |
| R10 | 0 Ω | 0603 | C21189 (Basic) | In series with C20 |
| C21 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) | Soft start |
| C22, C23, C24 | 22 µF, 25 V, X5R | 1206 | C12891 (Basic) | Output |
| R11 | 120 kΩ, 1 % | 0603 | C25808 (Basic) | Feedback top, in series with R12 |
| R12 | 20 kΩ, 1 % | 0603 | C4184 (Basic) | |
| R14 | 10 kΩ, 1 % | 0603 | C25804 (Basic) | Feedback bottom |
| C25 | 10 pF, 50 V, C0G | 0603 | C1634 (Basic) | Feed-forward across R11+R12 |
| R15 | 10 kΩ, 1 % | 0603 | C25804 (Basic) | EN pull-down |

### 7.5 Pin connections

| Pin | Name | Net |
|---|---|---|
| 1 | RT | No connection |
| 2 | EN | EN_12V (R15 to GND; GPIO) |
| 3 | VIN | VSYS |
| 4 | GND | GND |
| 5 | SW | SW_12V |
| 6 | BST | BST_12V (C20 to R10 to SW_12V) |
| 7 | SS | SS_12V (C21 to GND) |
| 8 | FB | FB_12V |

L3: SW_12V to +12V. R11 from +12V to R12; R12 to FB_12V; R14 from FB_12V to GND; C25 from +12V to FB_12V.

### 7.6 Layout notes for U2 and U3, and things that can bite

- Hot loop: the 100 nF and the first 10 µF sit directly across pins 3 and 4 on the same layer as the IC,
  with the shortest possible return. This loop carries the switched current and sets the radiated noise.
- SW copper small. Bootstrap parts tight to pins 5 and 6.
- FB trace short, routed away from SW and the inductor, divider placed at pin 8. Sense the output at the
  output capacitors (before FB1 on the 5 V rail).
- Unbroken ground under the stage; inductors and SW nodes as far as the board allows from the GNSS and
  Iridium antenna feeds and the LoRa front end. Molded inductors are used for their closed field.
- EN floats high (0.7 µA pull-up, 1.4 µA more once above threshold) `[TPS62933 EC]`. Never leave R9 or R15
  off the board.
- RT is read once at enable `[TPS62933 9.3.5]`. Keep the pad clean and unconnected.
- "Do not allow the output voltage to exceed the input voltage" by more than 0.3 V `[TPS62933 10.3, 11]`.
  If every source is unplugged while +5V is charged, C15 discharges back through the high-side body diode
  into VSYS. The energy is small (6 mJ). The datasheet suggests a Schottky from output to input if this is a
  concern; not fitted.
- The datasheet warns that input lead inductance with ceramic input capacitors rings, and that a dip near
  minimum input can reset the converter `[TPS62933 11]`. See D5 and bench test 8.
- Thermal: U3 at 1 A continuous dissipates roughly 0.2 W (my estimate). On the EVM the junction-to-ambient
  figure is 60.2 °C/W `[TPS62933 8.4]`, so about 12 °C rise.

## 8. Main voltage measurement, main-present sense, INA226

### 8.1 Switched divider or very high resistance?

Options:

- **Always-connected high-value divider** (for example 22 MΩ + 4.7 MΩ, 0.7 µA at 18 V). Problems: an ESP32
  digital input needs 0.75 x VDD = 2.48 V for a high and at most VDD + 0.3 V `[ESP32-S3 Table 5-4]`, and no
  fixed ratio gives a valid high at 9 V without exceeding the limit at 18 V; megohm impedance against 50 nA
  pin leakage gives a 0.2 V error; and when main is unplugged, D1's reverse leakage from the backup-fed
  rail flows into the divider and holds the node up (3 µA at 85 °C into 27 MΩ would read as a full battery).
- **Chosen: a switched tap.** A P-FET connects the main battery to a low-impedance measuring node only
  while the MCU asks. It is needed anyway: the INA226 VBUS pin is 830 kΩ `[INA226 EC]`, which is 22 µA at
  18 V, and the datasheet does not say that this resistance is disconnected in power-down mode
  (UNVERIFIED). Sharing one switch gives zero divider current in sleep, an accurate INA226 reading of the
  main battery, and a 1.6 mA bleed during measurement that swamps any diode leakage.

"Main present" is therefore an analog reading compared with a threshold in firmware (suggest: below 5 V is
absent), not a logic level. It is only valid while MEAS_EN is high. The board cannot wake from deep sleep
on loss of main; it finds out at its next timed wake, running from the backup in the meantime.

### 8.2 Circuit

```
MAIN_IN+ ---+------------ Q1 source          Q1 = AO3401A (P-channel)
            |
           R16 470k
            |
MEAS_GATE --+------------ Q1 gate
            |
           R17 470k
            |
MEAS_DRV ---+------------ Q2 drain           Q2 = 2N7002 (N-channel), source to GND
MEAS_EN (GPIO) ---------- Q2 gate, R18 100k to GND

Q1 drain = VMAIN_SW ---- R19 4.7k ---- INA226 pin 8 (VBUS)
VMAIN_SW ---- R20 10k ---- MAIN_DIV ---- R21 1.5k ---- GND
MAIN_DIV ---- R22 100k ---- MAIN_SENSE (ADC GPIO), C26 100 nF to GND
```

Checks:

- Q1 gate drive: VGS = -VMAIN / 2. At 18 V, -9 V (limit ± 12 V). At 9 V, -4.5 V. Threshold is -0.5 to
  -1.3 V `[AO3401A EC, AMR]`. The switch still works at a 5 V main.
- Q1 off leakage: 1 µA maximum at -30 V and 25 °C, 5 µA at 55 °C; no typical given `[AO3401A EC]`. It flows
  into 11.5 kΩ, so it cannot lift the node.
- Q2 off leakage: 80 nA maximum at 60 V `[2N7002 EC]`. Across R16 that is 38 mV, far below Q1's threshold.
- Q2 gate threshold is 1 to 2.5 V at 250 µA `[2N7002 EC]`; it only has to pass 19 µA. ESP32 output high is
  at least 2.64 V. Threshold rises in the cold (no figure in the datasheet: UNVERIFIED); bench test 4 at
  -40 °C.
- Divider: 1.5 / 11.5 = 0.1304. 18 V reads 2.35 V, 9 V reads 1.17 V, 20 V reads 2.61 V. The ADC's widest
  range is 0 to 2900 mV with ± 50 mV error after calibration `[ESP32-S3 Table 5-5]`, so about ± 0.4 V
  referred to the battery. Good enough for presence; use the INA226 for the number.
- INA226 path: 4.7 kΩ in series with 830 kΩ reads low by 4.7 / 834.7 = 0.56 %. Correct in firmware. The
  830 kΩ figure is typical with no tolerance stated, so calibrate once against a meter.
- Settling: R22 and C26 give 10 ms. Wait 50 ms after raising MEAS_EN.
- Reverse polarity on main: Q1's body diode conducts and VMAIN_SW goes to about -17 V. R19 limits the
  INA226 pin to 3.7 mA (limit 5 mA into any pin `[INA226 AMR]`). R22 limits the ESP32 pin to under 20 µA.
  The ESP32 datasheet gives no injection-current rating: UNVERIFIED, bench test 9.
- Main absent: with PMEG6030ELP as D1, leakage into 11.5 kΩ reads as microvolts. Even an SS34 at its
  typical 75 °C leakage would read under 1 V.

### 8.3 INA226 connections

Figures: supply 2.7 to 5.5 V, 330 µA typ / 420 max active, 0.5 µA typ / 2 max in power-down; shunt range
± 81.92 mV, 2.5 µV per bit; bus range 0 to 36 V, 1.25 mV per bit; input leakage in power-down 0.1 µA typ /
0.5 max for both inputs together `[INA226 EC]`. With 20 mΩ the full scale is 4.1 A and one bit is 125 µA.

- **Address:** A1 and A0 both to GND gives 1000000b, 0x40 `[INA226 Table 6-2]`. Other addresses on the bus
  should be checked against this by whoever owns the I2C map; I did not verify the sensors' addresses.
- **Alert:** open drain. R23 100 kΩ to +3.3V, to a GPIO. It draws nothing unless asserted. It can be left
  unconnected if unused `[INA226 6.3.1.2]`. Suggested use: conversion-ready, so firmware can sleep through
  an averaged conversion.
- **Supply:** always-on +3.3V, and put the device in power-down mode. Options were this or the switched
  3.3 V rail. The device tolerates 0 to 36 V on its inputs with no supply `[INA226 8.3]`, but SCL is limited
  to VS + 0.3 V `[INA226 AMR]`, so an unpowered INA226 on a live I2C bus breaks a limit. It powers up in
  continuous-conversion mode `[INA226 register 00h]`, so firmware must write power-down at every boot and
  before every sleep.
- **VBUS pin:** from VMAIN_SW through R19. With Q1 off the pin sees no voltage and draws nothing.
- **Shunt inputs:** Kelvin traces from the shunt pads. 10 Ω in series with each input and 100 nF across the
  pins: the datasheet recommends 10 Ω where a hard dV/dt can hit the inputs and there are no large
  electrolytics, which describes plugging in a battery `[INA226 6.4.2]`.

| Pin | Name | Net |
|---|---|---|
| 1 | A1 | GND |
| 2 | A0 | GND |
| 3 | Alert | INA_ALERT (R23 100 kΩ to +3.3V) |
| 4 | SDA | I2C_SDA |
| 5 | SCL | I2C_SCL |
| 6 | VS | +3.3V (C27 100 nF to GND) |
| 7 | GND | GND |
| 8 | VBUS | INA_VBUS (R19 to VMAIN_SW) |
| 9 | IN- | INA_INN (R25 10 Ω to VSYS, at the shunt pad) |
| 10 | IN+ | INA_INP (R24 10 Ω to VIN_OR, at the shunt pad) |

### 8.4 Parts list

| Ref | Value | Package | LCSC |
|---|---|---|---|
| U4 | INA226AIDGSR | VSSOP-10 | C49851 |
| Q1 | AO3401A | SOT-23 | C15127 (Basic) |
| Q2 | 2N7002 | SOT-23 | C8545 (Basic) |
| R16, R17 | 470 kΩ, 1 % | 0603 | C23178 (Basic) |
| R18, R22, R23 | 100 kΩ, 1 % | 0603 | C25803 (Basic) |
| R19 | 4.7 kΩ, 1 % | 0603 | C23162 (Basic) |
| R20 | 10 kΩ, 1 % | 0603 | C25804 (Basic) |
| R21 | 1.5 kΩ, 1 % | 0603 | C22843 (Basic) |
| R24, R25 | 10 Ω, 1 % | 0603 | C22859 (Basic) |
| C26, C27, C28 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) |

C28 sits across INA_INP and INA_INN at the device.

## 9. USB bench power

### 9.1 Why V5.1 back-fed

The AP2112 turns on a 60 Ω output discharge resistor when its enable is low, and its enable has a 3 MΩ
pull-down `[AP2112 EC]`. With its output wired to +3.3V and no VBUS, the regulator sits on the live rail
unpowered. The datasheet says nothing about reverse current.

### 9.2 Options

1. **VBUS through a diode into VIN_OR, no LDO.** Fails: VBUS is nominally 4.4 to 5.5 V at the device
   (USB limits from memory: UNVERIFIED). Less a Schottky that is 3.9 to 5.1 V, against 4.75 V minimum and a
   rising lockout of up to 4.7 V on the TPS62177.
2. **LDO followed by an ideal-diode IC (LM66100, C2869734).** Rejected: with its enable tied to the output
   it only blocks once reverse current reaches 0.5 A typical `[LM66100 EC]`. The reverse load here is
   microamps, so it would stay on and keep back-feeding.
3. **Chosen: LDO followed by a TPS22917 whose ON pin is driven from VBUS itself.** The switch is simply off
   whenever no cable is present. TPS22917 has "always-on true reverse current blocking" with 1 µA maximum
   reverse leakage at its input and is already on the BOM `[TPS22917 features, EC]`.
4. **A small boost from VBUS to about 6.5 V into VIN_OR.** Then +3.3V has a single source and the bucks
   behave exactly as on battery. Cleaner electrically, but I have not opened a boost converter datasheet.
   Kept as open question 6.

### 9.3 Circuit

```
VBUS --+-- D3 (PMEG6030ELP) ----------------------------------> VIN_OR
       +-- D4 (B5819W) -- LDO_IN -- U5 AP2112K-3.3 -- +3V3_USB -- U6 TPS22917 -- +3.3V
       +-- R26 33k -- USB_PRESENT -- R27 56k -- GND
                         |
                         +-- U6 ON, and an ESP32 GPIO
```

Why each part is there:

- **D4** stops the node that drives ON from being held up by the regulator. Without it, +3.3V could feed
  back through the switch (while still on) and the LDO into VBUS, and ON would never fall.
- **U6** is the reverse block. Its QOD pin must be left open, otherwise it discharges +3.3V through 150 Ω
  whenever USB is absent `[TPS22917 Table 9-2]`.
- **D3** keeps VIN_OR within a diode drop of VBUS when no battery is fitted. Without it the TPS62177's
  output would be driven to 3.3 V with its input at 0 V, which puts SW above VIN; the limit is VIN + 0.3 V
  `[TPS62177 AMR]`. The TPS62933 datasheet gives the same warning about its own output `[TPS62933 11]`.
- **R26, R27** make a logic level that suits both the switch and the MCU.

### 9.4 Numbers

- LDO headroom: VBUS 4.4 V less D4 at 0.6 V maximum at 1 A `[B5819W EC]` = 3.8 V. AP2112 dropout at 600 mA
  is 250 mV typ / 400 max `[AP2112 EC]`, so it needs 3.7 V. 100 mV of margin at the worst corner, 0.7 V at a
  normal 5.0 V port.
- LDO limits: 6.5 V absolute maximum, 6.0 V operating, 600 mA, ± 1.5 % `[AP2112 AMR, EC]`.
- Switch drop: 110 mΩ maximum at 25 °C, 140 mΩ over temperature at 3.6 V `[TPS22917 EC]`. At 0.4 A, 56 mV.
  +3.3V on USB is about 3.2 V, above the ESP32's 3.0 V minimum.
- ON pin: divider ratio 56 / 89 = 0.63. At VBUS 4.4 to 5.5 V, USB_PRESENT is 2.77 to 3.46 V. The switch
  needs 1.0 V for on and at most 5.5 V `[TPS22917 7.3]`. The ESP32 needs 2.48 V for a high and at most 3.6 V.
- ON with no cable: D3's leakage from an 18 V rail is 1 µA maximum, giving 0.09 V on VBUS and 0.06 V on ON,
  below the 0.35 V off threshold.
- VIN_OR on USB alone: VBUS less D3 (0.44 V typical at 0.1 A) = about 3.95 to 5.05 V. Always above 3.0 V,
  so the TPS62177's switch node stays inside its rating.
- **What the TPS62177 does on USB alone:** two outcomes, both acceptable. If VIN_OR passes the rising
  lockout (needs VBUS of about 5.0 to 5.2 V) it starts and shares the load. If not, it sits in lockout with
  its 175 Ω output discharge connected `[TPS62177 8.3.2]`, drawing 3.3 V / 175 Ω = 19 mA from the LDO. That
  is 62 mW in the regulator's discharge switch, continuous. The datasheet does not rate that switch for
  continuous use: UNVERIFIED, bench test 7.
- LDO heat: (4.5 - 3.3) V x 0.25 A average = 0.3 W, times 184 °C/W `[AP2112 AMR]` = 55 °C rise. Acceptable
  on a bench. Sustained Wi-Fi at 0.4 A would be 88 °C rise; the part has thermal shutdown.
- With USB and a battery both present, whichever 3.3 V source is higher supplies. Neither sinks current.
- **Firmware rule:** do not enable +5V or +12V unless MAIN_SENSE shows a main battery (or backup mode has
  been decided). On USB alone they would run from a 4.5 V input in dropout and pull modem bursts through D3.

### 9.5 Parts list and pins

| Ref | Value | Package | LCSC |
|---|---|---|---|
| D4 | B5819W SL, 40 V, 1 A | SOD-123 | C8598 (Basic) |
| U5 | AP2112K-3.3TRG1 | SOT-25 | C51118 (Diodes Inc, 27,302) |
| U6 | TPS22917DBVR | SOT-23-6 | C2681320 |
| C29, C30 | 1 µF, 50 V, X5R | 0603 | C15849 (Basic) |
| C31 | 100 nF, 50 V, X7R | 0603 | C14663 (Basic) |
| R26 | 33 kΩ, 1 % | 0603 | C4216 (Basic) |
| R27 | 56 kΩ, 1 % | 0603 | C23206 (Basic) |

Order the Diodes Incorporated AP2112K (C51118). Other makers sell the same part number with different
specifications.

U5 AP2112K (SOT-25) `[AP2112 pin table]`:

| Pin | Name | Net |
|---|---|---|
| 1 | VIN | LDO_IN (C29 to GND) |
| 2 | GND | GND |
| 3 | EN | LDO_IN |
| 4 | NC | No connection |
| 5 | VOUT | +3V3_USB (C30 to GND) |

U6 TPS22917DBVR `[TPS22917 Table 6-1]`:

| Pin | Name | Net |
|---|---|---|
| 1 | VIN | +3V3_USB |
| 2 | GND | GND |
| 3 | ON | USB_PRESENT (must not float; R27 pulls it down) |
| 4 | CT | No connection (fastest turn-on, 100 µs class) |
| 5 | QOD | **No connection** |
| 6 | VOUT | +3.3V (C31 to GND) |

D4: anode VBUS, cathode LDO_IN. D3: anode VBUS, cathode VIN_OR.

Not verified: the current into U6's VOUT pin when its input is at 0 V and it is disabled. The datasheet
specifies the reverse leakage at VIN (1 µA maximum) but not this. Bench test 1.

## 10. Enables and defaults

| Signal | Pin it drives | Threshold | Pin maximum | ESP32 3.3 V levels | Default with GPIO floating |
|---|---|---|---|---|---|
| EN_5V | U2 EN | Rising 1.21 V typ, 1.28 max; falling 1.17 typ, 1.1 min | 6 V abs, 5.5 V operating | High at least 2.64 V; low at most 0.33 V | **Off**, by R9 10 kΩ to GND |
| EN_12V | U3 EN | Same | Same | Same | **Off**, by R15 10 kΩ to GND |
| REG_SLEEP | U1 SLEEP | High 0.9 V, low 0.3 V | 7 V | Same | **Normal mode**, by R4 470 kΩ to +3.3V |
| MEAS_EN | Q2 gate | 1 to 2.5 V | ± 20 V | Same | **Off**, by R18 100 kΩ to GND |
| USB_PRESENT | U6 ON | High 1.0 V, low 0.35 V | 6 V abs, 5.5 V operating | Not driven by the MCU | **Off**, by R27 |
| (none) | U1 EN | High 0.9 V | VIN + 0.3 V | Tied to VSYS | Always on |

Sources: `[TPS62933 EC, AMR, 8.3]`, `[TPS62177 EC, AMR]`, `[2N7002 EC, AMR]`, `[TPS22917 7.1, 7.3]`,
`[ESP32-S3 Table 5-4]`.

Pull-down value for EN_5V and EN_12V. The EN pin sources 0.7 µA below threshold and 2.1 µA above it.

- With 10 kΩ and the GPIO floating: 0.7 µA x 10 kΩ = 7 mV. Off.
- If the ESP32's 45 kΩ internal pull-up is on by mistake: 3.3 x 10 / 55 = 0.60 V, still below the 1.1 V
  minimum turn-off threshold. Off. That is why 10 kΩ is used and not 100 kΩ (which would give 2.3 V, on).
- Cost: 0.33 mA while the rail is enabled. Nothing in sleep.

Pin choice. GPIO4 to GPIO8 have no pull-up and no input enable at reset and are RTC pins. Their only
power-up glitch is a 60 µs low, harmless on an active-high enable. GPIO18, 19 and 20 have high-level
glitches at power-up and must not drive EN_5V or EN_12V. Strapping pins 0, 3, 45, 46 are also excluded
`[ESP32-S3 Tables 2-1, 2-2]`. Suggested, to be confirmed against the full pin map: EN_5V GPIO4, EN_12V
GPIO5, REG_SLEEP GPIO6, MEAS_EN GPIO7, MAIN_SENSE GPIO8 (ADC1).

## 11. Datasheet behaviours to keep in mind

| Item | Behaviour | Where handled |
|---|---|---|
| TPS62933 EN floats high | Regulator runs if the pull-down is missing | R9, R15 |
| TPS62177 sleep mode at boot | 15 mA guaranteed; dips to 2.87 to 3.07 V under more | R4 default high, JP1, bench test 2 |
| TPS62177 discharge resistor on USB | 19 mA through 175 Ω while in lockout | Section 9.4, bench test 7 |
| TPS62933 lockout hysteresis 300 mV | Restart cycling on a collapsing cell | Firmware attempt limit |
| TPS62933 light-load mode (U3) | Variable-frequency bursts, 0.75 A minimum peak current `[EC]` | Acceptable on +12V; F version on +5V |
| TPS62933F (U2) | Inductor current reverses at light load; reverse limit 1.2 to 3.6 A `[EC]` | Fixed frequency is the point |
| Large output capacitance | Start-up and loop stability need checking | 14.5 ms soft start, bench test 5 |
| No minimum load | None of the three regulators needs one | |
| INA226 starts in continuous mode | 330 µA until firmware powers it down | Firmware |
| AP2112 discharge resistor | 60 Ω on its output when disabled | Isolated by U6 |
| TPS22917 QOD | Discharges +3.3V if connected | Left open |
| 9603 off time | 2 s at 0 V before re-powering | R13, firmware delay |

## 12. Sleep-current budget

Conditions: main at 18 V, backup fitted, no USB, +5V and +12V disabled, TPS62177 in sleep mode, MEAS_EN low,
INA226 in power-down, 25 °C. Currents are at the battery.

Reflection of 3.3 V load to the battery in sleep mode, from the efficiency graph `[TPS62177 Fig. 16]`: 22 %
at 10 µA and 58 % at 100 µA with 18 V in. That gives input currents of 8.3 µA and 31.6 µA, a slope of
**0.26 µA at the battery per µA of 3.3 V load**, with an intercept of 5.7 µA that agrees with the 4.8 µA
quiescent figure. At 9 V in the same graph gives a slope of about 0.45.

| Line | Typical µA | Maximum µA | Source and note |
|---|---|---|---|
| U1 TPS62177 quiescent, sleep mode | 4.8 | 10 | `[TPS62177 EC]`. 3.8 µA at -40 °C `[Fig. 2]` |
| U1 EN pin tied to VSYS | 0.005 | 0.3 | `[TPS62177 EC]` |
| R4 SLEEP pull-up: 7.0 µA at 3.3 V | 1.8 | 1.8 | Arithmetic x 0.26 |
| U4 INA226 supply in power-down: 0.5 µA (2 max) at 3.3 V | 0.13 | 0.5 | `[INA226 EC]` x 0.26 |
| U4 INA226 shunt inputs in power-down | 0.1 | 0.5 | `[INA226 EC]`, straight from the battery |
| U4 INA226 VBUS pin | 0 | 0 | Disconnected by Q1 |
| U6 TPS22917 reverse leakage at 3.3 V | not given | 0.26 | 1 µA max `[TPS22917 EC]` x 0.26 |
| U2 TPS62933F shutdown | 2 | not given | `[TPS62933 EC]`, EN at 0 V |
| U3 TPS62933 shutdown | 2 | not given | `[TPS62933 EC]` |
| D2 reverse leakage into the backup cell, about 9 V | 0.02 | 1 | `[PMEG6030ELP Table 7]`; the maximum is the 60 V figure |
| D3 reverse leakage into the VBUS net, 18 V | about 0.03 | 1 | Same |
| D5 SMAJ20A at 18 V | not given | 1 | `[SMAJ table]`; the maximum is at 20 V |
| Q1 off | not given | 1 | `[AO3401A EC]`; the maximum is at 30 V |
| Q2 off | not given | 0.08 | `[2N7002 EC]`; the maximum is at 60 V |
| Dividers R20/R21, R26/R27, feedback dividers | 0 | 0 | All behind an open switch or a disabled regulator |
| EN pull-downs R9, R15 | 0 | 0 | See note 1 |
| R3 PG pull-up | 0 | 0 | PG is open while the output is good |
| D1 | 0 | 0 | Forward-biased; its leakage only matters with main absent |
| Ceramic capacitor leakage, six 10 µF on VIN_OR and VSYS at 18 V | UNVERIFIED | UNVERIFIED | See note 2 |
| **Total, power section** | **about 11** | **about 22** | |

Notes:

1. The TPS62933 EN pin sources 0.7 µA into its pull-down. I have assumed this is inside the 2 µA shutdown
   figure, which is measured with EN at 0 V. If it is extra, add 1.4 µA. UNVERIFIED.
2. I did not open the capacitor maker's insulation-resistance specification. Class II ceramics of this size
   are usually specified by a resistance-capacitance product, which can amount to a few tenths of a
   microamp each on paper. Treat as up to about 1 µA until measured.
3. The "maximum" total adds the datasheet maxima that exist and uses typical where none is given. It is not
   a guaranteed worst case.

The rest of the board adds 0.26 µA at the pack per µA of 3.3 V sleep load. The ESP32-S3 itself is 7 µA in
deep sleep with RTC memory on `[ESP32-S3 Table 5-10]`, so about 1.8 µA at the pack, for a board total of
about 13 µA before sensors, watchdog and GNSS backup.

Variations:

| Case | Power section total, typical |
|---|---|
| As above, 18 V, 25 °C | about 11 µA |
| Sleep mode not used (JP1 closed) | about 27 µA (22 µA quiescent, no R4 current) |
| Main at 9 V | about 12 µA (3.3 V loads reflect at 0.45 instead of 0.26) |
| -40 °C | lower: 3.8 µA quiescent, diode and FET leakage negligible |
| SS34 in place of D2 | adds about 1.5 µA typical at 25 °C, about 80 µA at 75 °C, 500 µA guaranteed |

## 13. Net list summary

| Net | Connections |
|---|---|
| MAIN_IN+ | Main battery connector +; D1 anode; Q1 source (pin 2); R16 |
| BKUP_IN+ | Backup battery connector +; D2 anode |
| VBUS | USB-C VBUS; D3 anode; D4 anode; R26 |
| VIN_OR | D1, D2, D3 cathodes; D5 cathode; C1; R1 pin 1; R24; (R2/C2 damper footprint) |
| VSYS | R1 pin 2; R25; U1 pins 2, 3; C3, C6; U2 pin 3; C7, C8, C9; U3 pin 3; C17, C18, C19 |
| +3.3V | L1 pin 2; U1 pin 10; C4, C5; R3; R4; JP1; U4 pin 6; C27; R23; U6 pin 6; C31; rest of board |
| SW_3V3 | U1 pin 9; L1 pin 1 |
| PG_3V3 | U1 pin 7; R3; test point |
| REG_SLEEP | U1 pin 8; R4; JP1; ESP32 GPIO |
| EN_5V | U2 pin 2; R9; ESP32 GPIO |
| SW_5V | U2 pin 5; L2 pin 1; R5 |
| BST_5V | U2 pin 6; C10 (C10 other side to R5) |
| SS_5V | U2 pin 7; C11 |
| FB_5V | U2 pin 8; R7; R8; C14 |
| +5V_BUCK | L2 pin 2; C12, C13; R6; C14; FB1 pin 1 |
| +5V | FB1 pin 2; C15; C16; R13; Iridium 9603 supply pins |
| EN_12V | U3 pin 2; R15; ESP32 GPIO |
| SW_12V | U3 pin 5; L3 pin 1; R10 |
| BST_12V | U3 pin 6; C20 (C20 other side to R10) |
| SS_12V | U3 pin 7; C21 |
| FB_12V | U3 pin 8; R12; R14; C25 |
| +12V | L3 pin 2; C22, C23, C24; R11; C25; controller port |
| MEAS_EN | Q2 gate (pin 1); R18; ESP32 GPIO |
| MEAS_DRV | Q2 drain (pin 3); R17 |
| MEAS_GATE | Q1 gate (pin 1); R16; R17 |
| VMAIN_SW | Q1 drain (pin 3); R19; R20 |
| MAIN_DIV | R20; R21; R22 |
| MAIN_SENSE | R22; C26; ESP32 ADC1 GPIO |
| INA_VBUS | U4 pin 8; R19 |
| INA_INP | U4 pin 10; R24; C28 |
| INA_INN | U4 pin 9; R25; C28 |
| INA_ALERT | U4 pin 3; R23; ESP32 GPIO |
| I2C_SDA, I2C_SCL | U4 pins 4, 5; board I2C bus |
| LDO_IN | D4 cathode; U5 pins 1, 3; C29 |
| +3V3_USB | U5 pin 5; C30; U6 pin 1 |
| USB_PRESENT | R26; R27; U6 pin 3; ESP32 GPIO |
| GND | U1 pins 1, 4, 5, 6 and pad; U2 pin 4; U3 pin 4; U4 pins 1, 2, 7; U5 pin 2; U6 pin 2; Q2 source (pin 2); D5 anode; all capacitor and pull-down returns |
| No connection | U2 pin 1; U3 pin 1; U5 pin 4; U6 pins 4, 5 |

SOT-23 pin numbers for Q1 and Q2 (1 gate, 2 source, 3 drain) follow the usual footprint and should be
checked against the package drawings; the AO3401A datasheet shows the pins by name only. The existing
+3.3V SW load switch is unchanged and not listed.

## 14. Open questions for the owner

1. **Backup starts supplying before main is dead.** With a diode-OR, a 9 V lithium backup takes over the
   whole load as soon as main sags below it, and main's stated end of life is 9 V. Is that acceptable, or
   should the backup be gated (two back-to-back P-FETs enabled only when main is measured absent), or be a
   lower-voltage cell?
2. **Which 9 V lithium cell?** I need its datasheet for open-circuit voltage, pulse current capability at
   -40 °C, and the maker's limit on reverse (charging) current. The design leaks about 20 nA typical into
   it at 25 °C.
3. **Iridium 9603 or 9603N?** ± 0.2 V or ± 0.5 V at the connector decides whether the feedback resistors
   need to be 0.1 % and whether the bead stays.
4. **Hardware lockout of +12V on backup?** Firmware-only is designed in. A hardware version exists: a P-FET
   switched by EN_12V feeds a divider from VSYS to U3's EN, giving a lockout at about 10.8 V rising. It
   costs two transistors and four resistors, and it also disables the controller port whenever main is
   below about 10.5 V. What is the lowest voltage the controller board and Airmar accept?
5. **Should the MCU be able to measure VSYS (and so the backup under load)?** A second P-FET tap on VSYS,
   sharing Q2, with its own divider to another ADC pin: one transistor, four resistors, one capacitor.
6. **USB supply: accept the LDO arrangement, or evaluate a small boost into VIN_OR?** The boost removes the
   second 3.3 V source and the 19 mA discharge-resistor load, at the cost of an unread datasheet and an
   inductor.
7. **Is a fuse or resettable fuse wanted in the battery leads?** None is designed in. The regulators limit
   their own outputs; nothing limits a short on VSYS.
8. **Total +3.3V load in the field.** Please confirm it stays under 0.5 A with LoRa transmitting.
9. **Is the 18 V maximum firm, including a fresh pack off load?** The TVS working voltage is 20 V and the
   TPS62177 limit is 30 V.
10. **Are the shunt (V5.1 part number) and the I2C address map as assumed?** 0x40 is used for the INA226.

## 15. Bench tests needed

1. **Sleep current** on a Joulescope at 18 V and 9 V, at room temperature and at -40 °C, with and without
   the backup fitted, sleep mode on and off. Compare line by line with section 12. Include the current into
   U6 with USB absent, and into the backup cell through D2 (warm as well as cold).
2. **TPS62177 sleep handshake.** Scope +3.3V, PG_3V3 and REG_SLEEP through deep-sleep entry and wake.
   Record the lowest rail voltage and how long the ESP32 runs before raising the pin. Repeat at -40 °C and
   at 9 V in. Also cold power-up with JP1 open and closed.
3. **Enable defaults.** With the ESP32 held in reset, in deep sleep, during boot and during flashing,
   confirm +5V and +12V stay at 0 V. Repeat with the internal pull-ups deliberately enabled.
4. **Main sense.** MEAS_EN at -40 °C (Q2 threshold). INA226 and ADC readings against a meter from 5 to 18 V.
   Readings with main unplugged and backup fitted, warm.
5. **Loop stability of U2 and U3** with 10 µH and the real output capacitors: load steps (0.05 to 1.5 A on
   +5V; 0.1 to 1 A on +12V) at 18, 12 and 9 V in, cold and warm, and a bode plot if an injector is
   available. Check U3 for subharmonic ripple between 12.5 and 14 V in. Start-up into the full bulk
   capacitance and the modem.
6. **Modem on the real supply.** Rail droop and ripple at the 9603 connector during transmit, on main and
   on backup, against section 6.2. On backup at -40 °C: cell terminal voltage during the burst, whether the
   rail holds, whether the regulator restarts. This decides whether a reservoir is needed and where.
7. **USB alone.** Flash and run Wi-Fi with no battery. Measure +3.3V, LDO temperature, VIN_OR, and whether
   U1 starts or sits in lockout; if in lockout, its temperature after 30 minutes. Unplug USB with a battery
   fitted and confirm U6 opens and nothing flows back to VBUS.
8. **Hot-plug.** Plug an 18 V pack (and a bench supply through 1 m of lead) into the board repeatedly and
   capture the VIN_OR peak. It must stay under 30 V. Fit the R2/C2 damper if not.
9. **Reverse polarity** on main and on backup, each with the other battery present: no damage, readings
   normal afterwards, current drawn from the reversed battery.
10. **Receiver noise.** GNSS C/N0 and Iridium signal bars with each regulator off and on, and with U1 in
    sleep mode against normal mode. LoRa receive sensitivity with +5V and +12V running.
11. **Capacitor derating.** Measure effective capacitance of C13585 at 18 V and C12891 at 12 V, or read the
    maker's curves, and compare with section 5.4.

## 16. Documents opened

| Tag | Document |
|---|---|
| TPS62177 | TI TPS62175, TPS62177 datasheet, SLVSB35C, revised July 2015 (ti.com) |
| TPS62933 | TI TPS6293x datasheet, SLUSEA4D, revised August 2022 (ti.com) |
| TPS54302 | TI TPS54302 datasheet, SLVSDG6C (ti.com) |
| INA226 | TI INA226 datasheet, SBOS547C (ti.com) |
| TPS22917 | TI TPS22917 datasheet, SLVSDW8B, revised December 2021 (ti.com) |
| LM66100 | TI LM66100 datasheet, SLVSEZ8A, revised June 2019 (ti.com) |
| AP2112 | Diodes Incorporated AP2112 datasheet, DS39724 Rev. 2-2 (diodes.com) |
| ESP32-S3 | Espressif ESP32-S3 Series Datasheet v2.2 (espressif.com) |
| WROOM | Espressif ESP32-S3-WROOM-1 / WROOM-1U Datasheet v1.8 (espressif.com) |
| PMEG6030ELP | Nexperia PMEG6030ELP product data sheet, 20 February 2023 (copy hosted by LCSC; nexperia.com refused the download) |
| RB058LAM-60 | ROHM RB058LAM-60 data sheet, Rev. 004, 2022 (rohm.com) |
| SS34 | MDD SS32 thru SS3200, Rev. 2024A5 (LCSC copy) |
| B5819W | Jiangsu Changjing B5817W to B5819W datasheet (LCSC copy) |
| SMAJ | Littelfuse SMAJ series datasheet, revised 11/20/15 (LCSC copy) |
| AO3401A | Alpha and Omega AO3401A datasheet, Rev. 3.1, December 2023 (LCSC copy) |
| 2N7002 | Jiangsu Changjing 2N7002 datasheet, Rev. J, September 2016 (LCSC copy) |
| FXL | cjiang FXL series molded inductor specification (LCSC copy) |
| 9603 | Iridium 9603 SBD Transceiver Developer's Guide, revision 2.1 draft 3 (copy hosted by SparkFun) |

Not opened, figures taken from the JLCPCB listing only: Milliohm LR2512D shunt, Murata BLM31PG330SN1L bead,
jieerrui MA10V470M6X8 polymer capacitor, Kyocera AVX TAJD227K010RNJ, Samsung CL31A106KBHNNNE and
CL31A226KAHNNNE capacitors, and the Semtech SX1262.
