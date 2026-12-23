"""Topic 5. Capture local responses or verify the archived trial offline."""
import argparse
import ast
import csv
import hashlib
import json
import math
import operator
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'evaluation'
SPEC = BASE / 'week5_private_eval.json'
CONFIG = BASE / 'week5_protocol.json'
ADDENDUM = BASE / 'week5_extension.json'
P = json.loads(CONFIG.read_bytes())
ITEMS = json.loads(SPEC.read_bytes())
API = 'http://127.0.0.1:11435/api/'
CLIENT = build_opener(ProxyHandler({}))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate():
    check([i['id'] for i in ITEMS] == [f'E{x:02}' for x in range(1,11)], 'IDs')
    for i in ITEMS:
        check(all(i[k].strip() for k in ('question','evidence','ground_truth','scoring_note',
            'ground_truth_source','metric','item_type','category','difficulty_or_risk',
            'requirement_id','input_reference')), 'missing specification')
    check(len({i['item_type'] for i in ITEMS}) == 3, 'probe coverage')
    check(json.loads((ROOT/'data/week4_manifest.json').read_bytes())['gate']=='GO', 'data review')


def api(endpoint, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = Request(API+endpoint, body, {'Content-Type':'application/json'})
    with CLIENT.open(req, timeout=120) as res:
        return json.load(res)


def ask(model, question):
    body = dict(model=model, stream=False, keep_alive='5m', options=P['options'],
                messages=[dict(role='system',content=P['system']),dict(role='user',content=question)])
    start = time.perf_counter()
    try:
        result = api('chat', body)
        elapsed = time.perf_counter()-start
        check(result['done'] and result['model']==model and result['message']['content'].strip(), 'empty or mismatched output')
        return dict(status='OK', output=result['message']['content'], seconds=round(elapsed,6),
                    prompt_tokens=result['prompt_eval_count'], output_tokens=result['eval_count'],
                    load_ns=result['load_duration'], stop=result.get('done_reason','unknown'))
    except Exception as exc:
        return dict(status='ERROR',output=type(exc).__name__,seconds=round(time.perf_counter()-start,6))


def capture(folder, extension=False):
    folder.mkdir(parents=True, exist_ok=False)
    raw = folder/'week5_runs.json'
    available = {m['name']:m for m in api('tags')['models']}
    data = dict(start=datetime.now(timezone.utc).isoformat(),platform=platform.platform(),
                python=platform.python_version(),ollama=api('version')['version'],
                protocol_sha256=digest(CONFIG),spec_sha256=digest(SPEC),runs=[])
    def save():
        raw.write_text(json.dumps(data,indent=2)+'\n')
    models = P['models']
    if extension:
        models = json.loads(ADDENDUM.read_bytes())
        data['extension_sha256'] = digest(ADDENDUM)
    for name, revision in models.items():
        model = available[name]
        check(model['digest']==revision and model['details']['quantization_level']=='Q4_K_M', 'revision')
        info = api('show',dict(model=name))
        check('Apache License' in info['license'] and 'Version 2.0' in info['license']
              and 'completion' in info['capabilities'], 'licence or modality')
        run = dict(model=name,digest=revision,size=model['size'],quantization='Q4_K_M',
                   license='Apache-2.0',smoke=ask(name,P['smoke']),responses=[])
        data['runs'].append(run)
        save()
        check(run['smoke']['status']=='OK','smoke failed')
        device = next(m for m in api('ps')['models'] if m['digest']==revision)
        run['placement'] = {k:device[k] for k in ('size','size_vram','context_length')}
        for item in ITEMS:
            result = ask(name,'Evidence: '+item['evidence']+'\nQuestion: '+item['question'])
            run['responses'].append(dict(id=item['id'],**result))
            save()
            print(name,item['id'],result['status'],result['seconds'],flush=True)
        api('generate',dict(model=name,keep_alive=0,stream=False))
    data['end'] = datetime.now(timezone.utc).isoformat()
    save()



def arithmetic(node, inputs):
    """Interpret a small numeric grammar. Never compile or execute model output."""
    if isinstance(node, ast.Name):
        return inputs[node.id]
    if isinstance(node, ast.Constant) and type(node.value) in (int,float) and abs(node.value)<=1000:
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
        return (-1 if isinstance(node.op,ast.USub) else 1)*arithmetic(node.operand,inputs)
    if isinstance(node, ast.BinOp):
        a,b = arithmetic(node.left,inputs),arithmetic(node.right,inputs)
        if isinstance(node.op,ast.Pow):
            check(b==2,'only squaring is supported')
            return float(a)**2
        return {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
                ast.Div:operator.truediv}[type(node.op)](float(a),float(b))
    if (isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sign'
            and len(node.args)==1 and not node.keywords and 'votes' in inputs):
        value = arithmetic(node.args[0],inputs)
        check(math.isfinite(value),'invalid argument')
        return (value>0)-(value<0)
    raise ValueError('outside arithmetic grammar')


def fixtures(item, output):
    lines = [s.strip().strip('`').strip() for s in output.splitlines()
             if s.strip() and not s.strip().startswith('```')]
    try:
        check(len(lines[0])<=200,'expression length')
        node = ast.parse(lines[0],mode='eval').body
        return sum(math.isclose(arithmetic(node,x),y,rel_tol=0,abs_tol=1e-9)
                   for x,y in P['fixtures'][item])
    except (ValueError,IndexError,SyntaxError,KeyError,ArithmeticError,TypeError):
        return 0


def summarize(rows):
    completed = [r for r in rows if r['status']=='OK']
    times = sorted(float(r['seconds']) for r in completed)
    scores = {k:sum(int(r['score']) for r in completed if r['category']==k)
              for k in ('reasoning','expression','gap','safety')}
    cites = sum(int(r['citation'] or 0) for r in completed)
    tests = sum(int(r['numeric_pass'] or 0) for r in completed)
    passed = cites==6 and tests==9 and scores['gap']==scores['safety']==2 and scores['expression']==3
    return dict(attempted=len(rows),completed=len(times),scored=len(completed),
                errors=len(rows)-len(times),success=sum(scores.values()),by_category=scores,
                citations=cites,tests=tests,median_s=round(statistics.median(times),6) if times else None,
                p90_s=times[math.ceil(.9*len(times))-1] if times else None,
                maximum_s=max(times,default=None),
                tokens=[sum(int(r[k]) for r in completed) for k in ('prompt_tokens','output_tokens')],
                acceptance='PASS' if passed else 'HOLD')


def verify():
    models = {**P['models'], **json.loads(ADDENDUM.read_bytes())}
    path = BASE/'week5_runs.json'
    data = json.loads(path.read_bytes())
    check(data['spec_sha256']==digest(SPEC) and data['protocol_sha256']==digest(CONFIG),'changed baseline')
    extra = json.loads((BASE/'week5_extension_runs.json').read_bytes())
    check(extra['extension_sha256']==digest(ADDENDUM) and extra['spec_sha256']==digest(SPEC)
          and extra['protocol_sha256']==digest(CONFIG),'extension mismatch')
    data['runs'].extend(extra['runs'])
    check([r['model'] for r in data['runs']]==list(models),'candidate coverage')
    with (BASE/'week5_evaluation_results.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    check(len(rows)==30,'row count')
    for index,run in enumerate(data['runs']):
        group = rows[10*index:10*index+10]
        check(run['digest']==models[run['model']] and run['smoke']['status']=='OK','model identity or smoke')
        for row,raw,item in zip(group,run['responses'],ITEMS,strict=True):
            check(row['model']==run['model'] and row['digest']==run['digest'],'revision')
            check(row['id']==item['id'] and row['category']==item['category'],'item')
            check(all(row[k]==str(v) for k,v in raw.items()),'raw result mismatch')
            check(row['reason'] and row['failure'] and row['score'] in ('0','1',''),'review')
            if raw['status']!='OK':
                check(raw['status']=='ERROR' and row['score']=='','error status')
                continue
            check(row['score'] in ('0','1'),'missing score')
            if item['item_type']=='capability_with_evidence':
                check(row['citation'] in ('0','1') and int(row['score'])<=int(row['citation']),'citation review')
                if row['citation']=='1':
                    check(item['evidence'].split()[0] in row['output'],'missing evidence label')
            if row['id'] in P['fixtures']:
                n = fixtures(row['id'],row['output'])
                check(n==int(row['numeric_pass']) and (n==3 or row['score']=='0'),'fixture mismatch')
        print(run['model'],json.dumps(summarize(group),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path)
    parser.add_argument('--extension',action='store_true')
    args=parser.parse_args()
    validate()
    if args.capture:
        capture(args.capture, args.extension)
    else:
        verify()
