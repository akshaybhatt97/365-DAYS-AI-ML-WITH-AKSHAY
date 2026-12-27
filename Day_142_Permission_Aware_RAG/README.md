# Day 142 | Permission-aware retrieval

Run `bash run.sh` in the extracted folder on macOS. Python 3.12 with SQLite FTS5 is recommended. The launcher installs LangGraph and opens http://127.0.0.1:8542. Stop with Ctrl+C.

## Try the experiment

1. Leave the split-credit question at three results. Three higher-ranked documents fall outside the analyst's tenant or role. Filtering after the cutoff loses the accessible policy. Applying the same tenant and role inside the query before LIMIT finds SET-06.
2. Increase the limit to five. Both methods now recover SET-06.
3. Choose the reserve hold question. The analyst has no matching policy. The workflow withholds the answer.
4. Open Evaluation. The bars count retrieval of the intended source ID for each of five answerable questions. The sixth question checks abstention separately. Each result limit uses the same six questions.

## Reproduce

Run `.venv/bin/python -m unittest -v` for tests and `.venv/bin/python retrieval.py` to regenerate results.json. The browser recomputes the experiment through /report and /run. No API key or Ollama required.

LangGraph runs both branches. SQLite FTS5 uses the same corpus, BM25 scoring, ID tie-breaker and fixed query terms. One branch filters IDs after the global limit. The other applies SQL predicates before LIMIT. Both enforce tenant and role checks before returning candidate IDs. Topic metadata selects the first applicable authorized document. The early branch rechecks permission and returns an exact excerpt or withholds the answer. Only evaluation uses the expected policy IDs. The experiment measures retrieval, not generated answer quality.

These 15 synthetic excerpts deliberately include competing tenants and roles. The comparison is local and read-only. One identity is fixed server-side. This is not a production authorization service. Diagnostic counts expose how many hits were filtered, so keep the dashboard private. No live identity provider, row-level security, LLM or real payment data is involved.

## Screenshots

| Policy search (top 3) | Policy search (top 5) |
| --- | --- |
| ![Top-3 permission-aware retrieval comparison](screenshot-search.png) | ![Top-5 permission-aware retrieval comparison](screenshot-search-limit-5.png) |

| Evaluation | Restricted question |
| --- | --- |
| ![Retrieval evaluation](screenshot-evaluation.png) | ![Restricted question with answer withheld](screenshot-restricted-question.png) |

References
- https://www.sqlite.org/fts5.html#the_bm25_function
- https://docs.langchain.com/oss/python/langgraph/graph-api
