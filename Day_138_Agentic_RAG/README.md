# Day 138: Agentic RAG

Run the local dashboard:

```bash
python3 dashboard.py
```

Open http://127.0.0.1:8501. Offline mode uses token overlap and synthetic ledger records; run `python3 rag.py` to regenerate `rag_results.json`.

For model-driven retrieval, start Ollama with `qwen3:4b-instruct` installed and select **Run Ollama**. Set `PAYMENT_AGENT_MODEL` to use another model. The live agent can search up to three times, cite retrieved evidence, or abstain. Its draft is separate from the verified result.

Try P003 status, comparison, and cause questions, or P006 for split credits. All fixtures are synthetic and read-only. The app does not initiate payments. Run `python3 -m unittest discover` for the test suite.

Background: https://docs.langchain.com/oss/python/langgraph/agentic-rag
