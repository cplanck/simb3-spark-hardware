"""Placement for V6.0 (engine carried over from V5.2). Big parts are seeded by hand (SEEDS, bbox top-left in board mm); everything else is packed
automatically next to the pads it connects to. Usage: place.py fp.json netlist.xml out.json   (needs numpy)"""
import sys,json,math,re,xml.etree.ElementTree as ET
import numpy as np
fp=json.load(open(sys.argv[1])); nl=ET.parse(sys.argv[2]).getroot()
# same order every run (KiCad does not keep footprints in a fixed order, and ties between equal parts are broken by order)
fp=dict(sorted(fp.items(),key=lambda kv:(re.sub(r'\d','',kv[0]),int(re.sub(r'\D','',kv[0]) or 0))))
import os
OUTL=json.load(open(os.path.join(os.path.dirname(sys.argv[1]),'outline.json')))
W,H=126.0,84.0; RES=0.25; EDGE=0.5
# clear space kept around each part (mm, each side). Things a person touches get finger / iron room; everything else gets room for a reference label
# fine-pitch and many-pin parts get a ring of clear board so their pins can escape (routing channel), on both sides for modules
FINE={'U107':2.4,'U109':1.1,'U112':1.0,'U17':1.0,'U101':0.8,'U102':1.2,'U103':1.2,'U104':0.8,'U14':0.8,'U3':0.5,'U15':0.7,'U110':0.6,'U108':0.6,'C149':0.08,'C150':0.08}   # the two slow-start capacitors squeeze in beside their switches
def gap(ref):
    if ref in ('J103',): return 1.5                       # USB-C: room for the plug overmould
    if ref.startswith('SW'): return 1.5                   # buttons
    if ref.startswith('JP'): return 0.6                   # solder jumpers
    if ref.startswith('TP'): return 0.45                  # test pads, with their net names beside them
    if re.match(r'D(2|3|6|108)$',ref): return 0.6         # indicator LEDs
    if ref in FINE: return FINE[ref]
    if re.match(r'(J|H|A)\d',ref): return 0.3
    return 0.3
GAP=0.3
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
# everything outside the board outline (and inside its cut-outs) is blocked on both sides
def _inside(poly,X,Y):
    c=np.zeros(X.shape,bool); n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if y1==y2: continue
        hit=((y1>Y)!=(y2>Y))&(X<(x2-x1)*(Y-y1)/(y2-y1)+x1); c^=hit
    return c
_X,_Y=np.meshgrid((np.arange(nx)+0.5)*RES,(np.arange(ny)+0.5)*RES)
BOARD=np.zeros((ny,nx),bool)
for p in OUTL['polys']:
    m=_inside(p['outer'],_X,_Y)
    for h in p['holes']: m&=~_inside(h,_X,_Y)
    BOARD|=m
from scipy.ndimage import binary_erosion
ALLOWED=binary_erosion(BOARD,iterations=int(round(EDGE/RES)))      # keep parts EDGE mm inside the outline
for g in occ.values(): g|=~ALLOWED
fp['U107']['box']=[-9.3,-13.0,9.3,13.0]     # ESP32 module body; the stock courtyard also covers the antenna keep-out
def cells(x0,y0,x1,y1): return max(0,int(math.floor(x0/RES+1e-6))),max(0,int(math.floor(y0/RES+1e-6))),min(nx,int(math.ceil(x1/RES-1e-6))),min(ny,int(math.ceil(y1/RES-1e-6)))
def mark(g,x0,y0,x1,y1):
    a,b,c,d=cells(x0,y0,x1,y1); g[b:d,a:c]=True
_raw=None      # part outlines with no spacing added (made once the board mask exists); used for parts that must sit tight
def commit(ref,ox,oy,rot,side):
    placed[ref]=dict(x=round(ox,3),y=round(oy,3),rot=rot,side=side)
    if _raw is not None:
        _b=rbox(ref,rot,side); _bx=(ox+_b[0]+0.06,oy+_b[1]+0.06,ox+_b[2]-0.06,oy+_b[3]-0.06)
        for _s in ('FB' if (fp[ref]['th'] and not SMD_BODY_OTHER_SIDE.get(ref)) else side): mark(_raw[_s],*_bx)
    b=rbox(ref,rot,side); G=gap(ref); box=(ox+b[0]-G,oy+b[1]-G,ox+b[2]+G,oy+b[3]+G); v=fp[ref]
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
def seedc(ref,cx,cy,rot=0,side='F'):
    if ref in placed: return
    b=rbox(ref,rot,side); commit(ref,cx-(b[0]+b[2])/2,cy-(b[1]+b[3])/2,rot,side)
