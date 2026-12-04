/* Adal Baspana · shared helpers for the public page and the specialist page. No dependencies. */
(function () {
  const A = (window.AB = {});
  /* a page always opens at the top: no restored scroll on reload, no jump to an old #section left in the address */
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  const keep = /^#item=/.test(location.hash);                     // the specialist's link from a Telegram notice
  if (location.hash && !keep) history.replaceState(null, "", location.pathname + location.search);
  const toTop = () => { if (!keep) window.scrollTo({ top: 0, left: 0, behavior: "instant" }); };
  toTop();
  addEventListener("DOMContentLoaded", toTop);
  addEventListener("load", () => setTimeout(toTop, 0));
  addEventListener("pageshow", (e) => { if (e.persisted) toTop(); });
  /* menu links scroll to their section without writing #section into the address */
  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || e.defaultPrevented || a.getAttribute("href") === "#") return;
    const target = document.getElementById(a.getAttribute("href").slice(1));
    if (!target) return;
    e.preventDefault();
    target.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  A.$ = (id) => document.getElementById(id);
  A.esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  A.token = "";
  A.api = async (path, opts = {}) => {
    const headers = { ...(opts.body && typeof opts.body === "string" ? { "Content-Type": "application/json" } : {}), ...(A.token ? { "X-Token": A.token } : {}), ...(opts.headers || {}) };
    const res = await fetch(path, { ...opts, headers });
    const renewed = res.headers.get("X-Token-Refresh");      // sliding session: keep the newest token
    if (renewed && A.token) A.token = renewed;
    const type = res.headers.get("Content-Type") || "";
    const data = type.includes("json") ? await res.json() : await res.text();
    if (!res.ok) throw Object.assign(new Error((data && data.error) || res.statusText), { status: res.status, data });
    return data;
  };
  A.post = (path, body) => A.api(path, { method: "POST", body: JSON.stringify(body) });

  /* highlight exact quotes inside an escaped text */
  A.annotate = (text, quotes) => {
    let html = A.esc(text);
    [...new Set(quotes || [])].filter((q) => q && q.length > 2).sort((a, b) => b.length - a.length).forEach((q) => {
      const e = A.esc(q);
      if (html.includes(e)) html = html.split(e).join('<mark class="q">' + e + "</mark>");
    });
    return html.replace(/\n/g, "<br>");
  };

  let toastTimer = 0;
  A.toast = (msg) => {
    const t = A.$("toast");
    if (!t) return;
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (t.hidden = true), 6000);
  };

  A.RISK = { red: "red", yellow: "yel", green: "grn", insufficient_data: "gray", not_applicable: "gray" };
  /* open satellite pictures of the plot (Sentinel-2, one median picture per autumn) with the result in one sentence */
  A.sat = (s) => !s ? "" : '<div class="sat"><p class="sub-h">🛰 ' + A.esc(s.heading) + '</p><div class="sat-row">' +
    s.images.map((i) => '<figure><span class="sat-img"><img src="' + A.esc(i.src) + '" alt="' + A.esc(String(i.year)) + '" width="128" height="128" loading="lazy"></span><figcaption>' + A.esc(String(i.year)) + "</figcaption></figure>").join("") +
    '</div><p class="sat-v ' + ({ changed: "red", same: "grn", unclear: "yel" }[s.verdict] || "") + '">' + A.esc(s.text) + '</p><p class="small sat-h">' + A.esc(s.history || "") + '</p><p class="mute small">▢ ' + A.esc(s.frame || "") + "</p>" +
    (s.map ? '<p class="small"><a class="link ext" target="_blank" rel="noopener" href="' + A.esc(s.map.url) + '">' + A.esc(s.map.label) + "</a></p>" : "") +
    '<p class="mute small">' + A.esc(s.note) + "</p></div>";

  /* chat blocks from /api/chat */
  A.blocks = (blocks, t) =>
    (blocks || []).map((b) => {
      const src = (items) => '<div class="srcs">' + items.map((s) => '<a class="link ext" target="_blank" rel="noopener" href="' + A.esc(s.url) + '">' + A.esc(s.label) + "</a>").join("") + "</div>";
      switch (b.type) {
        case "heading": return '<p class="bh">' + A.esc(b.text) + "</p>";
        case "text": return "<p>" + A.esc(b.text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>") + "</p>";
        case "quote": return '<blockquote>' + A.esc(b.text) + "</blockquote>";
        case "list": return "<ul>" + b.items.map((i) => "<li>" + A.esc(i) + "</li>").join("") + "</ul>";
        case "checklist": return '<p class="bh">' + A.esc(b.title) + "</p><ul class=\"tick\">" + b.items.map((i) => "<li>" + A.esc(i) + "</li>").join("") + "</ul>" + (b.links && b.links.length ? src(b.links) : "");
        case "sources": return b.items && b.items.length ? src(b.items) : "";
        case "callout": return '<p class="call">' + A.esc(b.text || b.title || "") + "</p>";
        case "table": return '<div class="tw"><table>' + b.rows.map((r) => "<tr>" + r.map((c) => "<td>" + A.esc(c) + "</td>").join("") + "</tr>").join("") + "</table></div>";
        case "actions": return '<div class="acts">' + b.items.map((a) => '<a class="btn sm" href="' + A.esc(a.href) + '" target="_blank" rel="noopener">' + A.esc(a.label) + "</a>").join("") + "</div>";
        case "verdict":
          return '<div class="mini"><span class="pill ' + (A.RISK[b.risk] || "gray") + '">' + A.esc(b.sub) + "</span> <b>" + A.esc(b.title) + "</b><p>" + A.esc(b.explain) + "</p>" +
            (b.quotes && b.quotes.length ? '<p class="mute small">' + A.esc(t ? t.quotes : "") + " «" + b.quotes.map(A.esc).join("», «") + "»</p>" : "") + "</div>";
        default: return "";
      }
    }).join("");

  /* wireframe blocks of flats rising over the hairline grid (canvas, no assets) */
  A.skyline = (canvas, opts = {}) => {
    const ctx = canvas.getContext("2d");
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const towers = opts.towers || [[-3, 0, 3], [-2, 0, 5], [-1, 0, 8], [0, 0, 6], [1, 0, 11], [2, 0, 7], [-2, 1, 4], [-1, 1, 6], [0, 1, 9], [1, 1, 5], [0, -1, 4], [1, -1, 3], [2, 1, 3]];
    let start = 0;
    const draw = (now) => {
      if (!start) start = now;
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (canvas.width !== w * dpr) { canvas.width = w * dpr; canvas.height = h * dpr; }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const s = Math.min(w / 12, 38), cx = w / 2, base = h - 2;
      const p = reduce ? 1 : Math.min(1, (now - start) / 1600);
      const ease = 1 - Math.pow(1 - p, 3);
      const iso = (x, y, z) => [cx + (x - y) * s * 0.87, base - (x + y) * s * 0.5 - z * s * 0.42];
      const sorted = [...towers].sort((a, b) => (b[0] + b[1]) - (a[0] + a[1]));
      sorted.forEach(([x, y, hgt], i) => {
        const z = Math.max(0.3, hgt * Math.min(1, ease * 1.15 - i * 0.02));
        const P = (dx, dy, dz) => iso(x + dx, y + dy, dz);
        const faces = [[P(0, 0, z), P(1, 0, z), P(1, 1, z), P(0, 1, z)], [P(0, 0, 0), P(1, 0, 0), P(1, 0, z), P(0, 0, z)], [P(0, 0, 0), P(0, 1, 0), P(0, 1, z), P(0, 0, z)]];
        faces.forEach((f, k) => {
          ctx.beginPath(); f.forEach(([a, b], j) => (j ? ctx.lineTo(a, b) : ctx.moveTo(a, b))); ctx.closePath();
          ctx.fillStyle = k === 0 ? "#141417" : k === 1 ? "#0f0f11" : "#0c0c0e";
          ctx.fill();
          ctx.strokeStyle = opts.highlight === i ? "rgba(255,154,46,.9)" : "rgba(235,235,240,.55)";
          ctx.lineWidth = 1;
          ctx.stroke();
        });
        for (let f = 1; f < z; f++) {           // floor lines on the two visible walls
          const a = P(0, 0, f), b = P(1, 0, f), c = P(0, 1, f);
          ctx.beginPath(); ctx.moveTo(...c); ctx.lineTo(...a); ctx.lineTo(...b);
          ctx.strokeStyle = "rgba(235,235,240,.12)"; ctx.stroke();
        }
      });
      if (p < 1) requestAnimationFrame(draw);
    };
    const settle = () => { start = performance.now() - 5000; draw(performance.now()); };
    settle();                                   // the finished drawing is there at once, even if animation frames never run
    if (!reduce) { start = 0; requestAnimationFrame(draw); }
    addEventListener("resize", settle);
  };

  /* stored timestamps are UTC; people in Aktau read them in Aktau time (UTC+5) */
  A.localTime = (iso, withSeconds) => {
    const d = new Date(iso);
    if (!iso || isNaN(d)) return iso || "";
    const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Aqtau", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false })
      .formatToParts(d).map((x) => [x.type, x.value]));
    return p.year + "-" + p.month + "-" + p.day + " " + p.hour + ":" + p.minute + (withSeconds ? ":" + p.second : "");
  };
  A.fmtDate = (iso, lang) => {
    if (!iso) return "—";
    const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso);
    return isNaN(d) ? iso : d.toLocaleDateString(lang === "kk" ? "kk-KZ" : "ru-RU", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Aqtau" });
  };
})();
