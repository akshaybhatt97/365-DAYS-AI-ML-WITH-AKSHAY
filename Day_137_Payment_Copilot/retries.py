"""Replay independent read-only lookups with a logical clock per client."""
import json
import random
from collections import Counter
from urllib.error import HTTPError
from communication import services, Investigation, SKILLS, fixture_worker
from provenance import reference_sources, verify_payment

POLICIES = ('Immediate', 'Exponential', 'Exponential + jitter')
SCENARIOS = {'brief':('P001',100), 'down':('P001',1000), 'mismatch':('P003',0)}

class RetryReader:
    def __init__(self, policy, rng):
        self.policy, self.rng = policy, rng
        self.ms, self.events = 0, []

    def call(self, read, connection, kind, case):
        if kind != 'settlement':
            raise ValueError('Only settlement reads supported')
        for i in range(4):
            try:
                record = read(connection, kind, case)
            except HTTPError as e:
                self.events.append([self.ms,e.code])
                e.close()
                if e.code not in (502,503,504) or i == 3:
                    raise
                cap = 50 * 2**i
                if self.policy == POLICIES[1]:
                    self.ms += cap
                elif self.policy == POLICIES[2]:
                    self.ms += self.rng.randint(cap//2,cap)
            else:
                self.events.append([self.ms,200])
                return record

def compare(scenario='brief', count=20, seed=136):
    case, duration = SCENARIOS[scenario]
    with services(fixture_worker,case_scope=case) as endpoints:
        inv=Investigation(endpoints,case)
        for role in SKILLS:
            inv.delegate(role)
        evidence=inv.result()['evidence']
    results=[]
    # Sequential local HTTP. Overlay clients starting at the same logical instant.
    with reference_sources(case,{'settlement':lambda: reader.ms < duration}) as refs:
        for policy in POLICIES:
            rng=random.Random(seed)
            clients=[]
            bins=Counter()
            for _ in range(count):
                reader=RetryReader(policy,rng)
                result=verify_payment(case,evidence,refs,breaker=reader)
                bins.update(t//10 for t,_ in reader.events[1:])
                clients.append(dict(events=reader.events,decision=result['decision']['status']))
            results.append(dict(policy=policy,clients=clients,peak=max(bins.values(),default=0),
                bins=[bins[i] for i in range(36)],calls=count+sum(bins.values()),
                reviews=sum(c['decision']=='REVIEW_REQUIRED' for c in clients),
                recovered=sum(len(c['events'])>1 and c['events'][-1][1]==200 for c in clients)))
    return results

if __name__=='__main__':
    print(json.dumps({s:compare(s) for s in SCENARIOS},indent=2))
