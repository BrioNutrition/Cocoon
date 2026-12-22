# (22 déc.) accueil « Pastel illustré » : le bandeau montre la chose du moment, ses boutons agissent, la suivante prend la place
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
    chk('bandeau affiché',await pg.is_visible('#todayCard .bd .bd-t')); chk('date sous le nom du foyer',len(await pg.inner_text('#famB .fam-dt'))>8)
    # une tâche pour aujourd'hui, en retard : elle passe en grand
    await pg.evaluate("document.getElementById('navAdd').click()"); await pg.fill('#quickTitle',"Payer la cantine aujourd'hui"); await pg.click('#quickForm button[type=submit]'); await pg.wait_for_timeout(900)
    t=await pg.inner_text('.bd'); print('   ',t.replace('\n',' / ')); row=await pg.locator('.fl-r.tk:has-text("cantine")').count()
    chk('la tâche est dans le bandeau ou sur le fil',('cantine' in t)!=(row>0))
    n=0
    while 'cantine' not in await pg.inner_text('.bd') and n<6 and await pg.locator('.bd-bt:has-text("C\'est fait")').count(): n+=1; await pg.click('.bd-bt:has-text("C\'est fait")'); await pg.wait_for_timeout(1100)
    if 'cantine' in await pg.inner_text('.bd'):
      await pg.click('.bd-bt:has-text("C\'est fait")'); await pg.wait_for_timeout(1300); chk('« C\'est fait » : la suivante prend la place','cantine' not in await pg.inner_text('.bd')); chk('la tâche faite reste barrée sur le fil',await pg.locator('.fl-r.tk.done:has-text("cantine")').count()==1)
    # la couleur va jusqu'au bord de l'écran (Safari reprend le fond de la page ou d'un élément fixe en haut), le dessous n'est jamais vide
    chk('couleur du bandeau jusqu\'en haut',await pg.evaluate("(()=>{const T=document.getElementById('bdTop'),c=x=>getComputedStyle(x).backgroundColor;return !!T&&T.getBoundingClientRect().top===0&&c(T)===c(document.body)&&c(T)===c(document.documentElement)})()"))
    chk('quelque chose sous le bandeau',await pg.locator('.fil .fl-r').count()>0)
    for w,h in ((393,659),(375,548),(430,932)):
      await pg.set_viewport_size({'width':w,'height':h}); await pg.wait_for_timeout(500); g=await pg.evaluate("document.querySelector('#dock').getBoundingClientRect().top-document.querySelector('.bd').getBoundingClientRect().bottom"); chk('place pour le fil en %d x %d : %d px'%(w,h,g),g>=75)
    await pg.set_viewport_size({'width':393,'height':852}); await pg.wait_for_timeout(300)
    # le tiroir : 5 applications, le champ de Cocoony
    chk('5 applications dans la rangée',await pg.locator('#dock .dk-row .hz-t').count()==5); 
    # la barre de Cocoony : tout se passe sur place, plus de page à part
    await pg.click('#secQ'); await pg.wait_for_timeout(450); chk('la barre s\'ouvre sur place, prête à écrire',await pg.evaluate("document.documentElement.classList.contains('cb-on')&&document.activeElement.id==='secQ'") and await pg.is_visible('#dock .cb-pl:has-text("Photo")'))
    await pg.fill('#secQ','pain, lait'); await pg.wait_for_timeout(200); chk('elle dit ce qu\'elle a compris','Ajouter aux courses' in await pg.inner_text('.cb-r.on'))
    await pg.keyboard.press('Enter'); await pg.wait_for_selector('#secThread .acts .btn:has-text("Voir la liste")'); chk('la réponse est au même endroit',await pg.is_visible('#dock #secThread') and '2 articles' in await pg.inner_text('#secThread'))
    await pg.click('#secThread .acts .btn:has-text("Annuler")'); await pg.wait_for_timeout(500); await pg.fill('#secQ','qui doit quoi ?'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1300); chk('une question reçoit sa réponse',await pg.locator('#secThread .sec-row.bot').count()==2 and await pg.locator('#secThread .typing').count()==0)
    await pg.click('#cbX'); await pg.wait_for_timeout(450); chk('× la referme',await pg.evaluate("!document.documentElement.classList.contains('cb-on')&&!document.getElementById('secQ').value"))
    await pg.click('#dock .hz-t[data-go=repas]'); await pg.wait_for_timeout(500); chk('la même barre en bas des autres pages',await pg.is_visible('#tabs #secQ')); await pg.fill('#secQ','budget'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); chk('« budget » ouvre le budget',await pg.is_visible('section[data-view=budget]'))
    await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(500); chk('haut de page à la couleur du bandeau',await pg.evaluate("document.documentElement.classList.contains('bd-top')&&document.getElementById('cxTc').content===document.documentElement.style.getPropertyValue('--bdc')"))
    await pg.click('#dock .hz-t[data-go=courses]'); await pg.wait_for_timeout(500); chk('ailleurs : couleur du thème',await pg.evaluate("!document.documentElement.classList.contains('bd-top')&&/^#(1D1C29|F6F5FB)$/i.test(document.getElementById('cxTc').content)"))
    # relance : le logo se pose, le bandeau est là
    if os.environ.get('IMG'):
      await pg.evaluate("document.querySelector('#tabs .tab[data-tab=accueil]').click()"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.environ['IMG']+'/r0.png'); await pg.reload(); T=time.time()
      for i in range(26): await pg.screenshot(path=os.environ['IMG']+'/r%d.png'%(i+1)); print('   %d %.2fs'%(i+1,time.time()-T),end=''); await pg.wait_for_timeout(60)
      print()
    else: await pg.reload(); await pg.wait_for_timeout(4500)
    chk('arrivée terminée : bandeau, fil et tiroir en place',await pg.evaluate("!document.documentElement.classList.contains('band-in')&&!document.getElementById('boot')&&document.querySelectorAll('.fil .fl-r').length>0&&document.getElementById('dock').classList.contains('on')&&document.querySelector('#dock .dk-row .hz-t').getBoundingClientRect().bottom<=innerHeight&&[...document.querySelectorAll('.bd>*,.fil>.fl-r')].every(x=>+getComputedStyle(x).opacity>.3)"))
    chk('après relance : bandeau affiché',await pg.is_visible('#todayCard .bd .bd-t')); chk('aucune erreur',not errs); print(errs[:3])
    await b.close()
try: asyncio.run(main())
finally: srv.kill()
print('RÉUSSI' if ok and all(ok) else 'ÉCHEC'); sys.exit(0 if ok and all(ok) else 1)
