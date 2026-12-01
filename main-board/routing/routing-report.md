# Routing report

## Nets
- signal nets to route: 152; routed: 152; failed: 0
- left unrouted on purpose: 3 ['/GNSS and antenna/RF_IN', '/GNSS and antenna/RF_OUT_1', '/GNSS and antenna/RF_OUT_2']
- plane nets (not routed as tracks): ['GND', '+3.3V']
- routed narrower than their class width: 1
  - `Net-(D103-A)` at 0.3 mm (class 0.4 mm)
- nets that needed the relaxed via rule (via ring may touch an SMD pad edge): 0 []

## Plane connections
- `GND`: 162 SMD pads, 161 vias, 30 through-hole pads (direct)
- `+3.3V`: 33 SMD pads, 33 vias, 1 through-hole pads (direct)
- SMD plane pads with no via: 0 []

## Copper
- vias: 808 total = 614 signal + 194 plane
- track: 2866 segments, 3166 mm on F.Cu, 3120 mm on B.Cu
- segment widths: 0.15 mm x2165, 0.2 mm x5, 0.23 mm x8, 0.25 mm x13, 0.28 mm x4, 0.3 mm x210, 0.35 mm x14, 0.4 mm x447

## KiCad DRC (`kicad-cli pcb drc --schematic-parity --severity-all`)
- errors: none
- warnings: silk_overlap 1, text_height 199, text_thickness 199, via_dangling 1
- unconnected items: 0
- schematic parity issues: 0

## Error-severity DRC items other than silkscreen/courtyard: 0
