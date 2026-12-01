#!/bin/zsh
# Widen power tracks on a routed board, keeping only the widenings that pass the rule check. usage: tools/widen_power.sh <routed dir>
set -e
cd "$(dirname "$0")/.."; source tools/env.sh; D=$1; B=$D/simb3-main-board-pcb-v6.0.kicad_pcb
cp $B $D/before-widening.kicad_pcb
$KP -I tools/widen_power.py $B set $D/widen.json 2>&1 | grep -v "wxApp\|^$"
for i in 1 2 3 4 5 6; do
  $KP -I "$BOARD_ROUTER/scripts/fill.py" $B >/dev/null 2>&1 || true
  $KC pcb drc --schematic-parity --severity-all --format json -o $D/drc.json $B >/dev/null 2>&1
  N=$(python3 - $D <<'PY'
import json,sys
D=sys.argv[1]; w=json.load(open(D+'/widen.json')); d=json.load(open(D+'/drc.json')); bad=set()
for v in d['violations']:
    if v['severity']!='error': continue
    for it in v['items']:
        if it.get('uuid') in w['orig']: bad.add(it['uuid'])
w['bad']=sorted(set(w['bad'])|bad); json.dump(w,open(D+'/widen.json','w')); print(len(bad))
PY
)
  echo "pass $i: $N widened segments violate a rule"
  [ "$N" = "0" ] && break
  $KP -I tools/widen_power.py $B revert $D/widen.json 2>&1 | grep -v "wxApp\|^$"
done
