<div align="center">

# Adal Baspana
### Check a new-build complex before you buy · Aktau, Mangystau region

![Track](https://img.shields.io/badge/AI%20Hackathon-2026%20%C2%B7%20Aktau-0f766e?style=for-the-badge)
![Tests](https://img.shields.io/badge/tests-32%20passed-1b7f4b?style=for-the-badge)
![Runtime](https://img.shields.io/badge/runtime-stdlib%20only-14b8a6?style=for-the-badge)
![Demo](https://img.shields.io/badge/demo-works%20without%20API%20key-b7791f?style=for-the-badge)

[Русский](README.md) · [Қазақша](README.kk.md) · **English**

</div>

The service finds listings that sell apartments in **new builds without a permit to collect buyers' money**. Paste a listing; the service identifies the residential complex (ЖК), checks it against the Aktau registry, detects risky payment schemes (booking, installments straight from the developer, preliminary contract) and returns a risk level with **verbatim evidence quotes** in Russian and Kazakh.

Specialists get a workspace: a table of all checked listings, risk filters, the registry and an Excel export.

## Quick start

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web            # site: http://127.0.0.1:8000  (no key needed)
python3 -m adal.predict --input data/listings.jsonl --output predictions.jsonl
python3 -m pytest -q           # 32 tests
make predict                   # the same in a clean Docker container
```

No dependencies: Python standard library only. A KazLLM key is needed only for the "model second opinion" mode; put it in a local `.env` (`KAZLLM_API_KEY=...`), which git ignores.

## How it works

> **The language model proposes, code decides.** The model cannot invent a risk: every claim is verified by a program.

```mermaid
flowchart LR
    A[Listing text<br/>ru · kk · mixed] --> B[Match complex<br/>ru/kk/latin → registry record]
    A --> C[Find payment schemes<br/>rules + KazLLM]
    C --> D{Check 1<br/>quote verbatim<br/>in the text?}
    D -->|no| X[Discard]
    D -->|yes| E{Check 2<br/>quote contains words<br/>of this scheme?}
    E -->|no| X
    E -->|yes| F[Risk ladder<br/>from the legal rules]
    B --> F
    R[(Aktau registry<br/>with sources and dates)] --> B
    F --> G[Risk + evidence<br/>advice_ru · advice_kk]
```

**Risk is computed by the deterministic ladder from the brief, not by the model** (`adal/risk.py`): red, yellow, green, "insufficient data", "completed". The registry is date-aware: a 2025 post cannot be judged by a record dated September 2026.

## What the measurements show

Task: did the model find the payment schemes in 28 real texts. Labels are preliminary (set by the author and cross-checked with the registry), so the numbers show direction, not final accuracy.

![Metrics](docs/metrics.svg)

| Variant | Precision | Recall |
|---|---|---|
| KazLLM as is | 0.11 | 0.33 |
| KazLLM + two checks | **1.00** | 0.22 |
| Rules on the same data | 1.00 | 1.00 |

- KazLLM alone (8B parameters) is often wrong: 24 false positives on 28 texts.
- Check 1 (the quote really is in the text) dropped 21 fabricated quotes.
- Check 2 (the quote contains the scheme's vocabulary) removed the remaining false positives: **precision rose from 0.11 to 1.00**. The price: recall fell to 0.22, so rules are the backbone and the model is a safety net.
- The rules' score is **not an independent evaluation**: they were written from the same texts. A fair test needs new data.

## Data: all real, every record has a source

The organizers provided no data, so the set was built from open sources.

| What | Size | Sources |
|---|---|---|
| Aktau complex registry | 18 complexes | Mangystau construction department notices of 2026-09-02 ([1](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru), [2](https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru)), KZhK registry (homeportal.kz), Aktau akimat (inaktau.kz), Korter / Kapster / Homsters catalogues |
| Listing texts | 28 real (18 Kazakh, 7 mixed, 3 Russian) | public Instagram posts of developers and agents; phones and names replaced with `<phone>`, `<name>` |
| Developer BIN | 1 confirmed | KZhK registry and the open `adata.kz` registry |

A finding that was not in any ready-made data: **Aqbosaga** is listed as unfinished by the akimat, while two catalogues say the building is commissioned. The conflict is recorded in the registry, not hidden. Same for **TaRas**: the akimat lists it as unfinished while Korter says "4 houses delivered", so its status is marked undetermined and it does not get a red risk. Files: `data/registry.csv`, `data/listings.jsonl`, `data/labels_proposed.jsonl`, schemas in `schemas/`.

## Limitations (honestly)

- Only 28 real texts so far; 13 are marked "needs review". Closed platforms (Krisha.kz, WhatsApp) were not touched because their terms forbid it.
- `price_anomaly` and `developer_mismatch` exist in code but are off: no reliable per-district price median and most developer BINs are unknown.
- A Telegram bot is planned, not built.
- Bilingual advice texts are templates; a native speaker should proofread them.
- We did not verify Alem Plus data-handling terms (retention, training on requests); only anonymized texts are sent to the model.

## AI and third-party components

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Sonnet 5.5) | AI development assistant: code, tests, source search and verification, text drafts. Marked in commits with `Co-Authored-By`. Decisions and result checks are the author's. |
| **KazLLM** (Alem Plus, `llm.alem.ai`) | in the product: "second opinion" when finding payment schemes |
| ECC plugin for Claude Code | development rules and skills; not part of the repository |
| Firecrawl (MCP) | data collection: searching and reading public pages |
| Python (stdlib), pytest | runtime and tests |

Keys live only in a local `.env` that is not in git.

*Team zerolatency · AI Hackathon 2026, Aktau.*
