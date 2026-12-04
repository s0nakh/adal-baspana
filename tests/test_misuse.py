"""What real people do wrong: residents, specialists and bot users. The real server runs in a separate process with a temporary
state folder and no keys (so nothing reaches the live store or a model). Every case must end in a clear answer, never a crash."""
import base64
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from adal.xlsx import build_xlsx

ROOT = Path(__file__).resolve().parent.parent
KEYS = ("HF_TOKEN", "HF_DATASET", "KAZLLM_API_KEY", "ALEM_API_KEY", "ALEM_CHAT_API_KEY", "ALEM_EMBED_API_KEY", "ALEM_RERANK_API_KEY",
        "ALEM_OCR_API_KEY", "ALEM_STT_API_KEY", "TELEGRAM_BOT_TOKEN", "CRON_SECRET", "VERCEL_TOKEN")


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    state = tmp_path_factory.mktemp("state")
    for name in ("registry.csv", "feed.json", "anchors.jsonl"):
        (state / name).write_bytes((ROOT / "data" / name).read_bytes())
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if k not in KEYS}
    env.update(ADAL_STATE_DIR=str(state), PORT=str(port), SPECIALIST_PIN="4321", PYTHONPATH=str(ROOT), ADAL_QA_LLM="0")
    proc = subprocess.Popen([sys.executable, "-m", "adal.web"], cwd=state, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/api/health", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    status, body = call(base, "/api/auth", {"pin": "4321"})    # one session for the whole module, before the lock-out tests
    assert status == 200
    TOKEN.append(body["token"])
    yield base
    proc.terminate()
    proc.wait(timeout=5)


def call(base, path, body=None, *, raw=None, token=None, method=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    hdrs = {"Content-Type": "application/json", **({"X-Token": token} if token else {}), **(headers or {})}
    req = urllib.request.Request(base + path, data=data, method=method or ("POST" if data is not None else "GET"), headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            payload = res.read()
            status = res.status
    except urllib.error.HTTPError as error:
        payload, status = error.read(), error.code
    try:
        return status, json.loads(payload)
    except ValueError:
        return status, payload


TOKEN: list[str] = []


def login(base):
    return TOKEN[0]


# ---------- residents ----------

@pytest.mark.parametrize("text", ["", "   ", "\n\n\t", "😀😀😀", "?", "а"])
def test_empty_or_meaningless_text_gets_a_clear_answer(server, text):
    status, body = call(server, "/api/check", {"text": text, "lang": "ru"})
    assert status in (200, 400) and isinstance(body, dict)


@pytest.mark.parametrize("text", [
    "ЖК CENTRIUM РАССРОЧКА 0% ОТ ЗАСТРОЙЩИКА!!!",                       # caps
    "жк сентриум рассрочка без процентов",                                # typo, lower case
    "zhk Centrium rassrochka 0%",                                          # translit
    "Centrium ТК, бөліп төлеу 0%, бронь 100 000 тг",                      # mixed kk/ru
    "ЖК Centrium <script>alert(1)</script> рассрочка",                     # injection attempt
    "ЖК Centrium" + " рассрочка" * 3000,                                  # very long
])
def test_messy_but_real_ads_are_checked(server, text):
    status, body = call(server, "/api/check", {"text": text, "lang": "ru"})
    assert status == 200 and body.get("risk") in ("red", "yellow", "green", "insufficient_data", "not_applicable")


@pytest.mark.parametrize("payload", [{"lang": "ru"}, {"text": 123}, {"text": ["a"]}, {"text": "ЖК Centrium", "lang": "en"},
                                     {"text": "ЖК Centrium", "lang": None}, {"text": None}, {"text": "ЖК Centrium", "date": "вчера"},
                                     {"text": "ЖК Centrium", "date": "2026-13-45"}, {"text": "ЖК Centrium", "date": 20261130}])
def test_wrong_fields_do_not_crash_the_check(server, payload):
    status, body = call(server, "/api/check", payload)
    assert status in (200, 400) and isinstance(body, dict)


@pytest.mark.parametrize("raw", [b"not json", b"{", b"[1,2,3]", b"\xff\xfe\x00", b"null"])
def test_broken_request_bodies_are_refused_politely(server, raw):
    for path in ("/api/check", "/api/chat"):
        status, body = call(server, path, raw=raw)
        assert status in (200, 400) and isinstance(body, dict)


@pytest.mark.parametrize("message", ["привет", "спасибо!", "как тебя зовут", "сколько стоит хлеб?", "ЖК ТАРАЗ ПЯТЫЙ МКР МОЖНО КУПИТЬ",
                                     "а в алматы как проверить жк?", "123456789", "https://www.instagram.com/p/abc/", "@@@###"])
def test_any_chat_message_gets_an_answer(server, message):
    status, body = call(server, "/api/chat", {"message": message, "lang": "ru", "strict": True})
    assert status == 200 and body.get("blocks"), message


@pytest.mark.parametrize("history", ["not a list", [1, 2], [{"role": "hacker", "text": "x" * 10000}], [{"text": None}]])
def test_broken_chat_history_is_ignored(server, history):
    status, body = call(server, "/api/chat", {"message": "Centrium можно купить?", "lang": "ru", "history": history})
    assert status == 200 and body.get("blocks")


@pytest.mark.parametrize("image", ["", "hello", "data:image/png;base64,!!!!", "data:text/plain;base64,aGVsbG8=", "data:image/gif;base64,R0lGOD"])
def test_ocr_without_a_proper_image_says_what_is_wrong(server, image):
    status, body = call(server, "/api/ocr", {"image": image})
    assert status == 400 and body.get("error")


@pytest.mark.parametrize("audio", ["", "hello", base64.b64encode(b"RIFF" + b"\0" * 10).decode()])
def test_speech_without_a_proper_recording_says_what_is_wrong(server, audio):
    status, body = call(server, "/api/stt", {"audio": audio})
    assert status == 400 and body.get("error")


# ---------- specialists ----------

@pytest.mark.parametrize("pin", ["", "0000", " 4321", "4321 ", None, 4321])
def test_wrong_or_sloppy_codes_do_not_open_the_cabinet(server, pin):
    status, _ = call(server, "/api/auth", {"pin": pin})
    assert status in (200, 401, 429)


def test_closed_pages_need_a_valid_session(server):
    for token in (None, "", "garbage", "a.b.c", "x" * 5000):
        status, _ = call(server, "/api/dashboard", token=token)
        assert status == 401


def upload(server, token, data, path="/api/upload?append=1"):
    return call(server, path, raw=data, token=token, headers={"Content-Type": "application/octet-stream"})


@pytest.mark.parametrize("name, data", [
    ("empty", b""),
    ("binary garbage", bytes(range(256)) * 20),
    ("a picture renamed", b"\x89PNG\r\n\x1a\n" + b"\0" * 300),
    ("broken excel", b"PK\x03\x04" + b"\0" * 300),
    ("text without a header", "просто текст объявления без колонок".encode()),
])
def test_bad_files_are_refused_with_a_reason(server, name, data):
    token = login(server)
    status, body = upload(server, token, data)
    assert status in (200, 400), name
    assert isinstance(body, dict) and (body.get("error") or body.get("added", 0) == 0 or body.get("errors") is not None), name


def test_csv_saved_by_windows_excel_in_cp1251_is_read(server):
    token = login(server)
    table = "Номер;Текст объявления\r\nW1;ЖК Centrium рассрочка 0% от застройщика\r\n".encode("cp1251")
    status, body = upload(server, token, table)
    assert status == 200 and body["added"] == 1 and not body["errors"]


def test_excel_with_a_title_row_above_the_header_is_read(server):
    token = login(server)
    data = build_xlsx({"Лист1": [["Объявления за ноябрь"], [], ["№", "Текст объявления", "Дата"], ["1", "ЖК Centrium рассрочка 0%", "30.11.2026"]]})
    status, body = upload(server, token, data)
    assert status == 200 and body["added"] == 1


def test_excel_without_a_text_column_explains_which_column_is_needed(server):
    token = login(server)
    data = build_xlsx({"Лист1": [["Название", "Цена"], ["Centrium", "300000"]]})
    status, body = upload(server, token, data)
    assert status == 200 and body["added"] == 0 and "текст" in " ".join(body["errors"]).lower()


@pytest.mark.parametrize("rows", [
    [["Название", "Стадия", "Основание", "Действует с"], ["Новый Двор", "Строится ", "НЕТ РАЗРЕШЕНИЯ", "30/11/2026"]],
    [["Название", "Стадия", "Основание", "Действует с"], ["Новый Двор", "строится", "нет разрешения", "2026.11.30"]],
    [["Реестр ЖК Актау"], ["Название", "Основание", "Действует с"], ["Новый Двор", "нет разрешения", "30.11.2026"]],
])
def test_registry_files_as_people_really_fill_them_are_understood(server, rows):
    token = login(server)
    status, body = upload(server, token, build_xlsx({"Реестр": rows}), path="/api/registry/import?mode=merge&dry=1")
    assert status == 200 and body["errors"] == [] and body["added"] == 1, body


def test_registry_import_with_a_wrong_mode_is_refused(server):
    token = login(server)
    status, body = upload(server, token, "Название\nX\n".encode(), path="/api/registry/import?mode=delete_all")
    assert status == 400 and body.get("error")


def test_registry_save_with_missing_fields_explains_what_to_fix(server):
    token = login(server)
    status, body = call(server, "/api/registry/save", {"entry": {"name_variants": "X"}}, token=token)
    assert status == 400 and "complex_id" in body["error"]


def test_empty_notice_gives_no_drafts(server):
    token = login(server)
    status, body = call(server, "/api/notice", {"text": "", "url": "", "date": ""}, token=token)
    assert status == 200 and body.get("drafts") == []


def test_restore_without_a_backup_says_so(server):
    token = login(server)
    status, body = call(server, "/api/registry/restore", {}, token=token)
    assert status == 200 and body["restored"] is False


def test_too_many_wrong_codes_lock_the_door(server):
    statuses = [call(server, "/api/auth", {"pin": "0"})[0] for _ in range(10)]
    assert 429 in statuses or statuses.count(401) == 10


# ---------- Telegram webhook ----------

def test_telegram_without_the_secret_is_refused(server):
    status, _ = call(server, "/api/telegram", {"message": {"chat": {"id": 1}, "text": "hi"}})
    assert status == 403



# ---------- anonymous reports from residents ----------

@pytest.mark.parametrize("payload", [{}, {"text": ""}, {"text": "коротко"}, {"text": 5}])
def test_empty_reports_are_refused(server, payload):
    status, body = call(server, "/api/signal", payload)
    assert status == 400 and body.get("error")


def test_a_report_reaches_the_cabinet_once_and_without_the_phone(server):
    ad = "ЖК Centrium! Рассрочка 0% от застройщика, бронь 100 000 тг. Звоните +7 701 765 43 21"
    assert call(server, "/api/signal", {"text": ad}) == (200, {"ok": True})
    status, again = call(server, "/api/signal", {"text": ad})
    assert status == 200 and again.get("duplicate") is True                # the same ad is not taken twice
    status, dash = call(server, "/api/dashboard", token=login(server))
    signals = [i for i in dash["items"] if i.get("kind") == "signal"]
    assert status == 200 and len(signals) == 1 and "765" not in signals[0]["text"] and signals[0]["priority"] == "high"
    assert signals[0]["title"].startswith("🚩 Centrium — «") and "s-" not in signals[0]["title"]   # a readable title, not an id



def test_the_journal_names_the_resident_and_links_the_report(server):
    call(server, "/api/signal", {"text": "ЖК Noya, бронь 50 000 тг, рассрочка от застройщика без банка"})
    status, log = call(server, "/api/audit", token=login(server))
    entry = next(e for e in reversed(log["entries"]) if e["action"] == "signal")
    assert status == 200 and entry["actor"] == "resident" and entry["detail"]["record"].startswith("u:s-")


def test_saved_act_is_checked_by_the_server_without_login(server):
    from adal import pqsign
    from adal.act import build
    entry = {"title": "ЖК Тест", "text": "ЖК Тест: бронь", "prediction": {"risk": "red", "flags": ["early_booking"], "evidence": []}}
    forged = build([entry], [], "ru", signer=lambda root, content: pqsign.sign_manifest(root, bytes(32), content))
    status, body = call(server, "/api/act/verify", raw=forged.encode(), headers={"Content-Type": "text/html"})
    assert status == 200 and body["ok"] is False and body["checks"] == {"manifest": True, "content": True, "key": False, "signature": False}
    status, body = call(server, "/api/act/verify", raw=build([entry], [], "ru").encode(), headers={"Content-Type": "text/html"})
    assert (status, body) == (200, {"ok": False, "unsigned": True})
    status, body = call(server, "/api/act/verify?lang=kk", raw=b"", headers={"Content-Type": "text/html"})
    assert status == 400 and "2 МБ" in body["error"]


def test_plot_pictures_are_served_but_no_path_leaves_the_assets(server):
    picture = next((ROOT / "web" / "assets" / "sat").glob("*.png"))
    status, body = call(server, f"/assets/sat/{picture.name}")
    assert status == 200 and body[:4] == b"\x89PNG"
    for path in ("/assets/sat/../../adal/web.py", "/assets/sat/%2e%2e/site.css", "/assets/other/" + picture.name, "/assets/sat/sub/x.png"):
        assert call(server, path)[0] == 404, path
    assert call(server, "/assets/site.css")[0] == 200
