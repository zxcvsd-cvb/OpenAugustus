import zipfile, struct, os, sys

J = '/root/work/port/out_port.jar'
G = '/root/work/port/geistclass3'
P = '/root/work/port/patched'
z = zipfile.ZipFile(J)
names = z.namelist()
jar_classes = set(n[:-6] for n in names if n.endswith('.class'))


def parse_class(data):
    p = 8
    cnt = struct.unpack_from('>H', data, p)[0]; p += 2
    cp = [None] * cnt
    i = 1
    while i < cnt:
        tag = data[p]; p += 1
        if tag == 1:
            l = struct.unpack_from('>H', data, p)[0]; p += 2
            cp[i] = ('u', data[p:p + l]); p += l
        elif tag in (3, 4):
            p += 4; cp[i] = (tag,)
        elif tag in (5, 6):
            p += 8; cp[i] = (tag,); i += 1
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = (tag, struct.unpack_from('>H', data, p)[0]); p += 2
        elif tag == 15:
            cp[i] = (15,); p += 3
        elif tag in (9, 10, 11, 12, 17, 18):
            cp[i] = (tag, struct.unpack_from('>HH', data, p)); p += 4
        else:
            raise Exception('tag %d' % tag)
        i += 1

    def u(idx):
        return cp[idx][1].decode('utf-8', 'replace')

    def cinfo(idx):
        return cp[cp[idx][1]][1].decode('utf-8', 'replace')

    p += 2  # access flags
    this = cinfo(struct.unpack_from('>H', data, p)[0]); p += 2
    sup = struct.unpack_from('>H', data, p)[0]; p += 2
    sup = cinfo(sup) if sup else None
    ic = struct.unpack_from('>H', data, p)[0]; p += 2
    ifaces = [cinfo(struct.unpack_from('>H', data, p + 2 * k)[0]) for k in range(ic)]
    p += 2 * ic
    fields = set()
    for sec in (0, 1):
        c = struct.unpack_from('>H', data, p)[0]; p += 2
        for _ in range(c):
            acc = struct.unpack_from('>H', data, p)[0]
            nm = u(struct.unpack_from('>H', data, p + 2)[0])
            ds = u(struct.unpack_from('>H', data, p + 4)[0])
            ac = struct.unpack_from('>H', data, p + 6)[0]
            p += 8
            for _a in range(ac):
                al = struct.unpack_from('>I', data, p + 2)[0]
                p += 6 + al
            if sec == 0:
                fields.add((nm, ds))
            else:
                fields.add(('M:' + nm, ds))
    return dict(name=this, sup=sup, ifaces=ifaces, members=fields)


cache = {}


def load(internal):
    if internal in cache:
        return cache[internal]
    try:
        data = z.read(internal + '.class')
    except KeyError:
        cache[internal] = None
        return None
    info = parse_class(data)
    cache[internal] = info
    return info


def has_member(owner, key, desc):
    """BFS supers/interfaces for (key,desc)"""
    todo = [owner]
    seen = set()
    found_any = False
    while todo:
        cur = todo.pop()
        if cur in seen: continue
        seen.add(cur)
        info = load(cur)
        if info is None:
            continue
        found_any = True
        if (key, desc) in info['members']:
            return True
        if info['sup']: todo.append(info['sup'])
        todo.extend(info['ifaces'])
    return False if found_any else None  # unknown (owner not in jar)


def collect_refs(data):
    """parse CP of a geist class and returns list of (kind, owner, name, desc)"""
    p = 8
    cnt = struct.unpack_from('>H', data, p)[0]; p += 2
    cp = [None] * cnt
    i = 1
    while i < cnt:
        tag = data[p]; p += 1
        if tag == 1:
            l = struct.unpack_from('>H', data, p)[0]; p += 2
            cp[i] = ('u', data[p:p + l]); p += l
        elif tag in (3, 4):
            p += 4; cp[i] = (tag,)
        elif tag in (5, 6):
            p += 8; cp[i] = (tag,); i += 1
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = (tag, struct.unpack_from('>H', data, p)[0]); p += 2
        elif tag == 15:
            cp[i] = (15,); p += 3
        elif tag in (9, 10, 11, 12, 17, 18):
            cp[i] = (tag, struct.unpack_from('>HH', data, p)); p += 4
        i += 1

    def u(idx): return cp[idx][1].decode('utf-8', 'replace')

    refs = []
    for e in cp:
        if e and e[0] in (9, 10, 11):
            a, b = e[1]
            cname = cp[cp[a][1]][1].decode('utf-8', 'replace')
            na, de = cp[b][1]
            refs.append((e[0], cname, u(na), u(de)))
    return refs


geist_files = []
for root, _, fs in os.walk(G):
    for fn in fs:
        if fn.endswith('.class'):
            geist_files.append(os.path.join(root, fn))
for root, _, fs in os.walk(P):
    for fn in fs:
        if fn.endswith('.class'):
            geist_files.append(os.path.join(root, fn))

missing = {}
external = 0
checked = 0
for f in geist_files:
    data = open(f, 'rb').read()
    for tag, owner, nm, ds in collect_refs(data):
        # skip array owner / primitives
        oz = owner
        key = nm if tag == 9 else 'M:' + nm
        r = has_member(oz, key, ds)
        checked += 1
        if r is None:
            external += 1
        elif r is False:
            missing.setdefault((oz, nm, ds), 0)
            missing[(oz, nm, ds)] += 1

print('refs checked', checked, 'external', external, 'missing', len(missing))
for k, v in sorted(missing.items()):
    print('  MISS', k[0], k[1], k[2], 'x%d' % v)
