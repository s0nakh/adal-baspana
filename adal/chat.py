"""Assistant for visitors and specialists.

Design: the model never writes facts. Intent is found by rules (ru/kk); when rules fail, KazLLM may only
pick one word from a fixed whitelist. Every answer is built by code from the registry, the feed and the
checker, so numbers, sources and quotes are always real.
"""
import re

from adal.knowledge import SOURCES, answer as knowledge_answer, topic_for
from adal.llm import LlmConfig, LlmUnavailable, chat as llm_chat
from adal.ad_law import check_ad, labels as ad_labels
from adal.match import Complex, MatchResult, compact, match_complex
from adal.pipeline import EXPLAIN, QUESTIONS, _lookup_key, check
from adal.qa import answer as qa_answer
from adal.assistant import chat_config, converse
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
        "hello_v": "Здравствуйте! Я Adal Baspana, помогу проверить жилой комплекс в Актау. Назовите ЖК или вставьте текст объявления.",
        "hello_s": "Готов к работе. Могу выгрузить таблицу, составить брифинг, показать приоритеты, запустить сканирование или разобрать любой ЖК.",
        "need_login": "Выгрузки и отчёты доступны специалистам. Войдите по коду доступа.",
        "unknown": "Я отвечаю только на вопросы о проверке ЖК перед покупкой: законные способы продажи, документы застройщика, договоры, реестр ЖК Актау. Назовите ЖК, вставьте текст объявления или спросите, например: «Какие документы проверить у застройщика?»",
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
        "list_public": "В нашем реестре {n} ЖК Актау без подтверждённого разрешения или гарантии (по двум сообщениям Управления строительства от 02.09.2026 и сообщению акимата Актау от 13.10.2026):",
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
        "unknown": "Мен тек сатып алар алдында ТК-ны тексеру туралы сұрақтарға жауап беремін: заңды сату тәсілдері, құрылысшының құжаттары, шарттар, Ақтау ТК реестрі. ТК атауын жазыңыз, хабарландыру мәтінін қойыңыз немесе мысалы: «Құрылысшының қандай құжаттарын тексеру керек?» деп сұраңыз.",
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
        "list_public": "Біздің реестрде рұқсаты немесе кепілдігі расталмаған {n} Ақтау ТК (Құрылыс басқармасының 02.09.2026 екі хабарламасы және Ақтау әкімдігінің 13.10.2026 хабарламасы бойынша):",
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
    block = {"type": "verdict", "risk": risk, "complex_id": item.complex_id, "title": item.names[0], "sub": f"{t['safe_q']}? " + lab["risk"][risk], "rows": rows,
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


AD_SIGNS = re.compile(r"<phone>|<handle>|<url>|<name>|#\w|тг\b|₸|тенге|м²|м2|кв\.?\s?м|звоните|пишите|директ|direct|сатылым|продаж|продаю|продаётся|в продаже|акция|успейте", re.IGNORECASE)
TALK = re.compile(r"\?|^(привет|здравств|сәлем|салем)|поможе|подскаж|помоги|как мне|что делать|стоит ли|можно ли|мне предлага|мне сказали|я хочу|хочу купить|"
                  r"көмектес|қалай|не істеу|бола ма|маған ұсын|сатып алғым", re.IGNORECASE)


SMALL_TALK = re.compile(r"^\W*(спасибо|спс|пасиб|благодар|рахмет|ок|окей|ok|понятно|ясно|хорошо|жақсы|түсінікті|привет|здравствуйте|салем|сәлем|hi|hello)\W*$", re.IGNORECASE)
THANKS = re.compile(r"спасиб|спс|пасиб|благодар|рахмет|ок|понятно|ясно|хорошо|жақсы|түсінікті", re.IGNORECASE)
OTHER_CITY = re.compile(r"алмат|астан|нур-султан|шымкент|атырау|караганд|қарағанд|актоб|ақтөбе|уральск|орал|павлодар|семей|костанай|қостанай|кызылорд|қызылорда|тараз|туркестан|түркістан|кокшетау|көкшетау|петропавл|усть-каменогорск|өскемен|жанаозен|жаңаөзен", re.IGNORECASE)
SMALL_REPLY = {
    "ru": {"thanks": "Пожалуйста! Если появятся вопросы о ЖК, договоре или документах застройщика — спрашивайте.",
           "hello": "Здравствуйте! Я Adal Baspana, помощник по проверке ЖК в Актау. Спросите про ЖК, договор, бронь или документы застройщика — или вставьте текст объявления."},
    "kk": {"thanks": "Оқасы жоқ! ТК, шарт немесе құрылысшының құжаттары туралы сұрақ туындаса, сұраңыз.",
           "hello": "Сәлеметсіз бе! Мен Adal Baspana, Ақтаудағы ТК-ны тексеру көмекшісімін. ТК, шарт, бронь немесе құрылысшының құжаттары туралы сұраңыз немесе хабарландыру мәтінін қойыңыз."},
}


def conversational(text: str) -> bool:
    """A question or a story about a deal, not a pasted advertisement."""
    signs = len(AD_SIGNS.findall(text)) + text.count("\n") // 2
    return bool(TALK.search(text)) and signs < 2


def respond(message: str, *, lang: str, specialist: bool, registry: list[Complex], feed: dict, scan_running: bool = False,
            llm: LlmConfig | None = None, qa_llm: LlmConfig | None = None, strict_lang: bool = False, history: list | None = None, force_check: bool = False) -> dict:
    lang = (lang if lang in T else "ru") if strict_lang else detect_lang(message, lang)
    t = T[lang]
    text = message.strip()
    mention = match_complex(text, registry)
    if mention.status != "matched":
        near = fuzzy_complex(text, registry)
        if near:
            mention = MatchResult("matched", near, 0.8, near.names[0])
    intent = classify(text, specialist=specialist)
    long_text = len(text) > 140 or text.count("\n") >= 2 or (mention.status != "insufficient_data" and len(text) > 70)

    if SMALL_TALK.match(text) and not force_check:
        return {"blocks": [{"type": "text", "text": SMALL_REPLY[lang]["thanks" if THANKS.search(text) else "hello"]}], "intent": "small_talk",
                "action": None, "lang": lang, "unknown_mention": None, "suggestions": _suggestions(lang, specialist)}
    if force_check and text:
        intent = "check_text"
    elif long_text and conversational(text) and intent not in ("export_excel", "export_json", "briefing", "letter"):
        intent = "converse"
    elif long_text and intent not in ("export_excel", "export_json", "briefing"):
        intent = "check_text"
    elif mention.complex and intent in (None, "stats", "howto:ways"):
        intent = "complex_detail" if specialist else "lookup"
    elif mention.status == "not_found" and intent in (None, "stats") and (OTHER_CITY.search(text) or TALK.search(text)) and qa_llm is not None and qa_llm.api_key:
        intent = "converse"   # "а в Алматы как проверить ЖК?" is a question, not a complex name for the specialist's queue
    elif mention.status == "not_found" and intent in (None, "stats"):
        intent = "lookup"
    elif intent is None:
        allowed = PUBLIC_INTENTS + (SPECIALIST_INTENTS if specialist else ())
        intent = _llm_intent(text, llm, allowed) or "unknown"
        if intent == "complex_detail" or intent == "lookup":
            intent = "unknown" if not mention.complex else intent

    if mention.complex and not long_text and intent in (None, "help", "stats", "top", "converse", "howto:ways", "howto:permit", "howto:check"):
        intent = "complex_detail" if specialist else "lookup"   # a named complex (even misspelt): its registry status comes first
    elif intent == "help" and len(text) > 25 and TOPIC.search(text):
        intent = "converse"   # "привет, мне предлагают квартиру…": a greeting with a real question is a conversation
    if intent.startswith("howto:") and qa_llm is not None and qa_llm.api_key:
        intent = "converse"   # a free answer from the sources instead of a fixed template, still checked by code

    if not specialist and intent in ("top", "conflicts", "stats", "letter"):
        intent = "converse"   # "сколько стоит…", "что проверить…" from a resident are questions, not specialist commands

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
        blocks.append({"type": "verdict", "risk": pred["risk"], "complex_id": item.complex_id if item else None, "title": item.names[0] if item else "—", "sub": lab["risk"][pred["risk"]], "rows": rows,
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
                   {"type": "sources", "items": [{"label": SOURCES[k][lang], "url": SOURCES[k]["url"]} for k in ("list", "list2", "homeportal")]}]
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
        model = qa_llm if qa_llm is not None else None
        if model and model.api_key and qa_llm is not None:
            model = chat_config()
        if mention.complex and not specialist and intent == "converse":
            blocks.append(complex_block(mention.complex, lang, False, feed))   # a named complex: the registry card first, then the answer
        if (model and model.api_key) or on_topic(text, registry):
            blocks += converse(text, lang, registry, history, model)["blocks"]
        else:
            blocks.append({"type": "text", "text": t["unknown"]})
    return {"blocks": blocks, "intent": intent, "action": action, "lang": lang, "unknown_mention": unknown_mention, "suggestions": _suggestions(lang, specialist)}


TOPIC = re.compile(
    r"жк|тк|квартир|жиль|дом|застро|строит|дол[еья]|договор|брон|рассроч|задат|взнос|ипотек|разреш|гаранти|кжк|реестр|документ|купи|покуп|прода|"
    r"прокурат|жалоб|акимат|закон|реклам|бин|мошен|цен|деньг|оплат|плат|пәтер|үй|құрылыс|үлес|шарт|рұқсат|кепіл|сатып|сату|бронь|әкімдік|заң|жарнама|бсн|алаяқ",
    re.IGNORECASE)


TRANSLIT = str.maketrans({"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "э": "e", "ж": "j", "з": "z", "и": "i", "й": "i",
                          "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
                          "х": "h", "ц": "s", "ч": "ch", "ш": "sh", "щ": "sh", "ы": "y", "ю": "yu", "я": "ya", "ь": "", "ъ": "", "c": "s"})


def phonetic(word: str) -> str:
    """Spelling-independent key: 'Сэнтриум', 'Центриум' and 'Centrium' all become 'sentrium'."""
    return compact(word).translate(TRANSLIT)


COMPLEX_MARKERS = {"жк", "тк", "жилой", "комплекс", "комплексе", "жк-", "zhk"}
MARKER_BONUS = 0.05
FUZZY_THRESHOLD = 0.82


def fuzzy_complex(text: str, registry: list[Complex]) -> Complex | None:
    """A registry complex named with a typo ("тера нова", "сентриум"): close match of a word run to a known name."""
    from difflib import SequenceMatcher
    raw = re.findall(r"[\w-]+", text)
    words = [phonetic(w) for w in raw]
    after_marker = {i for i in range(1, len(raw)) if raw[i - 1].lower() in COMPLEX_MARKERS}
    best, score = None, 0.0
    for item in registry:
        for name in item.names:
            target, size = phonetic(name), max(1, len(name.split()))
            if len(target) < 5:
                continue
            for i in range(len(words)):
                ratio = SequenceMatcher(None, "".join(words[i:i + size]), target).ratio()
                ratio += MARKER_BONUS if i in after_marker else 0.0   # "жк тараз" names a complex, "Тараз" alone is a city
                if ratio > score:
                    best, score = item, ratio
    return best if score >= FUZZY_THRESHOLD else None


def on_topic(text: str, registry: list[Complex]) -> bool:
    """The public assistant answers only about checking a complex before buying: housing words or a registry name must be present."""
    return bool(TOPIC.search(text)) or match_complex(text, registry).status == "matched"


def _suggestions(lang: str, specialist: bool) -> list[str]:
    if specialist:
        return (["Выгрузи проблемные ЖК в Excel", "Составь брифинг для совещания", "Что проверить первым?", "Покажи конфликты источников", "Запусти сканирование", "Проект письма застройщику"]
                if lang == "ru" else ["Мәселелі ТК-ны Excel-ге жүкте", "Кеңеске брифинг жаса", "Алдымен нені тексеру керек?", "Дереккөздер қайшылығын көрсет", "Сканерлеуді іске қос", "Құрылысшыға хат жобасы"])
    return (["Безопасно ли покупать в ЖК Terra Nova?", "Как проверить застройщика?", "Какие ЖК без разрешения?", "Что такое разрешение на привлечение денег дольщиков?"]
            if lang == "ru" else ["Terra Nova ТК-да сатып алу қауіпсіз бе?", "Құрылысшыны қалай тексеру керек?", "Қандай ТК рұқсатсыз?", "Үлескерлердің ақшасын тартуға рұқсат деген не?"])
