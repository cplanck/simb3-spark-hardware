"""Pin the parts a person moved in KiCad (KiCad Python). Usage: import_placement.py edited.kicad_pcb build/place.json placement-manual.json

Compares every footprint's position, rotation and side in the edited board with the last scripted placement (place.json).
Anything that differs is written to placement-manual.json (merged with what is already there). tools/place.py places those
parts first, exactly there, and fits everything else around them. Delete an entry from the JSON to hand a part back to the
automatic placer."""
import pcbnew,sys,json,os
b=pcbnew.LoadBoard(sys.argv[1]); auto=json.load(open(sys.argv[2]))['parts']; out=sys.argv[3]
man=json.load(open(out)) if os.path.exists(out) else {}
OX=OY=100.0; new=[]
for f in b.GetFootprints():
    r=f.GetReference(); p=f.GetPosition()
    cur=dict(x=round(pcbnew.ToMM(p.x)-OX,3),y=round(pcbnew.ToMM(p.y)-OY,3),rot=round(f.GetOrientationDegrees())%360,side='B' if f.IsFlipped() else 'F')
    a=auto.get(r)
    same=a and abs(a['x']-cur['x'])<0.02 and abs(a['y']-cur['y'])<0.02 and round(a['rot'])%360==cur['rot'] and a['side']==cur['side']
    if not same:
        if man.get(r)!=cur: new.append(r)
        man[r]=cur
json.dump(man,open(out,'w'),indent=1,sort_keys=True)
print('moved by hand in this import:',sorted(new)); print('pinned in total:',len(man))
