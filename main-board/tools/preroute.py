"""Copper laid by rule before the autorouter runs (KiCad Python). Usage: preroute.py board.kicad_pcb
Run route4.sh with KEEP_TRACKS=1 so this copper is kept and treated as fixed.

USB-C receptacle J103 (TYPE-C-31-M-06, two rows of 0.28 mm pads at 0.5 mm pitch, rows 1.5 mm apart). The router cannot
escape these rows reliably, so the short connections that every USB 2.0 layout of this connector needs are drawn here:
  - VBUS: A4 to B9 and A9 to B4, which face each other across the gap between the rows;
  - D-:  A7 to B7, a short diagonal through the gap between the rows (0.19 mm clear of the D+ pads);
  - D+:  A6 and B6 each get a via just outside their row, joined by one track on the back, under the connector;
  - the two VBUS pairs are joined by a loop above the A row; CC1 (inside that loop) gets a via; CC2 and D- get a stub out;
  - a keep-out square round each locating-peg hole.
Positions are worked out from the pads themselves, so the footprint can sit anywhere at any rotation."""
import pcbnew,sys
MM=pcbnew.FromMM; b=pcbnew.LoadBoard(sys.argv[1])
f=b.FindFootprintByReference('J103')
P={}
for p in f.Pads():
    if p.GetNumber() and p.GetNumber() not in P: P[p.GetNumber()]=p
def xy(p): c=p.GetPosition(); return (c.x,c.y)
a4,a5,b9=xy(P['A4']),xy(P['A5']),xy(P['B9'])
ex=((a5[0]-a4[0])/0.5,(a5[1]-a4[1])/0.5)            # one local mm along the row, in board units
ey=((b9[0]-a4[0])/1.5,(b9[1]-a4[1])/1.5)            # one local mm from the A row toward the B row
def pt(lx,ly): return pcbnew.VECTOR2I(int(round(a4[0]+(lx+1.25)*ex[0]+(ly+0.75)*ey[0])),int(round(a4[1]+(lx+1.25)*ex[1]+(ly+0.75)*ey[1])))
FRONT=f.GetLayer(); BACK=pcbnew.B_Cu if FRONT==pcbnew.F_Cu else pcbnew.F_Cu
n=0
def track(net,pts,w,layer=None):
    global n
    for p,q in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pt(*p)); t.SetEnd(pt(*q)); t.SetWidth(MM(w)); t.SetLayer(FRONT if layer is None else layer); t.SetNet(net); b.Add(t); n+=1
def via(net,p,d=0.45,drill=0.3):
    global n
    v=pcbnew.PCB_VIA(b); v.SetPosition(pt(*p))
    try: v.SetWidth(pcbnew.F_Cu,MM(d))
    except TypeError: v.SetWidth(MM(d))
    v.SetDrill(MM(drill)); v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); v.SetNet(net); b.Add(v); n+=1
net=lambda k:P[k].GetNet()
A=-0.75; B=0.75                                      # local y of the two rows
# VBUS: facing pads joined across the gap, and a stub out of the A row from each
track(net('A4'),[(-1.25,A),(-1.25,B)],0.25); track(net('A9'),[(1.25,A),(1.25,B)],0.25)
# ... and the two halves joined by a loop above the A row, so VBUS is one piece of copper for the router to reach
track(net('A4'),[(-1.25,A),(-1.25,-3.4),(1.25,-3.4),(1.25,A)],0.25)
# D-: A7 (x +0.25) to B7 (x -0.25) diagonally through the gap, then out of the B row
track(net('A7'),[(0.25,A),(0.25,-0.275),(-0.25,0.275),(-0.25,B),(-0.25,2.9)],0.15)
# D+: a via outside each row, joined on the back
track(net('A6'),[(-0.25,A),(-0.25,-2.1)],0.2); via(net('A6'),(-0.25,-2.1))
track(net('B6'),[(0.25,B),(0.25,2.1)],0.2); via(net('B6'),(0.25,2.1))
track(net('A6'),[(-0.25,-2.1),(0.25,2.1)],0.2,BACK)
# CC1 and CC2: straight out
track(net('A5'),[(-0.75,A),(-0.75,-2.85)],0.2); via(net('A5'),(-0.75,-2.85))     # CC1 sits inside the VBUS loop: it leaves on the back
track(net('B5'),[(0.75,B),(0.75,2.9)],0.2)
# keep-outs round the two locating-peg holes, so no track or via lands within 0.3 mm of them
for p in f.Pads():
    if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
        c=p.GetPosition(); h=p.GetDrillSize().x//2+MM(0.32)
        z=pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        try: z.SetDoNotAllowZoneFills(False)
        except AttributeError: z.SetDoNotAllowCopperPour(False)
        ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls); z.SetZoneName('USB-C peg keep-out')
        o=z.Outline(); o.NewOutline()
        for dx,dy in ((-h,-h),(h,-h),(h,h),(-h,h)): o.Append(c.x+dx,c.y+dy)
        b.Add(z)
