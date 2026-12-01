# SIMB3 main board V6.0: requirements and block list (draft for approval)

Draft 2026-11-17, from Cameron's decisions in conversation. Nothing is designed yet. Part choices are from
[parts-candidates.md](parts-candidates.md) and still need a datasheet check each before they enter a schematic.

## What the board is

The buoy's main board, rebuilt around an ESP32-S3, mounted flat in the head (pocket outline in `../mech/`).
It keeps V5.1's functions, talks to the existing controller board below the ice unchanged, and adds a 9 V
backup supply, on-board air sensors and a LoRa radio.

## Decided

| Topic | Decision |
|---|---|
| MCU | ESP32-S3-WROOM-1, replacing the SAMD21. Firmware port is a separate job. |
| Wi-Fi | Bench and setup only, never in the field. |
| Main supply | Primary pack, 18 V maximum. |
| Backup supply | Lithium 9 V, diode-ORed with the main pack. Its only job is one Iridium message saying main power is gone. |
| Controller port | Keeps switched 12 V and the RS-485 pair on the 4-pin Molex, so the existing controller board and an Airmar both work. |
| Sensors wired in at the head | Maxbotix, blue LED, top temperature string, pyranometers (optional fit). |
| Sensors on the board | Air temperature, humidity and pressure, on a tongue reaching outside the pocket. No external air-temperature connector. |
| GNSS | u-blox MAX-M10S on I2C, backup power from the coin cell as on V5.1. |
| Energy totalling | Not needed in hardware. Current and voltage are sampled while awake. |
| Spare serial ports and I2C | Brought out to solder pads. |
| LoRa | Add a transceiver for remote nodes. |
| Sleep current | As low as practical. Switch off everything that draws current in sleep. |
| Assembly | JLCPCB, parts on one side where possible. |

## Blocks

| Block | Proposed part | Notes |
|---|---|---|
| MCU and USB | ESP32-S3-WROOM-1-N8, USB-C, USBLC6 | Native USB for console and flashing; no separate flash chip |
| 3.3 V, always on | TPS62177 | Replaces the module that drew about 1 mA in sleep |
| 5 V, switched | TPS54302 or TPS62933 | Iridium supply |
| 12 V, switched | TPS62933 | Controller port; off whenever the board runs on backup |
| Input | Two Schottky diodes (main, backup), main-present sense line to the MCU | Diodes also give reverse-polarity protection |
| Power monitor | INA226 with the existing 20 mOhm shunt | Its voltage-sense input gets a switch so it draws nothing in sleep |
| Iridium | 9603 on its socket, as V5.1 | |
| GNSS and antenna switch | MAX-M10S, PE4259, SMA, U.FL, coin cell | As V5.1 |
| LoRa | SX1262 module (Ebyte E22-900M22S or Ai-Thinker Ra-01SH), U.FL antenna | Power-gated; band to be chosen |
| Controller port | MAX3491 (receive), TVS, idle bias | As designed for V5.2 |
| Top string | SP3485 with separate receiver enable, one-wire option | As designed for V5.2 |
| Maxbotix | Level shifter as V5.1, or direct if the ESP32 input allows | To be checked |
| Pyranometers | ADS1115 | As V5.1 |
| Air sensors | SHT40 (temperature, humidity) and BMP581 (pressure) | On the tongue |
| Watchdog | External hardware watchdog | The V5.1 timer chip draws too much for the new sleep target; a nanopower watchdog part needs choosing |
| Switched 3.3 V rail | TPS22917 | Sensors and one-wire pull-ups, as V5.1 |
| User interface | Reset and one user button, status LEDs, NeoPixel | |
| Breakouts | Solder pads for spare UARTs, I2C, rails | |

## Sleep-current targets

V5.1 sleeps at roughly 1 mA from the pack, most of it the 3.3 V regulator module. The aim for V6.0 is a few
tens of microamps, to be measured on a Joulescope. Known contributors to design out: the 3.3 V regulator,
the power monitor's sense input, the watchdog timer, leakage through disabled regulators and the backup diode.

## Open

1. Board mounting points, switch (panel or board), the rectangular floor opening, antenna positions.
2. LoRa band (868 or 915 MHz) and antenna type.
3. Whether the 9 V lithium cell can supply the modem's bursts in the cold. Bench test, with a reservoir
   capacitor footprint on the board.
4. Whether the ESP32 starts reliably with the 3.3 V regulator in its lowest-power mode. Bench test; a jumper
   selects the safe mode.
