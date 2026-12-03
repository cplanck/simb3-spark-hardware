# Controller board: notes for the next revision (after V0)

Findings from bench and full-buoy testing of V0, December 2026.

## Sounder receive line (J3 pin 3 → R14 → GPIO20)

- **Problem:** R14 is 10 kΩ in series with the sounder's TX, and D4 (1N5819WS) clamps the node to 3.3 V.
  The ESP32 UART driver turns on GPIO20's internal pull-up (~45 kΩ). With it on, a driven-low line only
  reaches about 0.6 V at the pin, plus D4's reverse leakage through 10 kΩ. That is at or above V_IL (~0.8 V),
  so no bytes were received at 9600 or 115200 baud.
- **V0 workaround (firmware, simb3-spark-firmware `dd440ee`):** `sounderBegin()` turns the GPIO20 pull-up off.
  Loopback and a DFRobot SEN0599 in water then read correctly (100 mm measured, 100 mm actual).
- **Next revision:** lower R14 to about 1 kΩ (the pin still reaches about 0.07 V with a pull-up on), and/or
  use a lower-leakage clamp than the 1N5819WS (e.g. a small-signal Schottky such as BAT54).

## Other V0 items

- JP1 (one-wire / RS-485 select) ships in the one-wire position; most strings will be RS-485. Default it to
  RS-485 and make the silkscreen state which position is which.