assert net('A6').GetNetname()==net('B6').GetNetname() and net('A7').GetNetname()==net('B7').GetNetname() and net('A4').GetNetname()==net('B9').GetNetname()==net('A9').GetNetname()==net('B4').GetNetname()
# ---------------------------------------------------------------------------------------------------------------------
# Antenna traces: 50 ohm microstrip on the top layer over the ground plane on In1.Cu.
# Width 0.35 mm for JLCPCB's standard 1.6 mm four-layer stack-up JLC04161H-7628 (0.21 mm prepreg between the top layer and
# In1, dielectric constant about 4.4): Z0 = 87/sqrt(er+1.41) * ln(5.98 h / (0.8 w + t)) gives 50 ohm at w = 0.35 mm.
# CONFIRM the stack-up on the order page: with the thinner 3313 prepreg option the width would be about 0.17 mm.
# Each trace is found by a small shortest-path search on a 0.05 mm grid that keeps 0.25 mm from every other pad and hole.
import heapq,math
RF_W=0.35; RF_CLR=0.25; G=0.05
def rf_route(net_name):
    pads=sorted((p for f_ in b.GetFootprints() for p in f_.Pads() if p.GetNetname()==net_name),key=lambda p:(p.GetParentFootprint().GetReference(),p.GetNumber()))   # same start and end every run
    if len(pads)!=2: print('RF net',net_name,'has',len(pads),'pads: not routed'); return
    (x1,y1),(x2,y2)=[(pcbnew.ToMM(p.GetPosition().x),pcbnew.ToMM(p.GetPosition().y)) for p in pads]
    X0,Y0=min(x1,x2)-6,min(y1,y2)-6; nx_=int((abs(x1-x2)+12)/G); ny_=int((abs(y1-y2)+12)/G)
    blk=bytearray(nx_*ny_); hard=bytearray(nx_*ny_)      # blk: preferred spacing (may be squeezed beside the end pads); hard: never crossed
    def box(xa,ya,xb,yb,g_=None):
        g_=blk if g_ is None else g_
        a=max(0,int((xa-X0)/G)); c=min(nx_,int(math.ceil((xb-X0)/G))); bb=max(0,int((ya-Y0)/G)); d=min(ny_,int(math.ceil((yb-Y0)/G)))
        for j in range(bb,d): g_[j*nx_+a:j*nx_+c]=b'\x01'*max(0,c-a)
    m=RF_W/2+RF_CLR; mh=RF_W/2+0.14       # 0.14 mm: just above the board's 0.125 mm clearance rule
    for f_ in b.GetFootprints():
        for p in f_.Pads():
            if p.GetNetname()==net_name: continue
            if not (p.IsOnLayer(pcbnew.F_Cu) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH)): continue
            c=p.GetPosition(); sx,sy=p.GetSize().x,p.GetSize().y; an=math.radians(p.GetOrientationDegrees())
            if abs(math.sin(an))>0.7: sx,sy=sy,sx
            cx,cy=pcbnew.ToMM(c.x),pcbnew.ToMM(c.y); hx,hy=pcbnew.ToMM(sx)/2+m,pcbnew.ToMM(sy)/2+m
            box(cx-hx,cy-hy,cx+hx,cy+hy); box(cx-hx+m-mh,cy-hy+m-mh,cx+hx-m+mh,cy+hy-m+mh,hard)
    for tr in b.GetTracks():                                   # copper already drawn (USB, earlier antenna traces)
        if tr.GetNetname()==net_name or not tr.IsOnLayer(pcbnew.F_Cu): continue
        if tr.GetClass()=='PCB_VIA':
            c=tr.GetPosition(); box(pcbnew.ToMM(c.x)-0.25-m,pcbnew.ToMM(c.y)-0.25-m,pcbnew.ToMM(c.x)+0.25+m,pcbnew.ToMM(c.y)+0.25+m); box(pcbnew.ToMM(c.x)-0.25-mh,pcbnew.ToMM(c.y)-0.25-mh,pcbnew.ToMM(c.x)+0.25+mh,pcbnew.ToMM(c.y)+0.25+mh,hard); continue
        s,e=tr.GetStart(),tr.GetEnd(); w=pcbnew.ToMM(tr.GetWidth())/2+m
        box(min(pcbnew.ToMM(s.x),pcbnew.ToMM(e.x))-w,min(pcbnew.ToMM(s.y),pcbnew.ToMM(e.y))-w,max(pcbnew.ToMM(s.x),pcbnew.ToMM(e.x))+w,max(pcbnew.ToMM(s.y),pcbnew.ToMM(e.y))+w)
        wh=w-m+mh; box(min(pcbnew.ToMM(s.x),pcbnew.ToMM(e.x))-wh,min(pcbnew.ToMM(s.y),pcbnew.ToMM(e.y))-wh,max(pcbnew.ToMM(s.x),pcbnew.ToMM(e.x))+wh,max(pcbnew.ToMM(s.y),pcbnew.ToMM(e.y))+wh,hard)
    edge=b.GetBoardEdgesBoundingBox()
    S=(int((x1-X0)/G),int((y1-Y0)/G)); T=(int((x2-X0)/G),int((y2-Y0)/G))
    for (i,j) in (S,T):                                         # the two end pads are entered through their own copper
        for dj in range(-12,13):
            for di in range(-12,13):
                if 0<=i+di<nx_ and 0<=j+dj<ny_ and abs(di)+abs(dj)<=10: pass
    def h(i,j): dx,dy=abs(i-T[0]),abs(j-T[1]); return (max(dx,dy)+0.4142*min(dx,dy))
    dist={S:0.0}; prev={}; pq=[(h(*S),0.0,S,(0,0))]; MOV=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
    near=lambda i,j,P: abs(i-P[0])<=14 and abs(j-P[1])<=14      # within 0.7 mm of an end pad's centre the pad's neighbours may crowd
    done=False
    while pq:
        f_,g_,(i,j),dr=heapq.heappop(pq)
        if (i,j)==T: done=True; break
        if g_>dist.get((i,j),1e18)+1e-9: continue
        for di,dj in MOV:
            a_,b_=i+di,j+dj
            if not (0<=a_<nx_ and 0<=b_<ny_): continue
            if hard[b_*nx_+a_]: continue                         # never over another net's copper or inside the rule clearance
            if blk[b_*nx_+a_] and not (near(a_,b_,S) or near(a_,b_,T)): continue
            c_=g_+(1.4142 if di and dj else 1.0)+(0.6 if (di,dj)!=dr else 0.0)+(40.0 if blk[b_*nx_+a_] else 0.0)
            if c_<dist.get((a_,b_),1e18)-1e-9: dist[(a_,b_)]=c_; prev[(a_,b_)]=((i,j),(di,dj)); heapq.heappush(pq,(c_+h(a_,b_),c_,(a_,b_),(di,dj)))
    if not done: print('RF net',net_name,': no path found, left unrouted'); return
    pts=[T]; cur=T
    while cur!=S: cur=prev[cur][0]; pts.append(cur)
    pts.reverse(); out=[pts[0]]
    for k in range(1,len(pts)-1):
        if (pts[k][0]-pts[k-1][0],pts[k][1]-pts[k-1][1])!=(pts[k+1][0]-pts[k][0],pts[k+1][1]-pts[k][1]): out.append(pts[k])
    out.append(pts[-1]); xy_=[(X0+i*G,Y0+j*G) for i,j in out]; xy_[0]=(x1,y1); xy_[-1]=(x2,y2); L=0.0
    for (ax,ay),(bx_,by_) in zip(xy_,xy_[1:]):
        tr=pcbnew.PCB_TRACK(b); tr.SetStart(pcbnew.VECTOR2I(MM(ax),MM(ay))); tr.SetEnd(pcbnew.VECTOR2I(MM(bx_),MM(by_))); tr.SetWidth(MM(RF_W)); tr.SetLayer(pcbnew.F_Cu); tr.SetNet(pads[0].GetNet()); b.Add(tr); L+=math.hypot(bx_-ax,by_-ay)
    print('antenna trace %-34s %.1f mm, %d segments, width %.2f mm'%(net_name,L,len(xy_)-1,RF_W))
for _n in ('/GNSS and antenna/RF_IN','/GNSS and antenna/RF_OUT_1','/GNSS and antenna/RF_OUT_2'): rf_route(_n)
pcbnew.SaveBoard(sys.argv[1],b)
print('pre-routed USB-C: %d tracks and vias (VBUS %s, D+ %s, D- %s)'%(n,net('A4').GetNetname(),net('A6').GetNetname(),net('A7').GetNetname()))
