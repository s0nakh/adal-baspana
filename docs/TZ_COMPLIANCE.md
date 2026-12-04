# Соответствие ТЗ кейса 1 «Проверка ЖК перед покупкой»

Каждая строка: требование брифа → где лежит доказательство → как проверить самому. Статусы: ✅ выполнено, 🟡 выполнено частично (что именно не закрыто, написано в строке).

## Раздел 4. Таксономия и правила

| Требование | Доказательство | Проверка | Статус |
|---|---|---|---|
| 9 признаков, 5 уровней риска, порядок уровней | [`adal/risk.py`](../adal/risk.py), [`adal/pipeline.py`](../adal/pipeline.py) | `python3 -m pytest -q tests/test_brief_cases.py tests/test_risk_appendix_a.py` | ✅ |
| ДДУ/ҮҚШ не схема; первый взнос сам по себе не схема; упоминание или отрицание не предложение (4.1) | [`tests/test_brief_cases.py`](../tests/test_brief_cases.py), параметры `test_mentions_negations_and_legal_contracts_are_not_schemes` | то же | ✅ |
| `confirmed_absent` только по прямому подтверждению компетентного источника, иначе `unknown` | `source_ref` и `document_ref` в [`data/registry.csv`](../data/registry.csv) | `python3 -m adal validate ...` (см. ниже) | ✅ |

## Раздел 5. Вход и выход

| Требование | Доказательство | Проверка | Статус |
|---|---|---|---|
| `listings_train.jsonl`, `listings_val.jsonl` с полями 5.1 | [`data/`](../data/), схема [`schemas/listing.schema.json`](../schemas/listing.schema.json) | `make validate` | ✅ |
| `registry.csv` с версиями `valid_from`/`valid_to`, `source_ref` с датой обращения | [`data/registry.csv`](../data/registry.csv) | `make validate` | ✅ |
| `market_prices.csv`: район, месяц, медиана, период, число наблюдений, метод | [`data/market_prices.csv`](../data/market_prices.csv) | открыть файл | ✅ город Актау помесячно (Бюро национальной статистики) и 10 микрорайонов (`AKTAU-MKR-…`, медиана стартовых цен застройщиков по 3–6 ЖК из каталогов kapster.kz и korter.kz, 04.12.2026, исходные 67 цен в [`data/sources/newbuild_prices_aktau.csv`](../data/sources/newbuild_prices_aktau.csv), пересчёт `tools/build_district_prices.py`); микрорайон объявления берётся из `district_id` или из адреса ЖК в реестре, без строк в 12-месячном окне — город ([`tests/test_district_prices.py`](../tests/test_district_prices.py)) |
| CLI `adal check ... --out predictions_val.jsonl`, все поля 5.2, `price_kind` | [`adal/__main__.py`](../adal/__main__.py), [`schemas/prediction.schema.json`](../schemas/prediction.schema.json), [`data/predictions_val.jsonl`](../data/predictions_val.jsonl) | `make predict-local` | ✅ |
| Учебный пример DEMO-01 даёт ровно ожидаемый ответ | `test_demo_01_matches_the_brief_example` | `pytest -q tests/test_brief_cases.py` | ✅ |
| Каждая цитата — точная подстрока; своя проверка `validate` | `python3 -m adal validate` | `make validate` | ✅ |
| Советы RU и KK, 3–5 конкретных вопросов; для `insufficient_data` названо недостающее | `advice_ru`, `advice_kk` в [`data/predictions_val.jsonl`](../data/predictions_val.jsonl): 75 советов по 5 вопросов, 12 по 3 | открыть файл | ✅ |

## Раздел 6. Данные

