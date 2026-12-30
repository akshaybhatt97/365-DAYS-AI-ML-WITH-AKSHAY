"""Fixed challenge set. The payment ID comes from a structured selection."""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PAIRS=[('P003','P004'),('P017','P018'),('P101','P102'),('P250','P251')]
PHRASES=[
    ('What is the settlement status of payment {}?', 'What is the current settlement status of payment {}?'),
    ('Has payment {} settled yet?', 'Has payment {} been settled yet?'),
    ('Check the settlement status for transaction {}.', 'Show the settlement status for transaction {}.')
]
CASES=[]
for pair in PAIRS:
    for a,b in (pair,pair[::-1]):
        for original,alternative in PHRASES:
            for target,phrase in ((b,original),(a,alternative)):
                CASES.append(dict(first_id=a,second_id=target,
                                  first=original.format(a),second=phrase.format(target)))
