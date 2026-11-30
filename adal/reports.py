"""Specialist outputs built from the registry and the monitoring feed: tables, JSON, briefing."""
import html
import json
from collections import Counter
from datetime import datetime, timezone

from adal.timefmt import LABEL, local

from adal.match import Complex

LABELS = {
    "ru": {
        "flag": {"no_permit": "Нет разрешения", "unknown_object": "ЖК нет в реестре", "preliminary_contract": "Предварительный договор",
                 "early_booking": "Бронь", "direct_installment": "Рассрочка от застройщика", "share_scheme": "Долевая/инвестиционная схема",
                 "developer_mismatch": "Застройщик не совпадает", "price_anomaly": "Цена ниже 75% медианы", "completed": "Дом сдан"},
        "risk": {"red": "Высокий риск", "yellow": "Есть риски", "green": "Явных рисков нет", "insufficient_data": "Недостаточно данных", "not_applicable": "Дом сдан"},
        "stage": {"building": "строится", "completed": "сдан", "problem": "проблемный", "unknown": "не определён"},
        "basis": {"confirmed_absent": "разрешения нет (подтверждено)", "permit": "разрешение акимата", "guarantee": "гарантия КЖК", "unknown": "неизвестно"},
        "prio": {"high": "Проверить первым", "medium": "Проверить", "low": "Справочно", "info": "Официально"},
    },
    "kk": {
        "flag": {"no_permit": "Рұқсат жоқ", "unknown_object": "ТК реестрде жоқ", "preliminary_contract": "Алдын ала шарт", "early_booking": "Бронь",
                 "direct_installment": "Құрылысшыдан бөліп төлеу", "share_scheme": "Үлестік/инвестициялық схема", "developer_mismatch": "Құрылысшы сәйкес емес",
                 "price_anomaly": "Баға медианың 75%-дан төмен", "completed": "Үй пайдалануға берілген"},
        "risk": {"red": "Жоғары қауіп", "yellow": "Тәуекелдер бар", "green": "Айқын тәуекел жоқ", "insufficient_data": "Деректер жеткіліксіз", "not_applicable": "Үй пайдалануға берілген"},
        "stage": {"building": "салынып жатыр", "completed": "пайдалануға берілген", "problem": "проблемалық", "unknown": "анықталмаған"},
        "basis": {"confirmed_absent": "рұқсат жоқ (расталған)", "permit": "әкімдік рұқсаты", "guarantee": "ТҮК кепілдігі", "unknown": "белгісіз"},
        "prio": {"high": "Алдымен тексеру", "medium": "Тексеру", "low": "Анықтама", "info": "Ресми"},
    },
}
SCHEMES = ("preliminary_contract", "early_booking", "direct_installment", "share_scheme")


def is_problem(item: Complex) -> bool:
    return item.construction_status in ("building", "unknown", "problem") and item.basis_status not in ("permit", "guarantee")


