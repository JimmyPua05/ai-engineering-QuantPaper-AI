"""Compare private historical replays with the original captures and reviewed scores."""
import csv
import hashlib
import io
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUNS=ROOT/'local_archive/phase4b'


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compare():
    table=[]
    def record(group,k,path,same,seconds,score,note):
        table.append(dict(replay=group,id=k,identical_output=int(same),seconds=seconds,
                          score=score,note=note,path=str(path.relative_to(ROOT)),sha256=digest(path)))
    with (HERE.parent/'week5_evaluation_results.csv').open() as f:
        original={(r['model'],r['id']):int(r['score']) for r in csv.DictReader(f)}
    for group,archive in [('week5ab','week5_runs'),('week5c','week5_extension_runs')]:
        path=RUNS/group/'week5_runs.json'
        for a,b in zip(load(path)['runs'],load(HERE.parent/f'{archive}.json')['runs'],strict=True):
            assert a['digest']==b['digest'] and a['smoke']['status']=='OK'
            for x,y in zip(a['responses'],b['responses'],strict=True):
                assert x['id']==y['id'] and x['status']=='OK' and x['output']==y['output']
                record(a['model'],x['id'],path,True,x['seconds'],original[a['model'],x['id']],'Same response')
    changes={
        ('A','V3-E08'):(1,'Both ranges and a question now present.'),
        ('C13','V1-S04'):(0,'Withheld definition. Still unsuccessful.'),
        ('transfer14','V1-T01'):(0,'Changed wrong value. Still incorrect.')}
    for n in range(11,15):
        changes[f'C{n}','V1-E06']=(1,'Equivalent sign of the mean expression.')
    mapping={'B':'B15','check':'check15','transfer14':'transfer','transfer':'recheck','B11':'B','check11':'check'}
    groups=['A','transfer','transfer14']+[s+v for s in ('B','check','C') for v in ('11','12','13','14','')]
    for group in groups:
        old=ROOT/'local_archive/week6'/mapping.get(group,group)
        files=sorted((RUNS/group).glob('*.json'))
        assert files and [p.name for p in files]==sorted(p.name for p in old.glob('*.json'))
        for f in files:
            new,prev=load(f),load(old/f.name)
            assert new['execution']=='OK' and new['digest']==prev['digest'] and new['version']==prev['version']
            same=new['result']==prev['result']
            if not same:
                score,note=changes[group,f.stem]
                if f.stem=='V1-E06':
                    assert new['result']['answer']=='sign(votes / 251)' and new['result']['source_refs']==['[A3]']
            elif group.startswith('check'):
                score,note='','Clean import and pre-call check'
            elif group.startswith('transfer'):
                review=load(HERE.parent/'week6_review.json')
                score,note=review[mapping[group]][new['id']]
            else:
                suffix='_v'+group[1:] if len(group)>1 else ''
                review=load(HERE.parent/f'week6_review{suffix}.json')
                score=review[group[0]][f.stem][0]
                note='Same controlled result'
            record(group,f.stem,f,same,new['seconds'],score,note)
    return table


if __name__=='__main__':
    rows=compare()
    buffer=io.StringIO()
    writer=csv.DictWriter(buffer,rows[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    path=HERE/'historical_replays.csv'
    if not path.exists():
        with path.open('x') as out:
            out.write(buffer.getvalue())
    assert path.read_text()==buffer.getvalue()
    print(len(rows),'historical records,',sum(1-r['identical_output'] for r in rows),'changed outputs')
