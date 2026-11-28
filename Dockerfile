FROM python:3.12-slim
WORKDIR /app
COPY adal ./adal
COPY data ./data
COPY schemas ./schemas
COPY web ./web
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "adal.predict", "--input", "data/listings.jsonl", "--output", "predictions.jsonl"]
