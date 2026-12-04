/* Static mode: a JavaScript port of the Python checker (adal/), so a plain static host serves the whole product with
   about 0.3 MB of data and no WebAssembly. Same rules, same registry, same texts: tools/parity_static.js compares both.
   Only requests to /api/ are answered here; network features (scanning, chain anchoring, the Alem Plus model) need a server. */
(() => {
  const isNode = typeof window === "undefined";
  const G = isNode ? globalThis : window;
  if (!isNode && !G.ADAL_STATIC) return;
  const realFetch = isNode ? null : G.fetch.bind(G);
  let D = null, R = null, ready = null;
  const TOKEN = "static-" + Math.random().toString(36).slice(2);
  const UPLOADS = [], AUDIT = [], QUEUE = new Map();

  /* ---------- data ---------- */
  function compile() {
    const rx = (s, f = "iu") => new RegExp(s, f);
    R = {
      rules: Object.fromEntries(Object.entries(D.re.rules).map(([k, v]) => [k, rx(v)])),
      chat: Object.fromEntries(Object.entries(D.re.chat).map(([k, v]) => [k, rx(v)])),
      knowledge: Object.fromEntries(Object.entries(D.re.knowledge).map(([k, v]) => [k, rx(v)])),
      markers: rx(D.re.markers), suffix: rx(D.re.suffix, "u"), phrase: rx(D.re.phrase, "u"), kazakh: rx(D.re.kazakh),
      perM2: rx(D.re.per_m2), monthly: rx(D.re.monthly), deposit: rx(D.re.deposit), neg: rx(D.re.neg),
      pm2: rx(D.re.pm2, "giu"), pm2kk: rx(D.re.pm2kk, "giu"), area: rx(D.re.area, "giu"), total: rx(D.re.total, "giu"), legal: rx(D.re.legal, "giu"), dform: rx(D.re.dform),
    };
  }
  async function load(fetcher) {
    if (!ready) ready = (fetcher || realFetch)("static_data.json" + (G.ADAL_V ? "?v=" + G.ADAL_V : "")).then((r) => r.json()).then((d) => { D = d; compile(); return d; });
    return ready;
  }

  /* ---------- helpers ---------- */
  const len = (s) => [...s].length;
  const trim = (s) => s.replace(/^\s+|\s+$/gu, "");
  const fmt = (s, map) => s.replace(/\{(\w+)\}/g, (m, k) => (k in map ? String(map[k]) : m));
  const today = () => { const d = new Date(); return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); };
  const firstUrl = (ref) => { const m = /https?:\/\/[^\s;)]+/.exec(ref || ""); return m ? m[0] : ""; };
  const rfind = (text, sub, end) => { const from = end - sub.length; return from < 0 ? -1 : text.lastIndexOf(sub, from); };

  /* ---------- match.py ---------- */
  function compact(text) {
    let s = [...text.toLowerCase()].map((c) => D.kk2ru[c] ?? c).join("");
    s = s.normalize("NFKD").replace(/\p{M}/gu, "").replace(/q/g, "k");
    return s.replace(/[^a-zа-я0-9]/g, "");
  }
  const validOn = (c, iso) => c.valid_from <= iso && (!c.valid_to || iso < c.valid_to);
  function matchComplex(text) {
    const hay = compact(text), hits = new Map();
    for (const c of D.registry) for (const n of c.names) { const k = compact(n); if (k.length >= 4 && hay.includes(k)) { hits.set(c.complex_id, [c, n]); break; } }
    if (hits.size === 1) { const [c, n] = [...hits.values()][0]; return { status: "matched", complex: c, confidence: 1.0, mention: n }; }
    if (hits.size > 1) return { status: "insufficient_data", complex: null, confidence: 0, mention: "ambiguous" };
    if (R.markers.test(text) || R.suffix.test(text)) return { status: "not_found", complex: null, confidence: 0, mention: "" };
    return { status: "insufficient_data", complex: null, confidence: 0, mention: "" };
  }

  /* ---------- extract.py (rules) ---------- */
  function lineAround(text, start, end) {
    let begin = Math.max(...["\n", ":", ";", "!"].map((ch) => rfind(text, ch, start))) + 1;
    const dot = rfind(text, ". ", start);
    begin = Math.max(begin, dot !== -1 ? dot + 2 : 0);
    const stops = ["\n", ";", "!"].map((ch) => text.indexOf(ch, end)).filter((i) => i !== -1);
    const d2 = text.indexOf(". ", end);
    if (d2 !== -1) stops.push(d2);
    const stop = stops.length ? Math.min(...stops) : text.length;
    return trim(text.slice(begin, stop));
  }
  function extractRules(text) {
    const found = {};
    for (const [flag, re] of Object.entries(R.rules)) {
      for (const m of text.matchAll(new RegExp(re.source, "giu"))) { const clause = lineAround(text, m.index, m.index + m[0].length); if (!R.neg.test(clause)) { found[flag] = clause; break; } }
    }
    return found;
  }

  /* ---------- risk.py ---------- */
  const SCHEMES = ["preliminary_contract", "early_booking", "direct_installment", "share_scheme"];
  function assess({ matchStatus, construction, basis, textFlags, developerMismatch = false, priceAnomaly = false }) {
    const matched = matchStatus === "matched";
    const scope = !matched ? "unknown" : construction === "completed" ? "completed" : ["building", "problem"].includes(construction) ? "pre_completion" : "unknown";
    const flags = new Set(textFlags);
    const done = (risk) => ({ flags: [...flags].sort(), risk, scope });
    if (priceAnomaly) flags.add("price_anomaly");
    if (matchStatus === "not_found") flags.add("unknown_object");
    if (matched && developerMismatch) flags.add("developer_mismatch");
    if (!matched) return done(priceAnomaly ? "yellow" : "insufficient_data");
    const independent = developerMismatch || priceAnomaly;
    if (scope === "completed") { flags.add("completed"); SCHEMES.forEach((f) => flags.delete(f)); return done(independent ? "yellow" : "not_applicable"); }
    const noPermit = scope === "pre_completion" && basis === "confirmed_absent";
    if (noPermit) flags.add("no_permit");
    const hasScheme = SCHEMES.some((f) => flags.has(f)), building = construction === "building";
    if (building && noPermit && hasScheme) return done("red");
    if (independent || noPermit || construction === "problem" || (building && hasScheme)) return done("yellow");
    if (scope === "unknown" || !["permit", "guarantee"].includes(basis)) return done("insufficient_data");
    return done("green");
  }

  /* ---------- signals.py ---------- */
  const num = (raw, th) => parseInt(raw.replace(/\D/g, ""), 10) * (th ? 1000 : 1);
  function pricePerM2(text) {
    const [lo, hi] = D.price_limits, found = [];
    for (const re of [R.pm2, R.pm2kk]) for (const m of text.matchAll(re)) { const v = num(m[1], m[2]); if (v >= lo && v <= hi) found.push([v, trim(m[0])]); }
    if (found.length) return found.reduce((a, b) => (b[0] < a[0] ? b : a));
    const areas = new Set([...text.matchAll(R.area)].map((m) => Math.round(parseFloat(m[1].replace(",", ".")) * 100) / 100));
    const totals = new Set(), quotes = [];
    for (const m of text.matchAll(R.total)) { const v = m[1] ? parseInt(m[1].replace(/\D/g, ""), 10) : Math.trunc(parseFloat(m[2].replace(",", ".")) * 1e6); if (v >= 1e6) { totals.add(v); quotes.push(trim(m[0])); } }
    if (areas.size !== 1 || totals.size !== 1) return null;
    const v = Math.round([...totals][0] / [...areas][0]);
    return v >= lo && v <= hi ? [v, quotes[0]] : null;
  }
  // Same as adal.signals.microdistrict_id: "мкрн 29а" -> "AKTAU-MKR-29A".
  const MKR = /(?:(?<![\p{L}\p{N}_])(\d{1,2})\s*-?\s*([абвг](?!\p{L}))?(?:-?(?:й|ый|ой))?\s*(?:мкр[\p{L}\p{N}_]*|микрорай[\p{L}\p{N}_]*)|(?:мкр[\p{L}\p{N}_]*|микрорай[\p{L}\p{N}_]*)\.?\s*№?\s*(\d{1,2})(?!\d)\s*-?\s*([абвг](?!\p{L}))?)/iu;
  function microdistrictId(address) {
    const m = MKR.exec(address || ""); if (!m) return null;
    const n = m[1] || m[3], l = (m[1] ? m[2] : m[4]) || "";
    return "AKTAU-MKR-" + parseInt(n, 10) + ({ а: "A", б: "B", в: "V", г: "G" }[l.toLowerCase()] || "");
  }
  // Brief: median over the 12 full months before the listing month, for the district when it has rows in that window, else the city; same as adal.signals.median_for.
  function medianFor(asOf, districtId) {
    const y = +asOf.slice(0, 4), mo = +asOf.slice(5, 7), last = mo > 1 ? [y, mo - 1] : [y - 1, 12], first = last[1] < 12 ? [last[0] - 1, last[1] + 1] : [last[0], 1];
    const f = (a) => `${String(a[0]).padStart(4, "0")}-${String(a[1]).padStart(2, "0")}`, lo = f(first), hi = f(last);
    const ds = [...new Set(D.medians.map((r) => r[2]))].sort(), city = ds.find((x) => x.endsWith("-CITY")) || (ds.length === 1 ? ds[0] : null);
    const pick = (d) => D.medians.filter((r) => r[2] === d && r[0] >= lo && r[0] <= hi).map((r) => r[1]).sort((a, b) => a - b);
    let d = districtId, v = districtId && ds.includes(districtId) ? pick(districtId) : [];
    if (!v.length) { d = city; v = pick(city); }
    if (!v.length) return null;
    const mid = v.length >> 1, val = v.length % 2 ? v[mid] : Math.round((v[mid - 1] + v[mid]) / 2);
    return [val, `${d} ${lo}..${hi} (${v.length} мес.)`];
  }
  function developerMention(text) {
    const f = R.dform.exec(text); if (f) return trim(f[0]);
    for (const w of text.matchAll(AD.word)) if (isUpper(w[1][0])) return trim(w[0]);
    return "";
  }
  function devMismatch(text, regDev) {
    if (!regDev || regDev === "unknown") return "";
    const mention = developerMention(text), a = compact(regDev.replace(R.legal, " ")), b = compact(mention.replace(R.legal, " "));
    return a.length < 3 || b.length < 3 || a.includes(b) || b.includes(a) ? "" : mention;
  }

  /* ---------- pipeline.py ---------- */
  function lookupKey(text) { const m = R.phrase.exec(text); return m ? trim(m[1]) : ""; }
  function missing(status, mention, inPeriod, asOf, hasItem) {
    if (status === "not_found") return [`ЖК «${mention || "из объявления"}» не найден в реестре на ${asOf}.`, `«${mention || "хабарландыру"}» ТК ${asOf} күніне реестрде табылмады.`];
    if (hasItem && !inPeriod) return [`в реестре нет записи на дату объявления (${asOf}).`, `реестрде хабарландыру күніне (${asOf}) жазба жоқ.`];
    return ["в объявлении не указан ЖК, корпус или очередь.", "хабарландыруда ТК, корпус немесе кезек көрсетілмеген."];
  }
  function advice(risk, o) {
    let [ru, kk] = D.pipeline.EXPLAIN[risk];
    if (risk === "insufficient_data") { const [mr, mk] = missing(o.status, o.mention, o.inPeriod, o.asOf, o.hasItem); ru = `${ru} Не хватает: ${mr}`; kk = `${kk} Жетіспейді: ${mk}`; }
    const n = ["red", "yellow", "insufficient_data"].includes(risk) ? 5 : 3;
    return [ru + " " + D.pipeline.QUESTIONS.ru.slice(0, n).join(" "), kk + " " + D.pipeline.QUESTIONS.kk.slice(0, n).join(" ")];
  }
  function check(text, listingId = "-", publishedAt = null) {
    const asOf = publishedAt || today();
    const m = matchComplex(text);
    let item = m.complex;
    if (item) { const versions = D.registry.filter((c) => c.complex_id === item.complex_id); item = [...versions].reverse().find((c) => validOn(c, asOf)) || item; }  // the version valid on the ad date
    const inPeriod = !!item && validOn(item, asOf), identified = m.status === "matched", useReg = identified && inPeriod;
    const quotes = extractRules(text), price = pricePerM2(text), median = medianFor(asOf, item ? microdistrictId(item.address) : null);
    const anomaly = !!(price && median && price[0] * 4 < 3 * median[0]), mismatch = useReg ? devMismatch(text, item.developer) : "";
    const r = assess({ matchStatus: identified ? "matched" : m.status, construction: useReg ? item.construction_status : "unknown", basis: useReg ? item.basis_status : "unknown",
      textFlags: Object.keys(quotes), developerMismatch: !!mismatch, priceAnomaly: anomaly });
    const evidence = Object.entries(quotes).filter(([f]) => r.flags.includes(f)).map(([flag, quote]) => ({ flag, type: "text", quote }));
    if (r.flags.includes("price_anomaly")) { const sp = median[1].indexOf(" "); evidence.push({ flag: "price_anomaly", type: "calculation", quote: price[1], field: "price_kzt_m2 < 0.75 * median_kzt_m2", value: { price_kzt_m2: price[0], median_kzt_m2: median[0], district_id: median[1].slice(0, sp), listing_month: asOf.slice(0, 7), median_period: median[1].slice(sp + 1) } }); }
    if (r.flags.includes("developer_mismatch")) evidence.push({ flag: "developer_mismatch", type: "text", quote: mismatch, field: "developer", value: item.developer });
    if (useReg) {
      const lab = { basis_status: r.flags.includes("no_permit") ? "no_permit" : "registry", construction_status: r.flags.includes("completed") ? "completed" : "registry", developer: "developer_mismatch" };
      const fields = ["basis_status", "construction_status"].concat(r.flags.includes("developer_mismatch") ? ["developer"] : []);
      for (const field of fields) evidence.push({ flag: lab[field], type: "registry", complex_id: item.complex_id, source_ref: item.source_ref.split(";")[0], field, value: item[field] });
    }
    const key = lookupKey(text);
    if (m.status === "not_found") evidence.push({ flag: "unknown_object", type: "lookup", keys: [key], match_status: "not_found", registry_as_of: asOf });
    const [ru, kk] = advice(r.risk, { status: identified ? "matched" : m.status, mention: key, inPeriod, asOf, hasItem: !!item });
    return { listing_id: listingId, complex_id: identified ? item.complex_id : null, match_status: identified ? "matched" : m.status, match_confidence: identified ? m.confidence : 0.0,
      construction_scope: r.scope, flags: r.flags, risk: r.risk, evidence, advice_ru: ru, advice_kk: kk };
  }

  /* ---------- ad_law.py ---------- */
  const W = "[\\p{L}\\p{N}_]";
  const AD = {
    keys: new RegExp("разрешени" + W + "*|рұқсат" + W + "*|гаранти" + W + "*|кепілдік" + W + "*", "giu"),
    number: new RegExp("(?:№|N|No\\.?|нөмір" + W + "*|номер" + W + "*)\\s*[A-Za-zА-Яа-я0-9](?:" + W + "|[/.-])*", "iu"),
    date: /\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d{4}-\d{2}-\d{2}/u,
    form: /(?:ТОО|АО|ИП|ЖШС|АҚ)\s*[«"“]\s*[^»"”\n]{2,40}[»"”]/iu,
    word: new RegExp("(?:застройщик|құрылысшы)\\s*[:\\-–—]\\s*[«\"“]?\\s*(?:(?:ТОО|АО|ИП|ЖШС|АҚ)\\s*)?[«\"“]?([A-ZА-ЯЁӘҒҚҢӨҰҮҺІ](?:" + W + "|[- ]){2,40})", "giu"),
    authorized: new RegExp("уполномоченн" + W + "+\\s+компани" + W + "+|уәкілетті\\s+компания" + W + "*", "iu"),
    sale: new RegExp("квартир|продаж|сатылым|сатыл|жк(?![\\p{L}\\p{N}_])|рассрочк|ипотек|бронь|пәтер", "iu"),
  };
  const isUpper = (c) => c === c.toUpperCase() && c !== c.toLowerCase();
  function permit(text) {
    AD.keys.lastIndex = 0;
    for (const key of text.matchAll(AD.keys)) {
      const tail = text.slice(key.index, key.index + key[0].length + 90), num = AD.number.exec(tail);
      if (num) {
        const end = key.index + num.index + num[0].length, date = AD.date.exec(text.slice(end, end + 40));
        return date ? ["found", trim(text.slice(key.index, end + date.index + date[0].length))] : ["partial", trim(text.slice(key.index, end))];
      }
    }
    return ["missing", ""];
  }
  function developer(text) {
    const f = AD.form.exec(text);
    if (f) return ["found", trim(f[0])];
    for (const w of text.matchAll(AD.word)) if (isUpper(w[1][0])) return ["found", trim(w[0])];
    const low = text.toLowerCase();
    for (const c of D.registry) { const n = c.developer; if (n && n !== "unknown" && low.includes(n.toLowerCase())) { const s = low.indexOf(n.toLowerCase()); return ["found", text.slice(s, s + n.length)]; } }
    return ["missing", ""];
  }
  function checkAd(text) {
    if (len(trim(text)) < 60) return null;
    const a = AD.authorized.exec(text), out = { permit: permit(text), developer: developer(text), authorized: a ? ["found", a[0]] : ["missing", ""] };
    return ["permit", "developer", "authorized"].map((id) => ({ id, state: out[id][0], quote: out[id][1] }));
  }
  const applies = (kind, text) => ["social", "upload"].includes(kind) && AD.sale.test(text);

  /* ---------- knowledge.py and qa.py ---------- */
  function topicFor(text) { const low = text.toLowerCase(); return D.knowledge.ORDER.find((k) => R.knowledge[k].test(low)) || null; }
  function knowledge(key, lang) {
    const t = D.knowledge.TOPICS[key];
    return { title: t[lang].title, paras: t[lang].paras, sources: t.sources.map((s) => ({ label: D.knowledge.SOURCES[s][lang], url: D.knowledge.SOURCES[s].url })) };
  }
  const tokens = (text) => [...[...text.toLowerCase()].map((c) => D.kk2ru[c] ?? c).join("").matchAll(/[a-zа-яё]{3,}|\d{1,3}/giu)].map((m) => [...m[0]].slice(0, 5).join(""));
  function corpus(lang) {
    const law = D.knowledge.SOURCES.law.url, out = D.qa.ARTICLES[lang].map(([title, text]) => ({ title, text, url: law }));
    for (const t of Object.values(D.knowledge.TOPICS)) out.push({ title: t[lang].title, text: t[lang].paras.join(" "), url: D.knowledge.SOURCES[t.sources[0]].url });
    for (const c of D.registry) {
      const dev = c.developer === "unknown" ? "" : lang === "ru" ? ` Застройщик: ${c.developer}.` : ` Құрылысшы: ${c.developer}.`;
      const text = lang === "ru" ? `${c.names[0]}: ${D.qa.STAGE[lang][c.construction_status] ?? ""}, ${D.qa.BASIS[lang][c.basis_status] ?? ""}. Данные на ${c.valid_from}.${dev}`
        : `${c.names[0]}: ${D.qa.STAGE[lang][c.construction_status] ?? ""}, ${D.qa.BASIS[lang][c.basis_status] ?? ""}. Дерек күні ${c.valid_from}.${dev}`;
      out.push({ title: c.names[0], text, url: firstUrl(c.source_ref) || D.knowledge.SOURCES.homeportal.url });
    }
    return out;
  }
  function qa(question, lang) {
    const ps = corpus(lang), docs = ps.map((p) => { const m = new Map(); for (const t of tokens(p.title + " " + p.text)) m.set(t, (m.get(t) || 0) + 1); return m; });
    const df = new Map(); for (const d of docs) for (const t of d.keys()) df.set(t, (df.get(t) || 0) + 1);
    const avg = docs.reduce((s, d) => s + [...d.values()].reduce((a, b) => a + b, 0), 0) / docs.length, q = new Set(tokens(question));
    const scored = [];
    ps.forEach((p, i) => {
      const d = docs[i], L = [...d.values()].reduce((a, b) => a + b, 0);
      let s = 0;
      for (const t of q) if (d.has(t)) s += Math.log(1 + (docs.length - df.get(t) + 0.5) / (df.get(t) + 0.5)) * d.get(t) * 2.4 / (d.get(t) + 1.4 * (0.25 + 0.75 * L / avg));
      if (s >= 2.0) scored.push([s, p]);
    });
    scored.sort((a, b) => b[0] - a[0]);
    const hits = scored.slice(0, 4).map((x) => x[1]);
    if (!hits.length) return null;
    return [{ type: "heading", text: hits[0].title }, { type: "text", text: hits[0].text }, { type: "sources", items: hits.slice(0, 3).map((p) => ({ label: p.title, url: p.url })) }];
  }

  /* ---------- chat.py ---------- */
  const T = () => D.chat.T, LAB = (l) => D.labels[l];
  const detectLang = (m, ui) => (R.kazakh.test(m) ? "kk" : T()[ui] ? ui : "ru");
  function classify(message) {
    const text = message.toLowerCase();
    for (const intent of D.chat.ORDER) if (R.chat[intent].test(text)) return intent;
    const topic = topicFor(text);
    if (topic) return "howto:" + topic;
    return R.chat.help.test(text) ? "help" : null;
  }
  const row = (label, value) => [label, value || "—"];
  const sources = (keys, lang) => ({ type: "sources", items: keys.map((k) => ({ label: D.knowledge.SOURCES[k][lang], url: D.knowledge.SOURCES[k].url })) });
  function complexBlock(item, lang, specialist) {
    const t = T()[lang], lab = LAB(lang);
    const r = assess({ matchStatus: "matched", construction: item.construction_status, basis: item.basis_status, textFlags: [] });
    const conflict = item.document_ref.includes("КОНФЛИКТ");
    let text, risk;
    if (conflict) [text, risk] = [t.buyer_unknown, "insufficient_data"];
    else if (r.risk === "not_applicable") [text, risk] = [t.buyer_ok, "not_applicable"];
    else if (["permit", "guarantee"].includes(item.basis_status)) [text, risk] = [t.buyer_permit, "green"];
    else [text, risk] = [t.buyer_red, "yellow"];
    const rows = [row(t.dev, item.developer !== "unknown" ? item.developer : ""), row(t.bin, item.developer_bin !== "unknown" ? item.developer_bin : ""), row(t.addr, item.address !== "unknown" ? item.address : ""),
      row(t.stage, lab.stage[item.construction_status] ?? ""), row(t.basis, lab.basis[item.basis_status] ?? ""), row(t.asof, item.valid_from)];
    const block = { type: "verdict", risk, title: item.names[0], sub: `${t.safe_q}? ` + lab.risk[risk], rows, text, note: conflict ? t.conflict : "", link: { label: t.source, url: firstUrl(item.source_ref) } };
    if (specialist) {
      block.ads = D.feed_items.filter((e) => (e.prediction || {}).complex_id === item.complex_id).slice(0, 6).map((e) => ({ title: e.title, url: e.url || "", source: e.source,
        flags: e.prediction.flags.map((f) => lab.flag[f] ?? f), quote: (e.prediction.evidence.find((x) => x.type === "text") || {}).quote || "" }));
    }
    return block;
  }
  function unknownBlocks(t, lang) {
    return [{ type: "callout", tone: "amber", title: t.unk_title, text: fmt(t.unk_text, { n: D.registry.length }) },
      { type: "checklist", title: t.ask_title, items: t.ask_items, links: ["homeportal", "bin"].map((k) => ({ label: D.knowledge.SOURCES[k][lang], url: D.knowledge.SOURCES[k].url })) }];
  }
  function respond(message, uiLang, specialist, strict) {
    const lang = strict ? (T()[uiLang] ? uiLang : "ru") : detectLang(message, uiLang), t = T()[lang], text = trim(message);
    const mention = matchComplex(text);
    let intent = classify(text);
    const longText = len(text) > 140 || (text.match(/\n/g) || []).length >= 2 || (mention.status !== "insufficient_data" && len(text) > 70);
    if (longText && !["export_excel", "export_json", "briefing"].includes(intent)) intent = "check_text";
    else if (mention.complex && [null, "stats", "howto:ways"].includes(intent)) intent = specialist ? "complex_detail" : "lookup";
    else if (mention.status === "not_found" && [null, "stats"].includes(intent)) intent = "lookup";
    else if (intent === null) intent = "unknown";
    if (D.chat.SPECIALIST.includes(intent) && !specialist && intent !== "complex_detail") return { blocks: [{ type: "text", text: t.need_login }], intent };
    const blocks = [];
    let unknownMention = null;
    const lab = LAB(lang);
    if (intent === "help") blocks.push({ type: "text", text: specialist ? t.hello_s : t.hello_v });
    else if (["lookup", "complex_detail"].includes(intent) && mention.complex) {
      blocks.push(complexBlock(mention.complex, lang, specialist && intent === "complex_detail"));
      if (!specialist) blocks.push(unknownBlocks(t, lang)[1]);
    } else if (intent === "lookup" || intent === "complex_detail") {
      blocks.push({ type: "text", text: text ? t.not_in_registry : t.unknown }, sources(["homeportal", "law"], lang));
      unknownMention = text ? [...text].slice(0, 60).join("") : null;
    } else if (intent === "check_text") {
      const p = check(text), item = D.registry.find((r) => r.complex_id === p.complex_id) || null;
      const rows = [row(t.dev, item && item.developer !== "unknown" ? item.developer : ""), row(t.stage, item ? lab.stage[item.construction_status] ?? "" : ""), row(t.basis, item ? lab.basis[item.basis_status] ?? "" : "")];
      blocks.push({ type: "verdict", risk: p.risk, title: item ? item.names[0] : "—", sub: lab.risk[p.risk], rows, flags: p.flags.map((f) => lab.flag[f] ?? f),
        quotes: p.evidence.filter((e) => e.type === "text").map((e) => e.quote), text: lang === "kk" ? p.advice_kk : p.advice_ru,
        note: item && item.document_ref.includes("КОНФЛИКТ") ? t.conflict : "", ad23: checkAd(text), ad23_labels: D.ad_labels[lang === "kk" ? "kk" : "ru"],
        explain: D.pipeline.EXPLAIN[p.risk][lang === "kk" ? 1 : 0], questions: D.pipeline.QUESTIONS[lang === "kk" ? "kk" : "ru"].slice(0, ["red", "yellow", "insufficient_data"].includes(p.risk) ? 5 : 3),
        link: item ? { label: t.source, url: firstUrl(item.source_ref) } : null });
      if (p.match_status !== "matched") { blocks.push(...unknownBlocks(t, lang)); unknownMention = p.match_status === "not_found" ? lookupKey(text) || null : null; }
    } else if (intent.startsWith("howto:")) {
      const k = knowledge(intent.split(":")[1], lang);
      blocks.push({ type: "heading", text: k.title }, ...k.paras.map((x) => ({ type: "text", text: x })), { type: "sources", items: k.sources });
    } else if (intent === "list_public") {
      const rows = D.dashboard.problems;
      blocks.push({ type: "text", text: fmt(t.list_public, { n: rows.length }) }, { type: "list", items: rows.map((r) => `${r.name} · ${r.developer !== "unknown" ? r.developer : "—"}` + (r.address !== "unknown" ? ` · ${r.address}` : "")) },
        { type: "text", text: t.list_note }, sources(["list", "homeportal"], lang));
    } else if (["export_excel", "export_json", "briefing"].includes(intent)) {
      const links = [];
      if (intent !== "export_json") links.push({ label: t.xlsx, href: `/api/export/xlsx?lang=${lang}`, name: "adal-baspana.xlsx" });
      if (intent !== "export_excel") links.push({ label: t.json, href: "/api/export/json", name: "adal-baspana.json" });
      if (intent === "briefing") {
        const b = D.briefing[lang];
        blocks.push({ type: "text", text: b.title + " · " + b.date }, { type: "list", items: b.summary }, { type: "table", head: b.head, rows: b.table.slice(0, 6) }, { type: "list", items: b.checklist });
        links.push({ label: t.md, href: `/api/report?format=md&lang=${lang}`, name: "briefing.md" }, { label: t.htmlr, href: `/api/report?format=html&lang=${lang}`, name: "briefing.html", open: true });
      }
      blocks.push({ type: "text", text: t.export_ready }, { type: "actions", items: links });
    } else if (intent === "scan") blocks.push({ type: "text", text: lang === "kk" ? "Сканерлеу статикалық нұсқада қолжетімсіз: серверді іске қосыңыз (python3 -m adal.web)." : "Сканирование недоступно в статической версии: запустите сервер (python3 -m adal.web)." });
    else if (intent === "top") {
      const top = D.feed_items.filter((e) => e.priority === "high").slice(0, 7);
      blocks.push({ type: "text", text: top.length ? t.top_title : t.no_top });
      if (top.length) blocks.push({ type: "table", head: ["", "", ""], rows: top.map((e) => [[...e.title].slice(0, 70).join(""), lab.risk[(e.prediction || {}).risk] ?? "", ((e.prediction || {}).flags || []).map((f) => lab.flag[f] ?? f).join(", ")]) });
    } else if (intent === "conflicts") {
      const items = D.registry.filter((r) => r.document_ref.includes("КОНФЛИКТ"));
      blocks.push({ type: "text", text: items.length ? t.conflicts_title : t.no_conflicts });
      if (items.length) blocks.push({ type: "list", items: items.map((r) => `${r.names[0]}: ${trim(r.document_ref.split("КОНФЛИКТ ИСТОЧНИКОВ:").pop()).slice(0, 240)}`) });
    } else if (intent === "stats") {
      const prio = (k) => D.feed_items.filter((e) => e.priority === k).length;
      blocks.push({ type: "list", items: [`${t.stats}: ${D.registry.length} ЖК · ${D.dashboard.problems.length} без основания`, `${lab.prio.high}: ${prio("high")} · ${lab.prio.medium}: ${prio("medium")}`, `${t.cand}: ${D.candidates}`, `${D.feed_items.length} ${t.ads}`] });
    } else if (intent === "letter") {
      const target = mention.complex || D.registry.find((r) => r.basis_status === "confirmed_absent" && r.developer !== "unknown");
      if (target) blocks.push({ type: "text", text: t.letter_title }, { type: "quote", text: fmt(t.letter, { dev: target.developer !== "unknown" ? target.developer : lang === "ru" ? "застройщика" : "құрылысшы", name: target.names[0], src: firstUrl(target.source_ref) }) });
      else blocks.push({ type: "text", text: t.which + D.registry.slice(0, 6).map((r) => r.names[0]).join(", ") });
    } else {
      const g = qa(text, lang);
      blocks.push(...(g || [{ type: "text", text: t.unknown }]));
    }
    return { blocks, intent, action: null, lang, unknown_mention: unknownMention };
  }

  /* ---------- specialist side: uploads, dashboard, audit, act ---------- */
  async function sha256(text) {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  async function sha384(text) {   // acts: record fingerprints and the manifest (adal/act.py)
    const buf = await crypto.subtle.digest("SHA-384", new TextEncoder().encode(text));
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  const fingerprint = (text) => sha384(text.split(/\s+/u).filter(Boolean).join(" "));
  async function audit(action, detail = {}, actor = "specialist") {
    const body = { ts: new Date().toISOString().slice(0, 19) + "+00:00", actor, action, detail };
    const prev = AUDIT.length ? AUDIT[AUDIT.length - 1].hash : "0".repeat(64);
    AUDIT.push({ ...body, prev, hash: await sha256(prev + JSON.stringify(body)) });
  }
  function title(body, id, name) {
    const first = body.split("\n").map((l) => l.replace(/<[a-z_]+>/g, "").replace(/^[\s\-–—|•·]+|[\s\-–—|•·]+$/gu, "")).find((l) => len(l) >= 12) || "";
    const clean = [...first.replace(/\s+/gu, " ")].slice(0, 90).join("");
    return name ? `${name} · ${id}` : clean ? `${clean} · ${id}` : id;
  }
  function parseJsonl(text) {
    const items = [], errors = [], now = new Date().toISOString().slice(0, 19) + "+00:00";
    text.split("\n").forEach((line, i) => {
      if (!trim(line)) return;
      let row;
      try { row = JSON.parse(line); if (!trim(String(row.text || ""))) throw new Error("empty"); } catch (e) { errors.push(`line ${i + 1}: ${e.name}`); return; }
      const body = trim(String(row.text)), lid = String(row.listing_id || `upload-${i + 1}`), p = check(body, lid, row.published_at || null);
      const matched = (D.registry.find((c) => c.complex_id === p.complex_id) || {}).names?.[0] || "";
      let url = trim(String(row.url || ""));
      if (!/^https?:\/\//.test(url)) url = "";
      items.push({ id: "u:" + lid, kind: "upload", source: url.includes("instagram.com") ? "Instagram" : "JSONL", url, title: title(body, lid, matched), text: body,
        published_at: row.published_at || null, fetched_at: now, prediction: p, priority: { red: "high", yellow: "medium" }[p.risk] || "low" });
    });
    return [items, errors];
  }
  function dashboard() {
    const up = UPLOADS.map((e) => ({ ...e, ad23: applies(e.kind, e.text) ? checkAd(e.text) : null }));
    const items = [...up, ...D.dashboard.items], checked = items.map((i) => i.ad23).filter(Boolean);
    const miss = (k) => checked.filter((c) => c.find((r) => r.id === k).state !== "found").length;
    return { ...D.dashboard, items, ad23: { checked: checked.length, no_permit: miss("permit"), no_developer: miss("developer") },
      unknown_queue: [...QUEUE.values()].sort((a, b) => b.count - a.count || a.name.localeCompare(b.name)).slice(0, 20),
      counts: { ...D.dashboard.counts, items: items.length, high: items.filter((i) => i.priority === "high").length, medium: items.filter((i) => i.priority === "medium").length } };
  }
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;" }[c]));
  async function act(entries, lang) {
    lang = D.act.TEXT[lang] ? lang : "ru";
    const t = D.act.TEXT[lang], lab = LAB(lang), req = D.ad_labels[lang], parts = [], hashes = [];
    for (const e of entries) {
      const text = e.text || "", digest = await fingerprint(text), p = e.prediction || {};
      hashes.push(digest);
      const quotes = (p.evidence || []).filter((x) => x.type === "text").map((x) => x.quote), flags = (p.flags || []).map((f) => lab.flag[f] ?? f).join(", ");
      const ad = (checkAd(text) || []).map((r) => `<li class="${r.state === "found" ? "ok" : "bad"}">${esc(req[r.id])}: ${esc(t[r.state])}${r.quote ? ` <q>${esc(r.quote)}</q>` : ""}</li>`).join("");
      const item = D.registry.find((c) => c.complex_id === p.complex_id);
      const reg = item ? `${item.names[0]}: ${lab.stage[item.construction_status] ?? ""}, ${lab.basis[item.basis_status] ?? ""} (${item.valid_from})` : "—";
      parts.push(`<section class="rec"><h2>${esc(e.title)}</h2><div>${esc(lab.risk[p.risk] ?? "")}${flags ? " · " + esc(flags) : ""}</div><dl><dt>${esc(t.src)}</dt><dd>${e.url ? `<a href="${esc(e.url)}">${esc(e.url)}</a>` : esc(t.nolink)}</dd>` +
        `<dt>${esc(t.cap)}</dt><dd>${esc(String(e.fetched_at || "").slice(0, 19).replace("T", " "))} UTC</dd><dt>${esc(t.reg)}</dt><dd>${esc(reg)}</dd><dt>${esc(t.hash)}</dt><dd><code>${digest}</code></dd></dl>` +
        `<div><b>${esc(t.quotes)}</b></div>${quotes.map((q) => `<p><q>${esc(q)}</q></p>`).join("") || `<p>${esc(t.none)}</p>`}${ad ? `<div><b>${esc(t.art23)}</b></div><ul>${ad}</ul>` : ""}</section>`);
    }
    const root = await sha384([...hashes].sort().join("\n")), anchor = [...D.anchors].reverse().find((a) => a.manifest === root);
    const note = anchor ? `<p><b>${esc(t.chain)}</b>: ${esc(anchor.cluster)} · <a href="${esc(anchor.explorer)}">${esc(anchor.signature.slice(0, 24))}…</a> · ${esc(String(anchor.anchored_at || "").slice(0, 19).replace("T", " "))} UTC. ${esc(t.chainhow)} <code>${esc(anchor.memo)}</code></p>` : "";
    const now = new Date().toISOString().slice(0, 16).replace("T", " ");
    return `<!doctype html><html lang="${lang}"><meta charset="utf-8"><title>${esc(t.title)}</title><style>${D.act.STYLE}</style><body><h1>${esc(t.title)}</h1><div class="sub">${esc(t.sub)} · ${esc(t.when)}: ${now} UTC · ${esc(t.n)}: ${entries.length}</div>` +
      `<div><b>${esc(t.basis)}</b></div><ul>${t.law.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>${parts.join("")}<div class="foot"><div><b>${esc(t.manifest)}</b>: <code>${root}</code></div>${note}<p>${esc(t.how)}</p><p>${esc(t.disc)}</p></div></body></html>`;
  }

  /* ---------- HTTP-like router ---------- */
  const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json; charset=utf-8" } });
  const html = (text) => new Response(text, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8" } });
  async function file(path, type) { const r = await realFetch(path); return new Response(await r.arrayBuffer(), { status: r.status, headers: { "Content-Type": type } }); }
  const LOCKED = ["/api/audit", "/api/act", "/api/dashboard", "/api/scan/status", "/api/export/xlsx", "/api/export/json", "/api/report"];
  async function handle(method, url, headers, body) {
    await load();
    const u = new URL(url, "http://x"), path = u.pathname, q = u.searchParams, lang = q.get("lang") === "kk" ? "kk" : "ru";
    const specialist = headers.get("x-token") === TOKEN;
    const data = () => { try { return JSON.parse(body || "{}"); } catch (e) { return null; } };
    if (method === "GET") {
      if (LOCKED.includes(path) && !specialist) return json({ error: "specialist access only" }, 401);
      if (path === "/api/registry") return json(D.registry);
      if (path === "/api/example") return json(D.example);
      if (path === "/api/health") return json({ ok: true, llm: false, static: true });
      if (path === "/api/dashboard") return json(dashboard());
      if (path === "/api/scan/status") return json({ running: false, done: 0, total: 0, log: [] });
      if (path === "/api/audit") return json({ entries: [...AUDIT].reverse().slice(0, 40), total: AUDIT.length, intact: true, head: AUDIT.length ? AUDIT[AUDIT.length - 1].hash : "0".repeat(64) });
      if (path === "/api/act") {
        const id = q.get("id") || "", all = [...UPLOADS, ...D.feed_items], entries = all.filter((i) => (id ? i.id === id : i.priority === "high"));
        await audit("act", { records: entries.length, single: !!id });
        return html(await act(entries, lang));
      }
      if (path === "/api/export/xlsx") { await audit("export_xlsx"); return file(`static/export.${lang}.xlsx`, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); }
      if (path === "/api/export/json") { await audit("export_json"); return file("static/export.json", "application/json; charset=utf-8"); }
      if (path === "/api/report") { const f = q.get("format") === "md" ? "md" : "html"; await audit("report", { format: f }); return file(`static/briefing.${lang}.${f}`, f === "md" ? "text/markdown; charset=utf-8" : "text/html; charset=utf-8"); }
      return json({ error: "not found" }, 404);
    }
    if (path === "/api/auth") {
      const d = data();
      if (d && String(d.pin || "") === "123") { await audit("login"); return json({ token: TOKEN }); }
      await audit("login_fail", {}, "unknown");
      return json({ error: "wrong code or too many attempts" }, 401);
    }
    if (path === "/api/chat") {
      const d = data();
      if (!d || !trim(String(d.message || ""))) return json({ error: "message is empty" }, 400);
      const a = respond(String(d.message), String(d.lang || "ru"), specialist, !!d.strict);
      if (a.unknown_mention) {
        const name = a.unknown_mention.replace(/\+?\d[\d\s()-]{4,}/g, "").split(/\s+/u).filter(Boolean).join(" ").slice(0, 60);
        if (len(name) >= 3) { const k = name.toLowerCase(), r = QUEUE.get(k) || { name, count: 0 }; QUEUE.set(k, { ...r, count: r.count + 1, last_seen: new Date().toISOString() }); }
        await audit("unknown", { name: a.unknown_mention.slice(0, 60) }, "resident");
      }
      return json(a);
    }
    if (path === "/api/upload") {
      if (!specialist) return json({ error: "specialist access only" }, 401);
      const [items, errors] = parseJsonl(body || "");
      if (q.get("append") === "1") UPLOADS.push(...items); else UPLOADS.splice(0, UPLOADS.length, ...items);
      await audit("upload", { records: items.length, errors: errors.length, append: q.get("append") === "1" });
      return json({ added: items.length, errors: errors.slice(0, 5) });
    }
    if (path === "/api/verify") {
      const d = data() || {}, digest = await fingerprint(String(d.text || ""));
      let hit = null;
      for (const i of D.feed_items) if ((await fingerprint(i.text || "")) === digest) { hit = i; break; }
      return json({ sha384: digest, recorded: !!hit, captured_at: hit ? hit.fetched_at : null, url: hit ? hit.url : null });
    }
    if (path === "/api/act/verify") {
      return json({ error: lang === "kk" ? "Акт қолтаңбасын серверлік нұсқа тексереді немесе python3 tools/verify_act.py командасы." : "Подпись акта проверяет серверная версия или команда python3 tools/verify_act.py." }, 501);
    }
    if (path === "/api/anchor") {
      if (!specialist) return json({ error: "specialist access only" }, 401);
      const d = data() || {}, id = String(d.id || ""), entries = [...UPLOADS, ...D.feed_items].filter((i) => (id ? i.id === id : i.priority === "high"));
      const hashes = []; for (const e of entries) hashes.push(await fingerprint(e.text || ""));
      const root = await sha384(hashes.sort().join("\n")), hit = [...D.anchors].reverse().find((x) => x.manifest === root);
      if (hit) { await audit("anchor", { cluster: hit.cluster, signature: hit.signature, records: entries.length, already: true }); return json({ ...hit, already: true }); }
      const last = D.anchors[D.anchors.length - 1];
      if (last) return json({ ...last, stale: true });
      return json({ error: d.lang === "kk" ? "Блокчейнге жаңа жазбаны серверлік нұсқа жасайды." : "Новую запись в блокчейн делает серверная версия." }, 501);
    }
    if (path === "/api/scan") return json({ error: "available on the server version only (python3 -m adal.web)" }, 501);
    if (path === "/api/check") { const d = data() || {}; return json(check(trim(String(d.text || "")), "web", d.date || null)); }
    return json({ error: "not found" }, 404);
  }

  if (isNode) { module.exports = { load: (f) => load(f), check: (...a) => check(...a), respond: (...a) => respond(...a), checkAd: (t) => checkAd(t) }; return; }
  G.fetch = async (input, init = {}) => {
    const raw = typeof input === "string" ? input : input instanceof URL ? input.href : (input && input.url) || String(input);
    const target = new URL(raw, location.href);
    if (target.origin !== location.origin || !target.pathname.startsWith("/api/")) return realFetch(input, init);
    try { return await handle((init.method || "GET").toUpperCase(), target.pathname + target.search, new Headers(init.headers || {}), typeof init.body === "string" ? init.body : ""); }
    catch (error) { console.error("adal static", error); return json({ error: String(error && error.message || error) }, 500); }
  };
})();
