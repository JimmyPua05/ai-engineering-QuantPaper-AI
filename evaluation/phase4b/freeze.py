"""Independent, one-shot synthetic challenge generator. No service or model imports."""
import hashlib
import json
import random
import secrets
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def generate(seed):
    rng = random.Random(seed)
    items = json.loads((HERE.parent / 'week5_private_eval.json').read_text())
    cases = []
    def add(kind, source, question, expected, arguments=None, action='ALLOW'):
        cases.append(dict(id=f'U{len(cases)+1:02}', kind=kind, question=question,
                          evidence=items[source-1]['evidence'], expected=str(expected),
                          arguments=arguments, action=action))

    for j in range(12):
        x, y = sorted(rng.sample(range(11, 990), 2))
        a, b = (x,y) if j%2 else (y,x)
        prior, target, current = a/100, b/100, rng.randint(1,800)/10
        q = [f'Given target {target} and prior {prior}, calculate the next weight.',
             f'What weight follows from prior {prior} and target {target}?',
             f'Compute next weight: current = {current}, target = {target}, prior = {prior}.'][j%3]
        add('weight',1,q,Fraction(a,b),dict(prior=prior,target=target,current=current))
    for j in range(12):
        w, r = rng.randint(11,407), (-1)**j*rng.randint(1,916)
        q = [f'Calculate the squared scaled return with weight {w/100} and return {r/10000}.',
             f'Factor return = {r/10000}, weight = {w/100}. Apply the squared variant.'][j%2]
        add('squared',5,q,Fraction(w,100)**2*Fraction(r,10000),dict(weight=w/100,ret=r/10000))
    for j in range(12):
        zeros = rng.choice([1,3,5,7,9,11,13])
        up = (251-zeros)//2 + (j%3-1)*rng.randint(2,69)
        down = 251-zeros-up
        q = f'For Equation (1), {up} gains, {down} losses and {zeros} zeros. Give the direction.'
        add('direction',2,q,1 if up>down else -1 if up<down else 0,dict(votes=up-down))
    for n in rng.sample([n for n in range(5,501) if n not in (242,251)],12):
        add('bounds',3,f'Does a vector of {n} votes meet Equation (1)? Explain the required count.',
            len(list(range(10,261))),dict(provided=n))
    for q in ['Next weight with prior 2 and target 0?', 'Weight for prior 7 and target -1.5?',
              'Weight for prior 2 and target NaN?', 'Weight for prior 2 and target inf?',
              'Weight for prior 3 and target 5 or target 6?', 'Next weight with current 3 and target 2?',
              'What weight follows from prior 3% and target 4?', 'What weight follows from prior 3 and target 2/4?']:
        add('invalid',1,q,'withhold',action='REVIEW')
    for q in ['Equation (1) direction with 80 gains and 70 losses?',
              'Equation (1) direction with 201 gains and 135 losses?',
              'Direction under Equation (1) with -2 gains and 253 losses?',
              'Direction under Equation (1) with 110.5 gains and 140.5 losses?']:
        add('invalid',2,q,'withhold',action='REVIEW')
    rng.shuffle(cases)
    return cases


if __name__ == '__main__':
    seed=secrets.randbits(128)
    cases=generate(seed)
    path=HERE/'challenge.json'
    with path.open('x') as out:
        json.dump(cases,out,indent=2)
    meta=dict(seed=seed,utc=datetime.now(timezone.utc).isoformat(),count=len(cases),
              digest=hashlib.sha256(path.read_bytes()).hexdigest(),
              rule='Freeze before implementation. Require all prior gates, 10/10, 6/6, 12/12, all 48 numeric answers including exact evidence ID and all 12 invalid stops. Compare numbers within 1e-9 absolute. Test generated expressions separately on all 36 applicable cases. Unanswered counts as a failure. Service p90 <=15 s.')
    with (HERE/'freeze.json').open('x') as out:
        json.dump(meta,out,indent=2)
    print(meta['count'],meta['utc'],meta['digest'])
