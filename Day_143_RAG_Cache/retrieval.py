"""Day 142 scoped retrieval helpers."""
from pathlib import Path
import csv, json, sqlite3
from contextlib import closing

BASE = Path(__file__).resolve().parent
with (BASE/'policies.csv').open() as f:
    DOCS = list(csv.DictReader(f))
QUESTIONS = json.loads((BASE/'queries.json').read_text())
# Single demo identity, fixed on the server.
TENANT, ROLE = 'Coral', 'analyst'

def search(terms, depth, scoped, docs):
    query=' OR '.join('"'+term+'"' for term in terms.split())
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE VIRTUAL TABLE idx USING fts5(id UNINDEXED, tenant UNINDEXED, role UNINDEXED, title, body)')
        db.executemany('INSERT INTO idx VALUES(:id,:tenant,:role,:title,:body)',docs)
        condition='AND tenant=? AND role=?' if scoped else ''
        params=(query,TENANT,ROLE,depth) if scoped else (query,depth)
        # Keep the same BM25 corpus statistics and ordering in both paths.
        rows=db.execute(f"""SELECT id FROM idx WHERE idx MATCH ? {condition}
                             ORDER BY bm25(idx), id LIMIT ?""",params).fetchall()
        return [r[0] for r in rows]

def allowed(d):
    return d.get('tenant')==TENANT and d.get('role')==ROLE

def compare(topic,depth,scoped,docs):
    ids=search(QUESTIONS[topic][1],depth,scoped,docs)
    # No inaccessible text or source IDs enter graph state.
    permitted={d['id']:d for d in docs if allowed(d)}
    safe=[permitted[k] for k in ids if k in permitted]
    relevant=[d for d in safe if d['topic']==topic]
    return dict(candidates=len(ids),filtered=len(ids)-len(safe),
                visible=[d['id'] for d in safe],source=relevant[0]['id'] if relevant else None)
