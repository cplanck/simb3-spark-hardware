"""Dump footprint courtyard boxes in footprint-local coordinates (rotation 0, front side) as JSON. Usage: fpinfo.py board out.json"""
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; out={}
for f in b.GetFootprints():
    g=pcbnew.Cast_to_FOOTPRINT(f.Duplicate()) if hasattr(pcbnew,'Cast_to_FOOTPRINT') else f.Duplicate()
    side='B' if f.IsFlipped() else 'F'
    if g.IsFlipped(): g.Flip(g.GetPosition(),False)
    g.SetOrientationDegrees(0); p=g.GetPosition()
    cy=g.GetCourtyard(pcbnew.F_CrtYd); bb=cy.BBox() if cy.OutlineCount() else g.GetBoundingBox(False,False)
    # downloaded footprints often have a courtyard that does not cover the pads: grow the box to include every pad plus 0.25 mm
    L,T,R,B=bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom(); M=pcbnew.FromMM(0.25)
    for pd in g.Pads():
        pb=pd.GetBoundingBox(); L=min(L,pb.GetLeft()-M); T=min(T,pb.GetTop()-M); R=max(R,pb.GetRight()+M); B=max(B,pb.GetBottom()+M)
    pads=[]
    for pd in g.Pads():
        c=pd.GetPosition(); pads.append(dict(n=pd.GetNumber(),x=mm(c.x-p.x),y=mm(c.y-p.y),net=pd.GetNetname(),th=pd.GetAttribute()==pcbnew.PAD_ATTRIB_PTH,npth=pd.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH,d=mm(pd.GetDrillSizeX())))
    out[f.GetReference()]=dict(val=f.GetValue(),fp=str(f.GetFPID().GetLibItemName()),side=side,
        box=[mm(L-p.x),mm(T-p.y),mm(R-p.x),mm(B-p.y)],pads=pads,
        th=any(x['th'] for x in pads),x=mm(f.GetPosition().x),y=mm(f.GetPosition().y),rot=f.GetOrientationDegrees(),has_cy=cy.OutlineCount()>0)
json.dump(out,open(sys.argv[2],'w'))
