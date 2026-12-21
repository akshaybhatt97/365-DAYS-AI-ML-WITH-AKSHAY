# Day 135 · Circuit breakers for payment verification
Unzip, open the folder in Terminal and run python3 dashboard.py (Python 3.10+). Open http://127.0.0.1:8501. No pip installs or credentials needed for this replay. For an occupied port use DASHBOARD_PORT=8503 python3 dashboard.py and open the same address on port 8503.

Each scenario runs two independent passes over the same synthetic evidence. Local HTTP servers supply the ledger and settlement references. The settlement breaker alone counts consecutive 5xx or network failures. After three it opens for eight simulated seconds. Attempts arrive one virtual second apart. The next eligible request is the single half-open probe. A successful read closes the circuit, a failed probe reopens it. An unavailable or skipped reference always requires review. A business mismatch after a valid read leaves the breaker closed.

Recovery uses ten unavailable ticks then two healthy ticks. Ongoing outage tests a failed probe. Mismatch uses P003 with healthy services. Timings and thresholds are illustrative. Counts refer only to settlement reference requests. Each run starts fresh. This optional process-local policy is scoped to the resilience replay, with no live LLM, payment processing, distributed state or production connection. Trace explorer and case investigations retain their earlier behavior.
 
Run python3 -m unittest discover for tests. Run python3 resilience.py > resilience.json to regenerate the included results. See TRACING.md for the earlier trace experiment, now under /traces.
