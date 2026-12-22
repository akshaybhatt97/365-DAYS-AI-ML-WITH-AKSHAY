"""Local review ticket tool. The only side effect is a SQLite insert."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3, json, uuid
from trace_experiment import run_trace

def setup(db):
    with closing(sqlite3.connect(db)) as con:
        con.execute("""CREATE TABLE tickets(
            id INTEGER PRIMARY KEY, scope TEXT NOT NULL, request_key TEXT,
            payload TEXT NOT NULL, UNIQUE(scope, request_key))""")

class Conflict(ValueError):
    pass

def create(db, scope, key, payload):
    if not scope or not key or payload.get('status')!='REVIEW_REQUIRED':
        raise ValueError('Review decision, scope and key required')
    body=json.dumps(payload,sort_keys=True,allow_nan=False)
    with closing(sqlite3.connect(db,timeout=5)) as con, con:
        con.execute('BEGIN IMMEDIATE')
        row=con.execute('SELECT id,payload FROM tickets WHERE scope=? AND request_key=?',
                        (scope,key)).fetchone()
        if row:
            if row[1]!=body:
                raise Conflict('Key already used with different input')
            return row[0],'Replayed'
        cursor=con.execute('INSERT INTO tickets(scope,request_key,payload) VALUES(?,?,?)',
                           (scope,key,body))
        return cursor.lastrowid,'Created'

def replay(mode='lost'):
    if mode not in ('lost','parallel','changed'):
        raise ValueError('Unknown scenario')
    trace=run_trace('mismatch')
    payload=dict(case=trace['case_id'],**trace['decision'])
    key=uuid.uuid4().hex
    results=[]
    with TemporaryDirectory() as d:
        for stable in (False, True):
            db=Path(d)/str(stable)
            setup(db)
            def submit(i):
                body=dict(payload)
                if mode=='changed' and i==1:
                    body['priority']='urgent'
                try:
                    ticket,outcome=create(db,'demo/review',key if stable else uuid.uuid4().hex,body)
                except Conflict:
                    return dict(ticket=None,outcome='Conflict',response='Rejected')
                # Fault injected after the transaction commits. Only the audit log sees the ID.
                return dict(ticket=ticket,outcome=outcome,response='Lost' if mode=='lost' and i<2 else 'Received')
            if mode=='parallel':
                with ThreadPoolExecutor(max_workers=8) as pool:
                    events=list(pool.map(submit,range(8)))
            else:
                events=[]
                for i in range(3 if mode=='lost' else 2):
                    events.append(submit(i))
                    if mode=='lost' and events[-1]['response']!='Lost':
                        break
            with closing(sqlite3.connect(db)) as con:
                count=con.execute('SELECT COUNT(*) FROM tickets').fetchone()[0]
            results.append(dict(policy='Stable key' if stable else 'Fresh key per call',tickets=count,events=events))
    return dict(case=payload['case'],scenario=mode,results=results)

if __name__=='__main__':
    print(json.dumps([replay(m) for m in ('lost','parallel','changed')],indent=2))
