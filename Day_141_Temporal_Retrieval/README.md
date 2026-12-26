# Day 141 | Temporal retrieval for settlement investigations

Extract the folder and run `bash run.sh` inside it on macOS. Python 3.12 is recommended. The launcher installs the dependencies and opens http://127.0.0.1:8541. Stop with Ctrl+C.

## Reproduce the comparison

Keep Policy amendment selected. T031 and T102 both have INR 100,000 gross and INR 97,500 credited. The review date is 26 December 2026. The example contract specifies that capture date governs. Both ends of a policy's date range are inclusive.

* T031 captured 31 October uses 2.50%. The expected net credit of INR 97,500 matches. Using the latest version instead would flag a false INR 500 shortfall.
* T101 captured 1 November uses 2.00% and matches INR 98,000.
* T102 captured 2 November uses 2.00%. The expected INR 98,000 exceeds the actual credit by INR 500.

Open View evidence for the JSON, including the source pages. Changing the selection reruns the graph. The comparison baseline picks the most recently published schedule available at review time. The other path requires exactly one schedule effective on the capture date. In this example publication is 15 October and activation is 1 November.

## Implementation and tests

At startup pypdf reads five text PDFs into four alternative catalogs. Missing or multiple effective dates hold the affected catalog for review. Overlaps block only payments with ambiguous coverage. LangGraph routes to integer-paise comparison or a human review flag. No external queue or payments. The bundled results cover three cases and four catalogs. Run `.venv/bin/python -m unittest -v` and `.venv/bin/python temporal.py` to test and regenerate results.json.

All data is synthetic. Fixed labels and ISO dates are expected. The parser supports this text template only. No OCR, language model, signature verification or retroactive amendment handling. The contract and authority of the bundled source family are assumed. Use the included PDFs as-is. Optional regeneration with make_fixtures.py requires reportlab==4.4.10.
