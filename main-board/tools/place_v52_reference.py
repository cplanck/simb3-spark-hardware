"""Placement for V5.2. Big parts are seeded by hand (SEEDS, bbox top-left in board mm); everything else is packed
automatically next to the pads it connects to. Usage: place.py fp.json netlist.xml out.json   (needs numpy)"""
import sys,json,math,re,xml.etree.ElementTree as ET
import numpy as np
fp=json.load(open(sys.argv[1])); nl=ET.parse(sys.argv[2]).getroot()
import os
W,H=float(os.environ.get('BW',72)),float(os.environ.get('BH',60)); RES=0.25; GAP=0.12; EDGE=0.6
sheet={c.get('ref'):c.find('sheetpath').get('names') for c in nl.find('components')}
netsize={}
for r,v in fp.items():
    for p in v['pads']:
        if p['net']: netsize[p['net']]=netsize.get(p['net'],0)+1
PLANE={'GND','+3.3V','+5V','+12V','+3.3V SW','/Power/VIN'}
def xf(x,y,rot,side):
    if side=='B': y=-y            # KiCad's flipped footprints: verified against courtyard read-back
    t=math.radians(rot); c,s=round(math.cos(t)),round(math.sin(t))
    return (x*c+y*s,-x*s+y*c)
def rbox(ref,rot,side):
    b=fp[ref]['box']; pts=[xf(x,y,rot,side) for x in (b[0],b[2]) for y in (b[1],b[3])]
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; return min(xs),min(ys),max(xs),max(ys)
nx,ny=int(W/RES),int(H/RES)
occ={'F':np.zeros((ny,nx),bool),'B':np.zeros((ny,nx),bool)}; low=np.zeros((ny,nx),bool)   # low: under the modem, low parts only
placed={}
def cells(x0,y0,x1,y1): return max(0,int(math.floor(x0/RES+1e-6))),max(0,int(math.floor(y0/RES+1e-6))),min(nx,int(math.ceil(x1/RES-1e-6))),min(ny,int(math.ceil(y1/RES-1e-6)))
def mark(g,x0,y0,x1,y1):
    a,b,c,d=cells(x0,y0,x1,y1); g[b:d,a:c]=True
def commit(ref,ox,oy,rot,side):
    placed[ref]=dict(x=round(ox,3),y=round(oy,3),rot=rot,side=side)
    b=rbox(ref,rot,side); box=(ox+b[0]-GAP,oy+b[1]-GAP,ox+b[2]+GAP,oy+b[3]+GAP); v=fp[ref]
    if ref=='A2':
        mark(low,*box); mark(occ['F'],ox-3.6,oy-3.8,ox+3.6,oy+3.8)          # Samtec socket
        for p in v['pads']:
            if p['npth']:
                px,py=xf(p['x'],p['y'],rot,side)
                for g in occ.values(): mark(g,ox+px-3.3,oy+py-3.3,ox+px+3.3,oy+py+3.3)   # standoffs
        return
    if v['th'] and not SMD_BODY_OTHER_SIDE.get(ref):
        for g in occ.values(): mark(g,*box)
    else:
        mark(occ[side],*box)
        if v['th'] or any(p['npth'] for p in v['pads']):                      # body one side, pins through
            o='B' if side=='F' else 'F'
            for p in v['pads']:
                if p['th'] or p['npth']:
                    px,py=xf(p['x'],p['y'],rot,side); mark(occ[o],ox+px-1.25,oy+py-1.25,ox+px+1.25,oy+py+1.25)
def seed(ref,x0,y0,rot=0,side='F'):
    b=rbox(ref,rot,side); commit(ref,x0-b[0],y0-b[1],rot,side)
def padpos(ref):
    p=placed[ref]; return [(q['net'],p['x']+xf(q['x'],q['y'],p['rot'],p['side'])[0],p['y']+xf(q['x'],q['y'],p['rot'],p['side'])[1]) for q in fp[ref]['pads'] if q['net']]
