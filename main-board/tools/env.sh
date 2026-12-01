# Shared settings for the scripts in tools/. Source it; do not run it.
#   BOARD_ROUTER  the board-router repository (the autorouter, its scripts and the Python environment with numpy/scipy/easyeda2kicad)
#   SIMB3_BUILD   scratch folder for generated intermediate files; kept OUT of Dropbox on purpose (thousands of files that change every run)
export BOARD_ROUTER="${BOARD_ROUTER:-$HOME/code/cryosphere/board-router}"
export SIMB3_BUILD="${SIMB3_BUILD:-$HOME/Library/Caches/simb3-main-board-pcb-v6.0}"
B=simb3-main-board-pcb-v6.0
T="$SIMB3_BUILD"; P="$T/placed"          # P: the placed, unrouted board with a copy of the project around it (what the router reads)
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
VP="$BOARD_ROUTER/.venv/bin/python"
mkdir -p "$T" "$P"
