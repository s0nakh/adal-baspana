"""Brand assets in the style of the site: favicon, README banners (RU/KK/EN) and the social preview page.

    python3 tools/build_brand.py

Writes web/assets/favicon.svg, docs/banner.{ru,kk,en}.svg and web/assets/og.html (rendered to og.png by tools/webshot.swift).
SVG banners use system fonts only: GitHub shows SVG images without loading web fonts.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INK, PAPER, ACC, LINE = "#f3f2ee", "#0b0b0c", "#ff9a2e", "#33333a"
MARK = ('<path d="M3 23V10l7-5 7 5v13M17 23V3l6 3v17M7 14h3M7 18h3M20 10h1M20 14h1M20 18h1" fill="none" stroke="{ink}" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round"/><circle cx="21" cy="21" r="4.2" fill="{acc}"/>'
        '<path d="m19.2 21 1.3 1.3 2.4-2.6" fill="none" stroke="#160b00" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')

FAVICON = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 26"><rect width="26" height="26" rx="6" fill="{PAPER}"/>'
           f'<g transform="translate(0.5 0.5) scale(.96)">{MARK.format(ink=INK, acc=ACC)}</g></svg>\n')


def towers(x0: float, base: float, size: float) -> str:
    """Wireframe blocks of flats in isometric view, one outlined in orange (the complex being checked)."""
    blocks = [(-2, 0, 3), (-1, 0, 5), (0, 0, 4), (1, 0, 7), (2, 0, 4), (-1, 1, 3), (0, 1, 6), (1, 1, 3)]
    out = []
    for i, (x, y, h) in enumerate(sorted(blocks, key=lambda b: -(b[0] + b[1]))):
        def p(dx, dy, dz):
            return f"{x0 + ((x + dx) - (y + dy)) * size * 0.87:.1f},{base - ((x + dx) + (y + dy)) * size * 0.5 - dz * size * 0.42:.1f}"
        stroke = f'stroke="{ACC}"' if (x, y) == (1, 0) else 'stroke="#ebebf0" stroke-opacity=".55"'
        for face, fill in (([p(0, 0, h), p(1, 0, h), p(1, 1, h), p(0, 1, h)], "#141417"), ([p(0, 0, 0), p(1, 0, 0), p(1, 0, h), p(0, 0, h)], "#0f0f11"),
                           ([p(0, 0, 0), p(0, 1, 0), p(0, 1, h), p(0, 0, h)], "#0c0c0e")):
            out.append(f'<polygon points="{" ".join(face)}" fill="{fill}" {stroke} stroke-width="1"/>')
        for f in range(1, h):
            out.append(f'<polyline points="{p(0, 1, f)} {p(0, 0, f)} {p(1, 0, f)}" fill="none" stroke="#ebebf0" stroke-opacity=".12"/>')
    return "".join(out)


BANNER = {
    "ru": ("Проверьте ЖК", "до первой оплаты", "текст объявления → реестр разрешений → светофор риска → дословные цитаты",
           "ДЛЯ ГРАЖДАН · КАБИНЕТ УПРАВЛЕНИЯ СТРОИТЕЛЬСТВА · ИИ-АССИСТЕНТ · SOLANA · RU · KK", "AI HACKATHON 2026 · АКТАУ · КЕЙС 1"),
    "kk": ("Алғашқы төлемге дейін", "ТК-ны тексеріңіз", "хабарландыру мәтіні → рұқсаттар реестрі → тәуекел бағдаршамы → дәйексөздер",
           "АЗАМАТТАРҒА · ҚҰРЫЛЫС БАСҚАРМАСЫНЫҢ КАБИНЕТІ · ЖИ-КӨМЕКШІ · SOLANA · RU · KK", "AI HACKATHON 2026 · АҚТАУ · 1-КЕЙС"),
    "en": ("Check a housing complex", "before the first payment", "ad text → permit registry → risk light → verbatim quotes",
           "RESIDENTS · CONSTRUCTION DEPARTMENT CABINET · AI ASSISTANT · SOLANA · RU · KK", "AI HACKATHON 2026 · AKTAU · CASE 1"),
}
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"


def banner(lang: str) -> str:
    a, b, flow, tags, kicker = BANNER[lang]
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="#ffffff" fill-opacity=".07"/>' for x in range(10, 1200, 16) for y in range(10, 300, 16))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-label="Adal Baspana">'
            f'<rect width="1200" height="300" rx="14" fill="{PAPER}"/>{dots}'
            f'<rect x="0.5" y="0.5" width="1199" height="299" rx="14" fill="none" stroke="{LINE}"/>'
            f'<line x1="820" y1="0" x2="820" y2="300" stroke="{LINE}"/>'
            f'<g transform="translate(48 40) scale(1.55)">{MARK.format(ink=INK, acc=ACC)}</g>'
            f'<text x="98" y="66" font-family="{SANS}" font-size="22" font-weight="600" fill="{INK}">Adal Baspana</text>'
            f'<text x="48" y="118" font-family="{MONO}" font-size="12" font-weight="600" letter-spacing="2" fill="{ACC}">{kicker}</text>'
            f'<text x="48" y="168" font-family="{SANS}" font-size="40" font-weight="600" letter-spacing="-1" fill="{INK}">{a}</text>'
            f'<text x="48" y="212" font-family="{SANS}" font-size="40" font-weight="600" letter-spacing="-1" fill="{ACC}">{b}</text>'
            f'<text x="48" y="250" font-family="{SANS}" font-size="15" fill="#a3a3ab">{flow}</text>'
            f'<text x="48" y="276" font-family="{MONO}" font-size="10.5" letter-spacing="1.2" fill="#6e6e77">{tags}</text>'
            f'<g>{towers(1010, 290, 40)}</g></svg>\n')


OG = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;600&family=JetBrains+Mono:wght@600&display=swap">
<style>html,body{margin:0;width:1200px;height:630px;background:#0b0b0c;overflow:hidden}
body{background-image:radial-gradient(rgba(255,255,255,.06) 1px,transparent 1.2px);background-size:7px 7px;font-family:'Inter Tight',system-ui,sans-serif;color:#f3f2ee}
.f{position:absolute;inset:28px;border:1px solid #33333a;border-radius:6px}.b{position:absolute;left:72px;top:68px;display:flex;align-items:center;gap:14px;font-weight:600;font-size:28px}
.k{position:absolute;left:72px;top:170px;font:600 16px 'JetBrains Mono',monospace;letter-spacing:.16em;color:#ff9a2e}
h1{position:absolute;left:68px;top:200px;margin:0;font-size:78px;line-height:1.02;letter-spacing:-.035em;font-weight:600;width:640px}h1 em{font-style:normal;color:#ff9a2e}
.s{position:absolute;left:72px;bottom:70px;font-size:22px;color:#a3a3ab}.t{position:absolute;right:28px;bottom:28px}</style></head><body><div class="f"></div>
<div class="b"><svg width="46" height="46" viewBox="0 0 26 26">__MARK__</svg>Adal Baspana</div>
<div class="k">АКТАУ · ПРОВЕРКА ЖК</div><h1>Проверьте ЖК <em>до первой оплаты</em></h1>
<div class="s">Реестр разрешений · риск с цитатами · RU и KK</div>
<svg class="t" width="560" height="440" viewBox="0 0 560 440">__TOWERS__</svg></body></html>
"""


def main() -> None:
    (ROOT / "web" / "assets" / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    for lang in BANNER:
        (ROOT / "docs" / f"banner.{lang}.svg").write_text(banner(lang), encoding="utf-8")
    og = OG.replace("__MARK__", MARK.format(ink=INK, acc=ACC)).replace("__TOWERS__", towers(300, 430, 58))
    (ROOT / "web" / "assets" / "og.html").write_text(og, encoding="utf-8")
    print("favicon, 3 banners, og.html written")


if __name__ == "__main__":
    main()
