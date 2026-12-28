#!/usr/bin/env python3
"""Pack system.img + boot.img into a recovery zip that uses the updater of the Android 9 build."""
import hashlib, os, subprocess, sys, zipfile
if len(sys.argv) != 4: sys.exit('usage: pack-zip.py <LineageOS 24.0 tree> <LineageOS 16.0 zip for this phone> <new zip>')
T, A9, name = [os.path.abspath(x) for x in sys.argv[1:]]
O = T + '/out/target/product/grandprimevelte'
BIN = T + '/out/host/linux-x86/bin'
OUT = os.path.dirname(name)
raw, dat, br = OUT+'/system.raw', OUT+'/system.new.dat', OUT+'/system.new.dat.br'
B = 4096
def run(*c): subprocess.check_call(c)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()

for p in (raw, dat, br):
    if os.path.exists(p): os.remove(p)
run(BIN+'/simg2img', O+'/system.img', raw)
total = os.path.getsize(raw) // B
assert os.path.getsize(raw) == 1932525568, os.path.getsize(raw)

# ranges with data / without data
data, zero, last, start = [], [], None, 0
Z = b'\0' * B
with open(raw, 'rb') as f, open(dat, 'wb') as d:
    i = 0
    while True:
        chunk = f.read(B * 1024)
        if not chunk: break
        for o in range(0, len(chunk), B):
            b = chunk[o:o+B]; t = b != Z
            if t: d.write(b)
            if t != last:
                if last is not None: (data if last else zero).append((start, i))
                start, last = i, t
            i += 1
    (data if last else zero).append((start, i))
nd = sum(b-a for a, b in data); nz = sum(b-a for a, b in zero)
assert nd + nz == total
def rs(r): return str(2*len(r)) + ',' + ','.join('%d,%d' % x for x in r)
def groups(r, n=256): return [r[i:i+n] for i in range(0, len(r), n)]
# split big runs into 1024-block commands, like the official tool does
small = [(s, min(s+1024, b)) for a, b in data for s in range(a, b, 1024)]
cmds, cur, cnt = [], [], 0
for a, b in small:
    if cur and cnt + b - a > 1024: cmds.append(cur); cur, cnt = [], 0
    cur.append((a, b)); cnt += b - a
if cur: cmds.append(cur)
lines = ['4', str(total), '0', '0']
lines += ['new ' + rs(c) for c in cmds]
lines += ['zero ' + rs(g) for g in groups(zero)]
tl = '\n'.join(lines) + '\n'
print('blocks', total, 'data', nd, 'zero', nz, 'commands', len(lines) - 4)

run(BIN+'/brotli', '-q', '6', '-f', '-o', br, dat)

script = r'''assert(getprop("ro.product.device") == "grandprimevelte" || getprop("ro.build.product") == "grandprimevelte" ||
    run_program("/sbin/sh", "-c", "[ x$(getprop ro.product.device) = xgrandprimevelte ] || grep -q ^ro.product.device=grandprimevelte$ /default.prop") == "0" ||
    abort("E3004: This package is for device: grandprimevelte."););
ui_print("LineageOS 24.0 (Android 17) - SM-G531F");
show_progress(0.850000, 0);
ui_print("Writing system (this takes a few minutes)...");
block_image_update("/dev/block/platform/soc.2/by-name/SYSTEM", package_extract_file("system.transfer.list"), "system.new.dat.br", "system.patch.dat") ||
  abort("E1001: Failed to update system image.");
ui_print("Writing boot...");
show_progress(0.100000, 10);
package_extract_file("boot.img", "/dev/block/platform/soc.2/by-name/KERNEL");
set_progress(1.000000);
ui_print("Done. Coming from another system? Format data before the first start.");
'''
if os.path.exists(name): os.remove(name)
old = zipfile.ZipFile(A9)
with zipfile.ZipFile(name, 'w', zipfile.ZIP_DEFLATED, allowZip64=False) as z:
    for n in ('META-INF/com/google/android/update-binary',):
        print(n, 'compression in the old zip', old.getinfo(n).compress_type); z.writestr(n, old.read(n))
    print('dat compression in the old zip', old.getinfo('system.new.dat.br').compress_type, 'patch', old.getinfo('system.patch.dat').compress_type)
    z.writestr('META-INF/com/google/android/updater-script', script)
    z.writestr('system.transfer.list', tl)
    z.writestr(zipfile.ZipInfo('system.patch.dat'), b'')
    z.write(br, 'system.new.dat.br', zipfile.ZIP_STORED)
    z.write(O + '/boot.img', 'boot.img')

# dry run: apply the finished zip to an image full of garbage and compare
z = zipfile.ZipFile(name); assert z.testzip() is None
os.remove(dat); os.remove(br)
z.extract('system.new.dat.br', OUT); test = OUT + '/test.raw'
p = subprocess.Popen([BIN+'/brotli', '-d', '-c', OUT+'/system.new.dat.br'], stdout=subprocess.PIPE)
with open(test, 'wb') as t:
    for _ in range(total // 1024 + 1): t.write(b'\xaa' * B * 1024)
    t.truncate(total * B)
    for l in z.read('system.transfer.list').decode().splitlines()[4:]:
        c, r = l.split(); n = [int(x) for x in r.split(',')]; assert n[0] == len(n) - 1
        for a, b in zip(n[1::2], n[2::2]):
            t.seek(a * B)
            for s in range(a, b, 1024):
                k = (min(b, s + 1024) - s) * B
                x = p.stdout.read(k) if c == 'new' else b'\0' * k
                assert len(x) == k; t.write(x)
assert p.stdout.read(1) == b'' and p.wait() == 0
same = sha(test) == sha(raw); print('dry run identical:', same); assert same
assert hashlib.sha256(z.read('boot.img')).hexdigest() == sha(O + '/boot.img')
subprocess.call(['e2fsck', '-fn', raw])
for f in (test, raw, OUT+'/system.new.dat.br'): os.remove(f)
print(name, os.path.getsize(name), sha(name)); print('ZIP_OK')
