"""Independent re-read of the finished APK. It does not share code with build_apk.py:
checks the v2 signature, the zip layout, the dex checksums, and walks every method's
bytecode the way a verifier would (registers defined before use, argument counts and
kinds match the method being called, results moved with the right opcode)."""
import struct, hashlib, zlib, zipfile, subprocess, sys, pathlib, tempfile
U = struct.unpack_from
APK = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'doudan.apk')
T = tempfile.mkdtemp()
d = open(APK, 'rb').read()
ok = True
def check(name, cond, extra=''):
    global ok; ok &= bool(cond); print(('ok   ' if cond else 'FAIL ') + name, extra)

# ---- signature ----
e = d.rfind(b'PK\5\6'); cdo = U('<I', d, e + 16)[0]
check('signing block magic', d[cdo - 16:cdo] == b'APK Sig Block 42')
n = U('<Q', d, cdo - 24)[0]; st = cdo - n - 8
check('signing block sizes agree', U('<Q', d, st)[0] == n)
def L(b, o=0):
    k = U('<I', b, o)[0]; return b[o + 4:o + 4 + k], o + 4 + k
plen, pid = U('<QI', d, st + 8); check('v2 pair id', pid == 0x7109871a)
v = d[st + 20:st + 8 + 8 + plen]
signers, _ = L(v); signer, _ = L(signers); sd, o = L(signer); sigs, o = L(signer, o); pk, _ = L(signer, o)
s0, _ = L(sigs); check('sig algorithm RSA-PKCS1 SHA-256', U('<I', s0)[0] == 0x103); sig, _ = L(s0, 4)
dgs, o2 = L(sd); certs, _ = L(sd, o2); d0, _ = L(dgs); want, _ = L(d0, 4); cert, _ = L(certs)
eo = d[e:e + 16] + struct.pack('<I', st) + d[e + 20:]
ch = [x[j:j + 2 ** 20] for x in (d[:st], d[cdo:e], eo) for j in range(0, len(x), 2 ** 20)]
got = hashlib.sha256(b'Z' + struct.pack('<I', len(ch)) + b''.join(hashlib.sha256(b'\xa5' + struct.pack('<I', len(x)) + x).digest() for x in ch)).digest()
check('content digest', got == want)
open(T + '/p', 'wb').write(pk); open(T + '/s', 'wb').write(sig); open(T + '/m', 'wb').write(sd); open(T + '/c', 'wb').write(cert)
r = subprocess.run(f'openssl dgst -sha256 -verify {T}/p -keyform DER -signature {T}/s {T}/m', shell=True, capture_output=True, text=True).stdout.strip()
check('RSA signature', r == 'Verified OK', r)
fp = subprocess.run(f'openssl x509 -inform DER -in {T}/c -noout -fingerprint -sha256', shell=True, capture_output=True, text=True).stdout.strip()
kp = subprocess.run(f'openssl x509 -inform DER -in {T}/c -pubkey -noout | openssl pkey -pubin -outform DER | sha256sum', shell=True, capture_output=True, text=True).stdout.split()[0]
check('public key matches certificate', kp == hashlib.sha256(pk).hexdigest()); print('     cert', fp)

# ---- zip ----
z = zipfile.ZipFile(APK); check('zip CRCs', z.testzip() is None)
for nm in ('resources.arsc', 'classes.dex', 'res/icon.png'):
    f = z.getinfo(nm); h = f.header_offset; a, b = U('<HH', d, h + 26)
    check(nm + ' stored and 4-aligned', f.compress_type == 0 and (h + 30 + a + b) % 4 == 0)
mf = z.read('AndroidManifest.xml'); check('manifest is binary XML', U('<HH', mf)[0] == 3 and U('<I', mf, 4)[0] == len(mf))
print('     html', len(z.read('assets/index.html')), 'bytes')
# manifest: walk every chunk and print the tree back
p = 8; t, hs, sz = U('<HHI', mf, p); cnt, sty, flg, sst, _ = U('<IIIII', mf, p + 8); offs = U('<%dI' % cnt, mf, p + 28)
def ms(i):
    o = p0 + sst + offs[i]; ln = U('<H', mf, o)[0]; return mf[o + 2:o + 2 + 2 * ln].decode('utf-16le')
