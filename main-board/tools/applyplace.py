"""Apply a placement JSON to the board (KiCad Python) and draw the outline. Usage: applyplace.py in.kicad_pcb place.json out.kicad_pcb"""
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); P=json.load(open(sys.argv[2])); OX,OY=100.0,100.0; MM=pcbnew.FromMM
for f in b.GetFootprints():
    p=P['parts'].get(f.GetReference())
    if not p: print('no placement for',f.GetReference()); continue
    if (p['side']=='B')!=f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(p['rot']); f.SetPosition(pcbnew.VECTOR2I(MM(OX+p['x']),MM(OY+p['y'])))
import os
# stand-in 3D models for footprints whose library has none (simple blocks), and the u-blox model from the owner's library
STANDIN={'Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad':('${KIPRJMOD}/lib/easyeda/easyeda.3dshapes/DFN-4_L1.5-W1.5-P0.8.step',(0,0,0),(0,0,0)),'L_Changjiang_FXL0630':('${KIPRJMOD}/lib/easyeda/easyeda.3dshapes/IND-SMD_L7.3-W6.8-H3.0.step',(0,0,1.55),(0,0,0)),
 'L_Changjiang_FXL0420':('${KIPRJMOD}/lib/easyeda/easyeda.3dshapes/IND-SMD_L4.2-W4.4-H2.0.step',(0,0,0),(0,0,0)),'SW_Push_1P1T_XKB_TS-1187A':('${KIPRJMOD}/lib/easyeda/easyeda.3dshapes/SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5.step',(0,0,0),(0,0,0)),
 'ublox_MAX':(os.path.expanduser('~/Dropbox/KiCad/3DModels/MAX-M10S-00B.step'),(0,0,0),(-90,0,0))}
for f in b.GetFootprints():
    k=str(f.GetFPID().GetLibItemName())
    if k in STANDIN:
        fn,off,rot=STANDIN[k]; m=pcbnew.FP_3DMODEL(); m.m_Filename=fn
        m.m_Offset=pcbnew.VECTOR3D(*off); m.m_Rotation=pcbnew.VECTOR3D(*rot); m.m_Scale=pcbnew.VECTOR3D(1,1,1)
        f.Models().clear(); f.Models().push_back(m)
O=json.load(open(os.path.join(os.path.dirname(sys.argv[2]),'outline.json')))
for poly in O['polys']:
    for ring in [poly['outer']]+poly['holes']:
        n=len(ring)
        for i in range(n):
            x1,y1=ring[i]; x2,y2=ring[(i+1)%n]
            s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(MM(OX+x1),MM(OY+y1))); s.SetEnd(pcbnew.VECTOR2I(MM(OX+x2),MM(OY+y2)))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
pcbnew.SaveBoard(sys.argv[3],b)
out={}
for f in b.GetFootprints():
    cy=f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd); bb=cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False,False)
    out[f.GetReference()]=[pcbnew.ToMM(bb.GetLeft())-OX,pcbnew.ToMM(bb.GetTop())-OY,pcbnew.ToMM(bb.GetRight())-OX,pcbnew.ToMM(bb.GetBottom())-OY]
json.dump(out,open(sys.argv[2].replace('.json','-readback.json'),'w'))
