"""Builds the page from src/index.src.html.

dist/index.html   one self-contained file with the fonts inlined. This is what goes into the APK.
docs/             the folder GitHub Pages serves: the same page plus the few files that let a phone
                  install it to the home screen and open it without a network.
"""
import base64, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from icon import icon

b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
page = (ROOT / 'src' / 'index.src.html').read_text(encoding='utf-8')
fonts = {'@@SANS@@': ROOT / 'fonts' / 'hanken-grotesk-latin-wght-normal.woff2',
         '@@MONO@@': ROOT / 'fonts' / 'courier-prime-latin-400-normal.woff2'}
for mark, path in fonts.items():
    assert page.count(mark) == 1, mark
    page = page.replace(mark, b64(path))

(ROOT / 'dist').mkdir(exist_ok=True)
(ROOT / 'dist' / 'index.html').write_bytes(page.encode('utf-8'))

# ---- the hosted copy: same page, plus manifest, icons and an offline fallback ----
HEAD = '''<meta name="description" content="豆单：Blue Bottle 咖啡豆在 Breville 870 加 Niche、V60 和摩卡壶上的冲煮参数。个人工具，与 Blue Bottle 无关。">
<meta name="robots" content="noindex">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<link rel="apple-touch-icon" href="icon-192.png">
<meta name="theme-color" content="#f5f5f0" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#18191b" media="(prefers-color-scheme: dark)">
'''
VIEWPORT = '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
REGISTER = '''<script>
// keeps the last loaded copy so the app still opens without a network
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) navigator.serviceWorker.register('sw.js').catch(() => {});
</script>
'''
assert page.count(VIEWPORT) == 1 and page.count('</body>') == 1
hosted = page.replace(VIEWPORT, VIEWPORT + HEAD).replace('</body>', REGISTER + '</body>')

docs = ROOT / 'docs'
docs.mkdir(exist_ok=True)
(docs / 'index.html').write_bytes(hosted.encode('utf-8'))
(docs / '.nojekyll').write_bytes(b'')
(docs / 'icon-192.png').write_bytes(icon(192))
(docs / 'icon-512.png').write_bytes(icon(512))
(docs / 'icon-maskable-512.png').write_bytes(icon(512, full=True))
(docs / 'manifest.webmanifest').write_text(json.dumps({
    'name': '豆单', 'short_name': '豆单',
    'description': 'Blue Bottle 咖啡豆的冲煮参数：Breville 870 配 Niche、V60 手冲、摩卡壶。个人工具，与 Blue Bottle 无关。',
    'lang': 'zh-CN', 'start_url': './', 'scope': './', 'display': 'standalone',
    'background_color': '#f5f5f0', 'theme_color': '#f5f5f0',
    'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
              {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
              {'src': 'icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}],
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(docs / 'sw.js').write_text('''// Network first: an online phone always gets the current page. The copy kept here is only
// used when the network fails, so the app still opens in a kitchen with no signal.
const CACHE = 'doudan-1';
self.addEventListener('install', e => {
  self.skipWaiting();
  // take a first copy straight away, so the very first visit is enough to open offline later
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'manifest.webmanifest', 'icon-192.png'])).catch(() => {}));
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then(hit => hit || caches.match('./')))
  );
});
''', encoding='utf-8')
print('dist/index.html', len(page.encode('utf-8')), 'bytes | docs/index.html', len(hosted.encode('utf-8')), 'bytes')
