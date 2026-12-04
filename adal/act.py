"""Evidence act ("Акт выявления"): a printable record of flagged advertisements with a fingerprint of every captured text.

Each record carries the source link, the capture time, the quotes that triggered the flags, the article 23 checklist and the
registry status, plus a SHA-384 fingerprint of the whitespace-normalised text. The act ends with a manifest fingerprint over all
records, so a later change of a single character is detectable and a deleted post still has a dated, verifiable copy of its text.
With a configured key the manifest is signed with ML-DSA-65 (FIPS 204, adal/pqsign.py), a post-quantum signature; the act carries
a machine-readable block (script#adal-act) that tools/verify_act.py checks against docs/act_signing_key.pub.
It is a reference for the specialist, not a procedural document.
"""
import hashlib
import html
import json
from datetime import datetime, timezone

from adal.timefmt import LABEL, local

from adal.ad_law import check_ad, labels
from adal.match import Complex
from adal.reports import LABELS

TEXT = {
    "ru": {"title": "Акт выявления рекламы ЖК", "sub": "Справка автоматического мониторинга открытых источников", "when": "Сформировано", "n": "Записей", "src": "Источник", "cap": "Зафиксировано",
           "hash": "Контрольная сумма SHA-384", "quotes": "Цитаты", "art23": "Требования ст. 23 к рекламе", "reg": "Реестр", "basis": "Правовая основа", "manifest": "Контрольная сумма акта",
           "how": "Как проверить: сожмите пробелы и переводы строк в тексте записи до одиночных пробелов и вычислите SHA-384; значение должно совпасть. Контрольная сумма акта это SHA-384 от отсортированных контрольных сумм записей, соединённых переводом строки.",
           "found": "найдено", "missing": "в тексте не найдено", "partial": "номер без даты", "none": "нет цитат", "disc": "Документ подготовлен автоматически, носит справочный характер и требует оценки специалиста и юриста. Отсутствие сведений в тексте не доказывает нарушения: они могут быть на изображении.",
           "law": ["Ст. 7 Закона РК № 486-V: деньги дольщиков можно привлекать только способами, перечисленными в законе; иные способы запрещены.", "Ст. 23: реклама должна содержать номер и дату разрешения акимата или договора гарантии, сведения о застройщике и об уполномоченной компании.", "Ст. 41: ответственность за нарушение законодательства о долевом участии."],
           "nolink": "ссылки на источник нет (запись из загруженного файла)", "chain": "Отметка времени в блокчейне Solana", "chainhow": "В транзакции (программа Memo) записана контрольная сумма акта в виде:",
           "pq": "Постквантовая подпись Управления", "pqalg": "Алгоритм", "pqkey": "Отпечаток открытого ключа (SHA-384)", "pqsig": "Подпись (base64)",
           "pqhow": "Как проверить подпись: сохраните акт как файл и выполните python3 tools/verify_act.py акт.html; открытый ключ Управления опубликован в docs/act_signing_key.pub. Подпись ML-DSA не подделать и на квантовом компьютере."},
    "kk": {"title": "ТК жарнамасын анықтау актісі", "sub": "Ашық көздерді автоматты бақылау анықтамасы", "when": "Жасалған уақыты", "n": "Жазба саны", "src": "Дереккөз", "cap": "Тіркелген уақыты",
           "hash": "SHA-384 бақылау сомасы", "quotes": "Дәйексөздер", "art23": "Жарнамаға қойылатын 23-бап талаптары", "reg": "Реестр", "basis": "Құқықтық негіз", "manifest": "Акт бақылау сомасы",
           "how": "Тексеру: жазба мәтініндегі бос орындар мен жол үзілімдерін жалғыз бос орынға келтіріп, SHA-384 есептеңіз; мән сәйкес келуі тиіс. Акт бақылау сомасы жазбалар бақылау сомаларының сұрыпталған тізімінен (жол үзілімімен біріктірілген) алынған SHA-384.",
           "found": "табылды", "missing": "мәтінде табылмады", "partial": "нөмір бар, күні жоқ", "none": "дәйексөз жоқ", "disc": "Құжат автоматты түрде жасалған, анықтамалық сипатта және маман мен заңгердің бағалауын қажет етеді. Мәтінде мәліметтің болмауы бұзушылықты дәлелдемейді: олар суретте болуы мүмкін.",
           "law": ["ҚР № 486-V Заңының 7-бабы: үлескерлердің ақшасын тек заңда көрсетілген тәсілдермен тартуға болады; басқа тәсілдерге тыйым салынған.", "23-бап: жарнамада әкімдік рұқсатының немесе кепілдік шартының нөмірі мен күні, құрылысшы және уәкілетті компания туралы мәліметтер болуы тиіс.", "41-бап: үлестік қатысу туралы заңнаманы бұзғаны үшін жауапкершілік."],
           "nolink": "дереккөзге сілтеме жоқ (жүктелген файлдағы жазба)", "chain": "Solana блокчейніндегі уақыт белгісі", "chainhow": "Транзакцияда (Memo бағдарламасы) акт бақылау сомасы мына түрде жазылған:",
           "pq": "Басқарманың постквантты қолтаңбасы", "pqalg": "Алгоритм", "pqkey": "Ашық кілт ізі (SHA-384)", "pqsig": "Қолтаңба (base64)",
           "pqhow": "Қолтаңбаны тексеру: актіні файл ретінде сақтап, python3 tools/verify_act.py акт.html орындаңыз; Басқарманың ашық кілті docs/act_signing_key.pub ішінде жарияланған. ML-DSA қолтаңбасын кванттық компьютерде де жасауға болмайды."},
}
STYLE = ("body{font:14px/1.55 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#15171c;max-width:820px;margin:32px auto;padding:0 20px}h1{font-size:26px;letter-spacing:-.02em;margin:0}"
         ".sub{color:#5a5e69;margin:4px 0 18px}.rec{border-top:1.5px solid #15171c;padding:16px 0;break-inside:avoid}.rec h2{font-size:17px;margin:0 0 6px}dl{display:grid;grid-template-columns:150px 1fr;gap:4px 14px;margin:8px 0}"
         "dt{color:#8a8d97}dd{margin:0;overflow-wrap:anywhere}code{font:12px ui-monospace,Menlo,monospace;background:#f3f1ec;padding:2px 5px;border-radius:4px}q{quotes:none;background:#ffe9a6;padding:0 3px}"
         ".ok{color:#17805a}.bad{color:#cf3a2c}.foot{border-top:1.5px solid #15171c;margin-top:12px;padding-top:12px;color:#5a5e69;font-size:12.5px}@media print{body{margin:0}}")


