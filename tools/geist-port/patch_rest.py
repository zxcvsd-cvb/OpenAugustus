import sys, struct, os
sys.path.insert(0, '/root/work/rr')
sys.path.insert(0, '/root/work/port')
from classbuilder import ClassFile
from cputil import (intern_utf8, intern_class, intern_string, intern_method, intern_field,
                    canon, remap_code2, decode)

PORT = '/root/work/port/'
G = PORT + 'geistclass3/'
OUT = PORT + 'patched/'
BR_OPS = set(range(0x99, 0xa7)) | {0xc6, 0xc7, 0xa7, 0xa8}


# ---------------- code attr helpers ----------------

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
    raise KeyError('no code')


def pack_code(c, info):
    av = struct.pack('>HHI', info['stack'], info['locals'], len(info['code'])) + info['code']
    av += struct.pack('>H', len(info['exc']))
    for s, e, h, t in info['exc']:
        av += struct.pack('>HHHH', s, e, h, t)
    av += struct.pack('>H', len(info['subs']))
    for sn, sb in info['subs']:
        av += struct.pack('>HI', intern_utf8(c, sn), len(sb)) + sb
    return av


def put_code(c, m, info):
    m['attrs'][info['k']] = (info['an'], pack_code(c, info))


def find_method(c, name, desc=None):
    for m in c.methods:
        if c.utf(m['name']) == name and (desc is None or c.utf(m['desc']) == desc):
            return m
    raise KeyError(name)


# ---------------- smt ----------------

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
        nm = {0: 'Top', 1: 'Int', 2: 'Float', 3: 'Double', 4: 'Long', 5: 'Null', 6: 'This'}.get(t, 'T%d' % t)
        return nm, p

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
            raise Exception('ft %d' % ft)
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
    out = struct.pack('>H', len(frames))
    prev = -1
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
    s = desc[1:desc.index(')')]
    out = []; i = 0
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
        elif ch == 'J':
            out.append('Long'); i += 1
        else:
            raise Exception('desc ' + ch)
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


# ---------------- generic shift-insert for code with branches & smt ----------------

def insert_and_fix(c, m, info, pos, blk):
    """insert blk at pos. Branch targets at exactly pos point to the block start (pos).
       returns new info dict"""
    code = info['code']
    newcode = code[:pos] + blk + code[pos:]
    delta = len(blk)

    def fpos(a):
        return a if a < pos else a + delta

    def ftgt(a):
        if a == pos: return pos
        return a if a < pos else a + delta

    buf = bytearray(newcode)
    for p, op, size in decode(code):
        if op in BR_OPS:
            rel = struct.unpack_from('>h', code, p + 1)[0]
            tgt = p + rel
            np = fpos(p); nt = ftgt(tgt)
            struct.pack_into('>h', buf, np + 1, nt - np)
    info['code'] = bytes(buf)
    # exc
    if info['exc']:
        ne = []
        for s, e, h, t in info['exc']:
            ne.append([ftgt(s) if s == pos else fpos(s), fpos(e), fpos(h), t])
        info['exc'] = ne
    # smt
    smts = [sb for sn, sb in info['subs'] if sn == 'StackMapTable']
    if smts:
        frames = parse_smt(c, smts[0])
        sims = sim_frames(c, m, frames)
        nf = []
        for fr, (locs, stk) in zip(frames, sims):
            off = ftgt(fr['off']) if fr['off'] == pos else fpos(fr['off'])
            nf.append(dict(off=off, kind='full', locs=locs, stack=stk))
        nf.sort(key=lambda x: x['off'])
        newsmt = enc_smt(c, nf)
        info['subs'] = [(sn, newsmt if sn == 'StackMapTable' else sb) for sn, sb in info['subs']]
        # remove stale debug tables
        info['subs'] = [s for s in info['subs'] if s[0] == 'StackMapTable']
    else:
        info['subs'] = []
    return info


def save(c, rel):
    pth = OUT + rel
    os.makedirs(os.path.dirname(pth), exist_ok=True)
    data = c.build()
    open(pth, 'wb').write(data)
    print('wrote', pth, len(data))


