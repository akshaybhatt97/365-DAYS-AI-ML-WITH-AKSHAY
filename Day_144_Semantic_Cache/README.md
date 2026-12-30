# Day 144 | Semantic caching for payment status

Run `bash run.sh` from this folder on macOS with Python 3.12. The launcher installs LangGraph and opens http://127.0.0.1:8544. Press Ctrl+C to stop. No API keys are needed.

## Reproduce

1. Start with pair 01 at 0.95. P003 is paid and P004 is pending. MiniLM cosine similarity is about 0.952. The similarity-only branch returns P003 while the ID-aware branch reads P004.
2. Try pair 02 for a rephrased request about P003. Open Threshold test to see how raising the cutoff affects reuse.
3. Run `.venv/bin/python -m unittest -v` to test all pairs and thresholds. Run `.venv/bin/python experiment.py` to regenerate results.json with all six summaries and the 48 detailed runs at 0.95.

## Embeddings

The dashboard uses bundled 384-dimensional vectors computed from actual inference with [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). It recomputes cosine scores, routing, source lookups and metrics. Rebuild the vectors with Python 3.12 if desired.

    .venv/bin/python -m pip install -r encoder-requirements.txt
    .venv/bin/python encode.py
    .venv/bin/python experiment.py

Restart the dashboard after regenerating vectors. The encoder downloads tokenizer.json and onnx/model_quint8_avx2.onnx from the model repository, verifies both file digests, performs local CPU inference one question at a time, averages non-padding token states and normalizes each vector. Small numeric differences are possible across runtimes. No model weights are bundled. The dashboard does not need the encoder dependencies.

## Scope

This standalone LangGraph experiment isolates matching. Four synthetic transaction pairs have deliberately different statuses. Each ordering is tested with three question templates. That gives 24 cross-payment pairs. A further 24 pairs rephrase a request for the same payment. Each trial starts with one cached answer. The threshold uses full precision. The dashboard rounds scores to three decimals.

A wrong hit reuses an answer attached to another payment. A useful hit reuses a correct answer to a rephrased same-payment request. The baseline uses only cosine similarity. The guarded path requires an exact structured payment ID match as well. A miss reads the synthetic status record. This controlled challenge set intentionally stresses near-duplicates and does not estimate production error rates.

The user, authorization, source revision and intent are fixed. Identifiers come from structured inputs rather than extraction from free text. A matching ID alone cannot ensure authorization or current payment status. The local comparison does not connect to a payment provider, perform financial actions or generate answers with an LLM.
