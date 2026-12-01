"""Silkscreen pass for the placed board (KiCad Python, no numpy). Usage: silk.py board.kicad_pcb outline.json [report.json]

1. Functional labels, placed first because they matter most: connector names with a label per pin, jumper functions, button
   names, indicator LED names, test-pad names, antenna ports, board title.
2. Reference designators at 0.8 mm, each moved to the nearest clear spot beside its part. A reference that has no clear spot
   within reach is hidden from the silkscreen (it stays on the Fab layer) rather than printed over a pad or another part.

Nothing is printed on pads, under another part's body, on the ESP32 antenna keep-out or within 0.4 mm of the board edge."""
import pcbnew,sys,json,re,math
MM=pcbnew.FromMM; mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1]); OUT=json.load(open(sys.argv[2])); OX=OY=100.0
RES=0.2; W,H=130.0,90.0; nx,ny=int(W/RES),int(H/RES)
# ---------------- pin names and titles (edit here) ----------------
CONN={  # ref: (title, {pin: label})
 'J1':('PYRANOMETER',{'1':'A3','2':'A2','3':'A1','4':'A0'}),
 'J9':('CONTROLLER',{'1':'12V','2':'GND','3':'B','4':'A'}),
 'J17':('TOP STRING',{'1':'3V3','2':'A','3':'B','4':'GND'}),
 'J101':('MAIN',{'1':'+','2':'-'}),
 'J102':('BKUP',{'1':'+','2':'-'}),
 'J104':('MAXBOTIX',{'1':'V+','2':'TX','3':'P4','4':'GND'}),
 'J105':('LED',{'1':'+','2':'-'}),
 'J110':('SWITCH',{}),
 'J106':('ADD-ON',{'1':'5V','2':'GND','3':'3V3','4':'TX','5':'RX','6':'EN','7':'STAT','8':'AUX'}),
}
NAMES={'J103':'USB','J12':'SAT/GPS ANT','J14':'ANT ALT','U112':'LORA','A2':'IRIDIUM 9603N','BT1':'GPS BACKUP +','SW102':'BOOT','D6':'GPS','D108':'STATUS',
       'LS101':'BUZZER','J111':'QWIIC I2C','JP106':'BUZZ 3V3/5V','JP101':'NO SLEEP','JP102':'BKUP BYPASS','JP103':'USB SENSE','JP104':'WDT','JP105':'MAXB 5V/3V3','JP110':'SW BYPASS'}
TITLE=['SIMB3 MAIN BOARD V6.0','CRYOSPHERE INNOVATION']
# ---------------- occupancy grids ----------------
def inside(poly,x,y):
    c=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def onboard(x,y):
    for p in OUT['polys']:
        if inside(p['outer'],x,y) and not any(inside(h,x,y) for h in p['holes']): return True
    return False
base=bytearray(nx*ny)
for j in range(ny):
    y=(j+0.5)*RES
    for i in range(nx):
        if not onboard((i+0.5)*RES,y): base[j*nx+i]=1
def grow(g,n):          # block everything within n cells of a blocked cell (edge margin)
    for _ in range(n):
        s=bytes(g)
        for j in range(1,ny-1):
            r=j*nx
            for i in range(1,nx-1):
                if not s[r+i] and (s[r+i-1] or s[r+i+1] or s[r+i-nx] or s[r+i+nx]): g[r+i]=1
grow(base,2)
occ={'F':bytearray(base),'B':bytearray(base)}
def block(side,x0,y0,x1,y1,m=0.0):
    g=occ[side]; a=max(0,int((x0-m)/RES)); c=min(nx,int(math.ceil((x1+m)/RES))); bb=max(0,int((y0-m)/RES)); d=min(ny,int(math.ceil((y1+m)/RES)))
    for j in range(bb,d): g[j*nx+a:j*nx+c]=b'\x01'*max(0,c-a)
