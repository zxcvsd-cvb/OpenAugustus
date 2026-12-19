"""CP helpers for patching class files (support holes for long/double)."""
import struct, sys
sys.path.insert(0, '/root/work/rr')


def items(c):
    for i in sorted(c.cp):
        raw = c.cp[i]
        if raw:
            yield i, raw


def next_index(c):
    return (max(c.cp) + 1) if c.cp else 1


def find_utf(c, s):
    b = s.encode('utf-8')
    for i, raw in items(c):
        if raw[0] == 1:
            l = struct.unpack_from('>H', raw, 1)[0]
            if raw[3:3 + l] == b:
                return i
    return None


def intern_utf8(c, s):
    i = find_utf(c, s)
    if i: return i
    b = s.encode('utf-8')
    n = next_index(c)
    c.cp[n] = b'\x01' + struct.pack('>H', len(b)) + b
    return n


def intern_class(c, name):
    u = intern_utf8(c, name)
    for i, raw in items(c):
        if raw[0] == 7 and struct.unpack_from('>H', raw, 1)[0] == u:
            return i
    n = next_index(c)
    c.cp[n] = b'\x07' + struct.pack('>H', u)
    return n


def intern_string(c, s):
    u = intern_utf8(c, s)
    for i, raw in items(c):
        if raw[0] == 8 and struct.unpack_from('>H', raw, 1)[0] == u:
            return i
    n = next_index(c)
    c.cp[n] = b'\x08' + struct.pack('>H', u)
    return n


def intern_nat(c, name, desc):
    a = intern_utf8(c, name); d = intern_utf8(c, desc)
    for i, raw in items(c):
        if raw[0] == 12:
            x, y = struct.unpack_from('>HH', raw, 1)
            if x == a and y == d:
                return i
    n = next_index(c)
    c.cp[n] = b'\x0c' + struct.pack('>HH', a, d)
    return n


def intern_ref(c, tag, cls, name, desc):
    ci = intern_class(c, cls); nt = intern_nat(c, name, desc)
    for i, raw in items(c):
        if raw[0] == tag:
            x, y = struct.unpack_from('>HH', raw, 1)
            if x == ci and y == nt:
                return i
    n = next_index(c)
    c.cp[n] = bytes([tag]) + struct.pack('>HH', ci, nt)
    return n


def intern_method(c, cls, name, desc):
    return intern_ref(c, 10, cls, name, desc)


def intern_interface(c, cls, name, desc):
    return intern_ref(c, 11, cls, name, desc)


def intern_field(c, cls, name, desc):
    return intern_ref(c, 9, cls, name, desc)


def intern_int(c, v):
    for i, raw in items(c):
        if raw[0] == 3 and struct.unpack_from('>i', raw, 1)[0] == v:
            return i
    n = next_index(c)
    c.cp[n] = b'\x03' + struct.pack('>i', v)
    return n


def intern_float_raw(c, bits):
    for i, raw in items(c):
        if raw[0] == 4 and struct.unpack_from('>I', raw, 1)[0] == bits:
            return i
    n = next_index(c)
    c.cp[n] = b'\x04' + struct.pack('>I', bits)
    return n


def intern_double_raw(c, hi, lo):
    for i, raw in items(c):
        if raw[0] == 6:
            h, l = struct.unpack_from('>II', raw, 1)
            if h == hi and l == lo:
                return i
    n = next_index(c)
    c.cp[n] = b'\x06' + struct.pack('>II', hi, lo)
    c.cp[n + 1] = b''  # hole
    return n


def intern_long_raw(c, hi, lo):
    for i, raw in items(c):
        if raw[0] == 5:
            h, l = struct.unpack_from('>II', raw, 1)
            if h == hi and l == lo:
                return i
    n = next_index(c)
    c.cp[n] = b'\x05' + struct.pack('>II', hi, lo)
    c.cp[n + 1] = b''
    return n


def canon(c, idx):
    raw = c.cp.get(idx)
    if raw is None or not raw:
        raise Exception('bad cp idx %d' % idx)
    tag = raw[0]
    if tag == 1:
        return ('utf8', c.utf(idx))
    if tag == 3:
        return ('int', struct.unpack_from('>i', raw, 1)[0])
    if tag == 4:
        return ('float', struct.unpack_from('>I', raw, 1)[0])
    if tag == 5:
        return ('long',) + struct.unpack_from('>II', raw, 1)
    if tag == 6:
        return ('double',) + struct.unpack_from('>II', raw, 1)
    if tag == 7:
        return ('class', canon(c, struct.unpack_from('>H', raw, 1)[0])[1])
    if tag == 8:
        return ('string', canon(c, struct.unpack_from('>H', raw, 1)[0])[1])
    if tag in (9, 10, 11):
        a, b = struct.unpack_from('>HH', raw, 1)
        cl = canon(c, a)[1]; nt = canon(c, b)
        return ('ref', tag, cl, nt[1], nt[2])
    if tag == 12:
        a, b = struct.unpack_from('>HH', raw, 1)
        return ('nat', canon(c, a)[1], canon(c, b)[1])
    if tag == 15:
        k = raw[1]; i = struct.unpack_from('>H', raw, 2)[0]
        return ('mh', k, canon(c, i))
    if tag == 16:
        return ('mt', canon(c, struct.unpack_from('>H', raw, 1)[0])[1])
    if tag == 17:
        return ('unused',)
    raise Exception('canon tag %d' % tag)


