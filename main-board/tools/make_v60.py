"""Build the SIMB3 main board V6.0 schematic (KiCad 9, hierarchical) from scratch and from the V5.2 sheets in ref-v5.2/.
Run from anywhere:  python3 tools/make_v60.py     It rewrites every .kicad_sch, the .kicad_pro and the generated
footprints in lib/buoy_node.pretty. Check the result with tools/check_v60.py (netlist, ERC, footprints, PDF, BOM).
Coordinates: new sheets are drawn on a 2.54 mm grid, written as g(x,y) in grid units; edits to carried-over sheets
use the millimetre positions of the existing drawing."""
import sys,os,shutil,uuid,json,copy,re
HERE=os.path.dirname(os.path.abspath(__file__)); PRJ=os.path.dirname(HERE); os.chdir(PRJ)
sys.path.insert(0,HERE)
import schlib
from schlib import *
from schlib import _wire,_eff,_on
NAME='simb3-main-board-pcb-v6.0'; REF='ref-v5.2/'; V52PCB='ref-v5.2/simb3-main-board-pcb-v5.2.kicad_pcb'
_n=[0]
def U():
    _n[0]+=1; return q(str(uuid.uuid5(uuid.NAMESPACE_DNS,'simb3-v60-%d'%_n[0])))
schlib.U=U                                   # deterministic ids: re-running gives the same files
Ed._pwr=20000
def uid(tag): return str(uuid.uuid5(uuid.NAMESPACE_DNS,'simb3-v60-'+tag))
ROOT_UUID=uid('root')
G=2.54
def g(x,y): return P(x*G,y*G)
def mv(p,dx=0,dy=0): return P(p[0]+dx*G,p[1]+dy*G)

# ---------------------------------------------------------------- parts data
R0603='Resistor_SMD:R_0603_1608Metric'; C0603='Capacitor_SMD:C_0603_1608Metric'; C1206='Capacitor_SMD:C_1206_3216Metric'
SOT23='Package_TO_SOT_SMD:SOT-23'; SOT236='Package_TO_SOT_SMD:SOT-23-6'
TPAD='TestPoint:TestPoint_Pad_D1.5mm'
RL={'0':'C21189','1':'C22936','10':'C22859','100':'C22775','330':'C23138','510':'C23193','1k':'C21190','1.5k':'C22843','2.2k':'C4190',
    '3.3k':'C22978','4.7k':'C23162','5.1k':'C23186','10k':'C25804','20k':'C4184','22k':'C31850','33k':'C4216','51k':'C23196','56k':'C23206',
    '100k':'C25803','120k':'C25808','124k':'C22788','470k':'C23178','1M':'C22935','4.7M':'C23163','10M':'C7250'}
CL={'100nF':'C14663','1uF':'C15849','10pF':'C1634','10uF':'C13585','22uF':'C12891'}
KIND={ # lib, symbol, footprint, reference prefix, LCSC (or a value->LCSC table)
 'R':('Device','R_US',R0603,'R',RL), 'C':('Device','C',C0603,'C',CL), 'C12':('Device','C',C1206,'C',CL), 'C04':('Device','C','Capacitor_SMD:C_0402_1005Metric','C','C1523'),
 'R2512':('Device','R_US','Resistor_SMD:R_2512_6332Metric','R','C500741'),
 'R1206':('Device','R_US','Resistor_SMD:R_1206_3216Metric','R',None),
 'L4':('Device','L','Inductor_SMD:L_Changjiang_FXL0420','L','C177242'), 'L6':('Device','L','Inductor_SMD:L_Changjiang_FXL0630','L','C167223'),
 'FB':('Device','FerriteBead','Inductor_SMD:L_1206_3216Metric','FB','C74090'),
 'CP':('Device','C_Polarized','Capacitor_SMD:CP_Elec_6.3x7.7','C','C46550459'),
 'PMEG':('Device','D_Schottky','Diode_SMD:D_SOD-128','D','C2908821'), 'B5819W':('Device','D_Schottky','Diode_SMD:D_SOD-123','D','C8598'),
 '1N5819WS':('Device','D_Schottky','Diode_SMD:D_SOD-323','D','C191023'), 'BAS70H':('Device','D_Schottky','Diode_SMD:D_SOD-123F','D','C426766'),
 'TVS':('Device','D_Zener','Diode_SMD:D_SMA','D','C148209'), '1N4148W':('Device','D','Diode_SMD:D_SOD-123','D','C81598'),
 'LED':('Device','LED','LED_SMD:LED_0603_1608Metric','D','C2286'),
 'JPO':('Jumper','SolderJumper_2_Open','Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm','JP',None),
 'JPB':('Jumper','SolderJumper_2_Bridged','Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm','JP',None),
 'SW':('Switch','SW_Push','buoy_node:SW_Push_1P1T_XKB_TS-1187A','SW','C318884'),
}
_cnt={}
def nref(prefix):
    _cnt[prefix]=_cnt.get(prefix,100)+1; return '%s%d'%(prefix,_cnt[prefix])
POWER=('GND','+3.3V','+5V','+12V')

# ---------------------------------------------------------------- sheet class
class Sh(Ed):
    def __init__(s,file,name,src=None,paper='A4'):
        s.name=name; s.file=file; s.uuid=uid('sheet-'+file)
        if src:
            txt=open(REF+src).read()
            if paper!='A4': txt=txt.replace('(paper "A4")','(paper "%s")'%paper,1)
            open(file,'w').write(txt)
        else:
            open(file,'w').write('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") (paper "%s") (lib_symbols) (embedded_fonts no))'%(uid('file-'+file),paper))
        Ed.__init__(s,file)
        tb=kid(s.r,'title_block')
        if tb: s.r.remove(tb)
        i=s.r.index(kid(s.r,'paper'))
        s.r.insert(i+1,['title_block',['title',q(name)],['rev',q('6.0')],['company',q('SIMB3 main board')]])
        s.proj=q(NAME); s.ipath=q('/%s/%s'%(ROOT_UUID,s.uuid))
        for x in s.symbols():                                        # carried-over symbols: point them at the new project
            ins=kid(x,'instances')
            if ins is not None: x.remove(ins)
            x.append(['instances',['project',s.proj,['path',s.ipath,['reference',q(pval(x,'Reference'))],['unit',kid(x,'unit')[1]]]]])
    def path_of(s): return s.proj,s.ipath
    # ---- placing
    def ic(s,lib,name,ref,val,fp,at,lcsc='',desc=None,rot=0,mirror=None,text='top',dnp=False,bom=True):
        sym=s.add_part(lib,name,ref,val,fp,at,None,rot=rot,props={'LCSC':lcsc},text=text)
        if mirror: sym.insert(3,['mirror',mirror])
        if text=='top' and len(s.pins(sym))>2: s.autotext(sym)
        if desc is not None: prop(sym,'Description')[2]=q(desc)
        if dnp: kid(sym,'dnp')[1]='yes'
        if dnp or not bom or lib=='Jumper': kid(sym,'in_bom')[1]='no'
        return ref
    def autotext(s,sym,dx=0,dy=0):
        """reference and value above the top left corner of an IC body"""
        pp=s.pins(sym); num=list(pp); xs=[pp[n][0][0] for n in num]; ys=[pp[n][0][1] for n in num]
        tops=[pp[n][0][1] for n in num if s.pinang(sym,n)==(0,-1)]; lefts=[pp[n][0][0] for n in num if s.pinang(sym,n)==(-1,0)]
        top=(min(tops)+2.54) if tops else min(ys)-2.54
        left=(min(lefts)+2.54) if lefts else min(xs)-2.54
        for name,off in (('Reference',-4.1),('Value',-1.7)):
            pr=prop(sym,name); pr[3]=['at',fnum(left+dx),fnum(top+off+dy),'0']; pr[4]=_eff('left')
    def p(s,ref,num): return s.pins(s.sym(ref))[num][0]
    def two(s,kind,val,pt,d,first='1',desc='',lcsc=None,ref=None,dnp=False,fp=None,text=None):
        """two-pin part with pin `first` at pt, the part running in direction d (grid direction). Returns (ref, far end)."""
        lib,name,fp0,pre,lc=KIND[kind]; fp=fp or fp0
        if lcsc is None: lcsc=(lc.get(val,'') if isinstance(lc,dict) else lc) or ''
        if isinstance(lc,dict) and not lcsc and not dnp: raise KeyError('no LCSC number for %s %s'%(kind,val))
        ref=ref or nref(pre); pt=P(*pt); lid=s.import_lib(lib,name)
        nums=[n for n,_,_,_,_ in s.libpins(lid,1)]; other=[n for n in nums if n!=first][0]
        for rot in (0,90,180,270):
            t=s.add_part(lib,name,'tmp','x','',(0,0),None,rot=rot); pp=s.pins(t); s.r.remove(t)
            a,b=pp[first][0],pp[other][0]; dd=(b[0]-a[0],b[1]-a[1]); n=abs(dd[0])+abs(dd[1])
            if (round(dd[0]/n),round(dd[1]/n))==d:
                c=P(pt[0]-a[0],pt[1]-a[1]); far=P(pt[0]+dd[0],pt[1]+dd[1]); break
        if text is None: text=(2.54,-1.27,2.54,1.27) if d[0]==0 else (-3.81,-3.81,-3.81,3.81)
        s.ic(lib,name,ref,val,fp,c,lcsc,desc or None,rot=rot,text=text,dnp=dnp)
        if rot==180 and d[0]==0:                                     # KiCad flips the justification with the symbol
            for nm in ('Reference','Value'): prop(s.sym(ref),nm)[4]=_eff('right')
        assert s.p(ref,first)==pt and s.p(ref,other)==far,(ref,s.p(ref,first),pt)
        return ref,far
    def hang(s,kind,val,pt,net='GND',up=False,L=0,**kw):
        """part hanging down (or standing up) from pt; its other end goes to `net` (None: left open for a wire)"""
        d=(0,-1) if up else (0,1); ref,far=s.two(kind,val,pt,d,**kw)
        if net: s.at(far,net,d,L)
        return far
    def ser(s,kind,val,pt,d=(1,0),**kw):
        ref,far=s.two(kind,val,pt,d,**kw); return far
    # ---- wiring
    def w(s,*pts):
        cur=None; mode='h'
        for p in pts:
            if p in('h','v'): mode=p; continue
            p=P(*p)
            if cur is not None and cur!=p:
                if cur[0]!=p[0] and cur[1]!=p[1]:
                    c=P(p[0],cur[1]) if mode=='h' else P(cur[0],p[1])
                    s.r.append(_wire(cur,c)); cur=c
                s.r.append(_wire(cur,p))
            cur=p; mode='h'
        return cur
    def at(s,pt,net,d=None,L=0):
        """end a net at pt: power symbol, 'G:' global label, 'H:' sheet label, 'NC', or a local label"""
        pt=P(*pt)
        if net=='NC': s.r.append(['no_connect',['at',fnum(pt[0]),fnum(pt[1])],['uuid',U()]]); return
        if d is None: d=(0,1) if net=='GND' else (0,-1) if net in POWER or net=='PWR_FLAG' else (1,0)
        if L: e=P(pt[0]+d[0]*L*G,pt[1]+d[1]*L*G); s.r.append(_wire(pt,e)); pt=e
        if net in POWER or net=='PWR_FLAG':
            s.add_power(pt,net,d)
            if net=='GND' and d==(0,-1): prop(s.r[-1],'Value')[3]=['at',fnum(pt[0]),fnum(pt[1]-3.81),'0']
        elif net.startswith('G:'): s.add_label(pt,net[2:],d,'global')
        elif net.startswith('H:'): s.add_hier(pt,net[2:],d)
        else: s.add_label(pt,net,d)
    def run(s,ref,num,n):
        a=s.p(ref,num); d=s.pinang(s.sym(ref),num); b=P(a[0]+d[0]*n*G,a[1]+d[1]*n*G); s.r.append(_wire(a,b)); return b
    def nc(s,ref,*nums):
        for n in nums: s.at(s.p(ref,n),'NC')
    def tp(s,pt,val,down=False,desc='Test pad'):
        ref=nref('TP'); text=(-2.54,6.35,-2.54,8.89) if down else (-2.54,-7.62,-2.54,-5.08)
        s.ic('Connector','TestPoint',ref,val,TPAD,pt,'',desc,rot=180 if down else 0,text=text,bom=False)
        assert s.p(ref,'1')==P(*pt); return ref
    def note(s,pt,txt,size=1.27):
        s.r.append(['text',q(txt),['exclude_from_sim','no'],['at',fnum(pt[0]),fnum(pt[1]),'0'],['effects',['font',['size',str(size),str(size)]],['justify','left','bottom']],['uuid',U()]])
    def gbox(s,x1,y1,x2,y2,title): s.box(x1*G,y1*G,x2*G,y2*G,title)
    def box_b(s,x1,y1,x2,y2,title):
        """dashed box with its title along the bottom edge"""
        s.box(x1,y1,x2,y2,title); kid(s.r[-1],'at')[2]=fnum(y2-1.9)
    # ---- label edits on carried-over sheets
    def labels(s,kind,name=None):
        return [l for l in kids(s.r,kind) if name is None or uq(l[1])==name]
    def rename(s,kind,old,new):
        n=0
        for l in s.labels(kind,old): l[1]=q(new); n+=1
        assert n,(s.file,kind,old); return n
    def lpt(s,l): a=kid(l,'at'); return P(a[1],a[2])
    def setprop(s,ref,name,val):
        x=s.sym(ref); p=prop(x,name)
        if p is None:
            a=kid(x,'at'); i=max(k for k,c in enumerate(x) if isinstance(c,list) and c[0]=='property')
            x.insert(i+1,['property',q(name),q(val),['at',a[1],a[2],'0'],_eff(None,True)])
        else:
            p[2]=q(val)
            if name in('Description','LCSC','Footprint'): p[4]=_eff(None,True)
    def rm_nc(s,pt):
        for n in list(kids(s.r,'no_connect')):
            if P(kid(n,'at')[1],kid(n,'at')[2])==P(*pt): s.r.remove(n)
    # ---- finishing
    def tees(s):
        """KiCad only joins a wire end to the middle of another wire if that wire is split there: split every wire at
        each wire end or pin that lies on it, then put a junction wherever three or more connections meet."""
        pinpts=set()
        for x in s.symbols():
            for pt,_,_ in s.pins(x).values(): pinpts.add(pt)
        while True:
            ws=s.wires(); ends=set(pinpts)
            for wv in ws: ends.update(s.wpts(wv))
            hit=False
            for wv in ws:
                sg=s.wpts(wv)
                if sg[0]==sg[1]: s.r.remove(wv); hit=True; continue
                inner=sorted([p for p in ends if _on(p,sg)],key=lambda p:abs(p[0]-sg[0][0])+abs(p[1]-sg[0][1]))
                if inner:
                    s.r.remove(wv); seq=[sg[0]]+inner+[sg[1]]
                    for a,b in zip(seq,seq[1:]): s.r.append(_wire(a,b))
                    hit=True
            if not hit: break
        seen=set()
        for wv in list(s.wires()):                                   # drop exact duplicates
            k=frozenset(s.wpts(wv))
            if k in seen: s.r.remove(wv)
            seen.add(k)
        cnt={}
        for wv in s.wires():
            for p in s.wpts(wv): cnt[p]=cnt.get(p,0)+1
        have={P(kid(j,'at')[1],kid(j,'at')[2]) for j in kids(s.r,'junction')}
        for p,n in cnt.items():
            if (n>=3 or (n>=2 and p in pinpts)) and p not in have: s.J(p)
    def finish(s,prune=True):
        s.tees()
        if prune: s.prune()
        u=[x for x in s.unconnected_pins()]
        if u: print('  %-22s pins with nothing attached: %s'%(s.file,' '.join('%s.%s(%s)'%x for x in u)))
        for k in ('sheet_instances','embedded_fonts'):
            n=kid(s.r,k)
            if n is not None: s.r.remove(n); s.r.append(n)
        s.save()

