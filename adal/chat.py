"""Assistant for visitors and specialists.

Design: the model never writes facts. Intent is found by rules (ru/kk); when rules fail, KazLLM may only
pick one word from a fixed whitelist. Every answer is built by code from the registry, the feed and the
checker, so numbers, sources and quotes are always real.
"""
import re

from adal.knowledge import SOURCES, answer as knowledge_answer, topic_for
from adal.llm import LlmConfig, LlmUnavailable, chat as llm_chat
from adal.ad_law import check_ad, labels as ad_labels
from adal.match import Complex, match_complex
from adal.pipeline import EXPLAIN, QUESTIONS, _lookup_key, check
from adal.qa import answer as qa_answer
from adal.reports import LABELS, briefing, catalog_candidates, problem_complexes
from adal.risk import assess

KAZAKH_LETTERS = re.compile(r"[әғқңөұүһі]", re.IGNORECASE)
PUBLIC_INTENTS = ("lookup", "check_text", "list_public", "help")
SPECIALIST_INTENTS = ("export_excel", "export_json", "briefing", "scan", "top", "conflicts", "stats", "letter", "complex_detail")
PATTERNS = {
    "export_excel": r"excel|эксель|xlsx|выгруз|таблиц|кесте|жүкте|экспорт",
    "export_json": r"json",
    "briefing": r"брифинг|отч[её]т|справк|совещан|встреч|meeting|сводк|есеп|баяндама|жиын|кеңес",
    "scan": r"скан|обнови|запусти мониторинг|сканер|жаңарт|мониторингті іске",
    "top": r"приоритет|первым|\bтоп\b|срочно|самые опасн|что проверить|алдымен|басымдық|ең қауіпті",
    "conflicts": r"конфликт|расхожд|противореч|сәйкес келмейд|қайшылық",
    "letter": r"письм|запрос застройщ|уведомлен|проект письма|хат",
    "stats": r"сколько|статистик|цифр|қанша|санақ",
    "list_public": r"какие жк|список жк|жк без разрешени|қандай тк|тізім|перечень",
    "help": r"привет|здравств|салем|сәлем|помощь|что умеешь|что ты умеешь|көмек|не істей аласың|команды",
}
ORDER = ("export_json", "export_excel", "briefing", "scan", "conflicts", "letter", "top", "stats", "list_public")

