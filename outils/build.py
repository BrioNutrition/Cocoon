#!/usr/bin/env python3
"""Construit la version hébergée de Cocoon (GitHub Pages + Supabase)
à partir du fichier de l'app Claude (assistant-du-foyer.html).

Usage : python3 build.py ../assistant-du-foyer.html dist/
"""
import base64, io, json, os, re, shutil, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "../assistant-du-foyer.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "dist"
HERE = os.path.dirname(os.path.abspath(__file__))
SUPABASE_JS = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js"

s = open(SRC, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, ("introuvable" if not c else f"{c} fois", a[:90])
    s = s.replace(a, b)


# ---- Adapter l'app à l'hébergement --------------------------------------
rep('const APP_URL="https://claude.ai/artifact/Xu9LzXYTYJVDHX4aZPyFkN";',
    'const APP_URL=location.origin+location.pathname;')
rep('" : "+APP_URL+"\\nConnecte-toi avec ton compte Claude, puis choisis',
    '" : "+(window.cocoonHost?cocoonHost.inviteUrl():APP_URL)+"\\nCrée ton compte avec ton e-mail, puis choisis')
rep('el("li",{},el("b",{text:"Donne-lui l\'accès : "}),"en haut de la page, menu Partager, ajoute son adresse e-mail avec le rôle Contributeur (ou Éditeur s\'il doit être admin du foyer). Sans cette étape, le lien ne s\'ouvrira pas pour lui."),',
    'el("li",{},el("b",{text:"Ce lien ouvre ton foyer : "}),"ne l\'envoie qu\'aux membres. Il crée son compte avec son e-mail et arrive directement chez vous."),')

# Carte « Mon compte » en bas de l'onglet Moi
rep('<details class="done-list ms-sub" id="mDoneWrap">',
    '<div class="sub cx-notif" id="cxNotif" hidden></div>\n    <div class="sub cx-account" id="cxAccount" hidden></div>\n    <details class="done-list ms-sub" id="mDoneWrap">')

# ---- Icônes de l'app (tirées du logo) ------------------------------------
os.makedirs(OUT, exist_ok=True)
m = re.search(r'class="brand-logo" src="data:image/(\w+);base64,([^"]+)"', s)
icons = {}
if m:
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode(m.group(2)))).convert("RGBA")
    for size, name in [(180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
        bg = Image.new("RGBA", (size, size), (255, 241, 222, 255))
        lg = im.resize((size, size), Image.LANCZOS)
        bg.alpha_composite(lg)
        bg.convert("RGB").save(os.path.join(OUT, name), optimize=True)
        icons[name] = size
    mk = Image.new("RGBA", (512, 512), (255, 241, 222, 255))
    lg = im.resize((400, 400), Image.LANCZOS)
    mk.alpha_composite(lg, (56, 56))
    mk.convert("RGB").save(os.path.join(OUT, "icon-maskable.png"), optimize=True)
    # Logo carré plein bord (si fourni) : iOS et Android arrondissent eux-mêmes l'icône
    full = os.path.join(HERE, "src", "logo-full.png")
    if os.path.exists(full):
        fl = Image.open(full).convert("RGB")
        for size, name in [(180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png"), (512, "icon-maskable.png")]:
            fl.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)


# Écrans de démarrage iOS (sinon iPhone affiche un écran gris/blanc avant l'animation)
SPLASH_DEV = [(440,956,3),(430,932,3),(428,926,3),(420,912,3),(414,896,3),(414,896,2),(414,736,3),(402,874,3),(393,852,3),(390,844,3),(375,812,3),(375,667,2),(360,780,3),(320,568,2)]
SPLASH_LINKS = ""
try:
    from PIL import Image as _Im
    try:
        import numpy as _np
    except Exception:
        _np = None
    def _splash(W, H, dark=True):
        return _Im.new("RGB", (W, H), (0x13, 0x12, 0x1C))
    os.makedirs(os.path.join(OUT, "splash"), exist_ok=True)
    for (dw, dh, r) in SPLASH_DEV:
        name = "splash/%dx%d.png" % (dw * r, dh * r)
        _splash(dw * r, dh * r).save(os.path.join(OUT, name), optimize=True)
        SPLASH_LINKS += '<link rel="apple-touch-startup-image" media="screen and (device-width: %dpx) and (device-height: %dpx) and (-webkit-device-pixel-ratio: %d) and (orientation: portrait)" href="%s">\n' % (dw, dh, r, name)
except Exception as _e:
    print("écrans de démarrage non générés :", _e)

manifest = {
    "name": "Cocoon", "short_name": "Cocoon", "lang": "fr",
    "description": "Le carnet partagé de la maison : tâches, courses, papiers, budget.",
    "start_url": "./", "scope": "./", "display": "standalone",
    "background_color": "#1D1C29", "theme_color": "#1D1C29",
    "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
              {"src": "icon-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    # appui long sur l'icône (Android, ordinateur) : mêmes raccourcis que l'app iPhone
    "shortcuts": [{"name": n, "short_name": sn, "url": "./#raccourci=" + k, "icons": [{"src": "icon-192.png", "sizes": "192x192"}]}
                  for k, n, sn in [("tache", "Nouvelle tâche", "Tâche"), ("courses", "Ajouter aux courses", "Courses"),
                                   ("rdv", "Un rendez-vous", "Rendez-vous"), ("cocoony", "Demander à Cocoony", "Cocoony")]],
}
json.dump(manifest, open(os.path.join(OUT, "manifest.webmanifest"), "w"), ensure_ascii=False, indent=2)

ACCOUNT_JS = r"""
<script>
/* Après la première connexion : on propose les notifications (une seule fois par téléphone) */
(function(){
  if(!window.cocoonHost||!cocoonHost.push) return;
  var KEY="cocoon.pushAsk";
  function asked(){ try{ return !!localStorage.getItem(KEY); }catch(_){ return true; } }
  function mark(v){ try{ localStorage.setItem(KEY,v); }catch(_){} }
  function hid(id){ var e=document.getElementById(id); return !e||e.hidden; }
  function calm(){ return !document.getElementById("boot")&&!document.getElementById("cxIntro")&&hid("cxGate")&&hid("wizard")&&hid("splash")&&hid("reveal")&&hid("sheet")
    &&!document.querySelector(".wrap.arrive")&&!document.querySelector(".cgu-bg,.tour-card,.wl-ask,.prem-page:not([hidden])")&&!!document.querySelector('.view[data-view="accueil"]:not([hidden])')&&document.visibilityState==="visible"; }
  cocoonHost.ready.then(async function(){
    var P=cocoonHost.push; if(asked()||P.support()!=="ok") return;
    if(P.permission()==="denied"){ mark("bloque"); return; }
    try{ var st=await P.status(); if(st.on){ mark("deja"); return; } }catch(_){}
    var tries=0;
    (function wait(){ if(asked()) return; if(!calm()){ if(++tries<400) setTimeout(wait,1500); return; } setTimeout(function(){ if(calm()&&!asked()) show(); else setTimeout(wait,1500); },1400); })();
    function show(){
      mark("vu");
      var bg=document.createElement("div"); bg.className="cx-ask-bg";
      var box=document.createElement("div"); box.className="cx-ask"; box.setAttribute("role","dialog"); box.setAttribute("aria-modal","true"); box.setAttribute("aria-labelledby","cxAskT");
      box.innerHTML='<div class="cx-ask-ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="30" height="30" fill="currentColor"><path d="M12 2.5a6.5 6.5 0 0 0-6.5 6.5v3.3c0 .9-.3 1.8-.9 2.5l-1 1.3c-.7.9-.1 2.2 1.1 2.2h14.6c1.2 0 1.8-1.3 1.1-2.2l-1-1.3c-.6-.7-.9-1.6-.9-2.5V9A6.5 6.5 0 0 0 12 2.5z"/><path d="M9.3 19.6a2.8 2.8 0 0 0 5.4 0z"/></svg></div>'+
        '<h2 id="cxAskT">On te prévient au bon moment ?</h2>'+
        '<ul><li><b>Le matin</b>, ta journée en une notification, seulement s\'il y a quelque chose</li><li><b>Les courses</b>, quand quelqu\'un part au magasin</li><li><b>Une tâche</b> qu\'on te confie pour aujourd\'hui ou demain</li></ul>'+
        '<p class="cx-ask-s">Jamais la nuit. Tu règles tout dans Moi → Notifications.</p>'+
        '<p class="cx-ask-m" role="status" hidden></p>'+
        '<button type="button" class="btn cx-ask-ok">Activer les notifications</button><button type="button" class="cx-ask-no">Plus tard</button>';
      document.body.appendChild(bg); document.body.appendChild(box);
      requestAnimationFrame(function(){ bg.classList.add("on"); box.classList.add("on"); });
      function close(){ bg.classList.remove("on"); box.classList.remove("on"); setTimeout(function(){ bg.remove(); box.remove(); },380); document.dispatchEvent(new Event("cocoon-push")); }
      var ok=box.querySelector(".cx-ask-ok"), m=box.querySelector(".cx-ask-m");
      box.querySelector(".cx-ask-no").addEventListener("click",function(){ mark("plus-tard"); close(); });
      bg.addEventListener("click",function(){ mark("plus-tard"); close(); });
      ok.addEventListener("click",async function(){ ok.disabled=true; ok.textContent="Un instant…";
        try{ await P.enable(); mark("oui"); ok.textContent="C'est activé ✓"; setTimeout(close,900); }
        catch(err){ m.hidden=false; m.textContent=err.message||"Ça n'a pas marché."; ok.disabled=false; ok.textContent="Réessayer"; mark("refus"); } });
      setTimeout(function(){ try{ ok.focus({preventScroll:true}); }catch(_){} },400);
    }
  });
})();
</script>

<script>
/* Carte « Notifications » (version hébergée) */
(function(){
  if(!window.cocoonHost||!cocoonHost.push) return;
  cocoonHost.ready.then(function(){
    var box=document.getElementById("cxNotif"); if(!box) return;
    var P=cocoonHost.push, D={matin:true,heure:"08:00",courses:true,taches:true,nuit:true,rdv:true,poubelles:true,evenements:true}, prefs=Object.assign({},D), on=false, busy=false, msg="", mt=0;
    function esc(t){ return String(t||"").replace(/[&<>"]/g,function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); }
    function sw(k,label,sub){ return '<label class="cx-sw"><span><b>'+label+'</b><small>'+sub+'</small></span><input type="checkbox" data-k="'+k+'"'+(prefs[k]?' checked':'')+'><i aria-hidden="true"></i></label>'; }
    function say(t){ msg=t; draw(); clearTimeout(mt); mt=setTimeout(function(){ msg=""; draw(); },3500); }
    async function load(){ var st=await P.status(); on=st.on; if(on){ try{ prefs=Object.assign({},D,await P.prefs()); }catch(_){} } draw(); }
    function draw(){
      var sup=P.support(); box.hidden=(sup==="off"); if(sup==="off") return;
      var h='<h3>Notifications</h3><div class="cx-acc">';
      if(sup==="ios-home") h+='<p class="cx-p">Sur iPhone, ajoute d\'abord Cocoon à l\'écran d\'accueil : dans Safari, touche <b>Partager</b> puis <b>Sur l\'écran d\'accueil</b>. Ouvre ensuite Cocoon depuis son icône pour activer les notifications.</p>';
      else if(sup==="no") h+='<p class="cx-p">Ce navigateur ne gère pas les notifications. Essaie avec Safari sur iPhone ou Chrome sur Android.</p>';
      else if(!on){
        h+='<p class="cx-p">Un rappel le matin, seulement s\'il y a quelque chose à faire, et quelques alertes utiles en direct. Jamais la nuit.</p><button type="button" class="btn" data-a="on">Activer les notifications</button>';
        if(P.permission()==="denied") h+='<p class="cx-p cx-warn">Les notifications sont bloquées pour Cocoon : autorise-les dans les réglages du téléphone (Réglages → Notifications → Cocoon).</p>';
      } else {
        h+=sw("matin","Rappel du matin","Ta journée en une seule notification. S\'il n\'y a rien, un petit rappel pour penser à ajouter tes tâches (un jour sur deux au plus).");
        if(prefs.matin) h+='<label class="cx-row2"><span>Heure du rappel</span><select data-k="heure">'+["07:30","08:00","08:30","09:00","09:30"].map(function(v){ return '<option value="'+v+'"'+(prefs.heure===v?' selected':'')+'>'+v.replace(/^0/,"").replace(":","h")+'</option>'; }).join("")+'</select></label>';
        h+=sw("rdv","Rendez-vous de demain","La veille vers 19 h, pour ne rien oublier.");
        h+=sw("evenements","Événements à préparer","Vers 19 h, 7 jours avant et la veille, avec ce qu\'il reste à faire.");
        h+=sw("poubelles","Poubelles à sortir","Vers 19 h, seulement si c\'est ton tour ou ta poubelle.");
        h+=sw("courses","Départ aux courses","Quand quelqu\'un part au magasin, pour ajouter ce qui manque (au plus une fois toutes les 3 h).");
        h+=sw("taches","Tâche qu\'on te confie","Seulement si elle est pour aujourd\'hui ou demain.");
        h+=sw("nuit","Silence la nuit","Rien entre 21h30 et 7h30.");
        h+='<div class="cx-btns"><button type="button" class="btn ghost" data-a="demo">Tester toutes les notifications</button><button type="button" class="btn ghost" data-a="off">Désactiver sur ce téléphone</button></div>';
      }
      if(msg) h+='<p class="cx-p cx-msg2" role="status">'+esc(msg)+'</p>';
      box.innerHTML=h+'</div>';
    }
    box.addEventListener("change",async function(e){ var k=e.target.getAttribute("data-k"); if(!k) return;
      prefs[k]=e.target.type==="checkbox"?e.target.checked:e.target.value; draw();
      try{ await P.savePrefs(prefs); say("Réglage enregistré ✓"); }catch(err){ say(err.message||"Réglage non enregistré."); } });
    box.addEventListener("click",async function(e){ var b=e.target.closest("[data-a]"); if(!b||busy) return; var a=b.getAttribute("data-a"); busy=true; b.disabled=true;
      try{
        if(a==="on"){ await P.enable(); await load(); say("C'est activé ✓"); }
        if(a==="off"){ await P.disable(); on=false; say("Notifications désactivées sur ce téléphone."); }
        if(a==="demo"){ var d=await P.demo(); say(d&&d.sent?"Envoyé ✓ Tu vas recevoir un exemple de chaque notification, à quelques secondes d'intervalle.":"Rien n'est arrivé : désactive puis réactive les notifications."); }
        if(a==="test"){ var r=await P.test(); say(r&&r.sent?"Test envoyé ✓":"Le test n'est arrivé sur aucun téléphone : désactive puis réactive."); }
      }catch(err){ say(err.message||"Ça n'a pas marché."); }
      busy=false; if(b) b.disabled=false; });
    load();
    document.addEventListener("visibilitychange",function(){ if(document.visibilityState==="visible") load(); });
    document.addEventListener("cocoon-push",function(){ load(); });
  });
})();
</script>
<script>
/* Carte « Mon compte » (version hébergée) */
(function(){
  if(!window.cocoonHost) return;
  cocoonHost.ready.then(function(){
    var box=document.getElementById("cxAccount"); if(!box) return; box.hidden=false;
    function draw(){
      /* 18 déc. : mêmes lignes que les Réglages (carrés de couleur, filets), plus de carte à contour */
      var SV='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
      function li(a,c,ic,t){ return '<button type="button" class="set-row" data-a="'+a+'"><span class="b-ico" style="--stripe:'+c+'">'+SV+ic+'</svg></span><span class="t"><b>'+t+'</b></span></button>'; }
      box.innerHTML='<h3>Mon compte</h3><div class="settings cx-acc2"><div class="set-row cx-nc"><span class="b-ico" style="--stripe:#8FB8FF">'+SV+'<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg></span><span class="t"><b>Connecté avec</b></span><span class="set-v cx-v"></span></div></div>'+
        '<div class="ms-gl">Lien d\'invitation du foyer</div><div class="settings cx-acc2">'+
        li("copy","#5B9BFF",'<path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>',"Copier le lien")+
        (navigator.share?li("share","#34C759",'<path d="M12 3v12"/><path d="M8 7l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/>',"Partager"):'')+
        (cocoonHost.isAdmin()?li("reset","#FF9F0A",'<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',"Nouveau lien"):'')+'</div>'+
        '<div class="settings rg-out-box"><button type="button" class="set-row rg-out" data-a="out">Se déconnecter</button></div><p class="cx-ver">Version '+(window.COCOON_BUILD||"")+'</p>';
      box.querySelector(".cx-v").textContent=cocoonHost.email()||"";
    }
    function say(t){ var x=document.querySelector(".toast"); if(window.__cxToast) window.__cxToast(t); else alert(t); }
    draw();
    box.addEventListener("click",async function(e){
      var b=e.target.closest("[data-a]"); if(!b) return; var a=b.getAttribute("data-a");
      if(a==="copy"){ try{ await navigator.clipboard.writeText(cocoonHost.inviteUrl()); (b.querySelector("b")||b).textContent="Lien copié ✓"; setTimeout(draw,1800); }catch(_){ prompt("Copie ce lien :",cocoonHost.inviteUrl()); } }
      if(a==="share"){ try{ await navigator.share({title:"Cocoon",text:"Rejoins notre foyer sur Cocoon",url:cocoonHost.inviteUrl()}); }catch(_){} }
      if(a==="reset"){ if(!confirm("Créer un nouveau lien ? L'ancien ne marchera plus.")) return; try{ await cocoonHost.newCode(); (b.querySelector("b")||b).textContent="Nouveau lien prêt ✓"; setTimeout(draw,1800); }catch(err){ alert(err.message); } }
      if(a==="out"){ if(confirm("Se déconnecter de Cocoon sur cet appareil ?")) cocoonHost.logout(); }
    });
  });
})();
if("serviceWorker" in navigator&&location.protocol==="https:"){ var _had=!!navigator.serviceWorker.controller, _rl=false;
  navigator.serviceWorker.addEventListener("controllerchange",function(){ if(_had&&!_rl){ _rl=true; location.reload(); } });
  addEventListener("load",function(){ navigator.serviceWorker.register("sw.js",{updateViaCache:"none"}).then(function(r){ try{ r.update(); }catch(_){} }).catch(function(){}); }); }
</script>
"""
INTRO_CSS = """<style>
html{background:#1D1C29;color-scheme:light dark}@media (prefers-color-scheme: light){html:not([data-theme="dark"]):not(:has(#boot)):not(:has(#cxIntro)){background:#F6F5FB}}html[data-theme="light"]:not(:has(#boot)):not(:has(#cxIntro)){background:#F6F5FB}
#cxIntro{position:fixed;inset:0;z-index:2147483600;display:grid;place-items:center;background:#1D1C29!important;pointer-events:none}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) #cxIntro{background:radial-gradient(55% 38% at 50% 44%,rgba(255,201,74,.24),transparent 70%),radial-gradient(40% 30% at 70% 70%,rgba(255,156,176,.14),transparent 70%),#1D1C29}:root:not([data-theme="light"]) #cxIntro .cxi-name{color:#EDEBF7}:root:not([data-theme="light"]) .cx-warn,:root:not([data-theme="light"]) .cx-ask-m{color:#FFB3A6}:root:not([data-theme="light"]) .cx-ask-ic{background:#433A22;color:#FFE3A0}}:root[data-theme="dark"] #cxIntro{background:radial-gradient(55% 38% at 50% 44%,rgba(255,201,74,.24),transparent 70%),radial-gradient(40% 30% at 70% 70%,rgba(255,156,176,.14),transparent 70%),#1D1C29}:root[data-theme="dark"] #cxIntro .cxi-name{color:#EDEBF7}:root[data-theme="dark"] .cx-warn,:root[data-theme="dark"] .cx-ask-m{color:#FFB3A6}:root[data-theme="dark"] .cx-ask-ic{background:#433A22;color:#FFE3A0}
html[data-theme="light"] #cxIntro{background:#F6F5FB!important}html[data-theme="light"] #cxIntro .cxi-name{color:#1C1B2E!important}
@media (prefers-color-scheme: light){html:not([data-theme="dark"]) #cxIntro{background:#F6F5FB!important}html:not([data-theme="dark"]) #cxIntro .cxi-name{color:#1C1B2E!important}}
#cxIntro .cxi-c{display:flex;flex-direction:column;align-items:center;gap:6px}
#cxIntro .cxi-w{position:relative;width:132px;height:132px;margin-bottom:14px;animation:cxiFloat 5s linear .9s infinite}
#cxIntro .cxi-w i{display:none}
#cxIntro .cxi-w::before{content:"";position:absolute;inset:-22px;border-radius:50%;background:radial-gradient(closest-side,rgba(232,118,90,.34),rgba(232,118,90,0));transform:translateY(16px);animation:cxiGlow .9s ease-out .05s both}
@keyframes cxiGlow{from{opacity:0}to{opacity:1}}
@keyframes cxiRing{0%{opacity:.75;transform:scale(1)}100%{opacity:0;transform:scale(2.6)}}
@keyframes cxiFloat{0%,100%{translate:0 0;rotate:0deg}25%{translate:0 -3px;rotate:2deg}50%{translate:0 -6px;rotate:0deg}75%{translate:0 -3px;rotate:-2deg}}
#cxIntro .cxi-logo{position:relative;display:block;width:132px;height:132px;border-radius:30px;animation:cxiPop .9s cubic-bezier(.34,1.45,.64,1) .05s both}
#cxIntro .cxi-name{font-family:"Inter","Avenir Next","Segoe UI",system-ui,sans-serif;font-weight:800;font-size:58px;letter-spacing:-.045em;line-height:.95;color:#EDEBF7!important;display:flex}
#cxIntro .cxi-name span{display:inline-block;animation:cxiRise .7s cubic-bezier(.2,1.4,.4,1) both;animation-delay:calc(.32s + var(--i) * .06s)}
@keyframes cxiPop{from{opacity:0;transform:scale(.15) rotate(-30deg)}to{opacity:1;transform:none}}
@keyframes cxiRise{from{opacity:0;transform:translateY(22px) scale(.9)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){#cxIntro *{animation:none!important}}
/* même fond que la suite (uni + grain), sans lueur derrière le logo */
#cxIntro,:root:not([data-theme="light"]) #cxIntro,:root[data-theme="dark"] #cxIntro{background:#1D1C29!important}#cxIntro .cxi-w::before{display:none}
html[data-theme="light"] #cxIntro{background:#F6F5FB!important}@media (prefers-color-scheme: light){html:not([data-theme="dark"]) #cxIntro{background:#F6F5FB!important}}
#cxGate .cx-card{animation:cxCardIn .5s cubic-bezier(.2,.9,.3,1) both}
@keyframes cxCardIn{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
</style>"""
INTRO_HTML = """<div id="cxIntro" aria-hidden="true"><div class="cxi-c"><div class="cxi-w"><i></i><i></i><img class="cxi-logo" src="icon-192.png" alt=""></div><div class="cxi-name"><span style="--i:0">C</span><span style="--i:1">o</span><span style="--i:2">c</span><span style="--i:3">o</span><span style="--i:4">o</span><span style="--i:5">n</span></div></div></div>
<script>(function(){try{var la=localStorage.getItem("cocoon.auth")||sessionStorage.getItem("cocoon.auth");if(la&&!/[?&#](join|invite|code)=/.test(location.href)){var ce=document.getElementById("cxIntro");if(ce)ce.remove();}}catch(_){}var T=performance.now(),done=false;window.cxIntroOut=function(fast){if(done)return;done=true;var el=document.getElementById("cxIntro");if(!el)return;if(fast){try{el.animate([{opacity:1},{opacity:0}],{duration:280,easing:"ease-out",fill:"forwards"}).onfinish=function(){el.remove();};}catch(_){el.remove();}return;}var wait=Math.max(0,1250-(performance.now()-T));setTimeout(function(){var c=el.querySelector(".cxi-c");try{c.animate([{opacity:1,transform:"none"},{opacity:0,transform:"translateY(-26px) scale(.94)"}],{duration:420,easing:"cubic-bezier(.4,0,.2,1)",fill:"forwards"});el.animate([{opacity:1},{opacity:0}],{duration:460,delay:120,easing:"ease-out",fill:"forwards"}).onfinish=function(){el.remove();};}catch(_){el.remove();}},wait);};setTimeout(function(){window.cxIntroOut();},9000);})();</script>"""
ACCOUNT_CSS = """<style>
.cx-acc{display:grid;gap:12px;background:var(--sunk);border:0;border-radius:20px;padding:14px 16px}
.cx-acc>.cx-sw+.cx-sw,.cx-acc>.cx-row2+.cx-sw,.cx-acc>.cx-sw+.cx-row2{border-top:1px solid var(--line);padding-top:12px}
.view[data-view="moi"] .set-row.cx-nc{cursor:default}.view[data-view="moi"] .set-row.cx-nc::after{display:none}
.view[data-view="moi"] .set-row.cx-nc .t{flex:none}.cx-acc2 .cx-v{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:right}
p.cx-ver{text-align:center;margin:14px 0 0}
.cx-row{display:grid;gap:4px}.cx-k{font-size:13px;color:var(--muted);font-weight:600}.cx-v{font-size:15.5px;word-break:break-all}
.cx-btns{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}.cx-out{justify-self:start}.cx-ver{font-size:12px;color:var(--muted)}
.cx-p{margin:0;font-size:14.5px;line-height:1.45;color:var(--muted)}.cx-p b{color:var(--ink)}.cx-warn{color:#B5482F}.cx-msg2{color:var(--ink);font-weight:600}
.cx-notif .btn{justify-self:start}
.cx-sw{display:flex;align-items:center;gap:12px;cursor:pointer}
.cx-sw span{flex:1;display:grid;gap:2px}.cx-sw b{font-size:15px}.cx-sw small{font-size:12.5px;color:var(--muted);line-height:1.35}
.cx-sw input{position:absolute;opacity:0;width:1px;height:1px}
.cx-sw i{flex:none;width:46px;height:28px;border-radius:99px;background:var(--line);position:relative;transition:background .2s}
.cx-sw i::after{content:"";position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25);transition:transform .2s cubic-bezier(.3,.8,.4,1)}
.cx-sw input:checked+i{background:#34C759}.cx-sw input:checked+i::after{transform:translateX(18px)}
.cx-sw input:focus-visible+i{outline:2px solid var(--ink);outline-offset:2px}
.cx-row2{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:14.5px;font-weight:600;padding-left:2px}
.cx-ask-bg{position:fixed;inset:0;z-index:2147483000;background:rgba(28,27,46,.38);opacity:0;transition:opacity .35s ease}
.cx-ask-bg.on{opacity:1}
.cx-ask{position:fixed;left:50%;bottom:calc(14px + env(safe-area-inset-bottom,0px));width:min(440px,calc(100% - 24px));z-index:2147483001;background:var(--surface);color:var(--ink);border-radius:26px;padding:22px 20px 14px;box-shadow:0 20px 60px rgba(0,0,0,.25);display:grid;gap:10px;text-align:center;transform:translate(-50%,calc(100% + 40px));transition:transform .42s cubic-bezier(.2,.9,.3,1)}
.cx-ask.on{transform:translate(-50%,0)}
.cx-ask-ic{width:58px;height:58px;margin:0 auto 2px;border-radius:18px;background:#FFE7A6;color:#1C1B2E;display:grid;place-items:center}
.cx-ask h2{margin:0;font-size:22px;font-weight:800;letter-spacing:-.02em}
.cx-ask ul{margin:2px 0 0;padding:0;list-style:none;display:grid;gap:7px;text-align:left}
.cx-ask li{font-size:14.5px;line-height:1.4;color:var(--muted);padding-left:24px;position:relative}
.cx-ask li b{color:var(--ink)}
.cx-ask li::before{content:"";position:absolute;left:4px;top:.45em;width:9px;height:9px;border-radius:50%;background:#FFC94A}
.cx-ask-s{margin:2px 0 4px;font-size:13px;color:var(--muted)}
.cx-ask-m{margin:0;font-size:13.5px;color:#B5482F}
.cx-ask .cx-ask-ok{width:100%;padding:14px;font-size:16px}
.cx-ask-no{border:0;background:none;font:inherit;font-weight:600;font-size:14.5px;color:var(--muted);padding:10px;cursor:pointer}
@media (prefers-reduced-motion:reduce){.cx-ask,.cx-ask-bg{transition:none}}
.cx-row2 select{font:inherit;font-size:15px;padding:7px 10px;border-radius:12px;border:0;background:var(--surface);color:var(--ink)}
</style>"""

INTRO = 1
import datetime as _dt
BUILD = (_dt.datetime.utcnow()+_dt.timedelta(hours=2)).strftime("%d/%m %H:%M")
head = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#1D1C29" id="cxTc"><script>(function(){{var r=document.documentElement,m=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)");function u(){{var t=document.getElementById("cxTc");if(!t)return;var d=r.dataset.theme==="dark"||(r.dataset.theme!=="light"&&m&&m.matches);t.content=d?"#1D1C29":"#F6F5FB";}}try{{new MutationObserver(u).observe(r,{{attributes:true,attributeFilter:["data-theme"]}});m&&m.addEventListener&&m.addEventListener("change",u);document.addEventListener("DOMContentLoaded",u);}}catch(e){{}}u();}})()</script>
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Cocoon">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="description" content="Cocoon, le carnet partagé de la maison : tâches, courses, papiers, budget.">
<script>try{{var _t=localStorage.getItem("cocoon.theme");if(!localStorage.getItem("cocoon.themeD")){{localStorage.setItem("cocoon.themeD","1");if(!_t||_t==="auto"){{_t="dark";localStorage.setItem("cocoon.theme","dark");}}}}document.documentElement.dataset.theme=_t==="auto"?(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"):_t==="light"?"light":"dark";if(_t==="auto")document.documentElement.dataset.auto="1";}}catch(e){{document.documentElement.dataset.theme="dark";}}</script>
{INTRO_CSS}
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
{SPLASH_LINKS}<link rel="icon" type="image/png" href="icon-192.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,300..900&display=swap">
<script>window.COCOON_BUILD="{BUILD}";</script>
<script src="config.js"></script>
<script id="sbjs" async src="{SUPABASE_JS}"></script>
<script src="cocoon-runtime.js"></script>
{ACCOUNT_CSS}
</head>
<body>
{INTRO_HTML}
"""
html = head + s + ACCOUNT_JS + "\n</body>\n</html>\n"

# ---- Allègement : JS et CSS compactés (espaces, commentaires, syntaxe) avec esbuild s'il est disponible ----
def _esbuild():
    import shutil as _sh
    for c in [os.environ.get("ESBUILD"), _sh.which("esbuild"), os.path.join(HERE, "node_modules", ".bin", "esbuild"), "/opt/npm-tools/node_modules/esbuild/bin/esbuild"]:
        if c and os.path.exists(c): return c
    return None
ESB = _esbuild()
if ESB and os.environ.get("NO_MINIFY") != "1":
    import subprocess as _sp
    def _min(code, loader):
        args = [ESB, "--loader=" + loader, "--charset=utf8", "--log-level=error"] + (["--minify"] if loader == "css" else ["--minify-whitespace", "--minify-syntax", "--minify-identifiers"])
        r = _sp.run(args, input=code.encode("utf-8"), capture_output=True)
        if r.returncode != 0: print("  (non compacté :", r.stderr.decode()[:200], ")"); return code
        out = r.stdout.decode("utf-8").strip()
        return out
    before = len(html)
    def _js(m):
        attrs, code = m.group(1), m.group(2)
        if "src=" in attrs or ("type=" in attrs and "javascript" not in attrs) or len(code) < 400: return m.group(0)
        return "<script" + attrs + ">" + _min(code, "js") + "</script>"
    def _css(m):
        if len(m.group(2)) < 400: return m.group(0)
        return "<style" + m.group(1) + ">" + _min(m.group(2), "css") + "</style>"
    html = re.sub(r"<script([^>]*)>(.*?)</script>", _js, html, flags=re.S)
    html = re.sub(r"<style([^>]*)>(.*?)</style>", _css, html, flags=re.S)
    print(f"  compacté : {before//1024} Ko → {len(html)//1024} Ko")
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
shutil.copy(os.path.join(HERE, "src", "cocoon-runtime.js"), os.path.join(OUT, "cocoon-runtime.js"))
shutil.copy(os.path.join(HERE, "src", "sw.js"), os.path.join(OUT, "sw.js"))
# Visionneuse PDF (pdf.js, Apache 2.0) servie avec l'app : pas de dépendance à un CDN
if os.path.isdir(os.path.join(HERE, "src", "pdfjs")):
    shutil.copytree(os.path.join(HERE, "src", "pdfjs"), os.path.join(OUT, "pdfjs"), dirs_exist_ok=True)
if not os.path.exists(os.path.join(OUT, "config.js")):
    shutil.copy(os.path.join(HERE, "src", "config.example.js"), os.path.join(OUT, "config.js"))
open(os.path.join(OUT, ".nojekyll"), "w").close()
print("OK →", OUT, f"({len(html)//1024} Ko)")
