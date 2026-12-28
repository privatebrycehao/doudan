"""Walks the moka pot mode in headless Chromium at a phone width (argument, default 390): an old saved state
loading cleanly, the list order, the bean page, the timer at several moments (the clock is fast-forwarded),
taste feedback, and the pot settings. Screenshots go to tools/out/."""
import sys, os, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'dist' / 'index.html').as_uri()      # run tools/make.py first
OUT = ROOT / 'tools' / 'out'; OUT.mkdir(exist_ok=True); os.chdir(OUT)
from playwright.sync_api import sync_playwright as P
W=int(sys.argv[1]) if len(sys.argv)>1 else 390
OLD={'m':'v60','base':{'esp':14.5,'v60':42},'shift':{'hayes|esp':-1},'log':[],'mine':[],'long':{},'dose':{},'shelf':{}}   # what 3.2 saved
def snap(g,n,full=False):
    g.wait_for_timeout(400);g.screenshot(path=f'm_{n}.png',full_page=full)
with P() as p:
    b=p.chromium.launch();cx=b.new_context(viewport={'width':W,'height':800},device_scale_factor=2);g=cx.new_page();er=[]
    g.on('pageerror',lambda e:er.append(str(e)));g.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    g.goto(PAGE);g.evaluate("s=>localStorage.setItem('doudan',s)",json.dumps(OLD));g.reload();g.wait_for_timeout(300)
    print('old state: mode',g.get_attribute('#home [data-m=v60]','aria-pressed'),'| seg',g.inner_text('#home .seg').replace('\n',' '),'| seg width',g.evaluate("document.querySelector('#home .seg').getBoundingClientRect().width"))
    g.click('#home [data-m=moka]');g.wait_for_timeout(200);snap(g,'home');snap(g,'homefull',True)
    print('sub',g.inner_text('.top p'));print('cards',[' '.join(x.split('\n')[:1]+x.split('\n')[-3:]) for x in g.locator('.card').all_inner_texts()])
    print('rows',[x.split('\n')[0]+' '+x.split('\n')[-1] for x in g.locator('.row').all_inner_texts()])
    st=json.loads(g.evaluate("localStorage.getItem('doudan')"));print('saved',st['m'],st['base'],st.get('pot'),st['shift'])
    g.click('[data-id=hayes]');snap(g,'bean');snap(g,'beanfull',True)
    print('bean',g.inner_text('.io').replace('\n',' '),'|',' | '.join(t.replace('\n',' ') for t in g.locator('.read div').all_inner_texts()),'|',g.inner_text('.meta').replace('\n',' '))
    print('tip',g.inner_text('.tip p'));print('src',g.inner_text('.tip small'));print('grind note',g.inner_text('#grind>small'))
    print('zone',g.evaluate("(()=>{const z=document.querySelector('.dial u.z');return z.style.left+' '+z.style.width})()"),'| pours',g.locator('.pours').count(),'| steps',g.locator('.steps li').count())
    g.click('[data-d="1"]');print('dose+1',g.inner_text('.io').replace('\n',' '),'|',g.locator('.read div').nth(2).inner_text().replace('\n',' '));g.click('[data-d="-1"]')
    g.click('[data-n="1"]');g.wait_for_timeout(700);print('nudge',g.inner_text('.dial .v'));g.click('[data-n="-1"]');g.wait_for_timeout(300)
    # the timer, with the page clock under control
    g.clock.install();g.click('#cta');snap(g,'ready');print('ready',g.inner_text('#bl'),g.inner_text('#bn'),'|',g.inner_text('#bh'),'| btn',g.inner_text('#bgo'),'/',g.inner_text('.bs'),'| ticks',g.inner_text('#sc').replace('\n',' '),'|',g.locator('.bb .bl').inner_text())
    g.click('#bgo')
    for sec,name in((20,'run20'),(100,'run120'),(120,'run240'),(140,'run380')):
        g.clock.fast_forward(sec*1000);g.wait_for_timeout(100);print('t+',g.inner_text('#bn'),g.inner_text('#bl'),'|',g.inner_text('#bh'),'| btn',g.inner_text('#bgo'),'/',g.inner_text('.bs'));snap(g,name)
    g.click('.x');g.wait_for_timeout(200);print('cta while running',g.inner_text('#cta'));g.click('#cta')
    g.click('#bgo');snap(g,'done');print('done',g.inner_text('.bm').replace('\n',' '))
    g.click('#brew [data-t=bitter]');snap(g,'rated');print('slow+bitter',g.inner_text('.bh'))
    g.click('#bgo');g.wait_for_timeout(300);print('back',g.is_visible('#bean'),g.inner_text('.dial .v'),'| log',g.inner_text('.log').replace('\n',' '),'|',g.inner_text('#grind>small'))
    # fast and bitter: the grind stays
    g.click('#cta');g.click('#bgo');g.clock.fast_forward(40000);g.wait_for_timeout(100);g.click('#bgo');print('done2',g.inner_text('.bm').replace('\n',' '));g.click('#brew [data-t=bitter]');print('fast+bitter',g.inner_text('.bh'));g.click('#bgo');g.wait_for_timeout(200)
    # in the window and sour: finer by two
    g.click('#cta');g.click('#bgo');g.clock.fast_forward(150000);g.wait_for_timeout(100);g.click('#bgo');print('done3',g.inner_text('.bm').replace('\n',' '));g.click('#brew [data-t=sour]');print('ok+sour',g.inner_text('.bh'));g.click('#bgo');g.wait_for_timeout(200)
    g.click('#cta');g.click('#bgo');g.clock.fast_forward(260000);g.wait_for_timeout(100);g.click('#bgo');g.click('#brew [data-t=sour]');print('slow+sour',g.inner_text('.bh'));g.click('#bgo');g.wait_for_timeout(200)
    g.click('[data-t=ok]');print('ok',g.inner_text('#msg'));g.click('[data-n="1"]');g.click('[data-t=reset]');print('reset',g.inner_text('#msg'),g.inner_text('.dial .v'))
    # the other modes still read their own keys
    g.click('#bean [data-m=esp]');print('esp',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.dial .v'),'| zone',g.evaluate("(()=>{const z=document.querySelector('.dial u.z');return z.style.left+' '+z.style.width})()"))
    g.click('#bean [data-m=v60]');print('v60',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.dial .v'),'| zone',g.locator('.dial u.z').count(),'| pours',g.locator('.pours').count())
    g.click('#bean [data-m=moka]');g.go_back();g.wait_for_timeout(200)
    # darkest and lightest
    for i in('kissa','wso','giant'):
        g.click(f'[data-id="{i}"]');g.wait_for_timeout(100);print(i,g.inner_text('.io').replace('\n',' '),'|',' | '.join(t.replace('\n',' ') for t in g.locator('.read div').all_inner_texts()),'|',g.inner_text('.meta').replace('\n',' '),'|',g.locator('.steps li').nth(1).inner_text());snap(g,i,True);g.go_back();g.wait_for_timeout(100)
    # pot settings
    g.click('#goset');snap(g,'set',True);print('set',g.inner_text('#s-esp'),g.inner_text('#s-v60'),g.inner_text('#s-moka'),g.inner_text('#s-pd'),g.inner_text('#s-pw'))
    g.click('[data-p=dose][data-s="1"]');g.click('[data-p=water][data-s="5"]');g.click('[data-p=water][data-s="5"]');g.click('[data-b=moka][data-s="-1"]');print('changed',g.inner_text('#s-moka'),g.inner_text('#s-pd'),g.inner_text('#s-pw'))
    g.go_back();g.wait_for_timeout(200);g.click('[data-id=hayes]');print('hayes after',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.dial .v'),'|',g.locator('.read div').nth(2).inner_text().replace('\n',' '));g.go_back()
    g.click('[data-id=wblend]');print('wblend after',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.dial .v'));g.go_back()
    g.reload();g.wait_for_timeout(300);st=json.loads(g.evaluate("localStorage.getItem('doudan')"));print('after reload',st['m'],st['base'],st['pot'],'| mode kept',g.get_attribute('#home [data-m=moka]','aria-pressed'))
    # a custom bean gets a moka recipe too
    g.click('#goadd');g.fill('#a-name','Kenya Nyeri');g.click('#a-roast [data-v=dark]');g.click('#a-kind [data-v=esp]');g.click('#fadd .go');g.wait_for_timeout(200)
    print('custom',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.meta').replace('\n',' '),'|',g.inner_text('.tip p'));g.click('#del');g.wait_for_timeout(200)
    # bad saved pot values fall back
    g.evaluate("()=>{const s=JSON.parse(localStorage.getItem('doudan'));s.pot={dose:'x'};s.base.moka=null;s.m='nope';localStorage.setItem('doudan',JSON.stringify(s))}");g.reload();g.wait_for_timeout(300)
    g.click('#home [data-m=moka]');g.click('[data-id=hayes]');print('fallback',g.inner_text('.io').replace('\n',' '),'|',g.inner_text('.dial .v'))
    print('overflow',g.evaluate('document.documentElement.scrollWidth'),W,'errors',er)
