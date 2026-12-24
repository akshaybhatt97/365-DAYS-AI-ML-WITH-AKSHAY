from corrective import SCENARIOS,run
from collections import Counter
from pathlib import Path
import json

if __name__=='__main__':
    rows=[run(f'P00{i}',mode) for i in range(1,7) for mode in SCENARIOS]
    Path(__file__).with_name('results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
    print(Counter(r['status'] for r in rows))
