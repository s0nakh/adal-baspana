"""Build dist/ for a static host (Netlify): the site, a JavaScript port of the checker and the data it needs.

    python3 tools/build_static.py   ->   dist/index.html, dist/static_api.js, dist/static_data.json, dist/static/*

Nothing heavy is downloaded by the visitor (about 0.3 MB in total), there is no WebAssembly and no third-party CDN.
`node tools/parity_static.js` proves the JavaScript port answers like the Python code.
"""
import json
import re
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DIST = ROOT / "dist"


def js_re(pattern: str) -> str:
    """Python regular-expression source -> JavaScript (flags iu): Unicode-aware word boundaries and \\w."""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("\\b", i):
            out.append("(?<![\\p{L}\\p{N}_])" if (i == 0 or pattern[i - 1] in "(|") else "(?![\\p{L}\\p{N}_])")
            i += 2
        elif pattern.startswith('\\"', i) or pattern.startswith("\\'", i):
            out.append(pattern[i + 1])  # identity escapes are invalid in Unicode mode
            i += 2
        elif pattern.startswith("\\w", i):
            out.append("[\\p{L}\\p{N}_]")
            i += 2
        else:
            out.append(pattern[i])
            i += 1
    return "".join(out)


def build_data() -> dict:
    import os
    os.environ["ADAL_QA_LLM"] = "0"
    from adal import act, ad_law, chat, extract, knowledge, match, pipeline, qa, signals, web
    from adal.images import load_images
    from adal.reports import LABELS, briefing, catalog_candidates

    photos = load_images()
    registry = [asdict(c) | {"conflict": "КОНФЛИКТ" in c.document_ref, "image": photos.get(c.complex_id, {}).get("image", ""),
                             "image_page": photos.get(c.complex_id, {}).get("page", ""), "image_source": photos.get(c.complex_id, {}).get("source", "")} for c in web.REGISTRY]
    feed = web.load_feed()
    dash = web.dashboard()
    anchors = [json.loads(line) for line in web.ANCHORS.read_text(encoding="utf-8").splitlines() if line.strip()] if web.ANCHORS.exists() else []
    return {
        "re": {"rules": {k: js_re(v.pattern) for k, v in extract.RULES.items()}, "chat": {k: js_re(v) for k, v in chat.PATTERNS.items()},
               "knowledge": {k: js_re(v) for k, v in knowledge.PATTERNS.items()}, "markers": js_re(match.COMPLEX_MARKERS.pattern), "suffix": js_re(match.COMPLEX_SUFFIX.pattern),
               "phrase": js_re(pipeline.COMPLEX_PHRASE.pattern), "per_m2": js_re(pipeline.PER_M2.pattern), "monthly": js_re(pipeline.MONTHLY.pattern), "deposit": js_re(pipeline.DEPOSIT.pattern),
               "kazakh": chat.KAZAKH_LETTERS.pattern, "neg": js_re(signals.NEGATION.pattern), "pm2": js_re(signals.PRICE_M2.pattern),
               "pm2kk": js_re(signals.PRICE_M2_KK.pattern), "area": js_re(signals.AREA.pattern), "total": js_re(signals.TOTAL.pattern),
               "legal": js_re(signals.LEGAL.pattern.replace("(?i)", "")), "dform": js_re(signals.DEVELOPER_FORM.pattern)},
        "medians": [list(r) for r in signals.medians()], "price_limits": [signals.PRICE_MIN, signals.PRICE_MAX],
        "kk2ru": {chr(k): v for k, v in match.KK_TO_RU.items()},
        "registry": registry,
        "chat": {"T": chat.T, "ORDER": list(chat.ORDER), "SPECIALIST": list(chat.SPECIALIST_INTENTS)},
        "knowledge": {"SOURCES": knowledge.SOURCES, "TOPICS": knowledge.TOPICS, "ORDER": list(knowledge.ORDER)},
        "qa": {"ARTICLES": qa.ARTICLES, "STAGE": qa.STAGE, "BASIS": qa.BASIS},
        "labels": LABELS, "pipeline": {"EXPLAIN": pipeline.EXPLAIN, "QUESTIONS": pipeline.QUESTIONS},
        "ad_labels": ad_law.LABELS, "act": {"TEXT": act.TEXT, "STYLE": act.STYLE},
        "dashboard": dash, "feed_items": feed.get("items", []), "anchors": anchors,
        "briefing": {lang: briefing(web.REGISTRY, feed, lang) for lang in ("ru", "kk")},
        "candidates": len(catalog_candidates(feed)), "example": web.example_listing(),
    }


def main() -> None:
    from adal import web
    from adal.reports import briefing, briefing_html, briefing_markdown, export_json, workbook
    from adal.xlsx import build_xlsx

    shutil.rmtree(DIST, ignore_errors=True)
    (DIST / "static").mkdir(parents=True)
    (DIST / "static_data.json").write_text(json.dumps(build_data(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    feed = web.load_feed()
    for lang in ("ru", "kk"):
        (DIST / "static" / f"export.{lang}.xlsx").write_bytes(build_xlsx(workbook(web.REGISTRY, feed, lang)))
        report = briefing(web.REGISTRY, feed, lang)
        (DIST / "static" / f"briefing.{lang}.html").write_text(briefing_html(report), encoding="utf-8")
        (DIST / "static" / f"briefing.{lang}.md").write_text(briefing_markdown(report), encoding="utf-8")
    (DIST / "static" / "export.json").write_bytes(export_json(web.REGISTRY, feed))
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    import hashlib
    version = hashlib.sha256((ROOT / "web" / "static_api.js").read_bytes() + (DIST / "static_data.json").read_bytes()).hexdigest()[:10]
    page = page.replace("<head>", f'<head>\n<script>window.ADAL_STATIC = true; window.ADAL_V = "{version}";</script>\n<script src="static_api.js?v={version}"></script>', 1)
    (DIST / "index.html").write_text(page, encoding="utf-8")
    shutil.copy(ROOT / "web" / "static_api.js", DIST / "static_api.js")
    shutil.copy(ROOT / "docs" / "deck.html", DIST / "deck.html")
    (DIST / "netlify.toml").write_text('[[headers]]\n  for = "/static_data.json"\n  [headers.values]\n    Cache-Control = "public, max-age=300"\n', encoding="utf-8")
    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file()) // 1024
    print(f"dist/: {size} KB")


if __name__ == "__main__":
    main()
