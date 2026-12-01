"""Widen thin sections of power tracks on a routed board where the rules allow (KiCad Python).
Usage: widen_power.py board.kicad_pcb set|revert uuids.json
  set:    every track on the listed nets narrower than its target is widened to the target; the original widths go to uuids.json
  revert: tracks whose uuid is listed under "bad" in uuids.json go back to their original width
The caller runs KiCad's rule check in between and lists the widened tracks that now violate a rule (tools/widen_power.sh)."""
import pcbnew,sys,json
TARGET={'+5V':0.5,'VSYS':0.5,'VBUS':0.4,'+12V':0.4,'+3.3V SW':0.4,'/Power input and monitor/VIN_OR':0.5,'/Power input and monitor/VIN_SW':0.5,
        '/Power input and monitor/MAIN_IN+':0.5,'/Power input and monitor/BKUP_IN+':0.5}
b=pcbnew.LoadBoard(sys.argv[1]); mode=sys.argv[2]; f=sys.argv[3]; MM=pcbnew.FromMM
if mode=='set':
    orig={}
    for t in b.GetTracks():
        if t.GetClass()!='PCB_TRACK': continue
        tg=TARGET.get(t.GetNetname())
        if tg and t.GetWidth()<MM(tg)-100: orig[t.m_Uuid.AsString()]=[t.GetNetname(),pcbnew.ToMM(t.GetWidth()),tg]; t.SetWidth(MM(tg))
    json.dump(dict(orig=orig,bad=[]),open(f,'w')); print('widened',len(orig),'segments')
else:
    d=json.load(open(f)); bad=set(d['bad']); n=0
    for t in b.GetTracks():
        u=t.m_Uuid.AsString()
        if u in bad and u in d['orig']: t.SetWidth(MM(d['orig'][u][1])); n+=1
    print('reverted',n,'segments')
pcbnew.SaveBoard(sys.argv[1],b)