# =====================================================================
# 1. Entity.getDisplayNameString: NameProtectHook.replace
# =====================================================================
cE = ClassFile(G + 'net/minecraft/entity/Entity.class')
mE = find_method(cE, 'getDisplayNameString', '()Ljava/lang/String;')
iE = parse_code(cE, mE)
assert len(iE['code']) == 24
idxR = intern_method(cE, 'net/augustus/utils/NameProtectHook', 'replace',
                     '(Ljava/lang/String;)Ljava/lang/String;')
blkE = b'\xb8' + struct.pack('>H', idxR)
iE['code'] = iE['code'][:23] + blkE + iE['code'][23:]
iE['subs'] = []
put_code(cE, mE, iE)
save(cE, 'net/minecraft/entity/Entity.class')

# =====================================================================
# 2. RendererLivingEntity.renderName: NameProtectHook.replace
# =====================================================================
cR = ClassFile(G + 'net/minecraft/client/renderer/entity/RendererLivingEntity.class')
mR = find_method(cR, 'renderName', '(Lnet/minecraft/entity/EntityLivingBase;DDD)V')
iR = parse_code(cR, mR)
assert len(iR['code']) == 596
idxR2 = intern_method(cR, 'net/augustus/utils/NameProtectHook', 'replace',
                      '(Ljava/lang/String;)Ljava/lang/String;')
blkR = b'\x19\x0c' + b'\xb8' + struct.pack('>H', idxR2) + b'\x3a\x0c'
assert len(blkR) == 7
iR = insert_and_fix(cR, mR, iR, 326, blkR)
put_code(cR, mR, iR)
save(cR, 'net/minecraft/client/renderer/entity/RendererLivingEntity.class')

# =====================================================================
# 3. ModuleManager: 5 custom module fields + init
# =====================================================================
cMM = ClassFile(G + 'net/augustus/modules/ModuleManager.class')
mMM = find_method(cMM, '<init>', '()V')
iMM = parse_code(cMM, mMM)
code = iMM['code']
assert len(code) == 3004, len(code)

oldMM = ClassFile('/tmp/old_MM.class')
oldfields = {oldMM.utf(f['name']): f for f in oldMM.fields}
MODS = [('throwPearl', 'net/augustus/modules/player/ThrowPearl'),
        ('augustusServer', 'net/augustus/modules/misc/AugustusServer'),
        ('ircChat', 'net/augustus/modules/misc/IRCChat'),
        ('irc', 'net/augustus/modules/misc/IRC')]


def mkblock(c, field, clsname):
    ci = intern_class(c, clsname)
    ctor = intern_method(c, clsname, '<init>', '()V')
    fref = intern_field(c, 'net/augustus/modules/ModuleManager', field,
                        'L%s;' % clsname)
    return b'\x2a' + b'\xbb' + struct.pack('>H', ci) + b'\x59' + b'\xb7' + struct.pack('>H', ctor) + b'\xb5' + struct.pack('>H', fref)


blocks = b''
for field, cls in MODS:
    of = oldfields[field]
    cMM.fields.append(dict(access=of['access'], name=intern_utf8(cMM, field),
                           desc=intern_utf8(cMM, 'L%s;' % cls), attrs=[]))
    blocks += mkblock(cMM, field, cls)
assert len(blocks) == 44

of_np = oldfields['nameProtect']
cMM.fields.append(dict(access=of_np['access'], name=intern_utf8(cMM, 'nameProtect'),
                       desc=intern_utf8(cMM, 'Lnet/augustus/modules/misc/NameProtect;'), attrs=[]))
blkNP = mkblock(cMM, 'nameProtect', 'net/augustus/modules/misc/NameProtect')
assert len(blkNP) == 11

newcode = code[:2988] + blocks + code[2988:3003] + blkNP + code[3003:]
# branch fix
buf = bytearray(newcode)


def fMM(a):
    if a < 2988: return a
    if a < 3003 + 44: return a + 44
    return a + 55


for p, op, size in decode(code):
    if op in BR_OPS:
        rel = struct.unpack_from('>h', code, p + 1)[0]
        tgt = p + rel
        np = fMM(p)
        if tgt == 2988:
            nt = 2988          # branch to block1 start
        else:
            nt = fMM(tgt)
        struct.pack_into('>h', buf, np + 1, nt - np)
