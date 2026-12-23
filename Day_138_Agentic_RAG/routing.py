"""TF-IDF nearest-example routing with an optional reject threshold."""
from collections import Counter
from math import log,sqrt
import json,re
from payment_tools import read_evidence
TRAIN={
'ledger':['What was the gross payment amount','How much was refunded','Show the refund amount','Get the ledger entry','Original transaction value before fees','How much did the customer pay'],
'settlement':['What is the settlement status','Was the payout completed','Show the credits received','How much was credited','What fee was deducted','Has the merchant been paid'],
'risk':['Which risk flags were raised','Show fraud alerts','Any suspicious activity','Is there a velocity flag','Was this transaction flagged','What are the risk signals'],
'dispute':['Is there an open dispute','Has the customer challenged the payment','What is the dispute status','Any chargebacks filed','Did the buyer contest this transaction','Show the chargeback record']}
TEST={
'ledger':['Gross amount please','How much did the buyer pay','Show original payment value','Can I see the refund','Amount taken from customer before deductions','What went back to the payer'],
'settlement':['Did the merchant get paid','List all credits','Payout status please','Which fee did they deduct','What landed in the bank','How much reached the merchant'],
'risk':['Any fraud flags','Check velocity alerts','Is this suspicious','Any warning signals','Did the payment trigger a flag','Were there unusual patterns'],
'dispute':['Was a dispute opened','Chargeback status please','Has the buyer challenged it','Any open chargebacks','Did someone contest the payment','Is the transaction under appeal'],
'unknown':['What is the customer address','Can I change my password','When will the next payout arrive','Which bank issued the card','Show the merchant phone number','What is the exchange rate','Why did the refund fail','Who approved the payment']}
STOP=set('a an the is there has any how much was what did show get are which been this before were'.split())
def words(q):
    return Counter(w for w in re.findall('[a-z]+',q.lower()) if w not in STOP)

docs=[(k,words(q)) for k,qs in TRAIN.items() for q in qs]
df=Counter(w for _,d in docs for w in d)
def vector(d):
    v={w:n*(1+log((1+len(docs))/(1+df[w]))) for w,n in d.items()}
    norm=sqrt(sum(x*x for x in v.values())) or 1
    return {w:x/norm for w,x in v.items()}
index=[(k,vector(d)) for k,d in docs]
def route(q,threshold,case='P003'):
    v=vector(words(q))
    scores=[(sum(x*v.get(w,0) for w,x in doc.items()),k) for k,doc in index]
    score,k=max(scores,key=lambda x:x[0])
    tool=k if score>=threshold else None
    return dict(question=q,score=round(score,4),tool=tool,evidence=read_evidence(case,tool) if tool else None)
def evaluate(t):
    rows=[dict(expected=k,**route(q,t)) for k,qs in TEST.items() for q in qs]
    selected=[r for r in rows if r['tool']]
    correct=sum(r['tool']==r['expected'] for r in selected)
    return dict(threshold=t,total=len(rows),calls=len(selected),wrong=len(selected)-correct,
                correct=correct,abstained=len(rows)-len(selected),rows=rows)
if __name__=='__main__':
    print(json.dumps([evaluate(t) for t in (0,.3,.5,.7)],indent=2))
