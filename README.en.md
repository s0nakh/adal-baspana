<div align="center">

![Adal Baspana](docs/banner.svg)

# Adal Baspana · a dossier on every Aktau residential complex

_An ad checked against the permit registry and against the law: a risk traffic light, verbatim quotes, a link to every source_

</div>

> **AI Hackathon 2026 · Aktau · Case 1 “Checking a residential complex before purchase”** (solo, team **zerolatency**). Customer: the State Institution “Department of Construction, Architecture and Urban Planning of Mangystau Region”. The customer has no data, so the registry, texts and sources were collected from open sources; no synthetic data.

<div align="center">

![HACKATHON](https://img.shields.io/badge/HACKATHON-AI%202026%20%C2%B7%20AKTAU-2430ff?style=for-the-badge)![CASE](https://img.shields.io/badge/CASE-ADAL%20BASPANA-15171c?style=for-the-badge)![PYTHON](https://img.shields.io/badge/PYTHON-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)![RUNTIME](https://img.shields.io/badge/RUNTIME-STDLIB%20ONLY-5a5f68?style=for-the-badge)![DOCKER](https://img.shields.io/badge/DOCKER-MAKE%20PREDICT-2496ED?style=for-the-badge&logo=docker&logoColor=white)![LLM](https://img.shields.io/badge/LLM-KAZLLM%20OPTIONAL-e5655d?style=for-the-badge)
![TESTS](https://img.shields.io/badge/TESTS-56%20PASSED-17805a?style=for-the-badge)![REGISTRY](https://img.shields.io/badge/REGISTRY-18%20%D0%96%D0%9A-2430ff?style=for-the-badge)![ART.23](https://img.shields.io/badge/LAW-ART.%2023%20X--RAY-cf3a2c?style=for-the-badge)![UI](https://img.shields.io/badge/UI-RU%20%C2%B7%20KK-c8a45d?style=for-the-badge)![EXPORT](https://img.shields.io/badge/EXPORT-XLSX%20%C2%B7%20JSON-1d6f42?style=for-the-badge)![ROBOTS.TXT](https://img.shields.io/badge/ROBOTS.TXT-RESPECTED-17805a?style=for-the-badge)![SYNTHETIC DATA](https://img.shields.io/badge/SYNTHETIC%20DATA-NONE-17805a?style=for-the-badge)![BUILT WITH](https://img.shields.io/badge/BUILT%20WITH-CLAUDE%20CODE-D97757?style=for-the-badge&logo=anthropic&logoColor=white)

[**💡 Idea**](#-idea) · [**🖥 Site**](#-site) · [**⚖️ Article 23 x-ray**](#️-article-23-ad-x-ray) · [**🏗 Architecture**](#-architecture) · [**📊 Metrics**](#-metrics-on-validation) · [**🗂 Data**](#-data-and-sources) · [**🚀 Run**](#-run) · [**📝 SUBMISSION**](SUBMISSION.md)

[🇷🇺 Русский](README.md) · [🇰🇿 Қазақша](README.kk.md) · **🇬🇧 English**

</div>

---

## 💡 Idea

A buyer sends the **text of an advertisement**. The service:

1. identifies the **complex** (Russian, Kazakh and Latin names, diacritics);
2. checks it against the **permit registry** as of the ad date (every record has a source and a validity period);
3. finds **payment schemes without protection**: booking, preliminary contract, direct instalments, share scheme;
4. assigns a **risk** (red, yellow, green, “insufficient data”, “completed”) using the ladder from the brief;
5. **explains the decision with quotes**: every quote is verbatim in the text, and code, not the model, decides.

For the construction department specialist the same works on a stream: a radar reads open sources, ranks records, exports Excel and JSON and drafts a briefing.

| Indicator | Value |
|---|---|
| Aktau registry | **18** records, each with a source and a date |
| Real texts (no synthetic data) | **28**, 89% Kazakh or mixed |
| Radar feed | **76** records: 55 public Instagram posts, 21 Korter catalogue pages |
| Complex matching: system vs keyword baseline | **0.964** vs 0.036 |
| False reds FPR(red) | **0.000** vs 0.136 |
| Developer posts with a permit number and date in the text (art. 23) | **0 of 42** |
| Tests / external dependencies | **56** / **0** (standard library only) |

### 🎯 Case criteria → where to verify

| Criterion | Points | What was done and where to check |
|---|---|---|
| Task solved | 25 | Risk ladder and flag taxonomy from the brief: [`adal/risk.py`](adal/risk.py), Appendix A examples in [`tests/`](tests/); output per [`schemas/prediction.schema.json`](schemas/prediction.schema.json); buyer page in RU and KK, specialist table with Excel and JSON |
| Technical implementation | 25 | [Architecture](#-architecture); 2,200 lines of core, 56 tests, `Dockerfile`, `make predict`; `robots.txt` respected; the desk is behind an access code |
| Use of AI | 20 | “The model proposes, code decides”: KazLLM as a second reader with two quote checks, weak spots measured; Claude Code as a development assistant |
| Applicability and scale | 15 | Automates the social-media ad monitoring that the department and akimat do by hand; the registry and sources are replaceable for another region; the art. 23 x-ray finds ads without a permit across the whole feed |
| Presentation | 15 | RU/KK site, trilingual README, diagrams, [SUBMISSION](SUBMISSION.md) |

---

## 🖥 Site

Run `python3 -m adal.web` and open <http://127.0.0.1:8000>. Demo specialist code: `123`.

| Screen | Contents |
|---|---|
| **Buyer: check** | ad text field on the left; on the right a risk traffic light, the ad with highlighted quotes, a complex card (developer, stage, sale basis, source link), questions for the seller and the art. 23 check. “Insert example” loads a real public post |
| **Buyer: registry** | large counters by status (no permit, basis exists, sources disagree, completed or no data); complex cards with photos from open catalogues (a complex without a photo gets a gradient tile with a letter, never an invented picture); each card has a “Where the data comes from” section with date, basis and links |
| **Buyer: what to know** | four topics (ways to sell, akimat permit, checking a developer, where to report) open the chat; answers are assembled by code from the law and official pages, with links |
| **Specialist** | art. 23 summary, counters, a record table with priority, quote and an “Open source” button (Instagram post, catalogue page); a record from an uploaded file without a link says so; filters by priority, date and “no permit number”; Excel, JSON, briefing, scan, JSONL upload |
| **Chat on the right** | for buyer and specialist; answers are copyable; specialist commands: Excel, briefing, what to check first, source conflicts, scan, a draft letter to the developer |

Everything works in RU and KK; the switch is in the header.

---

## ⚖️ Article 23 ad x-ray

Beyond “is the complex on the list”, the service checks **the advertisement itself against the law**. Article 23 of Law of the Republic of Kazakhstan No. 486-V “On shared participation in housing construction” requires an advertisement of flats in a house under construction to state the number and date of the akimat permit (or of the guarantee contract) and data about the developer and the authorized company ([adilet.zan.kz](https://adilet.zan.kz/rus/docs/Z1600000486), read on 28 Nov 2026).

[`adal/ad_law.py`](adal/ad_law.py) turns the three requirements into a text check: “found” with a verbatim quote, “number without date”, or “not found in the text”. Result across the whole feed, for the specialist:

> **0 of 42** developer posts on Instagram contain a permit number and date; 2 name the developer.

This is a reason to request documents, not proof of a violation: the details may be in the picture, and only the text is checked. Numbers are computed on the fly from the stored feed and change after every scan. Catalogue pages (Korter) are not checked: that is platform text, not a developer's ad.

---

## 🧾 Evidence act: a log of proofs

Posts get deleted once they draw attention. So for every feed record the service keeps the capture time, the link, verbatim quotes, the art. 23 result, the registry status and a **SHA-256 fingerprint** of the normalised text. The “Evidence act” button (on the desk and in a record card) builds a printable document with the law references and a manifest fingerprint: changing a single character is detectable, and a deleted post still has a dated, verifiable copy of its text. Public check: `POST /api/verify` tells whether such a text was captured. The document is a reference and needs review by a specialist and a lawyer ([`adal/act.py`](adal/act.py), `tests/test_act_qa.py`).

## 💬 Answers to any question, no training needed

The assistant was not fine-tuned and does not need to be: for a question the rules do not route, [`adal/qa.py`](adal/qa.py) retrieves passages from a corpus (summaries of art. 7, 12, 12-1, 18, 23, 41 of Law No. 486-V, the reference topics, a fact card per registry complex; BM25). With a KazLLM key the model phrases the answer **from the retrieved passages only**, and code checks that every sentence is supported by them; otherwise the passage itself is shown. A question outside the corpus gets an honest refusal. Without a key plain passage retrieval works. The question text goes to Alem Plus only when a key is set.

## 🏗 Architecture

> **The language model proposes, code decides.** The model writes no facts: every statement is verified by a program, and answers are assembled by code from the registry, the feed, the law and the check results.

```mermaid
flowchart LR
    subgraph SRC[Open sources]
      K[Korter<br/>complex catalogue]
      T[Telegram<br/>Mangystau channel]
      I[Instagram<br/>public posts]
    end
    SRC -->|robots.txt · 1 req/s| P[Parse → text]
    P --> CK[check]
    REG[(Aktau registry<br/>source · date)] --> CK
    CK --> AD[Art. 23<br/>ad x-ray]
    CK --> FEED[(Feed<br/>priorities)]
    AD --> FEED
    FEED --> DESK[Specialist desk<br/>table · Excel · JSON · briefing]
    FEED --> BOT[Assistant RU/KK]
    REG --> PUB[Buyer check]
```

```mermaid
flowchart LR
    A[Text<br/>ru · kk · mixed] --> B[Complex matching]
    A --> C[Payment schemes<br/>rules + KazLLM]
    C --> D{Check 1<br/>quote verbatim<br/>in the text?}
    D -->|no| X[Discard]
    D -->|yes| E{Check 2<br/>quote has words<br/>of this very scheme?}
    E -->|no| X
    E -->|yes| F[Risk ladder]
    B --> F
    F --> G[Risk + evidence<br/>advice in ru and kk]
```

| Module | Purpose |
|---|---|
| [`adal/match.py`](adal/match.py) | complex matching: names in three scripts, diacritics, record validity dates |
| [`adal/extract.py`](adal/extract.py) | payment schemes: rules + KazLLM, two checks on the model's answer |
| [`adal/risk.py`](adal/risk.py) | risk ladder from the brief |
| [`adal/ad_law.py`](adal/ad_law.py) | art. 23 ad x-ray |
| [`adal/qa.py`](adal/qa.py), [`adal/act.py`](adal/act.py) | grounded answers to any question; evidence act with fingerprints |
| [`adal/pipeline.py`](adal/pipeline.py) | `check()`: text in, brief-schema answer out, `evidence` with quotes and registry data |
| [`adal/knowledge.py`](adal/knowledge.py) | reference answers of the assistant: every topic cites a law article and official pages |
| [`adal/chat.py`](adal/chat.py) | assistant: intents, tools, RU/KK answers |
| [`adal/monitor.py`](adal/monitor.py), [`adal/instagram.py`](adal/instagram.py) | radar: crawling open pages, priorities, feed; official Graph API with the operator's token |
| [`adal/images.py`](adal/images.py) | complex photos from open catalogues (og:image), with the source named |
| [`adal/reports.py`](adal/reports.py), [`adal/xlsx.py`](adal/xlsx.py) | Excel (own .xlsx writer), JSON, briefing |
| [`adal/web.py`](adal/web.py), [`web/index.html`](web/index.html) | server and site |

### 🧭 Decisions and rationale

| Decision | Why | Evidence |
|---|---|---|
| Rules compute risk, not the model | The law is formalizable; a model must not change the verdict | brief ladder, Appendix A tests |
| Two quote checks instead of one | A verbatim quote does not prove a scheme | measured: precision 0.11 → 1.00 ([Verifiable by Construction](https://arxiv.org/abs/2609.15964), [Show Your Work](https://pmc.ncbi.nlm.nih.gov/articles/PMC13252682/)) |
| Standard library only | The jury runs it with no installation | a 7-line `Dockerfile` |
| Registry records with `valid_from`/`valid_to` | A 2025 ad cannot be judged by a 2026 record | test `listing_older_than_registry_record` |
| Conflicting sources give “undetermined” | A warning beats a confident mistake (Akbosaga, TaRas) | `document_ref` field, warning on the site |
| Assistant answers are assembled by code | A law or a link must not be invented | [`adal/knowledge.py`](adal/knowledge.py), sources on every answer |
| Closed platforms are not read | Site terms and bot protection | OLX and Homsters disallow robots, WhatsApp is closed |
| Exports for specialists only | Different audiences and rights | access code, in-memory token, 401 without a token |

---

## 📊 Metrics on validation

**Sample:** 28 real texts (25 Kazakh or mixed), labels set by the author and checked against the registry. **Honest warning:** the rules were written on these same texts, so this is a training-set estimate; there is no independent validation (at least 50 ads). Metrics follow the brief's formulas: `python3 -m adal.evaluate` (result in [`docs/metrics.json`](docs/metrics.json)).

| Metric (brief formulas) | System | Keyword baseline | kk and mixed |
|---|---|---|---|
| Matching accuracy (`match_status` + `complex_id`) | **0.964** | 0.036 | 0.960 |
| recall(red) | 1.000 | 1.000 | 1.000 |
| FPR(red), lower is better | **0.000** | 0.136 | 0.000 |
| macro-F1 over flags (5 of 9 defined) | **0.933** | 0.400 | 0.933 |
| Weighted risk F1: brief formula / defined classes | **0.833 / 1.000** | 0.267 | 0.833 / 1.000 |

- **Baseline:** keywords only, no registry and no dates. The registry and dates remove false reds (0.136 → 0.000) and give complex matching (0.04 → 0.96).
- **Undefined:** `preliminary_contract`, `share_scheme`, `developer_mismatch`, `price_anomaly` and the `green` level have no example in the data.
- **Where the system errs:** text `AKT-R-002` names “Aktau Terrassa Townhouse town” without the words “ЖК” or “Residence”; the system returns `insufficient_data` instead of `not_found`. Names outside the registry are found by markers, not by a model.
- **Role of the model:** the main mode works without a model (0 ₸ per 1,000 ads, no network). KazLLM (`--llm`) as a second reader had precision 0.11 on the 28 texts, 1.00 with the two checks but recall 0.22 ([experiment](docs/llm_experiment.json)), so it does not replace the rules. KazLLM cost per 1,000 ads is not calculated; the Llama 3.1 licence the model is based on must be checked separately.

---

## 🗂 Data and sources

| File | Contents |
|---|---|
| [`data/registry.csv`](data/registry.csv) | 18 Aktau complexes: names, developer, address, stage, basis, dates, sources |
| [`data/listings_val.jsonl`](data/listings_val.jsonl) | 28 real texts in the brief's format; phones and names replaced with `<phone>`, `<name>` |
| [`data/predictions_val.jsonl`](data/predictions_val.jsonl), [`data/labels_proposed.jsonl`](data/labels_proposed.jsonl) | run output and proposed labels with quotes |
| [`data/feed.json`](data/feed.json), [`data/images.json`](data/images.json) | radar feed and complex photos (produced by scanning) |
| [`data/market_prices.csv`](data/market_prices.csv) | official average new-build prices of Aktau, 13 months |

**Official sources** (opened and read on 28 Nov 2026): [Law No. 486-V](https://adilet.zan.kz/rus/docs/Z1600000486) (art. 7, 12, 12-1, 18, 23, 41); housing portal [homeportal.kz](https://homeportal.kz/) (section “Shared-construction objects”); BIN search at [stat.gov.kz](https://stat.gov.kz/ru/juridical/by/bin/); [Mangystau Construction Department](https://www.gov.kz/memleket/entities/mangystau-str?lang=ru) and its [list of complexes without a permit of 2 Sep 2026](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru); [Committee for Construction and Housing Affairs](https://www.gov.kz/memleket/entities/kds?lang=ru).

**Krisha.kz articles for buyers** (links only, no copied text; in Russian): [How to check a developer](https://krisha.kz/content/articles/2023/kak-proverit-zastroyshchika), [How to check a developer online](https://krisha.kz/content/news/2025/2025-kak-proverit-zastroyschika-onlayn), [How to buy safely from a developer in 2026](https://krisha.kz/content/articles/2026/2026-kak-bezopasno-kupit-kvartiru-u-zastroyschika-v-2026-godu), [Shared-participation contract: what it must contain](https://krisha.kz/content/articles/2025/2025-dogovor-dolevogo-uchastiya-chto-v-nem-dolzhno-byt). They appear on the site and in assistant answers as “read also”.

**Findings that were not in any ready data:** Akbosaga is listed as unfinished by the akimat while two catalogues say the house is delivered; TaRas: the akimat treats it as unfinished, Korter says “4 houses delivered”. ЖК Park Side: developer TOO “Keys Group” ([inaktau.kz](https://www.inaktau.kz/news/4162005/dva-zilyh-obekta-v-aktau-popali-v-pole-zrenia-stroitelnogo-kontrola), 2 Oct 2026), no permit to attract buyers' money ([Aktau akimat, 13 Oct 2026](https://www.inaktau.kz/news/4166259/v-aktau-vyavili-reklamu-privlecenia-deneg-dolsikov-bez-razresenia)). Terra Nova: the registry says ABK Stroy, Homsters says Aruana Qurylys; marked “to verify”. Conflicts are recorded, not hidden.

### 🛰 Radar

| Source | How we read it |
|---|---|
| **Korter** | public pages, `robots.txt`, 1 request/s: complex, developer, stage, instalments, photo |
| **Telegram channel of the Mangystau Public Communications Centre** | `t.me/s/`: official messages about share-holders and complexes |
| **Instagram** | public posts through a search index (27 with direct links), the official Graph API with the operator's token; a specialist pastes a link to a suspicious post |
| Krisha.kz, OLX, WhatsApp | ads are not read; from Krisha we take only photos from complex pages that `robots.txt` allows, and article links |

---

## 🔒 Security and ethics

- **People's data:** phones, names and personal accounts are removed; links only to public company accounts.
- **Robots:** `robots.txt` is respected, one request per second, an honest `User-Agent`.
- **Access:** exports, the feed and scanning only with a token issued for the access code; attempts are rate-limited; 401 without a token.
- **Secrets:** only in a local `.env` that is not in git; the server log writes no request bodies or keys.
- **Wording:** absence from the registry or from the text is a reason to check, not an accusation; the draft letter requires a lawyer's review.

---

## 🚀 Run

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web            # site http://127.0.0.1:8000, specialist code 123 (your own: SPECIALIST_PIN in .env)
python3 -m adal check --listings data/listings_val.jsonl --registry data/registry.csv --prices data/market_prices.csv --out predictions_val.jsonl
python3 -m pytest -q           # 56 passed
python3 tools/check_links.py   # README link check
make predict                   # the same in a clean Docker (INPUT=… OUTPUT=…)
```

No dependencies and no key needed. The KazLLM key is only for `--llm` and the model evaluation; it lives in `.env` (`KAZLLM_API_KEY=...`).

## ⚠️ Limitations and plan

- 28 real texts, 15 of them marked “needs checking”; metrics are on the training sample. The Instagram feed behind a login is not read by robots (it would break the terms).
- Photos exist for 10 of 18 complexes: the rest have none in open sources available to robots; a gradient tile stands in.
- The art. 23 x-ray checks only the text; details inside a picture are not seen.
- `price_anomaly` and `developer_mismatch` are implemented but switched off: no reliable per-district price medians and no BINs for most developers.
- The Kazakh template answers should be proofread by a native speaker.
- **Plan:** a Telegram bot on the same tools, text recognition on images, per-district price medians, a daily radar run with a notice about new red records.

## 🤖 AI and third-party components · 👥 Team

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Sonnet 5.5) | AI development assistant: code, tests, finding and checking sources. Decisions and result review stay with the author |
| **KazLLM** (Alem Plus, `llm.alem.ai`) | second reader of the text and chat intent classifier, off by default |
| ECC plugin for Claude Code; Firecrawl (MCP) | development and data-collection tools, not part of the repository |
| Inter and Source Serif 4 fonts (Google Fonts, OFL) | site typography |
| Python (stdlib), pytest | runtime and tests |

Team **zerolatency**: a solo participant, Aktau. Keys live only in a local `.env`.
