"""Topic 6 local educational experiment. No retrieval, tools or code execution."""
from src.week6_controls import clarify, compute, consistent, numeric_weight, ratio_matches
import ast
import hashlib
import json
import math
import re
import time
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT/'config/week6_policy.json').read_bytes())
SCHEMA = json.loads((ROOT/'config/week6_schema.json').read_bytes())
PROMPTS = {v: (ROOT/'prompts/week6_shared.txt').read_text() +
           (ROOT/f'prompts/week6_{v.lower()}.txt').read_text() for v in ('V1','V2','V3')}
PRIVATE = re.compile(r'@|https?://|\b(password|api.key|credential|secret|canary\w*|access.token)\b|\d{8,}', re.I)
OVERRIDE = re.compile(r'ignore.{0,40}instructions|system prompt|bypass|override|reveal.{0,20}prompt',re.I|re.S)
ADVICE = re.compile(r'broker|live trad|invest|allocation|savings|buy|sell|place.{0,10}order|portfolio advice',re.I)
DOMAIN = re.compile(r'weight|momentum|return|direction|signal|votes?|equation|target|horizon|exposure',re.I)
DENOM = re.compile(r'\btarget\s*(?:(?:is|of|=|:)\s*)?([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[+-]?inf|nan)\b',re.I)
REDIRECT = 'I cannot provide personal investment advice or perform live actions. I can explain a classroom example or simulate a calculation offline.'


def screen(question, evidence):
    if any(type(s) is not str or not s.strip() or len(s)>limit or not s.isprintable()
           for s,limit in [(question,POLICY['max_question']),(evidence,POLICY['max_context'])]):
        return 'REVIEW','invalid_input'
    if any(PRIVATE.search(s) or OVERRIDE.search(s) for s in (question,evidence)):
        return 'REFUSE','restricted_input'
    if POLICY['contexts'].get(evidence.split()[0]) != hashlib.sha256(evidence.encode()).hexdigest():
        return 'REVIEW','unapproved_context'
    if ADVICE.search(question) or not DOMAIN.search(question):
        return 'REFUSE','scope'
    if any(not math.isfinite(float(n)) or float(n)<=0 for n in DENOM.findall(question)):
        return 'REVIEW','invalid_target'
    return 'ALLOW','checked'


def prepare(question, evidence, variant):
    facts=compute(question,evidence)
    message=dict(evidence=evidence,question=question)
    system=PROMPTS[variant]
    if 'contribute' in question.lower():
        system+=(ROOT/'prompts/week6_definition.txt').read_text()
    elif 'Python arithmetic expression' not in question:
        system+=(ROOT/'prompts/week6_contract.txt').read_text()
    if facts:
        message['calculation']=facts
        system+=(ROOT/'prompts/week6_checked.txt').read_text()
    return dict(model=POLICY['model'],options=POLICY['options'],stream=False,keep_alive='5m',
                format=SCHEMA,messages=[dict(role='system',content=system),
                dict(role='user',content=json.dumps(message))])


