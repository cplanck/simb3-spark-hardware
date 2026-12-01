#!/usr/bin/env python3
"""Post-process the footprints downloaded with easyeda2kicad (lib/easyeda) so they match the schematic symbols.
Idempotent; run after every download.
  - USB-C TYPE-C-31-M-06: shell pads are numbered 25 by EasyEDA, the KiCad symbol calls the shell S1
  - unnamed through holes (locating pegs) become non-plated holes
  - 3D models: use the STEP file instead of the WRL so that STEP export of the board carries them"""
import re,glob,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lib','easyeda','easyeda.pretty')
for f in glob.glob(D+'/*.kicad_mod'):
    t=o=open(f).read()
    if 'TYPE-C-31-M-06' in f: t=re.sub(r'\(pad "?25"? ','(pad "S1" ',t)
    t=t.replace('(pad "" thru_hole','(pad "" np_thru_hole')   # locating pegs: plain holes, not plated
    t=re.sub(r'(\(model "[^"]*)\.wrl"',r'\1.step"',t)
    # model seating: EasyEDA STEP origins are not always on the board surface / body centre (measured with FreeCAD)
    for key,off in (('TYPE-C-31-M-06','0 0 2.49'),('E22-900M22S','0 0.5 0')):
        if key in f: t=re.sub(r'(\(model [^\n]*\n\s*\(offset \(xyz )[^)]*\)',lambda m:m.group(1)+off+')',t)
    if t!=o: open(f,'w').write(t); print('fixed',os.path.basename(f))
