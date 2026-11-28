<div align="center">

![Adal Baspana](docs/banner.svg)

# Adal Baspana · an ad radar for Aktau new builds

_Automatic monitoring of open sources, registry matching, verbatim quotes instead of guesses_

</div>

> **AI Hackathon 2026 · Aktau · Case 1 "Check a complex before you buy"** (solo, team **zerolatency**). The customer had no data, so we built it ourselves: an Aktau registry with a source for every record, 28 real posts in Kazakh and Russian, and a pipeline that does the specialist's manual ad monitoring.

<div align="center">

![HACKATHON](https://img.shields.io/badge/HACKATHON-AI%202026%20%C2%B7%20AKTAU-7142d8?style=for-the-badge)![CASE](https://img.shields.io/badge/CASE-ADAL%20BASPANA-3b9be0?style=for-the-badge)![PYTHON](https://img.shields.io/badge/PYTHON-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)![RUNTIME](https://img.shields.io/badge/RUNTIME-STDLIB%20ONLY-5a5f68?style=for-the-badge)![DOCKER](https://img.shields.io/badge/DOCKER-MAKE%20PREDICT-2496ED?style=for-the-badge&logo=docker&logoColor=white)![LLM](https://img.shields.io/badge/LLM-KAZLLM%208B-e5655d?style=for-the-badge)
![TESTS](https://img.shields.io/badge/TESTS-45%20PASSED-62b830?style=for-the-badge)![REGISTRY](https://img.shields.io/badge/REGISTRY-18%20%D0%96%D0%9A-3b9be0?style=for-the-badge)![REAL POSTS](https://img.shields.io/badge/REAL%20POSTS-28%20%C2%B7%2089%25%20KK-e8914f?style=for-the-badge)![METRICS](https://img.shields.io/badge/METRICS-PER%20BRIEF%20%C2%B7%20BASELINE-7142d8?style=for-the-badge)![SCAN](https://img.shields.io/badge/SCAN-KORTER%20%C2%B7%20TG%20%C2%B7%20IG-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)![EXPORT](https://img.shields.io/badge/EXPORT-XLSX%20%C2%B7%20JSON-1d6f42?style=for-the-badge)
![ASSISTANT](https://img.shields.io/badge/ASSISTANT-RU%20%C2%B7%20KK-c8a45d?style=for-the-badge)![ROBOTS.TXT](https://img.shields.io/badge/ROBOTS.TXT-RESPECTED-62b830?style=for-the-badge)![R&D](https://img.shields.io/badge/R%26D-9%20PAPERS%20%2B%20RU%20CASE-b31b1b?style=for-the-badge&logo=arxiv&logoColor=white)![SYNTHETIC DATA](https://img.shields.io/badge/SYNTHETIC%20DATA-NONE-62b830?style=for-the-badge)![BUILT WITH](https://img.shields.io/badge/BUILT%20WITH-CLAUDE%20CODE-D97757?style=for-the-badge&logo=anthropic&logoColor=white)

[**💡 In short**](#-in-short) · [**⚙️ What was built**](#️-what-was-built) · [**🏗 Architecture**](#-architecture) · [**🤖 Assistant**](#-assistant-and-access) · [**📊 Metrics**](#-validation-metrics) · [**🔬 R&D**](#-rd-and-sources-of-ideas) · [**🗂 Data**](#-data) · [**🚀 Run**](#-run-and-reproduce) · [**📝 SUBMISSION**](SUBMISSION.md)

[🇷🇺 Русский](README.md) · [🇰🇿 Қазақша](README.kk.md) · **🇬🇧 English**

</div>

---

## 💡 In short

Advertising of Aktau new builds is monitored by specialists of the State Institution «Department of Construction, Architecture and Urban Planning of Mangystau Region» and the prosecutor's office: the department publicly warned about 13 complexes without a permit ([gov.kz](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru), 2026-09-02), and on 13 October 2026 the Aktau akimat said ads for ЖК Park Side were found by monitoring social networks. **Adal Baspana turns that routine into an automatic pipeline**: open-source collection, registry matching, detection of unprotected payment schemes, priorities, exports and a one-command briefing.

| Metric | Value |
|---|---|
| Aktau complex registry | **18** records, each with a source and a date |
| Real texts (no synthetic data) | **28**, **89%** Kazakh or mixed |
| Radar sources | **3** (Korter, official Mangystau Telegram channel, public Instagram posts) |
| Complex matching: system vs keyword baseline | **0.964** vs 0.036 ([metrics](#-validation-metrics)) |
| False reds FPR(red) | **0.000** vs 0.136 |
| Tests | **43**, **0** dependencies (stdlib only) |
| Processing 28 texts (rules, offline) | **0.13 s** including interpreter start |

### 🎯 Case criteria → evidence

| Criterion | Points | Evidence |
|---|---|---|
| Task solved | 25 | Risk ladder and flag taxonomy from the brief: [`adal/risk.py`](adal/risk.py), appendix examples in [`tests/`](tests/); output strictly per [`schemas/prediction.schema.json`](schemas/prediction.schema.json); a specialist table with Excel and JSON export, an RU/KK assistant for residents |
| Technical quality | 25 | [Architecture](#-architecture) and [decisions](#-decisions-and-rationale); 1,970 core lines, 43 tests, Dockerfile, `make predict`; crawler honours `robots.txt`; access-code gated desk |
| Use of AI | 20 | KazLLM as a second reader and chat intent classifier behind a whitelist; **we measured where the model is weak and how we fixed it**; Claude Code as development assistant |
| Applicability and scale | 15 | Automates a real department routine (social-media monitoring); sources plug in via [`adal/monitor.py`](adal/monitor.py); the same rules work for another region by swapping the registry |
| Presentation | 15 | RU/ҚАЗ site, trilingual README, diagrams, [SUBMISSION](SUBMISSION.md) |

---

## ⚙️ What was built

| Module | Purpose | Verified by |
|---|---|---|
| [`adal/match.py`](adal/match.py) | complex matching: Russian, Kazakh, Latin names, diacritics, record validity dates | `tests/test_pipeline.py` |
| [`adal/extract.py`](adal/extract.py) | payment-scheme detection: rules + KazLLM, two-level verification of model output | `tests/test_pipeline.py`, [`adal/evaluate.py`](adal/evaluate.py) |
| [`adal/risk.py`](adal/risk.py) | risk ladder from the brief | appendix examples |
| [`adal/pipeline.py`](adal/pipeline.py) | `check()`: text to a schema-conformant answer with quotes and registry data | output schema |
| [`adal/monitor.py`](adal/monitor.py) | radar: crawl open pages, parse, prioritise, feed | page and channel parsing tests |
| [`adal/chat.py`](adal/chat.py) | assistant: intents, tools, RU/KK answers | `tests/test_chat_reports.py` |
| [`adal/reports.py`](adal/reports.py), [`adal/xlsx.py`](adal/xlsx.py) | Excel export (own .xlsx writer), JSON, briefing (Markdown, printable HTML) | archive validity, escaping |
| [`adal/web.py`](adal/web.py) | server: public side and gated desk | 401 checks |
| [`web/index.html`](web/index.html) | site: resident chat, registry, specialist desk | |

---

## 🏗 Architecture

> **The language model proposes, code decides.** The model writes no facts: every claim is verified by a program, and answers are assembled by code from the registry, the feed and the checker.

```mermaid
flowchart LR
    subgraph SRC[Open sources]
      K[Korter<br/>complex pages]
      T[Telegram<br/>Mangystau channel]
      I[Instagram<br/>public posts]
    end
    SRC -->|robots.txt · 1 req/s| P[Parse → text]
    P --> CK[check]
    REG[(Aktau registry<br/>source · date)] --> CK
    CK --> FEED[(Feed<br/>priorities)]
    FEED --> DESK[Specialist desk<br/>table · Excel · JSON · briefing]
    FEED --> BOT[Assistant RU/KK]
    REG --> PUB[Public resident chat]
```

```mermaid
flowchart LR
    A[Text<br/>ru · kk · mixed] --> B[Match complex]
    A --> C[Payment schemes<br/>rules + KazLLM]
    C --> D{Check 1<br/>quote verbatim<br/>in the text?}
    D -->|no| X[Discard]
    D -->|yes| E{Check 2<br/>quote has words<br/>of this scheme?}
    E -->|no| X
    E -->|yes| F[Risk ladder]
    B --> F
    F --> G[Risk + evidence<br/>advice in ru and kk]
```

### 🧭 Decisions and rationale

| Decision | Why | Backed by |
|---|---|---|
| Rules compute risk, not the model | The law is formalisable; the model must not change the verdict | the brief's ladder, appendix tests |
| Two quote checks instead of one | A verbatim quote does not prove the scheme | measured: precision 0.11 → 1.00; [Verifiable by Construction](https://arxiv.org/abs/2609.15964), [Show Your Work](https://pmc.ncbi.nlm.nih.gov/articles/PMC13252682/) |
| Standard library only | Jury runs it without installing anything; no supply chain | 7-line `Dockerfile` |
| Registry records carry `valid_from`/`valid_to` | A 2025 ad cannot be judged by a 2026 record | test `listing_older_than_registry_record` |
| Source conflict yields "undetermined" | A warning beats a confident error (Aqbosaga, TaRas) | `document_ref`, UI warning |
| Closed platforms are not read | Site terms and bot protection; no circumvention | Krisha.kz answers 468, OLX and Homsters 403 |
| Chat intent by rules; the model only picks a word from a whitelist | A small model is unstable; code builds the answer | `adal/chat.py`, routing tests |
| Exports for specialists only | Different audiences and rights | demo access code `123`, in-memory token, 401 without it |

---

## 🤖 Assistant and access

Two modes with different rights. A **resident** sees the registry and a complex's general status and can check any text. A **specialist** (access code) gets the feed, priorities, exports and commands.

| Specialist command (RU/KK) | What it does |
|---|---|
| "Export problem complexes to Excel" | `.xlsx` with sheets "Problem complexes", "Feed", "Meta" |
| "Export JSON" | full data for the agency's systems |
| "Make a briefing for the meeting" | summary, table, actions, sources; download Markdown or open printable (PDF) |
| "What to check first?" | top feed entries with quotes |
| "Show source conflicts" | complexes where the official list and catalogues disagree |
| "Run a scan" | starts the radar and shows live progress |
| "Draft a letter to the developer" | draft document request citing law № 486-V (needs a lawyer's review) |
| "Tell me about ЖК Terra Nova" | card with developer, status, source and the ads found |

For a resident the assistant answers "Is it safe to buy in ЖК …?": status per registry on the source date, what it means for payments before commissioning, what to ask the seller. **An unknown complex is never declared safe.**

---

## 🛰 Monitoring radar

| Source | How we read it | What we get |
|---|---|---|
| **Korter** (Aktau new-build catalogue) | automatic, public pages, `robots.txt`, 1 req/s | complex, developer, build stage, installments, photo |
| **Telegram channel of the Mangystau communication center** | automatic, `t.me/s/` | official messages about shareholders and complexes (~190 posts checked) |
| **Instagram** | three lawful routes: (1) public posts via search-engine indexes, 27 records with direct links already in the feed; (2) the official Instagram Graph API, Business Discovery, with the operator's token ([`adal/instagram.py`](adal/instagram.py)); (3) a specialist pastes a link to a suspicious post | captions, post links, photos |
| Krisha.kz, OLX, WhatsApp | **not read** | closed to robots or forbidden by terms |

**"Check first"** priority: the complex is under construction, sells with an unprotected scheme and either is confirmed to have no permit or is absent from objects holding a guarantee or permit. Absence from the registry is a reason to check, not proof of a violation.

---

## 📊 Validation metrics

**Sample:** 28 real texts (25 Kazakh or mixed), labels set by the author and cross-checked against the registry. **Honest warning:** the rules were written on these same texts, so this is an in-sample estimate; we have no independent validation set (at least 50 listings fixed in advance). Metrics follow the brief's formulas: `python3 -m adal.evaluate` (output in [`docs/metrics.json`](docs/metrics.json)), predictions in [`data/predictions_val.jsonl`](data/predictions_val.jsonl).

| Metric (brief's formulas) | System | Keyword baseline | System, Kazakh and mixed only |
|---|---|---|---|
| Match accuracy (`match_status` + `complex_id`) | **0.964** | 0.036 | 0.960 |
| recall(red) | 1.000 | 1.000 | 1.000 |
| FPR(red) (lower is better) | **0.000** | 0.136 | 0.000 |
| macro-F1 over flags (5 of 9 defined) | **0.933** | 0.400 | 0.933 |
| Weighted risk F1: brief's formula / over defined classes | **0.833 / 1.000** | 0.267 | 0.833 / 1.000 |

- **Baseline:** keywords only, no registry or dates: any payment-scheme keyword means red. The registry and dates remove false reds (FPR 0.136 → 0.000) and enable complex matching (0.04 → 0.96).
- **Undefined:** `preliminary_contract`, `share_scheme`, `developer_mismatch`, `price_anomaly` and the `green` level have no example in our data, so their F1 is undefined. The brief's formula counts such classes as zero; the second number excludes them.
- **Per-flag F1:** `no_permit` 1.00; `early_booking` 1.00; `direct_installment` 1.00; `completed` 1.00; `unknown_object` 0.67.
- **Where the system errs (example):** text `AKT-R-002` names "Актау Террасса Таунхаусный городок" without the words "ЖК" or "Residence". The system does not recognise the name and returns `insufficient_data` asking to clarify the complex; it should return `not_found` with `unknown_object`. Cause: names outside the registry are found by markers ("ЖК", "Residence", "Towers", "Plaza", …), not by a language model.

### 🤖 What role the language model plays

The main mode runs **without a model**: rules give precision on explicit wording, the registry gives evidence. KazLLM is optional (`--llm`) as a second reader for paraphrases; the brief allows such a hybrid but every model output must carry evidence. We added two checks: the quote is verbatim in the text and contains the words of that very scheme. On 28 texts the model alone had precision 0.11 (24 false positives), with the two checks 1.00 but recall 0.22 ([experiment](docs/llm_experiment.json), `python3 -m adal.evaluate --llm`). So the model does not replace the rules. It also picks a word from a command whitelist when the chat did not understand a phrase.

### 💸 Cost, speed, licences

- **Main mode:** 0 ₸ per 1,000 listings, no network or keys. Speed: 28 texts in 0.13 s including interpreter start; 1,000 was not measured.
- **KazLLM:** cost per 1,000 listings not calculated, Alem Plus pricing not checked; off by default. Per ISSAI's model card it is based on Llama 3.1 (check the Llama 3.1 licence terms); weights are not in the repository.
- **Code:** Python (standard library); no repository licence set.

---

## 🔬 R&D and sources of ideas

| Source | What it showed | How we used it |
|---|---|---|
| [Verifiable by Construction](https://arxiv.org/abs/2609.15964) (arXiv, 2026) | Models quote almost every claim verbatim but fully substantiate only part (best: 98.0% quoted, 37.1% substantiated) | Two checks instead of one |
| [Show Your Work](https://pmc.ncbi.nlm.nih.gov/articles/PMC13252682/) (Cureus, 2026) | Substring-checked quotes give an audit trail, yet only 48–79% are semantically supported | Independent confirmation of our measurement |
| [Traceable by Design](https://arxiv.org/abs/2605.30995) (arXiv, 2026) | Pipeline and dashboard for regulatory submissions, each extraction tied to a quote | Template for the specialist feed |
| [GopherCite](https://arxiv.org/abs/2203.11147) (DeepMind, 2022) | A model with verified quotes that abstains when unsure | "Insufficient data" instead of guessing |
| [Regtech for tax authorities on Instagram](https://arxiv.org/abs/2007.13525) (2020) | A tool helps a regulator find suspicious Instagram posts | The setting: social-media monitoring as an agency tool; theirs is multimodal, ours text so far |
| [Sherkala-Chat](https://arxiv.org/abs/2503.01493), [KazMMLU](https://arxiv.org/abs/2502.12829), [Left Behind](https://arxiv.org/abs/2603.21036) | Kazakh is low-resource: models weaker, a 13.8–16.7 pp gap | Explains KazLLM's weakness in our test |
| [FADAML](https://arxiv.org/abs/2501.10848) (Vietnam, 2025) | Fake real-estate ad detection, 91.5% accuracy | Contrast: they detect "fake" with no source of truth; we check against a registry |
| **Neighbour's experience: Russia, [EISZhS "наш.дом.рф"](https://наш.дом.рф/)** | A unified open housing-construction system and a public [registry of problem objects](https://наш.дом.рф/сервисы/каталог-новостроек/список-проблемных-объектов) with search | "Open registry first": here `homeportal.kz` plays that role; we add an ad-monitoring layer |

---

## 🗂 Data

The organizers provided no data, so everything comes from open sources. **No synthetic data.**

| File | Content |
|---|---|
| [`data/registry.csv`](data/registry.csv) | 18 Aktau complexes: names, developer, BIN (where confirmed), address, stage, basis, dates, source |
| [`data/listings_val.jsonl`](data/listings_val.jsonl) | 28 real texts in the brief's format (`listing_id`, `source`, `date`, `text`, …), phones and names replaced with `<phone>`, `<name>`; there is no separate training part |
| [`data/predictions_val.jsonl`](data/predictions_val.jsonl) | `adal check` output on these texts |
| [`data/market_prices.csv`](data/market_prices.csv) | official average new-build prices for Aktau city, 13 months (no district data) |
| [`data/labels_proposed.jsonl`](data/labels_proposed.jsonl) | preliminary labels and evidence quotes |
| [`data/social_sources.json`](data/social_sources.json) | texts with links to public accounts |
| [`data/feed.json`](data/feed.json) | radar feed, produced by scanning |
| [`schemas/`](schemas/) | JSON schemas for input and output |

**Findings absent from any ready-made data:** Aqbosaga is listed as unfinished by the akimat (2026-09-02) while two catalogues say it is commissioned; TaRas: the akimat says unfinished, Korter says "4 houses delivered". Both conflicts are recorded, not hidden. Registry sources: Mangystau construction department notices ([1](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru), [2](https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru)), KZhK registry (homeportal.kz), Aktau akimat, catalogues.

---

## 🔒 Security and ethics

- **People's data:** phones, names and personal accounts removed; links only to companies' public accounts.
- **Robots:** `robots.txt` honoured, one request per second, an honest `User-Agent`; closed platforms are not read.
- **Access:** exports, feed and scanning require a token issued for the access code; attempt limit; 401 without a token.
- **Secrets:** only in a local `.env` not in git; the server logs neither request bodies nor keys.
- **Wording:** absence from the registry is a reason to check, not an accusation; the letter draft is marked as needing a lawyer.

---

## 🚀 Run and reproduce

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web                 # site http://127.0.0.1:8000; demo specialist code `123`
python3 -m adal check --listings data/listings_val.jsonl --registry data/registry.csv --prices data/market_prices.csv --out predictions_val.jsonl
python3 -m pytest -q                # 43 passed
python3 tools/check_links.py        # README link check
make predict                        # the same in clean Docker
```

No dependencies. A KazLLM key is only needed for `--llm`, evaluation and the optional chat mode; it lives in `.env` (`KAZLLM_API_KEY=...`). A fixed specialist code is set with `SPECIALIST_PIN` in `.env`.

---

## ⚠️ Limitations and plan

- 28 real texts, 15 of them marked "needs review". Instagram feeds behind a login are not read by robots (terms violation); a search index and the official API are used instead.
- `price_anomaly` and `developer_mismatch` exist in the ladder but are off: no reliable per-district price median, most developer BINs unknown.
- Kazakh template answers should be proofread by a native speaker; Alem Plus data-handling terms were not verified.
- **Plan:** a Telegram bot for residents on the same tools, per-district price medians, a daily radar run with notifications about new red entries.

## 🤖 AI and third-party components · 👥 Team

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Sonnet 5.5) | AI development assistant: code, tests, source search and verification. Marked in commits with `Co-Authored-By`. Decisions and result checks are the author's |
| **KazLLM** (Alem Plus, `llm.alem.ai`) | second reader of text and chat intent classifier, off by default |
| ECC plugin for Claude Code; Firecrawl (MCP) | development and data-collection tools, not part of the repo |
| Python (stdlib), pytest | runtime and tests |

Team **zerolatency**: solo participant, Aktau. Keys live only in a local `.env`.