iMM['code'] = bytes(buf)
iMM['subs'] = [s for s in iMM['subs'] if s[0] == 'StackMapTable']
put_code(cMM, mMM, iMM)
save(cMM, 'net/augustus/modules/ModuleManager.class')

# =====================================================================
# 4. Augustus: fields, methods, init, initializeClient
# =====================================================================
cAU = ClassFile(G + 'net/augustus/Augustus.class')
oldAU = ClassFile('/tmp/old_AUG.class')
oldf = {oldAU.utf(f['name']): f for f in oldAU.fields}

for nm, ds in [('apiKeys', 'Ljava/util/List;'),
               ('customBackgroundManager', 'Lnet/augustus/utils/shader/CustomBackgroundManager;'),
               ('dangoMusic', 'Ljava/lang/Object;'),
               ('questManager', 'Lnet/augustus/quests/QuestManager;')]:
    of = oldf[nm]
    cAU.fields.append(dict(access=of['access'], name=intern_utf8(cAU, nm),
                           desc=intern_utf8(cAU, ds), attrs=[]))


def clone_method(old_c, old_m, dst_c, name, desc, replace=False):
    info = parse_code(old_c, old_m)
    newcode, o2n = remap_code2(old_c, dst_c, info['code'])
    # exc
    ne = []
    for s, e, h, t in info['exc']:
        catch = 0
        if t:
            cn = canon(old_c, t)[1]
            catch = intern_class(dst_c, cn)
        ne.append([o2n.get(s, s), o2n.get(e, e), o2n.get(h, h), catch])
    # smt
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
        raise Exception('no code attr')
    else:
        an = intern_utf8(dst_c, 'Code')
        av = pack_code(dst_c, newinfo)
        dst_c.methods.append(dict(access=old_m['access'], name=intern_utf8(dst_c, name),
                                   desc=intern_utf8(dst_c, desc), attrs=[(an, av)]))
        return None


# add getters/setters
for nm, ds in [('getApiKeys', '()Ljava/util/List;'),
               ('getQuestManager', '()Lnet/augustus/quests/QuestManager;'),
               ('setQuestManager', '(Lnet/augustus/quests/QuestManager;)V'),
               ('getCustomBackgroundManager', '()Lnet/augustus/utils/shader/CustomBackgroundManager;')]:
    om = find_method(oldAU, nm, ds)
    clone_method(oldAU, om, cAU, nm, ds, replace=False)

# restore FCL custom getUser* implementations
for nm, ds in [('getUsername', '()Ljava/lang/String;'),
               ('getUserLevel', '()I'),
               ('getUserRank', '()Ljava/lang/String;'),
               ('getUserRankColor', '()Ljava/lang/String;'),
               ('getUserExperience', '()I')]:
    om = find_method(oldAU, nm, ds)
    clone_method(oldAU, om, cAU, nm, ds, replace=True)

# <init>: apiKeys init + questManager=null before return (offset 151)
mI = find_method(cAU, '<init>', '()V')
iI = parse_code(cAU, mI)
assert len(iI['code']) == 152 and iI['code'][-1] == 0xb1
ak = intern_field(cAU, 'net/augustus/Augustus', 'apiKeys', 'Ljava/util/List;')
qm = intern_field(cAU, 'net/augustus/Augustus', 'questManager', 'Lnet/augustus/quests/QuestManager;')
cow = intern_class(cAU, 'java/util/concurrent/CopyOnWriteArrayList')
cowinit = intern_method(cAU, 'java/util/concurrent/CopyOnWriteArrayList', '<init>', '()V')
blk = (b'\x2a' + b'\xbb' + struct.pack('>H', cow) + b'\x59' + b'\xb7' + struct.pack('>H', cowinit)
       + b'\xb5' + struct.pack('>H', ak)
       + b'\x2a' + b'\x01' + b'\xb5' + struct.pack('>H', qm))
iI['code'] = iI['code'][:151] + blk + iI['code'][151:]
iI['subs'] = []
put_code(cAU, mI, iI)

