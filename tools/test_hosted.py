"""Serves docs/ the way GitHub Pages does (under a /doudan/ sub-path) and checks the hosted copy:
it loads without errors, the manifest and icons resolve, and it still opens with the network off."""
import sys, os, pathlib, tempfile, threading, functools, http.server, json
from playwright.sync_api import sync_playwright as P
ROOT = pathlib.Path(__file__).resolve().parent.parent
site = pathlib.Path(tempfile.mkdtemp()); os.symlink(ROOT / 'docs', site / 'doudan')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(site)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://localhost:{srv.server_address[1]}/doudan/'
W = int(sys.argv[1]) if len(sys.argv) > 1 else 390
with P() as p:
    b = p.chromium.launch(); cx = b.new_context(viewport={'width': W, 'height': 800}, service_workers='allow'); g = cx.new_page(); er = []; bad = []
    g.on('pageerror', lambda e: er.append(str(e))); g.on('console', lambda m: er.append(m.text) if m.type == 'error' else None)
    g.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    g.goto(URL); g.wait_for_timeout(400)
    print('loaded', g.title(), '| cards', g.locator('.card').count(), '| rows', g.locator('.row').count())
    print('head', g.evaluate("[...document.querySelectorAll('link[rel=manifest],link[rel=icon],link[rel=apple-touch-icon],meta[name=theme-color]')].map(e=>e.rel||e.name).join(',')"))
    m = g.evaluate("fetch('manifest.webmanifest').then(r=>r.json())"); print('manifest', m['name'], m['display'], m['start_url'], [i['src'] for i in m['icons']])
    print('icons', g.evaluate("Promise.all(['icon-192.png','icon-512.png','icon-maskable-512.png','doudan.apk'].map(u=>fetch(u).then(r=>u+' '+r.status)))"))
    print('sw active', g.evaluate("navigator.serviceWorker.ready.then(r=>!!r.active)"), '| cache', g.evaluate("caches.keys().then(k=>Promise.all(k.map(n=>caches.open(n).then(c=>c.keys()).then(x=>n+':'+x.map(q=>new URL(q.url).pathname).join(' ')))))"))
    cdp = cx.new_cdp_session(g); mf = cdp.send('Page.getAppManifest'); print('manifest errors', mf.get('errors'), '| installability', cdp.send('Page.getInstallabilityErrors').get('installabilityErrors'))
    g.click('[data-id=hayes]'); g.click('#about'); g.wait_for_timeout(100); print('bean', g.inner_text('.io').replace('\n', ' '), '| intro open', g.get_attribute('#about', 'aria-expanded')); g.go_back()
    cx.set_offline(True); g.reload(); g.wait_for_timeout(500)
    print('OFFLINE reload: cards', g.locator('.card').count(), '| title', g.title()); g.click('[data-id=wblend]'); print('offline bean', g.inner_text('.io').replace('\n', ' '))
    cx.set_offline(False)
    print('overflow', g.evaluate('document.documentElement.scrollWidth'), W, '| errors', er, '| failed requests', bad)
    b.close()
srv.shutdown()
