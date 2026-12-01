INPUT  ?= data/listings_val.jsonl
OUTPUT ?= predictions_val.jsonl
REGISTRY ?= data/registry.csv
PRICES ?= data/market_prices.csv

.PHONY: predict predict-local test eval serve validate

# Clean-container run required by the brief: no network, no key, rules only.
predict:
	docker build -t adal-baspana .
	docker run --rm --network none -v "$(CURDIR)":/work -w /work adal-baspana \
		python -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)

predict-local:
	python3 -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)

test:
	python3 -m pytest -q

eval:
	python3 -m adal.evaluate

serve:
	python3 -m adal.web

validate:
	python3 -m adal check --listings $(INPUT) --registry $(REGISTRY) --prices $(PRICES) --out $(OUTPUT)
	python3 -m adal validate --listings $(INPUT) --predictions $(OUTPUT)
