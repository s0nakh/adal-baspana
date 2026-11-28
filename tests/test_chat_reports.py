import io
import json
import zipfile

from adal.chat import classify, respond
from adal.match import load_registry
from adal.reports import briefing, briefing_markdown, workbook
from adal.xlsx import build_xlsx

REGISTRY = load_registry()
FEED = json.load(open("data/feed.json", encoding="utf-8"))


def test_xlsx_is_valid_zip_with_all_sheets_and_escapes():
    data = build_xlsx({"A": [["h1", "h2"], ["x & <y>", 5]], "B": [["only"]]})
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        names = z.namelist()
        assert "xl/worksheets/sheet1.xml" in names and "xl/worksheets/sheet2.xml" in names
        sheet = z.read("xl/worksheets/sheet1.xml").decode()
        assert "x &amp; &lt;y&gt;" in sheet and "<v>5</v>" in sheet


def test_workbook_lists_problem_complexes_and_feed():
    sheets = workbook(REGISTRY, FEED, "ru")
    assert len(sheets) == 3
    problem_rows = next(iter(sheets.values()))
    assert problem_rows[0][0] == "ЖК" and len(problem_rows) > 5


def test_visitor_lookup_has_no_ads_and_no_exports():
    answer = respond("Безопасно ли покупать в ЖК Terra Nova?", lang="ru", specialist=False, registry=REGISTRY, feed=FEED)
    verdict = answer["blocks"][0]
    assert verdict["type"] == "verdict" and verdict["title"] == "Terra Nova" and "ads" not in verdict
    locked = respond("Выгрузи в Excel", lang="ru", specialist=False, registry=REGISTRY, feed=FEED)
    assert "доступны специалистам" in locked["blocks"][0]["text"]


def test_specialist_export_and_briefing_commands():
    export = respond("Выгрузи проблемные ЖК в Excel", lang="ru", specialist=True, registry=REGISTRY, feed=FEED)
    assert export["intent"] == "export_excel" and export["blocks"][-1]["items"][0]["href"].startswith("/api/export/xlsx")
    brief = respond("Составь брифинг для совещания", lang="ru", specialist=True, registry=REGISTRY, feed=FEED)
    assert brief["intent"] == "briefing" and any(b["type"] == "table" for b in brief["blocks"])


def test_kazakh_message_answers_in_kazakh_and_pasted_text_is_checked():
    kk = respond("Terra Nova ТК-да сатып алу қауіпсіз бе?", lang="ru", specialist=False, registry=REGISTRY, feed=FEED)
    assert kk["lang"] == "kk" and "Құрылысшы" in [r[0] for r in kk["blocks"][0]["rows"]]
    ad = respond("ЖК Aqtas Hills\n18 айға дейін пайызсыз бөліп төлеу\n30% алғашқы жарна", lang="kk", specialist=False, registry=REGISTRY, feed=FEED)
    assert ad["intent"] == "check_text" and ad["blocks"][0]["quotes"]


def test_unknown_complex_is_not_declared_safe():
    answer = respond("Безопасно ли купить в ЖК Фантазия?", lang="ru", specialist=False, registry=REGISTRY, feed=FEED)
    assert "не значит, что он безопасен" in answer["blocks"][0]["text"]


def test_briefing_markdown_contains_summary_and_disclaimer():
    md = briefing_markdown(briefing(REGISTRY, FEED, "ru"))
    assert "Брифинг" in md and "поводом проверить" in md and "| ЖК |" in md


def test_classifier_routes_commands():
    assert classify("сделай выгрузку json", specialist=True) == "export_json"
    assert classify("приоритеты на сегодня", specialist=True) == "top"


def test_instagram_graph_connector_parses_business_discovery_response():
    from adal.instagram import GraphConfig, fetch_posts
    fake = {"business_discovery": {"media": {"data": [
        {"caption": "ЖК Test бронь открыта", "permalink": "https://www.instagram.com/p/ABC123/", "timestamp": "2026-11-20T10:00:00+0000", "media_url": "https://x/y.jpg"},
        {"permalink": "https://www.instagram.com/p/NOCAP/", "timestamp": "2026-11-21T10:00:00+0000"}]}}}
    seen = {}
    posts = fetch_posts("some_dev", GraphConfig("tok", "123"), transport=lambda url: seen.setdefault("url", url) and fake)
    assert len(posts) == 1 and posts[0]["url"].endswith("/ABC123/") and posts[0]["published_at"] == "2026-11-20"
    assert "business_discovery.username(some_dev)" in seen["url"].replace("%28", "(").replace("%29", ")")


def test_jsonl_upload_builds_review_table_and_reports_bad_lines():
    from adal.upload import parse_jsonl
    text = '{"listing_id":"a1","text":"ЖК Terra Nova\\nБронирование открыто","published_at":"2026-11-20"}\n\nnot json\n{"text":"  "}\n'
    items, errors = parse_jsonl(text, REGISTRY, now="2026-11-28T00:00:00")
    assert len(items) == 1 and items[0]["priority"] == "high" and items[0]["prediction"]["risk"] == "red"
    assert len(errors) == 2