def seed(ref,x0,y0,rot=0,side='F'):
    if ref in placed: return
    b=rbox(ref,rot,side); commit(ref,x0-b[0],y0-b[1],rot,side)
def padpos(ref):
    p=placed[ref]; return [(q['net'],p['x']+xf(q['x'],q['y'],p['rot'],p['side'])[0],p['y']+xf(q['x'],q['y'],p['rot'],p['side'])[1]) for q in fp[ref]['pads'] if q['net']]
def lowpart(ref):
    f=fp[ref]['fp']; 
    return False      # V6.0: nothing goes under the modem
TOPONLY=re.compile(r'(D[236]$|D108$|JP|SW|J|A2|H|U107$|U112$|U113$|U114$|U17$)')   # things you look at, touch or plug into, the modules and the air sensors stay on top
BOTONLY=re.compile(r'^$')
TONGUE_WIN=(3.2,34.2,25.0,49.8)
TONGUE_MASK=np.zeros((ny,nx),bool); TONGUE_MASK[int(33/RES):int(51/RES),0:int(25.4/RES)]=True
def autoplace(ref,bottom_pen=1.5,want=None,sides='FB',win=None,edge=EDGE,rots=(0,90,180,270)):
    if ref in placed: return True
    v=fp[ref]; anchors=[]; GAP=gap(ref)
    wins=[win] if (win is None or isinstance(win[0],(int,float))) else list(win)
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
        for rot in rots:
            b=rbox(ref,rot,side); w=b[2]-b[0]+2*GAP; h=b[3]-b[1]+2*GAP; cw,ch=int(math.ceil(w/RES)),int(math.ceil(h/RES))
            g=occ[side].copy()
            if TONGUE_WIN not in wins: g|=TONGUE_MASK
            if side=='F' and TALL.match(ref): g|=TALL_MASK
            if side=='F' and not lowpart(ref): g|=low
            S=np.zeros((ny+1,nx+1),np.int32); S[1:,1:]=np.cumsum(np.cumsum(g,0),1)
            if ny-ch<1 or nx-cw<1: continue
            free=(S[ch:,cw:]-S[:-ch,cw:]-S[ch:,:-cw]+S[:-ch,:-cw])==0         # window top-left at cell (j,i)
            jj,ii=np.mgrid[0:free.shape[0],0:free.shape[1]]
            ox=ii*RES+GAP-b[0]; oy=jj*RES+GAP-b[1]                              # footprint origin for that cell
            ok=free.copy()
            if wins[0] is not None:
                inw=np.zeros(free.shape,bool)
                for wn in wins: inw|=(ii*RES>=wn[0])&(jj*RES>=wn[1])&(ii*RES+w<=wn[2])&(jj*RES+h<=wn[3])
                ok&=inw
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
    if best is None: return False
    commit(ref,best[1],best[2],best[3],best[4]); return True
