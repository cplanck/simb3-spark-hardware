"""Net-by-net comparison of two KiCad XML netlists. Nets are matched by their set of (ref,pin) nodes, ignoring names."""
import xml.etree.ElementTree as ET,sys
def load(p):
    r=ET.parse(p).getroot(); nets={}; comps={c.get('ref'):(c.findtext('value'),c.findtext('footprint')) for c in r.find('components')}
    for n in r.find('nets'): nets[n.get('name')]=frozenset((x.get('ref'),x.get('pin')) for x in n)
    return comps,nets
a_c,a=load(sys.argv[1]); b_c,b=load(sys.argv[2])
print('components only in OLD:',' '.join(sorted(set(a_c)-set(b_c))))
print('components only in NEW:',' '.join(sorted(set(b_c)-set(a_c))))
for r in sorted(set(a_c)&set(b_c)):
    if a_c[r]!=b_c[r]: print('  changed part',r,a_c[r],'->',b_c[r])
gone=set(a_c)-set(b_c); new=set(b_c)-set(a_c)
bn={}
for name,nodes in b.items():
    for nd in nodes: bn[nd]=name
same=0; out=[]
seen=set()
for name,nodes in sorted(a.items()):
    keep=frozenset(nd for nd in nodes if nd[0] not in gone)
    if not keep: out.append(('REMOVED',name,'(only removed parts)')); continue
    targets={bn.get(nd) for nd in keep}
    if len(targets)==1 and None not in targets:
        t=targets.pop(); seen.add(t); extra=b[t]-keep
        if not extra and keep==nodes and (t==name): same+=1
        elif not extra and t==name: out.append(('SHRUNK',name,'lost '+' '.join(sorted(f'{r}.{p}' for r,p in nodes-keep))))
        else: out.append(('CHANGED',name,f'-> {t}: lost [{" ".join(sorted(f"{r}.{p}" for r,p in nodes-keep))}] gained [{" ".join(sorted(f"{r}.{p}" for r,p in extra))}]'))
    else:
        out.append(('SPLIT',name,str({t:sorted(f"{r}.{p}" for r,p in keep if bn.get((r,p))==t) for t in targets})))
        seen.update(t for t in targets if t)
for name,nodes in sorted(b.items()):
    if name not in seen: out.append(('NEW',name,' '.join(sorted(f'{r}.{p}' for r,p in nodes))))
print('identical nets:',same,'of',len(a))
for k,n,d in out:
    if 'unconnected-' in n and k in('REMOVED',): continue
    print('%-8s %-34s %s'%(k,n,d))
