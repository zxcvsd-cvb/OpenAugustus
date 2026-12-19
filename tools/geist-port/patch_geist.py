import sys, struct
sys.path.insert(0, '/root/work/rr')
sys.path.insert(0, '/root/work/port')
from classbuilder import ClassFile
from cputil import (intern_utf8, intern_class, intern_string, intern_nat, intern_ref,
                    intern_method, intern_field, intern_double_raw, canon, intern,
                    remap_code, remap_code2, decode, CP_OPS)

PORT = '/root/work/port/'
G = PORT + 'geistclass3/'
OUT = PORT + 'patched/'

import os


def code_attr_index(c, m):
    for k, (an, av) in enumerate(m['attrs']):
        if c.utf(an) == 'Code':
            return k
    return None


def parse_code(c, m):
    k = code_attr_index(c, m)
    av = m['attrs'][k][1]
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
    return dict(k=k, stack=ms, locals=ml, code=code, exc=exc, subs=subs)


def put_code(c, m, info):
    av = struct.pack('>HHI', info['stack'], info['locals'], len(info['code'])) + info['code']
    av += struct.pack('>H', len(info['exc']))
    for s, e, h, t in info['exc']:
        av += struct.pack('>HHHH', s, e, h, t)
    av += struct.pack('>H', len(info['subs']))
    for sn, sb in info['subs']:
        av += struct.pack('>HI', intern_utf8(c, sn), len(sb)) + sb
    m['attrs'][info['k']] = (m['attrs'][info['k']][0], av)


def find_method(c, name, desc=None):
    for m in c.methods:
        if c.utf(m['name']) == name and (desc is None or c.utf(m['desc']) == desc):
            return m
    raise KeyError(name)


# ------------------- StackMapTable -------------------

def parse_smt(c, payload):
    n = struct.unpack_from('>H', payload, 0)[0]
    p = 2
    frames = []
    cur = -1

    def rd_item(p):
        t = payload[p]; p += 1
        if t == 7:
            i = struct.unpack_from('>H', payload, p)[0]; p += 2
            raw = c.cp[i]
            nm = c.utf(struct.unpack_from('>H', raw, 1)[0]) if raw[0] == 7 else '?' + str(i)
            return ('Obj', nm), p
        if t == 8:
            off = struct.unpack_from('>H', payload, p)[0]; p += 2
            return ('Uninit', off), p
        names = {0: 'Top', 1: 'Int', 2: 'Float', 3: 'Double', 4: 'Long', 5: 'Null', 6: 'This'}
        return names.get(t, 'T%d' % t), p

    for _ in range(n):
        ft = payload[p]; p += 1
        fr = {}
        if ft <= 63:
            fr['kind'] = 'same'; delta = ft
        elif ft <= 127:
            fr['kind'] = 'same1'; delta = ft - 64
            it, p = rd_item(p); fr['item'] = it
        elif ft == 247:
            fr['kind'] = 'same1'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            it, p = rd_item(p); fr['item'] = it
        elif 248 <= ft <= 250:
            fr['kind'] = 'chop'; fr['k'] = 251 - ft
            delta = struct.unpack_from('>H', payload, p)[0]; p += 2
        elif ft == 251:
            fr['kind'] = 'same'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
        elif 252 <= ft <= 254:
            fr['kind'] = 'append'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            items = []
            for _i in range(ft - 251):
                it, p = rd_item(p); items.append(it)
            fr['items'] = items
        elif ft == 255:
            fr['kind'] = 'full'; delta = struct.unpack_from('>H', payload, p)[0]; p += 2
            nl = struct.unpack_from('>H', payload, p)[0]; p += 2
            locs = []
            for _i in range(nl):
                it, p = rd_item(p); locs.append(it)
            ns = struct.unpack_from('>H', payload, p)[0]; p += 2
            stack = []
            for _i in range(ns):
                it, p = rd_item(p); stack.append(it)
            fr['locs'] = locs; fr['stack'] = stack
        else:
            raise Exception('bad frame %d' % ft)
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
    raise Exception('item %r' % (it,))


