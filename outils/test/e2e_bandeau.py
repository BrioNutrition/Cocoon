# (22 déc.) accueil « Près du pouce » : la liste en haut, la chose du moment en petite barre au-dessus de Cocoony ; son bouton agit, la suivante prend la place, la toucher l'ouvre en grand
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
    chk('plus de grand bandeau : la liste commence en haut',await pg.locator('#todayCard .bd').count()==0 and await pg.evaluate("document.querySelector('.fil>.fl-d').textContent===\"Aujourd'hui\"&&document.querySelector('.fil>.fl-d').getBoundingClientRect().top<150")); chk('le logo de l\'app en haut à gauche, le nom et la date à côté',await pg.evaluate("(()=>{const l=document.querySelector('.brand-logo').getBoundingClientRect(),n=document.querySelector('#famB .fam-nm').getBoundingClientRect();return l.width===46&&l.left<30&&l.top<90&&n.left>l.right&&n.top<l.bottom})()") and len(await pg.inner_text('#famB .fam-dt'))>8)
    # une tâche pour aujourd'hui : sur la liste, puis dans la barre quand son tour vient
    await pg.evaluate("document.getElementById('navAdd').click()"); await pg.fill('#quickTitle',"Payer la cantine aujourd'hui"); await pg.click('#quickForm button[type=submit]'); await pg.wait_for_timeout(900)
    bar=lambda:pg.inner_text('.dk-now .mp'); t=await bar(); print('   ',t.replace('\n',' / '))
    chk('la barre est dans le tiroir, au-dessus de Cocoony',await pg.evaluate("(()=>{const m=document.querySelector('#dock .dk-now.on .mp').getBoundingClientRect(),c=document.querySelector('#secAsk').getBoundingClientRect();return m.height>50&&m.bottom<=c.top&&c.top-m.bottom<20})()"))
    chk('la tâche est sur la liste',await pg.locator('.fl-r.tk:has-text("cantine")').count()==1)
    n=0; fait='.mp .bd-bt:has-text("C\'est fait")'
    while 'cantine' not in await bar() and n<6 and await pg.locator(fait).count(): n+=1; await pg.click(fait); await pg.wait_for_timeout(1100)
    if 'cantine' in await bar():
      await pg.click('.mp-m'); await pg.wait_for_timeout(600); g=await pg.inner_text('#mpPage'); chk('toucher la barre l\'ouvre en grand, avec ses deux boutons','cantine' in g and "C'est fait" in g and 'Demain' in g)
      await pg.click('#mpPage .bd-bt:has-text("C\'est fait")'); await pg.wait_for_timeout(1500)
      chk('« C\'est fait » : la fenêtre se ferme, la suivante prend la place',await pg.locator('#mpPage:not([hidden])').count()==0 and (await pg.locator('.dk-now.on .mp').count()==0 or 'cantine' not in await bar())); chk('la tâche faite reste barrée sur la liste',await pg.locator('.fl-r.tk.done:has-text("cantine")').count()==1)
    chk('le haut de page garde la couleur du thème',await pg.evaluate("!document.getElementById('bdTop')&&!document.documentElement.classList.contains('bd-top')"))
    chk('même couleur en haut et en bas de l\'écran',await pg.evaluate("getComputedStyle(document.getElementById('dock')).backgroundColor===getComputedStyle(document.body).backgroundColor&&getComputedStyle(document.getElementById('dock'),'::before').backgroundColor===getComputedStyle(document.body).backgroundColor&&getComputedStyle(document.getElementById('tabs'),'::after').opacity==='0'"))
    chk('la liste n\'est jamais vide',await pg.locator('.fil .fl-r').count()>0)
    await pg.evaluate("document.getElementById('navAdd').click()"); await pg.fill('#quickTitle',"Rendre les clés aujourd'hui"); await pg.click('#quickForm button[type=submit]'); await pg.wait_for_timeout(900)
    for w,h in ((393,659),(375,548),(430,932)):
      await pg.set_viewport_size({'width':w,'height':h}); await pg.wait_for_timeout(500); g=await pg.evaluate("document.querySelector('#dock').getBoundingClientRect().top-document.querySelector('.fil').getBoundingClientRect().top"); chk('place pour la liste en %d x %d : %d px'%(w,h,g),g>=190)
    await pg.set_viewport_size({'width':393,'height':852}); await pg.wait_for_timeout(300)
    # la photo du foyer : ajoutée depuis le menu « Chez les … », recadrée, en bande sous le logo ; la place qui reste pour la liste ; retirée
    import base64; svg=await pg.evaluate("(()=>{const c=document.createElement('canvas');c.width=900;c.height=1200;const x=c.getContext('2d');for(let i=0;i<12;i++){x.fillStyle=`hsl(${i*30} 60% 50%)`;x.fillRect(0,i*100,900,100)}return c.toDataURL('image/jpeg',.9).split(',')[1]})()")
    await pg.click('#famB'); await pg.wait_for_timeout(300)
    async with pg.expect_file_chooser() as fc: await pg.click('.fam-pop .ev-pi:has-text("Ajouter une photo")')
    await (await fc.value).set_files({'name':'foyer.jpg','mimeType':'image/jpeg','buffer':base64.b64decode(svg)}); await pg.wait_for_selector('#fcOk',state='visible'); await pg.wait_for_timeout(500)
    k=await pg.evaluate("(()=>{const r=document.querySelector('.fc-fr').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width/r.height]})()"); await pg.mouse.move(k[0],k[1]); await pg.mouse.down(); await pg.mouse.move(k[0],k[1]-50,steps=5); await pg.mouse.up()
    y0=await pg.evaluate("document.querySelector('.fc-fr').style.backgroundPosition"); await pg.click('#fcOk'); await pg.wait_for_timeout(1500)
    chk('la photo en bande sous le logo, comme on l\'a cadrée',k[2]>2.5 and await pg.evaluate("y=>{const b=document.querySelector('#famB.fam-bd').getBoundingClientRect(),l=document.querySelector('.brand-logo').getBoundingClientRect(),p=document.querySelector('.fb-ph').style,g=s=>parseFloat(s.split(' ')[1]);return b.top>l.bottom&&b.width>340&&b.height>=60&&b.height<=117&&p.backgroundImage.includes('url')&&Math.abs(g(p.backgroundPosition)-g(y))<4}",y0))
    chk('le nom sur la photo, la date à côté du logo',(await pg.inner_text('#famB .fam-nm')).startswith('Chez les') and len(await pg.inner_text('#hdDt'))>8)
    for w,h,m in ((393,659,180),(375,548,115),(430,932,370)):
      await pg.set_viewport_size({'width':w,'height':h}); await pg.wait_for_timeout(500); g=await pg.evaluate("document.querySelector('#dock').getBoundingClientRect().top-document.querySelector('.fil').getBoundingClientRect().top"); chk('avec la photo, place pour la liste en %d x %d : %d px'%(w,h,g),g>=m)
    await pg.set_viewport_size({'width':393,'height':852}); await pg.wait_for_timeout(300)
    # le tiroir : 5 applications, le champ de Cocoony
    chk('5 applications dans la rangée',await pg.locator('#dock .dk-row .hz-t').count()==5); 
    # la barre de Cocoony : tout se passe sur place, plus de page à part
    await pg.click('#secQ'); await pg.wait_for_timeout(450); chk('la barre du moment laisse la place à Cocoony',await pg.evaluate("document.querySelector('.dk-now').offsetHeight===0")); chk('la barre s\'ouvre sur place, prête à écrire',await pg.evaluate("document.documentElement.classList.contains('cb-on')&&document.activeElement.id==='secQ'") and await pg.is_visible('#dock .cb-pl:has-text("Photo")'))
    await pg.fill('#secQ','pain, lait'); await pg.wait_for_timeout(200); chk('elle dit ce qu\'elle a compris','Ajouter aux courses' in await pg.inner_text('.cb-r.on'))
    await pg.keyboard.press('Enter'); await pg.wait_for_selector('#secThread .acts .btn:has-text("Voir la liste")'); chk('la réponse est au même endroit',await pg.is_visible('#dock #secThread') and '2 articles' in await pg.inner_text('#secThread'))
    await pg.click('#secThread .acts .btn:has-text("Annuler")'); await pg.wait_for_timeout(500); await pg.fill('#secQ','qui doit quoi ?'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1300); chk('une question reçoit sa réponse',await pg.locator('#secThread .sec-row.bot').count()==2 and await pg.locator('#secThread .typing').count()==0)
    await pg.click('#cbX'); await pg.wait_for_timeout(450); chk('× la referme',await pg.evaluate("!document.documentElement.classList.contains('cb-on')&&!document.getElementById('secQ').value"))
    await pg.click('#dock .hz-t[data-go=repas]'); await pg.wait_for_timeout(500); chk('la même barre en bas des autres pages',await pg.is_visible('#tabs #secQ')); await pg.fill('#secQ','budget'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); chk('« budget » ouvre le budget',await pg.is_visible('section[data-view=budget]'))
    await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(500); chk('de retour sur l\'accueil : la barre du moment est là',await pg.is_visible('.dk-now.on .mp'))
    await pg.click('#dock .hz-t[data-go=courses]'); await pg.wait_for_timeout(500); chk('ailleurs : couleur du thème',await pg.evaluate("!document.documentElement.classList.contains('bd-top')&&/^#(1D1C29|F6F5FB)$/i.test(document.getElementById('cxTc').content)"))
    # relance : le logo se pose, tout est là
    if os.environ.get('IMG'):
      await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.environ['IMG']+'/r0.png'); await pg.reload(); T=time.time()
      for i in range(26): await pg.screenshot(path=os.environ['IMG']+'/r%d.png'%(i+1)); print('   %d %.2fs'%(i+1,time.time()-T),end=''); await pg.wait_for_timeout(60)
      print()
    else: await pg.reload(); await pg.wait_for_timeout(4500)
    chk('après relance : la photo est là, le logo posé à sa place',await pg.is_visible('#famB.fam-bd .fb-ph') and await pg.evaluate("(()=>{const l=document.querySelector('.brand-logo');return getComputedStyle(l).visibility==='visible'&&l.getBoundingClientRect().width===46})()"))
    chk('arrivée terminée : liste, barre et tiroir en place',await pg.evaluate("!document.documentElement.classList.contains('band-in')&&!document.getElementById('boot')&&document.querySelectorAll('.fil .fl-r').length>0&&document.getElementById('dock').classList.contains('on')&&document.querySelector('#dock .dk-row .hz-t').getBoundingClientRect().bottom<=innerHeight&&[...document.querySelectorAll('.dk-now.on .mp>*,.fil>.fl-r')].every(x=>+getComputedStyle(x).opacity>.3)"))
    chk('après relance : la barre du moment est là',await pg.is_visible('.dk-now.on .mp-x b')); chk('aucune erreur',not errs); print(errs[:3])
    await b.close()
try: asyncio.run(main())
finally: srv.kill()
print('RÉUSSI' if ok and all(ok) else 'ÉCHEC'); sys.exit(0 if ok and all(ok) else 1)
