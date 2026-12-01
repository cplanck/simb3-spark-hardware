"""Minimal KiCad s-expression reader/writer. Atoms keep their raw text (quoted strings stay quoted)."""
import re
TOK=re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')
def parse(text):
    stack=[[]]
    for m in TOK.finditer(text):
        t=m.group(0)
        if t=='(':
            n=[]; stack[-1].append(n); stack.append(n)
        elif t==')': stack.pop()
        else: stack[-1].append(t)
    return stack[0][0]
def dump(n,ind=0):
    if not isinstance(n,list): return n
    if all(not isinstance(c,list) for c in n): return '('+' '.join(n)+')'
    head=[];i=0
    while i<len(n) and not isinstance(n[i],list): head.append(n[i]); i+=1
    s='('+' '.join(head)
    for c in n[i:]:
        s+='\n'+'\t'*(ind+1)+dump(c,ind+1)
    return s+'\n'+'\t'*ind+')'
def load(p): return parse(open(p).read())
def save(p,n): open(p,'w').write(dump(n)+'\n')
def q(s): return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
def uq(s): return s[1:-1].replace('\\"','"').replace('\\\\','\\') if s.startswith('"') else s
def kids(n,name): return [c for c in n if isinstance(c,list) and c and c[0]==name]
def kid(n,name):
    k=kids(n,name); return k[0] if k else None
def prop(sym,name):
    for p in kids(sym,'property'):
        if uq(p[1])==name: return p
def pval(sym,name):
    p=prop(sym,name); return uq(p[2]) if p else None