T = {
    "ru": {
        "hello_v": "Здравствуйте! Я помогу проверить жилой комплекс в Актау. Назовите ЖК или вставьте текст объявления.",
        "hello_s": "Готов к работе. Могу выгрузить таблицу, составить брифинг, показать приоритеты, запустить сканирование или разобрать любой ЖК.",
        "need_login": "Выгрузки и отчёты доступны специалистам. Войдите по коду доступа.",
        "unknown": "Не понял запрос. Назовите ЖК, вставьте текст объявления или спросите, как проверить застройщика.",
        "not_in_registry": "Этого ЖК нет в нашем реестре. Это не значит, что он безопасен: проверьте его на портале КЖК, раздел «Объекты долевого строительства».",
        "safe_q": "Безопасно ли покупать",
        "stage": "Стадия", "basis": "Основание продажи", "dev": "Застройщик", "bin": "БИН", "addr": "Адрес", "asof": "Статус по источнику от", "source": "Источник",
        "conflict": "Источники расходятся: статус ЖК требует проверки.",
        "buyer_red": "Любая оплата до ввода дома без разрешения акимата или гарантии КЖК не защищена законом. Бронь, предварительный договор и «рассрочка напрямую» в таком случае не дают прав на квартиру.",
        "buyer_ok": "Дом введён в эксплуатацию: схемы долевого строительства не применяются. Проверьте право собственности продавца и отсутствие залога.",
        "buyer_unknown": "Статус ЖК не определён из-за расхождения источников. Запросите у продавца документ-основание и номер объекта в реестре.",
        "buyer_permit": "Основание продажи подтверждено в реестре. Сверьте реквизиты договора с реестром.",
        "ask": "Что спросить у продавца: номер разрешения акимата или договора гарантии КЖК, застройщика и его БИН, объект в реестре на homeportal.kz.",
        "unk_title": "ЖК нет в нашем реестре",
        "unk_text": "Это не значит, что объект безопасен. В реестре {n} ЖК Актау из официальных списков и открытых каталогов, а этого комплекса среди них нет. Проверьте его на портале КЖК и запросите у продавца документы. Название (без текста объявления и телефонов) попадёт в очередь специалиста для проверки и добавления в реестр.",
        "ask_title": "Что спросить у продавца",
        "ask_items": ["Номер и дату разрешения акимата или договора гарантии КЖК", "Полное название застройщика и его БИН", "Найдите объект в разделе «Объекты долевого строительства» на портале КЖК", "Договор долевого участия и подтверждение, что он учтён в акимате"],
        "howto": ["Законных способов привлекать деньги дольщиков три: гарантия Единого оператора (КЖК), решение банка второго уровня плюс разрешение акимата, либо готовый каркас дома плюс разрешение акимата.",
                  "Бронь, предварительный договор, инвестиционное соглашение и «рассрочка напрямую» до ввода дома законной защиты не дают.",
                  "Проверить объект можно на homeportal.kz (реестр объектов долевого строительства) или в eGov mobile."],
        "list_public": "В нашем реестре {n} ЖК Актау без подтверждённого разрешения или гарантии (по официальному списку Управления от 02.09.2026 и открытым каталогам):",
        "list_note": "Это справочная информация, она может устареть. Перед сделкой проверьте объект на портале КЖК.",
        "text_hint": "Вставьте текст объявления целиком, и я найду ЖК, схемы оплаты и приведу цитаты.",
        "scan_started": "Запустил сканирование открытых источников. Через минуту обновлю данные: спросите «приоритеты» или «брифинг».",
        "scan_busy": "Сканирование уже идёт. Подождите несколько секунд.",
        "export_ready": "Готово. Скачать:", "xlsx": "Excel: проблемные ЖК и лента", "json": "JSON: полные данные", "md": "Брифинг (Markdown)", "htmlr": "Брифинг (печать, PDF)",
        "top_title": "Проверить первыми:", "no_top": "Сейчас нет записей с высоким приоритетом. Запустите сканирование.",
        "conflicts_title": "ЖК со спорным статусом (источники расходятся):", "no_conflicts": "Спорных статусов не найдено.",
        "stats": "Сводка", "cand": "Каталог: ЖК вне реестра основания", "ads": "объявлений",
        "letter_title": "Проект письма застройщику (черновик, требует проверки юристом):",
        "letter": ("Уважаемый(ая) руководитель {dev}!\n\nУправлением выявлена реклама жилого комплекса «{name}» с предложением приобрести жильё до ввода дома в эксплуатацию. "
                   "В соответствии с Законом РК от 07.04.2016 № 486-V «О долевом участии в жилищном строительстве» привлечение денег дольщиков допускается только при наличии "
                   "гарантии Единого оператора, либо решения банка второго уровня и разрешения акимата, либо завершённого каркаса дома и разрешения акимата.\n\n"
                   "Просим в срок до ____ представить копии подтверждающих документов и сведения о способах оплаты, предлагаемых покупателям. До получения документов просим приостановить рекламу бронирования и предварительных договоров.\n\n"
                   "Основание: информация из открытых источников ({src}).\n\n[должность, подпись]"),
        "which": "Уточните ЖК: ",
    },
    "kk": {
        "hello_v": "Сәлеметсіз бе! Ақтаудағы тұрғын үй кешенін тексеруге көмектесемін. ТК атауын жазыңыз немесе хабарландыру мәтінін қойыңыз.",
        "hello_s": "Жұмысқа дайынмын. Кестені жүктей аламын, брифинг жасай аламын, басымдықтарды көрсете аламын, сканерлеуді іске қоса аламын немесе кез келген ТК-ны талдай аламын.",
        "need_login": "Жүктеулер мен есептер мамандарға қолжетімді. Қол жеткізу коды арқылы кіріңіз.",
        "unknown": "Сұрауды түсінбедім. ТК атауын жазыңыз, хабарландыру мәтінін қойыңыз немесе құрылысшыны қалай тексеру керегін сұраңыз.",
        "not_in_registry": "Бұл ТК біздің реестрде жоқ. Бұл оның қауіпсіз екенін білдірмейді: ТҮК порталында, «Үлестік құрылыс объектілері» бөлімінде тексеріңіз.",
        "safe_q": "Сатып алу қауіпсіз бе",
        "stage": "Кезең", "basis": "Сату негіздемесі", "dev": "Құрылысшы", "bin": "БСН", "addr": "Мекенжай", "asof": "Дереккөз күні бойынша мәртебе", "source": "Дереккөз",
        "conflict": "Дереккөздер сәйкес келмейді: ТК мәртебесін тексеру керек.",
        "buyer_red": "Үйді пайдалануға бергенге дейін әкімдік рұқсатынсыз немесе ТҮК кепілдігінсіз кез келген төлем заңмен қорғалмайды. Мұндайда бронь, алдын ала шарт және «құрылысшыдан тікелей бөліп төлеу» пәтерге құқық бермейді.",
        "buyer_ok": "Үй пайдалануға берілген: үлестік құрылыс схемалары қолданылмайды. Сатушының меншік құқығын және кепіл жоқтығын тексеріңіз.",
        "buyer_unknown": "Дереккөздер сәйкес келмегендіктен ТК мәртебесі анықталмаған. Сатушыдан негіздеме құжатын және реестрдегі нысан нөмірін сұраңыз.",
        "buyer_permit": "Сату негіздемесі реестрде расталған. Шарт деректемелерін реестрмен салыстырыңыз.",
        "ask": "Сатушыдан не сұрау керек: әкімдік рұқсатының немесе ТҮК кепілдік шартының нөмірі, құрылысшы және оның БСН-і, homeportal.kz сайтындағы реестрдегі нысан.",
        "unk_title": "ТК біздің реестрде жоқ",
        "unk_text": "Бұл нысанның қауіпсіз екенін білдірмейді. Реестрде ресми тізімдер мен ашық каталогтардағы {n} Ақтау ТК бар, ал бұл кешен олардың арасында жоқ. Оны ТҮК порталында тексеріп, сатушыдан құжаттарды сұраңыз. Атауы (хабарландыру мәтінінсіз және телефондарсыз) маманның тексеру және реестрге қосу кезегіне түседі.",
        "ask_title": "Сатушыдан не сұрау керек",
        "ask_items": ["Әкімдік рұқсатының немесе ТҮК кепілдік шартының нөмірі мен күні", "Құрылысшының толық атауы және БСН-і", "Нысанды ТҮК порталындағы «Үлестік құрылыс объектілері» бөлімінен табыңыз", "Үлестік қатысу шарты және оның әкімдікте есепке алынғанын растау"],
        "howto": ["Үлескерлердің ақшасын тартудың заңды жолы үшеу: Бірыңғай оператордың (ТҮК) кепілдігі, екінші деңгейдегі банктің шешімі мен әкімдік рұқсаты, не үйдің дайын каркасы мен әкімдік рұқсаты.",
                  "Бронь, алдын ала шарт, инвестициялық келісім және «құрылысшыдан тікелей бөліп төлеу» үй пайдалануға берілгенге дейін заңды қорғау бермейді.",
                  "Нысанды homeportal.kz сайтында (үлестік құрылыс нысандарының реестрі) немесе eGov mobile-да тексеруге болады."],
        "list_public": "Біздің реестрде рұқсаты немесе кепілдігі расталмаған {n} Ақтау ТК (Басқармының 02.09.2026 ресми тізімі және ашық каталогтар бойынша):",
        "list_note": "Бұл анықтамалық ақпарат, ол ескіруі мүмкін. Мәміле алдында нысанды ТҮК порталында тексеріңіз.",
        "text_hint": "Хабарландыру мәтінін толық қойыңыз, мен ТК-ны, төлем схемаларын тауып, дәйексөз келтіремін.",
        "scan_started": "Ашық дереккөздерді сканерлеуді іске қостым. Бір минуттан кейін деректерді жаңартамын: «басымдықтар» немесе «брифинг» деп сұраңыз.",
        "scan_busy": "Сканерлеу жүріп жатыр. Бірнеше секунд күтіңіз.",
        "export_ready": "Дайын. Жүктеу:", "xlsx": "Excel: мәселелі ТК және лента", "json": "JSON: толық дерек", "md": "Брифинг (Markdown)", "htmlr": "Брифинг (басып шығару, PDF)",
        "top_title": "Алдымен тексеру керек:", "no_top": "Қазір жоғары басымдықты жазба жоқ. Сканерлеуді іске қосыңыз.",
        "conflicts_title": "Мәртебесі даулы ТК (дереккөздер сәйкес келмейді):", "no_conflicts": "Даулы мәртебе табылмады.",
        "stats": "Қорытынды", "cand": "Каталог: негіздеме реестрінен тыс ТК", "ads": "хабарландыру",
        "letter_title": "Құрылысшыға хаттың жобасы (қолжазба, заңгер тексеруі керек):",
        "letter": ("{dev} басшысына!\n\nБасқарма «{name}» тұрғын үй кешенінің жарнамасын анықтады: үй пайдалануға берілгенге дейін тұрғын үй сатып алу ұсынылады. "
                   "ҚР 2016 жылғы 7 сәуірдегі № 486-V «Тұрғын үй құрылысына үлестік қатысу туралы» Заңына сәйкес үлескерлердің ақшасын тартуға Бірыңғай оператордың кепілдігі болғанда, "
                   "не екінші деңгейдегі банктің шешімі мен әкімдік рұқсаты болғанда, не үйдің аяқталған каркасы мен әкімдік рұқсаты болғанда ғана жол беріледі.\n\n"
                   "____ дейін растайтын құжаттардың көшірмелерін және сатып алушыларға ұсынылатын төлем тәсілдері туралы мәліметтерді ұсынуды сұраймыз. Құжаттар келгенге дейін бронь мен алдын ала шарт жарнамасын тоқтата тұруды сұраймыз.\n\n"
                   "Негіздеме: ашық дереккөздердегі ақпарат ({src}).\n\n[лауазымы, қолы]"),
        "which": "ТК-ны нақтылаңыз: ",
    },
}


