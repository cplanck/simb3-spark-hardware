# SIMB3 Spark hardware

KiCad projects for the SIMB3 Spark boards. Firmware lives in [cryosphere-innovation/simb3-spark-firmware](https://github.com/cryosphere-innovation/simb3-spark-firmware); the bench app in [cryosphere-innovation/cryosphere-connect](https://github.com/cryosphere-innovation/cryosphere-connect).

| Folder | Board | Released as | Firmware builds |
|---|---|---|---|
| `main-board/` | SIMB3 main board **V6.0** (ESP32-S3-WROOM-1-N8, buoy head) | tag `main-v6.0` | `mainboard-v6-0*` in simb3-spark-firmware |
| `controller-board/` | SIMB3 Spark aux ("controller") board **V0** (ESP32-C3-MINI-1-N4, hull) | tag `controller-v0` | `controller-v0*` in simb3-spark-firmware |

## Versioning: one name, no ambiguity

- The hardware revision is the name printed on the board and used everywhere: `V6.0`, `V0`.
- Every board revision that is ordered gets a tag here, on the exact commit whose files went to the fab:
  `main-v6.0`, `controller-v0`, and next `main-v6.1` and so on. The fabrication outputs at that tag
  (`main-board/Fabrication/`, `controller-board/fab/`) are the files that were uploaded.
- A new revision is a new tag, never a moved one. Changes after an order (notes, bench results) are
  ordinary commits after the tag.
- The firmware names the hardware tag it targets (simb3-spark-firmware `README.md`, and the `V60_HW_REV` /
  build names in the firmware), so a firmware release always says which board it is for.

Large binaries (STEP, 3D models, PDFs, images, fab zips) are stored with Git LFS: install it
(`brew install git-lfs`, then `git lfs install`) before cloning.

## History

- `main-v6.0`: ordered from JLCPCB 2026-11-17 (10 bare, 8 assembled). First bench results on 2026-11-30
  and 2026-12-01 are in `main-board/START-HERE.md`.
- `controller-v0`: the controller board as fabricated.

Before this repository, both projects lived in Dropbox under `Cryosphere Innovation/Electronics/PCBs/`.
Scripts under `main-board/tools/` were written for that location; check paths in `tools/env.sh` and
`tools/build_board.sh` (its V5.1 template path) before running them from here.
