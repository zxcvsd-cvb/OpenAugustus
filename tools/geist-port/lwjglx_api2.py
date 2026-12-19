import os, re

ROOT='/tmp/lwjglx_src/lwjglx-main/src/main/java'
PRIM={'void':'V','int':'I','float':'F','double':'D','boolean':'Z','long':'J','byte':'B','short':'S','char':'C'}

CLASSES=set()
for r,d,fs in os.walk(ROOT):
    for f in fs:
        if f.endswith('.java'):
            CLASSES.add(os.path.relpath(os.path.join(r,f), ROOT)[:-5].replace(os.sep,'/'))

def resolve(t, pkg, imports):
    t=t.strip()
    if t in PRIM: return PRIM[t]
    if '.' in t:
        return 'L'+t.replace('.','/')+';'
    if t in imports: return 'L'+imports[t]+';'
    cand=pkg+'/'+t if pkg else t
    if cand in CLASSES: return 'L'+cand+';'
    if t=='String': return 'Ljava/lang/String;'
    if t.endswith('Buffer'): return 'L'+'java/nio/'+t+';'
    return 'L'+t+';'

def desc_type(t, pkg, imports):
    t=re.sub(r'\bfinal\s+','',t).strip()
    arr=False
    while t.endswith('[]'):
        arr=True; t=t[:-2].strip()
    d=resolve(t, pkg, imports)
    if arr: d='['+d
    return d

def parse_file(path):
    txt=open(path, encoding='utf-8', errors='replace').read()
    txt=re.sub(r'@[A-Za-z_][\w.]*(\([^()]*\))?\s*','',txt)
    imports={}
    for m in re.finditer(r'import\s+(?:static\s+)?([\w.]+);', txt):
        fq=m.group(1); imports[fq.split('.')[-1]]=fq.replace('.','/')
    fqn=os.path.relpath(path, ROOT)[:-5].replace(os.sep,'/')
    pkg='/'.join(fqn.split('/')[:-1])
    sigs=set()
    for m in re.finditer(r'public\s+static\s+(?:native\s+|synchronized\s+)*(.+?)\s+(\w+)\s*\(([^)]*)\)', txt):
        ret=m.group(1).strip(); name=m.group(2); args=m.group(3).strip()
        parts=[]
        if args:
            depth=0; cur=''
            for ch in args:
                if ch=='<': depth+=1
                elif ch=='>': depth-=1
                if ch==',' and depth==0: parts.append(cur); cur=''
                else: cur+=ch
            parts.append(cur)
        try:
            ds=''
            for p in parts:
                p=p.strip()
                toks=p.rsplit(' ',1)
                ty=toks[0] if len(toks)==2 else p
                ds+=desc_type(ty, pkg, imports)
            rd=desc_type(ret, pkg, imports)
        except Exception: continue
        sigs.add((name, '('+ds+')'+rd))
    return fqn, sigs

def main():
    api={}
    for r,d,fs in os.walk(ROOT):
        for f in fs:
            if f.endswith('.java'):
                fqn, sigs = parse_file(os.path.join(r, f))
                api[fqn]=sigs
    return api

if __name__=='__main__':
    api=main()
    s=api.get('org/lwjgl/opengl/GL11', set())
    print(len(s), [x for x in sorted(s) if 'glVertexPointer' in x[0]])
