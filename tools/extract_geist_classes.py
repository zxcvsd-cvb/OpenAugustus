
import zipfile, os

paths=[p.strip() for p in open('tools/geist_paths.txt') if p.strip()]
z=zipfile.ZipFile('geist.jar')
names=z.namelist()
name_set=set(names)
print('geist jar entries:', len(names))

sel=[]
missing=[]

def add(n):
    if n in name_set and n not in sel:
        sel.append(n)

for p in paths:
    if p.startswith('class:'):
        base=p[len('class:'):]
        hits=[n for n in names if n == base + '.class' or (n.startswith(base + '$') and n.endswith('.class'))]
        if not hits: missing.append(p)
        for h in hits: add(h)
    elif p.endswith('.java') and p.startswith('src/main/java/'):
        base=p[len('src/main/java/'):-5]
        hits=[n for n in names if n == base + '.class' or (n.startswith(base + '$') and n.endswith('.class'))]
        if not hits: missing.append(p)
        for h in hits: add(h)
    elif p.startswith('src/main/resources/'):
        e=p[len('src/main/resources/'):]
        if e in name_set: add(e)
        else: missing.append(p)
    else:
        print('skip', p)

print('selected', len(sel), 'missing', len(missing))
for m in missing: print('  MISS', m)

with zipfile.ZipFile('geist-classes.zip','w',zipfile.ZIP_DEFLATED) as out:
    for n in sel:
        out.writestr(n, z.read(n))
print('zip size', os.path.getsize('geist-classes.zip'))
