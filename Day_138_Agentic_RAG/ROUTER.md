# Day 138 · Selective tool routing
This AI-focused replacement branches directly from Day 137. Start with python3 dashboard.py and open http://127.0.0.1:8501. Python 3.10+ standard library. No API keys. Run python3 routing.py for raw JSON and python3 -m unittest discover for tests.

Each question is compared against 24 labeled examples using TF-IDF cosine similarity. The top neighbor supplies the tool label. A score below the threshold skips the read. Ties choose the first example, including zero scores in the forced baseline. Scores are similarities, not probabilities. The vocabulary includes unseen query terms with zero training document frequency. The dashboard runs a local read only on P003. Use synthetic questions only, as the form uses URL parameters.

32 manually written test questions include 24 in scope and eight unsupported questions. Metrics count correct and wrong tool calls and skipped queries separately. Expected unknown means no tool can answer. The test measures tool choice only, not factual correctness, LLM behavior or evidence completeness. Thresholds are illustrative exploratory comparisons on one small synthetic test set. Validate independently before deployment. The router does not authorize transactions or override existing safety controls.

Try "Why did the refund fail?" at 0.3 and 0.5. The ledger has refund amounts but no failure cause. A lexical match can still route incorrectly. The comparison cards always refer to the fixed test set.
Background on selective classification https://proceedings.mlr.press/v97/geifman19a.html