SMD_BODY_OTHER_SIDE={}
SMD_BODY_OTHER_SIDE.update({'U107':True})     # ESP32 module: surface mount; only its thermal vias come through, so the back under it is usable
SWITCH_REF=next((r for r,v in fp.items() if v['val'].upper().startswith('SWITCH')),None)   # the panel-switch terminal, once it is on the schematic
PLANE.update({'VSYS'})
# ---------------- parts placed by hand in KiCad (tools/import_placement.py) go down first, exactly where they were put ----------------
_mf=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','placement-manual.json')
MANUAL=json.load(open(_mf)) if os.path.exists(_mf) else {}
# placement-frozen.json: every part's position from the placement that routed completely (run 10, 2026-11-17). While it exists,
# parts keep those positions and only parts added to the schematic since are placed fresh. Delete the file to re-place freely.
_ff=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','placement-frozen.json')
if os.path.exists(_ff): MANUAL={**MANUAL,**json.load(open(_ff))}
# The three switching regulators are laid out as tight groups by rule (below), not by the general placer and not by hand:
# feedback dividers, bootstrap and input capacitors have to sit against their chip. Only the anchors keep their positions.
# placement-frozen.json now holds the complete placement of the board as ordered on 2026-11-17, regulators included, so the
# grouping rule below only acts on regulator parts that are NOT in that file (new parts, or after the file is deleted).
# biggest first; a hand-placed part that overlaps a bigger hand-placed part or hangs over the board edge is handed back to the placer
_raw={'F':~binary_erosion(BOARD,iterations=1),'B':~binary_erosion(BOARD,iterations=1)}; _refit=[]
_raw['B'][cells(69.3,16.0,92.5,45.2)[1]:cells(69.3,16.0,92.5,45.2)[3],cells(69.3,16.0,92.5,45.2)[0]:cells(69.3,16.0,92.5,45.2)[2]]|=False
def _area(r): b=fp[r]['box']; return (b[2]-b[0])*(b[3]-b[1])
for _r in sorted((r for r in MANUAL if r in fp),key=lambda r:-_area(r)):
    _m=MANUAL[_r]; _b=rbox(_r,_m['rot'],_m['side']); _bx=(_m['x']+_b[0]+0.06,_m['y']+_b[1]+0.06,_m['x']+_b[2]-0.06,_m['y']+_b[3]-0.06)
    _sides='FB' if (fp[_r]['th'] and not SMD_BODY_OTHER_SIDE.get(_r)) else _m['side']
    _a,_bb,_c,_d=cells(*_bx)
    if any(_raw[s][_bb:_d,_a:_c].any() for s in _sides): _refit.append(_r); continue
    commit(_r,_m['x'],_m['y'],_m['rot'],_m['side'])
# a small part that must sit right beside one pin of a chip: nearest spot on the chip's side that touches nothing (0.12 mm), ignoring
# the usual label and finger gaps
def padxy(ref,pin):
    c=placed[ref]; q=next(p for p in fp[ref]['pads'] if p['n']==pin); dx,dy=xf(q['x'],q['y'],c['rot'],c['side']); return c['x']+dx,c['y']+dy
def place_tight(ref,chip,pin,sides=None,win=None,reach=15.0,rots=(0,90,180,270),mypin=None):
    """nearest free spot to one pad of an already placed part, touching nothing (0.12 mm). With mypin, the distance is measured from
    that pad of the part being placed, so the two pads end up facing each other."""
    if ref not in fp or ref in placed or chip not in placed: return False
    tx,ty=padxy(chip,pin); best=None; n=int(reach/0.25)
    for side in (sides or placed[chip]['side']):
        for rot in rots:
            b=rbox(ref,rot,side); px,py=(0.0,0.0)
            if mypin: q=next(p for p in fp[ref]['pads'] if p['n']==mypin); px,py=xf(q['x'],q['y'],rot,side)
            for k in range(0,n):
                if best and best[0]<=(k-1)*0.25: break
                for i in range(-k,k+1):
                    for j in ((-k,k) if abs(i)<k else range(-k,k+1)):
                        ox,oy=tx-px+i*0.25,ty-py+j*0.25; d=math.hypot(i,j)*0.25+(0.6 if side!=placed[chip]['side'] else 0.0)
                        if best and d>=best[0]: continue
                        x0,y0,x1,y1=ox+b[0]-0.12,oy+b[1]-0.12,ox+b[2]+0.12,oy+b[3]+0.12
                        if win and not (win[0]<=x0 and win[1]<=y0 and x1<=win[2] and y1<=win[3]): continue
                        a_,b_,c_,d_=cells(x0,y0,x1,y1)
                        if _raw[side][b_:d_,a_:c_].any(): continue
                        if TALL.match(ref) and side=='F' and TALL_MASK[b_:d_,a_:c_].any(): continue
                        best=(d,ox,oy,rot,side)
    if not best: return False
    b=rbox(ref,best[3],best[4]); mark(_raw[best[4]],best[1]+b[0],best[2]+b[1],best[1]+b[2],best[2]+b[3])
    if fp[ref]['th']: mark(_raw['B' if best[4]=='F' else 'F'],best[1]+b[0],best[2]+b[1],best[1]+b[2],best[2]+b[3])
    commit(ref,best[1],best[2],best[3],best[4]); return best[0]
