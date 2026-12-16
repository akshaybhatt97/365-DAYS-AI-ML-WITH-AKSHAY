# Day 130 — Payment Investigation Copilot: Agent Guardrails

An incremental extension of Day 129. Keep Ollama running locally with `qwen3:4b-instruct` installed. Synthetic payment data only; no funds can be moved. Custom HTTP messaging, not official A2A compliance.

## Run on macOS

Extract `Day_130_Payment_Copilot.zip` in Downloads. Open a new terminal:

```bash
cd ~/Downloads/Day_130_Payment_Copilot
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_payment test_communication test_guardrails
python dashboard.py
```

Open http://127.0.0.1:8501. If Day 129 still occupies that port, stop its dashboard with Ctrl+C or use `DASHBOARD_PORT=8502 python dashboard.py` and open port 8502. Keep the Ollama server running. No OpenAI key or Colab required.

## Demonstration

1. Click **Run policy tests**. Ten direct policy probes: three valid reads, seven rejected requests/results. The backend reads column shows whether the source was contacted. Invalid evidence is rejected *after* a read; other denials occur before the source is contacted.
2. Select P003 and Live LLM + MCP, then Run investigation. The specialist agents use the same guarded tool boundary. Inspect Runtime guardrail audit, the HTTP communication trace, MCP logs, and financial decision. A successful complete run has all four evidence types, a ₹500 discrepancy, and a human-review interrupt. These are expected, not prefilled results.
3. Optionally use P001 to demonstrate no issue flagged. Offline fixture mode exercises HTTP and the guardrail layer without LLM or MCP.
4. Capture the policy lab and live audit, and download actual trace JSON. The policy lab is independent of the live run; it does not claim Qwen generated the test calls.

## Architecture and limitations

`guardrails.py` contains a role allowlist, trusted case scope, zero-argument contract, per-specialist maximum of four read attempts, strict evidence schemas, and audit events. The live worker wraps its actual MCP/direct reads with this layer. A blocked tool read marks the specialist result invalid even if the model later recovers; the supervisor rejects malformed evidence and the deterministic financial gate fails closed. The HTTP service binds tasks to the selected case in the demo. Existing LangGraph human-review interrupt is retained; no payment execution or resume UI exists. Tool schemas already restrict what the model sees; the direct probes exercise policy checks that may never be reached by normal model-generated requests. Unknown tool names and malformed LangChain arguments can be rejected by the framework before the wrapper, and are not necessarily represented in its audit. The runtime audit is local diagnostic logging, not tamper-proof. No authentication or multi-tenant authorization; localhost only. No prompt injection detection, sensitive data redaction or comprehensive security guarantee. Human-review state is in-memory and not durable after subprocess exit.

Verified in the build environment: 25 Python tests pass (17 previous + 8 new); 10/10 direct probes match expectations; fixture dashboard returns four allowed audit events for P003. Live Qwen/MCP inference and browser layout must be checked locally. `guardrail_results.json` contains actual direct test results.

References: OWASP Excessive Agency (https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) and Tool Misuse and Exploitation (https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/).