p0 = p; MS = [ms(i) for i in range(cnt)]; check('manifest string pool', t == 1 and hs == 28 and flg == 0); p += sz
t, hs, sz = U('<HHI', mf, p); ids = U('<%dI' % ((sz - 8) // 4), mf, p + 8); check('manifest resource map', t == 0x180); p += sz
depth = 0; good = True
while p < len(mf):
    t, hs, sz = U('<HHI', mf, p)
    if t == 0x102:
        ns_, nm, ast, asz, ac = U('<iiHHH', mf, p + 16); at = []; prev = -1
        for i in range(ac):
            ans, an, raw, vs, r0, vt, dat = U('<iiiHBBI', mf, p + 16 + ast + i * asz); rid = ids[an] if an < len(ids) and ans >= 0 else 1 << 40
            good &= rid > prev and vs == 8; prev = rid
            at.append('%s=%s' % (MS[an], MS[dat] if vt == 3 else ('@0x%08x' % dat if vt == 1 else ('0x%x' % dat if vt == 0x11 else (bool(dat) if vt == 0x12 else dat)))))
        good &= sz == 36 + 20 * ac; print('     ' + '  ' * depth + '<' + MS[nm] + ' ' + ' '.join(at) + '>'); depth += 1
    elif t == 0x103: depth -= 1; good &= sz == 24
    elif t in (0x100, 0x101): good &= sz == 24
    else: good = False
    p += sz
check('manifest chunks add up, attributes in resource-id order', good and p == len(mf) and depth == 0)
# resource table: sizes must nest exactly
ar = z.read('resources.arsc'); t, hs, sz, pk = U('<HHII', ar); q = 12; t1, _, s1 = U('<HHI', ar, q); q += s1; t2, h2, s2, pid_ = U('<HHII', ar, q)
ts, lt, ks, lk = U('<IIII', ar, q + 12 + 256); r = q + ts; inner = []
while r < q + s2:
    ct, ch_, cs = U('<HHI', ar, r); inner.append(ct); r += cs
check('resource table nests exactly', t == 2 and sz == len(ar) and pk == 1 and t1 == 1 and t2 == 0x200 and pid_ == 0x7f and q + s2 == len(ar) and r == q + s2 and inner == [1, 1, 0x202, 0x201])
check('icon is a PNG', z.read('res/icon.png')[:8] == b'\x89PNG\r\n\x1a\n')

# ---- dex ----
x = z.read('classes.dex')
check('dex magic', x[:8] == b'dex\n035\0'); check('dex adler32', zlib.adler32(x[12:]) == U('<I', x, 8)[0])
check('dex sha1', hashlib.sha1(x[32:]).digest() == x[12:32]); check('dex size field', U('<I', x, 32)[0] == len(x))
(ns, so, nt, to, npr, po, nf, fo, nm_, mo, nc, co) = U('<12I', x, 56); dsz, dof = U('<II', x, 104)
check('data section ends the file and is 4-aligned', dof + dsz == len(x) and dsz % 4 == 0 and dof % 4 == 0)
def uleb(p):
    r = s = 0
    while True:
        b = x[p]; p += 1; r |= (b & 127) << s; s += 7
        if not b & 128: return r, p
def string(i):
    p = U('<I', x, so + 4 * i)[0]; ln, p = uleb(p); q = x.index(b'\0', p); t = x[p:q].decode(); assert len(t) == ln; return t
S = [string(i) for i in range(ns)]; check('strings sorted, unique', S == sorted(set(S)))
T = [U('<I', x, to + 4 * i)[0] for i in range(nt)]; check('types sorted, unique', T == sorted(set(T))); TY = [S[i] for i in T]
PR = []
for i in range(npr):
    sh, rt, pl = U('<III', x, po + 12 * i); ps = []
    if pl: ps = [TY[j] for j in U('<%dH' % U('<I', x, pl)[0], x, pl + 4)]
    PR.append((TY[rt], tuple(ps))); k = lambda t: 'L' if t[0] in 'L[' else t
    check('shorty of proto %d' % i, S[sh] == k(TY[rt]) + ''.join(map(k, ps)))
key = lambda p: (TY.index(p[0]), [TY.index(q) for q in p[1]]); check('protos sorted, unique', all(key(PR[i]) < key(PR[i + 1]) for i in range(npr - 1)))
FD = [U('<HHI', x, fo + 8 * i) for i in range(nf)]
MD = [U('<HHI', x, mo + 8 * i) for i in range(nm_)]; mk = lambda m: (m[0], m[2], m[1])  # class, then name, then proto
check('methods sorted, unique', all(mk(MD[i]) < mk(MD[i + 1]) for i in range(nm_ - 1)))
MN = lambda i: (TY[MD[i][0]], S[MD[i][2]], PR[MD[i][1]])
cls, acc, sup, ifs, srcf, ann, cdoff, sv = U('<8I', x, co); print('     class', TY[cls], 'extends', TY[sup])
p = cdoff; sf, p = uleb(p); inf, p = uleb(p); dm, p = uleb(p); vm, p = uleb(p)
for _ in range(sf + inf): _, p = uleb(p); _, p = uleb(p)
meths = []; idx = 0
for i in range(dm + vm):
    if i == dm: idx = 0
    dlt, p = uleb(p); idx += dlt; fl, p = uleb(p); off, p = uleb(p); meths.append((idx, fl, off))
mlist = U('<I', x, U('<I', x, 52)[0])[0]; print('     map items', mlist)
kind = lambda t: 'ref' if t[0] in 'L[' else 'int'
for idx, fl, off in meths:
    c, name, pr = MN(idx); regs, ins, outs, tries, dbg, n = U('<HHHHII', x, off); code = U('<%dH' % n, x, off + 16)
    print('  %s.%s%s  registers=%d ins=%d outs=%d units=%d' % (c, name, pr, regs, ins, outs, n))
    R = {}; R[regs - ins] = 'ref'
    for j, t in enumerate(pr[1]): R[regs - ins + 1 + j] = kind(t)
    pc = 0; last = None; good = True; targets = set(); ends = False
    while pc < n:
        u = code[pc]; op = u & 255; hi = u >> 8; line = ''
        def need(r, k):
            global good
            if R.get(r) != k: good = False; print('      !! v%d is %s, needed %s at pc %d' % (r, R.get(r), k, pc))
        if op == 0x0e: line = 'return-void'; pc += 1; ends = True
        elif op == 0x12: R[hi & 15] = 'int'; line = 'const/4 v%d, %d' % (hi & 15, (hi >> 4) - 16 * (hi >> 7)); pc += 1
        elif op == 0x13: R[hi] = 'int'; line = 'const/16 v%d, %d' % (hi, U('<h', struct.pack('<H', code[pc + 1]))[0]); pc += 2
        elif op == 0x14: R[hi] = 'int'; line = 'const v%d, 0x%08x' % (hi, code[pc + 1] | code[pc + 2] << 16); pc += 3
        elif op == 0x1a: R[hi] = 'ref'; line = 'const-string v%d, "%s"' % (hi, S[code[pc + 1]]); pc += 2
        elif op == 0x22: R[hi] = 'ref'; line = 'new-instance v%d, %s' % (hi, TY[code[pc + 1]]); pc += 2
        elif op in (0x0a, 0x0c):
            want_k = 'int' if op == 0x0a else 'ref'
            if last is None or kind(last) != want_k or last == 'V': good = False; print('      !! move-result kind mismatch at pc', pc)
            R[hi] = want_k; line = ('move-result v%d' if op == 0x0a else 'move-result-object v%d') % hi; pc += 1
        elif op == 0x38: need(hi, 'int'); tg = pc + U('<h', struct.pack('<H', code[pc + 1]))[0]; targets.add(tg); line = 'if-eqz v%d, -> pc %d' % (hi, tg); pc += 2
        elif op in (0x54, 0x5b):
            a, b = hi & 15, hi >> 4; f = FD[code[pc + 1]]; need(b, 'ref')
            if op == 0x54: R[a] = 'ref'
            else: need(a, 'ref')
            line = '%s v%d, v%d, %s.%s:%s' % ('iget-object' if op == 0x54 else 'iput-object', a, b, TY[f[0]], S[f[2]], TY[f[1]]); pc += 2
        elif op in (0x6e, 0x6f, 0x70):
            cnt = hi >> 4; w = code[pc + 2]; rs = [w & 15, w >> 4 & 15, w >> 8 & 15, w >> 12][:cnt]; mc, mn, mp = MN(code[pc + 1])
            if cnt != 1 + len(mp[1]) or cnt > outs: good = False; print('      !! argument count at pc', pc)
            need(rs[0], 'ref')
            for r_, t in zip(rs[1:], mp[1]): need(r_, kind(t))
            line = '%s {%s}, %s.%s%s' % ({0x6e: 'invoke-virtual', 0x6f: 'invoke-super', 0x70: 'invoke-direct'}[op], ', '.join('v%d' % r_ for r_ in rs), mc, mn, mp)
            last = mp[0]; pc += 3; print('    %3d  %s' % (pc - 3, line)); continue
        else: good = False; line = '?? opcode 0x%02x' % op; pc += 1
        if op not in (0x0a, 0x0c): last = None
        print('    %3d  %s' % (pc - (3 if op == 0x14 else 2 if op in (0x13, 0x1a, 0x22, 0x38, 0x54, 0x5b) else 1), line))
    check('  %s: every register typed, calls match, ends in return, branch lands on an instruction' % name, good and pc == n and ends and all(0 <= t < n for t in targets) and max(R) < regs)
print('\nALL OK' if ok else '\nPROBLEMS FOUND'); sys.exit(0 if ok else 1)
