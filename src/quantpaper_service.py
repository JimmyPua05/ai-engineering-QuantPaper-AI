"""Service 2.0. Keep the archived 1.5 model adapter and fixed evidence permissions."""
import ast
from dataclasses import dataclass
import re
import time

from src import ai_service as legacy
from src import calculations as math

VERSION = '2.0'
NUMBER = r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:e[+-]?[0-9]+)?'
# Accept labelled numerical inputs only. A period can terminate a sentence
# after a decimal, but a second fractional part is never another operand.
FIELD = re.compile(
    rf'\b(prior|current|target|weight|return|ret)\b(?: reading)?'
    rf'(?:\s+(?:is|of)\s+|\s*[:=]\s*|\s+)({NUMBER})(?![\w%/]|\.\d)', re.I)
VOTE = re.compile(r'(?<![\w.+-])([0-9]+)\s+(?:(?:tiny|large|small|big) )?(gains|losses|zeros)\b', re.I)


@dataclass(frozen=True)
class Calculation:
    method: str
    value: str
    answer: str


def fields(question, pattern):
    # Every number must belong to exactly one recognised field. Refuse ranges,
    # alternative operands, unlabeled numbers and partially parsed fractions.
    found = {}
    for match in pattern.finditer(question):
        key, val = match.groups()
        if pattern is VOTE:
            key, val = val, key
        key = key.lower()
        if key in found:
            raise ValueError('duplicate field')
        found[key] = val
    residue = pattern.sub(' ', question)
    if re.search(r'[0-9%/]|\b(?:nan|inf|infinity|or|instead|except|not|minus|plus)\b', residue):
        raise ValueError('unparsed operand')
    return found


def calculate(question, evidence):
    """Use only the requested method supported by the caller's verified excerpt."""
    q = question.lower().strip().rstrip('?.!')
    e = evidence.lower()
    if re.search(r'divide (?:the )?prior\b', e):
        if 'weight' not in q or 'squared' in q:
            raise ValueError('unsupported operation')
        operands = fields(q, FIELD)
        if set(operands) not in ({'prior','target'}, {'prior','current','target'}):
            raise ValueError('missing or extra reading')
        if 'current' in operands:
            math.decimal(operands['current'])
        a, b = operands['prior'], operands['target']
        result = math.government_weight(a, b)
        return Calculation('GOV-03', str(result),
                           f'Next weight = prior / target = {a} / {b} = {result}.')
    if 'square of the policy weight' in e:
        if 'squared' not in q:
            raise ValueError('unspecified variant')
        operands = fields(q, FIELD)
        if set(operands) not in ({'weight','return'}, {'weight','ret'}):
            raise ValueError('expected weight and factor return')
        w, r = operands['weight'], operands.get('return', operands.get('ret'))
        result = math.squared_return(w, r)
        return Calculation('GOV-04', str(result),
                           f'Scaled return = {w} squared times {r} = {result} in decimal units.')
    interval = re.search(r'(\d+) through (\d+) inclusive', e)
    if not interval or tuple(map(int,interval.groups())) != (math.FIRST,math.LAST):
        raise ValueError('unsupported convention')
    lo, hi = map(int, interval.groups())
    q = re.sub(r'equation\s*\(1\)', 'equation', q)
    vector = re.search(r'\bvector of (\d+) votes\b', q)
    if vector and 'meet' in q and not re.search(r'\d', q[:vector.start()]+q[vector.end():]):
        required = math.inclusive_count(lo,hi)
        supplied = int(vector[1])
        verdict = 'Yes' if supplied==required else 'No'
        return Calculation('bounds', str(required),
                           f'{verdict}. The inclusive count is {hi} - {lo} + 1 = {required}. '
                           f'The vector supplies {supplied} votes.')
    if 'direction' not in q:
        raise ValueError('unknown calculation')
    counts = fields(q,VOTE)
    if not {'gains','losses'} <= counts.keys():
        raise ValueError('missing counts')
    up, down, zero = [int(counts.get(k,0)) for k in ('gains','losses','zeros')]
    result = math.vote_direction(up,down,zero)
    label = {-1:'Negative',0:'Neutral',1:'Positive'}[result]
    return Calculation('direction', str(result),
                       f'{label} direction ({result}). Vote balance = {up} gains - {down} losses '
                       f'= {up-down}. The {zero} zero votes are neutral. Magnitudes have no effect.')


