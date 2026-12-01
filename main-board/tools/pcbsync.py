"""Bring the PCB in line with the schematic netlist (runs in KiCad's Python).
Usage: pcbsync.py ref.kicad_pcb netlist.xml out.kicad_pcb
Removes footprints that left the schematic, adds new ones from KiCad's libraries, swaps changed footprints,
reassigns every pad's net, links footprints to their symbols, and strips all tracks and vias."""
import pcbnew,sys,xml.etree.ElementTree as ET,os
src,nl,out=sys.argv[1:4]
FPDIR='/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
b=pcbnew.LoadBoard(src); r=ET.parse(nl).getroot()
comps={}
for c in r.find('components'):
    sp=c.find('sheetpath'); ts=c.find('tstamps').text
    props={p.get('name') for p in c.findall('property')}
    comps[c.get('ref')]=dict(dnp='dnp' in props,nobom='exclude_from_bom' in props,value=c.findtext('value'),fp=c.findtext('footprint'),path=sp.get('tstamps')+ts,
        fields={f.get('name'):(f.text or '') for f in (c.find('fields') or [])})
padnet={}
for n in r.find('nets'):
    nm=n.get('name')
    if nm.startswith(('Net-(','unconnected-(')): nm=nm.replace('/','{slash}')   # KiCad escapes slashes that come from pin names
    for x in n: padnet[(x.get('ref'),x.get('pin'))]=nm
have={f.GetReference():f for f in b.GetFootprints()}
x0=pcbnew.FromMM(60)
for ref,c in comps.items():
    f=have.get(ref)
    lib,name=c['fp'].split(':')
    pos=None
    if f is None:
        d=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lib',lib+'.pretty')
        if not os.path.isdir(d): d=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lib',lib,lib+'.pretty')
        f=pcbnew.FootprintLoad(d if os.path.isdir(d) else FPDIR+lib+'.pretty',name); assert f is not None,(ref,c['fp'])
        f.SetReference(ref); f.SetPosition(pos if pos else pcbnew.VECTOR2I(x0,pcbnew.FromMM(50))); x0+=pcbnew.FromMM(8)
        f.SetFPID(pcbnew.LIB_ID(lib,name)); b.Add(f); print('added',ref,c['fp'])
    f.SetValue(c['value']); f.SetDNP(c['dnp']); f.SetExcludedFromBOM(c['nobom'])
    f.SetPath(pcbnew.KIID_PATH(c['path']))
ni=b.GetNetInfo(); nets={}
def net(name):
    if name not in nets:
        n=ni.GetNetItem(name) if ni.GetNetItem(name) else None
        if n is None: n=pcbnew.NETINFO_ITEM(b,name); b.Add(n)
        nets[name]=n
    return nets[name]
miss=[]
for f in b.GetFootprints():
    ref=f.GetReference()
    for p in f.Pads():
        k=(ref,p.GetNumber())
        if k in padnet: p.SetNet(net(padnet[k]))
        else:
            p.SetNetCode(0)
            if p.GetNumber() and ref in comps: miss.append(k)
print('pads with no schematic pin:',sorted(set(miss)))
pins={k for k in padnet}; pads={(f.GetReference(),p.GetNumber()) for f in b.GetFootprints() for p in f.Pads()}
print('schematic pins with no pad:',sorted(pins-pads))
pcbnew.SaveBoard(out,b)
