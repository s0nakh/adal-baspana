FROM python:3.12-slim
WORKDIR /app
COPY adal ./adal
COPY data ./data
COPY schemas ./schemas
COPY web ./web
COPY docs/act_signing_key.pub ./docs/act_signing_key.pub
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "adal", "check", "--listings", "data/listings_val.jsonl", "--registry", "data/registry_eval.csv", "--prices", "data/market_prices_eval.csv", "--out", "predictions_val.jsonl"]