if MANUAL: print('pinned by hand:',len(MANUAL)-len(_refit),'| hand-placed but re-fitted (overlap or over the edge):',sorted(_refit))
# ---------------- floorplan (bbox top-left X, Y, rotation, side); frame described in tools/outline.py ----------------
# tube end is at X about 25 with the sensor tongue beyond it; the panel switch sits between the two arms at the far end.
seed('H1',25.9,2.6); seed('H2',38.6,74.4); seed('H4',92.0,11.2); seed('H3',92.0,66.0)
seed('A2',34.0,5.5,0)                                   # Iridium modem, nothing beneath it
# terminals straddling the wire cut-out. Tube side: top string and pyranometers. Far side: the six wires from below
# (controller port 4-way and main battery 2-way, side by side), then the backup battery.
seed('J17',27.9,39.0,90); seed('J1',27.9,50.2,90)       # 1.8 mm behind them for pin names
mark(occ['F'],25.8,36.9,33.9,38.9); mark(occ['F'],25.3,38.9,27.9,61.4)                      # silkscreen: TOP STRING title
seed('J9',44.8,42.2,-90); seed('J101',44.8,53.4,-90); seed('J102',44.8,59.5,-90)
mark(occ['F'],51.2,42.0,57.3,65.6); mark(occ['F'],44.8,40.0,57.3,42.0)   # silkscreen: pin names behind the blocks, CONTROLLER title above
# front edge, past the switch window, everything opening toward the front: Maxbotix, USB-C, blue LED, power switch
FX=122.5-0.5-6.4
seed('J104',FX,23.6,90); seed('J105',FX,36.9,90)
if SWITCH_REF: seed(SWITCH_REF,FX,45.1,-90)            # opening toward the switch window: its two wires come from the panel switch (Cameron, 2026-11-17)
def reserve_labels(ref,behind=4.6,title=1.9):
    """keep automatic parts off the silkscreen space of a terminal block wherever it sits: pin names behind it, its name above it"""
    p=placed[ref]; b=rbox(ref,p['rot'],p['side']); x0,y0,x1,y1=p['x']+b[0],p['y']+b[1],p['x']+b[2],p['y']+b[3]
    mx,my=xf(0,1,p['rot'],p['side'])                          # direction the wire opening faces
    if abs(mx)>abs(my):
        mark(occ['F'],x0-behind,y0,x0,y1) if mx>0 else mark(occ['F'],x1,y0,x1+behind,y1)
        mark(occ['F'],x0-(behind if mx>0 else 0),y0-title,x1+(0 if mx>0 else behind),y0)
    else:
        mark(occ['F'],x0,y0-behind,x1,y0) if my>0 else mark(occ['F'],x0,y1,x1,y1+behind)
        mark(occ['F'],x0-title-6,y0,x0,y1)
for _r in ('J104','J105',SWITCH_REF):
    if _r: reserve_labels(_r)
# wires reach these three terminals from the front edge: nothing tall in that corridor (low passives are fine, the wires pass over them)
TALL=re.compile(r'(C113|L10\d|LS\d|SW\d|J\d|BT\d|U112|U17)$'); TALL_MASK=np.zeros((ny,nx),bool)
for _r in ('J104','J105',SWITCH_REF):
    if _r:
        _p=placed[_r]; _b=rbox(_r,_p['rot'],_p['side']); _a,_bb,_c,_d=cells(_p['x']+_b[2],_p['y']+_b[1]-1.0,W,_p['y']+_b[3]+1.0); TALL_MASK[_bb:_d,_a:_c]=True
# ---------------- switching regulators: each chip with its inductor, capacitors and feedback parts as one tight group ----------------
place_tight('C149','U16','4'); place_tight('C150','U111','4')          # slow-start capacitors beside their load switches
REGWIN=(72.0,45.4,93.2,78.2)
def reg_group(u):
    loc=lambda n: n and n not in PLANE and n!='GND' and not n.startswith('+')
    nets={p['net'] for p in fp[u]['pads'] if loc(p['net'])}; g=[]
    for hop in (1,2):
        for r,v in fp.items():
            if r!=u and r not in g and sheet.get(r)=='/Regulators/' and any(p['net'] in nets for p in v['pads']): g.append(r)
        nets|={p['net'] for r in g for p in fp[r]['pads'] if loc(p['net']) and p['net'].startswith('Net-(')}
    return g
