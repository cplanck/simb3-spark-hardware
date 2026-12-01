SIMB3 main board V6.0: fabrication and assembly files, made 2026-11-17 from routed-final/ (routing run 12, power tracks widened).

Board: 4 layers, 1.6 mm, about 119.5 x 81 mm (4.70 x 3.19 in), parts on both sides.
  Layers: F.Cu signals, In1.Cu ground plane, In2.Cu 3.3 V plane, B.Cu signals.
  Smallest track 0.15 mm, smallest spacing 0.125 mm, vias 0.45 mm with 0.3 mm holes.
  Antenna traces are 0.35 mm wide for 50 ohm on JLCPCB's standard 7628 stack-up (JLC04161H-7628). CHECK the stack-up on the
  order page; a different prepreg thickness needs a different width.

gerbers-simb3-main-v6.0.zip   Gerbers and drill files
bom-jlcpcb.csv                87 lines, 212 fitted parts, one line per LCSC part number
cpl-jlcpcb.csv                placement, rotations and origins corrected against JLCPCB's own footprints (cpl-corrections.txt)

Rule check (KiCad, JLCPCB limits): 0 errors, 0 unconnected, 0 schematic mismatches. Warnings: silkscreen reference text is
0.8 mm (below the 1.0 mm preferred), one unused via on a USB configuration line.

Check in JLCPCB's preview before paying:
  - coin-cell holder BT1: its opening direction could not be verified from the pads
  - parts new since the last preview check: Qwiic connector J111, buzzer LS101 (under the tongue), LED and buzzer transistors
    Q106/Q107 (AO3400A), capacitors C149/C150, modem socket A2 (3.00 mm part), and the antenna switch IC1 and GNSS receiver U17,
    each turned 180 degrees
Not fitted on purpose: solder jumpers, the four test pads, mounting holes, add-on header J106, and C110, C125, C136, C137, R116, R147.
Bought and fitted separately: Iridium 9603N, antennas, batteries, and 5.5 mm modem standoffs (confirm that height on Samtec's
SS4/ST4 mated-height drawing; the V5.1 6 mm standoffs will not seat the connector).
Not verified by anyone yet: physical fit of the downloaded footprints (vertical USB-C, buzzer, Qwiic, LoRa module); all bench tests
in docs/schematic-notes.md; see docs/pre-order-review.md for the design review.