def mksym(s,name,pins,hw,hh,ref='U',desc=''):
    """box symbol in the sheet's own library. pins: (number,name,type,side,pos); side L/R/T/B; pos in grid units
    (downwards for L/R, rightwards for T/B). In the sheet a left pin ends at (cx-(hw+1), cy+pos)."""
    lid='v60:'+name
    if lid in s.libs: return lid
    def eff(hide=False): return _eff(None,hide)
    body=['symbol',q(name+'_0_1'),['rectangle',['start',fnum(-hw*G),fnum(hh*G)],['end',fnum(hw*G),fnum(-hh*G)],['stroke',['width','0.254'],['type','default']],['fill',['type','background']]]]
    ps=['symbol',q(name+'_1_1')]
    for num,nm,typ,side,pos in pins:
        if side=='L': x,y,a=-(hw+1)*G,-pos*G,0
        elif side=='R': x,y,a=(hw+1)*G,-pos*G,180
        elif side=='T': x,y,a=pos*G,(hh+1)*G,270
        else: x,y,a=pos*G,-(hh+1)*G,90
        ps.append(['pin',typ,'line',['at',fnum(x),fnum(y),str(a)],['length','2.54'],['name',q(nm),eff()],['number',q(num),eff()]])
    node=['symbol',q(lid),['pin_names',['offset','1.016']],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes'],
        ['property',q('Reference'),q(ref),['at','0','0','0'],eff()],['property',q('Value'),q(name),['at','0','0','0'],eff()],
        ['property',q('Footprint'),q(''),['at','0','0','0'],eff(True)],['property',q('Datasheet'),q(''),['at','0','0','0'],eff(True)],
        ['property',q('Description'),q(desc),['at','0','0','0'],eff(True)],body,ps,['embedded_fonts','no']]
    kid(s.r,'lib_symbols').append(node); s.libs[lid]=node; return lid

SHEETS=[]   # (file, name, Sh) in page order
def sheet(file,name,src=None,paper='A4'):
    s=Sh(file,name,src,paper); SHEETS.append(s); return s