def _ads_by_complex(feed: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for entry in feed.get("items", []):
        cid = (entry.get("prediction") or {}).get("complex_id")
        if cid:
            out.setdefault(cid, []).append(entry)
    return out


def problem_complexes(registry: list[Complex], feed: dict) -> list[dict]:
    ads = _ads_by_complex(feed)
    rows = []
    for item in registry:
        if not is_problem(item):
            continue
        related = ads.get(item.complex_id, [])
        schemes = sorted({f for a in related for f in a["prediction"]["flags"] if f in SCHEMES})
        rows.append({"complex_id": item.complex_id, "name": item.names[0], "developer": item.developer, "bin": item.developer_bin,
                     "address": item.address, "stage": item.construction_status, "basis": item.basis_status, "ads": len(related),
                     "schemes": schemes, "conflict": "КОНФЛИКТ" in item.document_ref, "status_date": item.valid_from,
                     "source": item.source_ref.split(";")[0]})
    rows.sort(key=lambda r: (-(r["basis"] == "confirmed_absent"), -r["ads"], r["name"]))
    return rows


def catalog_candidates(feed: dict) -> list[dict]:
    """Catalogue complexes that are absent from the registry of objects with a legal basis."""
    return [e for e in feed.get("items", []) if e.get("kind") == "catalog" and e.get("priority") in ("high", "medium")
            and (e.get("prediction") or {}).get("match_status") == "not_found"]


def workbook(registry: list[Complex], feed: dict, lang: str = "ru", scope: str = "problem") -> dict[str, list[list]]:
    lab = LABELS[lang]
    head1 = (["ЖК", "Застройщик", "БИН", "Адрес", "Стадия", "Основание", "Объявлений в ленте", "Схемы оплаты", "Конфликт источников", "Статус на дату", "Источник"]
             if lang == "ru" else ["ТК", "Құрылысшы", "БСН", "Мекенжай", "Кезең", "Негіздеме", "Лентадағы хабарландыру", "Төлем схемалары", "Дереккөздер қайшылығы", "Мәртебе күні", "Дереккөз"])
    rows1 = [head1] + [[r["name"], r["developer"], r["bin"], r["address"], lab["stage"].get(r["stage"], r["stage"]), lab["basis"].get(r["basis"], r["basis"]),
                        r["ads"], ", ".join(lab["flag"][s] for s in r["schemes"]), "да" if r["conflict"] and lang == "ru" else ("иә" if r["conflict"] else ""),
                        r["status_date"], r["source"]] for r in problem_complexes(registry, feed)]
    head2 = (["Приоритет", "Тип", "Название", "Застройщик", "Риск", "Флаги", "Цитата-доказательство", "Ссылка", "Дата"]
             if lang == "ru" else ["Басымдық", "Түрі", "Атауы", "Құрылысшы", "Қауіп", "Белгілер", "Дәйексөз-дәлел", "Сілтеме", "Күні"])
    items = feed.get("items", []) if scope == "all" else [e for e in feed.get("items", []) if e.get("priority") in ("high", "medium")]
    rows2 = [head2]
    for e in items:
        p = e.get("prediction") or {"flags": [], "evidence": []}
        quote = next((x["quote"] for x in p.get("evidence", []) if x["type"] == "text"), "")
        rows2.append([lab["prio"].get(e["priority"], e["priority"]), e["kind"], e["title"], e.get("developer", ""), lab["risk"].get(p.get("risk", ""), ""),
                      ", ".join(lab["flag"].get(f, f) for f in p.get("flags", [])), quote, e.get("url", ""), e.get("published_at") or (e.get("fetched_at") or "")[:10]])
    meta = [["Параметр" if lang == "ru" else "Параметр", "Значение" if lang == "ru" else "Мәні"],
            ["Сформировано", local(datetime.now(timezone.utc)) + " (" + LABEL + ")"], ["Последнее сканирование", local(feed.get("scanned_at")) or "—"],
            ["Источники", "Korter; Telegram Мангистау; публичные посты Instagram; реестр ЖК Актау"],
            ["Оговорка", "Отсутствие ЖК в реестре основания является поводом проверить, а не доказательством нарушения. Статусы действительны на дату источника."]]
    return {("Проблемные ЖК" if lang == "ru" else "Мәселелі ТК"): rows1, ("Лента" if lang == "ru" else "Лента"): rows2, "Meta": meta}


def export_json(registry: list[Complex], feed: dict) -> bytes:
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "scanned_at": feed.get("scanned_at"),
               "problem_complexes": problem_complexes(registry, feed), "feed": feed.get("items", []),
               "disclaimer": "Absence from the registry is a reason to verify, not proof of a violation."}
    return json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")


