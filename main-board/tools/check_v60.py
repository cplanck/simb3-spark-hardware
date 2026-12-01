"""Checks and outputs for the V6.0 schematic. Run after tools/make_v60.py.
  python3 tools/check_v60.py            netlist, ERC, footprint/pad check, docs/schematic-netlist.txt, PDF
  python3 tools/check_v60.py --jlc      also query JLCPCB for every LCSC number and write docs/bom-jlc.json
Only LCSC part numbers are sent to JLCPCB."""
import sys,os,json,subprocess,collections,re,time,urllib.request
import xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__)); PRJ=os.path.dirname(HERE); os.chdir(PRJ); sys.path.insert(0,HERE)
from sx import *
NAME='simb3-main-board-pcb-v6.0'; K='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
STOCK='/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
BUILD=os.environ.get('SIMB3_BUILD',os.path.expanduser('~/Library/Caches/simb3-main-board-pcb-v6.0')); os.makedirs(BUILD,exist_ok=True)
def run(*a): return subprocess.run([K]+list(a),capture_output=True,text=True)
run('sch','export','netlist','--format','kicadxml','-o',BUILD+'/netlist.xml',NAME+'.kicad_sch')
run('sch','erc','--severity-all','--format','json','-o',BUILD+'/erc.json',NAME+'.kicad_sch')
r=run('sch','export','pdf','-o','docs/simb3-main-board-v6.0-schematic.pdf',NAME+'.kicad_sch')
import glob,shutil
shutil.rmtree('docs/schematic-pages',ignore_errors=True); os.makedirs('docs/schematic-pages')
subprocess.run(['pdftoppm','-r','110','-png','docs/simb3-main-board-v6.0-schematic.pdf','docs/schematic-pages/page'])
for f in glob.glob('docs/schematic-pages/page-*.png'):
    n=int(re.search(r'page-(\d+)\.png',f).group(1)); os.rename(f,'docs/schematic-pages/page-%02d.png'%n)
root=ET.parse(BUILD+'/netlist.xml').getroot()
comps={}
for c in root.find('components'):
    f={x.get('name'):(x.text or '') for x in (c.find('fields') if c.find('fields') is not None else [])}
    props={x.get('name'):x.get('value') for x in c.findall('property')}
    comps[c.get('ref')]=dict(value=c.findtext('value') or '',fp=c.findtext('footprint') or '',lcsc=f.get('LCSC',''),desc=c.findtext('description') or f.get('Description',''),
        sheet=c.find('sheetpath').get('names'),dnp='dnp' in props,nobom='exclude_from_bom' in props,pins={})
nets=collections.OrderedDict()
for n in root.find('nets'):
    nodes=[(x.get('ref'),x.get('pin'),x.get('pinfunction') or '') for x in n]; nets[n.get('name')]=nodes
    for ref,pin,fn in nodes: comps[ref]['pins'][pin]=(n.get('name'),fn)
def key(ref):
    m=re.match(r'([A-Za-z#]+)(\d+)',ref); return (m.group(1),int(m.group(2))) if m else (ref,0)
def pkey(p):
    m=re.match(r'([A-Za-z]*)(\d*)',p); return (m.group(1),int(m.group(2) or 0))
# ---- netlist text
o=['SIMB3 main board V6.0: schematic netlist, from kicad-cli (%d components, %d nets)'%(len(comps),len(nets)),'','NETS','----']
for name in sorted(nets,key=lambda s:(s.startswith('unconnected-'),s.startswith('Net-('),s.lstrip('/').lower())):
    o.append('%-34s %s'%(name,' '.join('%s.%s'%(a,b) for a,b,_ in sorted(nets[name],key=lambda t:(key(t[0]),pkey(t[1]))))))
o+=['','COMPONENTS (pin: net)','----']
for ref in sorted(comps,key=key):
    c=comps[ref]; flags=(' DNP' if c['dnp'] else '')+(' not-in-BOM' if c['nobom'] else '')
    o.append('%s  %s  [%s]  LCSC %s  sheet %s%s'%(ref,c['value'],c['fp'],c['lcsc'] or '-',c['sheet'],flags))
    for p in sorted(c['pins'],key=pkey):
        nn,fn=c['pins'][p]; o.append('    %-4s %-18s %s'%(p,fn,nn))
