"""Schematic editing helpers on top of sx.py: pin positions, pruning of dangling wiring, adding stub-and-label parts."""
import sys,os,uuid,math,copy
sys.path.insert(0,os.path.dirname(__file__))
from sx import *
def R(v): return round(float(v),4)
def P(x,y): return (R(x),R(y))
class Sheet:
    def __init__(s,path):
        s.path=path; s.r=load(path); s.libs={uq(l[1]):l for l in kids(kid(s.r,'lib_symbols'),'symbol')}
    def save(s): save(s.path,s.r)
    def libpins(s,lib_id,unit):
        out=[]
        for sub in kids(s.libs[lib_id],'symbol'):
            u=int(uq(sub[1]).rsplit('_',2)[-2])
            if u not in (0,unit): continue
            for p in kids(sub,'pin'):
                a=kid(p,'at'); out.append((uq(kid(p,'number')[1]),uq(kid(p,'name')[1]),float(a[1]),float(a[2]),p[1]))
        return out
    def pins(s,sym):
        at=kid(sym,'at'); sx_,sy_,rot=float(at[1]),float(at[2]),int(float(at[3])) if len(at)>3 else 0
        mir=kid(sym,'mirror'); mir=mir[1] if mir else None
        lib=uq(kid(sym,'lib_id')[1]); unit=int(kid(sym,'unit')[1])
        out={}
        for num,name,px,py,typ in s.libpins(lib,unit):
            x,y=px,-py
            c,sn={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[rot%360]
            x,y=x*c + y*sn, -x*sn + y*c
            if mir=='x': y=-y
            if mir=='y': x=-x
            out[num]=(P(sx_+x,sy_+y),name,typ)
        return out
    def symbols(s): return kids(s.r,'symbol')
    def sym(s,ref):
        for x in s.symbols():
            if pval(x,'Reference')==ref: return x
    def wires(s): return kids(s.r,'wire')
    @staticmethod
    def wpts(w):
        pts=kid(w,'pts'); return [P(xy[1],xy[2]) for xy in kids(pts,'xy')]
    def anchors(s):
        """points where something other than a wire attaches: pins, labels, sheet pins, no_connects"""
        a={}
        for x in s.symbols():
            for num,(pt,name,typ) in s.pins(x).items(): a.setdefault(pt,[]).append(('pin',pval(x,'Reference'),num))
        for t in ('label','global_label','hierarchical_label'):
            for l in kids(s.r,t):
                at=kid(l,'at'); a.setdefault(P(at[1],at[2]),[]).append((t,uq(l[1])))
        for sh in kids(s.r,'sheet'):
            for p in kids(sh,'pin'):
                at=kid(p,'at'); a.setdefault(P(at[1],at[2]),[]).append(('sheetpin',uq(p[1])))
        return a
    def remove(s,node): s.r.remove(node)
    def del_sym(s,ref):
        x=s.sym(ref); assert x is not None,ref; s.r.remove(x)
    def prune(s,verbose=False):
        """remove wires with a free end, then labels/power symbols/no-connects/junctions attached to nothing"""
        def onseg(p,a,b):
            if p==a or p==b: return False
            cr=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
            if abs(cr)>1e-6: return False
            return min(a[0],b[0])-1e-6<=p[0]<=max(a[0],b[0])+1e-6 and min(a[1],b[1])-1e-6<=p[1]<=max(a[1],b[1])+1e-6
        n=0
        while True:
            changed=False
            anc=s.anchors(); ws=s.wires(); segs=[s.wpts(w) for w in ws]
            ends={}
            for sg in segs:
                for p in sg: ends[p]=ends.get(p,0)+1
            juncs={P(kid(j,'at')[1],kid(j,'at')[2]) for j in kids(s.r,'junction')}
            ncs={P(kid(j,'at')[1],kid(j,'at')[2]) for j in kids(s.r,'no_connect')}
            def attached(p,self_seg):
                if p in anc or p in ncs: return True
                if ends.get(p,0)>1: return True
                for sg in segs:
                    if sg is not self_seg and onseg(p,sg[0],sg[1]): return True
                return False
            for w,sg in zip(ws,segs):
                fa,fb=not attached(sg[0],sg),not attached(sg[1],sg)
                if fa or fb:
                    inner=[p for p in anc if onseg(p,sg[0],sg[1])]
                    if inner and not (fa and fb):
                        # a label or pin sits on the wire: trim the free end back to it instead of deleting
                        keep=sg[1] if fa else sg[0]
                        far=max(inner,key=lambda p:abs(p[0]-keep[0])+abs(p[1]-keep[1]))
                        xy=kids(kid(w,'pts'),'xy')[0 if fa else 1]; xy[1]=fnum(far[0]); xy[2]=fnum(far[1])
                        if verbose: print('  trim wire',sg,'to',far)
                    else:
                        s.r.remove(w)
                        if verbose: print('  prune wire',sg)
                    changed=True; n+=1
            if changed: continue
            # isolated power symbols / labels / no-connects / junctions
            wirepts=set(ends)
            def touches_wire(p):
                return p in wirepts or any(onseg(p,sg[0],sg[1]) for sg in segs)
            pinpts={}
            for x in s.symbols():
                for num,(pt,name,typ) in s.pins(x).items(): pinpts.setdefault(pt,[]).append(x)
            for x in list(s.symbols()):
                if uq(kid(x,'lib_id')[1]).startswith('power:'):
                    pt=list(s.pins(x).values())[0][0]
                    if not touches_wire(pt) and len(pinpts[pt])==1 and not any(k[0]!='pin' for k in anc.get(pt,[])):
                        s.r.remove(x); changed=True
                        if verbose: print('  prune power',pval(x,'Value'),pt)
            for t in ('label','global_label','hierarchical_label'):
                for l in list(kids(s.r,t)):
                    at=kid(l,'at'); pt=P(at[1],at[2])
                    if not touches_wire(pt) and pt not in pinpts:
                        if t=='hierarchical_label': print('  !! orphan hier label',uq(l[1]),'in',s.path); continue
                        s.r.remove(l); changed=True
                        if verbose: print('  prune label',uq(l[1]),pt)
            for j in list(kids(s.r,'no_connect')):
                pt=P(kid(j,'at')[1],kid(j,'at')[2])
                if pt not in pinpts and not touches_wire(pt): s.r.remove(j); changed=True
            for j in list(kids(s.r,'junction')):
                pt=P(kid(j,'at')[1],kid(j,'at')[2])
                cnt=ends.get(pt,0)+sum(1 for sg in segs if onseg(pt,sg[0],sg[1]))*2+(1 if pt in pinpts else 0)
                if cnt<3: s.r.remove(j); changed=True
            if not changed: break
        return n
if __name__=='__main__':
    # calibration: fraction of pins that land on a wire end / label / nc
    for p in sys.argv[1:]:
        s=Sheet(p); pts=set()
        for w in s.wires(): pts.update(s.wpts(w))
        for t in ('label','global_label','hierarchical_label','no_connect'):
            for l in kids(s.r,t): a=kid(l,'at'); pts.add(P(a[1],a[2]))
        allp={}
        for x in s.symbols():
            for num,(pt,name,typ) in s.pins(x).items(): allp.setdefault(pt,[]).append((pval(x,'Reference'),num))
        tot=hit=0; miss=[]
        for pt,l in allp.items():
            for it in l:
                tot+=1
                if pt in pts or len(l)>1: hit+=1
                else: miss.append(it)
        print(p,hit,'/',tot,miss[:12])

# ---------- editing helpers ----------
KLIB='/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
def U(): return q(str(uuid.uuid4()))
def fnum(v): return ('%.4f'%v).rstrip('0').rstrip('.')
def _eff(just=None,hide=False):
    e=['effects',['font',['size','1.27','1.27']]]
    if just: e.append(['justify']+just.split())
    if hide: e.append(['hide','yes'])
    return e
def _wire(a,b): return ['wire',['pts',['xy',fnum(a[0]),fnum(a[1])],['xy',fnum(b[0]),fnum(b[1])]],['stroke',['width','0'],['type','default']],['uuid',U()]]
class Ed(Sheet):
    _pwr=9000
    def path_of(s):
        for x in s.symbols():
            i=kid(x,'instances')
            if i: return kid(i,'project')[1], kid(kid(i,'project'),'path')[1]
    def import_lib(s,lib,name):
        lid=lib+':'+name
        if lid in s.libs: return lid
        L=load(KLIB+lib+'.kicad_sym'); d={uq(x[1]):x for x in kids(L,'symbol')}
        node=copy.deepcopy(d[name]); ext=kid(node,'extends')
        if ext:
            par=copy.deepcopy(d[uq(ext[1])]); pn=uq(ext[1])
            for sub in kids(par,'symbol'): sub[1]=q(uq(sub[1]).replace(pn,name,1))
            for p in kids(node,'property'):
                for i,pp in enumerate(par):
                    if isinstance(pp,list) and pp[0]=='property' and pp[1]==p[1]: par[i]=p
            node=par
        node[1]=q(lid); kid(s.r,'lib_symbols').append(node); s.libs[lid]=node; return lid
    def pinang(s,sym,num):
        lib=uq(kid(sym,'lib_id')[1]); unit=int(kid(sym,'unit')[1])
        for sub in kids(s.libs[lib],'symbol'):
            for p in kids(sub,'pin'):
                if uq(kid(p,'number')[1])==num:
                    a=kid(p,'at'); ang=int(float(a[3]))
                    # outward direction in lib coords is opposite the pin angle
                    dx,dy={0:(-1,0),90:(0,-1),180:(1,0),270:(0,1)}[ang]
                    x,y=dx,-dy
                    at=kid(sym,'at'); rot=int(float(at[3])) if len(at)>3 else 0
                    c,sn={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[rot%360]
                    x,y=x*c+y*sn,-x*sn+y*c
                    m=kid(sym,'mirror'); m=m[1] if m else None
                    if m=='x': y=-y
                    if m=='y': x=-x
                    return (round(x),round(y))
    def add_label(s,pt,name,d,kind='label'):
        ang={(1,0):0,(-1,0):180,(0,-1):90,(0,1):270}[d]
        just='left' if ang in(0,90) else 'right'
        if kind=='label':
            s.r.append(['label',q(name),['at',fnum(pt[0]),fnum(pt[1]),str(ang)],_eff(just+' bottom'),['uuid',U()]])
        else:
            s.r.append(['global_label',q(name),['shape','input'],['at',fnum(pt[0]),fnum(pt[1]),str(ang)],['fields_autoplaced','yes'],_eff(just),['uuid',U()],
                ['property',q('Intersheetrefs'),q('${INTERSHEET_REFS}'),['at',fnum(pt[0]),fnum(pt[1]),'0'],_eff(just,True)]])
    def add_hier(s,pt,name,d):
        ang={(1,0):0,(-1,0):180,(0,-1):90,(0,1):270}[d]
        s.r.append(['hierarchical_label',q(name),['shape','input'],['at',fnum(pt[0]),fnum(pt[1]),str(ang)],_eff('left' if ang in(0,90) else 'right'),['uuid',U()]])
    def add_sheet_pin(s,sheetname,pin,pt,side,label,L=2.54):
        for sh in kids(s.r,'sheet'):
            if pval(sh,'Sheetname')==sheetname:
                ang,d,just=(0,(1,0),'right') if side=='R' else (180,(-1,0),'left')
                i=max(k for k,c in enumerate(sh) if isinstance(c,list) and c[0]=='pin')
                sh.insert(i+1,['pin',q(pin),'input',['at',fnum(pt[0]),fnum(pt[1]),str(ang)],['uuid',U()],_eff(just)])
                s.connect(pt,d,label,L); return
        raise KeyError(sheetname)
    def set_pin_type(s,libsub,pins,typ):
        n=0
        for lid,node in s.libs.items():
            if libsub not in lid: continue
            for sub in kids(node,'symbol'):
                for p in kids(sub,'pin'):
                    if pins=='unspecified':
                        if p[1]=='unspecified': p[1]=typ; n+=1
                    elif uq(kid(p,'number')[1]) in pins: p[1]=typ; n+=1
        return n
    def add_power(s,pt,net,d=(0,1)):
        lid=s.import_lib('power',net)
        proj,path=s.path_of(); Ed._pwr+=1; ref='#PWR%d'%Ed._pwr
        rot=0
        if net=='GND': rot={(0,1):0,(1,0):90,(0,-1):180,(-1,0):270}[d]
        else: rot={(0,-1):0,(-1,0):90,(0,1):180,(1,0):270}[d]
        def pr(n,v,hide,dy=0): return ['property',q(n),q(v),['at',fnum(pt[0]),fnum(pt[1]+dy),'0'],_eff(None,hide)]
        s.r.append(['symbol',['lib_id',q(lid)],['at',fnum(pt[0]),fnum(pt[1]),str(rot)],['unit','1'],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes'],['dnp','no'],['uuid',U()],
            pr('Reference',ref,True),pr('Value',net,False,3.81 if net=='GND' else -3.81),pr('Footprint','',True),pr('Datasheet','',True),pr('Description','',True),
            ['pin',q('1'),['uuid',U()]],['instances',['project',proj,['path',path,['reference',q(ref)],['unit','1']]]]])
    def connect(s,pt,d,net,L=2.54):
        """stub from pt in direction d, ending in a label / global label / power symbol / no-connect"""
        if net=='NC':
            s.r.append(['no_connect',['at',fnum(pt[0]),fnum(pt[1])],['uuid',U()]]); return
        e=P(pt[0]+d[0]*L,pt[1]+d[1]*L); s.r.append(_wire(pt,e))
        if net in('GND','+3.3V','+5V','+12V'): s.add_power(e,net,d)
        elif net.startswith('G:'): s.add_label(e,net[2:],d,'global')
        elif net.startswith('H:'): s.add_hier(e,net[2:],d)
        else: s.add_label(e,net,d)
    def pin_connect(s,ref,num,net,L=2.54):
        x=s.sym(ref); pt=s.pins(x)[num][0]; s.connect(pt,s.pinang(x,num),net,L)
    def add_part(s,lib,name,ref,value,fp,at,nets,rot=0,props=None,L=2.54,text='top'):
        lid=s.import_lib(lib,name); proj,path=s.path_of()
        at=(round(at[0]/1.27)*1.27,round(at[1]/1.27)*1.27)
        def pr(n,v,hide,dy=0): return ['property',q(n),q(v),['at',fnum(at[0]),fnum(at[1]+dy),'0'],_eff(None,hide)]
        libn=s.libs[lid]
        ds=pval(libn,'Datasheet') or ''; desc=pval(libn,'Description') or ''
        sym=['symbol',['lib_id',q(lid)],['at',fnum(at[0]),fnum(at[1]),str(rot)],['unit','1'],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes'],['dnp','no'],['uuid',U()],
            (pr('Reference',ref,False,-7.62) if text=='top' else ['property',q('Reference'),q(ref),['at',fnum(at[0]+text[0]),fnum(at[1]+text[1]),'90' if rot in(90,270) else '0'],_eff('left')]),
            (pr('Value',value,False,-5.08) if text=='top' else ['property',q('Value'),q(value),['at',fnum(at[0]+text[2]),fnum(at[1]+text[3]),'90' if rot in(90,270) else '0'],_eff('left')]),pr('Footprint',fp,True),pr('Datasheet',ds,True),pr('Description',desc,True)]
        for k,v in (props or {}).items(): sym.append(pr(k,v,True))
        nums=[n for n,_,_,_,_ in s.libpins(lid,1)]
        for n in nums: sym.append(['pin',q(n),['uuid',U()]])
        sym.append(['instances',['project',proj,['path',path,['reference',q(ref)],['unit','1']]]])
        s.r.append(sym)
        if nets is None: return sym
        missing=set(nums)-set(nets)
        assert not missing,(ref,'pins without nets',missing)
        done=set()
        for n,net in nets.items():
            pt=s.pins(sym)[n][0]
            if pt in done: continue
            done.add(pt); s.pin_connect(ref,n,net,L)
        return sym
    def pin(s,ref,num): return s.pins(s.sym(ref))[num][0]
    def W(s,*pts):
        for a,b in zip(pts,pts[1:]): s.r.append(_wire(P(*a),P(*b)))
    def J(s,*pts):
        for pt in pts: s.r.append(['junction',['at',fnum(pt[0]),fnum(pt[1])],['diameter','0'],['color','0','0','0','0'],['uuid',U()]])
    def box(s,x1,y1,x2,y2,title):
        s.r.append(['polyline',['pts']+[['xy',fnum(x),fnum(y)] for x,y in ((x1,y1),(x2,y1),(x2,y2),(x1,y2),(x1,y1))],['stroke',['width','0.508'],['type','dash'],['color','132','0','0','1']],['uuid',U()]])
        s.r.append(['text',q(title),['exclude_from_sim','no'],['at',fnum(x1+2.54),fnum(y1+6.35),'0'],['effects',['font',['size','2.54','2.54'],['italic','yes']],['justify','left','bottom']],['uuid',U()]])
    def rm_wire(s,a,b):
        for w in list(s.wires()):
            if set(s.wpts(w))=={P(*a),P(*b)}: s.r.remove(w); return
        raise KeyError((a,b))
    def rm_junction(s,pt):
        for j in list(kids(s.r,'junction')):
            if P(kid(j,'at')[1],kid(j,'at')[2])==P(*pt): s.r.remove(j)
    def detach_pin(s,ref,num):
        """remove the wire run leaving a pin up to the first junction / branch / anchor"""
        x=s.sym(ref); pt=s.pins(x)[num][0]; cur=pt; removed=0
        while True:
            anc=s.anchors(); ws=[(w,s.wpts(w)) for w in s.wires()]
            here=[(w,sg) for w,sg in ws if cur in sg]
            if cur!=pt:
                juncs={P(kid(j,'at')[1],kid(j,'at')[2]) for j in kids(s.r,'junction')}
                others=[a for a in anc.get(cur,[])]
                mid=any(_on(cur,sg) for w,sg in ws)
                if len(here)!=1 or others or cur in juncs or mid: break
            if not here: break
            if cur==pt and len(here)!=1: raise Exception('pin %s.%s has %d wires'%(ref,num,len(here)))
            w,sg=here[0]; s.r.remove(w); removed+=1; cur=sg[1] if sg[0]==cur else sg[0]
        return removed
    def unconnected_pins(s):
        pts=set()
        for w in s.wires(): pts.update(s.wpts(w))
        for t in ('label','global_label','hierarchical_label','no_connect'):
            for l in kids(s.r,t): a=kid(l,'at'); pts.add(P(a[1],a[2]))
        allp={}
        for x in s.symbols():
            for num,(pt,name,typ) in s.pins(x).items(): allp.setdefault(pt,[]).append((pval(x,'Reference'),num,name))
        return [it for pt,l in allp.items() if pt not in pts and len(l)==1 for it in l]
def _on(p,sg):
    a,b=sg
    if p==a or p==b: return False
    cr=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    return abs(cr)<1e-6 and min(a[0],b[0])-1e-6<=p[0]<=max(a[0],b[0])+1e-6 and min(a[1],b[1])-1e-6<=p[1]<=max(a[1],b[1])+1e-6
