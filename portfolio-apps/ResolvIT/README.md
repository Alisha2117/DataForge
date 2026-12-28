# ResolvIT — Intelligent IT service desk

A runnable Python portfolio prototype for structured incident management. Requesters create tickets; agents and admins triage, assign and resolve them. A TF-IDF / multinomial Naive Bayes pipeline suggests one of four incident categories from a 24-example synthetic training corpus. Agents can override its suggestion. The dashboard calculates active tickets, category distribution and SLA breaches.

## Run locally

Requires Python 3.11+.
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://localhost:8000 and API docs at http://localhost:8000/docs.
Demo accounts: requester, agent, admin. Password: `demo-pass-2027`. Set DEMO_PASSWORD before first database initialization to alter it. SQLite persists to app.db; set DB_PATH for a separate database. For PostgreSQL, run `docker compose up --build` (uses a local demo password and localhost binding).

## Architecture

Browser → FastAPI routes → role/session checks → parameterized SQL adapter → SQLite or PostgreSQL.
`app/classifier.py` trains the classifier at startup. Sessions store hashes of randomly generated tokens with an eight-hour expiry; PBKDF2 salts are generated per user. Ticket deadlines are computed from priority (2/8/24/72 hours); completed tickets use their resolution timestamp when evaluating breaches. Each update appends an audit event.

## Testing

```bash
python -m unittest discover -v
node --check web/main.js
```
Tests cover auth, validation, access control, classification, transitions, audit history, SLA metrics and the web entrypoint.

## Demo workflow
1. Log in as requester, submit a ticket with a description.
2. Sign out and log in as agent; inspect the suggested category, assign and mark in progress.
3. Resolve the ticket and inspect the audit trail.

The DataForge browser demo is a client-only simulation using keyword classification and local storage. The full backend is the implementation described above. No real user data; demonstration credentials and simplified roles are not suitable for production. Model probabilities are not calibrated, and the synthetic corpus does not establish real-world accuracy. PostgreSQL and Docker configuration are provided but need environment-specific integration verification.