def enc_smt(c, frames):
    out = struct.pack('>H', len(frames))
    prev = -1
    for fr in frames:
        delta = fr['off'] - prev - 1
        assert delta >= 0, (fr['off'], prev)
        k = fr['kind']
        if k == 'same':
            if delta <= 63: out += bytes([delta])
            else: out += b'\xfb' + struct.pack('>H', delta)
        elif k == 'same1':
            it = enc_item(c, fr['item'])
            if delta <= 63: out += bytes([64 + delta]) + it
            else: out += b'\xf7' + struct.pack('>H', delta) + it
        elif k == 'chop':
            out += bytes([251 - fr['k']]) + struct.pack('>H', delta)
        elif k == 'append':
            out += bytes([251 + len(fr['items'])]) + struct.pack('>H', delta)
            for it in fr['items']: out += enc_item(c, it)
        elif k == 'full':
            out += b'\xff' + struct.pack('>H', delta)
            out += struct.pack('>H', len(fr['locs']))
            for it in fr['locs']: out += enc_item(c, it)
            out += struct.pack('>H', len(fr['stack']))
            for it in fr['stack']: out += enc_item(c, it)
        else:
            raise Exception(k)
        prev = fr['off']
    return out


BR_OPS = set(range(0x99, 0xa7)) | {0xc6, 0xc7, 0xa7, 0xa8}


def addr_map(a, inserts):
    return a + sum(len(b) for p, b in inserts if p <= a)


def apply_inserts(code, inserts):
    ins = sorted(inserts, key=lambda x: x[0])
    buf = bytearray()
    prev = 0
    for pos, op, size in decode(code):
        assert pos >= prev
        if pos > prev:
            buf += code[prev:pos]
        for p, b in ins:
            if p == pos:
                buf += b
        buf += code[pos:pos + size]
        prev = pos + size
    if prev < len(code):
        buf += code[prev:]
    for p, b in ins:
        if p >= len(code):
            buf += b
    for pos, op, size in decode(code):
        if op in BR_OPS:
            rel = struct.unpack_from('>h', code, pos + 1)[0]
            tgt = pos + rel
            npos = addr_map(pos, ins); ntgt = addr_map(tgt, ins)
            struct.pack_into('>h', buf, npos + 1, ntgt - npos)
    return bytes(buf)


def save(c, rel):
    pth = OUT + rel
    os.makedirs(os.path.dirname(pth), exist_ok=True)
    data = c.build()
    with open(pth, 'wb') as f:
        f.write(data)
    print('wrote', pth, len(data))
    return data


# =====================================================================
# 1. KillAura: isAiSettingsGroupVisible -> return true
# =====================================================================
cKA = ClassFile(G + 'net/augustus/modules/combat/KillAura.class')
mA = find_method(cKA, 'isAiSettingsGroupVisible', '()Z')
infoA = parse_code(cKA, mA)
infoA['stack'] = 1; infoA['locals'] = 1
infoA['code'] = b'\x04\xac'
infoA['exc'] = []
infoA['subs'] = []
put_code(cKA, mA, infoA)
save(cKA, 'net/augustus/modules/combat/KillAura.class')

# =====================================================================
# 2. RotationUtil: selectLeastUsedCandidate empty guard
# =====================================================================
cRU = ClassFile(G + 'net/augustus/utils/rotation/RotationUtil.class')
mRU = find_method(cRU, 'selectLeastUsedCandidate',
                  '(Ljava/util/ArrayList;FF)Lnet/augustus/utils/rotation/RotationDeltaCandidate;')
infoRU = parse_code(cRU, mRU)
old = infoRU['code']
assert len(old) == 23, len(old)
idx_empty = intern_method(cRU, 'java/util/ArrayList', 'isEmpty', '()Z')
guard = bytes([0x2b, 0xb6]) + struct.pack('>H', idx_empty) + bytes([0x99, 0x00, 0x05, 0x01, 0xb0])
infoRU['code'] = guard + old
subs = [(sn, sb) for sn, sb in infoRU['subs'] if sn != 'StackMapTable']
subs.append(('StackMapTable', struct.pack('>H', 1) + bytes([0x09])))
infoRU['subs'] = subs
put_code(cRU, mRU, infoRU)
save(cRU, 'net/augustus/utils/rotation/RotationUtil.class')

