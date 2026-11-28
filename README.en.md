<div align="center">

# Adal Baspana · a radar for Aktau new builds

_The service reads open sources by itself, finds new-build ads and shows the specialist which complexes are sold without a permit. Every finding is backed by a verbatim quote._

</div>

> **AI Hackathon 2026 · Aktau · Case 1 "Check a complex before you buy"** (solo, team **zerolatency**). The customer had no data to give us: neither the akimat nor the catalogues have any. So we built it ourselves: a registry of Aktau complexes with a source for every record, 28 real posts in Kazakh and Russian, and a radar that does the specialist's manual social-media monitoring.

<div align="center">

![Hackathon](https://img.shields.io/badge/AI%20Hackathon-2026%20%C2%B7%20Aktau-8b6cff?style=for-the-badge)
![Case](https://img.shields.io/badge/Case%201-Adal%20Baspana-5b3df0?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-stdlib%20only-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-make%20predict-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![KazLLM](https://img.shields.io/badge/KazLLM-Alem%20Plus-ff6b6b?style=for-the-badge)
![Claude](https://img.shields.io/badge/Built%20with-Claude%20Code-D97757?style=for-the-badge&logo=anthropic&logoColor=white)

![Tests](https://img.shields.io/badge/tests-34%20passed-1b7f4b?style=for-the-badge)
![Real data](https://img.shields.io/badge/real%20data-no%20synthetic-4cd6a0?style=for-the-badge)
![Registry](https://img.shields.io/badge/registry-18%20complexes-0b5fff?style=for-the-badge)
![Posts](https://img.shields.io/badge/real%20posts-28%20%C2%B7%2089%25%20KK-ffb454?style=for-the-badge)
![Verifier](https://img.shields.io/badge/verifier-precision%200.11%20%E2%86%92%201.00-8b6cff?style=for-the-badge)
![arXiv](https://img.shields.io/badge/R%26D-9%20papers%20%2B%20RU%20case-B31B1B?style=for-the-badge&logo=arxiv&logoColor=white)

![Telegram](https://img.shields.io/badge/source-Telegram%20gov%20channel-26A5E4?style=flat-square&logo=telegram&logoColor=white)
![Instagram](https://img.shields.io/badge/source-Instagram%20public%20posts-E4405F?style=flat-square&logo=instagram&logoColor=white)
![Korter](https://img.shields.io/badge/source-Korter%20catalogue-5f6b66?style=flat-square)
![robots](https://img.shields.io/badge/robots.txt-respected-1b7f4b?style=flat-square)
![Mermaid](https://img.shields.io/badge/diagrams-Mermaid-FF3670?style=flat-square&logo=mermaid&logoColor=white)

[**🛰 Radar**](#-monitoring-radar) · [**🏗 Architecture**](#-architecture) · [**🔬 R&D**](#-rd-and-sources-of-ideas) · [**📊 Results**](#-measured-results) · [**🗂 Data**](#-data) · [**🚀 Run**](#-run) · [**📝 SUBMISSION**](SUBMISSION.md)

[🇷🇺 Русский](README.md) · [🇰🇿 Қазақша](README.kk.md) · **🇬🇧 English**

</div>

---

## 💡 In short

A specialist at the city planning department has to monitor social media by hand: on 13 October 2026 the Aktau akimat said that ads for ЖК Park Side were "found by monitoring social networks" and that the work would continue. **Adal Baspana automates exactly that.**

1. The **radar** crawls open sources (Korter catalogue, the official Mangystau public-communication Telegram channel, public Instagram posts) and builds a feed.
2. Each record is **matched to the Aktau registry** (Russian, Kazakh and Latin spellings, record validity dates).
3. It finds **risky payment schemes** (booking, installments straight from the developer, preliminary contract) and quotes them **verbatim**.
4. **Risk is computed by legal rules**, not by the model, and a priority says what to check first.
5. The specialist gets cards with the complex photo and a source link, filters and an Excel export; the buyer gets a one-second check of any text.

### 🎯 Case criteria → evidence

| Criterion | Points | Evidence |
|---|---|---|
| Task solved | 25 | Flag taxonomy and risk ladder from the brief: [`adal/risk.py`](adal/risk.py), appendix examples covered by [`tests/`](tests/); output strictly per [`schemas/prediction.schema.json`](schemas/prediction.schema.json); the radar finds and ranks objects by itself |
| Technical quality | 25 | Standard library only, 34 tests, Dockerfile, `make predict`; the crawler respects `robots.txt`; two-level verification of model output |
| Use of AI | 20 | KazLLM as a second reader; Claude Code as a development assistant; **we measured where the model is weak and fixed it** ([results](#-measured-results)) |
| Applicability and scale | 15 | Removes a real routine of the department; sources plug in via [`adal/monitor.py`](adal/monitor.py); the same rules work for any region once the registry is swapped |
| Presentation | 15 | RU/ҚАЗ site with radar and live feed, trilingual README, diagrams |

---

## 🛰 Monitoring radar

```mermaid
flowchart LR
    subgraph S[Open sources]
      K[Korter catalogue<br/>complex pages, photos, developer, stage]
      T[Telegram: Mangystau public<br/>communication center]
      I[Instagram: public posts<br/>of developers and agents]
    end
    S -->|1 request/second<br/>robots.txt| P[Parse pages → text]
    P --> C[check:<br/>registry + payment schemes + risk]
    C --> F[(Feed<br/>priorities)]
    F --> U[Site: cards, filters,<br/>Excel export]
```

| Source | How we read it | What we get |
|---|---|---|
| **Korter** (Aktau new-build catalogue) | automatically, public pages | complex, developer, build stage, installment availability, photo |
| **Telegram channel of the Mangystau communication center** | automatically, `t.me/s/` | official messages about shareholders and complexes |
| **Instagram** | public posts, collected by hand and anonymized | developers' ad texts |
| Krisha.kz, OLX, WhatsApp | **not read**: closed to robots or forbidden by terms | |

A complex gets the **"check first"** priority when it is under construction, sells with an unprotected scheme, and either is confirmed to have no permit or is absent from objects that hold a guarantee or permit. Absence from the registry is treated as a reason to check, not as proof of a violation.

---

## 🏗 Architecture

> **The language model proposes, code decides.** The model cannot invent a risk: every claim is verified by a program.

```mermaid
flowchart LR
    A[Text<br/>ru · kk · mixed] --> B[Match complex<br/>ru/kk/latin → registry record]
    A --> C[Payment schemes<br/>rules + KazLLM]
    C --> D{Check 1<br/>quote verbatim<br/>in the text?}
    D -->|no| X[Discard]
    D -->|yes| E{Check 2<br/>quote has words<br/>of this scheme?}
    E -->|no| X
    E -->|yes| F[Risk ladder<br/>from the law]
    B --> F
    R[(Aktau registry<br/>source · date)] --> B
    F --> G[Risk + evidence<br/>advice in ru and kk]
```

**Risk is computed by the deterministic ladder from the brief** (`adal/risk.py`): red, yellow, green, "insufficient data", "completed". The registry is date-aware: a 2025 post cannot be judged by a record dated September 2026. When sources disagree (Aqbosaga, TaRas) the complex gets an "undetermined" status and a warning instead of a confident verdict.

---

## 🔬 R&D and sources of ideas

| Source | What it showed | How we used it |
|---|---|---|
| [Verifiable by Construction](https://arxiv.org/abs/2609.15964) (arXiv, 2026) | Models attach verbatim quotes to almost every claim but fully substantiate only part (best case: 98.0% quoted, 37.1% substantiated) | Two checks instead of one: the quote is in the text **and** contains the scheme's vocabulary |
| [Show Your Work](https://pmc.ncbi.nlm.nih.gov/articles/PMC13252682/) (Cureus, 2026) | Substring-checked quotes give an audit trail, yet only 48–79% are semantically supported | Independent confirmation of our measurement: a substring check is not enough |
| [Traceable by Design](https://arxiv.org/abs/2605.30995) (arXiv, 2026) | LLM pipeline and dashboard for regulatory submissions, every extraction tied to a quote | Template for our specialist feed: each record traces back to its source |
| [GopherCite](https://arxiv.org/abs/2203.11147) (DeepMind, 2022) | A model with verified quotes that abstains when unsure | We return "insufficient data" instead of guessing |
| [Regtech for tax authorities on Instagram](https://arxiv.org/abs/2007.13525) (2020) | A tool helps a regulator find suspicious Instagram posts | Confirms the setting: social-media monitoring as an agency tool; theirs is multimodal, ours is text so far |
| [Sherkala-Chat](https://arxiv.org/abs/2503.01493), [KazMMLU](https://arxiv.org/abs/2502.12829), [Left Behind](https://arxiv.org/abs/2603.21036) | Kazakh remains low-resource: models are clearly weaker, a 13.8–16.7 pp gap | Explains KazLLM's weakness in our test and why rules plus verification are the base |
| [FADAML](https://arxiv.org/abs/2501.10848) (Vietnam, 2025) | Fake real-estate ad detection from text and photos, 91.5% accuracy | Contrast: they detect "fake" without a source of truth; we check against a registry and quote |
| **Neighbour's experience: Russia, [EISZhS "наш.дом.рф"](https://наш.дом.рф/)** | A unified open housing-construction system and a public [registry of problem objects](https://наш.дом.рф/сервисы/каталог-новостроек/список-проблемных-объектов) with search | "Open registry first": here `homeportal.kz` plays that role; we add an ad-monitoring layer on top |

---

## 📊 Measured results

We tested whether the model finds payment schemes in 28 real texts. Labels are preliminary (set by the author and cross-checked against the registry), so the numbers show direction.

![Metrics](docs/metrics.svg)

| Variant | Precision | Recall |
|---|---|---|
| KazLLM as is | 0.11 | 0.33 |
| KazLLM + two checks | **1.00** | 0.22 |
| Rules on the same data | 1.00 | 1.00 |

- KazLLM (8B parameters) is often wrong: 24 false positives on 28 texts.
- Check 1 dropped 21 fabricated quotes; check 2 removed the remaining false positives: **precision 0.11 → 1.00**. The price: recall 0.22, so rules are the backbone and the model is a safety net.
- The rules' score is **not an independent evaluation**: they were written from the same texts.

---

## 🗂 Data

The organizers provided no data, so everything comes from open sources. No synthetic data.

| What | Size | Sources |
|---|---|---|
| Aktau complex registry | 18 complexes | Mangystau construction department notices of 2026-09-02 ([1](https://www.gov.kz/org/mangystau-str/press/news/details/1284582?lang=ru), [2](https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru)), KZhK registry (homeportal.kz), Aktau akimat, catalogues |
| Listing texts | 28 real (18 Kazakh, 7 mixed, 3 Russian) | public Instagram posts; phones and names replaced with `<phone>`, `<name>` |
| Radar feed | generated by scanning | Korter, Telegram channel, public posts |

Findings that were in no ready-made data: **Aqbosaga** is listed as unfinished by the akimat while two catalogues say it is commissioned; **TaRas**: the akimat says unfinished, Korter says "4 houses delivered". Both conflicts are recorded, not hidden.

---

## 👥 Team

| Role | Who |
|---|---|
| Team | **zerolatency**: solo participant, Aktau |
| Product, data, decisions | project author |
| AI development assistant | **Claude Code** (Anthropic, Claude Sonnet 5.5): code, tests, source search and verification, text drafts. Marked in commits with `Co-Authored-By`. Decisions and result checks are the author's |

---

## ⚠️ Limitations

- 28 real texts, 15 of them marked "needs review". Closed platforms (Krisha.kz, OLX, WhatsApp) are not read.
- `price_anomaly` and `developer_mismatch` exist in code but are off: no reliable per-district price median and most developer BINs are unknown.
- Instagram is collected by hand, not by robot: feeds are behind a login.
- The radar covers three sources; more (developer channels) needs channel names.
- Bilingual advice texts are templates; a native speaker should proofread the Kazakh.
- Alem Plus data-handling terms were not verified; only anonymized text is sent to the model.
- A Telegram bot is planned, not built.

## 🤖 AI and third-party components

| Component | Role |
|---|---|
| **Claude Code** (Anthropic, Claude Sonnet 5.5) | AI development assistant |
| **KazLLM** (Alem Plus, `llm.alem.ai`) | in the product: an optional "second reader", off by default; weaker than rules in our test |
| ECC plugin for Claude Code | development rules; not part of the repo |
| Firecrawl (MCP) | data collection: searching and reading public pages |
| Python (stdlib), pytest | runtime and tests |

Keys live only in a local `.env` that is not in git.

## 🚀 Run

```bash
git clone <repo> && cd hack-13240e65-zerolatency
python3 -m adal.web            # site: http://127.0.0.1:8000, "Run scan" button
python3 -m adal.predict --input data/listings.jsonl --output predictions.jsonl
python3 -m pytest -q           # 34 tests
make predict                   # the same in clean Docker
```

No dependencies. A KazLLM key is only needed for the optional `--llm` mode and lives in `.env` (`KAZLLM_API_KEY=...`).

<div align="center">

_zerolatency · AI Hackathon 2026, Aktau_

</div>
