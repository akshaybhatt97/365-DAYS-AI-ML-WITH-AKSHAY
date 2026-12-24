# Day 139 · Corrective RAG for payment investigations

Run `bash run.sh` from this directory on macOS. Python 3.12 recommended. The browser opens http://127.0.0.1:8539. Stop with Ctrl+C. To test and refresh results.json run `.venv/bin/python -m unittest -v` and `.venv/bin/python evaluate.py`.

This standalone extension reuses Day 138's rag.py retrieval helpers and payment fixtures. It implements a CRAG-inspired LangGraph workflow with deterministic policy checks and templated answers. No model or API key is required. The original optional Ollama function in rag.py is separate from this dashboard.

Select P006 and Expired policy. The search index ranks a stale document first by word overlap. The evaluator checks topic, validity on 25 Dec 2026 and supported formula. A failed check triggers one query rewrite and a second search over the approved policy registry. Expand the two queries to compare them. Both sources are local views of policies.json. The workflow never retries beyond two policy searches.

The obsolete rule would give ₹100,000 − ₹2,500 = ₹97,500. SET-02 also accounts for a ₹5,000 refund. Expected and credited both equal ₹92,500, including two credits of ₹40,000 and ₹52,500. P003 shows an actual ₹500 gap in the fixtures. P004 is pending. Missing ledger and unavailable registry stop the comparison. Human review is a displayed status only.

All 30 combinations are controlled synthetic cases. This measures routing and arithmetic on fixtures, not model accuracy or real-world prevalence. No payment actions. This adaptation uses an approved registry in place of open web retrieval and implements no learned evaluator.

Background reading: https://arxiv.org/abs/2401.15884

## Dashboard screenshots

- [Investigation controls](screenshots/01-investigation-controls.png)
- [Case summary](screenshots/02-case-summary.png)
- [Evidence trail](screenshots/03-evidence-trail.png)
- [Reconciliation](screenshots/04-reconciliation.png)
