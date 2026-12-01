# Buoy node BOM

Stock and prices are database figures from the JLCPCB parts API and LCSC, checked 2026-11-04. Confirm in the JLCPCB order page before committing, because a listed part can still be unorderable. Prices are USD per part from LCSC. At qty 10, a part whose LCSC minimum is above 10 is shown at its lowest listed price, so real qty-10 cost can be higher. PCB, assembly and Extended-part fees are not included.

**Populated parts per board: $13.92 at qty 10, $11.77 at qty 100.** 33 unique parts, 14 of them Extended. Each Extended part adds a JLCPCB loading fee.

JLCPCB upload file: [fab/buoy-node-jlcpcb-bom.csv](../fab/buoy-node-jlcpcb-bom.csv). Export the placement file with kicad-cli pcb export pos once placement is final.

## Populated

| Refs | Qty | Part | Maker | LCSC | Library | Each @10 | Each @100 | JLC stock | LCSC stock |
|---|---|---|---|---|---|---|---|---|---|
| J1 | 1 | 26013115 | MOLEX | C587080 | Extended | $0.7824 | $0.7076 | 2,799 | 2,799 |
| Q1 | 1 | AO3401A | AOS | C15127 | Basic | $0.0969 | $0.0790 | 1,637,293 | 1,180,350 |
| D1 | 1 | BZT52C10 | MDD(Microdiode Semiconductor) | C173431 | Extended | $0.0164 | $0.0164 | 269,942 | 269,900 |
| R1,R4,R6,R7,R8,R9,R14 | 7 | 0603WAF1002T5E | UNI-ROYAL | C25804 | Basic | $0.0024 | $0.0024 | 44,431,778 | 5,187,800 |
| C1 | 1 | MVK 25V47 6.3*6 | SAMYOUNG | C165624 | Extended | $0.1009 | $0.0819 | 2,470 | 2,470 |
| C2 | 1 | CL31A106KBHNNNE | Samsung Electro-Mechanics | C13585 | Basic | $0.1306 | $0.1056 | 3,976,051 | 586,830 |
| C3,C4,C8,C10,C11,C12,C21,C16,C17 | 9 | CC0603KRX7R9BB104 | YAGEO | C14663 | Basic | $0.0080 | $0.0080 | 37,545,337 | 12,000 |
| R2,R18,R19,R20,R21 | 5 | 0603WAF1003T5E | UNI-ROYAL | C25803 | Basic | $0.0030 | $0.0030 | 16,781,988 | 7,848,500 |
| U1 | 1 | TPS562201DDCR | TI | C90061 | Extended | $0.0568 | $0.0467 | 536,217 | 497,100 |
| L1 | 1 | SWPA4030S3R3MT | Sunlord | C15269 | Extended | $0.0612 | $0.0506 | 21,889 | no data |
| C5,C6 | 2 | CL31A226KAHNNNE | Samsung Electro-Mechanics | C12891 | Basic | $0.1182 | $0.1182 | 1,628,630 | 8,120 |
| R3 | 1 | 0603WAF3302T5E | UNI-ROYAL | C4216 | Basic | $0.0021 | $0.0021 | 3,094,065 | 2,261,700 |
| R5 | 1 | 0805W8F0000T5E | UNI-ROYAL | C17477 | Basic | $0.0045 | $0.0045 | 4,572,261 | 2,017,200 |
| U2 | 1 | ESP32-C3-MINI-1-N4 | ESPRESSIF | C2838502 | Extended | $2.7002 | $2.1441 | 19,206 | 19,206 |
| C7 | 1 | CL10A106KP8NNNC | Samsung Electro-Mechanics | C19702 | Basic | $0.0206 | $0.0206 | 10,978,566 | 1,702,920 |
| C9 | 1 | CL10A105KB8NNNC | Samsung Electro-Mechanics | C15849 | Basic | $0.0141 | $0.0141 | 12,145,433 | 515,300 |
| SW1,SW2 | 2 | SKRTLAE010 | ALPSALPINE | C110293 | Extended | $0.1440 | $0.1165 | 35,712 | 35,710 |
| R10,R25,R26,R27 | 4 | 0603WAF1001T5E | UNI-ROYAL | C21190 | Basic | $0.0017 | $0.0017 | 28,494,334 | 3,090,000 |
| D2 | 1 | KT-0805G | Hubei KENTO Elec | C2297 | Basic | $0.0166 | $0.0166 | 2,089,752 | 1,196,350 |
| J2 | 1 | TYPE-C-31-M-12 | Korean Hroparts Elec | C165948 | Extended | $0.1887 | $0.1490 | 158,964 | 143,710 |
| R11,R12 | 2 | 0603WAF5101T5E | UNI-ROYAL | C23186 | Basic | $0.0016 | $0.0016 | 20,630,098 | 15,494,100 |
| U4 | 1 | USBLC6-2SC6 | ST | C7519 | Extended | $0.1816 | $0.1398 | 44,573 | 42,515 |
| U3 | 1 | MAX3491ESD-TUDI | Tudi | C53286104 | Extended | $0.8883 | $0.6720 | 2,422 | 2,422 |
| R13 | 1 | 0603WAF1200T5E | UNI-ROYAL | C22787 | Basic | $0.0019 | $0.0019 | 1,923,948 | 374,700 |
| D3 | 1 | PSM712-LF-T7 | PROTEK | C32677 | Basic | $0.3470 | $0.2748 | 119,642 | 53,675 |
| J3,J5 | 2 | 1725672 | Phoenix Contact | C3816889 | Extended | $2.3029 | $2.0873 | 557 | 373 |
| R16 | 1 | 0603WAF0000T5E | UNI-ROYAL | C21189 | Basic | $0.0022 | $0.0022 | 19,828,725 | 10,707,100 |
| D4,D5 | 2 | 1N5819WS | Guangdong Hottech | C191023 | Basic | not rechecked | not rechecked | 3,088,618 | not checked |
| J4,J6,J7 | 3 | SM02B-GHS-TB(LF)(SN) | JST | C189893 | Extended | $0.4363 | $0.3476 | 11,042 | 9,295 |
| C18,C19,C20 | 3 | 0603B103K500NT | FH | C57112 | Basic | $0.0098 | $0.0098 | 5,399,836 | 233,300 |
| U8 | 1 | SRV05-4.TCT | SEMTECH | C13612 | Extended | $0.1643 | $0.1307 | 68,566 | 67,745 |
| R22 | 1 | 0603WAF1802T5E | UNI-ROYAL | C25810 | Basic | $0.0028 | $0.0028 | 740,712 | 310,200 |
| R23,R24 | 2 | 0603WAF4701T5E | UNI-ROYAL | C23162 | Basic | $0.0028 | $0.0028 | 13,899,926 | 1,543,200 |
| U7 | 1 | SHT40-AD1B-R2 | Sensirion | C2909890 | Extended | $1.5482 | $1.2694 | 16,438 | no data |

## Not populated (DNP)

| Refs | Part | LCSC | Fit when |
|---|---|---|---|
| R15 | 20k 0603 | C4184 | Not needed for 5 V now that R14 and D4 are fitted. Spare footprint. |
| U5, C13, C14 | L78L05, 100nF | C42738, C14663 | Sounder RX needs 5 V |
| U6, C15, R17 | 74AHCT1G125, 100nF, 0R | C842287, C14663, C21189 | Sounder RX needs 5 V (also remove R16) |

Not assembled: TP1 to TP8 (test pads), H1 to H3 (M3 mounting holes).

## Stock flags

- **C14663 (100nF):** check the LCSC retail figure above against JLCPCB. JLCPCB assembly draws on its own stock.
- **C15269 (inductor):** the LCSC lookup returned no data, so its price comes from the JLCPCB API.
- **C53286104 (RS-485):** a Tudi equivalent rather than Maxim, because genuine MAX3491ESD+ is out of stock (C1544079: 0, C61053: 1).
