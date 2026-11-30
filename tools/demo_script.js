/* Choreography of the demo video, in step with docs/VOICEOVER_RU.txt. window.__demo(t) is called for every frame (t in seconds).
   S holds the start of each voice-over paragraph: after the voice track is made, these numbers are set from its pauses. */
(() => {
  const S = window.__DEMO_S || { problem: 0, check: 17.4, kazakh: 40.5, guide: 43.3, registry: 57.2, assistant: 64.1, specialist: 78.7, evidence: 99.3, end: 112.5 };
  const css = document.createElement("style");
  css.textContent = "html{scroll-behavior:auto!important}*{transition:none!important}";
  document.head.appendChild(css);
  const $ = (s) => document.querySelector(s);
  const cur = document.createElement("div");
  cur.style.cssText = "position:fixed;z-index:99999;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:rgba(255,154,46,.22);border:2.5px solid #ff9a2e;box-shadow:0 0 16px rgba(255,154,46,.5);pointer-events:none;left:720px;top:450px";
  document.body.appendChild(cur);
  let cx = 720, cy = 450;
  const done = new Set(), starts = {};
  const ease = (k) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
  const prog = (t, t0, t1) => ease(Math.min(1, Math.max(0, (t - t0) / (t1 - t0))));
  const once = (key, fn) => { if (!done.has(key)) { done.add(key); fn(); } };
  const el = (sel) => (typeof sel === "string" ? $(sel) : sel);
  const center = (sel) => { const e = el(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + Math.min(r.width / 2, 160), r.top + Math.min(r.height / 2, 40)]; };
  function move(key, sel, t, t0, t1) {
    if (t < t0) return;
    if (!starts[key]) { const p = center(sel); if (!p) return; starts[key] = [cx, cy, p]; }
    const [x0, y0, p] = starts[key], k = prog(t, t0, t1);
    cx = x0 + (p[0] - x0) * k; cy = y0 + (p[1] - y0) * k;
    cur.style.left = cx + "px"; cur.style.top = cy + "px";
  }
  function click(key, sel, t, at) {
    if (t < at) return;
    once(key, () => { const e = el(sel); cur.style.background = "rgba(255,154,46,.7)"; setTimeout(() => (cur.style.background = "rgba(255,154,46,.22)"), 260); if (e) e.click(); });
  }
  const top = (sel, pad = 90) => () => { const e = el(sel); return e ? e.getBoundingClientRect().top + window.scrollY - pad : window.scrollY; };
  function scroll(key, y, t, t0, t1) {
    if (t < t0 || t > t1 + 0.3) return;
    if (starts[key] === undefined) starts[key] = [window.scrollY, typeof y === "function" ? y() : y];
    const [from, to] = starts[key];
    window.scrollTo(0, from + (to - from) * prog(t, t0, t1));
  }
  function inner(key, box, y, t, t0, t1) {           // scroll inside a panel (chat messages, quoted text)
    const e = el(box); if (!e || t < t0 || t > t1 + 0.3) return;
    if (starts[key] === undefined) starts[key] = e.scrollTop;
    e.scrollTop = starts[key] + ((typeof y === "function" ? y() : y) - starts[key]) * prog(t, t0, t1);
  }
  function type(key, sel, text, t, t0, t1) {
    if (t < t0) return;
    const e = el(sel); if (!e) return;
    e.value = [...text].slice(0, Math.round([...text].length * Math.min(1, (t - t0) / (t1 - t0)))).join("");
  }
  const QUESTION = "мне застройшик гаворит дай задаток 300к и квартира твоя, это нормально?";
  const NOTICE = "В социальных сетях выявлены факты продажи квартир в недостроенных жилых комплексах «Centrium», «SK Towers», «Ырыс», «Batys Park», «Noya», «ESG Plaza» и «Taras». Приняты меры по статье 320 КоАП в связи с отсутствием разрешения.";

  const home = !location.pathname.includes("specialist");
  window.__demo = (t) => {
    if (home) {
      // problem: hero with the official 13
      move("p1", ".big", t, S.problem + 3, S.problem + 6);
      // check a real post
      scroll("c0", top("#check"), t, S.check, S.check + 2);
      move("c1", "#ex", t, S.check + 2, S.check + 4); click("c2", "#ex", t, S.check + 4.3);
      move("c3", "#result .res-head", t, S.check + 6, S.check + 8);
      move("c4", "#result mark.q", t, S.check + 10, S.check + 12);
      scroll("c5", top("#result .law", 260), t, S.check + 14, S.check + 17);
      move("c6", "#result .ask li", t, S.check + 17, S.check + 19);
      // Kazakh
      scroll("k0", 0, t, S.kazakh - 3.4, S.kazakh - 2.8);
      move("k1", "[data-lang=kk]", t, S.kazakh - 3.4, S.kazakh - 2.7); click("k2", "[data-lang=kk]", t, S.kazakh - 2.5);
      scroll("k3", top("#check"), t, S.kazakh - 2.3, S.kazakh - 1.8); click("k4", "#ex", t, S.kazakh - 1.7);
      scroll("k5", top("#result .res-head", 200), t, S.kazakh + 0.2, S.kazakh + 1.2);
      // buyer's guide
      click("g0", "[data-lang=ru]", t, S.guide + 1.8);
      scroll("g1", top("#buy"), t, S.guide + 2, S.guide + 3.5); move("g2", "#avoid li", t, S.guide + 3, S.guide + 5);
      scroll("g3", top("#docs"), t, S.guide + 6, S.guide + 8);
      scroll("g4", top("#sources"), t, S.guide + 10, S.guide + 12); scroll("g5", top(".twocol"), t, S.guide + 12.5, S.guide + 14);
      // registry
      scroll("r1", top("#registry"), t, S.registry, S.registry + 2); move("r2", "[data-f=absent]", t, S.registry + 2.5, S.registry + 4);
      click("r3", "[data-f=absent]", t, S.registry + 4.3);
      // assistant in the side panel
      move("a1", "#fab", t, S.assistant, S.assistant + 1.5); click("a2", "#fab", t, S.assistant + 1.8);
      type("a3", "#msg", QUESTION, t, S.assistant + 2.2, S.assistant + 3.8);
      t >= S.assistant + 4 && once("a4", () => $("#chatForm").requestSubmit());
      inner("a5", "#msgs", () => $("#msgs").scrollHeight, t, S.assistant + 9, S.assistant + 13.5);
      // to the specialist page
      t >= S.specialist && once("go", () => { location.href = "specialist"; });
    } else {
      const T = t - S.specialist;
      type("l1", "#pin", "123", t, S.specialist + 1.5, S.specialist + 2.4);
      t >= S.specialist + 2.8 && once("l2", () => $("#loginForm").requestSubmit());
      move("s1", "#stats", t, S.specialist + 3.5, S.specialist + 5);
      move("s2", "[data-v=feed]", t, S.specialist + 5.5, S.specialist + 6.6); click("s3", "[data-v=feed]", t, S.specialist + 6.9);
      move("s4", "#feedRows tr", t, S.specialist + 7.3, S.specialist + 8.3); click("s5", "#feedRows tr", t, S.specialist + 8.5);
      click("s6", "#dclose", t, S.specialist + 10.5);
      move("s7", "[data-v=reg]", t, S.specialist + 10.8, S.specialist + 11.8); click("s8", "[data-v=reg]", t, S.specialist + 12);
      move("s9", "[data-v=notice]", t, S.specialist + 13.8, S.specialist + 14.6); click("s10", "[data-v=notice]", t, S.specialist + 14.8);
      type("s11", "#nText", NOTICE, t, S.specialist + 15, S.specialist + 16.6);
      t >= S.specialist + 16.7 && once("s12", () => { $("#nUrl").value = "https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru"; $("#nDate").value = "2026-09-02"; });
      move("s13", "#nGo", t, S.specialist + 16.8, S.specialist + 17.4); click("s14", "#nGo", t, S.specialist + 17.6);
      scroll("s15", top("#drafts", 260), t, S.specialist + 18.3, S.specialist + 20);
      // evidence: act, Solana, audit log
      click("e1", "[data-v=home]", t, S.evidence);
      scroll("e2", 0, t, S.evidence, S.evidence + 0.5);
      move("e3", "#anchorBtn", t, S.evidence + 2, S.evidence + 3.5); click("e4", "#anchorBtn", t, S.evidence + 4);
      move("e5", "#anchorOut", t, S.evidence + 5.5, S.evidence + 6.5);
      move("e6", "[data-v=log]", t, S.evidence + 7, S.evidence + 8); click("e7", "[data-v=log]", t, S.evidence + 8.3);
      move("e8", "#chain", t, S.evidence + 9, S.evidence + 10.5);
      // end: back to the overview
      click("z1", "[data-v=home]", t, S.end);
      return T;
    }
  };
})();
