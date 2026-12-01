#!/usr/bin/env python3
"""BOM and placement (CPL) files for JLCPCB assembly, with rotation and origin corrections worked out per part.

  $BOARD_ROUTER/.venv/bin/python tools/jlc_fab.py pos.csv fp.json v60.xml OUTDIR      (normally run by tools/release.sh)

JLCPCB places each part with its own library footprint (the EasyEDA/LCSC one). Its zero-rotation direction and its origin
often differ from the KiCad footprint (SOIC and TSSOP parts are 270 degrees apart, module origins are off-centre). For each
LCSC number the reference footprint is fetched once into jlcref/<Cxxxx>/ beside the pos file (easyeda2kicad) and its pads are matched to
ours by pad number: that gives the rotation step (0/90/180/270) and the origin shift, which are applied to the CPL.

Bottom-side convention (JLCPCB mirrors the bottom about the Y axis): rotation = 180 - KiCad rotation, correction subtracted.
This is the convention used by the common KiCad-to-JLCPCB tools; it has NOT been confirmed against JLCPCB's preview for this
board. Check a few bottom-side parts there.

pos-raw.csv comes from: kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp"""
import csv,json,re,sys,os,glob,math,collections,xml.etree.ElementTree as ET
pos,fpj,net,out=sys.argv[1:5]; os.makedirs(out,exist_ok=True)
fp=json.load(open(fpj)); rows=list(csv.DictReader(open(pos)))
comp={}
for c in ET.parse(net).getroot().find('components'):
    pr={p.get('name'):p.get('value') for p in c.findall('property')}
    comp[c.get('ref')]=dict(val=c.findtext('value'),fp=c.findtext('footprint').split(':')[-1],lcsc=(pr.get('LCSC') or '').strip())
REF=os.path.join(os.path.dirname(os.path.abspath(pos)),'jlcref')
def refpads(lcsc):
    f=glob.glob(os.path.join(REF,lcsc,'lib.pretty','*.kicad_mod'))
    if not f: return None
    d=collections.defaultdict(list)
    for m in re.finditer(r'\(pad "?([^"\s]*)"?\s+\S+\s+\S+\s+\(at\s+(-?[\d.]+)\s+(-?[\d.]+)',open(f[0]).read()):
        if m.group(1): d[m.group(1)].append((float(m.group(2)),float(m.group(3))))
    return {k:(sum(p[0] for p in v)/len(v),sum(p[1] for p in v)/len(v)) for k,v in d.items()}
def ourpads(ref):
    d=collections.defaultdict(list)
    for p in fp[ref]['pads']:
        if p['n']: d[p['n']].append((p['x'],p['y']))
    return {k:(sum(p[0] for p in v)/len(v),sum(p[1] for p in v)/len(v)) for k,v in d.items()}
def rot(x,y,deg):                        # KiCad's rotation (counter-clockwise on screen, y down)
    t=math.radians(deg); c,s=round(math.cos(t)),round(math.sin(t)); return x*c+y*s,-x*s+y*c
def solve(ours,easy):
    """delta, (tx,ty), residual with ours = rot(easy, delta) + t; None when the pad numbers do not correspond"""
    common=[k for k in ours if k in easy]
    if len(common)<2 or len(common)<0.6*len(ours): return None
    best=None
    for d in (0,90,180,270):
        r=[rot(*easy[k],d) for k in common]
        tx=sum(ours[k][0]-q[0] for k,q in zip(common,r))/len(common); ty=sum(ours[k][1]-q[1] for k,q in zip(common,r))/len(common)
        err=max(math.hypot(ours[k][0]-q[0]-tx,ours[k][1]-q[1]-ty) for k,q in zip(common,r))
        if best is None or err<best[2]-1e-6: best=(d,(tx,ty),err)
    return best
# parts whose pad numbers differ from JLCPCB's footprint but which look the same at 0 and 180 degrees and have the same pad layout as ours
SYMMETRIC={'C318884':'TS-1187A button','C3174425':'SMA 132134'}
cache={}; report=[]; cpl=[]
for x in rows:
    ref=x['Ref']; c=comp.get(ref)
    if not c or not c['lcsc']: continue
    key=(c['lcsc'],c['fp'])
    if key not in cache:
        e=refpads(c['lcsc']); cache[key]=(solve(ourpads(ref),e) if e else None, 'no reference footprint' if not e else '')
    sol,why=cache[key]; r0=float(x['Rot'])%360; bottom=x['Side']=='bottom'; px,py=float(x['PosX']),float(x['PosY'])
    if c['lcsc'] in SYMMETRIC: sol=(0,(0.0,0.0),0.0)
    if sol and sol[2]<0.6:
        d,(tx,ty),err=sol
        if err>=0.35: tx=ty=0.0                         # same pin order but a different land pattern: trust the rotation, not the shift
        wx,wy=rot(tx,-ty if bottom else ty,r0)        # origin shift in board axes (KiCad flips a bottom part's local y)
        px+=wx; py-=wy                                  # the pos file's Y axis points up
        r=(180-r0-d)%360 if bottom else (r0+d)%360; status='matched'
    else:
        d,tx,ty=0,0,0; r=(180-r0)%360 if bottom else r0
        status=why or ('pads do not line up (residual %.2f mm)'%sol[2] if sol else 'pad numbers differ')
    cpl.append([ref,'%.4fmm'%px,'%.4fmm'%py,'Bottom' if bottom else 'Top','%g'%r])
    report.append((key,status,d,round(tx,2),round(ty,2)))
with open(os.path.join(out,'cpl-jlcpcb.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation']); w.writerows(cpl)
# BOM: one line per LCSC part number
placed={x['Ref'] for x in rows}; g=collections.defaultdict(list)
for ref,c in comp.items():
    if ref in placed and c['lcsc']: g[c['lcsc']].append(ref)
k=lambda s:(re.sub(r'\d','',s),int(re.sub(r'\D','',s) or 0))
with open(os.path.join(out,'bom-jlcpcb.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for l,refs in sorted(g.items(),key=lambda kv:k(sorted(kv[1],key=k)[0])):
        refs=sorted(refs,key=k); vals=sorted({comp[r]['val'] for r in refs}); w.writerow([' / '.join(vals),','.join(refs),comp[refs[0]]['fp'],l])
seen={}
for key,status,d,tx,ty in report: seen[key]=(status,d,tx,ty)
with open(os.path.join(out,'cpl-corrections.txt'),'w') as f:
    f.write('Per part number: rotation added on top (subtracted on the bottom) and origin shift, from matching pads with the JLCPCB/EasyEDA footprint\n')
    for (l,fpn),(status,d,tx,ty) in sorted(seen.items(),key=lambda kv:(kv[1][0]!='matched',kv[0][1])):
        f.write('%-10s %-52s %-10s rot %+4d  shift %+.2f %+.2f mm\n'%(l,fpn[:52],status if status=='matched' else 'UNCHECKED',d,tx,ty) if status=='matched' else '%-10s %-52s UNCHECKED: %s\n'%(l,fpn[:52],status))
m=[v for v in seen.values() if v[0]=='matched']
print('BOM lines',len(g),'| CPL parts',len(cpl),'| part/footprint pairs',len(seen),'matched',len(m),'rotated',sum(1 for v in m if v[1]),'shifted >0.1 mm',sum(1 for v in m if abs(v[2])>0.1 or abs(v[3])>0.1))
for key,v in seen.items():
    if v[0]!='matched': print('  UNCHECKED',key,v[0])
for key,v in seen.items():
    if v[0]=='matched' and (abs(v[2])>0.1 or abs(v[3])>0.1): print('  shift',key,v[1:])
