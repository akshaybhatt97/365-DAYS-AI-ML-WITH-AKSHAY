"""Per-dependency breaker for read-only settlement verification."""
import json
import time
from threading import Lock
from urllib.error import HTTPError
from communication import services, Investigation, SKILLS, fixture_worker
from provenance import reference_sources, verify_payment
from telemetry import trace_run, span

class CircuitOpen(Exception):
    pass

class Breaker:
    def __init__(self, threshold=3, cooldown=8, clock=time.monotonic):
        if threshold < 1 or cooldown <= 0:
            raise ValueError("Invalid breaker settings")
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.lock = Lock()
        self.state, self.failures, self.generation = 'CLOSED', 0, 0

    def call(self, operation, *args):
        with self.lock:
            if self.state == 'HALF_OPEN':
                raise CircuitOpen()
            if self.state == 'OPEN':
                if self.clock() < self.retry_at:
                    raise CircuitOpen()
                self.state = 'HALF_OPEN'
            generation = self.generation
        try:
            result = operation(*args)
        except BaseException as exc:
            transient = (500 <= exc.code < 600 if isinstance(exc, HTTPError)
                         else isinstance(exc, OSError))
            self.finish(generation, transient, False)
            raise
        self.finish(generation, False, True)
        return result

    def finish(self, generation, transient, success):
        with self.lock:
            if generation != self.generation:
                return
            self.failures = self.failures + 1 if transient else 0
            if self.failures >= self.threshold or (self.state == 'HALF_OPEN' and not success):
                self.state = 'OPEN'
                self.retry_at = self.clock() + self.cooldown
                self.generation += 1
            elif self.state == 'HALF_OPEN':
                self.state = 'CLOSED'
                self.generation += 1

def replay(scenario='recovery'):
    case, down_for = {'recovery':('P001',10),'outage':('P001',12),'mismatch':('P003',0)}[scenario]
    report = {'scenario':scenario,'case':case,'runs':[]}
    # Same evidence and outage schedule for both policies. Only verification is repeated.
    with services(fixture_worker,case_scope=case) as endpoints:
        inv = Investigation(endpoints,case)
        for role in SKILLS:
            inv.delegate(role)
        evidence = inv.result()['evidence']
    with reference_sources(case,{'settlement':lambda: tick < down_for}) as refs:
        for breaker in (None, Breaker(clock=lambda: tick)):
            rows = []
            for tick in range(12):
                before = breaker.state if breaker else 'OFF'
                with trace_run() as trace:
                    with span('verify.payment','verifier'):
                        reply = verify_payment(case,evidence,refs,breaker)
                    clients = [s for s in trace.export() if s['kind']=='client' and s['service']=='payment-rail']
                check = next(c for c in reply['provenance']['checks'] if c['kind']=='settlement')
                if not clients and 'CircuitOpen' not in check['reason']:
                    raise RuntimeError('Unexpected missing rail call')
                rows.append(dict(attempt=tick+1,http=clients[0].get('http_status','ERROR') if clients else 'SKIP',
                                 state=breaker.state if breaker else 'OFF',probe=before=='OPEN' and bool(clients),
                                 decision=reply['decision']['status'],trace_id=trace.trace_id))
            report['runs'].append(dict(rows=rows,calls=sum(r['http']!='SKIP' for r in rows),
                                       reviews=sum(r['decision']=='REVIEW_REQUIRED' for r in rows)))
    return report

if __name__=='__main__':
    print(json.dumps([replay(s) for s in ('recovery','outage','mismatch')],indent=2))