def lowpart(ref):
    f=fp[ref]['fp']; 
    if re.match(r'(D[123]$|D6$|TP|JP|SW|J|BT|LED|U17|U1$|C24|H)',ref): return False
    return bool(re.search(r'R_0|C_0|C_1206|SOT|SC-70|TQFP|TSSOP|SON|LTC2946|Crystal|SOD|SOIC|RESC|NSR',f))
TOPONLY=re.compile(r'(D[1236]$|JP|SW|LED|J|U1$)')
BOTONLY=re.compile(r'TP(2[3-9]|3\d)$')
def autoplace(ref,bottom_pen=1.5,want=None,sides='FB',win=None,edge=EDGE):
    v=fp[ref]; anchors=[]
    allpads=[pp for r in placed for pp in [(r,)+t for t in padpos(r)]]
    for q in v['pads']:
        n=q['net']
        if not n or n=='GND': continue
        cand=[(x,y) for r,nn,x,y in allpads if nn==n and (n not in PLANE or sheet.get(r)==sheet.get(ref))]
        if not cand and n in PLANE: continue
        if cand: anchors.append((q,cand,0.5 if n in PLANE else 1.0))
    best=None
    for side in sides:
        if side=='B' and TOPONLY.match(ref) and sides!='B': continue
        if side=='F' and BOTONLY.match(ref): continue
        for rot in (0,90,180,270):
            b=rbox(ref,rot,side); w=b[2]-b[0]+2*GAP; h=b[3]-b[1]+2*GAP; cw,ch=int(math.ceil(w/RES)),int(math.ceil(h/RES))
            g=occ[side].copy()
            if side=='F' and not lowpart(ref): g|=low
            S=np.zeros((ny+1,nx+1),np.int32); S[1:,1:]=np.cumsum(np.cumsum(g,0),1)
            if ny-ch<1 or nx-cw<1: continue
            free=(S[ch:,cw:]-S[:-ch,cw:]-S[ch:,:-cw]+S[:-ch,:-cw])==0         # window top-left at cell (j,i)
            jj,ii=np.mgrid[0:free.shape[0],0:free.shape[1]]
            ox=ii*RES+GAP-b[0]; oy=jj*RES+GAP-b[1]                              # footprint origin for that cell
            ok=free&(ii*RES>=edge)&(jj*RES>=edge)&(ii*RES+w<=W-edge)&(jj*RES+h<=H-edge)
            if win: ok&=(ii*RES>=win[0])&(jj*RES>=win[1])&(ii*RES+w<=win[2])&(jj*RES+h<=win[3])
            if not ok.any(): continue
            cost=np.zeros(free.shape)
            if want: cost+=np.hypot(ox+(b[0]+b[2])/2-want[0],oy+(b[1]+b[3])/2-want[1])
            for q,cand,wt in anchors:
                px,py=xf(q['x'],q['y'],rot,side); d=None
                for cx,cy in cand[:40]:
                    dd=np.abs(ox+px-cx)+np.abs(oy+py-cy); d=dd if d is None else np.minimum(d,dd)
                cost+=wt*d
            if not anchors and not want: cost+=np.hypot(ox-W/2,oy-H/2)
            if side=='B': cost+=bottom_pen
            cost[~ok]=1e9; k=np.unravel_index(np.argmin(cost),cost.shape)
            if best is None or cost[k]<best[0]: best=(cost[k],ox[k],oy[k],rot,side)
    if best is None: print('!! NO ROOM for',ref); return False
    commit(ref,best[1],best[2],best[3],best[4]); return True
