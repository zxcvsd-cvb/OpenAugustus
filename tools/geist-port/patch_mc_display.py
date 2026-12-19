import sys, struct, os
sys.path.insert(0, '/root/work/rr')
sys.path.insert(0, '/root/work/port')
from classbuilder import ClassFile
from cputil import (intern_utf8, intern_class, intern_method, intern_field,
                    canon, remap_code2, decode)

PORT = '/root/work/port/'
G = PORT + 'geistclass3/'
OUT = PORT + 'patched/'
BR_OPS = set(range(0x99, 0xa7)) | {0xc6, 0xc7, 0xa7, 0xa8}


def parse_code(c, m):
    for k, (an, av) in enumerate(m['attrs']):
        if c.utf(an) != 'Code': continue
        ms, ml, cl = struct.unpack_from('>HHI', av, 0)
        code = av[8:8 + cl]
        p = 8 + cl
        etl = struct.unpack_from('>H', av, p)[0]; p += 2
        exc = []
        for _ in range(etl):
            exc.append(list(struct.unpack_from('>HHHH', av, p))); p += 8
        acl = struct.unpack_from('>H', av, p)[0]; p += 2
        subs = []
        for _ in range(acl):
            san = struct.unpack_from('>H', av, p)[0]; p += 2
            sal = struct.unpack_from('>I', av, p)[0]; p += 4
            subs.append((c.utf(san), av[p:p + sal])); p += sal
        return dict(k=k, an=an, stack=ms, locals=ml, code=code, exc=exc, subs=subs)
    raise KeyError


def pack_code(c, info):
    av = struct.pack('>HHI', info['stack'], info['locals'], len(info['code'])) + info['code']
    av += struct.pack('>H', len(info['exc']))
    for s, e, h, t in info['exc']:
        av += struct.pack('>HHHH', s, e, h, t)
    av += struct.pack('>H', len(info['subs']))
    for sn, sb in info['subs']:
        av += struct.pack('>HI', intern_utf8(c, sn), len(sb)) + sb
    return av


def find_method(c, name, desc=None):
    for m in c.methods:
        if c.utf(m['name']) == name and (desc is None or c.utf(m['desc']) == desc):
            return m
    raise KeyError(name)


def parse_smt(c, payload):
    n = struct.unpack_from('>H', payload, 0)[0]
    p = 2; frames = []; cur = -1

    def rd(p):
        t = payload[p]; p += 1
        if t == 7:
            i = struct.unpack_from('>H', payload, p)[0]; p += 2
            raw = c.cp[i]
            nm = c.utf(struct.unpack_from('>H', raw, 1)[0]) if raw and raw[0] == 7 else '?'
            return ('Obj', nm), p
        if t == 8:
            o = struct.unpack_from('>H', payload, p)[0]; p += 2
            return ('Uninit', o), p
        return {0: 'Top', 1: 'Int', 2: 'Float', 3: 'Double', 4: 'Long', 5: 'Null', 6: 'This'}.get(t, 'T%d' % t), p

    for _ in range(n):
        ft = payload[p]; p += 1
        fr = {}
        if ft <= 63:
            fr['kind'] = 'same'; delta = ft
        elif ft <= 127:
            fr['kind'] = 'same1'; delta = ft - 64; it, p = rd(p); fr['item'] = it
        elif ft == 247:
            fr['kind'] = 'same1'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            it, p = rd(p); fr['item'] = it
        elif 248 <= ft <= 250:
            fr['kind'] = 'chop'; fr['k'] = 251 - ft
            delta = struct.unpack_from('>H', payload, p)[0]; p += 2
        elif ft == 251:
            fr['kind'] = 'same'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
        elif 252 <= ft <= 254:
            fr['kind'] = 'append'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            items = []
            for _i in range(ft - 251):
                it, p = rd(p); items.append(it)
            fr['items'] = items
        elif ft == 255:
            fr['kind'] = 'full'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            nl = struct.unpack_from('>H', payload, p)[0]; p += 2
            locs = []
            for _i in range(nl):
                it, p = rd(p); locs.append(it)
            ns = struct.unpack_from('>H', payload, p)[0]; p += 2
            st = []
            for _i in range(ns):
                it, p = rd(p); st.append(it)
            fr['locs'] = locs; fr['stack'] = st
        else:
            raise Exception(ft)
        cur = cur + delta + 1
        fr['off'] = cur
        frames.append(fr)
    return frames