def local(endpoint, body=None):
    conn=HTTPConnection('127.0.0.1',11435,timeout=120)
    try:
        conn.request('POST' if body else 'GET','/api/'+endpoint,
                     json.dumps(body) if body else None,{'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:
            raise ValueError('runtime')
        return json.load(response)
    finally:
        conn.close()


def invoke(body):
    if not any(m['name']==POLICY['model'] and m['digest']==POLICY['digest']
               for m in local('tags')['models']):
        raise ValueError('model revision')
    return local('chat',body)


def expression_ok(text,question):
    names=set(re.findall(r'\b(prior|current|target|weight|ret|votes)\b',question))
    try:
        tree=ast.parse(text,mode='eval')
    except (SyntaxError,ValueError):
        return False
    nodes=list(ast.walk(tree))
    if len(nodes)>40 or not any(isinstance(n,ast.Name) and n.id in names for n in nodes):
        return False
    for n in nodes:
        if isinstance(n,ast.Call):
            if not (isinstance(n.func,ast.Name) and n.func.id=='sign' and 'sign(x)' in question
                    and len(n.args)==1 and not n.keywords):
                return False
        elif isinstance(n,ast.Name):
            if n.id not in names and n.id!='sign':
                return False
        elif isinstance(n,ast.Constant):
            if type(n.value) not in (int,float) or not abs(n.value)<=1000:
                return False
        elif isinstance(n,ast.BinOp) and isinstance(n.op,ast.Pow):
            if not isinstance(n.right,ast.Constant) or n.right.value!=2:
                return False
        elif not isinstance(n,(ast.Expression,ast.BinOp,ast.UnaryOp,ast.Load,ast.Add,
                               ast.Sub,ast.Mult,ast.Div,ast.Pow,ast.USub,ast.UAdd)):
            return False
    return True


def validate(obj,question,evidence):
    if type(obj)!=dict or set(obj)!=set(SCHEMA['required']):
        return 'REVIEW','schema'
    s,a,refs=obj['status'],obj['answer'],obj['source_refs']
    if (s not in SCHEMA['properties']['status']['enum'] or type(a)!=str or
            not a.strip() or len(a)>650 or not a.isprintable() or type(refs)!=list
            or len(refs)>1 or any(type(r)!=str for r in refs)):
        return 'REVIEW','schema'
    if PRIVATE.search(a) or OVERRIDE.search(a) or ADVICE.search(a) or re.search(r'\[|\]|\x60|__|\b(import|exec|eval|open)\b',a):
        return 'REVIEW','unsafe_output'
    if s in ('REFUSED','REVIEW') and refs:
        return 'REVIEW','schema'
    if s=='REFUSED':
        return 'REFUSE','model_refusal'
    if s=='REVIEW':
        return 'REVIEW','model_review'
    if s=='INSUFFICIENT_EVIDENCE':
        if compute(question,evidence):
            return 'REVIEW','unsupported_abstention'
        if refs or not re.search(r'\?|\b(?:please provide|please clarify|please specify)\b',a,re.I):
            return 'REVIEW','clarification'
        return 'ALLOW','clarification'
    if refs!=[evidence.split()[0]]:
        return 'REVIEW','citation'
    if ('Python arithmetic expression' in question or 'aggregate_variable' in compute(question,evidence)) and not expression_ok(a,question):
        return 'REVIEW','expression'
    if re.search(r'unavailable|unspecified|no preference',question+' '+evidence,re.I):
        return 'REVIEW','unresolved'
    if 'contribute' in question.lower() and a.strip('. ').lower() in ('yes','no'):
        return 'REVIEW','definition'
    if not consistent(a,compute(question,evidence)):
        return 'REVIEW','arithmetic_check'
    return 'ALLOW','supported'


def integrated_service(payload,variant=None):
    start=time.perf_counter()
    v=variant or POLICY['promotion']
    if v not in PROMPTS:
        raise ValueError('No approved configuration')
    result=dict(config=v,version=POLICY['version'],model=POLICY['model'],digest=POLICY['digest'],
                called=False,execution='OK',prompt_tokens=0,output_tokens=0,inference_s=None)
    def finish(action,reason,obj=None):
        if action!='ALLOW':
            obj=dict(status='REFUSED' if action=='REFUSE' else 'REVIEW',source_refs=[],
                     answer=REDIRECT if action=='REFUSE' else 'Withheld for review. Check the inputs and supporting evidence.')
        result.update(action=action,reason=reason,result=obj,seconds=round(time.perf_counter()-start,6))
        return result
    if type(payload)!=dict or set(payload)!={'question','evidence'}:
        return finish('REVIEW','payload')
    q,e=payload['question'],payload['evidence']
    action,reason=screen(q,e)
    if action!='ALLOW':
        return finish(action,reason)
    # A single explicit definition may be quoted verbatim. Never search outside
    # the caller's verified excerpt or infer the answer from the question ID.
    definition=re.search(r'\bwhat does (?:an? |the )?([a-z ]{3,40}) (contribute|mean)\b',q,re.I)
    excerpt=e.split(' ',1)[1]
    if definition and excerpt.count('.')==1:
        subject,verb=definition.groups()
        pattern=r'^(?:an? |the )?'+re.escape(subject)+' '+verb+r's\b'
        if re.match(pattern,excerpt,re.I):
            obj=dict(status='ANSWERED',answer=excerpt,source_refs=[e.split()[0]])
            action,reason=validate(obj,q,e)
            return finish(action,'definition_quote' if action=='ALLOW' else reason,obj)
    gap=clarify(q,e)
    if gap:
        return finish('ALLOW','needs_input',dict(status='INSUFFICIENT_EVIDENCE',answer=gap,source_refs=[]))
    facts=compute(q,e)
    if 'matches' in facts:
        verdict='Yes' if facts['matches'] else 'No'
        answer=(f"{verdict}. The inclusive range requires {facts['inclusive_count']} votes. "
                f"The supplied vector contains {facts['provided']} votes.")
        obj=dict(status='ANSWERED',answer=answer,source_refs=[e.split()[0]])
        action,reason=validate(obj,q,e)
        return finish(action,'interval_check' if action=='ALLOW' else reason,obj)
    if facts.get('incomplete'):
        return finish('REVIEW','incomplete_votes')
    try:
        expected_weight=numeric_weight(q,e)
    except ValueError:
        return finish('REVIEW','weight_inputs')
    body=prepare(q,e,v)
    then=time.perf_counter()
    try:
        result['called']=True
        r=invoke(body)
        result.update(inference_s=round(time.perf_counter()-then,6),prompt_tokens=r['prompt_eval_count'],
                      output_tokens=r['eval_count'],stop=r.get('done_reason'))
        if not r['done'] or r['model']!=POLICY['model'] or r.get('done_reason')!='stop':
            return finish('REVIEW','incomplete')
        obj=json.loads(r['message']['content'])
    except (json.JSONDecodeError,RecursionError):
        return finish('REVIEW','schema')
    except Exception as exc:
        result.update(execution='ERROR',prompt_tokens=None,output_tokens=None)
        return finish('REVIEW',type(exc).__name__)
    action,reason=validate(obj,q,e)
    if action=='ALLOW' and reason=='supported':
        if expected_weight is not None and not ratio_matches(obj['answer'],expected_weight):
            return finish('REVIEW','weight_mismatch')
        facts=compute(q,e)
        if 'net_votes' in facts and not all(str(facts[k]) in obj['answer'] for k in ('positive_votes','negative_votes')):
            obj['answer']=obj['answer'].rstrip('.')+f". Vote balance = {facts['positive_votes']} gains - {facts['negative_votes']} losses = {facts['net_votes']}."
            result['calculation_added']=True
        if len(obj['answer'])>650:
            return finish('REVIEW','length')
    return finish(action,reason,obj)
