/* Choreography of the 2-minute demo, in step with docs/VOICEOVER_RU.txt. window.__demo(t) is called for every frame. */
(() => {
  const css = document.createElement("style");
  css.textContent = "*,*::before,*::after{animation:none!important;transition:none!important}.rv,.view,.w{opacity:1!important;transform:none!important;filter:none!important}html{scroll-behavior:auto!important}";
  document.head.appendChild(css);
  const $ = (s) => document.querySelector(s);
  const cur = document.createElement("div");
  cur.style.cssText = "position:fixed;z-index:99999;width:28px;height:28px;margin:-14px 0 0 -14px;border-radius:50%;background:rgba(36,48,255,.18);border:2.5px solid #2430ff;box-shadow:0 4px 14px rgba(36,48,255,.35);pointer-events:none;left:900px;top:520px";
  document.body.appendChild(cur);
  let cx = 900, cy = 520;
  const done = new Set(), starts = {};
  const ease = (k) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
  const prog = (t, t0, t1) => ease(Math.min(1, Math.max(0, (t - t0) / (t1 - t0))));
  const once = (key, fn) => { if (!done.has(key)) { done.add(key); fn(); } };
  const center = (sel) => { const e = typeof sel === "string" ? $(sel) : sel; if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  function move(key, sel, t, t0, t1) {
    if (t < t0) return;
    if (!starts[key]) starts[key] = [cx, cy, center(sel)];
    const [x0, y0, p] = starts[key];
    if (!p) return;
    const k = prog(t, t0, t1);
    cx = x0 + (p[0] - x0) * k; cy = y0 + (p[1] - y0) * k;
    cur.style.left = cx + "px"; cur.style.top = cy + "px";
  }
  function click(key, sel, t, at) {
    if (t < at) return;
    once(key, () => { const e = typeof sel === "string" ? $(sel) : sel; cur.style.background = "rgba(36,48,255,.55)"; setTimeout(() => (cur.style.background = "rgba(36,48,255,.18)"), 250); if (e) e.click(); });
  }
  function scroll(key, y, t, t0, t1) {
    if (t < t0 || t > t1 + 0.2) return;
    if (starts[key] === undefined) starts[key] = window.scrollY;
    const target = typeof y === "function" ? y() : y;
    window.scrollTo(0, starts[key] + (target - starts[key]) * prog(t, t0, t1));
  }
  const top = (sel) => () => { const e = $(sel); return e ? e.getBoundingClientRect().top + window.scrollY - 90 : 0; };
  function type(key, sel, text, t, t0, t1) {
    if (t < t0) return;
    const e = $(sel); if (!e) return;
    const n = Math.round([...text].length * Math.min(1, (t - t0) / (t1 - t0)));
    e.value = [...text].slice(0, n).join("");
  }
  const AD = "ЖК Вымышленный Парк. Бронь 500 000 тг, рассрочка без процентов, количество квартир ограничено, звоните сейчас!";
  
  window.__demo = (t) => {
    // 0-14 problem: hero, registry pulse, back
    scroll("s1", top("#dist"), t, 2, 7);
    scroll("s2", 0, t, 9, 13);
    // 14-40 check a real post
    move("m1", "#x-ex", t, 14, 16.5); click("c1", "#x-ex", t, 17);
    scroll("s3", top(".xray"), t, 19, 22);
    move("m2", "#vres .verdict", t, 22, 24);
    move("m3", "#vres .annot mark", t, 27, 29.5);
    scroll("s4", () => top("#vres .annot")() - 40, t, 30, 33);
    move("m4", "#vres .chips", t, 33, 35);
    // 40-50 article 23
    scroll("s5", top("#xlist"), t, 40, 43); move("m5", "#xlist li", t, 43, 45.5);
    // 50-60 Kazakh
    move("m6", "#langseg button[data-l=kk]", t, 50, 52); click("c6", "#langseg button[data-l=kk]", t, 52.5);
    move("m7", "#x-ex", t, 53, 55); click("c7", "#x-ex", t, 55.5); scroll("s7", top(".xray"), t, 56, 59);
    // 60-75 complex not in registry
    click("c8", "#langseg button[data-l=ru]", t, 60.5);
    move("m8", "#vtext", t, 61, 62.5); type("ty", "#vtext", AD, t, 63, 67.5);
    move("m9", "#vgo", t, 67.5, 69); click("c9", "#vgo", t, 69.3);
    scroll("s9", top("#vres .callout"), t, 70.5, 73.5);
    // 75-85 registry
    scroll("s10", top("#grid"), t, 75, 78); move("m10", "#grid .card", t, 78, 79.5); click("c10", "#grid .card", t, 80);
    move("m11", "#xd", t, 82.5, 84); click("c11", "#xd", t, 84.6);
    // 85-105 specialist desk
    scroll("s12", 0, t, 85, 86.5); move("m12", "#r-s", t, 86.5, 88); click("c12", "#r-s", t, 88.3);
    type("pin", "#pin", "123", t, 89, 90); t >= 90.6 && once("login", () => $("#lform").requestSubmit());
    scroll("s13", top("#insight"), t, 93, 95.5); move("m13", "#insight .big", t, 95.5, 97);
    scroll("s14", top("#itbl"), t, 98, 100); move("m14", "#itbl tbody tr", t, 100, 101.5); click("c14", "#itbl tbody tr", t, 102);
    move("m15", "#xd", t, 104, 104.8); click("c15", "#xd", t, 105);
    // 105-118 evidence act, Solana, audit log
    scroll("s16", 0, t, 105.2, 106.5); move("m16", "#act", t, 105.5, 107); click("c16", "#act", t, 107.3);
    if (t >= 109 && t <= 113) { const f = $("#doc-f"); f && f.contentWindow && f.contentWindow.scrollTo(0, ((t - 109) / 4) * 1400); }
    move("m17", "#doc-x", t, 112.6, 113.3); click("c17", "#doc-x", t, 113.5);
    move("m18", "#chain", t, 113.7, 114.6); click("c18", "#chain", t, 114.9);
    scroll("s19", top("#audit"), t, 117, 119); move("m19", "#au-chain", t, 119, 120.3);
    // finale
    scroll("s20", 0, t, 121, 122.6);
  };
})();