def enc_item(c, it):
    if it == 'Int': return b'\x01'
    if it == 'Float': return b'\x02'
    if it == 'Double': return b'\x03'
    if it == 'Long': return b'\x04'
    if it == 'Null': return b'\x05'
    if it == 'This': return b'\x06'
    if it == 'Top': return b'\x00'
    if isinstance(it, tuple) and it[0] == 'Obj':
        return b'\x07' + struct.pack('>H', intern_class(c, it[1]))
    if isinstance(it, tuple) and it[0] == 'Uninit':
        return b'\x08' + struct.pack('>H', it[1])
    raise Exception(it)


def enc_smt(c, frames):
    out = struct.pack('>H', len(frames)); prev = -1
    for fr in frames:
        delta = fr['off'] - prev - 1
        assert delta >= 0
        k = fr['kind']
        if k == 'same':
            out += bytes([delta]) if delta <= 63 else b'\xfb' + struct.pack('>H', delta)
        elif k == 'same1':
            it = enc_item(c, fr['item'])
            out += (bytes([64 + delta]) + it) if delta <= 63 else (b'\xf7' + struct.pack('>H', delta) + it)
        elif k == 'chop':
            out += bytes([251 - fr['k']]) + struct.pack('>H', delta)
        elif k == 'append':
            out += bytes([251 + len(fr['items'])]) + struct.pack('>H', delta)
            for it in fr['items']: out += enc_item(c, it)
        elif k == 'full':
            out += b'\xff' + struct.pack('>H', delta) + struct.pack('>H', len(fr['locs']))
            for it in fr['locs']: out += enc_item(c, it)
            out += struct.pack('>H', len(fr['stack']))
            for it in fr['stack']: out += enc_item(c, it)
        else:
            raise Exception(k)
        prev = fr['off']
    return out


def desc_params(desc):
    s = desc[1:desc.index(')')]; out = []; i = 0
    while i < len(s):
        ch = s[i]
        if ch == 'L':
            j = s.index(';', i); out.append(('Obj', s[i + 1:j])); i = j + 1
        elif ch == '[':
            j = i
            while s[j] == '[': j += 1
            if s[j] == 'L': j = s.index(';', j) + 1
            else: j += 1
            out.append(('Obj', s[i:j])); i = j
        elif ch in 'ZBCSI': out.append('Int'); i += 1
        elif ch == 'F': out.append('Float'); i += 1
        elif ch == 'D': out.append('Double'); i += 1
        elif ch == 'J': out.append('Long'); i += 1
        else: raise Exception(ch)
    return out


def this_name(c):
    return c.utf(struct.unpack_from('>H', c.cp[c.this], 1)[0])


def sim_frames(c, m, frames):
    st = bool(m['access'] & 0x0008)
    cur = [] if st else [('Obj', this_name(c))]
    cur += desc_params(c.utf(m['desc']))
    res = []
    for fr in frames:
        k = fr['kind']
        if k == 'same':
            stk = []
        elif k == 'same1':
            stk = [fr['item']]
        elif k == 'chop':
            cur = cur[:len(cur) - fr['k']]; stk = []
        elif k == 'append':
            cur = cur + fr['items']; stk = []
        elif k == 'full':
            cur = list(fr['locs']); stk = fr['stack']
        res.append((list(cur), stk))
    return res