def tight_to_group(ref,group,prefer):
    """put ref against the placed group member it shares a net with; nets in `prefer` are tried first, then other local nets"""
    mine=[(p['n'],p['net']) for p in fp[ref]['pads'] if p['net'] and p['net']!='GND']
    order=sorted(mine,key=lambda x:(prefer.index(x[1]) if x[1] in prefer else 50+(x[1] in PLANE)))
    for mypin,net in order:
        for g in group:
            if g in placed and g!=ref:
                for q in fp[g]['pads']:
                    if q['net']==net:
                        d=place_tight(ref,g,q['n'],sides='FB' if not TOPONLY.match(ref) else 'F',win=REGWIN,reach=12.0,mypin=mypin)
                        if d is not False: return (g,q['n'],round(d,1))
    return None
_vsys=sorted((r for r in fp if sheet.get(r)=='/Regulators/' and r[0]=='C' and any(p['net']=='VSYS' for p in fp[r]['pads'])),key=lambda r:-_area(r))
_log=[]
for _u,_sw_first in (('U102',True),('U103',True),('U101',True)):
    _g=reg_group(_u); _sw=next((p['net'] for p in fp[_u]['pads'] if p['net'].endswith('-SW)')),None)
    _ind=next((r for r in _g if r[0]=='L'),None)
    if _u not in placed and _ind in placed:                              # the 12 V chip goes to its inductor, which stays put
        _lp=next(p['n'] for p in fp[_ind]['pads'] if p['net']==_sw); _up=next(p['n'] for p in fp[_u]['pads'] if p['net']==_sw)
        _log.append((_u,place_tight(_u,_ind,_lp,sides='F',win=REGWIN,mypin=_up)))
    _grp=[_u]+_g
    if _ind and _ind not in placed: _log.append((_ind,tight_to_group(_ind,_grp,[_sw])))
    for _k in range(2):                                                  # this chip's share of the input capacitors, largest first
        if _vsys: _c=_vsys.pop(0); _grp.append(_c); _log.append((_c,tight_to_group(_c,[_u],['VSYS'])))
    for _r in sorted((r for r in _g if r not in placed),key=lambda r:(0 if any('BST' in p['net'] or '-FB' in p['net'] for p in fp[r]['pads']) else 1,-_area(r))):
        _fb=[p['net'] for p in fp[_u]['pads'] if '-FB' in p['net'] or 'BST' in p['net'] or '-SS' in p['net'] or '-RT' in p['net'] or '-PG' in p['net']]
        _log.append((_r,tight_to_group(_r,[_u]+([_ind] if _ind else [])+[x for x in _grp if x not in (_u,_ind)],_fb+[n for n in (_sw,) if n])))
print('regulator groups:',' '.join('%s>%s'%(a,('%s.%s %smm'%b) if b and b is not True and not isinstance(b,float) else b) for a,b in _log))

