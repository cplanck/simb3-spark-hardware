#!/bin/zsh
# netlist -> blank four-layer board -> footprints and nets -> outline -> placement -> silkscreen -> pre-drawn copper.
# Result: the PLACED, UNROUTED board in $SIMB3_BUILD/placed/. The project's own .kicad_pcb (the routed board) is not touched;
# tools/route.sh routes the placed board and tools/release.sh copies a routed result back into the project.
set -e
cd "$(dirname "$0")/.."; source tools/env.sh
TEMPLATE=../simb3-main-board-pcb-v5.1/simb3-main-board-pcb-v5.1.kicad_pcb      # only its board setup and layer table are used
[ -f "$TEMPLATE" ] || { echo "missing $TEMPLATE (the V5.1 board, used as a blank four-layer template)"; exit 1; }
[ -x "$VP" ] || { echo "missing $VP: set BOARD_ROUTER to the board-router repository"; exit 1; }
$KC sch export netlist --format kicadxml -o $T/v60.xml $B.kicad_sch >/dev/null 2>&1
python3 tools/pcbstrip.py $TEMPLATE $T/v60.xml $T/blank.kicad_pcb --drop-all-footprints >/dev/null
$KP -I tools/pcbsync.py $T/blank.kicad_pcb $T/v60.xml $T/synced.kicad_pcb 2>&1 | grep "pins with" || true
$KP -I tools/fpinfo.py $T/synced.kicad_pcb $T/fp.json >/dev/null 2>&1
$KP -I tools/outline.py mech/head-pocket-outline.json $T/outline.json 2>&1 | grep outlines
$VP tools/place.py $T/fp.json $T/v60.xml $T/place.json
cp *.kicad_sch $B.kicad_pro fp-lib-table $P/; rm -f $P/lib; ln -s "$PWD/lib" $P/lib
$KP -I tools/applyplace.py $T/synced.kicad_pcb $T/place.json $P/$B.kicad_pcb 2>&1 | grep -v "wxApp\|^$" || true
$KP -I tools/silk.py $P/$B.kicad_pcb $T/outline.json $T/silk-report.json 2>&1 | grep -v "wxApp\|^$" || true
$KP -I tools/preroute.py $P/$B.kicad_pcb 2>&1 | grep -v "wxApp\|^$\|GetWidth" || true
echo "placed board: $P/$B.kicad_pcb"