def clone_method(old_c, old_m, dst_c, name, desc, replace):
    info = parse_code(old_c, old_m)
    newcode, o2n = remap_code2(old_c, dst_c, info['code'])
    ne = []
    for s, e, h, t in info['exc']:
        catch = 0
        if t:
            catch = intern_class(dst_c, canon(old_c, t)[1])
        ne.append([o2n.get(s, s), o2n.get(e, e), o2n.get(h, h), catch])
    subs = []
    smts = [sb for sn, sb in info['subs'] if sn == 'StackMapTable']
    if smts:
        frames = parse_smt(old_c, smts[0])
        sims = sim_frames(old_c, old_m, frames)
        nf = []
        for fr, (locs, stk) in zip(frames, sims):
            nf.append(dict(off=o2n.get(fr['off'], fr['off']), kind='full', locs=locs, stack=stk))
        nf.sort(key=lambda x: x['off'])
        subs.append(('StackMapTable', enc_smt(dst_c, nf)))
    newinfo = dict(k=None, an=None, stack=info['stack'], locals=info['locals'],
                   code=newcode, exc=ne, subs=subs)
    if replace:
        dm = find_method(dst_c, name, desc)
        for k, (an, av) in enumerate(dm['attrs']):
            if dst_c.utf(an) == 'Code':
                dm['attrs'][k] = (an, pack_code(dst_c, newinfo))
                return dm
        raise Exception('no code')
    an = intern_utf8(dst_c, 'Code')
    dst_c.methods.append(dict(access=old_m['access'], name=intern_utf8(dst_c, name),
                               desc=intern_utf8(dst_c, desc), attrs=[(an, pack_code(dst_c, newinfo))]))


# =============== main ===============
old = ClassFile('/tmp/old_Minecraft.class')
c = ClassFile(G + 'net/minecraft/client/Minecraft.class')

# 1) field startupSizeSyncs
of = [f for f in old.fields if old.utf(f['name']) == 'startupSizeSyncs'][0]
c.fields.append(dict(access=of['access'], name=intern_utf8(c, 'startupSizeSyncs'),
                     desc=intern_utf8(c, 'I'), attrs=[]))

# 2) method syncWindowSizeWithSurface
om = find_method(old, 'syncWindowSizeWithSurface', '()V')
clone_method(old, om, c, 'syncWindowSizeWithSurface', '()V', replace=False)

# 3) setInitialDisplayMode -> old FCL version
om2 = find_method(old, 'setInitialDisplayMode', '()V')
clone_method(old, om2, c, 'setInitialDisplayMode', '()V', replace=True)

# 4) runGameLoop: prepend this.syncWindowSizeWithSurface()
mRG = find_method(c, 'runGameLoop', '()V')
iRG = parse_code(c, mRG)
code = iRG['code']
idxSW = intern_method(c, 'net/minecraft/client/Minecraft', 'syncWindowSizeWithSurface', '()V')
prefix = b'\x2a' + b'\xb7' + struct.pack('>H', idxSW)
newcode = prefix + code
# branch offsets: all shift equally -> unchanged. Exception table shift +4.
for e in iRG['exc']:
    e[0] += 4; e[1] += 4; e[2] += 4
# SMT: shift all offsets +4 (re-encode through sim/full-frame)
smts = [sb for sn, sb in iRG['subs'] if sn == 'StackMapTable']
if smts:
    frames = parse_smt(c, smts[0])
    sims = sim_frames(c, mRG, frames)
    nf = []
    for fr, (locs, stk) in zip(frames, sims):
        nf.append(dict(off=fr['off'] + 4, kind='full', locs=locs, stack=stk))
    nf.sort(key=lambda x: x['off'])
    iRG['subs'] = [('StackMapTable', enc_smt(c, nf))]
else:
    iRG['subs'] = []
iRG['code'] = newcode
# rebuild Code attr
for k, (an, av) in enumerate(mRG['attrs']):
    if c.utf(an) == 'Code':
        mRG['attrs'][k] = (an, pack_code(c, iRG))
        break

pth = OUT + 'net/minecraft/client/Minecraft.class'
os.makedirs(os.path.dirname(pth), exist_ok=True)
data = c.build()
open(pth, 'wb').write(data)
print('wrote', pth, len(data))
print('runGameLoop newlen', len(newcode))
