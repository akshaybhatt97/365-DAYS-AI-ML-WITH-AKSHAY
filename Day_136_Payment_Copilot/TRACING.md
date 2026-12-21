# Day 134 — Agent Observability and HTTP Tracing

Extends the previous Payment Investigation Copilot with a clean trace explorer. No package installation is required for the offline replay.

## Run
```bash
cd ~/Downloads/Day_135_Payment_Copilot
python3 dashboard.py
```
Open http://127.0.0.1:8501/traces. The trace explorer runs the slow-rail fixture on load. Select another scenario and click **Run trace**. Click a span to inspect its service, HTTP status, duration and parent IDs. Export the trace JSON. The Regression suite tab runs Day 133's actual eval harness; Case investigations opens the previous dashboard including optional Ollama/MCP investigations. Use `DASHBOARD_PORT=8503 python3 dashboard.py` if the port is occupied.

```bash
python3 trace_experiment.py --output trace_results.json
python3 -m unittest -v test_payment test_communication test_guardrails test_redteam test_provenance test_eval_harness test_trace
```

## What was measured
A local trace collector correlates real HTTP client and server spans using the version-00 W3C traceparent header format. The collector uses process-local monotonic timestamps and a shared in-process registry. It is intentionally a lightweight demonstration, not an OpenTelemetry SDK or a production distributed tracing backend. Internal spans cover supervisor delegation, independent verification and final decision routing. The 250 ms slow-rail delay is deliberately injected in the synthetic reference handler. The error fixtures return HTTP 503. Timing excludes starting and stopping local HTTP servers; timing changes per run.

- Five scenarios: normal, settlement mismatch, slow rail, rail outage and risk outage.
- Each generated 22 spans and 8 actual HTTP client requests.
- Slow rail: the payment-rail client call took over 250 ms in the recorded experiment, identifying the injected bottleneck.
- Both service outages returned one failed HTTP call and a review-required final decision.
- Settlement mismatch requires review even when all HTTP calls succeed: business decisions and transport errors are different signals.
- 53 automated regression tests passed, and the 24-case verified application eval continued to pass.

Only operation names, service, IDs, timing, HTTP status and fixed operational outcomes are recorded in spans. JSON exports also contain synthetic evidence, not secrets or real customer data. Source verification is limited to ledger and settlement. Direct local HTTP and process-shared trace collection do not represent deployed service isolation or authentication; do not expose this development dashboard to a network. No real payment movement, real payment rail, production trace backend, or live LLM inference in the trace experiment. Optional LLM/MCP mode from earlier days stays accessible via Case investigations and is not newly verified by the trace experiment. The replay is deterministic apart from actual timings and random IDs.

Reference: W3C Trace Context, https://www.w3.org/TR/trace-context/
