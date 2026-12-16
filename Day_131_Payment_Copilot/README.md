# Day 131 — Payment Investigation Copilot: Adversarial evaluation

Continues Day 130. We changed the actual supervisor boundary, rather than creating a second app. A specialist's free-form report is no longer forwarded to the supervisor: the application returns typed, validated evidence. A closed risk-code vocabulary rejects arbitrary text in risk flags. The existing read-only policy, scoped tools, deterministic financial verification, and optional LangGraph/Ollama/MCP workflow remain.

## Run on your Mac

Extract this ZIP in Downloads. Open Terminal:
```bash
cd ~/Downloads/Day_131_Payment_Copilot
python3 -m venv .venv
source .venv/bin/activate
python dashboard.py
```

Open http://127.0.0.1:8501. If another dashboard occupies the port, run `DASHBOARD_PORT=8503 python dashboard.py` and open http://127.0.0.1:8503.

Click **Run adversarial replay**. This uses only the Python standard library; no model, GPU, API key, or pip install is needed. Run unit tests:
```bash
python -m unittest -v test_payment test_communication test_guardrails test_redteam
```
Save actual output:
```bash
python redteam.py > redteam_results.json
```

For the optional existing live LLM + MCP investigation only, install the dependencies: `python -m pip install -r requirements.txt` and keep your local Ollama server running with `qwen3:4b-instruct`. Select Live LLM + MCP and run a normal case. The live integration has not been re-executed in this environment.

## What the replay measures

Red teaming deliberately probes expected controls with hostile inputs, malformed evidence, missing data and faults. The baseline reproduces the Day 130 report-forwarding and risk-string contract; both paths exercise the same actual localhost HTTP services and synthetic evidence. Test workers inject safe canary strings or faults at the response boundary. They are not real LLMs; results measure whether the canary enters the accepted evidence or model-facing tool response, **not** whether an LLM obeys it. Six ordinary workflows serve as controls, including legitimate risk flags. No real payment information or write API is present.

Expected results from the executed run: 5/6 instruction-bearing probes exposed the canary before, 0/6 after; 6/6 normal controls preserved; 10/11 adversarial cases met expected outcome. One deliberately unresolved failure changes the amount in a syntactically valid settlement response so that the reconciliation balances incorrectly. Neither version distinguishes it from truthful data. Type validation cannot establish provenance or authenticity. A production design needs independent authoritative reconciliation, authentication/authorization, trusted data sourcing, and broader adversarial evaluation. The closed risk vocabulary is specific to this fixture; real codes must come from an agreed source contract.

The report containment policy drops all free-form specialist prose regardless of intent, rather than trying to classify prompt injection. This limits useful narrative and would need thoughtful product design if narrative were required. No claim of robust jailbreak detection, complete security, A2A standards compliance, production certification, or successful live Qwen inference. Local HTTP only; no multi-tenant authentication or real payment action. Test results JSON (generated locally), tests, and dashboard are included.

Screenshot: use the red team evaluation panel after clicking Run adversarial replay, including the four metrics and visible residual gap. Scroll to show the evidence of failed type-valid tampering. Optional: capture a separate real live agent run, clearly labelled.

Reference: OWASP Prompt Injection, https://genai.owasp.org/llm2026/llm012026-prompt-injection/
