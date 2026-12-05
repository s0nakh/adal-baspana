<div align="center">

![Adal Baspana](docs/banner.en.svg)

# Adal Baspana · a dossier on every Aktau residential complex

_An ad checked against the permit registry and against the law: a risk traffic light, verbatim quotes, a link to every source_

</div>

> **AI Hackathon 2026 · Aktau · Case 1 “Checking a residential complex before purchase”** (solo, team **ZeroLatency**). Customer: the State Institution “Department of Construction, Architecture and Urban Planning of Mangystau Region”. The customer has no data, so the registry, texts and sources were collected from open sources; 162 labelled ads (55 real and 107 synthetic marked `synthetic`).

<div align="center">

![HACKATHON](https://img.shields.io/badge/HACKATHON-AI%202026%20%C2%B7%20AKTAU-2430ff?style=for-the-badge)![CASE](https://img.shields.io/badge/CASE-ADAL%20BASPANA-15171c?style=for-the-badge)![PYTHON](https://img.shields.io/badge/PYTHON-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)![RUNTIME](https://img.shields.io/badge/RUNTIME-STDLIB%20ONLY-5a5f68?style=for-the-badge)![DOCKER](https://img.shields.io/badge/DOCKER-MAKE%20PREDICT-2496ED?style=for-the-badge&logo=docker&logoColor=white)![LLM](https://img.shields.io/badge/HYBRID-RULES%20%2B%20ALEMLLM-e5655d?style=for-the-badge)
![TESTS](https://img.shields.io/badge/TESTS-310%20PASSED-17805a?style=for-the-badge)![REGISTRY](https://img.shields.io/badge/REGISTRY-18%20%D0%96%D0%9A-2430ff?style=for-the-badge)![ART.23](https://img.shields.io/badge/LAW-ART.%2023%20X--RAY-cf3a2c?style=for-the-badge)![UI](https://img.shields.io/badge/UI-RU%20%C2%B7%20KK-c8a45d?style=for-the-badge)![EXPORT](https://img.shields.io/badge/EXPORT-XLSX%20%C2%B7%20JSON-1d6f42?style=for-the-badge)![ROBOTS.TXT](https://img.shields.io/badge/ROBOTS.TXT-RESPECTED-17805a?style=for-the-badge)![DATA](https://img.shields.io/badge/DATA-162%20LABELLED%20%C2%B7%2046%25%20KK-17805a?style=for-the-badge)![BUILT WITH](https://img.shields.io/badge/BUILT%20WITH-CLAUDE%20CODE-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
[![LIVE DEMO](https://img.shields.io/badge/LIVE%20DEMO-NETLIFY-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)](https://adal-baspana-zerolatency.netlify.app)[![VIDEO DEMO](https://img.shields.io/badge/VIDEO%20DEMO-YOUTUBE%20%C2%B7%202%3A01-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/watch?v=1duRExa5rX4)[![SLIDES](https://img.shields.io/badge/SLIDES-GOOGLE%20DRIVE-2430ff?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1XAwtQAcDO2sYWl-7SE0uIHk12Kz17Cou/view?usp=sharing)![VOICE](https://img.shields.io/badge/VOICE-ELEVENLABS%20MARUSYA%20G-15171c?style=for-the-badge&logo=elevenlabs&logoColor=white)
[![TELEGRAM BOT](https://img.shields.io/badge/TELEGRAM%20BOT-%40abaspanabot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/abaspanabot)[![OCR](https://img.shields.io/badge/OCR-SCREENSHOTS-ff9a2e?style=for-the-badge)](#-done-beyond-the-brief)[![VOICE](https://img.shields.io/badge/VOICE-KK%20%C2%B7%20RU-ff9a2e?style=for-the-badge)](#-done-beyond-the-brief)[![PRIVACY](https://img.shields.io/badge/PRIVACY-LAW%2094--V-17805a?style=for-the-badge)](#-personal-data)

[**💡 Idea**](#-idea) · [**🖥 Site**](#-site) · [**⚖️ Article 23 x-ray**](#️-article-23-ad-x-ray) · [**🏗 Architecture**](#-architecture) · [**📊 Metrics**](#-metrics-on-validation) · [**🗂 Data**](#-data-and-sources) · [**🚀 Run**](#-run) · [**📝 SUBMISSION**](SUBMISSION.md) · [**🛡 Personal data**](#-personal-data)

[🇷🇺 Русский](README.md) · [🇰🇿 Қазақша](README.kk.md) · **🇬🇧 English**

</div>

---

## 🆕 What's new (December 2026)

| | What | Where to see it |
|---|---|---|
| 🛰 | **The satellite does not lie.** From open Copernicus Sentinel-2 imagery the system shows whether work is going on at a complex's plot in the last year, with a year-by-year history since 2023. Three complexes without a permit where building is going on now stand out; finished complexes do not | ad check on the site (e.g. SK Towers), record card in the cabinet |
| 🔍 | **Someone else's render.** A screenshot of an ad is compared with photos of 50 Aktau complexes from the open catalogue: if the picture belongs to another complex, the resident sees it with a link. Own JPEG reader without libraries; on the test 200 of 200 found, 0 errors | Telegram bot and the "Ad screenshot" button on the site |
| 🗺 | **Map of promises.** All 44 Aktau complexes on our own satellite picture of the city. Each point's colour is computed live from the registry, the ad feed, residents' reports and the satellite check: red means no permit, yet sales or construction are going on. No map service or library | specialist's cabinet, "Map" tab |
| 🔏 | **Pictures and act under one signature.** Scene ids and SHA-384 of the pictures are part of the act: the post-quantum ML-DSA-65 signature and the Solana timestamp fix both the text and the pictures; changing any part fails verification | cabinet: "Act", "Check act" |
| 🖨 | **Act as PDF.** The act file has a "Save as PDF / print" button; the original for signature checks is the HTML | any act from the cabinet |
| 🚩 | **Repeated resident reports are recognised**, even as a screenshot or retyped: a report count instead of duplicates, a 🚩 mark on an ad already found by the scanner | cabinet feed |
| 🏘 | **Prices by microdistrict**: medians for 10 Aktau microdistricts from 58 complexes in open catalogues, for the low-price signal | registry and data section |
| ⚡ | **Faster cabinet**: state sync downloads only changed files, sign-in and the log in about 1 second instead of 7 | specialist cabinet |

## 🎬 Demo

[![Adal Baspana: checking an ad on a laptop and a phone](docs/preview.png)](https://adal-baspana-zerolatency.netlify.app)

| | |
|---|---|
| 🌐 **Live site (residents)** | <https://adal-baspana-zerolatency.netlify.app> |
| 🏛 **Specialist cabinet** | <https://adal-baspana-zerolatency.netlify.app/specialist> · code `123` |
| 💬 **Telegram bot** | [@abaspanabot](https://t.me/abaspanabot) — forward an ad's text or screenshot |
| 🎥 **Video demo (2:01, voiced)** | [watch on YouTube](https://www.youtube.com/watch?v=1duRExa5rX4) |
| 📊 **Slides (11 slides, PDF, Russian)** | [open on Google Drive](https://drive.google.com/file/d/1XAwtQAcDO2sYWl-7SE0uIHk12Kz17Cou/view?usp=sharing) |
| 📦 **Final commit and all links** | [SUBMISSION.md → «🔗 Ссылки для жюри»](SUBMISSION.md#-ссылки-для-жюри) |
| 🔊 **Voice-over** | ElevenLabs, voice **Marusya G**; script: [`docs/VOICEOVER_RU.txt`](docs/VOICEOVER_RU.txt) |

The video was recorded automatically: the system WebKit plays the script [`tools/demo_script.js`](tools/demo_script.js) on the live site ([`tools/record_demo.swift`](tools/record_demo.swift)); the sound was added by [`tools/merge_av.swift`](tools/merge_av.swift).

---

## 💡 Idea

Input: the text of an advertisement (ru, kk or mixed). Output: the complex from the registry, a risk (red, yellow, green, “insufficient data”, “completed”), payment schemes without protection, the art. 23 check of the advertisement and the verbatim quotes everything rests on. For the construction department specialist the same works on a stream: a radar, a table with a source for every record, exports and an evidence act.

### 🧭 What the site does

| For residents ([home](https://adal-baspana-zerolatency.netlify.app)) | For the Department specialist ([/specialist](https://adal-baspana-zerolatency.netlify.app/specialist), code `123`) |
|---|---|
| 🔎 **Ad check** (text or 📷 screenshot): risk light, quotes highlighted in the text, art. 23 advertising check, questions for the seller | 📊 **Overview**: figures, priorities, ads without permit details, the queue “residents searched, not in the registry” |
| ⚖️ **How to buy legally**: 3 ways (art. 8–10) and contracts not to sign | 📰 **Feed**: radar records and uploaded posts, filters, text with highlighted quotes |
| 📄 **What to check with the developer**: 5 checks linked to the law and portals | 🗂 **Registry with history**: a new record closes the previous one with a date, history is never erased; **a whole registry imports from Excel or CSV**: checked first, then “merge” (with history) or “replace” (with undo) |
| 🗂 **Aktau registry**: status on the source date, search and filters | 📨 **Notice → registry**: rules and a model find complexes in an official notice, code checks every name against the text, the specialist saves |
| 🤖 **Assistant** (AlemLLM + Embedder, questions by 🎙 voice too): on topic and Aktau only, understands typos, every answer with sources and a number check | 🧾 **Detection act**, Excel, JSON, briefing, ⛓ **act anchored on Solana** |
| 🏛 **Official sources**: government sites, official notices, phone numbers for complaints | 📜 **Audit log** (hash chain, Aktau time), code login, logout, 30-minute session |
| 💬 **Telegram bot**: forward an ad's text or screenshot to the bot and get the same traffic light, quotes and questions for the seller in the messenger ([@abaspanabot](https://t.me/abaspanabot), [`adal/telegram_bot.py`](adal/telegram_bot.py)) | 📡 **Radar on the live version**: a short run on demand and a daily scheduled run (Vercel Cron) |


| Indicator | Value |
|---|---|
| 🗂 Registry / radar feed | **18** Aktau complexes with source and date / **76** records (55 Instagram posts, 21 Korter pages) |
| 🎯 Complex matching on val (87), system vs keyword baseline | **0.989** vs 0.092 |
| 🚦 recall(red) / FPR(red), rules + AlemLLM vs keyword baseline | **1.000 / 0.000** vs 0.655 / 0.379 |
| 📢 Developer posts with a permit number and date in the text (art. 23) | **0 of 42** |
| 🧪 Code / tests / dependencies | 4,900 lines of code (`adal/`) / **310** tests / **0** external (standard library and a vendored copy of dilithium-py) |

### 🎯 Case criteria → where to verify

| Criterion | Points | What was done and where to check |
|---|---|---|
| Task solved | 25 | All 9 flags and 5 risk levels by the brief's ladder: [`adal/risk.py`](adal/risk.py); DEMO-01, Appendix A and the section 9 paraphrases in [`tests/test_brief_cases.py`](tests/test_brief_cases.py); line-by-line check against the brief in [`docs/TZ_COMPLIANCE.md`](docs/TZ_COMPLIANCE.md); registry with validity dates; output by [`schemas/prediction.schema.json`](schemas/prediction.schema.json), checked by `make validate`; [data and labelling](#-data-and-labelling) documented; [buyer page](https://adal-baspana-zerolatency.netlify.app) in RU/KK and [specialist cabinet](https://adal-baspana-zerolatency.netlify.app/specialist) with a table, Excel and JSON |
| Technical implementation | 25 | `make predict` in a clean Docker with no network (600 ads in 1 s), 310 tests, [metrics on the frozen val](#-metrics-on-validation) reproduced by `make eval`, [architecture](#-architecture), [API](#-api), [security](#-security-and-threat-model); live server on Vercel with a state store |
| Use of AI | 20 | Hybrid of rules and AlemLLM (`make predict-llm`): recall(red) 0.966 → 1.000 on val with FPR(red) 0; a model flag is accepted only with a verbatim quote; a keyword baseline for comparison; [cost per 1,000 ads](#-cost-per-1000-ads); [Alem Plus](#-use-of-alem-plus): assistant, Embedder, OCR, voice |
| Applicability and scale | 15 | Automates manual social media monitoring; registry with history and an [update procedure](#-the-registry-and-how-to-keep-it-current); official notice → registry drafts; detection act with a Solana timestamp; audit log; a new region needs only its registry |
| Presentation | 15 | [Live version](https://adal-baspana-zerolatency.netlify.app) in RU/KK, [slides](https://drive.google.com/file/d/1XAwtQAcDO2sYWl-7SE0uIHk12Kz17Cou/view?usp=sharing), demo video, README in three languages, [SUBMISSION](SUBMISSION.md) |

---

## 🏗 Architecture

> **The language model proposes, code decides.** The model writes no facts: every statement is verified by a program; answers are assembled by code from the registry, the feed, the law and the check results.

```mermaid
flowchart LR
    subgraph IN[Sources]
      K[Korter] & T[Mangystau Telegram channel] & I[Instagram: public posts]
    end
    IN -->|robots.txt · 1 запрос/с| MON[monitor.py<br/>parse → feed record]
    MON --> CK[pipeline.check]
    REG[(registry.csv<br/>valid_from · valid_to · source_ref)] --> CK
    CK --> FEED[(feed.json)]
    FEED --> AD[ad_law.py<br/>art. 23] --> API
    FEED --> ACT[act.py<br/>SHA-256] --> SOL[(Solana Memo)]
    CK --> API[web.py · HTTP API]
    QA[qa.py<br/>BM25 + AlemLLM] --> API
    API --> UI[web/index.html<br/>buyer · specialist · chat]
```

```mermaid
flowchart LR
    U[Resident / specialist] --> N[Netlify<br/>adal-baspana-zerolatency.netlify.app]
    N -->|proxy| V[Vercel serverless<br/>api/index.py = the same adal.web]
    V <-->|registry · audit log · queue · posts| H[(Hugging Face<br/>private dataset)]
    V --> A[Alem Plus<br/>AlemLLM · KazLLM · Embedder]
    V --> S[(Solana devnet)]
```

Live site: Netlify forwards requests to a Vercel serverless function ([`api/index.py`](api/index.py)) that runs the same handler as `python3 -m adal.web`. Its disk is read-only, so mutable data (registry, audit log, residents' queue, uploaded posts, Solana records) lives in a private Hugging Face dataset and is synced after every change ([`adal/hfsync.py`](adal/hfsync.py), [`adal/state.py`](adal/state.py)). Without these settings the code uses the `data/` folder as before.


```mermaid
sequenceDiagram
    participant U as Buyer
    participant W as web.py
    participant C as chat.respond
    participant P as pipeline.check
    participant L as AlemLLM
    U->>W: POST /api/chat {message, lang, strict}
    W->>C: respond()
    C->>C: intent rules (ru/kk) → howto · lookup · check_text · list_public
    alt ad text
        C->>P: check(text)
        P->>P: match_complex → extract (rules [+ LLM]) → 2 quote checks → assess (лестница)
        P-->>C: risk · flags · evidence
        C->>C: ad_law.check_ad, if the complex is not in the registry: callout + specialist queue
    else question outside the rules
        C->>C: qa.retrieve (BM25)
        C->>L: passages + question (if a key is set)
        L-->>C: answer → check: every sentence is supported by the passages
    end
    C-->>W: blocks (verdict · checklist · callout · sources · text)
    W-->>U: JSON
```

### 1. Complex matching ([`adal/match.py`](adal/match.py))

`compact()` normalisation: lower case, Kazakh letters folded to Russian ones (ә→а, қ→к, ң→н, ү→у…), diacritics stripped (NFKD), `q→k`, everything but letters and digits removed. A registry name (at least 4 characters) is searched as a substring of the normalised text. One hit gives `matched`; several give `insufficient_data` (ambiguous); none but with a marker such as “ЖК”, “ТҮК”, “тұрғын үй кешені”, “Residence”, “Towers”, “Plaza” gives `not_found`. A registry record applies only if `valid_from ≤ ad date < valid_to`; otherwise the basis counts as unknown.

### 2. Payment schemes ([`adal/extract.py`](adal/extract.py))

Regular-expression rules (ru/kk/translit) built on the definitions of section 4.1 yield the flags `early_booking`, `direct_installment`, `preliminary_contract`, `share_scheme`; the quote is the whole text line around the trigger. ДДУ and ҮҚШ are legal contracts, not a scheme; a first instalment alone is not a scheme either (Appendix A, case 5); a negation or a warning (“бронь бесплатная”, “рассрочки нет”) gives no flag. In the hybrid (`--llm`, `make predict-llm`) AlemLLM receives the definitions of section 4.1 and returns flags with quotes. The code accepts a model flag only if (1) the quote occurs verbatim in the text and (2) the quote is not a negation. So the model adds paraphrases without trigger words (“закрепим за вами квартиру”, “алдын ала келісімшарт”) but cannot invent a scheme. What is accepted enters `evidence`.

### 3. Risk ladder ([`adal/risk.py`](adal/risk.py))

A pure function with no I/O. `scope` = `completed` / `pre_completion` / `unknown` from the registry stage.

| Condition | Risk |
|---|---|
| complex not identified | 🟡 `yellow` if `price_anomaly`, else `insufficient_data` |
| house completed | 🏠 `not_applicable` (`yellow` with an independent mismatch); payment schemes are dropped |
| under construction, **no permit and a payment scheme** | 🔴 **`red`** |
| developer mismatch / price / no permit / problem house / under construction with a scheme | 🟡 `yellow` |
| basis is neither `permit` nor `guarantee`, or scope unknown | ⚪ `insufficient_data` |
| otherwise | 🟢 `green` |

Conflicting sources give “undetermined”, never a confident verdict.

### 4. Article 23 x-ray ([`adal/ad_law.py`](adal/ad_law.py))

Article 23 of Law No. 486-V ([adilet.zan.kz](https://adilet.zan.kz/rus/docs/Z1600000486)) requires an advertisement of a house under construction to state the number and date of the akimat permit or guarantee contract, and data about the developer and the authorized company. For each of the three: `found` with a quote, `partial` (number without date) or `missing`. It applies to developers' own posts (Instagram, uploaded files) that offer flats; catalogue pages are not checked. Across the feed: **0 of 42** carry a number and date. Only the text is checked and the details may be in the picture: a reason to request documents, not proof of a violation.

### 5. Answers to any question ([`adal/qa.py`](adal/qa.py))

No training is needed: a question the rules did not route goes to retrieval over a corpus (summaries of art. 7, 12, 12-1, 18, 23, 41; reference topics; a card per complex). BM25 (`k1=1.4`, `b=0.75`, 5-character stems, threshold 2.0): outside the corpus nothing is retrieved and the answer is an honest refusal. With a key KazLLM phrases the answer **from the retrieved passages only**; `verified_answer()` accepts it only if for every sentence ≥70% of the content words occur in the passages. Otherwise the passage itself is shown. Without a key retrieval works.

### 6. Radar ([`adal/monitor.py`](adal/monitor.py), [`adal/instagram.py`](adal/instagram.py))

| Source | How we read it |
|---|---|
| 🏘 Korter | public pages, `robots.txt`, 1 request/s: complex, developer, stage, instalments, photo |
| ✈️ Telegram channel of the Mangystau Public Communications Centre | `t.me/s/`: official messages |
| 📸 Instagram | public posts found through a search index (27 with direct links, kept in `data/instagram_posts.json`); the official Graph API with the operator's token; a specialist pastes a link by hand. The site does not discover new posts by itself without an API token |
| 🚫 Krisha.kz, OLX, WhatsApp | ads are not read; from Krisha only photos of complex pages and article links |

Record priority: `high` (red risk, or the object not found while selling under an unprotected scheme), `medium`, `low`, `info` (official messages).

---

## 🔌 API

| Method and path | Access | Purpose |
|---|---|---|
| `GET /` · `/api/registry` · `/api/gallery` · `/api/example` · `/api/health` | public | site, registry with photos, a real post as an example, health |
| `POST /api/chat` `{message, lang, strict}` | public | assistant: blocks `verdict`, `checklist`, `callout`, `sources`, `text`, `list`, `table`, `actions`; `strict` pins the answer language |
| `POST /api/check` `{text, date}` | public | plain brief-schema answer |
| `POST /api/verify` `{text}` | public | SHA-256 of the text and whether it is in the evidence log |
| `POST /api/auth` `{pin}` | public | specialist token (6 attempts per minute) |
| `GET /api/audit` · `/api/dashboard` · `/api/scan/status` · `/api/export/xlsx` · `/api/export/json` · `/api/report` · `/api/act` | `X-Token` | feed, exports, briefing, evidence act |
| `POST /api/scan` · `/api/upload` · `/api/anchor` | token | scan, file upload (JSONL, JSON or CSV from Excel), Solana timestamp |
| `GET /api/guide?lang=` | public | buyer's guide: legal ways, documents, official notices, phone numbers |
| `POST /api/registry/save` · `/api/notice` · `/api/logout` | token | new version of a registry record, drafts from an official notice, logout |

Check response ([`schemas/prediction.schema.json`](schemas/prediction.schema.json)): `listing_id`, `complex_id`, `match_status`, `match_confidence`, `construction_scope`, `price_kind`, `flags[]`, `risk`, `evidence[]` (types `text`, `registry`, `lookup`), `advice_ru`, `advice_kk`. CLI: `python3 -m adal.predict --input X.jsonl --output Y.jsonl`.

Configuration (environment or `.env`): `KAZLLM_API_KEY`, `ALEM_CHAT_API_KEY` and `ALEM_CHAT_MODEL` (AlemLLM: the assistant and the hybrid check), `ALEM_EMBED_API_KEY` (Embedder), `ALEM_OCR_API_KEY` (Deepseek OCR), `ALEM_STT_API_KEY` (Speech-to-text), `TELEGRAM_BOT_TOKEN` (bot), `CRON_SECRET` (scheduled radar), `SPECIALIST_PIN`, `SESSION_SECRET`, `HF_TOKEN` and `HF_DATASET` (state store), `ADAL_STATE_DIR`, `SOLANA_KEY_FILE` / `SOLANA_SEED_HEX`. A placeholder key `...` is ignored; template: [`.env.example`](.env.example).

---

## 🧾 Evidence act and a Solana timestamp

Posts get deleted once they draw attention. For every feed record the service keeps the link, the capture time, the quotes, the art. 23 result, the registry status and a **SHA-384 of the normalised text** (whitespace collapsed). [`adal/act.py`](adal/act.py) turns them into a printable “Evidence act” with the law references and a fingerprint of the whole act (SHA-384 over the sorted record hashes). A hash proves integrity but not time: the operator could have recomputed it.

So the act's fingerprint can be **written to the Solana blockchain** ([`adal/solana.py`](adal/solana.py)): a Memo-program transaction with the text `adal:v2:<sha384>` (acts before the switch to SHA-384: `adal:v1:<sha256>`; only the hash goes on chain, never the text). The block time is not controlled by the operator and anyone can check the record in [Solana Explorer](https://explorer.solana.com/). Dependency-free: Ed25519 in pure Python, checked against the RFC 8032 test vector; base58 and the transaction format are our own, 3 tests. The signing key stays local (`.solana/`, outside git). Devnet is free (test SOL from [faucet.solana.com](https://faucet.solana.com)); on mainnet a signature costs 5,000 lamports, a fraction of a cent. Limits: devnet ledgers may be reset, so real use needs mainnet; the static Netlify version has no key and the button answers 501. The document is a reference and needs review by a specialist and a lawyer.

**Post-quantum signature of the act.** The whole act (the record fingerprint and the file itself, except the signature block) is signed with the system's key under **ML-DSA-65 (NIST FIPS 204)** ([`adal/pqsign.py`](adal/pqsign.py)). The signature proves who issued the act and cannot be forged even with a quantum computer, unlike Ed25519, which Solana uses for the timestamp (the chain accepts no other signature). The public key is published in [`docs/act_signing_key.pub`](docs/act_signing_key.pub). In the specialist's cabinet the act opens with the "Evidence act" button and is saved as a file with "Download act" (each record has the same pair). The "Check act" button takes a saved file and shows the checks: the record fingerprint is recomputed, the file is unchanged, the key matches the published one, the signature is valid. If the act was edited, it shows which check failed. The same check without our server, for example for a court or a prosecutor: `python3 tools/verify_act.py act.html`; it needs only this repository and Python. The key is created with `python3 tools/make_act_key.py` and kept only in `.env` (`ACT_SIGNING_SEED`); without a key the act is issued unsigned. The key is a demo key: the system's developer created it, it is not a government key, and the signature only shows that Adal Baspana produced the act and that it has not been changed since. On adoption the department creates its own key with the same command and publishes its public part. Implementation: [dilithium-py](https://github.com/GiacomoPope/dilithium-py) 1.5.1 (MIT, pure Python), copied into [`adal/_vendor/`](adal/_vendor/), so nothing has to be installed. Before adoption it was checked against the official NIST ACVP vectors: key generation 75 of 75, signing 90 of 90, verification 45 of 45; a sample of the ML-DSA-65 vectors is part of the tests ([`tests/test_pqsign.py`](tests/test_pqsign.py)). The act's hashes moved to SHA-384 (as in CNSA 2.0). SHA-256 stays in internal identifiers and in the audit-log chain: NIST considers it strong against quantum computers too, and switching would break verification of the log already written.

**Live example** (an act before the switch to SHA-384, format `adal:v1`): an act over the 12 high-priority records, fingerprint `5d038a85069147d0d0c125e1b5573c793007ca45c55492c3123c7dae0468215d`, written to devnet: [transaction](https://explorer.solana.com/tx/5pLtUKzLdHr2aPXALZonBA1hM5GRfLobPBr5jt9rmq17dRWmRVZYTtsUouhP3KD8VBwBECqD2Z7TKLYamfvwQXYt?cluster=devnet). The record was confirmed by reading it back from the chain (`solana.verify`).

**🛰 Satellite check of the plot** ([`adal/satellite.py`](adal/satellite.py), [`tools/satellite_watch.py`](tools/satellite_watch.py)). Plot coordinates are known for 8 registry complexes (korter.kz catalogue pins and an OpenStreetMap outline, with links in [`data/sources/complex_locations.csv`](data/sources/complex_locations.csv)). From open Copernicus Sentinel-2 imagery (10 m per pixel, no key) a median picture of a 640 m square around the plot is built for each autumn 2023–2026, and the pattern of the central 200 m square is compared with the previous autumn (brightness correlation). Only the needed tile of the scene is downloaded, with no external libraries. The result for the last year is "changes visible" (below 0.88), "no change visible" (from 0.92) or "unclear"; when the two halves of one autumn disagree (control below 0.90) the result is always unclear. On the 8 plots finished complexes stay at 0.92–0.98 year to year, while all three complexes building without a permit right now (SK Towers, Munara, TaRas) score 0.82–0.85; Noya shows a large break in 2023→2024 (0.34). The sample is small, so this is a pointer for a site visit, not proof: a 10 m pixel does not show who builds what. The yearly pictures are shown to residents next to the verdict and to the specialist in the record card; the act lists the scene ids and the SHA-384 of every median picture. These hashes are part of the act manifest, so the ML-DSA signature and the Solana timestamp fix the pictures too, and swapping one picture fails verification. Refresh once a year after the autumn: `python3 tools/satellite_watch.py` (about 10 minutes).

**🗺 Map of promises** ([`adal/promises.py`](adal/promises.py), [`tools/build_map.py`](tools/build_map.py)). The "Map" tab of the cabinet shows the whole city: our own 10×10 km picture of Aktau (the clearest recent Sentinel-2 scene, 20 m per pixel) with 44 complexes on it — 7 registry plots and pins of the open korter.kz catalogue. The server computes each point's colour on every opening by a plain rule a specialist can explain: red — no permit in the registry, but there are ads, residents' reports or changes on the satellite pictures; yellow — no permit and no activity, or a permit but ads promise booking, a developer's installment plan or a below-market price; green — a permit or a guarantee; grey — the complex is in the catalogue but not in the registry (a candidate to check). The point grows with ads and reports. On the right, a "hottest first" list; a click opens a card with the reasons, the satellite history and an "Ads in the feed" button. The picture and points are a plain image and SVG, with no map service, keys or libraries. Rebuild the picture and pins: `python3 tools/build_map.py` (about 2 minutes).

**🔍 Someone else's render** ([`adal/renders.py`](adal/renders.py), [`adal/jpeg_dc.py`](adal/jpeg_dc.py), [`tools/build_render_library.py`](tools/build_render_library.py)). A developer without a permit sometimes advertises with a photo of another, already built complex. When a resident sends a screenshot of an ad to the bot or the site, the picture is compared with a reference set of Aktau complex photos from the open korter.kz catalogue (50 unique photos; only fingerprints and links are kept, not the photos). If the photo belongs to another complex, the verdict says "the picture matches the photo of complex X in the open catalogue" with a link to its page; a complex's own photo gives no message. A match is not called a violation: developers share photos with agencies. Fingerprint: a 128-bit difference hash of brightness over windows of the screenshot and crops of the catalogue photo. JPEG is read without external libraries: only the mean brightness of each 8×8 block is taken (the picture at 1/8 size); this works for progressive JPEG from Instagram too and matches a full decode to 0.1 brightness levels on average. Test on 50 catalogue photos with 4 kinds of damage each (recompressed, edges cut by 15%, placed in a screenshot frame, both): 200 of 200 found, never the wrong complex; copies of one photo differ by at most 16 of 128 bits, the closest other photo by 27, the threshold is 20. The damage is synthetic: on real ads with large captions over the photo accuracy may be lower. Rebuild: `python3 tools/build_render_library.py`.

### Audit log

Every specialist action (login, failed login, scan, upload and adding a post, exports, briefing, act, Solana write) and residents' queries about unknown complexes are written by [`adal/audit.py`](adal/audit.py): an entry holds only the action code and counters (no texts or phones) and carries the hash of the previous one, so deleting or editing any line breaks the chain and the interface shows “Chain intact”. The log is shown to the specialist at the bottom of the page in Russian and Kazakh.


---

## 🏷 Data and labelling

The set follows section 6.2 of the brief: [`tools/build_dataset.py`](tools/build_dataset.py) builds the files from [`data/sources/`](data/sources/); the requirement-by-requirement check is in [`docs/TZ_COMPLIANCE.md`](docs/TZ_COMPLIANCE.md).

| | train | val | total |
|---|---|---|---|
| 📥 Real public Instagram posts (`source: real`) | 28 | 27 | 55 |
| 🧪 Synthetic (`source: synthetic`) | 47 | 60 | 107 |
| 🇰🇿 Kazakh or mixed | | | **45.7%** (74 of 162) |
| 🚦 Risk levels | | red 29 · yellow 32 · insufficient_data 14 · not_applicable 5 · green 7 | each ≥12 |
| 🚩 Flags | | each ≥4 | each ≥8 |

| | How it was done |
|---|---|
| 📥 **Real** | open Instagram pages, no login. Train holds the 28 posts the first rules were written on. Val holds 27 newer posts collected later by the radar; duplicates of train were removed. For 17 of them the radar kept the start of the caption (up to ~200 characters, ending in “…”), so val texts are shorter: 157 characters on average against 304 in train. Files: [`data/listings_train.jsonl`](data/listings_train.jsonl), [`data/listings_val.jsonl`](data/listings_val.jsonl), labels in `data/labels_*.jsonl` |
| 🧪 **Synthetic** | 107 ads built from section 4 and Appendix A: the paraphrases of section 9 (“закрепим за вами квартиру”, “рассрочка без банка”), negations and warnings, transliteration, ДДУ and ҮҚШ as legal contracts, registry versions by date. Metrics for real and synthetic ads are reported separately |
| 📚 **Teaching records** | synthetic ads refer to teaching registry rows DEMO-C1…C6 and the district DEMO-D1 with a 400,000 ₸/m² median (like DEMO-R1 in the brief). They live only in `data/registry_eval.csv` and `data/market_prices_eval.csv`; the site and the bot use the real registry [`data/registry.csv`](data/registry.csv) |
| 🔒 **Frozen val** | SHA-256 of the validation files is stored in [`docs/val_freeze.json`](docs/val_freeze.json) by commit `d62543f`, before any rule change; val is not used to tune rules or the prompt |
| 🕶 **Depersonalisation** | phones, names and links to personal profiles are replaced with `<phone>`, `<name>`, `<url>`; complex and developer names are kept (brief 6.2) |
| ✍️ **Who labelled** | real train: the author, by the rules of section 4; real val: the AI assistant Claude Code from the post text, without seeing the system's output; synthetic: Claude Code together with the label, from the author's description. The same assistant wrote the rules and the synthetic ads, so the headline number is the metric on real texts |
| ❔ **Disputed cases** | marked with `needs_review` and `label_note`. Rule: if sources disagree or the text is not enough, the label is “undetermined”, not a confident verdict |

Examples that raised doubts:
- **AKT-R-004/005/006**: the Department's notice of 02.09.2026 says the building is unfinished, while a video shows it lived in: recorded as a source conflict.
- **AKT-R-011/012**: the akimat says “unfinished”, the Korter catalogue says “4 buildings delivered”: the complex status is undetermined.
- **AKT-R-014/015**: a reseller below the developer's price (possibly an assignment of claim), not a sale by the developer.
- **AKT-R-022**: “first instalment 15%” without an instalment offer is not a scheme under Appendix A (case 5). The label was corrected from `direct_installment`/red to `no_permit`/yellow.
- **AKT-R-001/023**: the scheme is named only by a hashtag or general words (“convenient payment terms”): no flag.

## 📊 Metrics on validation

87 val ads, formulas of section 10 of the brief. Three engines run the same pipeline (registry, dates, risk ladder) and differ only in how they find payment schemes:

- **baseline**: keywords only, no registry and no dates (the comparison section 9 asks for);
- **rules**: ru/kk/translit regular expressions built on the definitions of section 4.1;
- **rules + AlemLLM**: the hybrid. The model proposes a flag with a quote; the code accepts it only if the quote occurs verbatim in the text and is not a negation.

Reproduce: `make eval` and `make eval-llm` (key in `.env`) → [`docs/metrics_val.json`](docs/metrics_val.json).

| Metric | Baseline | Rules | **Rules + AlemLLM** |
|---|---|---|---|
| Matching accuracy (`match_status` + `complex_id`) | 0.092 | 0.989 | **0.989** |
| recall(red) | 0.655 | 0.966 | **1.000** |
| FPR(red), lower is better | 0.379 | 0.000 | **0.000** |
| macro-F1 over 9 flags | 0.291 | 0.972 | **0.988** |
| Weighted risk F1 (brief formula) | 0.187 | 0.992 | **1.000** |
| `price_kind` accuracy | 0.850 | 1.000 | **1.000** |

By part (rules + AlemLLM):

| Part | n | Matching | recall(red) | FPR(red) | Flag macro-F1 | Weighted risk F1 |
|---|---|---|---|---|---|---|
| Real | 27 | 0.963 | 1.000 | 0.000 | 0.833 (6 of 9 defined) | 0.833 |
| Synthetic | 60 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 |
| Kazakh and mixed | 31 | 0.968 | 1.000 | 0.000 | 0.978 | 1.000 |

| | What to know |
|---|---|
| 🤖 **What the model adds** | paraphrases without trigger words. A val example: “Centrium ТК: алдын ала сатып алу-сату шартын жасаймыз”. The rules miss the preliminary contract, AlemLLM finds it with a quote. The model never added a false red (FPR 0) |
| ⚖️ **Baseline** | without the registry and dates every post with the word “рассрочка” turns red: FPR(red) 0.379. The registry, dates and the rules of 4.1 bring it to 0 |
| 🧮 **Real texts** | real Aktau posts have no example of `preliminary_contract`, `share_scheme`, `developer_mismatch` or the green level, so macro-F1 is over 6 flags and the weighted F1 is capped at 0.833. These classes are covered by synthetic ads and tests |
| 📜 **History** | the same val measured with the old rules before the changes: [`docs/metrics_history/val_before_rule_changes.json`](docs/metrics_history/val_before_rule_changes.json) (recall(red) 0.655, macro-F1 0.862) |
| ⚡ **Speed** | 600 ads in Docker in 1.0 s including interpreter start; with the model 2.1–2.2 s per ad on average (one call) |

**Where the system errs.** Post `AKT-V-ig-Df9qwAKDX-V` (“…Ақтаудың 14-шағын ауданында орналасқан заманауи тұрғын үй кешені” with no name): the label is “complex not named” (`insufficient_data`), the system answers “complex not found” (`not_found` + `unknown_object`). The risk level matches (`insufficient_data`); only the match status is wrong: the system takes “тұрғын үй кешені” for a name marker.

### 💰 Cost per 1,000 ads

Measured with real AlemLLM calls on all 87 val and all 75 train ads; token counts come from the API's `usage` field: `python3 tools/llm_cost.py --split val|train` → [`docs/llm_cost_val.json`](docs/llm_cost_val.json), [`docs/llm_cost_train.json`](docs/llm_cost_train.json).

| Mode | Tokens per 1,000 ads | Price |
|---|---|---|
| Rules (`make predict`) | 0 | **0 ₸**, no network |
| Rules + AlemLLM (`make predict-llm`) | val: 521,540 input + 27,276 output; train (full posts): 567,720 + 28,840 | ≈0.55–0.60M tokens × tariff |

Alem Plus publishes no tariff, so the tenge price is given for several tariffs: 100 ₸ per 1M tokens → **55–60 ₸**, 500 ₸ → **274–298 ₸**, 1,000 ₸ → **549–597 ₸**, 5,000 ₸ → **2,744–2,983 ₸** per 1,000 ads. For your contract: `python3 tools/llm_cost.py --tariff-in <₸ per 1M> --tariff-out <₸ per 1M>`. About 90% of the input is the fixed instruction (1,278 characters against 93–304 characters of an ad), so provider-side prompt caching would cut the price noticeably.

### Control cases and tests

| What | Where |
|---|---|
| DEMO-01 of section 5.2 exactly as in the brief; the seven Appendix A cases; the registry version on the ad's date; section 9 paraphrases in ru and kk; ДДУ/ҮҚШ, negations and warnings give no flag | [`tests/test_brief_cases.py`](tests/test_brief_cases.py) |
| The risk ladder per Appendix A | [`tests/test_risk_appendix_a.py`](tests/test_risk_appendix_a.py) |
| Offer or mention, price, developer | [`tests/test_regression_flags.py`](tests/test_regression_flags.py), [`tests/test_price_and_evidence.py`](tests/test_price_and_evidence.py) |
| Output file: schema, one line per input, exact quotes, registry links and dates | `make validate` |

## 🗂 The registry and how to keep it current

[`data/registry.csv`](data/registry.csv): `complex_id`, `name_variants` (`|`-separated), `address_or_plot`, `developer`, `developer_bin`, `construction_status`, `basis_status`, `valid_from`, `valid_to`, `source_ref` (links and notes), `document_ref` (basis; the marker “КОНФЛИКТ ИСТОЧНИКОВ”). The data come from open sources: messages of the [Mangystau Construction Department](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru) of 02.09.2026: [No. 1284574](https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru) (7 complexes) and [No. 1284582](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru) (6 complexes), 13 in total, the [KZhK portal](https://homeportal.kz/), the Aktau akimat, catalogues. Findings: Akbosaga and TaRas, where the akimat and catalogues disagree (recorded as a conflict); Park Side (developer TOO “Keys Group” per [inaktau.kz](https://www.inaktau.kz/news/4162005/dva-zilyh-obekta-v-aktau-popali-v-pole-zrenia-stroitelnogo-kontrola), no permit per the [akimat's message](https://www.inaktau.kz/news/4166259/v-aktau-vyavili-reklamu-privlecenia-deneg-dolsikov-bez-razresenia)); Terra Nova (registry: ABK Stroy, Homsters: Aruana Qurylys, marked “to verify”).

**What a buyer sees when the complex is not in the registry.** The result “insufficient data” or “not found”, an amber callout “The complex is not in our registry. This does not mean it is safe”, a “What to ask the seller” checklist with links to the KZhK portal and the BIN search. The name (without the ad text and phones; digit runs are stripped) goes to the **specialist queue** (“Residents searched for, not in the registry”, with a counter), which is the main source of new records.

**Proposed procedure for the customer** (in the hackathon the author maintains the registry; this is the hand-over to the department):

| What | Proposal |
|---|---|
| Who | a responsible specialist of the construction department; the service never edits the registry itself |
| How often | at least weekly and after every official message of the department, the akimat or an update of the KZhK portal |
| How | work through the residents' queue and the conflicts; verify the object at the primary source; add a row (`source_ref`, `valid_from`); when a status changes **close the previous record with `valid_to` and add a new one**, never overwrite, so past ads are judged by the record valid on their date; run `python3 -m pytest -q`; rebuild the static version if needed |
| Control | the site shows the registry date; if it is older than 30 days a warning appears; source conflicts are visible to the specialist |

Scanning extends the feed, not the registry: a deliberate split, so that automation never declares a complex safe.

**Market prices** ([`data/market_prices.csv`](data/market_prices.csv)). Method: the official average price per m² of new housing for Aktau city (Bureau of National Statistics, form 1-ЦРЖ, via qazatlas.kz), monthly from 2025-10 to 2026-10, 13 rows. The source does not publish the number of observations (`n/a`), `district_id` = `AKTAU-CITY`. **By microdistrict**, 10 rows were added (`AKTAU-MKR-7A`, `-14`, `-15`, `-16`, `-18`, `-20`, `-29A`, `-32V`, `-40`, `-41`): the median of developers' starting prices per m² over the complexes of the microdistrict, from the open new-build catalogues kapster.kz and korter.kz (their robots.txt allows these pages), read on 04.12.2026; the 67 prices for 58 complexes are in [`data/sources/newbuild_prices_aktau.csv`](data/sources/newbuild_prices_aktau.csv) with address and link, a microdistrict gets a row when it has at least 3 priced complexes, `observations` = number of complexes. Rebuild: `python3 tools/build_district_prices.py`. These are "from" prices, so the median sits below the real one and the 0.75 threshold is stricter: fewer false `price_anomaly`, a miss is possible. `price_anomaly` uses the median of the monthly values over the 12 full months before the listing month (brief 4.1): for the listing's `district_id`, or, when it has none, for the microdistrict in the registry address of the complex (e.g. "мкрн 29а" → `AKTAU-MKR-29A`); when that microdistrict has no rows in the window, the city is used. Under this rule the December 2026 snapshot applies to listings from January 2027; a monthly rebuild grows the series.

---

**A real version change (01.12.2026).** The registry was extended through its own CSV import with data of the shared construction registry of JSC KZhK (via the salemdom.kz catalogue, synced 30.11.2026): local authority permit numbers for Dostyk, Aktau Riviera and Adal Town (KZ47VWE00002012, KZ03VWE00001931, KZ77VWE00002151), the KZhK guarantee ДПГ-21-12-030/065 for Samal Park, developers' BINs and KZhK object IDs. The previous records were closed on 2026-11-30: an ad of 29.11 is still checked against the old version, one of 01.12 against the new one (test `test_an_ad_is_judged_by_the_registry_version_valid_on_its_date`).

## 🔒 Security and threat model

| Threat | Measure |
|---|---|
| 🔑 Guessing the specialist code | 6 attempts per minute, `hmac.compare_digest`, in-memory token; the demo code `123` is replaced with `SPECIALIST_PIN` |
| 🗝 Key leakage | `.env` and `.solana/` stay out of git; the server logs no request bodies; live keys are kept in the host's secrets, never in the repository |
| 👤 People's data | phones and names in texts are replaced; only a short name without digit runs enters the registry queue |
| 🛡 XSS | all output is escaped; ad text is inserted only through `esc()`/`annotate()` |
| 🤖 Robot misuse | `robots.txt`, 1 request/s, an honest `User-Agent`, closed platforms are not read |
| 🧠 Model hallucination | quotes are checked as substrings, corpus answers are supported by passages; code computes the risk |
| ⚖️ False accusation | wording “a reason to check”; the act is marked as a reference needing a lawyer's review |
| 🔐 Someone else in the cabinet | the code is asked at every visit; a signed token lives 30 idle minutes and is renewed while working; a “Log out” button |

---

## 🛡 Personal data

The service follows the [Law of the Republic of Kazakhstan of 21.05.2013 No. 94-V "On personal data and their protection"](https://adilet.zan.kz/rus/docs/Z1300000094) and one principle: do not collect what the check does not need. Kazakhstan's Minister of Justice called uploading clients' confidential data to AI chatbots unacceptable ([zakon.kz, 2026](https://t.me/zakonkz/88623)); here personal data reaches neither a model nor the store.

| What the law requires | How Adal Baspana does it |
|---|---|
| Art. 12(2): personal data are stored only in databases in Kazakhstan | we **store no** personal data: the state store (Hugging Face) and hosting are abroad, so only depersonalised texts go there |
| Art. 1(7): depersonalisation | [`adal/privacy.py`](adal/privacy.py): phones, e-mails, IINs and card numbers become `<phone>`, `<email>`, `<iin>`, `<card>` **before** storage and **before** any model call (KazLLM, AlemLLM, Embedder, Reranker). Company BINs stay: the buyer must check the developer. IIN and BIN are told apart by the number's structure (a BIN has 4–6 in the 5th place) |
| Art. 12: retention limited by purpose | ads uploaded by the specialist are deleted after 30 days; residents' texts, questions, screenshots and voice are not stored at all |
| Consent and minimisation | residents have no accounts, cookies or analytics; the form and the bot (`/privacy`) say plainly: do not send documents, IINs or card data |
| Transfer to third parties | a screenshot or a voice note goes to Alem Plus (a Kazakhstan platform) only for recognition and is not stored; the Telegram bot keeps no messages |
| Audit log | action codes and counters only, no texts, phones or IP addresses ([`adal/audit.py`](adal/audit.py)) |
| Residents' reports and the specialist subscription | a report is anonymous: only the depersonalised ad text reaches the cabinet, no name, chat or phone; the draft behind the 🚩 button is kept for a day. Repeats are recognised by a fingerprint of the depersonalised ad text, not by the person: no IP or other sender data is collected, one ad is one report a day. The specialist subscription keeps only the work chat number connected with the code; `/stop` deletes it |
| Data in the repository | depersonalised: `<phone>`, `<name>`, `<url>` instead of phones, names and private accounts; checked by a search over every file |

Outside our control, honestly: Netlify and Vercel write IP addresses to their own technical logs. For use in a state body the service moves to hosting in Kazakhstan (for example QazCloud) with one `Dockerfile.web`. Tests: [`tests/test_privacy.py`](tests/test_privacy.py).

## 🧪 Use of Alem Plus

Five Alem Plus services are used (OpenAI-compatible API `llm.alem.ai`):

| Model | Where it works | What code checks |
|---|---|---|
| **AlemLLM** | second reader of an ad in the hybrid (`--llm`); the site assistant: answers in its own words, understands typos and mixed Russian and Kazakh, remembers the last turns | an answer is accepted only if its `[n]` references point to retrieved sources and every number occurs in the sources or the question; invented web addresses are cut out; off-topic gets a polite refusal; another city gets “the service covers Aktau” plus the general rules of the law |
| **Embedder** (`text-1024`) | meaning-based search over the corpus (law, buyer's guide, official notices, complex cards) | corpus vectors are precomputed ([`tools/build_embeddings.py`](tools/build_embeddings.py)), one call per question; without a key BM25 is used |
| **AlemLLM** or **KazLLM** (if only `KAZLLM_API_KEY` is set) | parsing an official notice into registry drafts, intent classifier | an ad flag: the quote is an exact substring and not a negation; a complex name from a notice is accepted only if it occurs verbatim in the notice |
| **Deepseek OCR** · **Speech-to-text Kazakh** | ad screenshot → text → the same check; voice question (🎙 button) → text → assistant | the model only turns an image or voice into text; quotes and risk are then computed by code, as for typed text |

The model never sets a risk level: the rules do. Everything works without keys: the assistant shows the retrieved passages, `make predict` and `bin/adal check` never use the network. KazLLM is based on Llama 3.1 (Llama 3.1 Community License); AlemLLM and Alem Plus terms follow the agreement with alem.ai. Alem Plus publishes no data retention terms (checked on 04.12.2026 at doc.alem.ai and plus.alem.ai), so we do not rely on them: `make predict` runs without a model by default, the hybrid is switched on explicitly (`make predict-llm`), and before sending the code replaces phones, e-mails, card numbers and IINs. The AlemLLM model is open ([huggingface.co/astanahub/alemllm](https://huggingface.co/astanahub/alemllm), Apache-2.0, about 494 GB of weights, access on request): on adoption the department can run it on its own servers or in Alem.Cloud and set the address in `ALEM_URL`, with no code change. Then texts never leave the government network and the external provider's terms no longer matter.

**Cost and data.** Alem Plus publishes no tariff: volume is measured in tokens, and the tenge price is computed for several tariffs ([details](#-cost-per-1000-ads)).

| Service | What goes to Alem Plus | Volume | What we store | Without a key or on failure |
|---|---|---|---|---|
| Ad check (`make predict`, site) | nothing | 0 ₸ per 1,000 ads | nothing | always works |
| AlemLLM in the hybrid (`make predict-llm`) | depersonalised ad text | 0.55–0.60M tokens per 1,000 ads (measured), 55–60 ₸ at 100 ₸ per 1M | nothing | rules only |
| AlemLLM + Embedder | question, 6 retrieved passages, recent turns | 1 chat call and 1 embedding call per question, ≈2–3k tokens | nothing | the retrieved official passages are shown |
| Deepseek OCR | image, downscaled in the browser | 1 call per screenshot | neither the image nor the text | the 📷 button is hidden; on error a clear message |
| Speech-to-text Kazakh | recording up to 45 s, 16 kHz | 1 call per question | neither the audio nor the text | the 🎙 button is hidden; on error a clear message |

Keys live only in the server environment (`.env` locally, encrypted Vercel variables) and never reach the browser. Recognised text is not proof: if OCR misreads a word (for example a decorative «Рассрочка»), the result still has to be checked on the KZhK portal.

---

## 🚀 Run and deploy

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web            # http://127.0.0.1:8000, specialist code 123 (your own: SPECIALIST_PIN)
bin/adal check --listings data/listings_val.jsonl --registry data/registry_eval.csv --prices data/market_prices_eval.csv --out predictions_val.jsonl   # the brief's command (5.2)
python3 -m pytest -q           # 310 passed
make eval                      # brief-formula metrics on val: baseline vs rules
make eval-llm                  # the same with the rules + AlemLLM hybrid (key in .env)
python3 tools/llm_cost.py      # LLM cost per 1,000 ads, measured with real calls
make dataset                   # rebuild data/listings_*.jsonl from data/sources/
python3 tools/check_links.py   # README link check
make predict                   # the same in a clean Docker with no network; own files: make predict INPUT=x.jsonl OUTPUT=y.jsonl REGISTRY=r.csv PRICES=p.csv
make predict-llm               # rules + AlemLLM hybrid in the same container, key from .env
python3 tools/deploy_vercel.py # live version: Vercel + Netlify proxy (keys from .env)
```

### 🐳 Docker

| Image | Command | What it does |
|---|---|---|
| [`Dockerfile`](Dockerfile): the brief's check | `make predict` (own files: `make predict INPUT=x.jsonl OUTPUT=y.jsonl REGISTRY=r.csv PRICES=p.csv`); `make predict-llm` for the hybrid | builds a `python:3.12-slim` image and runs `adal check` in a clean container **with no network and no keys**; 600 ads in 1 s |
| [`Dockerfile.web`](Dockerfile.web): the whole service | `docker build -f Dockerfile.web -t adal-web . && docker run -p 7860:7860 adal-web` | the resident page, the specialist dashboard and the API at http://localhost:7860 (code `123`); keys via `--env-file .env` |

Both images were checked with a build from scratch: `make predict` produces the same file as a local run, byte for byte; `GET /api/health` → `{"ok": true}`.

**Live version:** <https://adal-baspana-zerolatency.netlify.app> (Netlify → Vercel, see the diagram above). The radar works here too: “Scan” runs a short collection inside one request (it stops before Vercel's time limit and keeps the rest of the feed), and once a day the collection starts by itself (Vercel Cron, `/api/cron/scan` with a secret). A full collection without a time limit runs in `Dockerfile.web` and locally. A specialist uploads ads as Excel (.xlsx), CSV, JSON or JSONL. The JavaScript port of the check core ([`web/static_api.js`](web/static_api.js)) is compared with Python by `node tools/parity_static.js`: 170 text checks and 170 art. 23 checks, 0 mismatches; of 33 chat answers 29 match word for word and 4 differ in wording (the static mode is a fallback, the live version runs Python).

**Full version on your own server** (with scanning): [`Dockerfile.web`](Dockerfile.web) for any Docker host. Secrets are set in the host settings, not in the repository.

```
adal/        core: match · extract · risk · pipeline · ad_law · qa · assistant · guide · knowledge · chat · registry_edit · act · solana · monitor · reports · xlsx · web · audit · hfsync · state
web/         index.html (residents) · specialist.html (cabinet) · assets/ · static_api.js (JS port of the core)
api/         index.py (Vercel entry point)
data/        registry.csv · market_prices.csv · listings_{train,val}.jsonl · labels_{train,val}.jsonl · predictions_val.jsonl · *_eval.csv · sources/ · feed.json
schemas/     listing.schema.json · prediction.schema.json
tests/       310 tests: DEMO-01 and brief Appendix A, paraphrases, matching, schemes, chat and assistant, registry history, sessions, act, QA, art. 23, Ed25519 (RFC 8032)
tools/       build_dataset.py · llm_cost.py · check_links.py · deploy_vercel.py · build_embeddings.py · build_static.py
```

## ⚠️ Limitations

| | Limitation | How we handle it |
|---|---|---|
| 📉 | Of the 162 labelled ads 55 are real; real Aktau posts have no example of `preliminary_contract`, `share_scheme`, `developer_mismatch` or green | these classes are covered by synthetic ads and the DEMO-* teaching records; metrics for real and synthetic ads are reported separately; next step: a second human labeller |
| 🖼 | Photos exist for 10 of 18 complexes | the rest have no image in open sources: a drawn illustration stands in, not someone else's photo |
| 🔍 | The art. 23 x-ray reads the post text by default | text on an image is read by Deepseek OCR (“📷 Ad screenshot” button); the result is a reason to request documents, not proof of a violation |
| 💰 | `price_anomaly` per the brief: the card's full price (`price_kzt` / `area_m2`, when `price_kind = full`) or the m² price stated in the text against the median of the 12 full months before the listing month, for the `district_id` in `--prices` | our open data has city-level medians only, so without a district the city median is used |
| 🏢 | `developer_mismatch` fires only when the ad names the developer explicitly | a mention without the word “developer” gives no flag: fewer false alarms |
| 🔐 | Instagram behind a login is not read by robots | without a Graph API token a specialist adds new posts with the “Add post” button (link and text) |
| 📡 | On the live version one radar run covers only part of the sources: Vercel limits a request to 30 seconds | the rest comes from the previous feed and the run repeats daily; a full run is in `Dockerfile.web` |
| 🇰🇿 | The Kazakh template answers should be proofread by a native speaker | — |

## ✅ Done beyond the brief

| | What | Why |
|---|---|---|
| 💬 | **Telegram bot [@abaspanabot](https://t.me/abaspanabot)**: an ad's text or screenshot → traffic light, quotes, questions for the seller; RU/KK, language buttons, `/privacy` | ads are forwarded and discussed in messengers: the check happens where people see them |
| 📷 | **Screenshot recognition**: Deepseek OCR (Alem Plus), the text goes through the same pipeline | the permit number and date are often only in the post's picture |
| 🎙 | **Voice questions** to the assistant: Speech-to-text Kazakh (Alem Plus); in-browser recording works in Safari, Chrome, Firefox and Edge | not everyone likes typing, especially in Kazakh |
| 🛡 | **Personal data protection** under Law No. 94-V: depersonalisation before storage and before AI, 30-day retention | see “Personal data” |
| 📥 | **Registry and ads import from Excel/CSV**, checked before writing; merge with history or replace with undo | the department works in Excel |
| 📡 | **Scheduled radar**: Vercel Cron once a day | the specialist learns about new records the same day |
| 🗂 | **“Residents asked, the registry lacks” queue** | residents themselves suggest which complexes to add |
| 🚩 | **A resident's report to the department**: a “Report to the department” button under a red or yellow verdict in the bot and on the site; anonymous (no name, chat or phone), the report appears in the cabinet feed with high priority | a resident → state body channel without calls or paperwork |
| 🔔 | **Telegram notices for the specialist**: the specialist connects a work chat with `/specialist <code>` and gets every new resident report; `/stop` unsubscribes | no need to open the cabinet to learn about something new |
| 🛰 | **Satellite check of the plot**: yearly autumn median pictures from Sentinel-2, the result "is work going on in the last year", scene ids and SHA-384 of the pictures in the signed act and the Solana timestamp | the specialist gets an open, checkable reason for a site visit, the resident sees the plot next to the ad |
| 🔍 | **Someone else's render**: the ad picture is compared with complex photos from an open catalogue, without external libraries | advertising with someone else's finished building shows at once, with a link to the source |
| 🗺 | **Map of promises**: every complex of the city on our own satellite picture, coloured from the registry, ads, reports and the satellite | the specialist sees at a glance where in the city sales go on without a permit, and jumps to the ads |
| 🔏 | **Post-quantum signature of the act**: ML-DSA-65 (NIST FIPS 204) over the whole act file (the system's demo key), SHA-384 hashes, checked with the "Check act" button in the cabinet and offline with `tools/verify_act.py` | the act stays evidence after quantum computers arrive |
| 🧪 | **Tests for human mistakes** ([`tests/test_misuse.py`](tests/test_misuse.py)): empty and broken requests, typos, caps, translit, long texts, Excel CSV in cp1251, a title row above the table, dates 30/11/2026 and 2026.11.30, junk files, code guessing, voice notes and stickers in the bot — the real server in a separate process | the service does not break the way people really use it |

## 🗺 Plan

| | Step | Why | How |
|---|---|---|---|
| 👥 | A second human labeller for the 162 ads and more real posts | an honest measure of generalisation | a second annotator, inter-annotator agreement (Cohen's kappa) |
| 🇰🇿 | Hosting in Kazakhstan | data storage under art. 12 of Law No. 94-V in production | `Dockerfile.web` on QazCloud or another cloud in Kazakhstan |
| ⛓ | Solana mainnet and the Instagram Graph API | a permanent timestamp; Instagram posts without manual adding | the department's key (under a cent per act); a Meta token |

## 🤖 AI and third-party components

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Opus 5.5 and Sonnet 5.5) | AI development assistant: code, tests, finding and checking sources. Decisions and result review stay with the author |
| **AlemLLM** (Alem Plus) | second reader of an ad in the hybrid; the site assistant: answers from retrieved sources under code checks |
| **Deepseek OCR** (Alem Plus) | text from an ad screenshot for the check |
| **Speech-to-text Kazakh** (Alem Plus) | voice questions to the assistant |
| **Embedder** (Alem Plus, `text-1024`) | meaning-based search in the assistant corpus |
| **KazLLM** (Alem Plus, `llm.alem.ai`, Llama 3.1) | fallback model when there is no AlemLLM key |
| Solana RPC and the Memo program | a public timestamp |
| Netlify (site, proxy), Vercel (serverless function), Hugging Face (private state dataset) | hosting, free plans |
| Telegram Bot API | the residents' bot: receives a text or screenshot and replies; messages are not stored |
| ECC plugin for Claude Code; Firecrawl (MCP) | development and data-collection tools, not part of the repository |
| **ElevenLabs**, voice Marusya G | video demo voice-over |
| Inter and Source Serif 4 fonts (Google Fonts, OFL) | site typography |
| **Copernicus Sentinel-2 L2A** (ESA), Earth Search STAC (Element 84), open archive on AWS | plot imagery; contains modified Copernicus Sentinel data 2023–2026 |
| korter.kz catalogue (complex photos) | "someone else's render" reference: only fingerprints and links are stored |
| korter.kz catalogue, OpenStreetMap (© OpenStreetMap contributors, ODbL) | plot coordinates of 8 complexes |
| korter.kz catalogue (complex pins), Copernicus Sentinel-2 | "Map of promises": coordinates of 37 complexes outside the registry and the city picture |
| **dilithium-py** 1.5.1 (Giacomo Pope, MIT), copied into `adal/_vendor/` | post-quantum ML-DSA-65 (FIPS 204) signature of the act, checked against NIST ACVP vectors |
| Python (stdlib), pytest | runtime and tests |

## 👥 Team

| | |
|---|---|
| **Team** | ZeroLatency |
| **Captain and only participant** | Sophia Akhmetova |
| **Format** | solo participant |
| **City** | Aktau |
| **Case** | 1 “Checking a residential complex before purchase” |

## ©

© 2026 Sophia Akhmetova (s0nakh), DataRigLab. All rights reserved: the code is open for viewing; copying or use only with the author's written permission. Terms in [LICENSE](LICENSE).
