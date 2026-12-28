# FinGuard — Transaction monitoring & anomaly detection

A Python portfolio prototype that processes synthetic financial transactions and surfaces explainable risk indicators for review. A deterministic rule score combines amount, transaction velocity, cross-border activity and new device signals with an Isolation Forest trained on 1,200 synthetic normal transactions. It starts with 80 simulated transactions, aggregated risk metrics and a review queue.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```
Open http://localhost:8001 and http://localhost:8001/docs.
SQLite persists to app.db. To use PostgreSQL locally, run `docker compose up --build` then open http://localhost:8000 (change port mapping if ResolvIT is running).

## Architecture / workflow
Browser → FastAPI + Pydantic validation → risk engine → SQL persistence → review log and CSV export.
The model flags unusual feature combinations; its output adds 25 points to a rule score capped at 100. High (65+) and Medium (30–64) alerts can be cleared or escalated once, with a recorded review note. Low alerts require no review. These demonstration thresholds are not calibrated fraud probabilities.

Try a normal INR 1,000 payment, then a large rapid cross-border payment with a new device. Compare the reasons, filter the queue, review an alert and export a CSV (compatible with Excel or Power BI).

## Tests
```bash
python -m unittest discover -v
node --check web/main.js
```
Tests cover scoring, validation, persistence, review transitions, history, metrics, export and web serving.

The DataForge browser demo is a rules-only, client-side simulation; the full FastAPI application runs the Isolation Forest. No real bank data or live financial systems are involved. This is not production fraud screening; model performance has not been established on real labeled data. PostgreSQL and Docker configuration are included but require environment-specific verification.
