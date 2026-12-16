# Day 129 — Payment Copilot: agent-to-agent communication

This lesson adds three localhost HTTP specialist endpoints to Day 128's payment evidence and safety logic. `/card` advertises capabilities; `/tasks` receives correlated requests and returns structured evidence. This is **custom HTTP/JSON inspired by A2A**, not an implementation of the official Agent2Agent protocol.

## Run immediately (Python 3.10+; no external dependencies)

```sh
python -m unittest -v test_payment test_communication
python demo.py P003
```
The default worker is deterministic and accesses synthetic records. The requests are actual loopback HTTP, not mocked HTTP. All three servers run in threads of one process. The case ID and task ID are checked at the receiving supervisor; duplicates are cached in memory. This is not durable or authenticated and is for local demos only.

## Run real LLM-backed workers

Install Ollama and start its server (or use the already running Day 127/128 Colab runtime). Then:

```sh
pip install -r requirements.txt
ollama pull qwen3:4b-instruct
python demo.py P003 --live --mcp
```
`--mcp` uses the Day 128 MCP server and client inside specialist tool invocations; omit it for direct access to fixtures. This starts a LangGraph supervisor and three LangChain agents sharing the same Ollama model; the supervisor delegates via actual HTTP, not a direct function call. A human-review interrupt is emitted for missing or inconsistent evidence. Model inference, LangGraph and MCP integration were not executed in the authoring environment. Use Colab GPU or a local Ollama model that supports tools. No paid API key is required. Do not expose the HTTP servers publicly.

## Screenshot checklist
1. Discovery cards and correlated requests/results from notebook section 2.
2. P003: INR 97,500 expected, INR 97,000 actual, REVIEW_REQUIRED.
3. Fault-injection plot and test output.
4. Optional: actual `--live --mcp` trace with all evidence types, only if the live run succeeds.

References: https://a2a-protocol.org/dev/topics/what-is-a2a/ and https://www.langchain.com/blog/command-a-new-tool-for-multi-agent-architectures-in-langgraph

## Browser dashboard (Mac or Linux)

The dashboard uses Python's standard library, so no Streamlit dependency is needed. It binds only to localhost. From this extracted directory, activate your virtual environment, install requirements for live mode, and start it:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python dashboard.py
```

Open http://127.0.0.1:8501 in your browser. Leave Ollama running in another terminal. Select P003, choose Live LLM + MCP, and click Run investigation. The UI displays recorded events, retrieved evidence, MCP logs, the deterministic decision, and any LangGraph review interrupt. Download the trace JSON if needed. It shows results after completion, not streaming. Fixture mode is explicitly labeled and needs no external packages; it uses actual HTTP and deterministic specialists, not the LLM or MCP. No financial actions can be executed. Only use synthetic data.

The dashboard HTTP endpoints were verified in fixture mode with P001 and P003, and all 17 existing unit tests passed. Browser rendering could not be tested here because the browser blocked localhost navigation. The live model and MCP run must be validated on the user's machine. The updated MCP client sends protocol diagnostic lines to stderr, keeping CLI JSON on stdout. The dashboard also tolerates preceding text logs. Local specialist HTTP timeouts have been increased to 600 seconds for slower machines. If the local model cannot complete all calls, the UI reports missing evidence rather than fabricating results. The case selection, evidence expectations and synthetic data are unchanged.