def fingerprint(text: str) -> str:
    return hashlib.sha384(" ".join(text.split()).encode("utf-8")).hexdigest()


def manifest(hashes: list[str]) -> str:
    return hashlib.sha384("\n".join(sorted(hashes)).encode("utf-8")).hexdigest()


def _signature_block(signature: dict, root: str, hashes: list[str], t: dict) -> str:
    """Visible signature plus a JSON block for tools/verify_act.py; shown only when it signs this very manifest."""
    if signature.get("manifest") != root:
        return ""
    esc = html.escape
    data = {"version": 2, "hash": "SHA-384", "records": sorted(hashes), "manifest": root,
            **{key: signature[key] for key in ("algorithm", "standard", "context", "key_id", "signature")}}
    payload = json.dumps(data, ensure_ascii=True).replace("</", "<\\/")
    return (f"<div><b>{esc(t['pq'])}</b></div><dl><dt>{esc(t['pqalg'])}</dt><dd>{esc(signature['algorithm'])} ({esc(signature['standard'])})</dd>"
            f"<dt>{esc(t['pqkey'])}</dt><dd><code>{esc(signature['key_id'])}</code></dd></dl>"
            f"<details><summary>{esc(t['pqsig'])}</summary><code style=\"word-break:break-all\">{esc(signature['signature'])}</code></details>"
            f"<p>{esc(t['pqhow'])}</p><script type=\"application/json\" id=\"adal-act\">{payload}</script>")