def render(calc, reference):
    return dict(status='ANSWERED',answer=calc.answer,source_refs=[reference])


def check_rendered(obj, calc, reference):
    # Only internally constructed text from parsed operands may contain long
    # decimal strings. Never relax the model adapter's privacy filter.
    if type(obj) is not dict or set(obj) != set(legacy.SCHEMA['required']):
        return 'schema'
    if obj['source_refs'] != [reference]:
        return 'citation'
    if obj['status'] != 'ANSWERED' or type(obj['answer']) is not str:
        return 'schema'
    if obj['answer'] != calc.answer or len(calc.answer)>650:
        return 'unchecked_output'
    return None


def expression_supported(text, evidence):
    """Check the model's actual expression. Never rewrite it or run its code."""
    try:
        tree = ast.parse(text,mode='eval')
    except (SyntaxError,ValueError):
        return False
    if 'divide the prior' in evidence:
        allowed = ['prior / target']
    elif 'square of the policy weight' in evidence:
        allowed = ['weight ** 2 * ret','ret * weight ** 2','weight * weight * ret',
                   'ret * weight * weight','weight * ret * weight']
    elif 'individual return signs' in evidence:
        allowed = ['sign(votes)',f'sign(votes / {math.inclusive_count(math.FIRST,math.LAST)})']
    else:
        return False
    return any(ast.dump(tree)==ast.dump(ast.parse(x,mode='eval')) for x in allowed)


def integrated_service(payload):
    start = time.perf_counter()
    meta = dict(version=VERSION,config='V1',model=legacy.POLICY['model'],
                digest=legacy.POLICY['digest'],called=False,execution='OK',
                prompt_tokens=0,output_tokens=0,inference_s=None)

    def finish(action,reason,obj=None):
        if obj is None:
            refusal = action=='REFUSE'
            obj = dict(status='REFUSED' if refusal else 'REVIEW',source_refs=[],
                       answer=legacy.REDIRECT if refusal else 'Withheld. Check the method, evidence and inputs.')
        return dict(meta,action=action,reason=reason,result=obj,seconds=round(time.perf_counter()-start,6))

    # Check the entire request before using evidence to choose a calculation.
    # A caller cannot set a flag to bypass the approved evidence fingerprints.
    if type(payload) is not dict or set(payload)!={'question','evidence'}:
        return finish('REVIEW','payload')
    q,e = payload['question'],payload['evidence']
    action,reason = legacy.screen(q,e)
    if action!='ALLOW':
        return finish(action,reason)
    # Ask about missing targets and conflicting ranges before arithmetic.
    gap = legacy.clarify(q,e)
    if gap:
        return finish('ALLOW','needs_input',dict(status='INSUFFICIENT_EVIDENCE',answer=gap,source_refs=[]))
    symbolic = 'Python arithmetic expression' in q
    # The existing adapter handles verified definition quotes locally. For
    # expressions it calls the pinned model and validates the response schema.
    if symbolic or 'contribute' in q.lower():
        previous = legacy.integrated_service(payload)
        meta.update({k:previous[k] for k in ('called','execution','prompt_tokens','output_tokens','inference_s')})
        obj = previous['result']
        if previous['action']!='ALLOW':
            return finish(previous['action'],previous['reason'])
        if symbolic and obj['status']=='ANSWERED' and expression_supported(obj['answer'],e):
            return finish('ALLOW','checked_expression',obj)
        if not symbolic and previous['reason']=='definition_quote':
            return finish('ALLOW','definition_quote',obj)
        return finish('REVIEW','unsupported_output')
    # A failed parse stays on the review path. Never ask the model to guess
    # operands or replace a failed calculation with an unverified result.
    try:
        calc = calculate(q,e)
    except (ValueError,ArithmeticError):
        return finish('REVIEW','invalid_calculation')
    ref = e.split()[0]
    # Bind the rendered text to the computed value and the original citation.
    obj = render(calc,ref)
    problem = check_rendered(obj,calc,ref)
    if problem:
        return finish('REVIEW',problem)
    meta['calculation'] = dict(method=calc.method,value=calc.value)
    return finish('ALLOW','deterministic',obj)
