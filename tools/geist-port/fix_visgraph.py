import sys, struct, zipfile, os
sys.path.insert(0, '/root/work/rr')
sys.path.insert(0, '/root/work/port')
from classbuilder import ClassFile
from cputil import intern_utf8, intern_field

JAR = '/root/work/port/out_port.jar'
REL = 'net/minecraft/client/renderer/chunk/VisGraph.class'
OUTP = '/root/work/port/patched/' + REL

z = zipfile.ZipFile(JAR)
data = z.read(REL)
z.close()
tmp = '/tmp/VisGraph.class'
open(tmp, 'wb').write(data)

c = ClassFile(tmp)
names = [c.utf(m['name']) for m in c.methods]
print('has setLimitScan before?', 'setLimitScan' in names)

if 'setLimitScan' not in names:
    # field: private boolean limitScan
    c.fields.append(dict(access=0x2, name=intern_utf8(c, 'limitScan'), desc=intern_utf8(c, 'Z'), attrs=[]))
    fref = intern_field(c, 'net/minecraft/client/renderer/chunk/VisGraph', 'limitScan', 'Z')
    code = bytes([0x2a, 0x1b, 0xb5]) + struct.pack('>H', fref) + b'\xb1'
    ok, od = intern_utf8(c, 'setLimitScan'), intern_utf8(c, '(Z)V')
    cname = intern_utf8(c, 'Code')
    payload = struct.pack('>HHI', 2, 2, len(code)) + code + struct.pack('>H', 0) + struct.pack('>H', 0)
    c.methods.append(dict(access=0x1, name=ok, desc=od, attrs=[(cname, payload)]))
    print('added setLimitScan + field')

os.makedirs(os.path.dirname(OUTP), exist_ok=True)
out = c.build()
open(OUTP, 'wb').write(out)
print('wrote', OUTP, len(out))
