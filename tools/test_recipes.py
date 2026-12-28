"""Prints every bean's recipe in all three modes, so the numbers can be read against the official pages,
and checks the introduction block and the three-pour Tokyo Kissa brew."""
import sys, os, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'dist' / 'index.html').as_uri()      # run tools/make.py first
OUT = ROOT / 'tools' / 'out'; OUT.mkdir(exist_ok=True); os.chdir(OUT)   # screenshots land here
from playwright.sync_api import sync_playwright as P
W=int(sys.argv[1]) if len(sys.argv)>1 else 390
with P() as p:
    b=p.chromium.launch();g=b.new_context(viewport={'width':W,'height':800},device_scale_factor=2).new_page();er=[]
    g.on('pageerror',lambda e:er.append(str(e)));g.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    g.goto(PAGE);g.wait_for_timeout(300)
    print('home esp first cards',[x.split('\n')[0] for x in g.locator('.card').all_inner_texts()])
    ids=['hayes','wblend','elsal','relam','wesp','17ft','dandy','opa','wso','yemen','three','bella','giant','kissa','decaf','guat','play','beta','viet']
    for m in ('esp','v60','moka'):
        g.click(f'#home [data-m={m}]')
        for i in ids:
            g.click(f'[data-id="{i}"]');g.wait_for_timeout(60)
            io=g.inner_text('.io').replace('\n',' ');rd=' | '.join(t.replace('\n',' ') for t in g.locator('.read div').all_inner_texts());src=g.inner_text('.tip small')
            ab=g.locator('#about').count();fit=g.inner_text('.meta').replace('\n',' ')
            print(m,i.ljust(6),io,'|',rd,'|',fit,'| about',ab,'|',src[:40])
            if m=='v60' and i in('kissa','hayes'):print('   pours',g.inner_text('.pours').replace('\n',' '),'| step4',g.locator('.steps li').nth(3).inner_text()[:26])
            if m=='moka' and i in('hayes','kissa','wso'):print('   steps 2/5/8',' / '.join(g.locator('.steps li').nth(n).inner_text() for n in (1,4,7)))
            g.go_back();g.wait_for_timeout(40)
    g.click('#home [data-m=esp]');g.click('[data-id=hayes]');h0=g.evaluate("document.querySelector('.about .ab').getBoundingClientRect().height")
    g.screenshot(path='s_about0.png');g.click('#about');g.wait_for_timeout(100);h1=g.evaluate("document.querySelector('.about .ab').getBoundingClientRect().height")
    print('about clamp',round(h0),'->',round(h1),'| expanded',g.get_attribute('#about','aria-expanded'),'|',g.inner_text('#about small'),'|',g.inner_text('#about i'))
    g.screenshot(path='s_about1.png');g.click('#about');print('collapsed',g.get_attribute('#about','aria-expanded'));g.go_back()
    g.click('[data-id=relam]');g.click('#about');g.screenshot(path='s_about2.png');print('relam src',g.inner_text('#about small')[:40]);g.go_back()
    g.click('#home [data-m=v60]');g.click('[data-id=kissa]');g.click('#cta');g.wait_for_timeout(200);print('kissa brew',g.inner_text('#bl'),g.inner_text('#bn'),'| ticks',g.inner_text('#sc').replace('\n',' '));g.screenshot(path='s_kissa.png')
    print('overflow',g.evaluate('document.documentElement.scrollWidth'),W,'errors',er)
