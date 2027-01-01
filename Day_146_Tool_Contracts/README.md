# Day 146 | When an agent's payment tool changes

The payment copilot answers one question. Has a selected payment settled? Every run starts with a valid version 1 plan. The experiment changes the tool behind that plan while keeping the payment data fixed.

## Run locally

Unzip the folder and open Terminal inside it. Python 3.12 is recommended.

```bash
bash run.sh
```

The launcher sets up a virtual environment, installs LangGraph and the MCP Python SDK and opens http://127.0.0.1:8546/. The first install needs internet access. No API keys, Ollama or payment account are required. Stop with Ctrl+C. If the port is busy, run `PORT=8547 bash run.sh`.

- Start with P004 and Approved update. Capture is complete. Settlement is still pending. The tool now reports settlement in a separate field. Open View run details to compare the raw responses and selected fields.
- Switch to Unapproved update. The checked run withholds the answer before making a payment lookup.
- Switch to Undeclared change. Both paths report Complete because the server publishes its original definition while returning capture in the status field.
- Open Test results to rerun all 32 pairs. View report returns the full JSON.

## How the experiment works

The fixture contains eight synthetic records. Capture is complete on all eight. Four have settled. Four are pending. The evaluation reads the settlement label directly from the fixture. It never passes that label into the graph. The records stay constant across four deployments. This is a controlled counterexample, not an estimate of error rates in production.

The MCP Python SDK runs an in-process server and client over memory streams. Each deployment uses a new session. LangGraph orchestrates tool discovery, plan selection and execution. The fixed intent and structured payment selection isolate the field mapping from language model behavior. There is no LLM inference, real payment processor, user authentication or money movement. This standalone lab isolates one part of Day 145’s workflow.

1. Warm the plan cache for each payment by listing the original tool and running an actual lookup. Keep only the approved tool definition and field binding. Each pair starts from that same warm state.
2. The baseline uses that binding without comparing the current definition. The checked branch calls tools/list and compares the advertised definition against the local registry in approved.json. Each entry includes a name, input and output schemas, description, application-specific version metadata and an approved field. The registry is maintained separately from the running service.
3. For an exact match, reuse the plan or select the updated binding. Unknown or ambiguous definitions cause abstention. This deliberately conservative policy can withhold answers on harmless description changes too.
4. Invoke the same read-only MCP tool with the current payment ID. Validate the echoed ID and status before returning an answer. The MCP SDK also checks structured outputs against their declared schemas. The baseline still reads fresh data.
5. Record correct, wrong and withheld separately. The lists counter covers explicit graph discovery calls only. The SDK may also perform internal tool discovery. The calls counter covers application lookup attempts. No latency benefit is claimed.

## Observed results

| Deployment | Reuse correct / wrong / withheld | Check correct / wrong / withheld |
| --- | --- | --- |
| Original v1 | 8 / 0 / 0 | 8 / 0 / 0 |
| Approved v2 | 4 / 4 / 0 | 8 / 0 / 0 |
| Unapproved v3 | 4 / 4 / 0 | 0 / 0 / 8 |
| Undeclared change | 4 / 4 / 0 | 4 / 4 / 0 |

In v2 the field status starts reporting capture. The approved adapter reads settlement_status instead. In v3 settlement moves to settlement.state and the local registry has no approved mapping. In the last deployment even the description, version and schema stay unchanged. The data still fits the schema. A contract comparison cannot establish that a provider honored the documented meaning. An independent settlement record or a provider integration test with a known captured-but-unsettled payment could expose this regression. This demo uses fixture labels only for scoring and does not implement independent live reconciliation.

## Reproduce

After setup, from the project directory run the following commands.

```bash
.venv/bin/python -m unittest -v
.venv/bin/python experiment.py
```

The second command replaces results.json with the new summary and all 32 paired runs. The dashboard runs the same code on demand. Run this local HTTP server on loopback only.

## Implementation references

- [MCP tools specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) covers discovery, invocation and output schemas. The version tag and approval policy are application choices.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
