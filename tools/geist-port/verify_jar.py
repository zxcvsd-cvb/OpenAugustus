import zipfile, os, sys, hashlib

J = '/root/work/port/out_port.jar'
G = '/root/work/port/geistclass3/'
P = '/root/work/port/patched/'

z = zipfile.ZipFile(J)
names = z.namelist()
print('entries', len(names), 'unique', len(set(names)))
dups = len(names) - len(set(names))
if dups:
    from collections import Counter
    c = Counter(names)
    print('dup names:', [k for k, v in c.items() if v > 1][:20])

# compare contents of all geist files
bad = 0
cnt = 0
for root, _, files in os.walk(G):
    for fn in files:
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, G).replace(os.sep, '/')
        src = os.path.join(P, rel)
        if not os.path.exists(src):
            src = full
        data = open(src, 'rb').read()
        try:
            zdata = z.read(rel)
        except KeyError:
            print('MISSING in zip:', rel); bad += 1; continue
        if zdata != data:
            print('MISMATCH:', rel, len(zdata), len(data)); bad += 1
        cnt += 1
print('checked', cnt, 'bad', bad)

# verify 4 patched classes present
for rel in ['net/augustus/modules/combat/KillAura.class',
            'net/augustus/utils/rotation/RotationUtil.class',
            'net/augustus/config/ModuleConfigStorage.class',
            'net/augustus/modules/render/ArrayList.class']:
    d = z.read(rel)
    print(rel, len(d), hashlib.sha1(d).hexdigest()[:16])

print('testzip...')
r = z.testzip()
print('testzip result:', r)
z.close()
