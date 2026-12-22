/* Habillage « app iPhone » pour les captures (comme dans l'app Capacitor) : barre du haut avec boutons ronds en verre (retour, +) et titre, barre d'accueil iOS.
   (22 déc.) plus de barre d'onglets d'iOS : la barre de Cocoony de l'app suffit. window.__ios() */
(function(){
  const css=document.createElement("style"); css.textContent=`
  /* verre Liquid Glass d'iOS 26 : matière claire et translucide, reflet net en haut, bord qui réfracte la lumière (épaisseur),
     légère ombre de contact ; le contenu derrière est flouté et saturé */
  .ios-glass{position:relative;isolation:isolate;
    background:linear-gradient(180deg,rgba(255,255,255,.62) 0%,rgba(255,255,255,.34) 48%,rgba(255,255,255,.5) 100%);
    -webkit-backdrop-filter:blur(14px) saturate(2.1) brightness(1.06);backdrop-filter:blur(14px) saturate(2.1) brightness(1.06);
    box-shadow:inset 0 1.5px 1px rgba(255,255,255,.98),inset 0 -1.5px 1.5px rgba(255,255,255,.7),inset 1px 0 1px rgba(255,255,255,.45),inset -1px 0 1px rgba(255,255,255,.45),
      inset 0 -6px 10px -6px rgba(28,27,46,.10),0 0 0 .6px rgba(28,27,46,.07),0 6px 18px rgba(28,27,46,.13),0 1px 3px rgba(28,27,46,.08)}
  .ios-glass::before{content:"";position:absolute;inset:1.5px;border-radius:inherit;z-index:-1;pointer-events:none;
    background:radial-gradient(120% 70% at 30% 0%,rgba(255,255,255,.75),rgba(255,255,255,0) 60%),radial-gradient(90% 60% at 70% 110%,rgba(255,255,255,.35),rgba(255,255,255,0) 70%)}
  #iosHome{position:fixed;left:50%;bottom:8px;width:140px;height:5px;margin-left:-70px;border-radius:9px;background:#1C1B2E;z-index:10000}
  #iosTop{position:fixed;left:0;right:0;z-index:9998;display:flex;align-items:center;justify-content:space-between;padding:0 16px;pointer-events:none}
  #iosTop .b{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;color:#1C1B2E}
  #iosTop .b svg{width:20px;height:20px;position:relative}
  /* « + » : verre teinté jaune (prominentGlass), même reflet et même bord lumineux */
  #iosTop .b.pro{background:linear-gradient(180deg,rgba(255,214,110,.96) 0%,rgba(255,196,60,.88) 55%,rgba(255,206,90,.95) 100%);
    box-shadow:inset 0 1.5px 1px rgba(255,255,255,.95),inset 0 -1.5px 1.5px rgba(255,240,200,.85),inset 1px 0 1px rgba(255,255,255,.5),inset -1px 0 1px rgba(255,255,255,.5),
      inset 0 -6px 10px -6px rgba(150,90,0,.25),0 0 0 .6px rgba(150,90,0,.12),0 6px 18px rgba(232,160,0,.32),0 1px 3px rgba(28,27,46,.08)}
  #iosTop .acts{display:flex;gap:10px}
  #iosTop b{position:absolute;left:50%;transform:translateX(-50%);font:700 21px/1 -apple-system,"SF Pro Display","Bricolage Grotesque",sans-serif;color:#1C1B2E;white-space:nowrap}
  #iosTop .sp{width:44px}`;
  document.head.append(css);
  const I={
    back:'<svg viewBox="0 0 24 24"><path d="M15 4.5 7.5 12l7.5 7.5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    plus:'<svg viewBox="0 0 24 24"><path d="M12 4.5v15M4.5 12h15" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>',
    cal:'<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15.5" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3.5 10h17M8 3v4M16 3v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'};
  window.__ios=function(){
    document.documentElement.classList.add("native-tabs");
    document.querySelectorAll("#iosHome,#iosTop").forEach(e=>e.remove());
    const h=document.createElement("div"); h.id="iosHome"; document.body.append(h);
    /* barre du haut d'une rubrique : la barre web (cachée en mode natif) donne la position, le titre et s'il y a un « + » */
    const bar=document.querySelector(".view:not([hidden]) .hub-bar");
    /* comme l'app (sync → NT.topbar) : position = offsetTop de la barre web (sans les animations d'arrivée), retour en verre,
       « sync » = calendrier en verre, « + » = verre jaune (prominentGlass), titre en 21 pt gras */
    if(bar){ let y=0; for(let n=bar;n;n=n.offsetParent) y+=n.offsetTop; y-=scrollY;
      const tt=(bar.querySelector(".hb-title")||{}).textContent||"", back=!!bar.querySelector(".hub-back,.pg-back");
      const acts=(bar.querySelector(".hub-sync")?'<span class="b ios-glass">'+I.cal+'</span>':"")+(bar.querySelector(".hub-add")?'<span class="b ios-glass pro">'+I.plus+'</span>':"");
      const top=document.createElement("div"); top.id="iosTop"; top.style.top=Math.round(y+Math.max(0,(bar.offsetHeight-44)/2))+"px"; top.style.height="44px";
      top.innerHTML=(back?'<span class="b ios-glass">'+I.back+'</span>':'<span class="sp"></span>')+'<b>'+tt+'</b><span class="acts">'+(acts||'<span class="sp"></span>')+'</span>'; document.body.append(top); }
  };
})();
