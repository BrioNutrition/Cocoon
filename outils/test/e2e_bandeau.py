# (22 déc.) autour de la molette : le tiroir au doigt, la photo du foyer dans ses réglages, la barre de Cocoony
import asyncio, subprocess, sys, os, time
from playwright.async_api import async_playwright
D=os.path.abspath('dist'); MOCK=open('test/mock-supabase.js').read()
srv=subprocess.Popen([sys.executable,'-m','http.server','8765','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
ok=[]
def chk(n,c): ok.append(bool(c)); print(('ok   ' if c else 'RATÉ ')+n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':393,'height':852},has_touch=True)
    await ctx.route('**/cdn.jsdelivr.net/**',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    await ctx.route('**/config.js',lambda r:r.fulfill(body='window.COCOON_CONFIG={url:"https://mock.supabase.co",key:"anon"};',content_type='application/javascript'))
    await ctx.route('**/fonts.g*/**',lambda r:r.abort())
    pg=await ctx.new_page(); pg.set_default_timeout(8000); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script('window.__noTour=1'); await pg.goto('http://localhost:8765/'); await pg.wait_for_timeout(800)
    await pg.click('#cxGate [data-go="signup"]'); await pg.fill('#cxGate input[name=email]','angel@test.fr'); await pg.fill('#cxGate input[name=pw]','secret123'); await pg.click('#cxGate .cx-btn')
    await pg.click('#cxGate [data-act="create"]',timeout=20000); await pg.wait_for_selector('#cxGate',state='hidden'); await pg.wait_for_timeout(2500)
    A=open('../app/preview/auto.js',encoding='utf-8').read(); await pg.add_script_tag(content=A[:A.index('  const tab = (t)')]+'  window.__fini=1;\n})();')   # questionnaire rempli tout seul
    await pg.wait_for_function('window.__fini',timeout=60000)
    await pg.wait_for_timeout(1500); await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelectorAll('.prem-page:not([hidden]) .pp-grab').forEach(x=>x.click())"); await pg.wait_for_timeout(700)
    V="[...document.querySelectorAll('.mlt-x')].find(x=>getComputedStyle(x).visibility==='visible'&&+getComputedStyle(x).opacity>.6)"
    cur=lambda:pg.evaluate("(()=>{const x="+V+";return x?x.innerText+'\\n'+document.querySelector('.mlt-dg').innerText:''})()")
    chk('le haut de page garde la couleur du thème',await pg.evaluate("!document.getElementById('bdTop')&&!document.documentElement.classList.contains('bd-top')"))
    chk('le tiroir se détache de la page (sa couleur à lui)',await pg.evaluate("(()=>{const c=(s,p)=>getComputedStyle(document.querySelector(s),p),d=c('#dock').backgroundColor;return d!==c('body').backgroundColor&&d===c('#dock','::before').backgroundColor&&c('#tabs','::after').opacity==='0'})()"))
    q=await pg.evaluate("(()=>{const r=document.querySelector('.dk-g').getBoundingClientRect();return [r.left+r.width/2,r.top+12,document.querySelector('.dk-more').offsetHeight]})()"); await pg.mouse.move(q[0],q[1]); await pg.mouse.down(); await pg.mouse.move(q[0],q[1]-150,steps=6); await pg.mouse.move(q[0],20,steps=8); await pg.wait_for_timeout(120)
    z=await pg.evaluate("(()=>{const K=document.querySelector('#dock'),r=K.getBoundingClientRect(),b=getComputedStyle(K,'::before');return [innerHeight-r.bottom,-parseFloat(b.bottom)]})()"); chk('tiré trop haut : 30 px au plus, rien ne se voit dessous (%d px)'%z[0],0<=z[0]<=31 and z[1]>z[0]+100)
    await pg.evaluate("window.dispatchEvent(new Event('blur'))"); await pg.wait_for_timeout(600); chk('doigt perdu en route : le tiroir revient comme il était (fermé), sans jour dessous',await pg.evaluate("(()=>{const K=document.querySelector('#dock');return +K.style.getPropertyValue('--p')===0&&!K.classList.contains('drag')&&K.getBoundingClientRect().bottom>=innerHeight-1.5&&+getComputedStyle(document.querySelector('#dkBg')).opacity===0})()"))
    await pg.mouse.up(); await pg.wait_for_timeout(600)
    # la photo du foyer : ajoutée dans les Réglages du foyer, recadrée, en grand en haut de cette fenêtre ; plus rien sur l'accueil
    import base64; svg=await pg.evaluate("(()=>{const c=document.createElement('canvas');c.width=900;c.height=1200;const x=c.getContext('2d');for(let i=0;i<12;i++){x.fillStyle=`hsl(${i*30} 60% 50%)`;x.fillRect(0,i*100,900,100)}return c.toDataURL('image/jpeg',.9).split(',')[1]})()")
    await pg.click('#famB'); await pg.wait_for_timeout(300); await pg.click('.fam-pop .ev-pi:has-text("Réglages du foyer")'); await pg.wait_for_timeout(700); chk('foyer sans photo : juste « Ajouter une photo »',await pg.is_visible('#fysAdd') and not await pg.is_visible('#fysPh'))
    async with pg.expect_file_chooser() as fc: await pg.click('#fysAdd button')
    await (await fc.value).set_files({'name':'foyer.jpg','mimeType':'image/jpeg','buffer':base64.b64decode(svg)}); await pg.wait_for_selector('#fcOk',state='visible'); await pg.wait_for_timeout(500)
    G="(()=>{const a=document.querySelector('.fc-all').getBoundingClientRect(),w=document.querySelector('.fc-w').getBoundingClientRect();return [(w.top-a.top)/a.height,w.height/a.height,a.left+a.width/2,w.top+w.height/2,a.height]})()"
    k=await pg.evaluate(G); chk('cadrage automatique : une bonne part de la photo (%d %%)'%(k[1]*100),.4<k[1]<.95)
    await pg.evaluate("(()=>{const z=document.querySelector('.fc-z');z.value=0;z.dispatchEvent(new Event('input'))})()"); chk('au plus large : toute la largeur de la photo',await pg.evaluate("document.querySelector('.fc-all').getBoundingClientRect().width-document.querySelector('.fc-w').getBoundingClientRect().width<2"))
    await pg.evaluate("(()=>{const z=document.querySelector('.fc-z');z.value=50;z.dispatchEvent(new Event('input'))})()"); a=await pg.evaluate(G); await pg.mouse.move(a[2],a[3]); await pg.mouse.down(); await pg.mouse.move(a[2],a[3]-40,steps=5); await pg.mouse.up(); y0=await pg.evaluate(G); chk('le cadre suit le doigt',abs((a[0]-y0[0])*a[4]-40)<4)
    await pg.click('#fcOk'); await pg.wait_for_timeout(1500)
    P="(()=>{const b=document.querySelector('#fysPh'),i=b.firstChild,s=getComputedStyle(i),r=b.getBoundingClientRect(),z=parseFloat(i.style.backgroundSize.split(' ')[1])/100,y=parseFloat(i.style.backgroundPosition.split(' ')[1])/100;return [r.width,r.height,s.backgroundImage.includes('url')?1:0,y*(1-1/z),1/z]})()"
    p=await pg.evaluate(P); chk('la photo en grand en haut des Réglages du foyer, comme on l\'a cadrée',await pg.is_visible('#fysPh') and p[0]>330 and p[1]>200 and p[2]==1 and abs(p[3]-y0[0])<.02 and abs(p[4]-y0[1])<.02)
    await pg.fill('#fysNom','Test'); chk('le nom sur la photo suit ce qu\'on tape',await pg.inner_text('#fysPh>b')=='Chez les Test')
    await pg.click('#fysPhB'); await pg.wait_for_timeout(300); chk('l\'appareil photo : changer, recadrer, retirer',(await pg.inner_text('.fy-pop')).split()[::3]==['Changer','Recadrer','Retirer'])
    await pg.click('#fysPhB'); await pg.wait_for_timeout(300); await pg.click('#fySetPage button[aria-label="Fermer"]'); await pg.wait_for_timeout(700)
    chk('pas de photo sur l\'accueil : la molette juste sous le logo',await pg.evaluate("!document.querySelector('.wrap.on-home>.topbar [style*=\"url(\"]')&&document.querySelector('#todayCard>.mlt').getBoundingClientRect().top<150"))
    # le tiroir au doigt (vrais touchers, pas la souris : l'ordre des événements n'est pas le même)
    tc=await pg.context.new_cdp_session(pg); await tc.send('Emulation.setSafeAreaInsetsOverride',{'insets':{'bottom':34,'bottomMax':34}}); await pg.wait_for_timeout(300)
    async def doigt(y0,y1,fin='touchEnd',n=6):
      await tc.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':196,'y':y0,'id':1}]})
      for i in range(1,n+1): await tc.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':196,'y':y0+(y1-y0)*i/n,'id':1}]}); await pg.wait_for_timeout(16)
      await tc.send('Input.dispatchTouchEvent',{'type':fin,'touchPoints':[]}); await pg.wait_for_timeout(600); return await pg.evaluate("+document.querySelector('#dock').style.getPropertyValue('--p')||0")
    dt="document.querySelector('#dock').getBoundingClientRect().top"; y=await pg.evaluate(dt); ic=await pg.evaluate("document.querySelector('#dock .dk-row .hz-fi').getBoundingClientRect().top+20")
    chk('glisser vers le haut ouvre le tiroir',await doigt(y+12,y-140)==1); y=await pg.evaluate(dt); chk('glisser vers le bas le referme',await doigt(y+12,y+170)==0)
    chk('un petit coup sur les icônes l\'ouvre',await doigt(ic,ic-70,n=4)==1); y=await pg.evaluate(dt); await doigt(y+12,y+170)
    chk('fermer l\'app (geste depuis le bord bas) ne l\'ouvre pas',await doigt(845,770,'touchCancel',4)==0 and await pg.evaluate("+getComputedStyle(document.querySelector('#dkBg')).opacity")==0)
    chk('doigt repris par le téléphone : il revient comme il était',await doigt(ic,ic-90,'touchCancel',4)==0)
    await tc.send('Emulation.setSafeAreaInsetsOverride',{'insets':{}}); await pg.wait_for_timeout(300)
    # le tiroir : 5 applications, le champ de Cocoony
    chk('5 applications dans la rangée',await pg.locator('#dock .dk-row .hz-t').count()==5); 
    # la barre de Cocoony : tout se passe sur place, plus de page à part
    await pg.click('#secQ'); await pg.wait_for_timeout(450); chk('la barre s\'ouvre sur place, prête à écrire',await pg.evaluate("document.documentElement.classList.contains('cb-on')&&document.activeElement.id==='secQ'") and await pg.is_visible('#dock .cb-pl:has-text("Photo")'))
    await pg.fill('#secQ','pain, lait'); await pg.wait_for_timeout(200); chk('elle dit ce qu\'elle a compris','Ajouter aux courses' in await pg.inner_text('.cb-r.on'))
    await pg.keyboard.press('Enter'); await pg.wait_for_selector('#secThread .acts .btn:has-text("Voir la liste")'); chk('la réponse est au même endroit',await pg.is_visible('#dock #secThread') and '2 articles' in await pg.inner_text('#secThread'))
    await pg.click('#secThread .acts .btn:has-text("Annuler")'); await pg.wait_for_timeout(500); await pg.fill('#secQ','qui doit quoi ?'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1300); chk('une question reçoit sa réponse',await pg.locator('#secThread .sec-row.bot').count()==2 and await pg.locator('#secThread .typing').count()==0)
    await pg.click('#cbX'); await pg.wait_for_timeout(450); chk('× la referme',await pg.evaluate("!document.documentElement.classList.contains('cb-on')&&!document.getElementById('secQ').value"))
    await pg.click('#dock .hz-t[data-go=repas]'); await pg.wait_for_timeout(500); chk('la même barre en bas des autres pages',await pg.is_visible('#tabs #secQ')); await pg.fill('#secQ','budget'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); chk('« budget » ouvre le budget',await pg.is_visible('section[data-view=budget]'))
    await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(500); chk('de retour sur l\'accueil : la molette est là',bool(await cur()))
    await pg.click('#dock .hz-t[data-go=courses]'); await pg.wait_for_timeout(500); chk('ailleurs : couleur du thème',await pg.evaluate("!document.documentElement.classList.contains('bd-top')&&/^#(1D1C29|F6F5FB)$/i.test(document.getElementById('cxTc').content)"))
    chk('aucune erreur',not errs); print(errs[:3])
    await b.close()
try: asyncio.run(main())
finally: srv.kill()
print('RÉUSSI' if ok and all(ok) else 'ÉCHEC'); sys.exit(0 if ok and all(ok) else 1)