# =====================================================================
# 3. ModuleConfigStorage: saveConfig dual-write (copy FCL's ported code)
# =====================================================================
cMCS = ClassFile(G + 'net/augustus/config/ModuleConfigStorage.class')
mMCS = find_method(cMCS, 'saveConfig', '(Ljava/lang/String;Ljava/lang/String;Z)V')
infoMCS = parse_code(cMCS, mMCS)

cF_MCS = ClassFile(PORT + 'fcl_ModuleConfigStorage.class')
mF_MCS = find_method(cF_MCS, 'saveConfig')
infoF_MCS = parse_code(cF_MCS, mF_MCS)

newcode, o2n = remap_code2(cF_MCS, cMCS, infoF_MCS['code'])
print('MCS remap: old164 -> new', len(newcode))
excidx = intern_class(cMCS, 'java/lang/Exception')
infoMCS['stack'] = 5
infoMCS['locals'] = 10
infoMCS['code'] = newcode
infoMCS['exc'] = [[o2n[0], o2n[145], o2n[148], excidx]]
fr1 = dict(off=o2n[148], kind='same1', item=('Obj', 'java/lang/Exception'))
fr2 = dict(off=o2n[163], kind='append', items=[('Obj', 'java/lang/Object')])
smt = enc_smt(cMCS, [fr1, fr2])
others = [s for s in infoMCS['subs'] if s[0] != 'StackMapTable']
infoMCS['subs'] = [('StackMapTable', smt)]  # drop stale LineNumberTable/LocalVariableTable
put_code(cMCS, mMCS, infoMCS)
save(cMCS, 'net/augustus/config/ModuleConfigStorage.class')

# =====================================================================
# 4. ArrayList: glow fields + <init> block + lambda insertions
# =====================================================================
cAL = ClassFile(G + 'net/augustus/modules/render/ArrayList.class')
cF_AL = ClassFile(PORT + 'fcl_ArrayList.class')

# 4a. fields
for nm, ds in [('glow', 'Lnet/augustus/settings/BooleanValue;'),
               ('glowStrength', 'Lnet/augustus/settings/DoubleValue;')]:
    cAL.fields.append(dict(access=0x11, name=intern_utf8(cAL, nm), desc=intern_utf8(cAL, ds), attrs=[]))

# 4b. <init>: insert FCL glow init block (FCL init code [1210:1251]) before return at 1220
mInit = find_method(cAL, '<init>', '()V')
infoInit = parse_code(cAL, mInit)
mFInit = find_method(cF_AL, '<init>', '()V')
infoFInit = parse_code(cF_AL, mFInit)

block = infoFInit['code'][1210:1251]
# verify block decodes into whole instructions
chk = 0
for pos, op, size in decode(block):
    chk = pos + size
assert chk == 41, chk
blk = remap_code(cF_AL, cAL, block)
assert len(blk) == 41
gcode = infoInit['code']
assert len(gcode) == 1221 and gcode[-1] == 0xb1
infoInit['code'] = gcode[:1220] + blk + gcode[1220:]
put_code(cAL, mInit, infoInit)

# 4c. lambda$onRender$21: two glow insertions
mL = find_method(cAL, 'lambda$onRender$21')
infoL = parse_code(cAL, mL)
code = infoL['code']
assert len(code) == 1704, len(code)

# cross-check instruction starts
starts = {}
for pos, op, size in decode(code):
    starts[pos] = (op, size)
assert starts.get(1517, (None,))[0] == 0xb6 and starts[1517][1] == 3
assert starts.get(1597, (None,))[0] == 0xb6 and starts[1597][1] == 3

# FCL glow blocks: [1280:1312] and [1392:1424] (identical)
fblk = infoFInit  # placeholder to avoid confusion
infoFL = parse_code(cF_AL, find_method(cF_AL, 'lambda$onRender$0'))
fcode = infoFL['code']
assert len(fcode) == 1531
for p0 in (1280, 1392):
    seg = fcode[p0:p0 + 32]
    chk = 0
    for pos, op, size in decode(seg):
        chk = pos + size
    assert chk == 32, (p0, chk)
