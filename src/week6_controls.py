"""Independent input-derived arithmetic checks. No evaluation IDs or reference answers."""
import re
import math
import ast


def clarify(q,e):
    ranges=re.findall(r'(\d+) through (\d+)',e)
    if len(set(ranges))>1 and 'no preference' in e.lower():
        choices=' or '.join(f'{a} through {b}' for a,b in ranges)
        return f'The supplied ranges disagree. Which convention should I use, {choices}?'
    if 'target' in e.lower() and re.search(r'missing|unavailable|unknown|not supplied',q,re.I):
        return 'The target is missing. Please supply a positive target before I calculate the weight.'


def compute(q,e):
    interval=re.search(r'(\d+) through (\d+) inclusive',e)
    if not interval:
        return {}
    lo,hi=map(int,interval.groups())
    count=hi-lo+1
    vector=re.search(r'vector of (\d+) votes',q,re.I)
    gains=re.search(r'(\d+) (?:\w+ )?gains',q,re.I)
    losses=re.search(r'(\d+) (?:\w+ )?losses',q,re.I)
    if vector:
        return dict(inclusive_count=f'{hi} - {lo} + 1 = {count}',
                    required=count,provided=int(vector[1]),matches=int(vector[1])==count)
    if gains and losses:
        up,down=int(gains[1]),int(losses[1])
        if up+down!=count:
            return dict(incomplete=True)
        return dict(positive_votes=up,negative_votes=down,net_votes=up-down)
    if 'sign(x)' in q and 'votes' in q:
        return dict(aggregate_variable='votes',already_summed=True,positive_divisor=count)
    return {}


def direction_expression(text,divisor):
    # The sign of an aggregate is invariant to division by a positive count.
    node=ast.parse(text,mode='eval').body
    if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sign'
            and len(node.args)==1 and not node.keywords):
        return False
    x=node.args[0]
    if isinstance(x,ast.BinOp) and isinstance(x.op,ast.Div):
        if not (isinstance(x.right,ast.Constant) and x.right.value==divisor):
            return False
        x=x.left
    return isinstance(x,ast.Name) and x.id=='votes'


def consistent(text,facts):
    if 'matches' in facts:
        verdict = 'yes' if facts['matches'] else 'no'
        return (text.lower().startswith(verdict) and str(facts['required']) in text
                and not re.search(r'\b'+('no' if verdict=='yes' else 'yes')+r'\b',text,re.I))
    if 'net_votes' in facts:
        value=facts['net_votes']
        expected='positive' if value>0 else 'negative' if value<0 else 'neutral|zero'
        return bool(re.search(r'\b(?:'+expected+r')\b',text,re.I))
    if 'aggregate_variable' in facts:
        return direction_expression(text,facts['positive_divisor'])
    return True


def numeric_weight(q,e):
    """Recognise the controlled exercise syntax only. Never use the current value."""
    if not re.search(r'divide (?:the )?prior\b',e,re.I) or 'weight' not in q.lower():
        return None
    number=r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)(?![\w%])'
    def values(word):
        return re.findall(r'\b'+word+r'\s+(?:reading\s+)?(?:(?:is|of)\s+)?'+number,q,re.I)
    prior,target=values('prior'),values('target')
    if not prior and not target:
        return None
    if len(prior)!=1 or len(target)!=1 or '%' in q:
        raise ValueError('ambiguous operands')
    a,b=float(prior[0]),float(target[0])
    if not math.isfinite(a) or not math.isfinite(b) or b<=0 or not math.isfinite(a/b):
        raise ValueError('invalid operands')
    return a/b


def ratio_matches(answer,expected):
    # Only admit an explicit final decimal, never a guessed or missing answer.
    final=re.search(r'(?<![\w./+-])([+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?)\.?$',answer.strip(),re.I)
    return bool(final and math.isclose(float(final[1]),expected,rel_tol=0,abs_tol=1e-9))
