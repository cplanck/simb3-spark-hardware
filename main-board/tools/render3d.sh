#!/bin/zsh
# 3D renders of the current board into docs/renders/. Usage: tools/render3d.sh [quality: basic|high]
cd "$(dirname "$0")/.."; KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli; Q=${1:-high}; O=docs/renders; mkdir -p $O
B=simb3-main-board-pcb-v6.0.kicad_pcb
D=()
r(){ n=$1; shift; $KC pcb render --quality $Q -w 2000 -h 1300 --background opaque $D "$@" -o $O/$n.png $B >/dev/null 2>&1 && echo "  $n"; }
r top --side top
r bottom --side bottom
r iso-top --side top --perspective --rotate "'-50,0,25'" --zoom 0.85
r iso-top-rear --side top --perspective --rotate "'-50,0,205'" --zoom 0.85
r iso-bottom --side bottom --perspective --rotate "'50,0,25'" --zoom 0.85
r iso-bottom-rear --side bottom --perspective --rotate "'50,0,200'" --zoom 0.85
r side-front --side front --zoom 0.9
r side-left --side left --zoom 0.9
