/* Aperçu simulateur : remplit la démo toute seule puis passe d'un écran à l'autre (le workflow fait une capture toutes les 3 s) */
(async function(){
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s);
  const vis = (e) => !!(e && e.offsetParent !== null);
  async function until(fn, ms) { const t = Date.now(); while (Date.now() - t < (ms || 8000)) { const v = fn(); if (v) return v; await wait(150); } return null; }
  async function click(sel) { const e = await until(() => { const x = $(sel); return vis(x) ? x : null; }); if (e) e.click(); await wait(350); return !!e; }
  async function opt(txt) { const e = await until(() => [...document.querySelectorAll(".opt")].find((x) => vis(x) && x.textContent.includes(txt))); if (e) e.click(); await wait(250); return !!e; }
  async function fill(sel, v) { const e = await until(() => { const x = $(sel); return vis(x) ? x : null; }); if (!e) return; e.focus(); e.value = v; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); e.blur(); await wait(200); }
  const next = () => click("#wzNext");
  window.__noTour = 1;
  await wait(1500);
  if (!(await click("#spGo"))) return;
  await fill("#wzNom", "Nours"); await next();
  await click("#wqAdP"); await fill("#wzPart", "Emma"); await next();
  await opt("Pas d"); await next();
  await opt("Appartement"); await opt("Locataire"); await next();
  await next(); await opt("Aucun"); await next();
  for (let k = 0; k < 10; k++) { if ([...document.querySelectorAll(".opt")].some((x) => vis(x) && x.textContent.includes("rater un colis"))) break; await next(); }
  await opt("rater un colis"); await next(); await next();
  await wait(4500);
  await fill("#fiNom", "Angel"); await fill("#fiNaissance", "1990-05-04"); await click("#fiSave");
  await wait(7000);
  await click(".cgu-ck"); await click(".cgu .btn.big");
  await wait(1500); await click(".wb-go");
  await wait(1500);
  for (let k = 0; k < 6; k++) { const b = $(".tour-card .btn.ghost"); if (vis(b)) b.click(); const n = $(".cx-ask-no"); if (vis(n)) n.click(); const x = $("#recapPage .rcx-x"); if (vis(x)) x.click(); await wait(500); }
  const tab = (t) => { const b = document.querySelector('#tabs .tab[data-tab="' + t + '"]'); if (b) b.click(); };
  const app = (v) => { const t = document.querySelector('.hz-t[data-go="' + v + '"]'); if (t) t.click(); };
  const back = () => { const bk = document.querySelector('.view:not([hidden]) .hub-back'); if (bk) bk.click(); };
  await wait(5000);                     // accueil
  app("agenda"); await wait(4000);      // le calendrier
  window.scrollTo({ top: 260, behavior: "smooth" }); await wait(3500); window.scrollTo({ top: 0 });
  back(); await wait(1500);
  app("documents"); await wait(4000); back(); await wait(1500);
  const me = $("#famMe"); if (me) me.click(); await wait(5000);   // Moi
  tab("accueil"); await wait(3000);
  // la barre de Cocoony (22 déc.) : tout se passe sur place
  $("#cbX").click(); await wait(1500); const q = $("#secQ"); q.value = "Pain, lait, œufs"; q.dispatchEvent(new Event("input")); await wait(2000); $("#secAsk .sec-go").click(); await wait(5000);
  $("#cbX").click(); await wait(1500);
  document.documentElement.dataset.theme = "light"; await wait(5000);
})();
