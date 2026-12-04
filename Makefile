INPUT  ?= data/listings_val.jsonl
OUTPUT ?= predictions_val.jsonl
# The *_eval files are the real registry and prices plus the teaching rows DEMO-* that the synthetic listings refer to.
# For a jury's own data: make predict INPUT=... REGISTRY=... PRICES=...
REGISTRY ?= data/registry_eval.csv
PRICES ?= data/market_prices_eval.csv

.PHONY: predict predict-llm predict-local test eval eval-llm dataset serve validate

# Clean-container run required by the brief: no network, no key, rules only.
predict:
	docker build -t adal-baspana .
	docker run --rm --network none -v "$(CURDIR)":/work -w /work adal-baspana \
		python -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)

# Rules + AlemLLM hybrid in the same container; the key is read from .env on this machine and never copied into the image.
predict-llm:
	docker build -t adal-baspana .
	docker run --rm --env-file .env -v "$(CURDIR)":/work -w /work adal-baspana \
		python -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT) --llm

predict-local:
	python3 -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)

test:
	python3 -m pytest -q

# The brief's metrics on the frozen validation split: keyword baseline vs rules (vs rules + LLM).
eval:
	python3 -m adal.metrics_tz --split val

eval-llm:
	python3 -m adal.metrics_tz --split val --llm

dataset:
	python3 tools/build_dataset.py

serve:
	python3 -m adal.web

validate:
	python3 -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)
	python3 -m adal validate --listings $(INPUT) --predictions $(OUTPUT) --registry $(REGISTRY)