def detect_lang(message: str, ui_lang: str) -> str:
    return "kk" if KAZAKH_LETTERS.search(message) else ui_lang if ui_lang in T else "ru"


def classify(message: str, *, specialist: bool) -> str | None:
    text = message.lower()
    for intent in ORDER:
        if re.search(PATTERNS[intent], text):
            return intent  # specialist intents without a login are answered with a hint in respond()
    topic = topic_for(text)
    if topic:
        return "howto:" + topic
    return "help" if re.search(PATTERNS["help"], text) else None


def _llm_intent(message: str, config: LlmConfig | None, allowed: tuple[str, ...]) -> str | None:
    if config is None or not config.api_key:
        return None
    prompt = ("Выбери ОДНО слово из списка, которое лучше всего описывает запрос пользователя: " + ", ".join(allowed) +
              ". Ответь только этим словом.\n\nЗапрос: " + message)
    try:
        answer = llm_chat(config, [{"role": "user", "content": prompt}], retries=2).strip().lower()
    except LlmUnavailable:
        return None
    word = re.sub(r"[^a-z_]", "", answer.split()[0]) if answer else ""
    return word if word in allowed else None


def _row(label: str, value: str) -> list[str]:
    return [label, value or "—"]


def complex_block(item: Complex, lang: str, specialist: bool, feed: dict) -> dict:
    t, lab = T[lang], LABELS[lang]
    result = assess(match_status="matched", construction_status=item.construction_status, basis_status=item.basis_status,
                    text_flags=frozenset(), developer_mismatch=False, price_anomaly=False)
    conflict = "КОНФЛИКТ" in item.document_ref
    if conflict:
        verdict_text, risk = t["buyer_unknown"], "insufficient_data"
    elif result.risk == "not_applicable":
        verdict_text, risk = t["buyer_ok"], "not_applicable"
    elif item.basis_status in ("permit", "guarantee"):
        verdict_text, risk = t["buyer_permit"], "green"
    else:
        verdict_text, risk = t["buyer_red"], "yellow"
    rows = [_row(t["dev"], item.developer if item.developer != "unknown" else ""), _row(t["bin"], item.developer_bin if item.developer_bin != "unknown" else ""),
            _row(t["addr"], item.address if item.address != "unknown" else ""), _row(t["stage"], lab["stage"].get(item.construction_status, "")),
            _row(t["basis"], lab["basis"].get(item.basis_status, "")), _row(t["asof"], item.valid_from)]
    block = {"type": "verdict", "risk": risk, "title": item.names[0], "sub": f"{t['safe_q']}? " + lab["risk"][risk], "rows": rows,
             "text": verdict_text, "note": t["conflict"] if conflict else "", "link": {"label": t["source"], "url": _first_url(item.source_ref)}}
    if specialist:
        ads = [e for e in feed.get("items", []) if (e.get("prediction") or {}).get("complex_id") == item.complex_id]
        block["ads"] = [{"title": e["title"], "url": e.get("url", ""), "source": e["source"], "flags": [lab["flag"].get(f, f) for f in e["prediction"]["flags"]],
                         "quote": next((x["quote"] for x in e["prediction"]["evidence"] if x["type"] == "text"), "")} for e in ads[:6]]
    return block


