<div align="center">

![Adal Baspana](docs/banner.en.svg)

# Adal Baspana · a dossier on every Aktau residential complex

_An ad checked against the permit registry and against the law: a risk traffic light, verbatim quotes, a link to every source_

</div>

> **AI Hackathon 2026 · Aktau · Case 1 “Checking a residential complex before purchase”** (solo, team **ZeroLatency**). Customer: the State Institution “Department of Construction, Architecture and Urban Planning of Mangystau Region”. The customer has no data, so the registry, texts and sources were collected from open sources; no synthetic data.

<div align="center">

![HACKATHON](https://img.shields.io/badge/HACKATHON-AI%202026%20%C2%B7%20AKTAU-2430ff?style=for-the-badge)![CASE](https://img.shields.io/badge/CASE-ADAL%20BASPANA-15171c?style=for-the-badge)![PYTHON](https://img.shields.io/badge/PYTHON-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)![RUNTIME](https://img.shields.io/badge/RUNTIME-STDLIB%20ONLY-5a5f68?style=for-the-badge)![DOCKER](https://img.shields.io/badge/DOCKER-MAKE%20PREDICT-2496ED?style=for-the-badge&logo=docker&logoColor=white)![LLM](https://img.shields.io/badge/LLM-KAZLLM%20OPTIONAL-e5655d?style=for-the-badge)
![TESTS](https://img.shields.io/badge/TESTS-229%20PASSED-17805a?style=for-the-badge)![REGISTRY](https://img.shields.io/badge/REGISTRY-18%20%D0%96%D0%9A-2430ff?style=for-the-badge)![ART.23](https://img.shields.io/badge/LAW-ART.%2023%20X--RAY-cf3a2c?style=for-the-badge)![UI](https://img.shields.io/badge/UI-RU%20%C2%B7%20KK-c8a45d?style=for-the-badge)![EXPORT](https://img.shields.io/badge/EXPORT-XLSX%20%C2%B7%20JSON-1d6f42?style=for-the-badge)![ROBOTS.TXT](https://img.shields.io/badge/ROBOTS.TXT-RESPECTED-17805a?style=for-the-badge)![SYNTHETIC DATA](https://img.shields.io/badge/SYNTHETIC%20DATA-NONE-17805a?style=for-the-badge)![BUILT WITH](https://img.shields.io/badge/BUILT%20WITH-CLAUDE%20CODE-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
[![LIVE DEMO](https://img.shields.io/badge/LIVE%20DEMO-NETLIFY-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)](https://adal-baspana-zerolatency.netlify.app)[![VIDEO DEMO](https://img.shields.io/badge/VIDEO%20DEMO-YOUTUBE%20%C2%B7%202%3A01-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/watch?v=1duRExa5rX4)[![SLIDES](https://img.shields.io/badge/SLIDES-GOOGLE%20DRIVE-2430ff?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1XAwtQAcDO2sYWl-7SE0uIHk12Kz17Cou/view?usp=sharing)![VOICE](https://img.shields.io/badge/VOICE-ELEVENLABS%20MARUSYA%20G-15171c?style=for-the-badge&logo=elevenlabs&logoColor=white)
[![TELEGRAM BOT](https://img.shields.io/badge/TELEGRAM%20BOT-%40abaspanabot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/abaspanabot)[![OCR](https://img.shields.io/badge/OCR-SCREENSHOTS-ff9a2e?style=for-the-badge)](#-done-beyond-the-brief)[![VOICE](https://img.shields.io/badge/VOICE-KK%20%C2%B7%20RU-ff9a2e?style=for-the-badge)](#-done-beyond-the-brief)[![PRIVACY](https://img.shields.io/badge/PRIVACY-LAW%2094--V-17805a?style=for-the-badge)](#-personal-data)

[**💡 Idea**](#-idea) · [**🖥 Site**](#-site) · [**⚖️ Article 23 x-ray**](#️-article-23-ad-x-ray) · [**🏗 Architecture**](#-architecture) · [**📊 Metrics**](#-metrics-on-validation) · [**🗂 Data**](#-data-and-sources) · [**🚀 Run**](#-run) · [**📝 SUBMISSION**](SUBMISSION.md) · [**🛡 Personal data**](#-personal-data)

[🇷🇺 Русский](README.md) · [🇰🇿 Қазақша](README.kk.md) · **🇬🇧 English**

</div>

## 🏁 Hackathon result: 55 points, not a finalist

The jury's average score was **55 of 100**; the case finalists scored 91–96. The deadline was extended to 01.12.2026 23:59 and all work was submitted on time. Measured against the brief, the gaps were: 28 labelled texts instead of the recommended 150, train and validation being the same set (rules written on it), 6 of 9 flags and no "green" examples in the data, no synthetic examples for rare cases, `make predict` running on rules only (no rules + LLM hybrid; paraphrases such as «закрепим за вами квартиру» are missed), and LLM cost given in tokens only. The extra features (bot, OCR, voice, Solana) earn no points on the score sheet. Full analysis in Russian: [README.md](README.md#-итог-хакатона-55-баллов-не-финалист).


---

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
| 🎯 Complex matching, system vs keyword baseline | **0.964** vs 0.036 |
| 🚦 FPR(red), system vs keyword baseline | **0.000** vs 0.136 |
| 📢 Developer posts with a permit number and date in the text (art. 23) | **0 of 42** |
| 🧪 Code / tests / dependencies | 4,900 lines of code (`adal/`) / **229** tests / **0** (standard library only) |

### 🎯 Case criteria → where to verify

| Criterion | Points | What was done and where to check |
|---|---|---|
| Task solved | 25 | All 9 flags and 5 risk levels by the brief's ladder: [`adal/risk.py`](adal/risk.py), Appendix A in [`tests/test_risk_appendix_a.py`](tests/test_risk_appendix_a.py); registry with validity dates; output by [`schemas/prediction.schema.json`](schemas/prediction.schema.json), checked by `make validate`; [data and labelling](#-data-and-labelling) documented; [buyer page](https://adal-baspana-zerolatency.netlify.app) in RU/KK and [specialist cabinet](https://adal-baspana-zerolatency.netlify.app/specialist) with a table, Excel and JSON |
| Technical implementation | 25 | `make predict` in a clean Docker with no network (600 ads in under a second), 229 tests, [architecture](#-architecture), [API](#-api), [security](#-security-and-threat-model); live server on Vercel with a state store |
| Use of AI | 20 | [Alem Plus](#-use-of-alem-plus): AlemLLM (assistant), Embedder (meaning-based search), KazLLM (second reader, parsing official notices); code checks every answer (quotes, links, numbers); rules set the risk; [measured weak spots of the model](#-metrics-on-validation) |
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
    QA[qa.py<br/>BM25 + KazLLM] --> API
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
    participant L as KazLLM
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

Regular-expression rules (ru/kk) yield the flags `early_booking`, `direct_installment`, `preliminary_contract`, `share_scheme`; the quote is the whole text line around the trigger. Optionally KazLLM (`--llm`) proposes flags with quotes, and every proposal passes **two checks**: (1) the quote is verbatim in the text, (2) the quote contains words of that very flag. Only what passes enters `evidence`.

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

Configuration (environment or `.env`): `KAZLLM_API_KEY`, `ALEM_CHAT_API_KEY` and `ALEM_CHAT_MODEL` (AlemLLM for the assistant), `ALEM_EMBED_API_KEY` (Embedder), `ALEM_OCR_API_KEY` (Deepseek OCR), `ALEM_STT_API_KEY` (Speech-to-text), `TELEGRAM_BOT_TOKEN` (bot), `CRON_SECRET` (scheduled radar), `SPECIALIST_PIN`, `SESSION_SECRET`, `HF_TOKEN` and `HF_DATASET` (state store), `ADAL_STATE_DIR`, `SOLANA_KEY_FILE` / `SOLANA_SEED_HEX`. A placeholder key `...` is ignored; template: [`.env.example`](.env.example).

---

## 🧾 Evidence act and a Solana timestamp

Posts get deleted once they draw attention. For every feed record the service keeps the link, the capture time, the quotes, the art. 23 result, the registry status and a **SHA-256 of the normalised text** (whitespace collapsed). [`adal/act.py`](adal/act.py) turns them into a printable “Evidence act” with the law references and a fingerprint of the whole act (SHA-256 over the sorted record hashes). A hash proves integrity but not time: the operator could have recomputed it.

So the act's fingerprint can be **written to the Solana blockchain** ([`adal/solana.py`](adal/solana.py)): a Memo-program transaction with the text `adal:v1:<sha256>` (only the hash goes on chain, never the text). The block time is not controlled by the operator and anyone can check the record in [Solana Explorer](https://explorer.solana.com/). Dependency-free: Ed25519 in pure Python, checked against the RFC 8032 test vector; base58 and the transaction format are our own, 3 tests. The signing key stays local (`.solana/`, outside git). Devnet is free (test SOL from [faucet.solana.com](https://faucet.solana.com)); on mainnet a signature costs 5,000 lamports, a fraction of a cent. Limits: devnet ledgers may be reset, so real use needs mainnet; the static Netlify version has no key and the button answers 501. The document is a reference and needs review by a specialist and a lawyer.

**Live example:** an act over the 12 high-priority records, fingerprint `5d038a85069147d0d0c125e1b5573c793007ca45c55492c3123c7dae0468215d`, written to devnet: [transaction](https://explorer.solana.com/tx/5pLtUKzLdHr2aPXALZonBA1hM5GRfLobPBr5jt9rmq17dRWmRVZYTtsUouhP3KD8VBwBECqD2Z7TKLYamfvwQXYt?cluster=devnet). The record was confirmed by reading it back from the chain (`solana.verify`).

### Audit log

Every specialist action (login, failed login, scan, upload and adding a post, exports, briefing, act, Solana write) and residents' queries about unknown complexes are written by [`adal/audit.py`](adal/audit.py): an entry holds only the action code and counters (no texts or phones) and carries the hash of the previous one, so deleting or editing any line breaks the chain and the interface shows “Chain intact”. The log is shown to the specialist at the bottom of the page in Russian and Kazakh.


---

## 🏷 Data and labelling

| | How it was done |
|---|---|
| 📥 **Ads** | 28 real public Instagram posts selling flats in Aktau complexes ([`data/listings_val.jsonl`](data/listings_val.jsonl), `source: real`): 18 Kazakh, 7 mixed, 3 Russian. Second set: 55 posts collected by the radar after the rules were written ([`data/heldout_feed.jsonl`](data/heldout_feed.jsonl)). Collected by hand and by the radar, open pages only, no logins |
| 🧪 **Synthetic data** | **0%** in the metrics. Synthetic texts exist only in the regression tests ([`tests/`](tests/)) and are not counted |
| 🕶 **Anonymisation** | before publishing, phone numbers were replaced with `<phone>` and personal accounts with `<handle>`; complex and developer names are kept (brief 6.2) |
| ✍️ **Who labelled** | the first set — the author, by section 4 of the brief: complex, flags, risk and a quote as evidence for every flag ([`data/labels_proposed.jsonl`](data/labels_proposed.jsonl)); the second set — the AI assistant (Claude Code) from the text, without seeing the system's answers |
| ❔ **Disputed cases** | 15 of 28 are marked `needs_review` with a note. Rule: when sources disagree or the text is not enough, the label is “undetermined”, not a confident verdict |

Examples that raised doubts:
- **AKT-R-004/005/006** — the Department's notice of 02.09.2026 says the house is unfinished, the video shows it lived in: recorded as a source conflict.
- **AKT-R-011/012** — the akimat says “unfinished”, the Korter catalogue says “4 houses delivered”: the complex status is undetermined.
- **AKT-R-014/015** — a reseller selling below the developer's price (possibly an assignment of rights), not a sale by the developer.
- **AKT-R-022** — “first payment 15%” may mean a mortgage, not the developer's instalment plan: no flag without an explicit offer.
- **AKT-R-001/023** — the scheme is named only by a hashtag or in general words (“convenient payment terms”): no flag.

## 📊 Metrics on validation

**Sample:** 28 real texts (25 Kazakh or mixed), labels set by the author and checked against the registry. **Honest warning:** the rules were written on these same texts, so this is a training-set estimate; there is no independent validation by humans; a second set of 55 posts is described below. Formulas of the brief: `python3 -m adal.evaluate` ([`docs/metrics.json`](docs/metrics.json)).

| Metric | System | Keyword baseline | kk and mixed |
|---|---|---|---|
| Matching accuracy (`match_status` + `complex_id`) | **0.964** | 0.036 | 0.960 |
| recall(red) | 1.000 | 1.000 | 1.000 |
| FPR(red), lower is better | **0.000** | 0.136 | 0.000 |
| macro-F1 over flags (6 of 9 defined) | **0.944** | 0.333 | 0.944 |
| Weighted risk F1: brief formula / defined classes | **0.833 / 1.000** | 0.267 | 0.833 / 1.000 |

| | Worth knowing |
|---|---|
| ⚖️ **Baseline** | keywords only, no registry and no dates. The registry and dates remove false reds (0.136 → 0.000). |
| ❔ **Undefined** | `preliminary_contract`, `share_scheme`, `developer_mismatch` and `green` have no example in the real data; they are covered by synthetic regression tests (below). `price_anomaly` labels were added by the brief's formula from the price per m² recorded by the annotator (`tools/apply_price_labels.py`). |
| ❌ **Where the system errs** | `AKT-R-002` names “Aktau Terrassa Townhouse town” without the words “ЖК” or “Residence”; it returns `insufficient_data` instead of `not_found`. Names outside the registry are found by markers. |
| ⚡ **Speed and cost** | the main mode has no model: 28 texts in 0.13 s including interpreter start, 0 ₸ per 1,000 ads, no network. With KazLLM (`--llm`): about 0.35M input and 0.15M output tokens per 1,000 ads (estimate: a 624-character prompt + a 304-character average text, ≈2.7 characters per token, an answer of up to 150 tokens); the hackathon key has no stated tariff, so this is not converted to tenge. |

### Second set: 55 radar posts ([`data/heldout_feed.jsonl`](data/heldout_feed.jsonl))

Public Instagram posts collected by the radar after the rules were written. Labels were set by reading each text without seeing the system output ([`tools/make_heldout.py`](tools/make_heldout.py): which complex is named and which schemes the text offers; status, flags and risk are derived with the brief's ladder). `python3 tools/heldout_eval.py` → [`docs/metrics_heldout.json`](docs/metrics_heldout.json).

| Metric | System | Baseline |
|---|---|---|
| Matching accuracy | **0.982** | 0.055 |
| recall(red) / FPR(red) | 1.000 / **0.000** | 1.000 / 0.048 |
| macro-F1 over flags (6 defined) | **0.944** | 0.333 |
| Weighted risk F1 (brief formula) | **0.833** (1.000 over defined classes) | 0.310 |

The only error: a post with no complex name but with the words “тұрғын үй кешені” is treated by the system as “complex not found” while the label says “complex not named”. **Honest caveat:** the annotator is Claude Code, the same assistant that wrote the rules, and the source is the same; the set shows there is no overfitting to the 28 texts but does not replace independent labelling by humans.

> 🤖 **The model as a reader:** on the 28 texts KazLLM alone marked 24 payment schemes, 3 of them correct (precision 0.125); after the two code checks 2 remained, both correct (precision 1.00), but only 2 of 9 were found (recall 0.22) ([experiment](docs/llm_experiment.json)); so the model does not replace the rules.

---

### Control cases and regression tests

Synthetic texts written for the rules ([`tests/test_regression_flags.py`](tests/test_regression_flags.py)); not part of any metric. They cover all 9 flags and all 5 risk levels, plus "offer or mention" cases: a trigger word inside a negation or a warning gives no flag.

| Text | Result |
|---|---|
| “ЖК Terra Nova. Внесите бронь 500 000 тг” | 🔴 `early_booking`, **red** |
| “ЖК Terra Nova. Бронь бесплатная, деньги не принимаем” | ✅ no flag, yellow (no permit) |
| “В статье говорится, что бронь опасна” | ✅ no flag |
| “Только ипотека через банк, рассрочки нет” | ✅ no `direct_installment` |
| “Цена всего 150 000 тг за м²” | 🚩 `price_anomaly` (below 75% of the city average), calculation evidence |
| “Застройщик: ТОО «Алем Строй»” for a complex with another developer | 🚩 `developer_mismatch` |
| complex not in the registry | ⚪ `unknown_object`, “insufficient data” |

The seven Appendix A cases of the brief: [`tests/test_risk_appendix_a.py`](tests/test_risk_appendix_a.py). Output file check: `make validate` (schema, one line per input, exact quotes, registry links and dates).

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

**Market prices** ([`data/market_prices.csv`](data/market_prices.csv)). Method: the official average price per m² of new housing for Aktau city (Bureau of National Statistics, form 1-ЦРЖ, via qazatlas.kz), monthly from 2025-10 to 2026-10, 13 rows. The source does not publish the number of observations (`n/a`); there is no open district-level data, so `district_id` = `AKTAU-CITY`. `price_anomaly` uses the median of the monthly values over the 12 full months before the listing month (brief 4.1); when `--prices` has rows for the listing's `district_id`, those are used.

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
| Data in the repository | depersonalised: `<phone>`, `<handle>` instead of phones and private accounts; checked by a search over every file |

Outside our control, honestly: Netlify and Vercel write IP addresses to their own technical logs. For use in a state body the service moves to hosting in Kazakhstan (for example QazCloud) with one `Dockerfile.web`. Tests: [`tests/test_privacy.py`](tests/test_privacy.py).

## 🧪 Use of Alem Plus

Five Alem Plus services are used (OpenAI-compatible API `llm.alem.ai`):

| Model | Where it works | What code checks |
|---|---|---|
| **AlemLLM** | the site assistant: answers in its own words, understands typos and mixed Russian and Kazakh, remembers the last turns | an answer is accepted only if its `[n]` references point to retrieved sources and every number occurs in the sources or the question; invented web addresses are cut out; off-topic gets a polite refusal; another city gets “the service covers Aktau” plus the general rules of the law |
| **Embedder** (`text-1024`) | meaning-based search over the corpus (law, buyer's guide, official notices, complex cards) | corpus vectors are precomputed ([`tools/build_embeddings.py`](tools/build_embeddings.py)), one call per question; without a key BM25 is used |
| **KazLLM** | second reader of an ad (`--llm`), parsing an official notice into registry drafts, intent classifier | a quote is an exact substring and contains the scheme's words; a complex name from a notice is accepted only if it occurs verbatim in the text |
| **Deepseek OCR** · **Speech-to-text Kazakh** | ad screenshot → text → the same check; voice question (🎙 button) → text → assistant | the model only turns an image or voice into text; quotes and risk are then computed by code, as for typed text |

The model never sets a risk level: the rules do. Everything works without keys: the assistant shows the retrieved passages, `make predict` and `bin/adal check` never use the network. The models are based on open models (KazLLM on Llama 3.1): their licence terms need a separate check. We have not checked Alem Plus data retention terms, so ad texts from `make predict` are not sent to a model.

**Cost and data.** The hackathon key's tariff is not shown in the Alem Plus account, so cost is given in tokens and calls, not tenge.

| Service | What goes to Alem Plus | Volume | What we store | Without a key or on failure |
|---|---|---|---|---|
| Ad check (`make predict`, site) | nothing | 0 ₸ per 1,000 ads | nothing | always works |
| KazLLM (`--llm`) | ad text | ≈0.35M input and 0.15M output tokens per 1,000 ads | nothing | rules only |
| AlemLLM + Embedder | question, 6 retrieved passages, recent turns | 1 chat call and 1 embedding call per question, ≈2–3k tokens | nothing | the retrieved official passages are shown |
| Deepseek OCR | image, downscaled in the browser | 1 call per screenshot | neither the image nor the text | the 📷 button is hidden; on error a clear message |
| Speech-to-text Kazakh | recording up to 45 s, 16 kHz | 1 call per question | neither the audio nor the text | the 🎙 button is hidden; on error a clear message |

Keys live only in the server environment (`.env` locally, encrypted Vercel variables) and never reach the browser. Recognised text is not proof: if OCR misreads a word (for example a decorative «Рассрочка»), the result still has to be checked on the KZhK portal.

---

## 🚀 Run and deploy

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web            # http://127.0.0.1:8000, specialist code 123 (your own: SPECIALIST_PIN)
bin/adal check --listings data/listings_val.jsonl --registry data/registry.csv --prices data/market_prices.csv --out predictions_val.jsonl   # the brief's command (5.2)
python3 -m pytest -q           # 229 passed
python3 -m adal.evaluate       # brief-formula metrics
python3 tools/check_links.py   # README link check
make predict                   # the same in a clean Docker with no network; own files: make predict INPUT=x.jsonl OUTPUT=y.jsonl REGISTRY=r.csv
python3 tools/deploy_vercel.py # live version: Vercel + Netlify proxy (keys from .env)
```

### 🐳 Docker

| Image | Command | What it does |
|---|---|---|
| [`Dockerfile`](Dockerfile): the brief's check | `make predict` (own files: `make predict INPUT=x.jsonl OUTPUT=y.jsonl REGISTRY=r.csv`) | builds a `python:3.12-slim` image and runs `adal check` in a clean container **with no network and no keys**; 600 ads in under a second |
| [`Dockerfile.web`](Dockerfile.web): the whole service | `docker build -f Dockerfile.web -t adal-web . && docker run -p 7860:7860 adal-web` | the resident page, the specialist dashboard and the API at http://localhost:7860 (code `123`); keys via `-e KAZLLM_API_KEY=...` |

Both images were checked with a build from scratch: `make predict` produces the same file as a local run, byte for byte; `GET /api/health` → `{"ok": true}`.

**Live version:** <https://adal-baspana-zerolatency.netlify.app> (Netlify → Vercel, see the diagram above). The radar works here too: “Scan” runs a short collection inside one request (it stops before Vercel's time limit and keeps the rest of the feed), and once a day the collection starts by itself (Vercel Cron, `/api/cron/scan` with a secret). A full collection without a time limit runs in `Dockerfile.web` and locally. A specialist uploads ads as Excel (.xlsx), CSV, JSON or JSONL. The JavaScript port of the check core ([`web/static_api.js`](web/static_api.js)) is compared with Python by `node tools/parity_static.js`: 91 text checks and 91 art. 23 checks, 0 mismatches; of 33 chat answers 29 match word for word and 4 differ in wording (the static mode is a fallback, the live version runs Python).

**Full version on your own server** (with scanning): [`Dockerfile.web`](Dockerfile.web) for any Docker host. Secrets are set in the host settings, not in the repository.

```
adal/        core: match · extract · risk · pipeline · ad_law · qa · assistant · guide · knowledge · chat · registry_edit · act · solana · monitor · reports · xlsx · web · audit · hfsync · state
web/         index.html (residents) · specialist.html (cabinet) · assets/ · static_api.js (JS port of the core)
api/         index.py (Vercel entry point)
data/        registry.csv · listings_val.jsonl · predictions_val.jsonl · feed.json · images.json · market_prices.csv
schemas/     listing.schema.json · prediction.schema.json
tests/       229 tests: brief Appendix A, matching, schemes, chat and assistant, registry history, sessions, act, QA, art. 23, Ed25519 (RFC 8032)
tools/       check_links.py · deploy_vercel.py · build_embeddings.py · build_static.py
```

## ⚠️ Limitations

| | Limitation | How we handle it |
|---|---|---|
| 📉 | 28 real texts, 15 of them marked “needs checking”; metrics are on the training sample; the brief recommends 150 labelled ads, we have 28 + 55 = 83 | the second set of 55 posts was collected after the rules were written; no independent labelling by humans |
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
| 🔔 | **Telegram notices for the specialist**: the specialist connects a work chat with `/specialist <code>` and gets every new report and the daily radar summary; `/stop` unsubscribes | no need to open the cabinet to learn about something new |
| 🧪 | **Tests for human mistakes** ([`tests/test_misuse.py`](tests/test_misuse.py)): empty and broken requests, typos, caps, translit, long texts, Excel CSV in cp1251, a title row above the table, dates 30/11/2026 and 2026.11.30, junk files, code guessing, voice notes and stickers in the bot — the real server in a separate process | the service does not break the way people really use it |

## 🗺 Plan

| | Step | Why | How |
|---|---|---|---|
| 👥 | Independent human labelling up to 150+ ads | an honest measure of generalisation | a second annotator, inter-annotator agreement (Cohen's kappa) |
| 📈 | Price medians by district | a more precise `price_anomaly` | a price source broken down by district |
| 🇰🇿 | Hosting in Kazakhstan | data storage under art. 12 of Law No. 94-V in production | `Dockerfile.web` on QazCloud or another cloud in Kazakhstan |
| ⛓ | Solana mainnet and the Instagram Graph API | a permanent timestamp; Instagram posts without manual adding | the department's key (under a cent per act); a Meta token |

## 🤖 AI and third-party components

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Opus 5.5 and Sonnet 5.5) | AI development assistant: code, tests, finding and checking sources. Decisions and result review stay with the author |
| **AlemLLM** (Alem Plus) | the site assistant: answers from retrieved sources under code checks |
| **Deepseek OCR** (Alem Plus) | text from an ad screenshot for the check |
| **Speech-to-text Kazakh** (Alem Plus) | voice questions to the assistant |
| **Embedder** (Alem Plus, `text-1024`) | meaning-based search in the assistant corpus |
| **KazLLM** (Alem Plus, `llm.alem.ai`) | second reader, parsing official notices, intent classifier |
| Solana RPC and the Memo program | a public timestamp |
| Netlify (site, proxy), Vercel (serverless function), Hugging Face (private state dataset) | hosting, free plans |
| Telegram Bot API | the residents' bot: receives a text or screenshot and replies; messages are not stored |
| ECC plugin for Claude Code; Firecrawl (MCP) | development and data-collection tools, not part of the repository |
| **ElevenLabs**, voice Marusya G | video demo voice-over |
| Inter and Source Serif 4 fonts (Google Fonts, OFL) | site typography |
| Python (stdlib), pytest | runtime and tests |

## 👥 Team

| | |
|---|---|
| **Team** | ZeroLatency |
| **Captain and only participant** | Sophia Akhmetova |
| **Format** | solo participant |
| **City** | Aktau |
| **Case** | 1 “Checking a residential complex before purchase” |
