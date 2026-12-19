import sys, struct, zipfile
sys.path.insert(0, '/root/work/rr')
sys.path.insert(0, '/root/work/port')
from classbuilder import ClassFile
from cputil import intern_utf8, intern_string, intern_field, intern_method, intern_class, canon, intern

JAR = '/root/work/port/out_port.jar'
OUTP = '/root/work/port/patched/net/augustus/utils/ClientHoliday.class'
import os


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


z = zipfile.ZipFile(JAR)
data = z.read('net/augustus/utils/ClientHoliday.class')
z.close()
tmp = '/tmp/ClientHoliday.class'
open(tmp, 'wb').write(data)

c = ClassFile(tmp)
print('methods before:', [c.utf(m['name']) for m in c.methods])

# --- add field NONE ---
NONE_UTF = intern_utf8(c, 'NONE')
DESC_UTF = intern_utf8(c, 'Lnet/augustus/utils/ClientHoliday;')
c.fields.append(dict(access=0x4019, name=NONE_UTF, desc=DESC_UTF, attrs=[]))

s_none = intern_string(c, 'NONE')
s_date = intern_string(c, '00.00')
fref = intern_field(c, 'net/augustus/utils/ClientHoliday', 'NONE', 'Lnet/augustus/utils/ClientHoliday;')
ctor = intern_method(c, 'net/augustus/utils/ClientHoliday', '<init>',
                     '(Ljava/lang/String;IILjava/lang/String;)V')

# --- patch <clinit>: insert NONE construction before offset 96 ---
mcl = find_method(c, '<clinit>', '()V')
ci = parse_code(c, mcl)
code = ci['code']
assert len(code) == 103, len(code)
blk = bytearray()
blk += b'\xbb' + struct.pack('>H', intern_class(c, 'net/augustus/utils/ClientHoliday'))  # new
blk += b'\x59'                                   # dup
blk += b'\x12' + bytes([s_none])                 # ldc "NONE"
blk += b'\x10\x06'                               # bipush 6
blk += b'\x03'                                   # iconst_0 (unused int arg)
blk += b'\x12' + bytes([s_date])                 # ldc "00.00"
blk += b'\xb7' + struct.pack('>H', ctor)         # invokespecial <init>
blk += b'\xb3' + struct.pack('>H', fref)         # putstatic NONE
print('clinit block len', len(blk))
assert s_none < 256 and s_date < 256
newcode = code[:96] + bytes(blk) + code[96:]
ci['code'] = newcode
ci['subs'] = [s for s in ci['subs'] if s[0] == 'StackMapTable']
put_code(c, mcl, ci)

# --- patch $values: bipush 6 -> 7, append NONE entry before areturn ---
mv = find_method(c, '$values', '()[Lnet/augustus/utils/ClientHoliday;')
vi = parse_code(c, mv)
vcode = vi['code']
assert len(vcode) == 42, len(vcode)
assert vcode[0:2] == b'\x10\x06', vcode[:4].hex()
vcode = bytearray(vcode)
vcode[1] = 7
assert vcode[-1] == 0xb0  # areturn
add = bytearray()
add += b'\x59'                                   # dup
add += b'\x10\x06'                               # bipush 6
add += b'\xb2' + struct.pack('>H', fref)         # getstatic NONE
add += b'\x53'                                   # aastore
vcode[-1:-1] = add  # insert before areturn
vi['code'] = bytes(vcode)
vi['subs'] = [s for s in vi['subs'] if s[0] == 'StackMapTable']
put_code(c, mv, vi)

os.makedirs(os.path.dirname(OUTP), exist_ok=True)
out = c.build()
open(OUTP, 'wb').write(out)
print('wrote', OUTP, len(out))