def _first_url(ref: str) -> str:
    match = re.search(r"https?://[^\s;)]+", ref)
    return match.group(0) if match else ""


def _unknown_blocks(t: dict, lang: str, count: int) -> list[dict]:
    return [{"type": "callout", "tone": "amber", "title": t["unk_title"], "text": t["unk_text"].format(n=count)},
            {"type": "checklist", "title": t["ask_title"], "items": t["ask_items"], "links": [{"label": SOURCES[k][lang], "url": SOURCES[k]["url"]} for k in ("homeportal", "bin")]}]


def respond(message: str, *, lang: str, specialist: bool, registry: list[Complex], feed: dict, scan_running: bool = False,
            llm: LlmConfig | None = None, qa_llm: LlmConfig | None = None, strict_lang: bool = False) -> dict:
    lang = (lang if lang in T else "ru") if strict_lang else detect_lang(message, lang)
    t = T[lang]
    text = message.strip()
    mention = match_complex(text, registry)
    intent = classify(text, specialist=specialist)
    long_text = len(text) > 140 or text.count("\n") >= 2 or (mention.status != "insufficient_data" and len(text) > 70)

    if long_text and intent not in ("export_excel", "export_json", "briefing"):
        intent = "check_text"
    elif mention.complex and intent in (None, "stats", "howto:ways"):
        intent = "complex_detail" if specialist else "lookup"
    elif mention.status == "not_found" and intent in (None, "stats"):
        intent = "lookup"
    elif intent is None:
        allowed = PUBLIC_INTENTS + (SPECIALIST_INTENTS if specialist else ())
        intent = _llm_intent(text, llm, allowed) or "unknown"
        if intent == "complex_detail" or intent == "lookup":
            intent = "unknown" if not mention.complex else intent

    if intent in SPECIALIST_INTENTS and not specialist and intent != "complex_detail":
        return {"blocks": [{"type": "text", "text": t["need_login"]}], "intent": intent, "suggestions": _suggestions(lang, False)}

    blocks: list[dict] = []
    action: str | None = None
    unknown_mention: str | None = None
    if intent == "help":
        blocks.append({"type": "text", "text": t["hello_s"] if specialist else t["hello_v"]})
    elif intent in ("lookup", "complex_detail") and mention.complex:
        blocks.append(complex_block(mention.complex, lang, specialist and intent == "complex_detail", feed))
        if not specialist:
            blocks.append({"type": "checklist", "title": t["ask_title"], "items": t["ask_items"],
                           "links": [{"label": SOURCES[k][lang], "url": SOURCES[k]["url"]} for k in ("homeportal", "bin")]})
    elif intent == "lookup" or (intent == "complex_detail" and not mention.complex):
        blocks.append({"type": "text", "text": t["not_in_registry"] if text else t["unknown"]})
        blocks.append({"type": "sources", "items": [{"label": SOURCES[k][lang], "url": SOURCES[k]["url"]} for k in ("homeportal", "law")]})
        unknown_mention = text[:60] if text else None
    elif intent == "check_text":
        pred = check(text, registry=registry, llm=None)
        lab = LABELS[lang]
        item = next((r for r in registry if r.complex_id == pred["complex_id"]), None)
        quotes = [e["quote"] for e in pred["evidence"] if e["type"] == "text"]
        rows = [_row(t["dev"], item.developer if item and item.developer != "unknown" else ""), _row(t["stage"], lab["stage"].get(item.construction_status, "") if item else ""),
                _row(t["basis"], lab["basis"].get(item.basis_status, "") if item else "")]
        blocks.append({"type": "verdict", "risk": pred["risk"], "title": item.names[0] if item else "—", "sub": lab["risk"][pred["risk"]], "rows": rows,
                       "flags": [lab["flag"].get(f, f) for f in pred["flags"]], "quotes": quotes, "text": pred["advice_kk" if lang == "kk" else "advice_ru"],
                       "note": t["conflict"] if item and "КОНФЛИКТ" in item.document_ref else "",
                       "ad23": check_ad(text, registry), "ad23_labels": ad_labels(lang),
                       "explain": EXPLAIN[pred["risk"]][lang == "kk"], "questions": QUESTIONS["kk" if lang == "kk" else "ru"][:5 if pred["risk"] in ("red", "yellow", "insufficient_data") else 3],
                       "link": {"label": t["source"], "url": _first_url(item.source_ref)} if item else None})
        if pred["match_status"] != "matched":
            blocks += _unknown_blocks(t, lang, len(registry))
            unknown_mention = (_lookup_key(text) or None) if pred["match_status"] == "not_found" else None
    elif intent.startswith("howto:"):
        data = knowledge_answer(intent.split(":", 1)[1], lang)
        blocks += [{"type": "heading", "text": data["title"]}] + [{"type": "text", "text": para} for para in data["paras"]]
        blocks.append({"type": "sources", "items": data["sources"]})
    elif intent == "list_public":
        rows = problem_complexes(registry, feed)
        unknown = "—"
        lines = [f"{r['name']} · {r['developer'] if r['developer'] != 'unknown' else unknown}" + (f" · {r['address']}" if r["address"] != "unknown" else "") for r in rows]
        blocks += [{"type": "text", "text": t["list_public"].format(n=len(rows))}, {"type": "list", "items": lines}, {"type": "text", "text": t["list_note"]},
                   {"type": "sources", "items": [{"label": SOURCES[k][lang], "url": SOURCES[k]["url"]} for k in ("list", "homeportal")]}]
    elif intent in ("export_excel", "export_json", "briefing"):
        links = []
        if intent in ("export_excel", "briefing"):
            links.append({"label": t["xlsx"], "href": f"/api/export/xlsx?lang={lang}", "name": "adal-baspana.xlsx"})
        if intent in ("export_json", "briefing"):
            links.append({"label": t["json"], "href": "/api/export/json", "name": "adal-baspana.json"})
        if intent == "briefing":
            data = briefing(registry, feed, lang)
            blocks += [{"type": "text", "text": data["title"] + " · " + data["date"]}, {"type": "list", "items": data["summary"]},
                       {"type": "table", "head": data["head"], "rows": data["table"][:6]}, {"type": "list", "items": data["checklist"]}]
            links += [{"label": t["md"], "href": f"/api/report?format=md&lang={lang}", "name": "briefing.md"},
                      {"label": t["htmlr"], "href": f"/api/report?format=html&lang={lang}", "name": "briefing.html", "open": True}]
        blocks += [{"type": "text", "text": t["export_ready"]}, {"type": "actions", "items": links}]
    elif intent == "scan":
        action = "scan"
        blocks.append({"type": "text", "text": t["scan_busy"] if scan_running else t["scan_started"]})
    elif intent == "top":
        top = [e for e in feed.get("items", []) if e.get("priority") == "high"][:7]
        lab = LABELS[lang]
        blocks.append({"type": "text", "text": t["top_title"] if top else t["no_top"]})
        if top:
            blocks.append({"type": "table", "head": ["", "", ""], "rows": [[e["title"][:70], lab["risk"].get((e.get("prediction") or {}).get("risk", ""), ""),
                           ", ".join(lab["flag"].get(f, f) for f in (e.get("prediction") or {}).get("flags", []))] for e in top]})
    elif intent == "conflicts":
        items = [r for r in registry if "КОНФЛИКТ" in r.document_ref]
        blocks.append({"type": "text", "text": t["conflicts_title"] if items else t["no_conflicts"]})
        if items:
            blocks.append({"type": "list", "items": [f"{r.names[0]}: {r.document_ref.split('КОНФЛИКТ ИСТОЧНИКОВ:')[-1].strip()[:240]}" for r in items]})
    elif intent == "stats":
        probs = problem_complexes(registry, feed)
        prio = {k: sum(1 for e in feed.get("items", []) if e.get("priority") == k) for k in ("high", "medium", "low")}
        blocks.append({"type": "list", "items": [f"{t['stats']}: {len(registry)} ЖК · {len(probs)} без основания", f"{LABELS[lang]['prio']['high']}: {prio['high']} · {LABELS[lang]['prio']['medium']}: {prio['medium']}",
                                                f"{t['cand']}: {len(catalog_candidates(feed))}", f"{len(feed.get('items', []))} {t['ads']}"]})
    elif intent == "letter":
        target = mention.complex or next((r for r in registry if r.basis_status == "confirmed_absent" and r.developer != "unknown"), None)
        if target:
            blocks += [{"type": "text", "text": t["letter_title"]}, {"type": "quote", "text": t["letter"].format(
                dev=target.developer if target.developer != "unknown" else "застройщика" if lang == "ru" else "құрылысшы", name=target.names[0], src=_first_url(target.source_ref))}]
        else:
            blocks.append({"type": "text", "text": t["which"] + ", ".join(r.names[0] for r in registry[:6])})
    else:
        grounded = qa_answer(text, lang, registry, qa_llm)
        blocks += grounded["blocks"] if grounded["found"] else [{"type": "text", "text": t["unknown"]}]
    return {"blocks": blocks, "intent": intent, "action": action, "lang": lang, "unknown_mention": unknown_mention, "suggestions": _suggestions(lang, specialist)}


def _suggestions(lang: str, specialist: bool) -> list[str]:
    if specialist:
        return (["Выгрузи проблемные ЖК в Excel", "Составь брифинг для совещания", "Что проверить первым?", "Покажи конфликты источников", "Запусти сканирование", "Проект письма застройщику"]
                if lang == "ru" else ["Мәселелі ТК-ны Excel-ге жүкте", "Кеңеске брифинг жаса", "Алдымен нені тексеру керек?", "Дереккөздер қайшылығын көрсет", "Сканерлеуді іске қос", "Құрылысшыға хат жобасы"])
    return (["Безопасно ли покупать в ЖК Terra Nova?", "Как проверить застройщика?", "Какие ЖК без разрешения?", "Что такое разрешение на привлечение денег дольщиков?"]
            if lang == "ru" else ["Terra Nova ТК-да сатып алу қауіпсіз бе?", "Құрылысшыны қалай тексеру керек?", "Қандай ТК рұқсатсыз?", "Үлескерлердің ақшасын тартуға рұқсат деген не?"])