def free(side,x0,y0,x1,y1):
    g=occ[side]; a=int(x0/RES); c=int(math.ceil(x1/RES)); bb=int(y0/RES); d=int(math.ceil(y1/RES))
    if a<0 or bb<0 or c>nx or d>ny: return False
    z=bytes(c-a)
    for j in range(bb,d):
        if g[j*nx+a:j*nx+c]!=z: return False
    return True
def padbox(p):
    """pad extent from its position and size (GetBoundingBox is wrong for some custom-shaped pads)"""
    c=p.GetPosition(); sx,sy=p.GetSize().x,p.GetSize().y; a=math.radians(p.GetOrientationDegrees())
    if abs(math.sin(a))>0.7: sx,sy=sy,sx
    return c.x-sx//2,c.y-sy//2,c.x+sx//2,c.y+sy//2
def fbox(f):
    f.BuildCourtyardCaches()
    cy=f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd); bb=cy.BBox()
    if cy.OutlineCount(): L,T,R,B=bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()
    else:
        g=f.GetBoundingBox(False,False)                        # no closed courtyard (EasyEDA footprints): drawn outline
        if g.GetWidth()<MM(40) and g.GetHeight()<MM(40): L,T,R,B=g.GetLeft(),g.GetTop(),g.GetRight(),g.GetBottom()
        else: c=f.GetPosition(); L,T,R,B=c.x,c.y,c.x,c.y      # outline is corrupt (the U.FL footprint): pads only, plus a body margin below
    for p in f.Pads():
        l,t_,r,bt=padbox(p); L=min(L,l); T=min(T,t_); R=max(R,r); B=max(B,bt)
    if not cy.OutlineCount(): L-=MM(0.3); T-=MM(0.3); R+=MM(0.3); B+=MM(0.3)
    return mm(L)-OX,mm(T)-OY,mm(R)-OX,mm(B)-OY
FP={f.GetReference():f for f in b.GetFootprints()}; BOX={r:fbox(f) for r,f in FP.items()}; SIDE={r:('B' if f.IsFlipped() else 'F') for r,f in FP.items()}
for r,f in FP.items():
    block(SIDE[r],*BOX[r],m=0.1)
    for g in f.GraphicalItems():                 # the part's own silkscreen marks (pin-1 dots and the like) outside its courtyard
        if g.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS):
            q=g.GetBoundingBox()
            if q.GetWidth()<MM(2.5) and q.GetHeight()<MM(2.5) and r not in CONN: block(SIDE[r],mm(q.GetLeft())-OX,mm(q.GetTop())-OY,mm(q.GetRight())-OX,mm(q.GetBottom())-OY,m=0.1)
    for p in f.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH):
            l,t_,r,bt=padbox(p)
            for s in 'FB': block(s,mm(l)-OX,mm(t_)-OY,mm(r)-OX,mm(bt)-OY,m=0.25)
block('F',71.6,7.0,90.2,16.2)                      # ESP32 antenna keep-out: no ink
# ---------------- text helpers ----------------
def tsize(s,h):
    """width, height in mm of a (possibly multi-line) stroke-font text of height h (measured from KiCad's font: about 0.95 h per character)"""
    lines=s.split('\n'); return max(len(l) for l in lines)*h*0.95+0.15, len(lines)*h*1.62-0.5*h
def spot(side,w,h,tx,ty,rmax,step=0.4,angles=(0,90),pref=None):
    """nearest free centre for a w x h text to (tx,ty). Returns (x,y,angle) or None"""
    best=None; n=int(rmax/step)
    for ang in angles:
        ww,hh=(w,h) if ang==0 else (h,w)
        for dj in range(-n,n+1):
            for di in range(-n,n+1):
                x=tx+di*step; y=ty+dj*step; d=math.hypot(di,dj)*step+(0.3 if ang else 0)
                if pref: d+=pref(x,y,ang)
                if d>rmax or (best and d>=best[0]): continue
                if free(side,x-ww/2,y-hh/2,x+ww/2,y+hh/2): best=(d,x,y,ang)
    return best and best[1:]
