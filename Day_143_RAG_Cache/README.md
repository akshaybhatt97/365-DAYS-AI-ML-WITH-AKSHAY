# Day 143 | Can a cached answer outlive permission?

Unzip, open Terminal inside Day_143_RAG_Cache and run `bash run.sh`. Python 3.12 with SQLite FTS5 is recommended. The launcher installs LangGraph in .venv and opens http://127.0.0.1:8543. Press Ctrl+C to stop.

## Replay the experiment

Open Request replay with Access revoked. Two LangGraph workflows each cache the same authorized verbatim policy excerpt at second zero. At 60 seconds the test revokes the individual user's grant for that document. At 90 seconds the same analyst asks again. Both find an unexpired entry. The expiry-only control returns it internally. The checked path evicts it and withholds the answer. The UI and JSON report include decision metadata only.

Change the scenario to Policy revised. The checked path discards v1, runs the scoped BM25 search again and returns v2. The expiration control repeats at exactly 300 seconds. At this boundary both paths must retrieve again. The other conditions cover unchanged access, a deleted source and an unavailable authorization check. The clock is simulated. No sleeps or live permissions are required.

## Reproduction

- Run `.venv/bin/python -m unittest -v` for the seven tests.
- Run `.venv/bin/python experiment.py` to regenerate results.json with 5 questions × 6 conditions. The dashboard executes the experiment afresh. These are deliberately constructed cases, not a production failure rate.
- retrieval.py reuses the Day 142 SQLite index and scoped retrieval helpers. experiment.py owns the graph, cache and authorization fixtures. dashboard.py serves only local requests. The baseline intentionally skips checks on unexpired hits. Do not use it to serve sensitive data.

Both caches are exact matches for tenant, analyst ID, role and fixed question ID. A per-document grant can change without changing those keys. The checked path validates access and source revision before reuse and checks them again at release. This read-only demonstration uses synthetic documents, one local identity and a single source per answer. It uses no LLM, live identity service or real payment system. It does not test distributed invalidation, simultaneous revocation during delivery, chat history or material already downloaded. A multi-source implementation needs to track and check every dependency.

## Reading

- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