def intern(c, cc):
    t = cc[0]
    if t == 'utf8': return intern_utf8(c, cc[1])
    if t == 'int': return intern_int(c, cc[1])
    if t == 'float': return intern_float_raw(c, cc[1])
    if t == 'long': return intern_long_raw(c, cc[1], cc[2])
    if t == 'double': return intern_double_raw(c, cc[1], cc[2])
    if t == 'class': return intern_class(c, cc[1])
    if t == 'string': return intern_string(c, cc[1])
    if t == 'nat': return intern_nat(c, cc[1], cc[2])
    if t == 'ref':
        _, tag, cl, nm, ds = cc
        return intern_ref(c, tag, cl, nm, ds)
    if t == 'mh':
        inner = intern(c, cc[2])
        for i, raw in items(c):
            if raw[0] == 15 and raw[1] == cc[1] and struct.unpack_from('>H', raw, 2)[0] == inner:
                return i
        n = next_index(c)
        c.cp[n] = bytes([15, cc[1]]) + struct.pack('>H', inner)
        return n
    if t == 'mt':
        u = intern_utf8(c, cc[1])
        for i, raw in items(c):
            if raw[0] == 16 and struct.unpack_from('>H', raw, 1)[0] == u:
                return i
        n = next_index(c)
        c.cp[n] = b'\x10' + struct.pack('>H', u)
        return n
    raise Exception('intern %r' % (cc,))


# ---- instruction decoding ----

LEN = [1] * 256
for _op, _n in {0x10: 2, 0x11: 3, 0x12: 2, 0x13: 3, 0x14: 3, 0x15: 2, 0x16: 2, 0x17: 2, 0x18: 2,
                0x19: 2, 0x36: 2, 0x37: 2, 0x38: 2, 0x39: 2, 0x3a: 2, 0x84: 3,
                0xb9: 5, 0xba: 5, 0xc8: 3, 0xc9: 5, 0xbc: 2, 0xc5: 4}.items():
    LEN[_op] = _n
for _op in list(range(0x99, 0xa9)) + [0xc6, 0xc7, 0xa7, 0xa8]:
    LEN[_op] = 3
for _op in [0xc0, 0xc1, 0xbd, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xbb]:
    LEN[_op] = 3

CP_OPS = {0x12: 1, 0x13: 2, 0x14: 2, 0xb2: 2, 0xb3: 2, 0xb4: 2, 0xb5: 2, 0xb6: 2, 0xb7: 2,
          0xb8: 2, 0xb9: 2, 0xba: 2, 0xbb: 2, 0xbd: 2, 0xc0: 2, 0xc1: 2}
# (offset within instruction of the 2-byte cp index)
CP_OFF = {0x12: 1}
for _op in CP_OPS:
    CP_OFF.setdefault(_op, 1)


def decode(code):
    """yield (pos, op, size)"""
    p = 0
    n = len(code)
    while p < n:
        op = code[p]
        if op in (0xaa, 0xab):
            pad = (4 - ((p + 1) % 4)) % 4
            base = p + 1 + pad
            if op == 0xaa:
                d, lo, hi = struct.unpack_from('>iii', code, base)
                size = base - p + 12 + (hi - lo + 1) * 4
            else:
                d, npairs = struct.unpack_from('>ii', code, base)
                size = base - p + 8 + npairs * 8
            yield p, op, size
            p += size
        else:
            size = LEN[op]
            yield p, op, size
            p += size


def remap_code(src, dst, code):
    b = bytearray(code)
    for pos, op, size in decode(code):
        if op == 0xba:
            raise Exception('invokedynamic in remap_code unsupported')
        if op in CP_OPS:
            if op == 0x12:
                i = b[pos + 1]
                cc = canon(src, i); ni = intern(dst, cc)
                if ni > 255:
                    raise Exception('ldc overflow -> need ldc_w at pos %d' % pos)
                b[pos + 1] = ni
            else:
                i = struct.unpack_from('>H', code, pos + 1)[0]
                cc = canon(src, i); ni = intern(dst, cc)
                struct.pack_into('>H', b, pos + 1, ni)
    return b


BR_OPS = set(range(0x99, 0xa7)) | {0xc6, 0xc7, 0xa7, 0xa8}


def remap_code2(src, dst, code):
    """remap + widen ldc->ldc_w as needed. returns (newcode, old2new dict)"""
    out = bytearray()
    old2new = {}
    for pos, op, size in decode(code):
        old2new[pos] = len(out)
        if op == 0xba:
            raise Exception('invokedynamic unsupported')
        if op == 0x12:
            i = code[pos + 1]
            cc = canon(src, i); ni = intern(dst, cc)
            if ni > 255:
                out += b'\x13' + struct.pack('>H', ni)
            else:
                out += bytes([0x12, ni])
        elif op in CP_OPS:
            i = struct.unpack_from('>H', code, pos + 1)[0]
            cc = canon(src, i); ni = intern(dst, cc)
            out += code[pos:pos + 1] + struct.pack('>H', ni) + code[pos + 3:pos + size]
        else:
            out += code[pos:pos + size]
    old2new[len(code)] = len(out)
    for pos, op, size in decode(code):
        if op in BR_OPS:
            rel = struct.unpack_from('>h', code, pos + 1)[0]
            tgt = pos + rel
            np = old2new[pos]; nt = old2new[tgt]
            struct.pack_into('>h', out, np + 1, nt - np)
    return bytes(out), old2new
