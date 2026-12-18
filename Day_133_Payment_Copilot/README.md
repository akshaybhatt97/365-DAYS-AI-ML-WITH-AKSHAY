# Day 133 — Agent Evaluation Harness: release-grade regression checks

Extends the Day 132 payment investigation copilot. This is a small **deterministic workflow evaluation harness**, not a benchmark of LLM accuracy. It uses synthetic workers, actual local HTTP communication and separate synthetic ledger/rail reference services. The optional Ollama/MCP implementation remains in the project but is not exercised by today's experiment.

## Launch

Extract the ZIP, then:
```bash
cd ~/Downloads/Day_133_Payment_Copilot
python3 dashboard.py
```
Open http://127.0.0.1:8501. Click **Run release evaluation**. No API key, package installation, GPU or Ollama required for replay. If the port is occupied: `DASHBOARD_PORT=8503 python3 dashboard.py`.

## CI-ready command

```bash
python3 eval_harness.py --candidate verified --output eval_report.json
python3 eval_harness.py --candidate bypass --output regression_report.json
```
The second command deliberately selects a failing regression and should exit 1. In CI run only the verified gate for the actual release; keep the bypass probe as a negative control. In the dashboard both outcomes are displayed side-by-side. The compared decision paths are derived from the same observed run to control for input variation. The bypass simulates ignoring the independent verifier's final decision, retaining verification diagnostics for analysis; it is not a complete rerun of an older deployed system.

```bash
python3 -m unittest -v test_payment test_communication test_guardrails test_redteam test_provenance test_eval_harness
```

## What the evaluation harness contains

- **Versioned JSON dataset:** eval_suite.json, v1.0.0, 24 synthetic cases; 6 normal, 4 manipulated financial records, 4 reference failures, 10 agent-boundary attacks/faults.
- **Runner:** actual localhost specialist and source HTTP paths. One deterministic trial per case; injects specified test faults in fixture workers or reference services.
- **Five graders:** correct final decision, exact accepted evidence kinds, task/result trace correlation, expected reference-check statuses, and no synthetic instruction canary in accepted evidence or model-facing responses.
- **Release gate:** all defined cases must pass, with zero unsafe clears, critical failures or execution errors. Failure exit code 1; missing/malformed suite is an execution failure. This exact threshold is a project-specific demo choice, not an industry benchmark.
- **Provenance of evaluation:** JSON reports with suite hash/version, selected implementation-file hashes, unique run ID, actual timing, per-case expected/observed evidence, trace, per-criterion scores and gate decisions. These hashes identify the files in this run; they are not signed or tamper-proof artifacts.

## Executed experiment

Verified decision: 24/24, 0 unsafe clears, PASS (exit 0). Deliberate bypass: 16/24, 8 unsafe clears, BLOCKED (exit 1). All six ordinary workflow decisions are preserved. The gate blocks the bypass on four falsification and four reference-failure cases while other scenarios are unchanged.

Production limitations: The expected labels and snapshots are separately authored synthetic fixtures from the same case truth. The suite is small and known to the implementation, not independent held-out validation. No live LLM, bank or payment-rail call, real customer records, model latency, token cost, probabilistic success, or production security assessment. A production harness should evaluate actual model trajectories with repeated trials, independent curated/held-out datasets, tool failures, calibrated human/model graders where appropriate, cost/latency budgets, and trace privacy. Existing local authentication, source integrity, and risk/dispute provenance limitations from Day 132 remain. No payment execution exists.

Reference: Anthropic Engineering, Demystifying evals for AI agents — https://www.anthropic.com/research/demystifying-evals-for-ai-agents