seed('U107',71.6,16.2,0)                                # ESP32, antenna toward the pocket wall
mark(occ['F'],71.6,7.0,90.2,16.2); mark(occ['B'],71.6,7.0,90.2,22.8)   # nothing in front of or under the antenna
# back side under the ESP32: keep the strips beneath its three pin rows clear for escape vias; the middle stays usable
for bx in ((69.3,16.0,75.0,45.2),(86.8,16.0,92.5,45.2),(69.3,39.2,92.5,45.2)): mark(occ['B'],*bx)
seed('U112',57.6,44.4,0)
for bx in ((56.6,44.0,60.6,65.0),(69.0,44.0,73.0,65.0)): mark(occ['B'],*bx)   # same under the LoRa module's two pad columns                                # LoRa module in the middle of the board
seed('J12',27.6,64.6,0)                                 # SMA in the tube-end corner diagonally opposite the modem, beside the tongue
_p=placed['J12']; _b=rbox('J12',_p['rot'],_p['side']); mark(occ['F'],_p['x']+_b[0]-2.2,_p['y']+_b[1]-2.2,_p['x']+_b[2]+2.2,_p['y']+_b[3]+2.2)   # room around the SMA, wherever it sits
seed('J106',26.0,10.0,0); mark(occ['F'],29.6,9.8,34.3,33.6)   # modem add-on header beside the modem it replaces, pin names to its right, title below
seedc('U113',7.0,42.0); seedc('U114',12.5,42.0)        # air sensors in line on the tongue's centreline, humidity sensor at the tip (Cameron, 2026-11-17)
seedc('LS101',11.2,42.0,0,'B')                         # buzzer under the tongue, outside the housing and facing down, under the radiation-shield hood (Cameron, 2026-11-17)
TONGUE=TONGUE_WIN
# ---------------- zones: where each schematic sheet's parts may go (board mm: x0,y0,x1,y1). First the top, then the back, inside the same zone ----
UI=(98.5,12.0,114.3,28.0)                 # upper front arm: buttons, USB-C, everything used on the bench
ZONES={
 '/MCU and USB/':               [UI,(69.5,6.0,99.0,45.0),(93.0,28.0,110.6,46.0)],
 '/Maxbotix, LED and buzzer/':  [(93.0,28.0,122.5,56.0),(99.0,12.0,122.5,49.0)],
 '/Power input and monitor/':   [(93.0,46.0,122.5,73.0),(80.0,63.0,93.0,78.0)],        # after the switch: lower front arm, next to the switch terminal
 'battery side':                [(57.3,65.6,80.0,80.5),(52.0,44.0,80.0,80.5)],        # before the switch: beside the battery terminals (top), under the LoRa module (back)
 '/Regulators/':                [(72.3,47.0,93.0,78.0),(93.0,28.0,110.6,46.0)],                               # a clear band is left under the ESP32's bottom pin row                                # centre, around H3
 '/IO expander and status LED/':[(71.0,17.0,91.0,44.5),(52.0,64.0,80.0,80.5)],     # on the back under the ESP32 (its top is taken), beside the LoRa module it switches     # between the LoRa module and the GNSS receiver, both of which it switches
 '/Watchdog and reset/':        [(90.0,17.0,99.0,28.3),UI],                            # under H4, next to the ESP32 enable pin and the RESET button
 '/LoRa/':                      [(57.0,43.0,73.0,68.0)],
 '/Controller port/':           [(44.5,36.5,67.0,45.0),(44.5,36.5,56.0,54.0)],
 '/Top string and switched 3V3/':[(25.4,6.0,34.5,50.0)],
 '/Pyranometer ADC/':           [(25.4,6.0,34.5,62.5)],
 '/GNSS and antenna/':          [(25.4,62.0,58.0,82.5)],
 '/Iridium/':                   [(25.4,2.0,71.5,46.0),(93.0,28.0,110.6,46.0)],
}
seedc('J103',101.6,21.6,90)                                   # vertical USB-C well away from the tall terminal blocks, so a plug has room (Cameron, 2026-11-17)
seedc('SW101',108.3,17.4,0); seedc('SW102',108.3,24.9,0)      # RESET above BOOT, between the USB-C and the front row
place_first=None
# Qwiic connector near the front edge, opening toward it so a cable reaches (Cameron, 2026-11-17)
if 'J111' in fp:
    _sig=[p for p in fp['J111']['pads'] if p['n'] in '1234']; _tab=[p for p in fp['J111']['pads'] if p['n'] not in '1234']
    _mx=sum(p['x'] for p in _tab)/len(_tab)-sum(p['x'] for p in _sig)/len(_sig); _my=sum(p['y'] for p in _tab)/len(_tab)-sum(p['y'] for p in _sig)/len(_sig)
    _rot=next(r for r in (0,90,180,270) if xf(_mx,_my,r,'F')[0]>abs(xf(_mx,_my,r,'F')[1]))     # tabs (the mating side) toward +X, the front
    # hard against the front edge so nothing can sit in front of it: slide along the edge to the free spot nearest Y = 57
    _b=rbox('J111',_rot,'F'); _ox=122.5-0.35-_b[2]; _best=None
    for _k in range(0,160):
        for _oy in (57.0+_k*0.25,57.0-_k*0.25):
            _a,_bb,_c,_d=cells(_ox+_b[0]-0.6,_oy+_b[1]-0.6,_ox+_b[2],_oy+_b[3]+0.6)
            if 22.5<_oy+_b[1] and _oy+_b[3]<62.0 and not occ['F'][_bb:_d,_a:_c-2].any(): _best=_oy; break
        if _best is not None: break
    if _best is not None: commit('J111',_ox,_best,_rot,'F')
    else: autoplace('J111',want=(119.0,58.0),sides='F',rots=(_rot,))
