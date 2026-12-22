# Day 136 · Settlement retries

Run python3 dashboard.py from the extracted folder and visit http://127.0.0.1:8501. Python 3.10+ with no external packages for this replay. Set DASHBOARD_PORT=8503 if needed. Run python3 -m unittest discover to test. Regenerate retries.json with python3 retries.py > retries.json.

The supervisor collects fixture evidence once per scenario. Each policy repeats verification with 20 simulated clients using local HTTP reads. Only settlement GET calls count here. The retry reader uses the same call interface as the breaker. To isolate timing, the circuit breaker runs separately on /breaker. No live model, money movement or payment provider is involved.

Each client has its own virtual clock starting at zero. Reads run sequentially and contribute no simulated network latency. No real sleeping or concurrent load testing. The server returns 503 until the clock reaches 100 ms in the recovery scenario. Immediate retries use zero delay. Exponential delays are 50, 100 and 200 ms. Equal jitter samples an integer from half to all of each delay with seed 136. Only 502/503/504 qualify, with four attempts total. Peak counts retries in fixed 10 ms bins excluding the initial call. Calls include initial reads. Recovered counts successful reads after a retry. Review counts decisions flagged for review.

Persistent outage exhausts all budgets. P003 has successful reads and a business mismatch. Both require review. Results depend on fixture timing and seed. The policy is experimental and scoped to this replay.

Reference: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
