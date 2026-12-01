"""Text-level PCB clean-up (KiCad's Python is unreliable when removing items).
Usage: pcbstrip.py in.kicad_pcb netlist.xml out.kicad_pcb
Drops all tracks/vias, footprints whose reference left the schematic, and footprints whose library name changed."""
import sys,os,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.dirname(__file__)); from sx import *
r=load(sys.argv[1]); want={c.get('ref'):c.findtext('footprint').split(':')[1] for c in ET.parse(sys.argv[2]).getroot().find('components')}
out=[];n=0
SWAP={'J6','SW1','SW2'}
ALLNEW=len(sys.argv)>4 and sys.argv[4]=='--drop-all-footprints'   # start a new board: keep only layers, stackup and setup   # footprints deliberately changed in V5.2
for c in r:
    if isinstance(c,list):
        if c[0] in('segment','via','arc'): n+=1; continue
        if c[0] in('zone','image','group') or c[0].startswith('gr_') or c[0]=='dimension': continue   # old outline, pours, artwork
        if c[0]=='footprint':
            ref=pval(c,'Reference'); name=uq(c[1]).split(':')[-1]
            if ALLNEW or ref not in want or (ref in SWAP and want[ref]!=name): print('dropped footprint',ref,name); continue
    out.append(c)
print('dropped',n,'tracks/vias'); save(sys.argv[3],out)