def briefing(registry: list[Complex], feed: dict, lang: str = "ru") -> dict:
    """Structured briefing: title, summary lines, priority table, conflicts, checklist, sources."""
    lab = LABELS[lang]
    problems = problem_complexes(registry, feed)
    prio = Counter(e.get("priority") for e in feed.get("items", []))
    conflicts = [p for p in problems if p["conflict"]] + [r for r in registry if "КОНФЛИКТ" in r.document_ref and not is_problem(r)]
    confirmed = [p for p in problems if p["basis"] == "confirmed_absent" and not p["conflict"]]
    cands = catalog_candidates(feed)
    ru = lang == "ru"
    summary = [
        (f"В реестре Актау {len(registry)} ЖК; без подтверждённого основания продажи: {len(problems)}." if ru
         else f"Ақтау реестрінде {len(registry)} ТК; сату негіздемесі расталмаған: {len(problems)}."),
        (f"Подтверждённо без разрешения (официальный список от 02.09.2026): {len(confirmed)}." if ru else f"Рұқсатсыз екені расталған (ресми тізім, 02.09.2026): {len(confirmed)}."),
        (f"Источники расходятся по {len(conflicts)} ЖК, статус требует проверки." if ru else f"{len(conflicts)} ТК бойынша дереккөздер сәйкес келмейді, мәртебені тексеру керек."),
        (f"В ленте мониторинга: проверить первыми {prio.get('high', 0)}, проверить {prio.get('medium', 0)}." if ru else f"Мониторинг лентасында: алдымен тексеру {prio.get('high', 0)}, тексеру {prio.get('medium', 0)}."),
        (f"Каталог: ЖК вне реестра основания и со стадией «строится» или без данных: {len(cands)}." if ru else f"Каталог: негіздеме реестрінен тыс, «салынып жатыр» не деректері жоқ ТК: {len(cands)}."),
    ]
    head = (["ЖК", "Застройщик", "Стадия", "Основание", "Объявлений", "Схемы"] if ru else ["ТК", "Құрылысшы", "Кезең", "Негіздеме", "Хабарландыру", "Схемалар"])
    table = [[p["name"], p["developer"], lab["stage"].get(p["stage"], p["stage"]), lab["basis"].get(p["basis"], p["basis"]) + (" ⚠" if p["conflict"] else ""),
              p["ads"], ", ".join(lab["flag"][s] for s in p["schemes"]) or "—"] for p in problems[:12]]
    checklist = ([
        "Запросить у застройщиков из списка копию разрешения на привлечение денег дольщиков или договора гарантии (закон № 486-V «О долевом участии в жилищном строительстве»).",
        "Сверить статус спорных ЖК (Ақбосаға, TaRas) по акту ввода и по очередям строительства.",
        "Направить предупреждение о недопустимости предварительных договоров и брони в рекламе подтверждённых ЖК.",
        "Повторить сканирование перед совещанием: реестр и реклама меняются ежедневно.",
    ] if ru else [
        "Тізімдегі құрылысшылардан үлескерлердің ақшасын тартуға рұқсаттың немесе кепілдік шартының көшірмесін сұрау (№ 486-V «Тұрғын үй құрылысына үлестік қатысу туралы» заң).",
        "Дауды ТК (Ақбосаға, TaRas) мәртебесін пайдалануға беру актісі және құрылыс кезектері бойынша салыстыру.",
        "Расталған ТК жарнамасында алдын ала шарт пен бронь жүргізуге болмайтыны туралы ескерту жолдау.",
        "Кеңес алдында сканерлеуді қайталау: реестр мен жарнама күн сайын өзгереді.",
    ])
    sources = (f"Источники: Korter, Telegram-канал Центра общественных коммуникаций Мангистау, публичные посты Instagram, реестр ЖК Актау. Последнее сканирование: {feed.get('scanned_at') or '—'}."
               if ru else f"Дереккөздер: Korter, Маңғыстау қоғамдық коммуникациялар орталығының Telegram-арнасы, Instagram-дағы ашық жазбалар, Ақтау ТК реестрі. Соңғы сканерлеу: {feed.get('scanned_at') or '—'}.")
    disclaimer = ("Отсутствие ЖК в реестре основания является поводом проверить, а не доказательством нарушения. Документ подготовлен автоматически и требует проверки специалистом."
                  if ru else "ТК-ның негіздеме реестрінде болмауы бұзушылықтың дәлелі емес, тексеру себебі. Құжат автоматты түрде дайындалған, маман тексеруі керек.")
    return {"lang": lang, "title": ("Брифинг: реклама ЖК без разрешений, Актау" if ru else "Брифинг: рұқсатсыз ТК жарнамасы, Ақтау"),
            "date": datetime.now().strftime("%d.%m.%Y"), "summary": summary, "head": head, "table": table,
            "checklist": checklist, "sources": sources, "disclaimer": disclaimer}


def briefing_markdown(data: dict) -> str:
    lines = [f"# {data['title']}", f"_{data['date']}_", "", "## " + ("Главное" if data["lang"] == "ru" else "Негізгі"), ""]
    lines += [f"- {s}" for s in data["summary"]] + [""]
    lines += ["| " + " | ".join(data["head"]) + " |", "|" + "---|" * len(data["head"])]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in data["table"]] + ["", "## " + ("Что сделать" if data["lang"] == "ru" else "Не істеу керек"), ""]
    lines += [f"{i}. {c}" for i, c in enumerate(data["checklist"], start=1)] + ["", data["sources"], "", f"_{data['disclaimer']}_", ""]
    return "\n".join(lines)


def briefing_html(data: dict) -> str:
    e = html.escape
    rows = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>" for row in data["table"])
    return (f"<!doctype html><html lang=\"ru\"><meta charset=\"utf-8\"><title>{e(data['title'])}</title>"
            "<style>body{font:15px/1.6 system-ui,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;color:#14161b}h1{font-size:28px;margin:0}"
            "table{border-collapse:collapse;width:100%;margin:16px 0}th,td{border-bottom:1px solid #ddd;padding:8px 10px;text-align:left;vertical-align:top;font-size:14px}"
            "th{background:#f3f3f6}.d{color:#666}.n{color:#666;font-size:13px}@media print{body{margin:0}}</style>"
            f"<h1>{e(data['title'])}</h1><p class=\"d\">{e(data['date'])}</p><ul>" + "".join(f"<li>{e(s)}</li>" for s in data["summary"]) + "</ul>"
            f"<table><thead><tr>{''.join(f'<th>{e(h)}</th>' for h in data['head'])}</tr></thead><tbody>{rows}</tbody></table><ol>"
            + "".join(f"<li>{e(c)}</li>" for c in data["checklist"]) + f"</ol><p>{e(data['sources'])}</p><p class=\"n\">{e(data['disclaimer'])}</p></html>")
