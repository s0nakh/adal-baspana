"""The satellite part of the evidence act: for each complex named in the act that has a checked plot (data/satellite.json),
the autumn pictures, the scenes they come from, their SHA-384 and the plain-language result.

The composite fingerprints join the record fingerprints in the act manifest, so the ML-DSA signature and the Solana memo fix
the pictures too: nobody can later swap the picture of the plot without the act failing verification.
Wording is careful on purpose: 10 m pixels show a change of the ground, not who builds or whether it is legal.
"""
import base64
import html
import json
from pathlib import Path

from adal.satellite import CHANGED_BELOW

ROOT = Path(__file__).resolve().parent.parent
SATELLITE = ROOT / "data" / "satellite.json"

TEXT = {
    "ru": {"h": "Открытые спутниковые снимки участка (Copernicus Sentinel-2)",
           "changed": "За последний год (осень {a} → осень {b}) рисунок участка заметно изменился (сходство {r}): признак идущих строительных или земляных работ. Нужна проверка на месте.",
           "same": "За последний год (осень {a} → осень {b}) заметных изменений на участке по открытым снимкам не видно (сходство {r}).",
           "unclear": "За последний год (осень {a} → осень {b}) по открытым снимкам вывод сделать нельзя (сходство {r}, контроль {c}): нужен осмотр на месте.",
           "years": "По годам", "map": "Открыть участок на спутниковой карте (чётче, но дата съёмки неизвестна)", "frame": "Рамка — участок 200 м, который сравнивается", "earlier": "Ранее участок заметно менялся: {steps}.",
           "autumn": "Осень", "scenes": "Сцены", "sha": "SHA-384 медианного снимка",
           "where": "Координаты участка: {lat}, {lon} ({note}; источник: {src}, {acc}).",
           "note": "Снимок 10 м на пиксель, квадрат 640 м; сравнивается центральный квадрат 200 м, осень с осенью соседнего года. Отдельные дома не различимы, видны изменения поверхности. Это справочный признак для специалиста, а не доказательство нарушения.",
           "how": "Как повторить: скачайте перечисленные сцены Sentinel-2 L2A (TCI.tif) из открытого архива, вырежьте квадрат 64×64 пикселя вокруг координат и возьмите медиану по сценам каждой осени; SHA-384 пикселей должна совпасть. Эти контрольные суммы входят в контрольную сумму акта, поэтому подпись и отметка времени закрепляют и снимки. Содержит изменённые данные Copernicus Sentinel."},
    "kk": {"h": "Учаскенің ашық спутниктік суреттері (Copernicus Sentinel-2)",
           "changed": "Соңғы бір жылда ({a} жылғы күз → {b} жылғы күз) учаске бейнесі айтарлықтай өзгерді (ұқсастық {r}): жүріп жатқан құрылыс немесе жер жұмыстарының белгісі. Орнында тексеру қажет.",
           "same": "Соңғы бір жылда ({a} жылғы күз → {b} жылғы күз) ашық суреттер бойынша учаскеде айтарлықтай өзгеріс көрінбейді (ұқсастық {r}).",
           "unclear": "Соңғы бір жылда ({a} жылғы күз → {b} жылғы күз) ашық суреттер бойынша қорытынды жасау мүмкін емес (ұқсастық {r}, бақылау {c}): орнында қарау қажет.",
           "years": "Жылдар бойынша", "map": "Учаскені спутниктік картадан ашу (анығырақ, бірақ түсірілген күні белгісіз)", "frame": "Жақтау — салыстырылатын 200 м учаске", "earlier": "Бұрын учаске айтарлықтай өзгерген: {steps}.",
           "autumn": "Күз", "scenes": "Сахналар", "sha": "Медианалық суреттің SHA-384 мәні",
           "where": "Учаске координаттары: {lat}, {lon} ({note}; дереккөз: {src}, {acc}).",
           "note": "Сурет пиксельге 10 м, шаршы 640 м; ортадағы 200 м шаршы көрші жылдың күзімен салыстырылады. Жеке үйлер ажыратылмайды, жер бетінің өзгерісі көрінеді. Бұл маманға арналған анықтамалық белгі, бұзушылықтың дәлелі емес.",
           "how": "Қалай қайталауға болады: аталған Sentinel-2 L2A сахналарын (TCI.tif) ашық архивтен жүктеп, координаттар айналасынан 64×64 пиксель шаршыны кесіп алыңыз және әр күздің сахналары бойынша медиананы алыңыз; пиксельдердің SHA-384 мәні сәйкес келуі тиіс. Бұл бақылау сомалары акт бақылау сомасына кіреді, сондықтан қолтаңба мен уақыт белгісі суреттерді де бекітеді. Өзгертілген Copernicus Sentinel деректері бар."},
}


