import struct, zlib, os, sys
sys.path.insert(0, '/root/work/rr')
from rawzip import read_entries

SRC = '/storage/emulated/0/FCL/.minecraft/versions/OpenAugustus-b4.23.3/OpenAugustus-b4.23.3.jar'
DST = '/root/work/port/out_port.jar'
G = '/root/work/port/geistclass3/'
PATCHED = '/root/work/port/patched/'

repl = {}
geist_rels = set()
for root, dirs, files in os.walk(G):
    for fn in files:
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, G).replace(os.sep, '/')
        geist_rels.add(rel)

# patched/ overrides geist entries, and may also add extra patched classes (e.g. ClientHoliday)
for root, dirs, files in os.walk(PATCHED):
    for fn in files:
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, PATCHED).replace(os.sep, '/')
        repl[rel.encode()] = open(full, 'rb').read()

for root, dirs, files in os.walk(G):
    for fn in files:
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, G).replace(os.sep, '/')
        if rel.encode() in repl:
            continue
        repl[rel.encode()] = open(full, 'rb').read()

entries = read_entries(SRC)
names = set(e['name'] for e in entries)
print('base entries', len(entries), 'repl files', len(repl))
new_names = [n for n in repl if n not in names]
print('new entries to add:', len(new_names))

f = open(SRC, 'rb')
out = open(DST, 'wb')
new_off = []
n_rep = 0
for e in entries:
    nm = e['name']
    f.seek(e['off'])
    lh = f.read(30)
    nlen, elen = struct.unpack('<HH', lh[26:30])
    local_name = f.read(nlen)
    local_extra = f.read(elen)
    data_off = f.tell()
    new_off.append(out.tell())
    if nm in repl:
        raw = repl[nm]; n_rep += 1
        co = zlib.compressobj(6, zlib.DEFLATED, -15)
        comp = co.compress(raw) + co.flush()
        crc = zlib.crc32(raw) & 0xffffffff
        hdr = struct.pack('<IHHHHHIIIHH', 0x04034b50, e['vneed'] & 0xffff or 20, 0, 8,
                          e['mt'], e['md'], crc, len(comp), len(raw), nlen, elen)
        out.write(hdr); out.write(local_name); out.write(local_extra); out.write(comp)
        e['method'] = 8; e['crc'] = crc; e['csz'] = len(comp); e['usz'] = len(raw)
        e['flag'] = 0
    else:
        out.write(lh); out.write(local_name); out.write(local_extra)
        f.seek(data_off)
        rem = e['csz']
        while rem > 0:
            chunk = f.read(min(1 << 20, rem))
            out.write(chunk); rem -= len(chunk)

tmpl = entries[0]
added = []
for nm in sorted(new_names):
    raw = repl[nm]
    co = zlib.compressobj(6, zlib.DEFLATED, -15)
    comp = co.compress(raw) + co.flush()
    crc = zlib.crc32(raw) & 0xffffffff
    off = out.tell()
    hdr = struct.pack('<IHHHHHIIIHH', 0x04034b50, 20, 0, 8, tmpl['mt'], tmpl['md'],
                      crc, len(comp), len(raw), len(nm), 0)
    out.write(hdr); out.write(nm); out.write(comp)
    added.append(dict(name=nm, off=off, crc=crc, csz=len(comp), usz=len(raw),
                      mt=tmpl['mt'], md=tmpl['md']))

cd_off = out.tell()
for e, off in zip(entries, new_off):
    nm = e['name']
    out.write(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, e['vmade'], e['vneed'], e['flag'],
                          e['method'], e['mt'], e['md'], e['crc'], e['csz'], e['usz'],
                          len(nm), len(e['extra']), len(e['comment']), 0, e['iattr'],
                          e.get('eattr', 0), off))
    out.write(nm); out.write(e['extra']); out.write(e['comment'])
for a in added:
    nm = a['name']
    out.write(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, 20, 20, 0, 8, a['mt'], a['md'],
                          a['crc'], a['csz'], a['usz'], len(nm), 0, 0, 0, 0, 0, a['off']))
    out.write(nm)
cd_size = out.tell() - cd_off
total = len(entries) + len(added)
out.write(struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, total, total, cd_size, cd_off, 0))
out.close(); f.close()
print('replaced', n_rep, 'added', len(added), 'total', total)
print('dst size', os.path.getsize(DST))
