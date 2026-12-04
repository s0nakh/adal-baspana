// Parity: the JavaScript port (web/static_api.js) must answer like the Python code. node tools/parity_static.js
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const root = path.resolve(__dirname, "..");
const api = require(path.join(root, "web", "static_api.js"));
const data = JSON.parse(fs.readFileSync(path.join(root, "dist", "static_data.json"), "utf8"));
const texts = [...fs.readFileSync(path.join(root, "data", "listings_train.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l).text),
  ...fs.readFileSync(path.join(root, "data", "listings_val.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l).text)];
texts.push(  // synthetic regression fixtures (offers vs mentions, price, developer), not data
  "ЖК Terra Nova, 39 мкр. Внесите бронь 500 000 тг и закрепите квартиру за собой.", "ЖК Terra Nova, 39 мкр. Бронь бесплатная, деньги не принимаем до разрешения акимата.",
  "ЖК Terra Nova. В статье говорится, что бронь опасна: не вносите деньги без разрешения.", "ЖК Terra Nova: только ипотека через банк, рассрочки нет.",
  "ЖК Terra Nova, 39 мкр. Цена всего 150 000 тг за м², торопитесь.", "ЖК Terra Nova, 39 мкр. Застройщик: ТОО «Алем Строй». Квартиры в продаже.",
  "ЖК Terra Nova, 39 мкр. Застройщик: ABK Stroy. Квартиры в продаже.", "Квартира 56 м2, 13.500.000 тг, ЖК Ақбосаға, 32а мкр");
const messages = ["Как проверить застройщика?", "Какие ЖК без разрешения?", "Безопасно ли покупать в ЖК Terra Nova?", "Бронь и предварительный договор: это законно?",
  "Куда пожаловаться на недобросовестную рекламу?", "Нужно ли регистрировать договор долевого участия?", "Какая погода завтра?", "Құрылысшыны қалай тексеру керек?",
  "Terra Nova ТК-да сатып алу қауіпсіз бе?", "Қандай ТК рұқсатсыз?", "ЖК Вымышленный Парк. Бронь 500 000 тг, рассрочка без процентов, звоните сейчас, квартир мало!", "Расскажи про ЖК Мунара", "привет"];
(async () => {
  await api.load(async () => ({ json: async () => data }));
  const venvPython = path.join(root, ".venv", "bin", "python");
  const python = process.env.PYTHON || (fs.existsSync(venvPython) ? venvPython : "python3");
  const py = JSON.parse(execFileSync(python, ["-c", `
import json,sys,os
os.environ["ADAL_QA_LLM"]="0"
sys.path.insert(0,".")
from adal.pipeline import check, public_prediction
from adal.ad_law import check_ad
from adal.chat import respond
from adal.match import load_registry
from adal.monitor import load_feed
R=load_registry();F=load_feed();d=json.load(sys.stdin)
print(json.dumps({"checks":[public_prediction(check(t,registry=R)) for t in d["texts"]],"ads":[check_ad(t,R) for t in d["texts"]],
"chat":[respond(m,lang="ru",specialist=False,registry=R,feed=F) for m in d["messages"]]+[respond(m,lang="ru",specialist=False,registry=R,feed=F,strict_lang=True) for m in d["texts"][:20]]},ensure_ascii=False))`],
    { cwd: root, input: JSON.stringify({ texts, messages }), maxBuffer: 1 << 28 }).toString());
  let bad = 0;
  const keys = ["complex_id", "match_status", "risk", "flags", "evidence", "advice_ru", "advice_kk"];
  texts.forEach((t, i) => { const js = api.check(t); for (const k of keys) if (JSON.stringify(js[k]) !== JSON.stringify(py.checks[i][k])) { bad++; console.log("check", i, k, JSON.stringify(js[k]).slice(0, 160), "|", JSON.stringify(py.checks[i][k]).slice(0, 160)); } });
  texts.forEach((t, i) => { if (JSON.stringify(api.checkAd(t)) !== JSON.stringify(py.ads[i])) { bad++; console.log("ad23", i, JSON.stringify(api.checkAd(t)), JSON.stringify(py.ads[i])); } });
  const jsChat = [...messages.map((m) => api.respond(m, "ru", false, false)), ...texts.slice(0, 20).map((m) => api.respond(m, "ru", false, true))];
  jsChat.forEach((a, i) => { const p = py.chat[i]; const A = JSON.stringify(a.blocks), B = JSON.stringify(p.blocks); if (A !== B || a.intent !== p.intent) { bad++; console.log("chat", i, a.intent, p.intent, "\n JS", A.slice(0, 300), "\n PY", B.slice(0, 300)); } });
  console.log(`parity: ${texts.length} checks, ${texts.length} ad23, ${jsChat.length} chat answers, mismatches: ${bad}`);
  process.exit(bad ? 1 : 0);
})();
