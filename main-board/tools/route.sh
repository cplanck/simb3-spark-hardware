#!/bin/zsh
# Route the placed board (tools/build_board.sh first), then widen the power tracks. About 5 to 30 minutes.
# Result: $SIMB3_BUILD/route/ with the routed board, report.md and drc.json. Nothing in the project is changed.
set -e
cd "$(dirname "$0")/.."; source tools/env.sh
[ -x "$BOARD_ROUTER/target/release/board-router" ] || { echo "build the router first: (cd $BOARD_ROUTER && cargo build --release)"; exit 1; }
KEEP_TRACKS=1 "$BOARD_ROUTER/scripts/route4.sh" $P/$B.kicad_pcb routing/$B.route4.json $T/route "$@"
tools/widen_power.sh $T/route
grep -n "signal nets\|FAILED\|missing" $T/route/report.md | cut -c1-200
python3 - "$T/route/drc.json" <<'PY'
import json,sys,collections
d=json.load(open(sys.argv[1]))
print('after widening: errors',dict(collections.Counter(v['type'] for v in d['violations'] if v['severity']=='error')),'| unconnected',len(d.get('unconnected_items',[])),'| schematic mismatches',len(d.get('schematic_parity',[])))
PY