# ---------------------------------------------------------------- footprints generated or carried into lib/buoy_node.pretty
FPDIR='lib/buoy_node.pretty/'
def fp_e22():
    rows=[(8.00,12,11),(6.73,13,10),(5.46,14,9),(4.19,15,8),(2.92,16,7),(1.65,17,6),(0.38,18,5),(-0.89,19,4),(-6.46,20,3),(-7.73,21,2),(-9.00,22,1)]
    o=['(footprint "E22-900M22S" (version 20241229) (generator "make_v60") (layer "F.Cu")',
       ' (descr "Ebyte E22-900M22S LoRa module, 14 x 20 mm, 22 castellated pads at 1.27 mm. LAND PATTERN UNVERIFIED: the datasheet gives the module pads only (0.9 x 0.8 mm on the underside); lands are 1.8 x 0.8 mm centred on the module edge. Check against a physical module before ordering.")',
       ' (tags "LoRa SX1262 Ebyte E22") (attr smd)',
       ' (property "Reference" "REF**" (at 0 -11.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
       ' (property "Value" "E22-900M22S" (at 0 11.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    def rect(layer,x,y,wd):
        return [' (fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))'%(a+(wd,layer)) for a in ((-x,-y,x,-y),(x,-y,x,y),(x,y,-x,y),(-x,y,-x,-y))]
    o+=rect('F.Fab',7,10,0.1)+rect('F.CrtYd',8.15,10.25,0.05)
    o+=[' (fp_line (start -7 -10.12) (end 7 -10.12) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',' (fp_line (start -7 10.12) (end 7 10.12) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
        ' (fp_circle (center 8.6 9) (end 8.75 9) (stroke (width 0.3) (type solid)) (fill no) (layer "F.SilkS"))']
    for y,l,r in rows:
        for x,n in ((-7.0,l),(7.0,r)):
            o.append(' (pad "%d" smd rect (at %g %g) (size 1.8 0.8) (layers "F.Cu" "F.Mask" "F.Paste"))'%(n,x,-y))
    o.append(')'); open(FPDIR+'E22-900M22S.kicad_mod','w').write('\n'.join(o)+'\n')
def fp_bmp581():
    pads=[(1,.25,-.7625,.30,.325),(2,-.25,-.7625,.30,.325),(3,-.7625,-.5,.325,.30),(4,-.7625,0,.325,.30),(5,-.7625,.5,.325,.30),
          (6,-.25,.7625,.30,.325),(7,.25,.7625,.30,.325),(8,.7625,.5,.325,.30),(9,.7625,0,.325,.30),(10,.7625,-.5,.325,.30)]
    o=['(footprint "Bosch_BMP581_LGA-10_2x2mm" (version 20241229) (generator "make_v60") (layer "F.Cu")',
       ' (descr "Bosch BMP581, LGA-10 2.0 x 2.0 mm. Lands from BST-BMP581-DS004 rev 1.13 figure 32 (read from the drawing, not from text): 0.30 x 0.325 mm, centres 0.7625 mm from the package centre, pin 1 at the top right seen from above, numbered counter-clockwise. UNVERIFIED against a part. No copper, vias or solder mask under the body.")',
       ' (tags "pressure sensor Bosch LGA") (attr smd)',
       ' (property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
       ' (property "Value" "BMP581" (at 0 2.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    for a in ((-1,-1,1,-1),(1,-1,1,1),(1,1,-1,1),(-1,1,-1,-1)):
        o.append(' (fp_line (start %g %g) (end %g %g) (stroke (width 0.1) (type solid)) (layer "F.Fab"))'%a)
        o.append(' (fp_line (start %g %g) (end %g %g) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))'%tuple(v*1.25 for v in a))
    o.append(' (fp_circle (center 1.45 -1.0) (end 1.55 -1.0) (stroke (width 0.2) (type solid)) (fill no) (layer "F.SilkS"))')
    for n,x,y,w_,h in pads:
        o.append(' (pad "%d" smd rect (at %g %g) (size %g %g) (layers "F.Cu" "F.Mask" "F.Paste"))'%(n,x,y,w_,h))
    o.append(')'); open(FPDIR+'Bosch_BMP581_LGA-10_2x2mm.kicad_mod','w').write('\n'.join(o)+'\n')
CARRY={'Iridium_9603':'Iridium_9603','HRS_U.FL-R-SMT-1_10_':'HRS_U.FL-R-SMT-1_10_','26013115':'Molex_26013115','MiniFitJr_2POS':'MiniFitJr_2POS'}
def fp_carry():
    """copy the custom footprints out of the V5.2 board file (their libraries are not on this machine)"""
    need=[n for n in CARRY.values() if not os.path.exists(FPDIR+n+'.kicad_mod')]
    if not need: return
    if not os.path.exists(V52PCB): print('!! cannot find',V52PCB,'for footprints',need); return
    b=load(V52PCB); done=set()
    for f in kids(b,'footprint'):
        nm=uq(f[1]).split(':')[-1]
        if nm not in CARRY or CARRY[nm] in done: continue
        if uq(kid(f,'layer')[1])!='F.Cu': continue
        at=kid(f,'at'); rot=float(at[3]) if len(at)>3 else 0.0
        n=copy.deepcopy(f); n[1]=q(CARRY[nm])
        for k in ('at','uuid','path','sheetname','sheetfile','locked'):
            for c in kids(n,k): n.remove(c)
        for c in n:
            if not isinstance(c,list): continue
            for u in kids(c,'uuid'): c.remove(u)
            if c[0]=='pad':
                for k in ('net','pintype','pinfunction'):
                    for u in kids(c,k): c.remove(u)
            a=kid(c,'at')
            if a is not None and c[0] in('pad','property','fp_text') and len(a)>3:
                ang=(float(a[3])-rot)%360
                if ang: a[3]=fnum(ang)
                else: del a[3]
            if c[0]=='property' and uq(c[1])=='Reference': c[2]=q('REF**')
        save(FPDIR+CARRY[nm]+'.kicad_mod',n); done.add(CARRY[nm])
    print('carried footprints from the V5.2 board:',sorted(done))
USBC='USB_C_Receptacle_HRO_TYPE-C-31-M-06_Vertical'
def fp_usbc():
    """HRO TYPE-C-31-M-06, 24-pin vertical USB-C. Land pattern read from the HRO drawing "RECOMMENDED PCB LAYOUT (TOP VIEW)"
    (LCSC copy for C129019, drawn 2021.4.20): pads 0.30 wide at 0.50 pitch, spanning 0.41 to 1.26 mm from the centre line;
    shell legs 0.70 holes in 1.10 pads at (+/-2.40, +/-2.15); locating peg hole 0.65 at x = -3.75 and slot 1.00 x 0.60 at x = +3.75."""
    o=['(footprint "%s" (version 20241229) (generator "make_v60") (layer "F.Cu")'%USBC,
       ' (descr "HRO TYPE-C-31-M-06 USB-C receptacle, 24 pin, VERTICAL: the plug is inserted from above, perpendicular to the board. Body 8.94 x 3.16 mm, 9.3 mm high above the board. LAND PATTERN FROM DATASHEET, NOT YET FIT-CHECKED (HRO drawing TYPE-C-31-M-06/07, recommended PCB layout, top view). Four through-hole shell legs, two locating pegs.")',
       ' (tags "USB-C vertical HRO TYPE-C-31-M-06") (attr smd)',
       ' (property "Reference" "REF**" (at 0 -4.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
       ' (property "Value" "TYPE-C-31-M-06" (at 0 4.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    def rect(layer,x,y,wd):
        return [' (fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))'%(a+(wd,layer)) for a in ((-x,-y,x,-y),(x,-y,x,y),(x,y,-x,y),(-x,y,-x,-y))]
    o+=rect('F.Fab',4.47,1.58,0.1)+rect('F.CrtYd',4.75,3.0,0.05)
    for sx in (-1,1):                                               # silk: the two short ends of the body, clear of the pegs' holes
        o.append(' (fp_line (start %g -1.7) (end %g -0.75) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'%(sx*4.6,sx*4.6))
        o.append(' (fp_line (start %g 0.75) (end %g 1.7) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'%(sx*4.6,sx*4.6))
    o.append(' (fp_circle (center -3.6 -2.6) (end -3.45 -2.6) (stroke (width 0.3) (type solid)) (fill no) (layer "F.SilkS"))')   # A1 corner
    o.append(' (fp_text user "A1" (at -4.1 -1.2 0) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))')
    for i in range(12):
        x=-2.75+0.5*i
        o.append(' (pad "A%d" smd rect (at %g -0.835) (size 0.3 0.85) (layers "F.Cu" "F.Mask" "F.Paste"))'%(i+1,x))
        o.append(' (pad "B%d" smd rect (at %g 0.835) (size 0.3 0.85) (layers "F.Cu" "F.Mask" "F.Paste"))'%(12-i,x))
    for x in (-2.4,2.4):
        for y in (-2.15,2.15):
            o.append(' (pad "S1" thru_hole circle (at %g %g) (size 1.1 1.1) (drill 0.7) (layers "*.Cu" "*.Mask"))'%(x,y))
    o.append(' (pad "" np_thru_hole circle (at -3.75 0) (size 0.65 0.65) (drill 0.65) (layers "*.Cu" "*.Mask"))')
    o.append(' (pad "" np_thru_hole oval (at 3.75 0) (size 1 0.6) (drill oval 1 0.6) (layers "*.Cu" "*.Mask"))')
    o.append(' (model "${KIPRJMOD}/lib/3d/TYPE-C-31-M-06_block.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    o.append(')'); open(FPDIR+USBC+'.kicad_mod','w').write('\n'.join(o)+'\n')
def fp_button():
    """project copy of the stock TS-1187A footprint, pointing at a stand-in body (the stock 3D model is not on this machine)"""
    src=KLIB.replace('symbols','footprints')+'Button_Switch_SMD.pretty/SW_Push_1P1T_XKB_TS-1187A.kicad_mod'
    txt=open(src).read()
    txt=re.sub(r'\(model "[^"]*"','(model "${KIPRJMOD}/lib/3d/TS-1187A_block.step"',txt)
    open(FPDIR+'SW_Push_1P1T_XKB_TS-1187A.kicad_mod','w').write(txt)
def step_blocks():
    """stand-in bodies: boxes of the datasheet body size, origin at the footprint origin, standing on the board"""
    need=[(n,d) for n,d in (('TYPE-C-31-M-06_block',(8.94,3.16,9.3)),('TS-1187A_block',(5.1,5.1,1.5))) if not os.path.exists('lib/3d/%s.step'%n)]
    fc='/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd'
    if not need: return
    if not os.path.exists(fc): print('!! FreeCAD not found, STEP stand-ins not made:',[n for n,_ in need]); return
    import subprocess,tempfile
    code='import Part,FreeCAD\n'+''.join('Part.makeBox(%g,%g,%g,FreeCAD.Vector(%g,%g,0)).exportStep(%r)\n'%(d[0],d[1],d[2],-d[0]/2,-d[1]/2,os.path.abspath('lib/3d/%s.step'%n)) for n,d in need)
    f=tempfile.NamedTemporaryFile('w',suffix='.py',delete=False); f.write(code); f.close()
    subprocess.run([fc,f.name],capture_output=True); os.unlink(f.name)
    print('STEP stand-ins:',[n for n,_ in need if os.path.exists('lib/3d/%s.step'%n)])
os.makedirs(FPDIR,exist_ok=True); fp_e22(); fp_bmp581(); fp_carry(); fp_usbc(); fp_button(); step_blocks()

# ================================================================ REGULATORS
s=sheet('regulators.kicad_sch','Regulators','','A3')
# --- +3.3V always on: TPS62177 (pins per TI SLVSB35C: 1 PGND 2 VIN 3 EN 4 NC 5 FB 6 AGND 7 PG 8 SLEEP 9 SW 10 VOS, pad GND)
s.gbox(6,6,84,44,'+3.3V always on: TPS62177, 22 uA awake, 4.8 uA in sleep mode')
s.ic('Regulator_Switching','TPS62177DQC','U101','TPS62177DQCR','Package_SON:WSON-10-1EP_2x3mm_P0.5mm_EP0.84x2.4mm',g(44,24),'C91241','3.3 V fixed 0.5 A buck, 4.75 to 28 V in')
s.w(s.p('U101','2'),g(14,21)); s.at(g(14,21),'G:VSYS',(-1,0))
s.hang('C12','10uF',g(20,21)); s.hang('C','100nF',g(26,21))
s.w(s.p('U101','3'),g(38,22),'v',g(38,21))                                   # EN tied to VIN: always on
s.w(s.p('U101','8'),g(34,24),'v',g(34,33),g(14,33)); s.at(g(14,33),'H:REG_SLEEP',(-1,0))
s.hang('R','470k',g(21,33),'+3.3V',up=True,desc='SLEEP pull-up: normal mode unless the MCU holds the pin low')
s.hang('JPO','no sleep',g(28,33),'+3.3V',up=True,desc='Bridge to disable regulator sleep mode (SLEEP tied to +3.3V)',text=(9.5,-1.27,9.5,1.27))
s.w(s.p('U101','7'),g(36,26),'v',g(36,40),g(24,40))        # PG: pull-up only, no pad (probe at R102)
s.hang('R','100k',g(24,40),'+3.3V',up=True,desc='PG pull-up. PG is NOT wired to the ESP32 reset')
s.w(s.p('U101','4'),g(42,30),g(50,30)); s.w(s.p('U101','11'),g(43,30)); s.w(s.p('U101','1'),g(44,30)); s.w(s.p('U101','6'),g(45,30))
s.w(s.p('U101','5'),g(50,23),'v',g(50,30)); s.at(g(46,30),'GND',L=1)          # FB to ground on the fixed version
s.w(s.p('U101','9'),g(54,21)); e=s.ser('L4','10uH',g(54,21),desc='FXL0420-100-M, 1.6 A saturation'); s.w(e,g(76,21)); s.at(g(76,21),'+3.3V',L=1)
s.w(s.p('U101','10'),g(51,22),'v',g(51,26),g(60,26),'v',g(60,21))             # VOS senses at the output capacitors
s.hang('C12','22uF',g(64,21)); s.hang('C12','22uF',g(69,21))
# --- switched bucks: TPS62933 (pins per TI SLUSEA4D: 1 RT 2 EN 3 VIN 4 GND 5 SW 6 BST 7 SS 8 FB)
def buck(y,ref,sym,val,lcsc,desc,en,rtop,ncap,ff_dnp):
    s.ic('Regulator_Switching',sym,ref,val,'Package_TO_SOT_SMD:SOT-583-8',g(44,y),lcsc,desc)
    s.w(s.p(ref,'3'),g(14,y-3)); s.at(g(14,y-3),'G:VSYS',(-1,0))
    s.hang('C12','10uF',g(18,y-3)); s.hang('C12','10uF',g(23,y-3)); s.hang('C','100nF',g(28,y-3))
    s.w(s.p(ref,'2'),g(34,y-2),'v',g(34,y+12),g(14,y+12)); s.at(g(14,y+12),'H:'+en,(-1,0))
    s.hang('R','10k',g(22,y+12),desc='EN pull-down: the EN pin floats HIGH, so this must be fitted. Holds off even against a 45k pull-up')
    s.w(s.p(ref,'7'),g(36,y+1)); s.hang('C','100nF',g(36,y+1),desc='Soft start 14.5 ms')
    s.at(s.p(ref,'1'),'NC'); s.at(s.p(ref,'4'),'GND',L=1)
    a=s.w(s.p(ref,'6'),g(52,y-3)); a=s.ser('C','100nF',a,desc='Bootstrap'); a=s.ser('R','0',a,desc='Bootstrap series resistor, up to 10 ohm to slow the edge')
    s.w(a,g(59,y-3),'v',g(59,y)); s.w(s.p(ref,'5'),g(61,y)); a=s.ser('L6','10uH',g(61,y),desc='FXL0630-100-M, 4.9 A saturation')
    x=66; s.w(a,g(x+12+5*ncap,y))
    b=s.hang('R',rtop[0],g(x,y),None); b=s.hang('R',rtop[1],b,None); s.hang('R','10k',b,desc='Feedback bottom')
    s.w(s.p(ref,'8'),g(50,y+3),'v',g(50,y+6),g(x,y+6))
    c=s.hang('C','10pF',g(x+6,y),None,dnp=ff_dnp,desc='Feed-forward'+(' (footprint only)' if ff_dnp else '')); s.w(c,g(x+6,y+6),g(x,y+6))
    for i in range(ncap): s.hang('C12','22uF',g(x+12+5*i,y))
    return g(x+12+5*ncap,y)
s.gbox(6,46,128,75,'+5V switched for the Iridium modem: TPS62933F (fixed 500 kHz), EN_5V active high')
e=buck(56,'U102','TPS62933F','TPS62933FDRLR','C5219272','5 V 3 A buck, forced continuous','EN_5V',('51k','1.5k'),2,True)
e=s.ser('FB','BLM31PG330SN1L',e,desc='33 ohm at 100 MHz, 6 A. 0 ohm fits the same pads',text=(-7.62,-6.35,-7.62,-3.81)); s.w(e,mv(e,20))
s.hang('CP','470uF',mv(e,3),desc='10 V polymer bulk for the modem bursts, 6.3 x 7.7 mm. Listing only, no datasheet: verify')
s.hang('C','100nF',mv(e,8)); s.hang('R','1k',mv(e,13),desc='Bleed: discharges +5V in about 0.5 s when off')
s.at(mv(e,17),'PWR_FLAG'); s.at(mv(e,20),'+5V',L=1)
s.gbox(6,77,114,106,'+12V switched for the controller port: TPS62933, EN_12V active high (V5.1 was active low)')
e=buck(87,'U103','TPS62933','TPS62933DRLR','C3200405','12 V 3 A buck, light-load mode','EN_12V',('120k','20k'),3,False)
s.w(e,mv(e,8)); s.at(mv(e,4),'PWR_FLAG'); s.at(mv(e,8),'+12V',L=1)
s.finish()

_cnt['U']=103; _cnt['Q']=101; _cnt['J']=102
FETR=(5.08,-1.27,5.08,1.27)        # text to the right of a vertical FET

# ================================================================ POWER INPUT AND MONITOR
s=sheet('power-input.kicad_sch','Power input and monitor','','A3')
s.gbox(6,8,88,54,'Battery inputs, backup reserve switch, diode-OR, clamp and panel switch')
def batt(ref,val,y,lab,desc):
    s.ic('Connector_Generic','Conn_01x02',ref,val,'easyeda:CONN-TH_P2.54_KF128-2.54-2P',g(12,y),'C474920',desc,mirror='y')
    assert s.p(ref,'1')==g(14,y) and s.p(ref,'2')==g(14,y+1)
    s.w(g(14,y+1),g(16,y+1),g(16,y+3)); s.at(g(16,y+3),'GND'); s.at(g(20,y),lab)
batt('J101','MAIN 9-18V',20,'MAIN_IN+','Main pack, 18 V maximum. 2-way screw terminal KF128-2.54-2P: pin 1 positive, pin 2 ground')
batt('J102','BACKUP 9V',40,'BKUP_IN+','Lithium 9 V backup cell. 2-way screw terminal KF128-2.54-2P: pin 1 positive, pin 2 ground')
s.w(g(14,20),g(54,20)); e=s.ser('PMEG','PMEG6030ELP',g(54,20),first='2',desc='Main OR diode, also reverse-polarity protection. 1 cm2 cathode copper')
s.w(e,g(70,20)); s.at(g(61,20),'VIN_OR')
s.w(g(14,40),g(42,40))
s.ic('Transistor_FET','AO3401A','Q101','AO3407A',SOT23,g(44,39),'C15155','Backup reserve switch, P-channel -30 V, Vgs +/-20 V, Vth -1.4 to -2.4 V. Off while the main pack holds the gate up',rot=270,text=(3.81,-3.81,3.81,-1.27))
assert s.p('Q101','2')==g(42,40) and s.p('Q101','3')==g(46,40) and s.p('Q101','1')==g(44,37)
s.w(g(44,37),g(44,30)); a=s.hang('R','1M',g(44,30),None,up=True,desc='Reserve switch gate from the main pack'); k=s.hang('1N4148W','1N4148W',g(44,21),None,first='2',desc='Stops a reversed main pack pulling the reserve switch gate negative',text=(10.16,-1.27,10.16,1.27)); s.w(g(44,20),g(44,21)); s.w(k,a)
s.w(g(44,30),g(50,30)); s.hang('R','10M',g(50,30),desc='Reserve switch gate to ground. With 1M: gate = 0.909 x main, 1.6 uA from an 18 V pack')
s.w(g(41,40),g(41,44),g(42,44)); e=s.ser('JPO','bypass',g(42,44),desc='Bridge to bypass the reserve switch (plain diode-OR)'); s.w(e,g(47,44),g(47,40))
s.w(g(46,40),g(54,40)); e=s.ser('PMEG','PMEG6030ELP',g(54,40),first='2',desc='Backup OR diode'); s.w(e,g(60,40),g(60,20))
s.at(g(50,50),'G:VBUS',(-1,0)); s.w(g(50,50),g(54,50)); e=s.ser('PMEG','PMEG6030ELP',g(54,50),first='2',desc='USB OR diode, into VIN_SW after the panel switch: USB powers the board whatever the switch position'); s.w(e,g(62,50)); s.at(g(62,50),'VIN_SW')
s.hang('TVS','SMAJ20A',g(65,20),desc='Unidirectional TVS, 20 V working. After the diodes so a reversed battery is not shorted; on the battery side of the panel switch')
# panel on/off switch: in series after the OR node and TVS, before the bulk capacitor, the shunt and VSYS
s.ic('Connector','Screw_Terminal_01x02','J110','SWITCH KF128-2.54-2P','easyeda:CONN-TH_P2.54_KF128-2.54-2P',g(74,12),'C474920','Panel on/off switch, in series with the whole board supply: pin 1 OR node, pin 2 to the shunt. Switch rated 3 A DC or more',text=(-2.54,-6.35,-2.54,-3.81))
assert s.p('J110','1')==g(72,12) and s.p('J110','2')==g(72,13)
s.w(g(70,20),g(70,12),g(72,12)); s.w(g(72,13),g(71,13),g(71,16),g(76,16),g(76,20))
s.w(g(70,20),P(71.5*G,20*G)); e=s.ser('JPO','SW BYPASS',P(71.5*G,20*G),ref='JP110',desc='Bridge to run the board without a panel switch (bench)',text=(-3.81,3.81,-3.81,6.35)); s.w(e,g(76,20))
s.w(g(76,20),g(92,20)); s.at(g(86,20),'VIN_SW')
s.hang('C12','10uF',g(78,20)); a=s.hang('R1206','1',g(83,20),None,dnp=True,lcsc='C17928',desc='Inrush / hot-plug damper, footprint only. On the switched side, with the capacitors it damps'); s.hang('C12','10uF',a,dnp=True,desc='Inrush / hot-plug damper, footprint only')
s.gbox(88,8,140,56,'Shunt and INA226 monitor (0x40), power-down in sleep')
e=s.ser('R2512','20mR',g(92,20),desc='Current shunt 20 mOhm 1 % 3 W, Kelvin sensed'); s.w(e,g(112,20)); s.at(g(106,20),'PWR_FLAG'); s.at(g(112,20),'G:VSYS',(1,0))
s.w(g(90,20),g(90,30)); a=s.hang('R','10',g(90,30),None,desc='INA226 input filter'); s.w(g(97,20),g(97,30)); b=s.hang('R','10',g(97,30),None,desc='INA226 input filter')
u=nref('U'); s.ic('Sensor_Energy','INA226',u,'INA226AIDGSR','Package_SO:VSSOP-10_3x3mm_P0.5mm',g(110,46),'C49851','Current and bus-voltage monitor, I2C 0x40 (A1 = A0 = GND)',text=(5.08,-16.51,5.08,-13.97))
assert s.p(u,'10')==g(106,47) and s.p(u,'9')==g(106,48) and s.p(u,'8')==g(106,43)
s.w(a,g(90,47),g(106,47)); s.w(b,g(97,48),g(106,48))
s.w(g(90,40),g(92,40)); e=s.ser('C','100nF',g(92,40)); s.w(e,g(97,40))
s.w(s.p(u,'6'),g(110,39)); s.at(g(110,39),'+3.3V'); s.w(g(110,40),g(120,40)); c=s.hang('C','100nF',g(120,40),None)
s.w(s.p(u,'1'),c); s.w(s.p(u,'2'),g(117,44),g(117,43)); s.at(c,'GND',(1,0),L=1)
s.w(s.p(u,'4'),g(118,46)); s.at(g(118,46),'H:I2C_SDA'); s.w(s.p(u,'5'),g(118,47)); s.at(g(118,47),'H:I2C_SCL')
s.w(s.p(u,'3'),g(128,49)); s.hang('R','100k',g(128,49),'+3.3V',up=True,desc='INA226 alert pull-up (open drain)')
s.at(s.p(u,'7'),'GND',L=1); s.w(s.p(u,'8'),g(101,43),g(101,37)); s.at(g(101,37),'INA_VBUS',(0,-1))
# switched voltage taps
s.gbox(6,57,108,90,'Main and backup voltage taps, on only while MEAS_EN is high (wait 50 ms)')
def tap(x0,src,sense,ina):
    qp=nref('Q'); s.ic('Transistor_FET','AO3401A',qp,'AO3401A',SOT23,g(x0+29,66),'C15127','Tap switch, P-channel. Vgs = -V/2, limit +/-12 V',mirror='x',text=FETR)
    S,D,Gt=s.p(qp,'2'),s.p(qp,'3'),s.p(qp,'1'); assert S==g(x0+30,64) and D==g(x0+30,68) and Gt==g(x0+27,66),(S,D,Gt)
    s.w(S,g(x0+30,61)); s.at(g(x0+30,61),src,(0,-1))
    s.w(g(x0+30,62),g(x0+24,62)); a=s.hang('R','470k',g(x0+24,62),None); s.w(a,g(x0+24,66),Gt)
    b=s.hang('R','470k',g(x0+24,66),None)
    qn=nref('Q'); s.ic('Transistor_FET','2N7002',qn,'2N7002',SOT23,g(x0+23,72),'C8545','Tap driver',text=FETR)
    assert s.p(qn,'3')==g(x0+24,70) and s.p(qn,'2')==g(x0+24,74) and s.p(qn,'1')==g(x0+21,72)
    s.w(b,s.p(qn,'3')); s.at(s.p(qn,'2'),'GND',L=1); s.w(s.p(qn,'1'),g(x0+19,72),g(x0+19,81))
    s.w(D,g(x0+30,69),g(x0+38 if ina else x0+34,69))
    c=s.hang('R','10k',g(x0+34,69),None,desc='Divider top: reads 0.1304 x battery'); s.hang('R','1.5k',c,desc='Divider bottom')
    s.w(c,g(x0+44,72)); e=s.ser('R','100k',g(x0+44,72),desc='ADC series resistor, limits current if the battery is reversed'); s.w(e,g(x0+52,72)); s.hang('C','100nF',g(x0+49,72)); s.at(g(x0+52,72),'H:'+sense)
    if ina: e=s.ser('R','4.7k',g(x0+38,69),desc='Limits INA226 VBUS pin current if the main pack is reversed',text=(-5.08,-3.81,1.27,-3.81)); s.at(e,'INA_VBUS',L=1)
tap(0,'MAIN_IN+','MAIN_SENSE',True); tap(46,'BKUP_IN+','BKUP_SENSE',False)
s.w(g(12,81),g(65,81)); s.at(g(12,81),'H:MEAS_EN',(-1,0)); s.hang('R','100k',g(15,81),desc='MEAS_EN pull-down: taps off in reset (expander pin is an input)')
s.gbox(110,57,160,90,'MAIN_OK: high while the main pack is present (RTC wake pin)')
s.at(g(120,70),'MAIN_IN+',(-1,0)); s.w(g(120,70),g(122,70)); e=s.ser('R','10M',g(122,70),desc='MAIN_OK top: 1.45 uA from an 18 V pack'); s.w(e,g(142,70)); s.at(g(142,70),'H:MAIN_OK')
s.hang('BAS70H','BAS70H',g(130,70),'+3.3V',up=True,first='2',desc='Clamp to +3.3V. Low-leakage Schottky: a BAT54 leaks too much for the 4.7M pull-down')
s.hang('R','4.7M',g(136,70),desc='MAIN_OK bottom: 9 V reads 2.88 V; tolerates 175 nA of leakage when main is gone')
# USB bench supply
s.gbox(6,92,80,112,'USB bench supply: LDO behind a reverse-blocking switch that is on only while VBUS is present')
s.at(g(12,97),'G:VBUS',(-1,0)); s.w(g(12,97),g(20,97)); e=s.ser('B5819W','B5819W',g(20,97),first='2',desc='Keeps the ON node from being held up by the LDO')
u5=nref('U'); s.ic('Regulator_Linear','AP2112K-3.3',u5,'AP2112K-3.3TRG1','Package_TO_SOT_SMD:SOT-23-5',g(33,98),'C51118','3.3 V 600 mA LDO (Diodes Inc part only)')
assert s.p(u5,'1')==g(30,97) and s.p(u5,'5')==g(36,97)
s.w(e,s.p(u5,'1')); s.at(g(24,97),'PWR_FLAG'); s.hang('C','1uF',g(27,97)); s.w(s.p(u5,'3'),g(29,98),g(29,97)); s.at(s.p(u5,'2'),'GND',L=1)
u6=nref('U'); s.ic('Power_Management','TPS22917DBV',u6,'TPS22917DBVR',SOT236,g(50,98),'C2681320','Reverse-blocking switch. QOD left open so it does not discharge +3.3V')
assert s.p(u6,'1')==g(46,97) and s.p(u6,'3')==g(46,99)
s.w(s.p(u5,'5'),s.p(u6,'1')); s.hang('C','1uF',g(41,97)); s.nc(u6,'4','5'); s.at(s.p(u6,'2'),'GND',L=1)
s.w(s.p(u6,'6'),g(64,97)); s.hang('C','100nF',g(58,97)); s.at(g(64,97),'+3.3V',L=1)
s.w(g(16,97),g(16,104)); e=s.ser('R','33k',g(16,104)); s.w(e,g(44,104),g(44,99),s.p(u6,'3')); s.hang('R','56k',g(24,104),desc='With 33k: USB_PRESENT = 0.63 x VBUS; holds the switch off with no cable')
s.w(g(38,104),g(38,108),g(48,108)); s.at(g(48,108),'H:USB_PRESENT')
s.finish()

# ================================================================ MCU AND USB
s=sheet('mcu.kicad_sch','MCU and USB','','A3')
s.gbox(24,20,98,66,'ESP32-S3-WROOM-1-N8 (N8 or N8R2 only: GPIO35 to 37 are used), reset and boot')
u=nref('U'); MCU=u
s.ic('RF_Module','ESP32-S3-WROOM-1',u,'ESP32-S3-WROOM-1-N8','buoy_node:ESP32-S3-WROOM-1',g(70,50),'C2913198','Wi-Fi/BLE module, 8 MB flash, no PSRAM',text=(3.81,28.5,3.81,31))
# module pin -> (symbol pin name, net). Checked against Espressif ESP32-S3-WROOM-1 datasheet v1.8 table 3-1
ESP={'39':('IO1','MAIN_SENSE'),'38':('IO2','BKUP_SENSE'),'15':('IO3','WDT_DONE'),'4':('IO4','CTRL_RX'),'5':('IO5','TOP_RO_OW'),'6':('IO6','ADDON_STATUS'),
     '7':('IO7','TOP_DE'),'12':('IO8','EN_12V'),'17':('IO9','SPARE2_RX'),'18':('IO10','LORA_NSS'),'19':('IO11','LORA_MOSI'),'20':('IO12','LORA_SCK'),
     '21':('IO13','LORA_MISO'),'22':('IO14','LORA_DIO1'),'8':('IO15','BLUE_LED'),'9':('IO16','WDT_WAKE'),
     '37':('TXD0','SPARE_TX'),'36':('RXD0','SPARE_RX'),'10':('IO17','MAIN_OK'),'11':('IO18','MAXB_RX'),'23':('IO21','REG_SLEEP'),'28':('IO35','I2C_SDA'),
     '29':('IO36','I2C_SCL'),'30':('IO37','LORA_BUSY'),'31':('IO38','EN_5V'),'32':('IO39','IRI_ONOFF'),'33':('IO40','SPARE2_TX'),'34':('IO41','IRI_TX'),
     '35':('IO42','IRI_RX'),'26':('IO45','BUZZER'),'16':('IO46','EN_3V3SW'),'24':('IO47','TOP_DI'),'25':('IO48','ADDON_EN')}
pp=s.pins(s.sym(u))
for n,(nm,net) in ESP.items():
    assert pp[n][1]==nm,(n,pp[n][1],nm)
    d=s.pinang(s.sym(u),n); e=s.run(u,n,10); s.at(e,'H:'+net,d)
for n,nm in (('3','EN'),('27','IO0'),('13','USB_D-'),('14','USB_D+'),('2','3V3'),('1','GND')): assert pp[n][1]==nm
s.w(s.p(u,'3'),g(60,41),g(60,30),g(42,30)); s.hang('R','10k',g(56,30),'+3.3V',up=True,desc='EN pull-up; also the pull-up for the watchdog open-drain reset')
s.hang('C','1uF',g(52,30),desc='EN delay capacitor'); s.w(g(47,30),g(47,26)); s.at(g(47,26),'H:EN',(0,-1))
e=s.ser('SW','RESET',g(42,30),(-1,0),desc='Reset button, side push',text=(-7.62,-6.35,-7.62,-3.81)); s.w(e,g(36,30)); s.at(g(36,30),'GND',L=1)
s.w(s.p(u,'27'),g(36,43)); s.hang('R','10k',g(46,43),'+3.3V',up=True,desc='GPIO0 strap pull-up. No capacitor on this net')
e=s.ser('SW','BOOT / USER',g(36,43),(-1,0),desc='Boot button, doubles as the user button and a wake source',text=(-7.62,-6.35,-7.62,-3.81)); s.w(e,g(30,43)); s.at(g(30,43),'GND',L=1)
s.w(s.p(u,'2'),g(70,33),g(88,33)); s.at(g(70,33),'+3.3V',L=1); s.hang('C12','22uF',g(82,33)); s.hang('C','100nF',g(88,33))
s.at(s.p(u,'1'),'GND',L=1)
s.gbox(100,36,160,73,'USB-C (native USB on GPIO19/20) and ESD protection')
j=nref('J'); s.ic('Connector','USB_C_Receptacle',j,'TYPE-C-31-M-06','easyeda:TYPE-C-USB-SMD_TYPE-C-31-M-06',g(150,52),'C129019','USB-C receptacle, 24 pin, vertical (plug from above). Used as USB 2.0: SuperSpeed and SBU pins not connected',mirror='y',text=(-5.08,-33.02,-5.08,-30.48))
pj=lambda n:s.p(j,n)
assert pj('A4')==g(144,42) and pj('A5')==g(144,44) and pj('B5')==g(144,45) and pj('A7')==g(144,47) and pj('B7')==g(144,48) and pj('A6')==g(144,49) and pj('B6')==g(144,50) and pj('A1')==g(150,68) and pj('S1')==g(153,68) and pj('A8')==g(144,64)
s.w(pj('A4'),g(138,42)); s.at(g(138,42),'G:VBUS',(-1,0))
s.w(pj('A5'),g(128,44)); s.hang('R','5.1k',g(128,44),desc='CC1 pull-down'); s.w(pj('B5'),g(134,45)); s.hang('R','5.1k',g(134,45),desc='CC2 pull-down')
e=nref('U'); s.ic('Power_Protection','USBLC6-2SC6',e,'USBLC6-2SC6',SOT236,g(124,63),'C7519','USB ESD protection. Both pins of each channel are tied to the line. Place at the connector',text=(-22.86,7.62,-22.86,10.16))
pe=lambda n:s.p(e,n); assert pe('6')==g(126,63) and pe('4')==g(126,64) and pe('1')==g(122,63) and pe('3')==g(122,64) and pe('5')==g(124,61)
s.w(pj('A7'),g(140,47)); s.w(pj('B7'),g(140,48)); s.w(g(140,47),g(140,63),pe('6'))
s.w(pj('A6'),g(142,49)); s.w(pj('B6'),g(142,50)); s.w(g(142,49),g(142,64),pe('4'))
s.w(pe('1'),g(116,63),g(116,45)); a=s.ser('R','0',g(116,45),(-1,0),desc='USB D- series footprint',text=(-5.08,-3.81,1.27,-3.81)); s.w(a,s.p(u,'13'))
s.w(pe('3'),g(112,64),g(112,46),g(110,46)); a=s.ser('R','0',g(110,46),(-1,0),desc='USB D+ series footprint',text=(-5.08,3.81,1.27,3.81)); s.w(a,s.p(u,'14'))
s.hang('C','10pF',g(103,45),'GND',up=True,dnp=True,desc='USB D- capacitor footprint, not fitted'); s.hang('C','10pF',g(99,46),dnp=True,desc='USB D+ capacitor footprint, not fitted')
s.w(pe('5'),g(124,59),g(122,59)); s.at(g(122,59),'G:VBUS',(-1,0)); a=s.ser('C','100nF',g(124,59),text=(-1.27,-3.81,5.08,-3.81)); s.at(a,'GND',(1,0),L=1)
s.w(g(131,63),g(131,56),g(116,56)); s.w(g(129,64),g(129,71),g(114,71),g(114,64))          # pins 1+6 on D-, 3+4 on D+
s.at(pe('2'),'GND',L=1); s.w(pj('A1'),g(150,70)); s.w(pj('S1'),g(153,69),g(150,69)); s.at(g(150,70),'GND'); s.nc(j,'A8','B8','A2','A3','A10','A11','B2','B3','B10','B11')
s.gbox(100,75,140,87,'USB present to GPIO44 (cut the jumper to free the spare UART RX pad)')
s.at(g(114,82),'H:USB_PRESENT',(-1,0)); e=s.ser('JPB','cut = off',g(114,82),desc='Bridged: USB_PRESENT reaches GPIO44 through 1M'); s.w(e,mv(e,3)); e=s.ser('R','1M',mv(e,3),desc='Keeps the GPIO44 reset pull-up from lifting the USB switch enable'); s.at(e,'SPARE_RX',L=1)
s.finish()


# ================================================================ I/O EXPANDER AND STATUS LED
s=sheet('expander.kicad_sch','IO expander and status LED')
# TCA9539PWR pins per TI SCPS202C: 1 INT 2 A1 3 RESET 4-11 P00-P07 12 GND 13-20 P10-P17 21 A0 22 SCL 23 SDA 24 VCC
EXP=[('P00','STATUS_LED'),('P01','spare pad'),('P02','LORA_EN'),('P03','LORA_RXEN'),('P04','LORA_NRST'),('P05','GNSS_EN'),('P06','MEAS_EN'),('P07','TOP_nRE')]
pins=[('23','SDA','bidirectional','L',-5),('22','SCL','input','L',-4),('3','~{RESET}','input','L',-2),('1','~{INT}','open_collector','L',0),('21','A0','input','L',2),('2','A1','input','L',3),
      ('24','VCC','power_in','T',0),('12','GND','power_in','B',0)]
pins+=[(str(4+i),'P0%d'%i,'bidirectional','R',-8+i) for i in range(8)]+[(str(13+i),'P1%d'%i,'bidirectional','R',1+i) for i in range(8)]
mksym(s,'TCA9539PWR',pins,5,9,desc='16-bit I2C I/O expander with reset and interrupt')
s.gbox(20,16,106,70,'TCA9539 I/O expander, I2C 0x74, on always-on +3.3V')
s.note(g(22,68.5),'Outputs hold through ESP32 deep sleep. Any reset (EN low) returns all 16 pins to inputs; the pull resistors at each load then set the safe state.')
u=nref('U'); s.ic('v60','TCA9539PWR',u,'TCA9539PWR','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',g(50,40),'C131972','16-bit I2C I/O expander, address 0x74 (A1 = A0 = GND). Standby 0.9 uA typ',text=(5.08,-27.94,5.08,-25.4))
p=lambda n:s.p(u,n); assert p('23')==g(44,35) and p('4')==g(56,32) and p('13')==g(56,41) and p('24')==g(50,30) and p('12')==g(50,50)
s.w(p('24'),g(50,26)); s.at(g(50,26),'+3.3V'); s.w(g(50,27),g(44,27)); s.hang('C','100nF',g(44,27))
s.w(p('23'),g(36,35)); s.at(g(36,35),'H:I2C_SDA',(-1,0)); s.w(p('22'),g(36,36)); s.at(g(36,36),'H:I2C_SCL',(-1,0)); s.w(p('3'),g(36,38)); s.at(g(36,38),'H:EN',(-1,0))
s.at(p('1'),'NC')                                                # INT not used: no pad
s.w(p('21'),g(42,42),g(42,45)); s.w(p('2'),g(42,43)); s.at(g(42,45),'GND'); s.at(p('12'),'GND',L=1)
s.w(p('4'),g(84,32)); s.hang('R','100k',g(80,32),desc='Status LED off while the expander pin is an input')
e=s.ser('R','1k',g(84,32)); e=s.ser('LED','STATUS red',e,first='2',desc='Status LED, red 0603 (Vf about 2 V), active high'); s.at(e,'GND',(1,0),L=1)
for i,(pn,net) in enumerate(EXP[2:],2):
    e=s.run(u,str(4+i),6); s.at(e,'H:'+net)
s.w(p('5'),g(75,33)); s.tp(g(75,33),'EXP_P01',down=True,desc='Spare expander pin P01 (was the blue LED)')
e=s.run(u,'13',6); s.at(e,'H:ADDON_AUX')
s.w(p('14'),g(66,42),g(66,56)); s.tp(g(66,56),'EXP_P11',down=True,desc='Spare expander pin P11')
s.nc(u,*[str(13+i) for i in range(2,8)])                         # P12 to P17: not brought out
s.finish()

# ================================================================ WATCHDOG
s=sheet('watchdog.kicad_sch','Watchdog and reset')
s.gbox(20,22,84,58,'TPL5010 watchdog, 35 nA: 124k = 59 min interval; kick WDT_DONE at least every 45 min')
u=nref('U'); s.ic('Timer','TPL5010',u,'TPL5010DDCR','Package_TO_SOT_SMD:TSOT-23-6',g(50,40),'C473912','Nano-power watchdog timer',text=(-30.48,-25.4,-30.48,-22.86))
p=lambda n:s.p(u,n); assert p('1')==g(50,36) and p('3')==g(44,40) and p('6')==g(55,39) and p('4')==g(55,40) and p('5')==g(55,41)
s.w(p('1'),g(50,31)); s.at(g(50,31),'+3.3V'); s.w(g(50,33),g(44,33)); s.hang('C','100nF',g(44,33)); s.at(p('2'),'GND',L=1)
s.w(p('3'),g(31,40)); s.hang('R','124k',g(37,40),desc='Interval resistor: 124k 1 % = 3541 s')
s.hang('R','22k',g(31,40),dnp=True,desc='Bench option, not fitted: 22k instead of 124k gives a 1 minute interval')
s.w(p('6'),g(57,39),g(57,33),g(60,33)); e=s.ser('R','1k',g(60,33),desc='Limits the open-drain current into the 1 uF on EN'); s.w(e,mv(e,3))
e=s.ser('JPB','WDT',mv(e,3),desc='Cut to defeat the watchdog (long bench sessions)'); s.w(e,mv(e,3)); s.at(mv(e,3),'H:EN')
s.w(p('4'),g(74,40)); s.at(g(74,40),'H:WDT_DONE'); s.hang('R','100k',g(64,40),desc='WDT_DONE pull-down; also defines the GPIO3 strap')
s.w(p('5'),g(56,41),g(56,49),g(60,49)); e=s.ser('R','1k',g(60,49),desc='WAKE series resistor (GPIO16 drives low for 60 us at power-up)'); s.w(e,mv(e,7)); s.at(mv(e,7),'H:WDT_WAKE')
s.finish()

# ================================================================ LORA
s=sheet('lora.kicad_sch','LoRa')
pins=[('19','NSS','input','L',-4),('18','SCK','input','L',-3),('17','MOSI','input','L',-2),('16','MISO','output','L',-1),('15','NRST','input','L',1),('14','BUSY','output','L',2),
      ('13','DIO1','output','L',3),('6','RXEN','input','L',4),('21','ANT','passive','R',-4),('8','DIO2','output','R',0),('7','TXEN','input','R',1),('9','VCC','power_in','T',0),('1','GND','power_in','B',0)]
pins+=[(n,'GND','passive','B',0) for n in ('2','3','4','5','10','11','12','20','22')]
mksym(s,'E22-900M22S',pins,5,6,desc='Ebyte E22-900M22S LoRa module, SX1262 with TCXO, 850 to 930 MHz')
s.gbox(8,20,90,60,'LoRa: Ebyte E22-900M22S (SX1262, TCXO on DIO3) behind a TPS22917 power gate; off in reset')
sw=nref('U'); s.ic('Power_Management','TPS22917DBV',sw,'TPS22917DBVR',SOT236,g(30,30),'C2681320','LoRa power gate')
p=lambda n:s.p(sw,n); assert p('1')==g(26,29) and p('3')==g(26,31) and p('6')==g(34,29) and p('5')==g(34,30)
s.w(p('1'),g(16,29)); s.at(g(16,29),'+3.3V',L=1); s.hang('C','1uF',g(20,29)); s.at(p('2'),'GND',L=1)
_,e=s.two('C04','1nF',p('4'),(-1,0),ref='C150',desc='Slow start: CT to VIN, 1 nF gives about 1.6 ms rise (TPS22917 datasheet 9.3.2), about 20 mA inrush into the 10 uF on the LoRa rail',text=(-5.08,-8.9,-5.08,-6.4)); s.w(e,g(23,29))
s.w(p('3'),g(24,31),g(24,38),g(14,38)); s.at(g(14,38),'H:LORA_EN',(-1,0)); s.hang('R','100k',g(18,38),desc='LORA_EN pull-down: radio unpowered in reset')
u=nref('U'); s.ic('v60','E22-900M22S',u,'E22-900M22S','easyeda:WIRELM-SMD_E22-900M22S',g(70,46),'C411293','LoRa module 22 dBm. Antenna on the module IPEX socket; pad 21 not used',text=(3.81,19.05,3.81,21.59))
m=lambda n:s.p(u,n); assert m('19')==g(64,42) and m('6')==g(64,50) and m('9')==g(70,39) and m('8')==g(76,46) and m('7')==g(76,47) and m('1')==g(70,53)
s.w(p('6'),g(70,29),m('9')); s.w(p('5'),g(36,30),g(36,29)); s.at(g(38,29),'+3V3_LORA'); s.hang('C12','10uF',g(48,29)); s.hang('C','100nF',g(54,29))
for n,net in (('19','LORA_NSS'),('18','LORA_SCK'),('17','LORA_MOSI'),('16','LORA_MISO'),('15','LORA_NRST'),('14','LORA_BUSY')):
    e=s.run(u,n,6 if n=='19' else 10); s.at(e,'H:'+net,(-1,0)) if n!='19' else None
a=s.hang('R','100k',g(60,42),None,up=True,desc='NSS pull-up to the LoRa rail (not +3.3V), so it cannot back-feed the module'); s.w(a,g(60,29))
s.w(g(58,42),g(54,42)); s.at(g(54,42),'H:LORA_NSS',(-1,0))
s.w(m('13'),g(44,49)); s.at(g(44,49),'H:LORA_DIO1',(-1,0)); s.hang('R','100k',g(48,49))
s.w(m('6'),g(58,50)); s.at(g(58,50),'H:LORA_RXEN',(-1,0)); s.hang('R','100k',g(61,50))
s.w(m('8'),g(78,46),g(78,47),m('7')); s.at(m('21'),'NC'); s.at(m('1'),'GND',L=1)
s.note(g(30,58),'TXEN is driven by DIO2 (set DIO2 as RF switch control in firmware).')
s.set_pin_type('TPS22917',['5'],'passive')
s.finish()

# ================================================================ AIR SENSORS
s=sheet('air-sensors.kicad_sch','Air sensors')
pins=[('2','SCK','input','L',-1),('4','SDI','bidirectional','L',1),('6','CSB','input','R',-1),('5','SDO','passive','R',0),('7','INT','passive','R',1),
      ('1','VDDIO','power_in','T',-1),('10','VDD','power_in','T',1),('3','VSS','power_in','B',0),('8','VSS','passive','B',0),('9','VSS','passive','B',0)]
mksym(s,'BMP581',pins,4,3,desc='Bosch BMP581 barometric pressure sensor')
s.gbox(14,10,90,52,'On the tongue: SHT40 (0x44) and BMP581 (0x46), both on the switched 3.3 V rail')
s.at(g(20,16),'G:+3.3V SW',(-1,0)); s.w(g(20,16),g(52,16))
u=nref('U'); s.ic('Sensor_Humidity','SHT4x',u,'SHT40-AD1B-R2','Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad',g(40,30),'C2909890','Humidity and temperature sensor, I2C 0x44',text=(7.62,2.54,7.62,5.08))
p=lambda n:s.p(u,n); assert p('2')==g(37,29) and p('1')==g(37,31) and p('3')==g(41,27) and p('4')==g(41,33)
s.w(p('3'),g(41,16)); s.w(g(41,24),g(50,24)); s.hang('C','100nF',g(50,24)); s.at(p('4'),'GND',L=1)
b=nref('U'); s.ic('v60','BMP581',b,'BMP581','easyeda:LGA-10_L2.0-W2.0-P0.50-TL_BMP581',g(70,30),'C5362283','Barometric pressure sensor, I2C 0x46 (SDO = GND)',text=(20.32,-10.16,20.32,-7.62))
m=lambda n:s.p(b,n); assert m('2')==g(65,29) and m('4')==g(65,31) and m('6')==g(75,29) and m('1')==g(69,26) and m('10')==g(71,26) and m('3')==g(70,34)
e=s.ser('R','10',g(52,16),desc='Bosch asks for 10 ohm when the supply can rise faster than 10 us'); s.w(e,g(71,16),m('10')); s.w(m('1'),g(69,24),g(71,24))
s.hang('C','100nF',g(58,16)); s.hang('C','100nF',g(63,16)); s.at(g(67,16),'PWR_FLAG')
s.w(m('6'),g(77,29),g(77,24),g(71,24)); s.w(m('5'),g(79,30)); s.w(m('7'),g(79,31),g(79,30)); s.w(g(79,31),g(79,33)); s.at(g(79,33),'GND'); s.at(m('3'),'GND',L=1)
s.at(g(20,21),'H:I2C_SCL',(-1,0)); s.w(g(20,21),g(62,21)); s.w(g(34,21),g(34,29),p('2')); s.w(g(62,21),g(62,29),m('2'))
s.at(g(20,46),'H:I2C_SDA',(-1,0)); s.w(g(20,46),g(62,46)); s.w(g(34,46),g(34,31),p('1')); s.w(g(62,46),g(62,31),m('4'))
s.finish()

# ================================================================ MAXBOTIX AND BLUE LED
s=sheet('maxbotix.kicad_sch','Maxbotix, LED and buzzer','','A3')
TB4='easyeda:CONN-TH_4P-P2.54_KF128-2.54-4P'; TB2='easyeda:CONN-TH_P2.54_KF128-2.54-2P'
s.gbox(40,12,92,46,'Maxbotix HRXL-MaxSonar: supply jumper, clamped serial input')
j=nref('J'); s.ic('Connector','Screw_Terminal_01x04',j,'KF128-2.54-4P',TB4,g(80,34),'C474922','MAXBOTIX: 1 supply, 2 serial out, 3 sensor pin 4, 4 GND (order as V5.1). Land pattern: Phoenix MPT 2.54, to be checked against the KF128',text=(-2.54,10.16,-2.54,12.7))
p=lambda n:s.p(j,n); assert p('1')==g(78,33) and p('4')==g(78,36)
jp=nref('JP'); s.ic('Jumper','SolderJumper_3_Bridged12',jp,'5V / 3V3 SW','Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm',g(60,22),'','Maxbotix supply: bridged 1-2 = +5V (default); cut and bridge 2-3 for +3.3V SW',text=(-5.08,-6.35,-5.08,-3.81))
assert s.p(jp,'1')==g(58,22) and s.p(jp,'3')==g(62,22) and s.p(jp,'2')==P(60*G,22*G+3.81)
s.w(s.p(jp,'1'),g(56,22)); s.at(g(56,22),'+5V',L=1); s.w(s.p(jp,'3'),g(64,22)); s.at(g(64,22),'G:+3.3V SW')
s.w(s.p(jp,'2'),g(60,26),g(77,26),g(77,33),p('1')); s.hang('C','1uF',g(66,26))
s.w(p('2'),g(72,34)); e=s.ser('R','10k',g(72,34),(-1,0),desc='With the Schottky: clamps a 5 V serial level to about 3.5 V at GPIO18'); s.w(e,g(46,34)); s.at(g(46,34),'H:MAXB_RX',(-1,0))
s.hang('1N5819WS','1N5819WS',g(54,34),'+3.3V',up=True,first='2',desc='Clamp to +3.3V')
s.at(p('3'),'NC'); s.w(p('4'),g(76,36),g(76,38)); s.at(g(76,38),'GND')
s.gbox(40,50,92,74,'Blue LEDs: PWM from GPIO15, needs +5V on')
j=nref('J'); s.ic('Connector','Screw_Terminal_01x02',j,'KF128-2.54-2P',TB2,g(80,57),'C474920','BLUE LED: 1 LED+ (from +5V through 47 ohm), 2 LED- (switched to ground by the FET; NOT ground)',text=(-2.54,6.35,-2.54,8.89))
p=lambda n:s.p(j,n); assert p('1')==g(78,57) and p('2')==g(78,58),(p('1'),p('2'))
s.w(g(58,57),g(64,57)); s.at(g(58,57),'+5V',L=1); e=s.ser('R1206','47',g(64,57),lcsc='C17969',desc='Blue LED current: (5 V - about 3.1 V) / 47 ohm = about 40 mA total for the two LEDs. This value sets the brightness'); s.w(e,p('1'))
qb=nref('Q'); s.ic('Transistor_FET','2N7002',qb,'AO3400A',SOT23,g(75,64),'C20917','Blue LED low-side switch, PWM from GPIO15. AO3400A: 48 mOhm max at 2.5 V gate drive, Vth 0.65 to 1.45 V; SOT-23 1 G, 2 S, 3 D',text=FETR)
assert s.p(qb,'3')==g(76,62) and s.p(qb,'2')==g(76,66) and s.p(qb,'1')==g(73,64)
s.w(p('2'),g(76,58),g(76,62)); s.at(s.p(qb,'2'),'GND',L=1)
s.w(s.p(qb,'1'),g(68,64)); e=s.ser('R','100',g(68,64),(-1,0),desc='Gate resistor'); s.w(e,g(46,64)); s.at(g(46,64),'H:BLUE_LED',(-1,0))
s.hang('R','100k',g(70,64),desc='Gate pull-down: LEDs off in reset and deep sleep')
s.gbox(98,12,146,42,'Buzzer: piezo, tone from GPIO45')
jb=nref('JP'); s.ic('Jumper','SolderJumper_3_Bridged12',jb,'3V3 / 5V','Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm',g(120,20),'','Buzzer supply: bridged 1-2 = +3.3V always on (default); cut and bridge 2-3 for +5V (louder, needs EN_5V)',text=(-5.08,-6.35,-5.08,-3.81))
assert s.p(jb,'1')==g(118,20) and s.p(jb,'3')==g(122,20) and s.p(jb,'2')==P(120*G,20*G+3.81)
s.w(s.p(jb,'1'),g(116,20)); s.at(g(116,20),'+3.3V',L=1); s.w(s.p(jb,'3'),g(124,20)); s.at(g(124,20),'+5V',L=1)
bz=nref('LS'); s.ic('Device','Buzzer',bz,'PKLCS1212E40A1-R1','easyeda:BUZ-SMD_PKLCS1212E40A1-R1',g(127,27),'C441747','Murata passive piezo sounder 12 x 12 x 3 mm, 4 kHz, 75 dB min at +/-1.5 Vo-p, -40 to +85 C, +/-12.5 Vo-p max',text=(5.08,-1.27,5.08,1.27))
assert s.p(bz,'1')==g(126,26) and s.p(bz,'2')==g(126,28)
s.w(s.p(jb,'2'),g(120,24),g(126,24),s.p(bz,'1')); a=s.hang('R','1k',g(120,24),None,desc='Discharges the piezo each half cycle (it is a capacitor)')
qz=nref('Q'); s.ic('Transistor_FET','2N7002',qz,'AO3400A',SOT23,g(119,32),'C20917','Buzzer low-side switch. AO3400A, logic level; SOT-23 1 G, 2 S, 3 D',text=FETR)
assert s.p(qz,'3')==g(120,30) and s.p(qz,'2')==g(120,34) and s.p(qz,'1')==g(117,32)
s.w(a,s.p(qz,'3')); s.w(s.p(bz,'2'),g(126,30),g(120,30)); s.at(s.p(qz,'2'),'GND',L=1)
s.w(s.p(qz,'1'),g(112,32)); e=s.ser('R','100',g(112,32),(-1,0),desc='Gate resistor'); s.w(e,g(104,32)); s.at(g(104,32),'H:BUZZER',(-1,0))
s.hang('R','10k',g(114,32),desc='Gate pull-down. Also holds the GPIO45 strap low at reset (through the 100 ohm)')
s.finish()

# ================================================================ TEST PADS AND MOUNTING HOLES
s=sheet('testpads.kicad_sch','Test pads','','A3')
# Test pads only where a net cannot be reached on an exposed pad, terminal or connector (Cameron, 2026-11-17).
# Rails, GND, SDA/SCL, RESET and the second UART pair are reachable elsewhere: see docs/schematic-notes.md 6.10
s.gbox(8,12,60,36,'UART0 console pads (ROM boot log if USB fails), 1.5 mm')
for i,(net,val) in enumerate((('SPARE_TX','TX GPIO43'),('SPARE_RX','RX GPIO44'))):
    x=16+12*i; s.tp(g(x,22),val); s.w(g(x,22),g(x,28)); s.at(g(x,28),'H:'+net,(0,1))
s.at(g(48,26),'PWR_FLAG'); s.w(g(48,26),g(48,28)); s.at(g(48,28),'GND')
# Qwiic / STEMMA QT: JST SH 4-pin, pin order 1 GND, 2 3.3 V, 3 SDA, 4 SCL (pads 5 and 6 are the mounting tabs)
mksym(s,'QWIIC',[('1','GND','passive','L',-1),('2','3V3','passive','L',0),('3','SDA','passive','L',1),('4','SCL','passive','L',2),('5','MP','passive','B',0),('6','MP','passive','B',0)],3,3,ref='J',desc='JST SH 4-pin Qwiic connector')
s.gbox(114,12,160,36,'Qwiic / STEMMA QT: auxiliary I2C devices, on the switched 3.3 V rail')
s.ic('v60','QWIIC','J111','QWIIC I2C','easyeda:CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN',g(140,24),'C160404','JST SM04B-SRSS-TB, Qwiic pin order: 1 GND, 2 3.3 V, 3 SDA, 4 SCL. Pin 2 is the SWITCHED rail +3.3V SW (EN_3V3SW): off in sleep. The rail switch (TPS22917) allows 2 A; the connector 1 A per contact',text=(-2.54,-12.7,-2.54,-10.16))
pq=lambda n:s.p('J111',n); assert pq('1')==g(136,23) and pq('4')==g(136,26) and pq('5')==g(140,28) and pq('6')==g(140,28)
s.w(pq('1'),g(132,23)); s.at(g(132,23),'GND',(-1,0)); s.w(pq('2'),g(128,24)); s.at(g(128,24),'G:+3.3V SW',(-1,0))
s.w(pq('3'),g(134,25),g(134,30),g(126,30)); s.at(g(126,30),'H:I2C_SDA',(-1,0)); s.w(pq('4'),g(135,26),g(135,32),g(126,32)); s.at(g(126,32),'H:I2C_SCL',(-1,0))
s.at(pq('5'),'GND',L=1)
s.gbox(8,74,60,82,'Mounting holes, M3, pad to ground')
for i in range(4):
    r='H%d'%(i+1); s.ic('Mechanical','MountingHole_Pad',r,'M3','MountingHole:MountingHole_3.2mm_M3_DIN965_Pad',g(16+10*i,76),'','Mounting hole M3',bom=False,text=(2.54,-1.27,2.54,1.27))
    s.w(s.p(r,'1'),g(16+10*i,79)); s.at(g(16+10*i,79),'GND')
s.finish()


# ================================================================ SHEETS CARRIED OVER FROM V5.2 (existing drawing kept, edits below)
def fix_terminal(s,ref,value,fp,lcsc,desc):
    """V5.2 terminal symbols have two pins per way (n_1, n_2); the screw terminal has one pad per way"""
    x=s.sym(ref); lid=uq(kid(x,'lib_id')[1])
    for sub in kids(s.libs[lid],'symbol'):
        for p in list(kids(sub,'pin')):
            n=uq(kid(p,'number')[1])
            if n.endswith('_2'): sub.remove(p)
            elif n.endswith('_1'): kid(p,'number')[1]=q(n[:-2]); kid(p,'name')[1]=q(n[:-2])
    for p in list(kids(x,'pin')): x.remove(p)
    i=x.index(kid(x,'instances'))
    for n in sorted(s.pins(x)): x.insert(i,['pin',q(n),['uuid',U()]])
    s.setprop(ref,'Value',value); s.setprop(ref,'Footprint',fp); s.setprop(ref,'LCSC',lcsc); s.setprop(ref,'Description',desc)
def rm_label(s,kind,name):
    for l in s.labels(kind,name): s.r.remove(l)
def carried(s,table):
    for ref,(val,fp,lcsc) in table.items():
        assert s.sym(ref) is not None,(s.file,ref)
        if val: s.setprop(ref,'Value',val)
        if ref.startswith('JP'): kid(s.sym(ref),'in_bom')[1]='no'
        if fp: s.setprop(ref,'Footprint',fp)
        s.setprop(ref,'LCSC',lcsc)
SOT363='Package_TO_SOT_SMD:SOT-363_SC-70-6'; JP3F='Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm'

# ---- Iridium: 9603N on its socket as V5.1, plus the unpopulated modem add-on header
s=sheet('iridium.kicad_sch','Iridium',src='iridium.kicad_sch',paper='A3')
s.rename('hierarchical_label','IRIDIUM_EN','IRI_ONOFF'); rm_label(s,'hierarchical_label','IRIDIUM_TX'); rm_label(s,'hierarchical_label','IRIDIUM_RX')
b=s.p('JP4','2'); assert b==P(217.17,97.79)
e=s.ser('R','1k',b,desc='Series resistor in the modem data output (DF_S_RX) to GPIO42'); s.w(e,(232.41,97.79)); s.at((232.41,97.79),'H:IRI_RX')
a=s.p('JP2','2'); assert a==P(189.23,95.25)
s.w(a,(189.23,82.55),(252.73,82.55)); s.at((252.73,82.55),'H:IRI_TX'); s.hang('R','100k',(240.03,82.55),desc='IRI_TX pull-down: no drive into an unpowered modem while GPIO41 floats')
s.box(157.48,132.08,309.88,205.74,'Modem add-on header (DNP): future LTE board INSTEAD of the 9603')
YJ=147.32; JX={}
for nm,x,dsc in (('EN',205.74,'Add-on pin 6: 1-2 (default) = IRI_ONOFF, 2-3 = ADDON_EN (GPIO48)'),('RX',237.49,'Add-on pin 5: 1-2 (default) = IRI_RX, 2-3 = SPARE2_RX (GPIO9)'),('TX',252.73,'Add-on pin 4: 1-2 (default) = IRI_TX, 2-3 = SPARE2_TX (GPIO40)')):
    r=nref('JP'); JX[nm]=r; s.ic('Jumper','SolderJumper_3_Bridged12',r,'ADD-ON '+nm,JP3F,(x,YJ),'',dsc,text=(-6.35,-6.35,-6.35,-3.81))
    assert s.p(r,'1')==P(x-5.08,YJ) and s.p(r,'3')==P(x+5.08,YJ) and s.p(r,'2')==P(x,YJ+3.81)
j=nref('J'); s.ic('Connector_Generic','Conn_01x08',j,'MODEM ADD-ON','Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',(287.02,167.64),'','Not fitted. 1 +5V switched, 2 GND, 3 +3.3V, 4 TX from MCU, 5 RX to MCU, 6 modem on/off, 7 status to MCU, 8 aux from expander',dnp=True,text=(3.81,-1.27,3.81,1.27))
p=lambda n:s.p(j,n); assert p('1')==P(281.94,160.02) and p('6')==P(281.94,172.72) and p('8')==P(281.94,177.8)
s.w(p('1'),(266.7,160.02),(266.7,157.48)); s.at((266.7,157.48),'+5V'); s.w(p('2'),(269.24,162.56)); s.at((269.24,162.56),'GND',(-1,0))
s.w(p('3'),(260.35,165.1),(260.35,157.48)); s.at((260.35,157.48),'+3.3V')
a0=s.hang('R','0',(252.73,153.67),None,desc='Series footprint in the add-on TX line'); s.w(s.p(JX['TX'],'2'),(252.73,153.67)); s.w(a0,(252.73,167.64),p('4'))
s.w(p('7'),(269.24,175.26)); e=s.ser('R','1k',(269.24,175.26),(-1,0),desc='Series resistor in the add-on status line to GPIO6'); s.w(e,(243.84,175.26)); s.at((243.84,175.26),'H:ADDON_STATUS',(-1,0))
s.hang('R','100k',(251.46,175.26),desc='ADDON_STATUS pull-down: low with no add-on fitted')
s.w(p('8'),(274.32,177.8),(274.32,190.5),(243.84,190.5)); s.at((243.84,190.5),'H:ADDON_AUX',(-1,0)); s.hang('R','100k',(264.16,190.5),desc='ADDON_AUX pull-down (expander P10 is an input after reset)')
s.w(s.p(JX['RX'],'2'),(237.49,170.18),(241.3,170.18)); e=s.ser('R','100',(241.3,170.18),desc='Limits the current if an add-on and the 9603 are both fitted and both drive RX',text=(-3.81,-5.08,-3.81,-2.54)); s.w(e,p('5'))
s.w(s.p(JX['EN'],'2'),(205.74,172.72),p('6'))
s.w((232.41,97.79),s.p(JX['RX'],'1')); s.w((247.65,82.55),s.p(JX['TX'],'1'))
b3=s.p(JX['RX'],'3'); s.w(b3,(b3[0],YJ+2.54)); s.at((b3[0],YJ+2.54),'H:SPARE2_RX',(0,1)); s.at(s.p(JX['TX'],'3'),'H:SPARE2_TX')
a1=s.p(JX['EN'],'1'); s.w(a1,(a1[0]-2.54,YJ)); s.at((a1[0]-2.54,YJ),'IRI_ONOFF',(-1,0))
b3=s.p(JX['EN'],'3'); s.w(b3,(b3[0]+2.54,YJ)); s.at((b3[0]+2.54,YJ),'H:ADDON_EN'); s.hang('R','100k',b3,desc='ADDON_EN pull-down')
carried(s,{'A2':('SS4-10-3.00-L-D-K-TR socket (9603N)','buoy_node:Iridium_9603','C5337023'),'C14':('100uF 6.3V',None,'C15008'),'D2':(None,None,'C2297'),'D3':(None,None,'C84256'),
           'R7':(None,None,'C23138'),'R8':(None,None,'C23138'),'R9':(None,None,'C21189'),'R10':(None,None,'C21189'),'R42':('3.3k',None,'C22978'),
           'JP2':('IRI TX',None,''),'JP4':('IRI RX',None,'')})
kid(s.sym('A2'),'in_bom')[1]='yes'; s.setprop('A2','Description','BOM line is the Samtec socket only, fitted by the assembler. The Iridium 9603N modem plugs into it and is fitted by the owner')
s.setprop('R42','Description','IRI_ONOFF pull-down: holds the modem off (0.23 V) against the GPIO39 reset pull-up')
s.finish()

# ---- GNSS and antenna switch: own power switch (fed from +3.3V SW) and a two-FET I2C isolator added
s=sheet('gnss.kicad_sch','GNSS and antenna',src='ublox-gps.kicad_sch')
s.rename('hierarchical_label','IRIDIUM_EN','IRI_ONOFF')
hit=0
for l in s.labels('global_label','+3.3V SW'):
    if s.lpt(l)==P(157.48,49.53): s.r.remove(l); s.at((157.48,49.53),'+3V3_GNSS',(0,-1)); hit+=1
assert hit==1
for nm in ('SDA','SCL'):
    l=s.labels('hierarchical_label',nm); assert len(l)==1 and s.lpt(l[0])[0]==146.05; s.r.remove(l[0])
s.box(17.78,22.86,93.98,66.04,'GNSS power switch, fed from +3.3V SW, off in reset')
sw=nref('U'); s.ic('Power_Management','TPS22917DBV',sw,'TPS22917DBVR',SOT236,(55.88,40.64),'C2681320','GNSS power switch. Fed from +3.3V SW so the GNSS is never powered with the bus unpowered')
p=lambda n:s.p(sw,n); assert p('1')==P(45.72,38.1) and p('3')==P(45.72,43.18) and p('6')==P(66.04,38.1) and p('5')==P(66.04,40.64)
s.w(p('1'),(35.56,38.1)); s.at((35.56,38.1),'G:+3.3V SW',(-1,0)); s.nc(sw,'4'); s.at(p('2'),'GND',L=1)
s.w(p('3'),(43.18,43.18),(43.18,53.34),(27.94,53.34)); s.at((27.94,53.34),'H:GNSS_EN',(-1,0)); s.hang('R','10k',(35.56,53.34),desc='GNSS_EN pull-down')
s.w(p('6'),(81.28,38.1)); s.at((81.28,38.1),'+3V3_GNSS'); s.w(p('5'),(68.58,40.64),(68.58,38.1)); s.hang('C','1uF',(73.66,38.1))
s.box_b(144.78,93.98,223.52,130.81,'I2C isolator: GNSS pins not driven while its rail is off')
for nm,cy,ypin in (('SDA',104.14,83.82),('SCL',119.38,86.36)):
    qn=nref('Q'); s.ic('Transistor_FET','BSS138',qn,'BSS138',SOT23,(172.72,cy),'C40912','I2C isolator FET: gate to the GNSS rail, source to the GNSS pin, drain to the bus',rot=270,text=(13.97,-2.54,13.97,0))
    S,D,Gt=s.p(qn,'2'),s.p(qn,'3'),s.p(qn,'1'); assert S==P(167.64,cy+2.54) and D==P(177.8,cy+2.54) and Gt==P(172.72,cy-5.08),(S,D,Gt)
    x=151.13 if nm=='SDA' else 148.59
    s.w((146.05,ypin),(x,ypin),(x,cy+2.54),S)
    a=s.hang('R','10k',(160.02,cy+2.54),None,up=True,desc='GNSS-side I2C pull-up to the GNSS rail'); s.w(a,Gt,(175.26,cy-5.08)); s.at((175.26,cy-5.08),'+3V3_GNSS')
    s.w(D,(205.74,cy+2.54)); s.at((205.74,cy+2.54),'H:I2C_'+nm)
s.set_pin_type('MAX-M10S',['6'],'passive'); s.set_pin_type('4259',['2','6'],'power_in'); s.set_pin_type('TPS22917',['5'],'passive')
# PE4259 draws 9 uA typ / 20 max (pSemi datasheet): its supply moves to the switched rail; 100k in CTRL limits the
# current if IRI_ONOFF is ever high with that rail off (CTRL is rated to VDD + 0.3 V)
pt=s.p('#PWR0109','1'); s.del_sym('#PWR0109'); s.at(pt,'G:+3.3V SW',(-1,0))
c4=s.p('IC1','4'); n=0
for wv in list(s.wires()):
    a_,b_=s.wpts(wv)
    if a_[1]==c4[1]==b_[1] and min(a_[0],b_[0])>=101.6 and max(a_[0],b_[0])<=c4[0]: s.r.remove(wv); n+=1
assert n>=1
e=s.ser('R','100k',(104.14,c4[1]),desc='Limits current into the PE4259 control pin if it is driven while the switched rail is off',text=(-3.81,-5.08,-3.81,-2.54)); s.w((101.6,c4[1]),(104.14,c4[1])); s.w(e,c4)
carried(s,{'U17':(None,'RF_GPS:ublox_MAX','C4153167'),'IC1':('PE4259-63',SOT363,'C470892'),'J14':(None,'buoy_node:HRS_U.FL-R-SMT-1_10_','C88373'),
           'J12':('SMA 132134','Connector_Coaxial:SMA_Amphenol_132134-11_Vertical','C3174425'),'BT1':('Keystone 2998, 6.8 mm cell',None,'C238096'),'C7':(None,None,'C14663'),
           'D5':('B5819W',None,'C8598'),'D6':('GPS red',None,'C71911'),'R48':(None,None,'C11702'),'R49':(None,None,'C22978'),'R50':(None,None,'C25804')})
s.finish()

# ---- Controller port (was Airmar): receive only. EN_12V is active high now, so the inverter pair makes /RE and the bias enable
s=sheet('controller-port.kicad_sch','Controller port',src='airmar.kicad_sch')
s.rename('hierarchical_label','~{ENABLE_12V}','EN_12V'); rm_label(s,'hierarchical_label','AIRMAR_TX'); rm_label(s,'hierarchical_label','AIRMAR_RX')
s.detach_pin('U3','3'); s.detach_pin('U5','3'); s.detach_pin('U3','2'); s.detach_pin('U3','5')
l=[l for l in s.labels('label','ENABLE_12V') if s.lpt(l)==P(105.41,95.25)]; assert len(l)==1; s.r.remove(l[0])
y1,y2,a2=s.p('U5','6'),s.p('U5','4'),s.p('U5','3'); assert y1==P(102.87,95.25) and y2==P(102.87,97.79) and a2==P(77.47,97.79)
s.rm_nc(y2); s.w(y2,(105.41,97.79)); s.at((105.41,97.79),'ENABLE_12V')
s.w(y1,(120.65,95.25),(120.65,92.71),s.p('U3','3')); s.w((120.65,95.25),(120.65,114.3),(72.39,114.3),(72.39,97.79),a2)
ro=s.p('U3','2'); s.w(ro,(135.89,90.17)); e=s.ser('R','1k',(135.89,90.17),(-1,0),desc='Series resistor in RO to GPIO4 (GPIO4 drives low for 60 us at power-up)',text=(-3.81,-5.08,-3.81,-2.54)); s.at(e,'H:CTRL_RX',(-1,0),L=1)
di=s.p('U3','5'); s.w(di,(138.43,97.79),(138.43,100.33))                 # DI to ground: the transmit side is not used
s.set_pin_type('MAX3491',['2'],'tri_state')
carried(s,{'U3':(None,'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm','C53286104'),'U5':(None,SOT363,'C50793'),'J9':('CONTROLLER KF128-2.54-4P','easyeda:CONN-TH_4P-P2.54_KF128-2.54-4P','C474922'),
           'R52':(None,None,'C23193'),'R53':(None,None,'C23193'),'D7':(None,None,'C32677')})
s.finish()

# ---- Pyranometer ADC: as V5.1, moved to the switched 3.3 V rail; screw terminal
s=sheet('adc.kicad_sch','Pyranometer ADC',src='adc.kicad_sch')
for r in ('#PWR097','#PWR095'):
    pt=s.p(r,'1'); s.del_sym(r); s.at(pt,'G:+3.3V SW',(0,-1))
s.rename('hierarchical_label','SCL','I2C_SCL'); s.rename('hierarchical_label','SDA','I2C_SDA')
fix_terminal(s,'J1','KF128-2.54-4P',TB4,'C474922','PYRANOMETERS: 1 AIN3, 2 AIN2, 3 AIN1, 4 AIN0. Land pattern: Phoenix MPT 2.54, to be checked against the KF128')
carried(s,{'U14':('ADS1115IDGSR','Package_SO:VSSOP-10_3x3mm_P0.5mm','C37593'),'C39':(None,None,'C15850'),'C41':(None,None,'C15850'),'C40':(None,None,'C49678'),
           'R2':(None,None,'C17414'),'R37':(None,None,'C17414'),'FB1':('1.5k@100MHz',None,'C96710'),'FB2':('1.5k@100MHz',None,'C96710')})
s.finish()

# ---- Top string port and the switched 3.3 V rail (from the V5.2 temperature-devices sheet)
s=sheet('top-string.kicad_sch','Top string and switched 3V3',src='temp-devices.kicad_sch')
for r in ('LED1','J15','R47','SW2','R14'): s.del_sym(r)
for nm in ('NEOPIXEL','AIR_TEMP_OW_DATA','~{ROM_SEARCH}'): rm_label(s,'hierarchical_label',nm)
for t in list(kids(s.r,'text')):
    if 'PHOENIX' in t[1] or 'MOLEX' in t[1]: s.r.remove(t)
s.prune()
s.rename('hierarchical_label','OW_DEVICE_ENABLE','EN_3V3SW'); s.rename('hierarchical_label','TOP_485_EN','TOP_DE'); s.rename('hierarchical_label','~{TOP_485_RE}','TOP_nRE')
s.rename('hierarchical_label','TOP_STRING_OW_DATA','TOP_RO_OW')
l=s.labels('global_label','SERIAL_2_IN'); assert len(l)==1; pt=s.lpt(l[0]); s.r.remove(l[0]); s.at(pt,'TOP_RO_OW',(-1,0))
l=s.labels('global_label','SERIAL_2_OUT'); assert len(l)==1; pt=s.lpt(l[0]); s.r.remove(l[0]); di=s.p('U15','4')
s.w(pt,(62.23,106.68),(62.23,121.92),(40.64,121.92)); s.at((40.64,121.92),'H:TOP_DI',(-1,0)); s.hang('R','100k',(48.26,121.92),desc='TOP_DI pull-down')
if pt!=di: s.w(pt,di)
fix_terminal(s,'J17','KF128-2.54-4P',TB4,'C474922','TOP STRING: 1 +3.3V SW, 2 one-wire data or RS-485 A (JP3), 3 RS-485 B, 4 GND. Land pattern: Phoenix MPT 2.54, to be checked against the KF128')
ct=s.p('U16','4'); assert ct==P(72.39,48.26) and s.p('U16','1')==P(72.39,45.72); s.rm_nc(ct)
_,e=s.two('C04','1nF',ct,(-1,0),ref='C149',desc='Slow start: CT to VIN, 1 nF gives about 1.6 ms rise (TPS22917 datasheet 9.3.2), about 40 mA inrush into the 20 uF on the sensor rail',text=(-3.81,5.08,-3.81,7.3)); s.w(e,(e[0],45.72))
s.set_pin_type('SP3485EN',['1'],'tri_state'); s.set_pin_type('TPS22917',['5'],'passive')
carried(s,{'U15':('SP3485EN-L/TR',None,'C8963'),'U16':('TPS22917DBVR',None,'C2681320'),'C6':(None,None,'C28323'),'R31':(None,None,'C25804'),'R39':(None,None,'C25804'),
           'R51':(None,None,'C25804'),'R45':('2.2k',None,'C4190'),'JP3':(None,JP3F,'')})
s.setprop('R45','Description','One-wire pull-up to +3.3V SW (DS28EA00 allows 0.3 to 2.2 k)')
# C6 had both ends on +3.3V on V5.1/V5.2 (it did nothing): its top end now goes to ground
c1,c2=s.p('C6','1'),s.p('C6','2'); top='1' if c1[1]<c2[1] else '2'; tp_=s.p('C6',top); assert s.detach_pin('C6',top)>=1; s.at(tp_,'GND',(0,-1),L=1)
s.box(109.22,134.62,187.96,172.72,'I2C bus pull-ups, to the switched rail so no sensor sees a high bus while unpowered')
s.at((132.08,147.32),'G:+3.3V SW',(-1,0)); s.w((132.08,147.32),(147.32,147.32))
a=s.hang('R','2.2k',(137.16,147.32),None,desc='I2C SDA pull-up to +3.3V SW'); s.w(a,(137.16,160.02),(154.94,160.02)); s.at((154.94,160.02),'H:I2C_SDA')
a=s.hang('R','2.2k',(147.32,147.32),None,desc='I2C SCL pull-up to +3.3V SW'); s.w(a,(154.94,154.94)); s.at((154.94,154.94),'H:I2C_SCL')
s.finish()

# ================================================================ ROOT SHEET AND PROJECT
def build_root():
    f=NAME+'.kicad_sch'
    r=['kicad_sch',['version','20250114'],['generator',q('eeschema')],['generator_version',q('9.0')],['uuid',q(ROOT_UUID)],['paper',q('A3')],
       ['title_block',['title',q('SIMB3 main board V6.0')],['rev',q('6.0')],['comment','1',q('Generated by tools/make_v60.py. Each block is one sheet; signals join by name on this page.')]],['lib_symbols']]
    x,y,W=20.32,25.4,45.72; col_w=81.28; ymax=270
    def eff(j): return ['effects',['font',['size','1.27','1.27']],['justify']+j.split()]
    for page,sh in enumerate(SHEETS,2):
        names=sorted({uq(l[1]) for l in kids(sh.r,'hierarchical_label')})
        h=max(len(names),2)*2.54+5.08
        if y+h>ymax: x+=col_w; y=25.4
        node=['sheet',['at',fnum(x),fnum(y)],['size',fnum(W),fnum(h)],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes'],['dnp','no'],
              ['stroke',['width','0.1524'],['type','solid']],['fill',['color','255','255','194','1.0']],['uuid',q(sh.uuid)],
              ['property',q('Sheetname'),q(sh.name),['at',fnum(x),fnum(y-0.7),'0'],eff('left bottom')],
              ['property',q('Sheetfile'),q(sh.file),['at',fnum(x),fnum(y+h+0.6),'0'],eff('left top')]]
        for i,n in enumerate(names):
            py=y+3.81+i*2.54; pt=P(x+W,py)
            node.append(['pin',q(n),'bidirectional',['at',fnum(pt[0]),fnum(pt[1]),'0'],['uuid',U()],eff('right')])
            e=P(pt[0]+2.54,py); r.append(_wire(pt,e))
            r.append(['label',q(n),['at',fnum(e[0]),fnum(e[1]),'0'],eff('left bottom'),['uuid',U()]])
        node.append(['instances',['project',q(NAME),['path',q('/'+ROOT_UUID),['page',q(str(page))]]]])
        r.append(node); y+=h+10.16
    r.append(['sheet_instances',['path',q('/'),['page',q('1')]]]); r.append(['embedded_fonts','no'])
    save(f,r)
    # every sheet label must meet at least one other sheet
    use={}
    for sh in SHEETS:
        for n in {uq(l[1]) for l in kids(sh.r,'hierarchical_label')}: use.setdefault(n,[]).append(sh.file)
    for n,fs in sorted(use.items()):
        if len(fs)<2: print('  !! sheet label %s appears only on %s'%(n,fs[0]))
def build_pro():
    p=json.load(open(REF+'simb3-main-board-pcb-v5.2.kicad_pro'))
    p['meta']['filename']=NAME+'.kicad_pro'
    p['sheets']=[[ROOT_UUID,'Root']]+[[sh.uuid,sh.name] for sh in SHEETS]
    json.dump(p,open(NAME+'.kicad_pro','w'),indent=2)
build_root(); build_pro()
print('sheets:',len(SHEETS),' new part references:',dict(sorted(_cnt.items())))