autoplace('D108',win=UI,want=(108.0,14.3),sides='F')            # status LED where you look when pressing the buttons
# power-input parts nearer (in net hops) to the battery terminals than to the switch terminal go beside the batteries
def hops(src):
    d={r:0 for r in src}; front=list(src)
    while front:
        nxt=[]
        for r in front:
            for p in fp[r]['pads']:
                n=p['net']
                if not n or n in PLANE or n=='GND': continue
                for q in fp:
                    if q not in d and sheet.get(q)=='/Power input and monitor/' and any(pp['net']==n for pp in fp[q]['pads']): d[q]=d[r]+1; nxt.append(q)
        front=nxt
    return d
_hb=hops(['J101','J102']); _hs=hops([SWITCH_REF]) if SWITCH_REF else {}
BATT_SIDE={r for r in fp if sheet.get(r)=='/Power input and monitor/' and r in _hb and _hb[r]<=_hs.get(r,99)}
def place(ref,**kw):
    z=ZONES['battery side'] if ref in BATT_SIDE else ZONES.get(sheet.get(ref)); want=kw.pop('want',None); sides=kw.pop('sides','FB'); pen=kw.pop('bottom_pen',4.0)
    if TOPONLY.match(ref) and sides=='FB': sides='F'
    if z:
        for s in sides:                                     # fill the zone's top first, then its back
            if autoplace(ref,win=z,sides=s,want=want,bottom_pen=0): return True
    return autoplace(ref,want=want,sides=sides,bottom_pen=pen) or autoplace(ref,want=want,bottom_pen=pen)
seedc('BT1',51.4,73.0,90,'B')                                 # coin cell on the back under the GNSS receiver; turned so the cell slides in from the open side (Cameron, 2026-11-17)
for ref,kw in (('U17',dict(want=(50,73),sides='F')),('IC1',dict(sides='F')),('J14',dict(sides='F')),
               
               ('L102',dict(sides='F')),('U102',dict(sides='F')),('L103',dict(sides='F')),('U103',dict(sides='F')),('L101',dict(sides='F')),('U101',dict(sides='F')),('C113',{})
               ):
    if ref in fp and ref not in placed: place(ref,**kw)
    elif ref not in fp: print('missing',ref)
PRIO={'/Regulators/':0,'/Power input and monitor/':1,'/MCU and USB/':2}    # these blocks claim their zones before anything can overflow into them
todo=[r for r in fp if r not in placed]
while todo:
    nets_placed={}
    for q in placed:
        for n,_,_ in padpos(q): nets_placed.setdefault(n,set()).add(sheet.get(q))
    def frac(r):
        ps=[p['net'] for p in fp[r]['pads'] if p['net'] and p['net']!='GND']
        if not ps: return 0
        return sum(1 for n in ps if n in nets_placed and (n not in PLANE or sheet.get(r) in nets_placed[n]))/len(ps)
    todo.sort(key=lambda r:(0 if TOPONLY.match(r) else 1,PRIO.get(sheet.get(r),9),1 if r.startswith('TP') else 2,-frac(r),-(fp[r]['box'][2]-fp[r]['box'][0])*(fp[r]['box'][3]-fp[r]['box'][1]),r))
    r=todo.pop(0)
    if sheet.get(r)=='/Air sensors/': autoplace(r,win=TONGUE,sides='F') or autoplace(r)
    elif r.startswith('TP'): autoplace(r,sides='B') or autoplace(r)
    else: place(r)
json.dump(dict(W=W,H=H,parts=placed),open(sys.argv[3],'w'),indent=0)
print('placed',len(placed),'of',len(fp),'bottom:',sum(1 for p in placed.values() if p['side']=='B'))
import collections
zs=collections.Counter((sheet[r],placed[r]['side']) for r in placed); print(sorted(zs.items()))

print('battery side:',sorted(BATT_SIDE))