def _registry_line(entry: dict, registry: list[Complex], lang: str) -> str:
    cid = (entry.get("prediction") or {}).get("complex_id")
    item = next((r for r in registry if r.complex_id == cid), None)
    if not item:
        return "—"
    lab = LABELS[lang]
    return f"{item.names[0]}: {lab['stage'].get(item.construction_status, '')}, {lab['basis'].get(item.basis_status, '')} ({item.valid_from})"


def build(entries: list[dict], registry: list[Complex], lang: str, now: datetime | None = None, anchor: dict | None = None,
          signature: dict | None = None) -> str:
    lang = lang if lang in TEXT else "ru"
    t, lab, req = TEXT[lang], LABELS[lang], labels(lang)
    now = now or datetime.now(timezone.utc)
    tz = "Ақтау, UTC+5" if lang == "kk" else LABEL
    esc = html.escape
    parts, hashes = [], []
    for entry in entries:
        text = entry.get("text", "")
        digest = fingerprint(text)
        hashes.append(digest)
        prediction = entry.get("prediction") or {}
        quotes = [e["quote"] for e in prediction.get("evidence", []) if e.get("type") == "text"]
        flags = ", ".join(lab["flag"].get(f, f) for f in prediction.get("flags", []))
        ad = check_ad(text, registry) or []
        ad_rows = "".join(f"<li class=\"{'ok' if r['state'] == 'found' else 'bad'}\">{esc(req[r['id']])}: {esc(t[r['state']])}" + (f" <q>{esc(r['quote'])}</q>" if r["quote"] else "") + "</li>" for r in ad)
        url = entry.get("url")
        link = f'<a href="{esc(url)}">{esc(url)}</a>' if url else esc(t["nolink"])
        parts.append(
            f"<section class=\"rec\"><h2>{esc(entry.get('title', ''))}</h2>"
            f"<div>{esc(lab['risk'].get(prediction.get('risk', ''), ''))}" + (f" · {esc(flags)}" if flags else "") + "</div>"
            f"<dl><dt>{esc(t['src'])}</dt><dd>{link}</dd><dt>{esc(t['cap'])}</dt><dd>{esc(local(entry.get('fetched_at', '')))} ({tz})</dd>"
            f"<dt>{esc(t['reg'])}</dt><dd>{esc(_registry_line(entry, registry, lang))}</dd><dt>{esc(t['hash'])}</dt><dd><code>{digest}</code></dd></dl>"
            f"<div><b>{esc(t['quotes'])}</b></div>" + ("".join(f"<p><q>{esc(q)}</q></p>" for q in quotes) or f"<p>{esc(t['none'])}</p>")
            + (f"<div><b>{esc(t['art23'])}</b></div><ul>{ad_rows}</ul>" if ad_rows else "") + "</section>")
    root = manifest(hashes)
    note = ""
    if anchor and anchor.get("manifest") == root:
        note = (f"<p><b>{esc(t['chain'])}</b>: {esc(anchor['cluster'])} · <a href=\"{esc(anchor['explorer'])}\">{esc(anchor['signature'][:24])}…</a> · {esc(local(anchor.get('anchored_at', '')))} ({tz}). "
                f"{esc(t['chainhow'])} <code>{esc(anchor['memo'])}</code></p>")
    law = "".join(f"<li>{esc(x)}</li>" for x in t["law"])
    signed = _signature_block(signature, root, hashes, t) if signature else ""
    return (f"<!doctype html><html lang=\"{lang}\"><meta charset=\"utf-8\"><title>{esc(t['title'])}</title><style>{STYLE}</style><body>"
            f"<h1>{esc(t['title'])}</h1><div class=\"sub\">{esc(t['sub'])} · {esc(t['when'])}: {local(now)} ({tz}) · {esc(t['n'])}: {len(entries)}</div>"
            f"<div><b>{esc(t['basis'])}</b></div><ul>{law}</ul>{''.join(parts)}"
            f"<div class=\"foot\"><div><b>{esc(t['manifest'])}</b>: <code>{root}</code></div>{note}{signed}<p>{esc(t['how'])}</p><p>{esc(t['disc'])}</p></div></body></html>")
