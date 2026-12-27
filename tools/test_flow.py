"""Walks the whole app in headless Chromium at a phone width (argument, default 390) and prints what it sees.
Screenshots and contact sheets go to tools/out/."""
import sys, os, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'dist' / 'index.html').as_uri()      # run tools/make.py first
OUT = ROOT / 'tools' / 'out'; OUT.mkdir(exist_ok=True); os.chdir(OUT)   # screenshots land here
from playwright.sync_api import sync_playwright as P
from PIL import Image
W=int(sys.argv[1]) if len(sys.argv)>1 else 390
PHOTO=os.path.join(tempfile.mkdtemp(),'photo.jpg');Image.new('RGB',(900,1200),'#8fa5d0').save(PHOTO)   # stands in for a photo picked by the user
def snap(g,n,full=False):
    g.wait_for_timeout(700);g.screenshot(path=f's_{n}.png',full_page=full)
with P() as p:
    b=p.chromium.launch();cx=b.new_context(viewport={'width':W,'height':800},device_scale_factor=2);g=cx.new_page();er=[]
    g.on('pageerror',lambda e:er.append(str(e)));g.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    g.goto(PAGE);snap(g,'home');snap(g,'homefull',True)
    g.click('[data-id=hayes]');snap(g,'bean');snap(g,'beanfull',True)
    g.click('[data-d="1"]');g.click('[data-long="1"]');print('long',g.inner_text('.io').replace('\n',' '));g.click('[data-long=""]');g.click('[data-d="-1"]')
    g.click('[data-n="1"]');g.wait_for_timeout(700);print('nudge',g.inner_text('.dial .v'));g.click('[data-n="-1"]')
    g.click('#cta');snap(g,'ready')
    g.click('#bgo');g.wait_for_timeout(9300);snap(g,'run');print('run',g.inner_text('#bl'),g.inner_text('#bn'),'|',g.inner_text('#bh'))
    g.click('#bgo');snap(g,'done')
    g.click('#brew [data-t=sour]');snap(g,'rated');print('msg',g.inner_text('.bh'))
    g.click('#bgo');g.wait_for_timeout(900);print('back',g.is_visible('#bean'),g.inner_text('.dial .v'),g.evaluate('scrollY'));snap(g,'after')
    g.click('#bean [data-m=v60]');g.evaluate('scrollTo(0,0)');snap(g,'v60')
    g.click('#cta');g.click('#bgo');g.wait_for_timeout(13200);snap(g,'v60run');print('v60',g.inner_text('#bl'),g.inner_text('#bn'),'|',g.inner_text('#bh'))
    g.click('.x');g.wait_for_timeout(500);print('cta',g.inner_text('#cta'));g.click('#cta');g.click('#bgo');g.wait_for_timeout(300);g.click('#bgo');print('restart',g.inner_text('#bgo'))
    g.go_back();g.go_back();g.wait_for_timeout(300);print('home',g.is_visible('#home'),g.locator('.card').count(),g.locator('.row').count())
    g.evaluate('scrollTo(0,620)');snap(g,'list')
    g.click('[data-id=wso]');snap(g,'wso');g.click('#cta');snap(g,'wsoready');g.go_back();g.wait_for_timeout(200)
    g.set_input_files('#pick',PHOTO);g.wait_for_timeout(1000);print('photo added',g.locator('.head img').count());g.click('#rmpic');g.click('#shelf');g.go_back();g.wait_for_timeout(200);print('shelf',g.locator('.card').count())
    g.click('[data-id=hayes]');print('art',g.locator('.head svg').count(),g.locator('.head img').count(),g.locator('#rmpic').count(),g.inner_text('#addpic'))
    g.set_input_files('#pick',PHOTO);g.wait_for_timeout(1000);print('own',g.locator('.head img').count(),g.locator('.head svg').count(),g.inner_text('#addpic'),'|',g.inner_text('#rmpic'))
    g.go_back();g.wait_for_timeout(200);print('home img',g.locator('.card img').count(),'svg',g.locator('.card svg.ph').count(),g.locator('.row svg.sw').count())
    g.reload();g.wait_for_timeout(400);print('after reload img',g.locator('.card img').count())
    g.click('[data-id=hayes]');g.click('#rmpic');print('rm',g.locator('.head img').count(),g.locator('.head svg').count());g.go_back()
    g.click('#goadd');g.fill('#a-notes','Blueberry, <b>odd, Honey');snap(g,'add');g.click('#fadd .go');print('err',g.inner_text('#a-err'));g.fill('#a-name','Kenya <i>Nyeri');g.click('#a-roast [data-v=light]');g.click('#fadd .go');g.wait_for_timeout(200);print('new',g.inner_text('.head h1'),'|',g.inner_text('.head .tn').replace('\n',' / '));snap(g,'custom')
    g.click('#del');g.wait_for_timeout(300);print('deleted',g.is_visible('#home'),g.locator('.card').count())
    g.click('#goset');g.click('[data-b=esp][data-s="0.5"]');snap(g,'set');print('base',g.inner_text('#s-esp'));g.click('[data-b=esp][data-s="-0.5"]');g.go_back()
    print('overflow',g.evaluate('document.documentElement.scrollWidth'),W,'errors',er)
    c2=b.new_context(viewport={'width':W,'height':800},device_scale_factor=2,color_scheme='dark');d=c2.new_page();d.goto(PAGE);d.wait_for_timeout(500);d.screenshot(path='s_dark.png');d.click('[data-id=wblend]');d.wait_for_timeout(500);d.screenshot(path='s_dark2.png')
def sheet(names,out,h=800):
    ims=[Image.open(f's_{n}.png').convert('RGB') for n in names];ims=[i.crop((0,0,i.width,min(i.height,h*2))) for i in ims]
    H=max(i.height for i in ims);c=Image.new('RGB',(sum(i.width for i in ims)+24*(len(ims)-1),H),'#777');x=0
    for i in ims:c.paste(i,(x,0));x+=i.width+24
    c=c.resize((c.width//2,c.height//2),Image.LANCZOS);c.save(out);print(out,c.size)
sheet(['home','list','bean','after'],'A.png');sheet(['ready','run','done','rated','v60run'],'B.png');sheet(['homefull','beanfull'],'C.png',2700);sheet(['wso','wsoready','add','custom','set','dark','dark2'],'D.png')
