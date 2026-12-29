# (29 déc.) accueil « La molette » : une chose à la fois au centre, l'heure sur le cadran ; elle tourne au doigt, ses boutons agissent, elle revient à la chose du moment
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
    cur=lambda:pg.evaluate("(()=>{const x="+V+";return x?x.innerText+'\\n'+document.querySelector('.mlt-dg').innerText:''})()"); toucher=lambda t:pg.evaluate("t=>["+"..."+V+".querySelectorAll('.mlt-bt')].find(b=>b.textContent===t).click()",t)
    tourne=lambda d:pg.evaluate("d=>[...document.querySelectorAll('.mlt>.sr-only')].find(b=>b.textContent===(d>0?'Chose suivante':'Chose précédente')).click()",d)
    async def va(t,n=30):   # tourne jusqu'à une chose
      for _ in range(n): await tourne(-1)
      await pg.wait_for_timeout(900)
      for _ in range(n):
        if t in await cur(): return True
        await tourne(1); await pg.wait_for_timeout(300)
      return False
    chk('la molette remplit la place entre l\'en-tête et le tiroir',await pg.evaluate("(()=>{const m=document.querySelector('#todayCard>.mlt').getBoundingClientRect(),k=document.querySelector('.mlt-mk').getBoundingClientRect(),d=document.querySelector('#dock').getBoundingClientRect(),g=document.querySelector('.mlt-dg').getBoundingClientRect();return m.top<150&&m.width===innerWidth&&k.top>m.top+150&&g.bottom<=d.top&&document.documentElement.scrollHeight<=innerHeight+1})()")); chk('ni liste ni petite barre du moment',await pg.locator('.fil,.dk-now').count()==0); chk('le logo de l\'app en haut à gauche, le nom et la date à côté',await pg.evaluate("(()=>{const l=document.querySelector('.brand-logo').getBoundingClientRect(),n=document.querySelector('#famB .fam-nm').getBoundingClientRect();return l.width===46&&l.left<30&&l.top<90&&n.left>l.right&&n.top<l.bottom})()") and len(await pg.inner_text('#famB .fam-dt'))>8)
    # une tâche pour aujourd'hui : la roue se pose dessus, « C'est fait » la passe au vert et la roue avance
    await pg.evaluate("document.getElementById('navAdd').click()"); await pg.fill('#quickTitle',"Payer la cantine aujourd'hui"); await pg.click('#quickForm button[type=submit]'); await pg.wait_for_timeout(2300)
    t=await cur(); print('   ',t.replace('\n',' / ')); chk('la chose ajoutée vient sous l\'aiguille, avec ses boutons','cantine' in t and "C'est fait" in t and 'Demain' in t)
    tk=await pg.evaluate("document.querySelectorAll('.mlt-d').length"); await toucher("C'est fait"); await pg.wait_for_timeout(2600); t=await cur(); chk('« C\'est fait » : la roue passe à la suite',t and 'cantine' not in t)
    chk('la tâche faite garde sa place, en vert',await va('cantine') and 'Remettre à faire' in await cur() and await pg.evaluate("[...document.querySelectorAll('.mlt-ck')].filter(c=>getComputedStyle(c).visibility==='visible').length")>=1 and tk-1<=await pg.evaluate("document.querySelectorAll('.mlt-d').length"))
    await toucher('Remettre à faire'); await pg.wait_for_timeout(1300); chk('« Remettre à faire »',"C'est fait" in await cur())
    await toucher('Demain'); await pg.wait_for_timeout(1800); chk('« Demain » : elle quitte aujourd\'hui, la suivante prend la place',await cur() and 'cantine' not in await cur()); chk('et se retrouve à demain',await va('cantine') and 'Demain' in (await cur()).split('\n')[-1])
    # la roue au doigt
    tc=await pg.context.new_cdp_session(pg)
    nom=lambda:pg.evaluate("(()=>{const x="+V+";return x?x.querySelector('.mlt-o').textContent:''})()")   # le titre seul : l'heure du cadran avance toute seule
    async def doigtx(x0,x1,fin='touchEnd',n=10,y=300,y1=None):
      await tc.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y,'id':1}]})
      for i in range(1,n+1): await tc.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/n,'y':y+((y1 or y)-y)*i/n,'id':1}]}); await pg.wait_for_timeout(16)
      await tc.send('Input.dispatchTouchEvent',{'type':fin,'touchPoints':[]}); await pg.wait_for_timeout(900); return await nom()
    await pg.touchscreen.tap(196,600); await pg.wait_for_timeout(1100); m0=await nom(); await tourne(1); await pg.wait_for_timeout(700); m1=await nom(); await tourne(-1); await pg.wait_for_timeout(700)
    chk('glisser vers la gauche : la chose suivante',m1!=m0 and await doigtx(300,150)==m1); chk('glisser vers la droite : la précédente',await doigtx(150,300)==m0)
    chk('toucher la pastille de droite l\'amène au centre',(await pg.touchscreen.tap(385,await pg.evaluate("(()=>{const r=[...document.querySelectorAll('.mlt-d')].filter(d=>getComputedStyle(d).visibility==='visible').map(d=>d.getBoundingClientRect()).find(r=>r.left>250&&r.left<393);return r.top+r.height/2})()")),await pg.wait_for_timeout(900),await nom())[2]==m1); chk('toucher le cadran : retour à la chose du moment',(await pg.touchscreen.tap(196,600),await pg.wait_for_timeout(1000),await nom())[2]==m0)
    chk('un geste vertical ne tourne pas la roue',await doigtx(200,206,y=420,y1=300)==m0); chk('doigt repris par le téléphone : elle se pose',await doigtx(300,250,'touchCancel')==m0)
    await tourne(1); await pg.wait_for_timeout(9300); chk('laissée tranquille, elle revient à la chose du moment',await nom()==m0)
    await pg.evaluate("document.getElementById('navAdd').click()"); await pg.fill('#quickTitle',"Rendre les clés aujourd'hui"); await pg.click('#quickForm button[type=submit]'); await pg.wait_for_timeout(900)
    for w,h in ((393,659),(375,548),(430,932)):
      await pg.set_viewport_size({'width':w,'height':h}); await pg.wait_for_timeout(700); g=await pg.evaluate("(()=>{const r=e=>e.getBoundingClientRect(),x="+V+",b=r(x.querySelector('.mlt-b')),k=r(document.querySelector('.mlt-mk')),n=r(document.querySelector('.mlt-dg')),d=r(document.querySelector('#dock'));return [k.top-b.bottom,d.top-n.bottom,document.documentElement.scrollHeight-innerHeight]})()"); chk('tout tient en %d x %d (%d px sous les boutons, %d sous l\'heure)'%(w,h,g[0],g[1]),g[0]>=0 and g[1]>=0 and g[2]<=1)
    await pg.set_viewport_size({'width':393,'height':852}); await pg.wait_for_timeout(300)
    # relance : le logo se pose, tout est là
    if os.environ.get('IMG'):
      await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.environ['IMG']+'/r0.png'); await pg.reload(); T=time.time()
      for i in range(26): await pg.screenshot(path=os.environ['IMG']+'/r%d.png'%(i+1)); print('   %d %.2fs'%(i+1,time.time()-T),end=''); await pg.wait_for_timeout(60)
      print()
    else: await pg.reload(); await pg.wait_for_timeout(4500)
    chk('après relance : le logo posé à sa place, le nom et la date à côté',await pg.is_visible('#famB .fam-dt') and await pg.evaluate("(()=>{const l=document.querySelector('.brand-logo');return getComputedStyle(l).visibility==='visible'&&l.getBoundingClientRect().width===46})()"))
    chk('arrivée terminée : molette et tiroir en place',await pg.evaluate("!document.documentElement.classList.contains('band-in')&&!document.getElementById('boot')&&document.querySelectorAll('.mlt-d').length>0&&document.getElementById('dock').classList.contains('on')&&document.querySelector('#dock .dk-row .hz-t').getBoundingClientRect().bottom<=innerHeight"))
    chk('après relance : la chose du moment est sous l\'aiguille',bool(await cur())); chk('aucune erreur',not errs); print(errs[:3])
    await b.close()
try: asyncio.run(main())
finally: srv.kill()
print('RÉUSSI' if ok and all(ok) else 'ÉCHEC'); sys.exit(0 if ok and all(ok) else 1)