SMD_BODY_OTHER_SIDE={}
SMD_BODY_OTHER_SIDE.update({r:True for r in ('J10','J17','J3','J1','J15','J4')})
INPUT_CHAIN={'R5','U6','Q2','D8','R54','C16','J8','J10','TP7'}
# ---------------- floorplan (bbox top-left x, y, rotation, side) ----------------
# The board slides into the buoy tube. x=0 is the BACK end (Molex and USB); x=W is the FRONT, the access end.
# back edge: controller port, battery, USB-C on top; battery switch Molex on the back side.
# front edge: all five terminal blocks on the back side, openings facing out of the front; buttons and LEDs on top.
seed('H1',0.4,0.4); seed('J9',0.5,7.0,-90); seed('J8',0.5,20.0,-90); seed('J10',0.5,28.2,90,'B'); seed('J6',-0.3,36.6,-90); seed('H2',0.4,H-6.6)   # J10: on the back side the mouth faces the edge at +90
seed('A2',24.5,7.0,0)
BX=W-14.2-0.5
seed('J17',BX,0.6,-90,'B'); seed('J3',BX,13.9,-90,'B'); seed('J1',BX,27.2,-90,'B'); seed('J15',BX,40.5,-90,'B'); seed('J4',BX,51.2,-90,'B')
seed('H4',BX-6.9,0.4); seed('H3',BX-6.9,H-6.6)
# SMA near the centre of the board (an antenna or cable hangs off it), GNSS beside it; 12 V LDO and coin cell toward the back
seed('U7',25.0,7.5,0,'B'); seed('U8',36.7,7.5,0,'B'); seed('J12',31.6,24.0,0,'B'); seed('U17',41.4,22.3,0,'B')
seed('BT1',10.4,48.6,0,'B'); seed('U9',23.2,48.4,90,'B')
FRONT=(W-5.6,0,W+1,H)
for ref,kw in (('SW1',dict(want=(W,20),sides='F',win=FRONT,edge=0.0)),('SW2',dict(want=(W,34),sides='F',win=FRONT,edge=0.0)),
               ('U4',dict(want=(38,50),sides='F')),('J5',dict(want=(52,47),sides='F')),
               ('R5',dict(want=(16,33),sides='F')),('U6',dict(want=(16,33),sides='F')),('Q2',dict(want=(20,30),sides='F')),('U3',{}),('U5',{}),('U2',{}),('U15',{}),('U16',{}),('U10',{}),('U13',{}),('U14',{}),('U12',{}),
               ('U18',{}),('IC1',dict(sides='B')),('J14',{}),('C24',{}),('Q1',{}),('LED1',dict(want=(W-3,27),sides='F')),('D1',dict(want=(W-3,10),sides='F')),('D2',dict(want=(W-3,13),sides='F')),('D3',dict(want=(W-3,16),sides='F')),
               ('U1',dict(want=(46,3),sides='F')),('Y1',dict(sides='F'))):
    autoplace(ref,bottom_pen=4.0,**kw)
for r in sorted(r for r in fp if BOTONLY.match(r)): autoplace(r,want=(40,52))
todo=[r for r in fp if r not in placed]
while todo:
    def score(r):
        pl={n for q in placed for n,_,_ in padpos(q)} if False else None
        return 0
    # most-constrained first: share of the part's signal pads whose net already has a placed pad
    nets_placed={}
    for q in placed:
        for n,_,_ in padpos(q): nets_placed.setdefault(n,set()).add(sheet.get(q))
    def frac(r):
        ps=[p['net'] for p in fp[r]['pads'] if p['net'] and p['net']!='GND']
        if not ps: return 0
        return sum(1 for n in ps if n in nets_placed and (n not in PLANE or sheet.get(r) in nets_placed[n]))/len(ps)
    todo.sort(key=lambda r:(-frac(r),-(fp[r]['box'][2]-fp[r]['box'][0])*(fp[r]['box'][3]-fp[r]['box'][1]),r))
    r=todo.pop(0)
    # keep a regulator's or the GNSS module's support parts on the same side as the part itself (both are on the bottom)
    if (sheet.get(r)=='/Power/' and r not in INPUT_CHAIN) or (sheet.get(r)=='/ublox-gps/' and r not in ('J14','D6','R48')):
        if autoplace(r,sides='B'): continue
    autoplace(r)
json.dump(dict(W=W,H=H,parts=placed),open(sys.argv[3],'w'),indent=0)
print('placed',len(placed),'of',len(fp),'bottom:',sum(1 for p in placed.values() if p['side']=='B'))
