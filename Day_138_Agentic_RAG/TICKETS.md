# Day 137 · Idempotent review tickets

Run python3 dashboard.py and open http://127.0.0.1:8501. Python 3.10+ suffices for this experiment. If busy, use DASHBOARD_PORT=8503 python3 dashboard.py and open that port. Run python3 tickets.py to print all three scenarios and python3 -m unittest discover for tests.

The dashboard reruns the local mismatch investigation for P003 and passes its review decision to a SQLite ticket tool. Each comparison uses two isolated temporary databases. Rows survive independent connections within a run and are discarded after it. The audit view shows server ticket IDs even when the client misses the confirmation.

Lost confirmations suppresses the first two responses after commit. The caller retries twice. Concurrent calls submits eight tasks to a thread pool with independent connections. Changed payload adds priority on the second call. Reusing a key with different input raises Conflict.

The caller creates a UUID once per intended action in the protected run. A transaction serializes lookup and insert. A unique constraint on scope and key protects the ticket row. A fresh key deliberately models the broken retry policy. Separate intended actions can have different keys for one case.

Scope is fixed for the demo. Real deployments need authenticated scope, durable caller keys across restarts and a retention policy. Only the local review ticket is covered. No external ticketing service, money movement or live LLM. Previous experiments are linked from the header.
Reference https://docs.stripe.com/api/idempotent_requests
