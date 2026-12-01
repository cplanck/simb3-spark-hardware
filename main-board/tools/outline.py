"""Board outline for V6.0 from the head pocket (KiCad Python). Usage: outline.py mech/head-pocket-outline.json build/outline.json
Board frame: X = pocket length axis + 30 mm (tube end at X about 25, switch end at larger X), Y = pocket width axis + 42 mm.
All the choices that shape the board are the constants below."""
import pcbnew,sys,json
src,out=sys.argv[1:3]; MM=pcbnew.FromMM; mm=pcbnew.ToMM
WALL_GAP=1.0                 # clearance between board edge and the pocket wall / lid posts
X_TUBE_END=-4.7+30           # board starts 1 mm inside the tube-end wall
X_FAR_END=92.5+30            # board runs past the switch to just short of the round opening; the second pair of lid posts is notched out
SWITCH_WINDOW=False          # 2026-11-17: the board is raised to sit above the panel switch, so no window is cut (Cameron)
SWITCH=(63.5+30,-13.7+42,83.3+30,13.7+42)   # window for the panel switch: its floor opening plus 1 mm all round
CABLE=(4.5+30,0+42,14.5+30,20+42)           # cut-out for the wires coming up from the tube; terminals sit on both sides of it
TONGUE=(-27+30,-8+42,-4.6+30,8+42)         # sensor tongue through the tube-end wall
FILLET_IN=1.0; FILLET_OUT=1.5 # corner radii, mm (inside corners also suit the board maker's 1 mm router bit)
def rect(x0,y0,x1,y1):
    p=pcbnew.SHAPE_POLY_SET(); p.NewOutline()
    for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)): p.Append(MM(x),MM(y))
    return p
d=json.load(open(src)); o=[w for w in d['pocket_floor']['wires'] if w['outer']][0]['pts']
ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
for px,py in o: ps.Append(MM(py+30),MM(px+42))
# the floor face stops at the opening into the tube; the board may cover it, so fill that area back in.
# Near the tube end the pocket wall is an arc of radius 41.53 about the tube axis, then straight tapering walls.
import math
def poly(pts):
    q=pcbnew.SHAPE_POLY_SET(); q.NewOutline()
    for px,py in pts: q.Append(MM(py+30),MM(px+42))
    return q
ps.BooleanAdd(poly([(41.53*math.sin(2*math.pi*k/180),41.53*math.cos(2*math.pi*k/180)) for k in range(180)]))
ps.BooleanAdd(poly([(-41.2,5.0),(41.2,5.0),(39.8,16.6),(-39.8,16.6)]))
# close hairline gaps between the model's own edges and the filler, then pull back from the wall
ps.Simplify(); ps.Inflate(MM(0.6),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,MM(0.01)); ps.Simplify(); ps.Fracture() if False else None
ps.Deflate(MM(0.6),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,MM(0.01))
ps.Simplify(); ps.Deflate(MM(WALL_GAP),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,MM(0.01))
ps.BooleanIntersection(rect(X_TUBE_END,-10,X_FAR_END,100))
if SWITCH_WINDOW: ps.BooleanSubtract(rect(*SWITCH))
ps.BooleanSubtract(rect(*CABLE)); ps.BooleanAdd(rect(*TONGUE)); ps.Simplify()
# soften every corner: inside corners (window, cut-out, tongue root, notches) get FILLET_IN, outside corners get FILLET_OUT.
# Closing (grow then shrink) rounds inside corners without moving straight edges; opening (shrink then grow) does the same for outside corners.
R=pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS
ps.Inflate(MM(FILLET_IN),R,MM(0.005)); ps.Deflate(MM(FILLET_IN),R,MM(0.005)); ps.Simplify()
ps.Deflate(MM(FILLET_OUT),R,MM(0.005)); ps.Inflate(MM(FILLET_OUT),R,MM(0.005)); ps.Simplify()
def clean(pts):
    o=[]
    for p in pts:
        if not o or abs(p[0]-o[-1][0])+abs(p[1]-o[-1][1])>0.02: o.append(p)
    if len(o)>1 and abs(o[0][0]-o[-1][0])+abs(o[0][1]-o[-1][1])<=0.02: o.pop()
    return o
polys=[]
for i in range(ps.OutlineCount()):
    ol=ps.Outline(i); outer=clean([(mm(ol.CPoint(k).x),mm(ol.CPoint(k).y)) for k in range(ol.PointCount())])
    holes=[]
    for h in range(ps.HoleCount(i)):
        hl=ps.Hole(i,h); holes.append(clean([(mm(hl.CPoint(k).x),mm(hl.CPoint(k).y)) for k in range(hl.PointCount())]))
    polys.append(dict(outer=outer,holes=holes))
bb=ps.BBox(); area=sum(abs(ps.Outline(i).Area()) for i in range(ps.OutlineCount()))-sum(abs(ps.Hole(i,h).Area()) for i in range(ps.OutlineCount()) for h in range(ps.HoleCount(i)))
json.dump(dict(polys=polys,bbox=[mm(bb.GetLeft()),mm(bb.GetTop()),mm(bb.GetRight()),mm(bb.GetBottom())],area_mm2=area/1e12),open(out,'w'))
print('outlines',len(polys),'holes',[len(p['holes']) for p in polys],'bbox',[round(mm(v),1) for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())],'area mm2',round(area/1e12))