# initializeClient: insert dangoMusic after putfield moduleManager (103),
# and customBackgroundManager after putfield backgroundShaderManager (200)
mIC = find_method(cAU, 'initializeClient', '()V')
iIC = parse_code(cAU, mIC)
code = iIC['code']
assert len(code) == 298
# verify offsets
assert code[100:103] == b'\xb5' + struct.pack('>H', intern_field(cAU, 'net/augustus/Augustus', 'moduleManager', 'Lnet/augustus/modules/ModuleManager;'))
assert code[197:200] == b'\xb5' + struct.pack('>H', intern_field(cAU, 'net/augustus/Augustus', 'backgroundShaderManager', 'Lnet/augustus/utils/shader/BackgroundShaderManager;'))

dgcls = intern_class(cAU, 'me/sorihiko/dango/augustus/AugustusModule')
dgctor = intern_method(cAU, 'me/sorihiko/dango/augustus/AugustusModule', '<init>', '()V')
dgf = intern_field(cAU, 'net/augustus/Augustus', 'dangoMusic', 'Ljava/lang/Object;')
blkA = b'\x2a' + b'\xbb' + struct.pack('>H', dgcls) + b'\x59' + b'\xb7' + struct.pack('>H', dgctor) + b'\xb5' + struct.pack('>H', dgf)

cgcls = intern_class(cAU, 'net/augustus/utils/shader/CustomBackgroundManager')
cgctor = intern_method(cAU, 'net/augustus/utils/shader/CustomBackgroundManager', '<init>', '()V')
cgf = intern_field(cAU, 'net/augustus/Augustus', 'customBackgroundManager', 'Lnet/augustus/utils/shader/CustomBackgroundManager;')
blkB = b'\x2a' + b'\xbb' + struct.pack('>H', cgcls) + b'\x59' + b'\xb7' + struct.pack('>H', cgctor) + b'\xb5' + struct.pack('>H', cgf)
assert len(blkA) == 11 and len(blkB) == 11

newcode = code[:103] + blkA + code[103:200] + blkB + code[200:]
buf = bytearray(newcode)


def fIC(a):
    d = 0
    if a >= 103: d += 11
    if a >= 200: d += 11
    return a + d


for p, op, size in decode(code):
    if op in BR_OPS:
        rel = struct.unpack_from('>h', code, p + 1)[0]
        tgt = p + rel
        np = fIC(p); nt = fIC(tgt)
        struct.pack_into('>h', buf, np + 1, nt - np)
iIC['code'] = bytes(buf)
for e in iIC['exc']:
    e[0] = fIC(e[0]); e[1] = fIC(e[1]); e[2] = fIC(e[2])
smts = [sb for sn, sb in iIC['subs'] if sn == 'StackMapTable']
frames = parse_smt(cAU, smts[0])
sims = sim_frames(cAU, mIC, frames)
nf = []
for fr, (locs, stk) in zip(frames, sims):
    nf.append(dict(off=fIC(fr['off']), kind='full', locs=locs, stack=stk))
nf.sort(key=lambda x: x['off'])
iIC['subs'] = [('StackMapTable', enc_smt(cAU, nf))]
put_code(cAU, mIC, iIC)
save(cAU, 'net/augustus/Augustus.class')

# =====================================================================
# 5. PlayerUtil: restore FCL getPlayerHealthByMode + readScore
# =====================================================================
cPU = ClassFile(G + 'net/augustus/utils/player/PlayerUtil.class')
oldPU = ClassFile('/tmp/old_PlayerUtil.class')
omh = find_method(oldPU, 'getPlayerHealthByMode',
                  '(Lnet/augustus/settings/StringValue;Lnet/minecraft/entity/player/EntityPlayer;)F')
clone_method(oldPU, omh, cPU, 'getPlayerHealthByMode',
             '(Lnet/augustus/settings/StringValue;Lnet/minecraft/entity/player/EntityPlayer;)F',
             replace=True)
ors = find_method(oldPU, 'readScore',
                  '(Lnet/minecraft/scoreboard/Scoreboard;Lnet/minecraft/entity/player/EntityPlayer;I)F')
clone_method(oldPU, ors, cPU, 'readScore',
             '(Lnet/minecraft/scoreboard/Scoreboard;Lnet/minecraft/entity/player/EntityPlayer;I)F',
             replace=False)
save(cPU, 'net/augustus/utils/player/PlayerUtil.class')

print('ALL REST PATCHES DONE')
