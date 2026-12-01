import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from sx import *
for p in sys.argv[1:]:
    r=load(p); print("=====",p)
    for s in kids(r,'symbol'):
        at=kid(s,'at'); print("SYM %-6s %-24s %-40s at %s unit %s"%(pval(s,'Reference'),pval(s,'Value')[:24],uq(kid(s,'lib_id')[1])[:40],' '.join(at[1:]),kid(s,'unit')[1]))
    for t in ('label','global_label','hierarchical_label'):
        for l in kids(r,t): print("%-5s %-28s at %s"%(t[:5],uq(l[1]),' '.join(kid(l,'at')[1:])))
    for s in kids(r,'sheet'):
        print("SHEET",pval(s,'Sheetname'),pval(s,'Sheetfile'),' '.join(kid(s,'at')[1:]),[uq(x[1]) for x in kids(s,'pin')])
    print("wires",len(kids(r,'wire')),"junc",len(kids(r,'junction')),"nc",len(kids(r,'no_connect')),"text",len(kids(r,'text')))