def load_plots(path: Path = SATELLITE) -> dict:
    """Checked plots by complex id; an absent or broken file means no satellite part, never a failed act."""
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("plots", {})
    except (OSError, ValueError):
        return {}


def summary(plot: dict, lang: str) -> dict:
    """What a resident or specialist sees next to a verdict: the result in one sentence and the autumn pictures."""
    t = TEXT.get(lang, TEXT["ru"])
    return {"verdict": plot["verdict"], "score": plot["score"], "heading": t["h"], "text": result_text(plot, t),
            "history": history_text(plot, t), "note": t["note"], "frame": t["frame"], "images": [{"year": a["year"], "src": a["image"]} for a in plot["autumns"]],
            "map": {"label": t["map"], "url": f"https://www.google.com/maps/@{plot['lat']},{plot['lon']},350m/data=!3m1!1e3"}}


def _num(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")          # Russian and Kazakh write a decimal comma


def result_text(plot: dict, t: dict) -> str:
    first, last = plot["compared"]
    text = t[plot["verdict"]].format(a=first, b=last, r=_num(plot["score"]), c=_num(plot["control"]))
    earlier = [h for h in plot.get("steps", [])[:-1] if h["score"] < CHANGED_BELOW]
    return text + (" " + t["earlier"].format(steps=", ".join(f"{h['from']}→{h['to']}" for h in earlier)) if earlier else "")


def history_text(plot: dict, t: dict) -> str:
    return t["years"] + ": " + " · ".join(f"{h['from']}→{h['to']} {_num(h['score'])}" for h in plot.get("steps", []))


def with_satellite(blocks: list[dict], plots: dict, lang: str) -> list[dict]:
    return [{**b, "satellite": summary(plots[b["complex_id"]], lang)} if b.get("type") == "verdict" and b.get("complex_id") in plots else b
            for b in blocks]


def _complexes(entries: list[dict], plots: dict) -> list[str]:
    seen = []
    for entry in entries:
        cid = (entry.get("prediction") or {}).get("complex_id")
        if cid in plots and cid not in seen:
            seen.append(cid)
    return seen


def plot_hashes(entries: list[dict], plots: dict) -> list[str]:
    return [autumn["composite_sha384"] for cid in _complexes(entries, plots) for autumn in plots[cid]["autumns"]]


def _picture(image: str) -> str:
    try:
        return "data:image/png;base64," + base64.b64encode((ROOT / "web" / image.lstrip("/")).read_bytes()).decode("ascii")
    except OSError:
        return ""


def section(entries: list[dict], plots: dict, names: dict[str, str], lang: str) -> str:
    t, esc = TEXT.get(lang, TEXT["ru"]), html.escape
    parts = []
    for cid in _complexes(entries, plots):
        plot = plots[cid]
        result = result_text(plot, t)
        figures = "".join(
            f"<figure style=\"margin:0\"><img alt=\"{esc(t['autumn'])} {a['year']}\" width=\"200\" height=\"200\" style=\"image-rendering:pixelated\" src=\"{_picture(a['image'])}\">"
            f"<figcaption>{esc(t['autumn'])} {a['year']}</figcaption></figure>" for a in plot["autumns"])
        rows = "".join(
            f"<dt>{esc(t['autumn'])} {a['year']}</dt><dd>{esc(t['scenes'])}: " + ", ".join(f"{esc(s['id'])} ({esc(s['date'])})" for s in a["scenes"])
            + f"<br>{esc(t['sha'])}: <code>{esc(a['composite_sha384'])}</code></dd>" for a in plot["autumns"])
        parts.append(
            f"<section class=\"rec\"><h2>🛰 {esc(names.get(cid, cid))}: {esc(t['h'])}</h2><p><b>{esc(result)}</b></p><p>{esc(history_text(plot, t))}</p>"
            f"<div style=\"display:flex;flex-wrap:wrap;gap:12px\">{figures}</div><dl>{rows}</dl>"
            f"<p>{esc(t['where'].format(lat=plot['lat'], lon=plot['lon'], note=plot['location_note'], src=plot['location_source'], acc=plot['accessed']))}</p>"
            f"<p>{esc(t['note'])}</p><p>{esc(t['how'])}</p></section>")
    return "".join(parts)
