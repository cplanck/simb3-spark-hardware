# Main board V6.0: board triage, 2026-12-01

Bring-up firmware (`mainboard-v6-0-bringup`) flashed and `selftest` run on USB power only, nothing attached,
with `simb3-spark-firmware/scripts/v60_triage.py`. SKIP rows are the plug-ins that were not connected.
Board numbers are Cameron's labels; the address is the ESP32-S3 MAC, which identifies the board.

| Board | MAC | Selftest | Notes |
|---|---|---|---|
| 1 | d8:bf:c0:67:b5:4c | 24 PASS, 2 FAIL | INA226 U104 silent at every address (`i2c` scan, 2026-12-01), so not an address-pin joint. Orientation correct by photo. Same result 2026-11-30 and 2026-12-01: a steady fault. Rework pending |
| 2 | d8:bf:c0:67:b6:20 | 26 PASS, 0 FAIL | Bench board: power, Iridium AT, controller link, top string, Maxbotix, LEDs, pyranometer, LoRa all checked 2026-12-01. Log to be re-run (first log overwritten) |
| 3 | d8:bf:c0:67:b6:4c | 26 PASS, 0 FAIL | |
| 4 | d8:bf:c0:67:b6:44 | 26 PASS, 0 FAIL | |
| 5 | d8:bf:c0:67:b5:00 | 26 PASS, 0 FAIL | First flash attempt missed; retried automatically |
| 6 | d8:bf:c0:67:b4:f8 | 26 PASS, 0 FAIL | |
| 7 | dc:b4:d9:64:f1:04 | 26 PASS, 0 FAIL | Module from a different MAC range (another production batch) |
| 8 | dc:b4:d9:64:f1:44 | 26 PASS, 0 FAIL | |