texts=[]
def put(side,s,x,y,ang,h,thick=0.15):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.B_SilkS if side=='B' else pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(h),MM(h))); t.SetTextThickness(MM(thick)); t.SetPosition(pcbnew.VECTOR2I(MM(OX+x),MM(OY+y)))
    t.SetTextAngleDegrees(ang); t.SetMirrored(side=='B'); b.Add(t)
    w,hh=tsize(s,h); ww,hh=(w,hh) if ang==0 else (hh,w); block(side,x-ww/2,y-hh/2,x+ww/2,y+hh/2,m=0.15); texts.append(s)
rep=dict(labels=[],label_failed=[],ref_shown=0,ref_hidden=[])
def label(ref,s,h=1.0,rmax=9.0,at=None,angles=(0,90)):
    side=SIDE[ref]; x0,y0,x1,y1=BOX[ref]; cx,cy=at or ((x0+x1)/2,(y0+y1)/2); w,hh=tsize(s,h)
    for hh_ in ((h,0.85) if h>0.85 else (h,)):               # try the full size, then a slightly smaller one
        w,hh=tsize(s,hh_); p=spot(side,w,hh,cx,cy,rmax+max(x1-x0,y1-y0)/2,angles=angles)
        if p: put(side,s,p[0],p[1],p[2],hh_); rep['labels'].append((ref,s)); return True
    if rmax<16: return label(ref,s,h=min(h,0.85),rmax=18.0,at=at,angles=angles)      # nothing close by: look further out
    rep['label_failed'].append((ref,s)); return False
# ---------------- 1. functional labels ----------------
_later=[]
for ref,(title,pins) in CONN.items():
    if ref not in FP: continue
    f=FP[ref]; side=SIDE[ref]; x0,y0,x1,y1=BOX[ref]; ok=bool(pins); plan=[]
    pp={p.GetNumber():(mm(p.GetPosition().x)-OX,mm(p.GetPosition().y)-OY) for p in f.Pads()}
    ys={round(v[1],1) for v in pp.values()}; vertical=len(ys)>1          # pins run along Y: labels sit left or right of the body
    for sgn,ph,turned in [(sg,hh_,tu) for hh_,tu in ((1.0,False),(0.8,True)) for sg in ((1,-1) if ref=='J106' else (None,))]:
        plan=[]; ok=bool(pins)
        for n,s in pins.items():
            w,hh=tsize(s,ph); px,py=pp[n]
            if turned: w,hh=hh,w                          # text runs along the row of pins
            if vertical:
                # the side away from the wire opening: whichever side of the body the pins are nearer to
                d=sgn if sgn else (-1 if (px-x0)<(x1-px) else 1)
                x=(x0-0.3-w/2) if d<0 else (x1+0.3+w/2); c=(x,py,90 if turned else 0,w,hh)
            else:
                d=sgn if sgn else (-1 if (py-y0)<(y1-py) else 1)
                y=(y0-0.3-hh/2) if d<0 else (y1+0.3+hh/2); c=(px,y,0 if turned else 90,w,hh) if turned else (px,(y0-0.3-w/2) if d<0 else (y1+0.3+w/2),90,hh,w)
            if not free(side,c[0]-c[3]/2,c[1]-c[4]/2,c[0]+c[3]/2,c[1]+c[4]/2): ok=False; break
            plan.append((s,c))
        if ok: break
    if ok:
        for s,c in plan: put(side,s,c[0],c[1],c[2],ph)
    _later.append((ref,title,pins,ok))
