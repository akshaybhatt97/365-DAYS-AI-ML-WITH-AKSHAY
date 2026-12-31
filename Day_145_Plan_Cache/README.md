# Day 145 | Payment status freshness

Can a cache return the right payment and still give the wrong status? This read-only LangGraph experiment compares two caching strategies on the same requests and source changes.

## Run on macOS

Extract the ZIP. Open Terminal in the extracted folder and run the following command. Python 3.12 is recommended.

```bash
bash run.sh
```

The launcher creates a local virtual environment, installs LangGraph and opens http://127.0.0.1:8545/ in the browser. The first installation needs internet access. No API keys, Ollama or external database are required. Use Ctrl+C to stop the server. If the port is in use, run `PORT=8546 bash run.sh`.

1. In **Request replay**, keep **01 / P004 · Repeat** and **Payment settles**. The same request follows a committed change from Pending to Paid. Open **View run details** to inspect the two versions, cache paths and read counts.
2. Switch the event to **Source offline** or **Access revoked**. The policy requires Unverified for an unavailable source and Withheld for denied access.
3. Open **Test results** to recompute all 96 paired runs. The dashboard uses the running Python workflow. It does not load the saved results.

## Reproduce the report

After setup, run these commands in the extracted folder.

```bash
.venv/bin/python -m unittest -v
.venv/bin/python experiment.py
```

The second command overwrites `results.json` with the summary and individual runs. Only second requests count toward the metrics.

## What changes between strategies

Every pair starts with an empty cache and a new in-memory SQLite database. The fixture driver alone can update the payment. Both strategies check access on every request and use the same tenant, analyst, intent, exact payment ID and cosine threshold of 0.95. A payment ID comes from a structured selection. The cached answer and cached plan use separate entries.

- **Answer cache** returns the previous status on a hit without revalidation. The experiment deliberately omits invalidation and expiry between requests.
- **Plan cache** stores only the allowed tool name, schema version and parameter name. On a hit, the workflow validates the descriptor and runs the read tool with the current payment ID. A miss builds the same descriptor and executes it. This is an application-level tool choice, distinct from a database query plan.

Four initially pending payments, three question templates and two repeat styles (verbatim and rephrased) give 24 pairs per event. Both methods receive the same event in each pair.

| Event | Answer correct | Answer read attempts | Plan correct | Plan read attempts |
|---|---:|---:|---:|---:|
| Payment settles | 4/24 | 4 | 24/24 | 24 |
| Still pending | 24/24 | 4 | 24/24 | 24 |
| Source offline | 4/24 | 4 | 24/24 | 24 |
| Access revoked | 24/24 | 0 | 24/24 | 0 |

When the payment settles, 20 hits replay an old status. The four misses fetch the new one. Both strategies get 20 hits, but only the plan path reads the record on a hit. During the outage, attempted reads stop at the simulated availability check.

## Scope and reproducibility

This benchmark uses synthetic payments, a fixed read intent, simulated permissions and a local database. It cannot move money. The tool selection is deterministic. The workflow uses precomputed MiniLM embeddings from the Day 144 challenge set and computes similarity at runtime. It does not call a generative model. The test isolates the effect of re-reading the source. It does not establish a latency or cost benefit over a direct read, or address lag in an upstream data source.

Optional vector rebuild with Python 3.12 and internet access (downloads the tokenizer and quantized ONNX model, verifies their checksums and replaces vectors.json):

```bash
.venv/bin/python -m pip install -r encoder-requirements.txt
.venv/bin/python encode.py
.venv/bin/python experiment.py
```

Restart the dashboard after changing vectors.

## References

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
