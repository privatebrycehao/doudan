"""Builds a small WebView APK from dist/index.html with no Android SDK: dex, binary manifest,
resource table, zip alignment and APK Signature Scheme v2 are written directly."""
import struct, hashlib, zlib, subprocess, os, sys, pathlib
from icon import icon
P = struct.pack
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = str(ROOT / 'dist' / 'index.html')          # written by tools/make.py
KEYDIR = os.environ.get('DOUDAN_KEYDIR', str(ROOT / 'signing'))   # holds key.pem and cert.pem; never committed
OUT = str(ROOT / 'docs' / 'doudan.apk')
VERSION = (6, '3.3')
BAR = 0xFFF5F5F0  # status and navigation bar colour: the page's off-white

# ---------- string pool / arsc / axml ----------
def pool(strs):
    off, data = [], b''
    for s in strs:
        off.append(len(data)); u = s.encode('utf-16le'); data += P('<H', len(u) // 2) + u + b'\0\0'
    data += b'\0' * (-len(data) % 4)
    start = 28 + 4 * len(strs)
    return P('<HHIIIIII', 1, 28, start + len(data), len(strs), 0, 0, start, 0) + P('<%dI' % len(strs), *off) + data

def arsc(pkg):
    types, keys = pool(['mipmap']), pool(['icon'])
    cfg = P('<IIIBBH', 64, 0, 0, 0, 0, 640) + b'\0' * 48
    spec = P('<HHIBBHII', 0x202, 16, 20, 1, 0, 0, 1, 0)
    ent = P('<HHI', 8, 0, 0) + P('<HBBI', 8, 0, 3, 0)
    hs = 20 + 64
    typ = P('<HHIBBHII', 0x201, hs, hs + 4 + len(ent), 1, 0, 0, 1, hs + 4) + cfg + P('<I', 0) + ent
    name = pkg.encode('utf-16le').ljust(256, b'\0')
    body = types + keys + spec + typ
    pk = P('<HHII', 0x200, 288, 288 + len(body), 0x7f) + name + P('<IIIII', 288, 1, 288 + len(types), 1, 0) + body
    g = pool(['res/icon.png'])
    return P('<HHII', 2, 12, 12 + len(g) + len(pk), 1) + g + pk

NS = 'http://schemas.android.com/apk/res/android'
AT = dict(label=0x01010001, icon=0x01010002, name=0x01010003, exported=0x01010010, configChanges=0x0101001f,
          minSdkVersion=0x0101020c, versionCode=0x0101021b, versionName=0x0101021c, windowSoftInputMode=0x0101022b,
          targetSdkVersion=0x01010270, allowBackup=0x01010280)
def axml(tree):
    names = sorted(AT, key=AT.get); strs = list(names)
    def S(s):
        if s not in strs[len(names):]: strs.append(s)
        return strs.index(s, len(names))
    pre, uri = S('android'), S(NS); out = b''
    def node(n):
        nonlocal out
        tag, at, kids = n; rows = []
        for k, v in at.items():
            ns, nm = (uri, names.index(k)) if k in AT else (-1, S(k))
            if isinstance(v, str): raw, t, d = S(v), 3, S(v)
            elif isinstance(v, bool): raw, t, d = -1, 0x12, 0xffffffff if v else 0
            elif isinstance(v, tuple): raw, t, d = -1, v[0], v[1]
            else: raw, t, d = -1, 0x10, v
            rows.append((AT.get(k, 1 << 40), P('<iiiHBBI', ns, nm, raw, 8, 0, t, d)))
        rows = [r[1] for r in sorted(rows, key=lambda r: r[0])]
        tg = S(tag)
        out += P('<HHIIiiiHHHHHH', 0x102, 16, 36 + 20 * len(rows), 1, -1, -1, tg, 20, 20, len(rows), 0, 0, 0) + b''.join(rows)
        for c in kids: node(c)
        out += P('<HHIIiii', 0x103, 16, 24, 1, -1, -1, tg)
    node(tree)
    rm = P('<HHI', 0x180, 8, 8 + 4 * len(names)) + P('<%dI' % len(names), *[AT[n] for n in names])
    ns = lambda t: P('<HHIIiii', t, 16, 24, 1, -1, pre, uri)
    body = pool(strs) + rm + ns(0x100) + out + ns(0x101)
    return P('<HHI', 3, 8, 8 + len(body)) + body

PKG = 'app.doudan.brew'
def manifest():
    return axml(('manifest', dict(versionCode=VERSION[0], versionName=VERSION[1], package=PKG), [
        ('uses-sdk', dict(minSdkVersion=24, targetSdkVersion=34), []),
        ('application', dict(label='豆单冲煮', icon=(1, 0x7f010000), allowBackup=True), [
            ('activity', dict(name=PKG + '.Main', exported=True, configChanges=(0x11, 0x1fb0), windowSoftInputMode=(0x11, 0x10)), [
                ('intent-filter', {}, [('action', dict(name='android.intent.action.MAIN'), []),
                                       ('category', dict(name='android.intent.category.LAUNCHER'), [])])])])]))

# ---------- dex ----------
def uleb(n):
    o = b''
    while True:
        b = n & 127; n >>= 7
        if n: o += bytes([b | 128])
        else: return o + bytes([b])

def dex():
    A, W, X, V = 'Landroid/app/Activity;', 'Landroid/webkit/WebView;', 'Landroid/webkit/WebSettings;', 'Landroid/view/View;'
    C, BU, ST, ME = 'Landroid/content/Context;', 'Landroid/os/Bundle;', 'Ljava/lang/String;', 'L' + PKG.replace('.', '/') + '/Main;'
    WIN = 'Landroid/view/Window;'
    URL = 'file:///android_asset/index.html'
    M = dict(ainit=(A, '<init>', 'V', ()), aback=(A, 'onBackPressed', 'V', ()), acreate=(A, 'onCreate', 'V', (BU,)),
             feat=(ME, 'requestWindowFeature', 'Z', ('I',)), setcv=(ME, 'setContentView', 'V', (V,)),
             winit=(W, '<init>', 'V', (C,)), gets=(W, 'getSettings', X, ()), js=(X, 'setJavaScriptEnabled', 'V', ('Z',)),
             dom=(X, 'setDomStorageEnabled', 'V', ('Z',)), load=(W, 'loadUrl', 'V', (ST,)), keep=(W, 'setKeepScreenOn', 'V', ('Z',)),
             can=(W, 'canGoBack', 'Z', ()), back=(W, 'goBack', 'V', ()),
             zoom=(X, 'setTextZoom', 'V', ('I',)), sysui=(W, 'setSystemUiVisibility', 'V', ('I',)),
             getw=(ME, 'getWindow', WIN, ()), sbar=(WIN, 'setStatusBarColor', 'V', ('I',)), nbar=(WIN, 'setNavigationBarColor', 'V', ('I',)),
             init=(ME, '<init>', 'V', ()), create=(ME, 'onCreate', 'V', (BU,)), mback=(ME, 'onBackPressed', 'V', ()))
    F = (ME, W, 'w')
    sh = lambda t: 'L' if t[0] in 'L[' else t
    shorty = lambda m: sh(m[2]) + ''.join(map(sh, m[3]))
    types = {t for m in M.values() for t in (m[0], m[2], *m[3])} | {W, ME}
    strs = sorted(types | {m[1] for m in M.values()} | {shorty(m) for m in M.values()} | {'w', URL})
    si = strs.index; types = sorted(types, key=si); ti = types.index
    protos = sorted({(m[2], m[3]) for m in M.values()}, key=lambda p: (ti(p[0]), [ti(x) for x in p[1]]))
    pi = lambda m: protos.index((m[2], m[3]))
    ms = sorted(M.values(), key=lambda m: (ti(m[0]), si(m[1]), pi(m))); mi = lambda k: ms.index(M[k])
    VIRT, SUP, DIR = 0x6e, 0x6f, 0x70
    def inv(op, k, *r):  # 35c
        g = list(r) + [0] * (5 - len(r))
        return P('<BBHH', op, len(r) << 4 | g[4], mi(k), g[0] | g[1] << 4 | g[2] << 8 | g[3] << 12)
    c16 = lambda r, v: P('<BBh', 0x13, r, v)   # const/16
    c32 = lambda r, v: P('<BBI', 0x14, r, v)   # const
    RET = P('<H', 0x0e); fld = 0
    this, bun = 4, 5
    # v0 = 1 (true), v1 = WebView, v2 = WebSettings then Window, v3 = scratch
    create = (P('<BB', 0x12, 0 | 1 << 4) + inv(VIRT, 'feat', this, 0) + inv(SUP, 'acreate', this, bun)
              + P('<BBH', 0x22, 1, ti(W)) + inv(DIR, 'winit', 1, this) + inv(VIRT, 'gets', 1) + P('<BB', 0x0c, 2)
              + inv(VIRT, 'js', 2, 0) + inv(VIRT, 'dom', 2, 0) + c16(3, 100) + inv(VIRT, 'zoom', 2, 3)
              + inv(VIRT, 'keep', 1, 0) + c16(3, 0x2010) + inv(VIRT, 'sysui', 1, 3)   # light status + navigation bar icons
              + inv(VIRT, 'getw', this) + P('<BB', 0x0c, 2) + c32(3, BAR) + inv(VIRT, 'sbar', 2, 3) + inv(VIRT, 'nbar', 2, 3)
              + P('<BBH', 0x1a, 3, si(URL)) + inv(VIRT, 'load', 1, 3)
              + P('<BBH', 0x5b, 1 | this << 4, fld) + inv(VIRT, 'setcv', this, 1) + RET)
    # registers: v0 webview, v1 bool, v2 this
    back = (P('<BBH', 0x54, 0 | 2 << 4, fld) + inv(VIRT, 'can', 0) + P('<BB', 0x0a, 1) + P('<BBh', 0x38, 1, 6)
            + inv(VIRT, 'back', 0) + RET + inv(SUP, 'aback', 2) + RET)
    ctor = inv(DIR, 'ainit', 0) + RET
    code = lambda regs, ins, outs, b: P('<HHHHII', regs, ins, outs, 0, 0, len(b) // 2) + b
    codes = [code(1, 1, 1, ctor), code(3, 1, 1, back), code(6, 2, 2, create)]
    n = [len(strs), len(types), len(protos), 1, len(ms), 1]
    o = [0x70]
    for c, z in zip(n, (4, 4, 12, 8, 8, 32)): o.append(o[-1] + c * z)
    base = o[6]; data = b''; mp = []
    def al():
        nonlocal data; data += b'\0' * (-(base + len(data)) % 4)
    tl = {}
    for p in protos:
        if p[1] and p[1] not in tl:
            al(); tl[p[1]] = base + len(data); data += P('<I', len(p[1])) + b''.join(P('<H', ti(x)) for x in p[1])
    mp.append((0x1001, len(tl), min(tl.values())))
    co = []
    for c in codes: al(); co.append(base + len(data)); data += c
    mp.append((0x2001, 3, co[0]))
    so = []
    for s in strs: so.append(base + len(data)); data += uleb(len(s)) + s.encode() + b'\0'
    mp.append((0x2002, len(strs), so[0]))
    cd = base + len(data); a, b = sorted([(mi('mback'), co[1]), (mi('create'), co[2])])
    data += (uleb(0) + uleb(1) + uleb(1) + uleb(2) + uleb(0) + uleb(2)
             + uleb(mi('init')) + uleb(0x10001) + uleb(co[0]) + uleb(a[0]) + uleb(1) + uleb(a[1]) + uleb(b[0] - a[0]) + uleb(1) + uleb(b[1]))
    mp.append((0x2000, 1, cd)); al(); mo = base + len(data)
    full = [(0, 1, 0)] + [(i + 1, n[i], o[i]) for i in range(6)] + mp + [(0x1000, 1, mo)]
    data += P('<I', len(full)) + b''.join(P('<HHII', t, 0, c, f) for t, c, f in full)
    ids = b''.join(P('<I', x) for x in so) + b''.join(P('<I', si(t)) for t in types)
    ids += b''.join(P('<III', si(sh(p[0]) + ''.join(map(sh, p[1]))), ti(p[0]), tl.get(p[1], 0)) for p in protos)
    ids += P('<HHI', ti(F[0]), ti(F[1]), si(F[2])) + b''.join(P('<HHI', ti(m[0]), pi(m), si(m[1])) for m in ms)
    ids += P('<IIIIIIII', ti(ME), 1, ti(A), 0, 0xffffffff, 0, cd, 0)
    size = base + len(data)
    rest = P('<IIIIII', size, 0x70, 0x12345678, 0, 0, mo) + b''.join(P('<II', n[i], o[i]) for i in range(6)) + P('<II', len(data), base) + ids + data
    sig = hashlib.sha1(rest).digest()
    return b'dex\n035\0' + P('<I', zlib.adler32(sig + rest)) + sig + rest

# ---------- zip + v2 signature ----------
def build():
    files = [('AndroidManifest.xml', manifest(), 1), ('resources.arsc', arsc(PKG), 0), ('classes.dex', dex(), 0),
             ('res/icon.png', icon(), 0), ('assets/index.html', open(SRC, 'rb').read(), 1)]
    body = cd = b''
    for name, raw, z in files:
        c = zlib.compressobj(9, 8, -15); d = c.compress(raw) + c.flush() if z else raw
        nm = name.encode(); pad = 0 if z else -(len(body) + 30 + len(nm)) % 4
        h = P('<HHHHHIII', 20, 0, 8 if z else 0, 0, 0x5b99, zlib.crc32(raw), len(d), len(raw))
        cd += b'PK\1\2' + P('<H', 20) + h + P('<HHHHHII', len(nm), 0, 0, 0, 0, 0, len(body)) + nm
        body += b'PK\3\4' + h + P('<HH', len(nm), pad) + nm + b'\0' * pad + d
    eocd = b'PK\5\6' + P('<HHHHIIH', 0, 0, len(files), len(files), len(cd), len(body), 0)
    os.chdir(KEYDIR)
    assert os.path.exists('key.pem') and os.path.exists('cert.pem'), 'signing key missing: an update must use the first build\'s key'
    der = subprocess.run('openssl x509 -in cert.pem -outform DER', shell=True, check=True, capture_output=True).stdout
    pub = subprocess.run('openssl x509 -in cert.pem -pubkey -noout | openssl pkey -pubin -outform DER', shell=True, check=True, capture_output=True).stdout
    L = lambda b: P('<I', len(b)) + b
    chunks = [s[i:i + 1048576] for s in (body, cd, eocd) for i in range(0, len(s), 1048576)]
    dg = hashlib.sha256(b'\x5a' + P('<I', len(chunks)) + b''.join(hashlib.sha256(b'\xa5' + P('<I', len(c)) + c).digest() for c in chunks)).digest()
    signed = L(L(P('<I', 0x103) + L(dg))) + L(L(der)) + L(b'')
    sg = subprocess.run('openssl dgst -sha256 -sign key.pem', shell=True, input=signed, check=True, capture_output=True).stdout
    v2 = L(L(L(signed) + L(L(P('<I', 0x103) + L(sg))) + L(pub)))
    pair = P('<QI', len(v2) + 4, 0x7109871a) + v2
    n = len(pair) + 24
    blk = P('<Q', n) + pair + P('<Q', n) + b'APK Sig Block 42'
    open(OUT, 'wb').write(body + blk + cd + eocd[:16] + P('<I', len(body) + len(blk)) + eocd[20:])

if __name__ == '__main__':
    build(); print(OUT, os.path.getsize(OUT), 'bytes')