open('docs/schematic-netlist.txt','w').write('\n'.join(o)+'\n')
# ---- ERC
d=json.load(open(BUILD+'/erc.json')); cnt=collections.Counter(); bad=[]
ALLOWED=('lib_symbol_issues','lib_symbol_mismatch','footprint_link_issues')
for sh in d.get('sheets',[]):
    for v in sh.get('violations',[]):
        cnt[v['type']]+=1
        if v['type'] not in ALLOWED:
            bad.append('%s %s %s: %s | %s'%(sh['path'],v['severity'],v['type'],v['description'],' ; '.join('%s @(%.2f,%.2f)'%(i['description'],i['pos']['x']*100,i['pos']['y']*100) for i in v.get('items',[]))))
print('ERC:',dict(cnt)); print('ERC violations other than library-link warnings: %d'%len(bad))
for b in bad: print('  ',b[:300])
# ---- footprints: file exists, and every symbol pin has a pad of that number
LIBS={m.group(1):m.group(2).replace('${KIPRJMOD}/','') for m in re.finditer(r'\(name "([^"]+)"\)\(type "KiCad"\)\(uri "([^"]+)"\)',open('fp-lib-table').read())}
def fpfile(fp):
    lib,name=fp.split(':',1)
    for p in ('%s/%s.kicad_mod'%(LIBS.get(lib,'lib/%s.pretty'%lib),name),STOCK+'%s.pretty/%s.kicad_mod'%(lib,name)):
        if os.path.exists(p): return p
cache={}; nfp=0; fperr=[]
for ref in sorted(comps,key=key):
    c=comps[ref]
    if not c['fp']: fperr.append('%s has no footprint'%ref); continue
    if c['fp'] not in cache:
        p=fpfile(c['fp']) if ':' in c['fp'] else None
        cache[c['fp']]=None if p is None else {uq(x[1]) for x in kids(load(p),'pad')}
    pads=cache[c['fp']]
    if pads is None: fperr.append('%s: footprint %s not found'%(ref,c['fp'])); continue
    nfp+=1
    miss=[p for p in c['pins'] if p not in pads]
    if miss: fperr.append('%s (%s, %s): pins without a pad: %s; pads are %s'%(ref,c['value'],c['fp'],miss,sorted(pads)))
print('footprints: %d components checked against %d footprint files; problems: %d'%(nfp,len(cache),len(fperr)))
for e in fperr: print('  ',e)
# ---- parts without an LCSC number
no=[r for r in sorted(comps,key=key) if not comps[r]['lcsc'] and not comps[r]['nobom'] and not comps[r]['dnp']]
print('fitted BOM parts without an LCSC number:',' '.join('%s(%s)'%(r,comps[r]['value']) for r in no) or 'none')
# ---- BOM
bom=collections.OrderedDict()
for ref in sorted(comps,key=key):
    c=comps[ref]
    if c['nobom']: continue
    k=(c['value'],c['fp'],c['lcsc'],c['dnp']); bom.setdefault(k,[]).append(ref)
json.dump([dict(value=k[0],fp=k[1],lcsc=k[2],dnp=k[3],refs=v) for k,v in bom.items()],open(BUILD+'/bom.json','w'),indent=1)
if '--jlc' in sys.argv:
    UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
    out={}
    for code in sorted({k[2] for k in bom if k[2]}):
        req=urllib.request.Request('https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList',data=json.dumps({'keyword':code,'currentPage':1,'pageSize':8}).encode(),headers={'Content-Type':'application/json','User-Agent':UA})
        hit=None
        for _ in range(3):
            try:
                L=(json.load(urllib.request.urlopen(req,timeout=25)).get('data') or {}).get('componentPageInfo',{}).get('list') or []
                hit=[c for c in L if c.get('componentCode')==code]; break
            except Exception as e: time.sleep(2)
        if hit: c=hit[0]; out[code]=dict(model=c.get('componentModelEn'),brand=c.get('componentBrandEn'),pkg=c.get('componentSpecificationEn'),stock=c.get('stockCount'),type={'base':'Basic','expand':'Extended'}.get(c.get('componentLibraryType'),c.get('componentLibraryType')),desc=c.get('describe'))
        else: out[code]=None
    json.dump(out,open('docs/bom-jlc.json','w'),indent=1)
    for k,v in bom.items():
        j=out.get(k[2]) if k[2] else None
        print('%-22s %-10s %-3d %-8s %-28s %s'%(k[0][:22],k[2] or '-',len(v),(j or {}).get('type','?') if k[2] else '',(j or {}).get('model','NOT FOUND')[:28] if k[2] else '',((j or {}).get('desc') or '')[:60] if k[2] else ' '.join(v[:6])))