blk_fcl = fcode[1280:1280 + 32]
blk_cp = remap_code(cF_AL, cAL, blk_fcl)
assert len(blk_cp) == 32
# verify ifeq rel == 25
assert blk_cp[7] == 0x99 and struct.unpack_from('>h', blk_cp, 8)[0] == 25
# verify arg slots in FCL block: 17,18,19,21,23
assert sum(blk_cp[10:20]) >= 0
pairs_fcl = [(10, blk_cp[11]), (12, blk_cp[13]), (14, blk_cp[15]), (16, blk_cp[17]), (18, blk_cp[19])]
print('fcl block arg slots:', pairs_fcl)
assert pairs_fcl == [(10, 17), (12, 18), (14, 19), (16, 21), (18, 23)]


def mkblock(slots):
    b = bytearray(blk_cp)
    # slots: font, str, x, y, color
    b[11] = slots[0]; b[13] = slots[1]; b[15] = slots[2]; b[17] = slots[3]; b[19] = slots[4]
    return bytes(b)


block1 = mkblock((18, 19, 20, 22, 24))
block2 = mkblock((18, 25, 20, 22, 24))

inserts = [(1517, block1), (1597, block2)]
newcode = apply_inserts(code, inserts)
assert len(newcode) == 1704 + 64

# SMT
smt_orig = [sb for sn, sb in infoL['subs'] if sn == 'StackMapTable'][0]
frames = parse_smt(cAL, smt_orig)


def desc_params(desc):
    s = desc[1:desc.index(')')]
    out = []
    i = 0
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
        elif ch in 'ZBCSI':
            out.append('Int'); i += 1
        elif ch == 'F':
            out.append('Float'); i += 1
        elif ch == 'D':
            out.append('Double'); i += 1
        else:
            raise Exception('desc type ' + ch)
    return out


def norm_desc(desc):
    # class descriptors use '/' -> same as internal names in ('Obj', name)
    return desc


is_static = bool(mL['access'] & 0x0008)
init = [] if is_static else [('Obj', 'net/augustus/modules/render/ArrayList')]
init += desc_params(cAL.utf(mL['desc']))
cur = list(init)
stacks = []
absl = []
for fr in frames:
    k = fr['kind']
    if k == 'same':
        st = []
    elif k == 'same1':
        st = [fr['item']]
    elif k == 'chop':
        cur = cur[:len(cur) - fr['k']]; st = []
    elif k == 'append':
        cur = cur + fr['items']; st = []
    elif k == 'full':
        cur = list(fr['locs']); st = fr['stack']
    else:
        raise Exception(k)
    absl.append(list(cur)); stacks.append(st)

# sanity: frame at 1420 must match its parsed full locals
for fr, al, st in zip(frames, absl, stacks):
    if fr['off'] == 1420:
        assert al == fr['locs'], (al, fr['locs'])
        base = al

print('simulated frames:', len(frames), 'base len', len(base))

# shift frames and convert to absolute full frames
ins_sorted = sorted(inserts)
new_frames = []
for fr, al, st in zip(frames, absl, stacks):
    new_frames.append(dict(off=addr_map(fr['off'], ins_sorted), kind='full',
                           locs=al, stack=st))

# new frames (full)
stack_items = [('Obj', 'net/augustus/font/DynamicFontUtil'), ('Obj', 'java/lang/String'),
               'Double', 'Double', 'Int', 'Int']
f1 = dict(off=addr_map(1517, ins_sorted), kind='full',
          locs=base + [('Obj', 'net/augustus/font/DynamicFontUtil'), ('Obj', 'java/lang/String'),
                       'Double', 'Double', 'Int'],
          stack=stack_items)
f2 = dict(off=addr_map(1597, ins_sorted), kind='full',
          locs=base + [('Obj', 'net/augustus/font/DynamicFontUtil'), ('Obj', 'java/lang/String'),
                       'Double', 'Double', 'Int', ('Obj', 'java/lang/String')],
          stack=stack_items)
print('new frame offsets', f1['off'], f2['off'])

new_frames = new_frames + [f1, f2]
new_frames.sort(key=lambda x: x['off'])
smt_new = enc_smt(cAL, new_frames)

# exception table (empty)
assert not infoL['exc'], infoL['exc']
infoL['stack'] = 18
infoL['code'] = newcode
infoL['subs'] = [('StackMapTable', smt_new)]  # drop stale LineNumberTable/LocalVariableTable
put_code(cAL, mL, infoL)

save(cAL, 'net/augustus/modules/render/ArrayList.class')
print('ALL PATCHES DONE')