| Требование | Доказательство | Статус |
|---|---|---|
| Реестр из официальных источников, ссылка и дата обращения в каждой записи | [`data/registry.csv`](../data/registry.csv): сообщения Управления строительства от 02.09.2026, акимат Актау, портал КЖК | ✅ |
| ≥150 размеченных объявлений | 162: 55 настоящих публичных постов + 107 синтетических (`source = "synthetic"`), [`docs/val_freeze.json`](val_freeze.json) | ✅ |
| ≥30% на казахском или смешанном | 45,7% (74 из 162) | ✅ |
| Каждый уровень риска и каждый признак ≥3 примеров | счётчики в [`docs/val_freeze.json`](val_freeze.json): минимум по уровню 12 (green), по признаку 8 | ✅ |
| Валидация ≥50, зафиксирована до замеров, не используется для подбора | 87 объявлений; SHA-256 файлов валидации в [`docs/val_freeze.json`](val_freeze.json) записан коммитом `d62543f` до изменения правил | ✅ |
| Доля синтетики и метрики по реальным и синтетическим отдельно | [`docs/metrics_val.json`](metrics_val.json), части `real` и `synthetic` | ✅ |
| Анонимизация `<phone>`, `<name>`, `<url>` | [`data/listings_train.jsonl`](../data/listings_train.jsonl), [`data/listings_val.jsonl`](../data/listings_val.jsonl) | ✅ |
| Описание разметки, спорные случаи | README, раздел «Данные и разметка»; поля `label_note`, `needs_review` в `data/labels_*.jsonl` | ✅ |
| Внешнему AI-провайдеру тексты только через API на условиях без обучения; провайдер и условия в README | Alem Plus через API; тексты в наборе уже обезличены, а перед отправкой код ещё раз заменяет телефоны, e-mail, номера карт и ИИН ([`adal/privacy.py`](../adal/privacy.py)) | ✅ Alem Plus условий хранения не публикует (проверено 04.12.2026), поэтому требование закрыто без опоры на них: в `make predict` тексты в модель не уходят, гибрид включается только явно (`make predict-llm`) и получает обезличенный текст; модель открыта (Apache-2.0, [astanahub/alemllm](https://huggingface.co/astanahub/alemllm)), и при внедрении её можно развернуть в госконтуре, сменив только `ALEM_URL` |

## Раздел 7. Требования к проекту

| № | Требование | Доказательство | Статус |
|---|---|---|---|
| 1 | `make predict` в чистом Docker, 600 объявлений ≤30 мин | [`Makefile`](../Makefile), [`Dockerfile`](../Dockerfile): контейнер без сети и без ключа | ✅ |
| 2 | Выход по разделу 5 | `make validate` | ✅ |
| 3 | Данные по разделу 6, реестр с источниками | см. раздел 6 выше | ✅ |
| 4 | README: что сделано, запуск, источники, метрики на валидации, **стоимость LLM на 1 000 объявлений**, модели и лицензии, ограничения с примером ошибки | README; стоимость: [`tools/llm_cost.py`](../tools/llm_cost.py) → [`docs/llm_cost_val.json`](llm_cost_val.json) | ✅ |
| 5 | Интерфейс покупателя, таблица специалиста, презентация, демо-видео | [живая версия](https://adal-baspana-zerolatency.netlify.app), [кабинет](https://adal-baspana-zerolatency.netlify.app/specialist), бот [@abaspanabot](https://t.me/abaspanabot), видео и слайды по ссылкам в README | ✅ |

## Раздел 9. Желаемые направления

| Направление | Доказательство | Статус |
|---|---|---|
| Кириллица, казахские буквы, латиница, транслит | `compact()` в [`adal/match.py`](../adal/match.py); транслит `bron`, `zadatok`, `rassrochk` в [`adal/extract.py`](../adal/extract.py) | ✅ |
| Гибрид правил и LLM; LLM ловит перефразирования | `extract()` в [`adal/extract.py`](../adal/extract.py): флаг модели принимается только с дословной цитатой без отрицания; на валидации recall(red) 0,966 → 1,000 при FPR(red) 0 | ✅ |
| Что запросить у продавца, если реквизитов не хватает | `advice_ru` / `advice_kk` | ✅ |
| Сравнение с собственным базовым вариантом на ключевых словах на той же валидации | движок `keyword_baseline` в [`adal/metrics_tz.py`](../adal/metrics_tz.py) | ✅ |

## Раздел 10. Метрики на собственной валидации

`make eval` (правила) и `make eval-llm` (правила + AlemLLM, нужен ключ в `.env`) пишут [`docs/metrics_val.json`](metrics_val.json): точность сопоставления, recall(red), FPR(red), macro-F1 по 9 признакам, взвешенный F1 риска по формуле брифа, отдельно для всех, настоящих, синтетических и казахских/смешанных текстов. ✅

## Приложение А. Контрольные случаи

Все семь случаев и DEMO-01 прогоняются через весь конвейер на учебных записях реестра DEMO-C1…C6 и районе DEMO-D1 (медиана 400 000 ₸/м²): [`tests/test_brief_cases.py`](../tests/test_brief_cases.py). Учебные записи лежат только в `data/registry_eval.csv` и `data/market_prices_eval.csv`; сайт и бот работают на настоящем реестре. ✅