# the three front terminals get their names in one column behind the pin labels, all reading the same way
ALIGN=[r for r in ('J104','J105','J110') if r in FP and SIDE[r]=='F']
_col=min(BOX[r][0] for r in ALIGN)-2.2 if ALIGN else None
for ref,title,pins,ok in _later:                 # names go on after every connector's pin labels, so a name never takes a pin label's place
    if ref in ALIGN:
        x0,y0,x1,y1=BOX[ref]; done=False
        for h in (1.0,0.9,0.8):
            w,hh=tsize(title,h)
            if w<=(y1-y0)+0.3 and free('F',_col-hh/2,(y0+y1)/2-w/2,_col+hh/2,(y0+y1)/2+w/2):
                put('F',title,_col,(y0+y1)/2,90,h); rep['labels'].append((ref,title)); done=True; break
        if done: continue
    if ok or not pins: label(ref,title,h=1.0)
    else:                                        # no room beside the pins: a legend block close by, pins numbered
        label(ref,title+'\n'+'\n'.join('%s %s'%(n,s) for n,s in pins.items()),h=0.9,rmax=14.0,angles=(0,))
for ref,f in FP.items():
    v=f.GetValue()
    if ref in NAMES: label(ref,NAMES[ref],h=1.0 if (ref[0] in 'SAUL' or re.match(r'J\d',ref)) else 0.8)
    elif re.match(r'JP\d',ref): label(ref,v.upper(),h=0.8)
    elif re.match(r'SW\d',ref): label(ref,v.upper(),h=1.0)
    elif re.match(r'D(2|3)$',ref): label(ref,v.upper(),h=0.8)
    elif re.match(r'TP\d',ref): label(ref,v.upper(),h=0.8,rmax=6.0)
# board name: short form on the tongue (the only clear strip on top), full title on the back
for side,lines,(tx,ty),h0 in (('F',['SIMB3 MAIN V6.0'],(16.5,46.5),1.2),('B',TITLE,(50.0,22.0),1.3)):
    for i,s in enumerate(lines):
        h=h0 if i==0 else 0.9; w,hh=tsize(s,h); p=spot(side,w,hh,tx,ty+i*2.2,40.0,step=0.6,angles=(0,))
        if p: put(side,s,p[0],p[1],0,h,0.2 if i==0 else 0.15)
        else: rep['label_failed'].append(('title',s))
# ---------------- 2. reference designators ----------------
labelled_tp={r for r,_ in rep['labels'] if r.startswith('TP')}
order=sorted(FP,key=lambda r:(-(BOX[r][2]-BOX[r][0])*(BOX[r][3]-BOX[r][1])))
for ref in order:
    f=FP[ref]; t=f.Reference(); side=SIDE[ref]; h=0.8
    t.SetTextSize(pcbnew.VECTOR2I(MM(h),MM(h))); t.SetTextThickness(MM(0.13)); t.SetLayer(pcbnew.B_SilkS if side=='B' else pcbnew.F_SilkS)
    if ref in labelled_tp or re.match(r'H\d',ref):        # the net name is more use than "TP107"; mounting holes need no name
        t.SetVisible(False); continue
    x0,y0,x1,y1=BOX[ref]; cx,cy=(x0+x1)/2,(y0+y1)/2; w,hh=tsize(ref,h)
    reach=max(x1-x0,y1-y0)/2+w/2+1.2
    p=spot(side,w,hh,cx,cy,reach,step=0.2 if reach<6 else 0.4)
    if p:
        t.SetPosition(pcbnew.VECTOR2I(MM(OX+p[0]),MM(OY+p[1]))); t.SetTextAngleDegrees(p[2]); t.SetVisible(True)
        ww,h2=(w,hh) if p[2]==0 else (hh,w); block(side,p[0]-ww/2,p[1]-h2/2,p[0]+ww/2,p[1]+h2/2,m=0.12); rep['ref_shown']+=1
    else:
        t.SetVisible(False); rep['ref_hidden'].append(ref)
    f.Value().SetVisible(False) if f.Value().GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS) else None
pcbnew.SaveBoard(sys.argv[1],b)
if len(sys.argv)>3: json.dump(rep,open(sys.argv[3],'w'),indent=0)
print('labels',len(rep['labels']),'failed',rep['label_failed'],'refs shown',rep['ref_shown'],'hidden',len(rep['ref_hidden']))
