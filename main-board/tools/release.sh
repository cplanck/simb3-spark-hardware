#!/bin/zsh
# Make a routed result the project's board and write its fabrication files.
# usage: tools/release.sh <label>     e.g. tools/release.sh 2026-12-01     (reads $SIMB3_BUILD/route, see tools/route.sh)
# Overwrites the project's .kicad_pcb/.kicad_pro/.kicad_dru and writes Fabrication/<label>/. Look at the routing report first.
set -e
cd "$(dirname "$0")/.."; source tools/env.sh
L=${1:?give a label for this release, for example a date}; R=$T/route; O=Fabrication/$L
[ -f $R/$B.kicad_pcb ] || { echo "no routed board in $R"; exit 1; }
cp $R/$B.kicad_pcb $R/$B.kicad_pro $R/$B.kicad_dru .
cp $R/report.md routing/routing-report.md; cp $R/drc.json routing/drc-as-ordered.json
mkdir -p $O/gerbers
$KC pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-x2 -o $O/gerbers/ $B.kicad_pcb >/dev/null
$KC pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o $O/gerbers/ $B.kicad_pcb >/dev/null
$KC pcb export pos --format csv --units mm --side both --exclude-dnp -o $T/pos-final.csv $B.kicad_pcb >/dev/null
$VP tools/jlc_fab.py $T/pos-final.csv $T/fp.json $T/v60.xml $O
(cd $O && zip -q -r gerbers-simb3-main-v6.0.zip gerbers)
mkdir -p docs/cad; $KC pcb export step --subst-models --force --no-dnp -o docs/cad/simb3-main-board-v6.0-$L.step $B.kicad_pcb 2>&1 | grep created
echo "released to $O"
