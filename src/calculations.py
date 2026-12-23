"""Reviewed Week 6 methods. No model, filesystem or evaluation dependencies."""
from decimal import Decimal, InvalidOperation, localcontext

# Equation (1) uses both endpoints. The conflicting prose range must be
# clarified by the caller before using this convention.
FIRST, LAST = 10, 260


def decimal(value):
    """Accept finite numeric operands within the supported classroom range."""
    if type(value) not in (str, int, float, Decimal):
        raise ValueError('numeric input required')
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('invalid number') from exc
    if not n.is_finite() or (n and not -100 <= n.adjusted() <= 100):
        raise ValueError('unsupported magnitude')
    return n


def government_weight(prior, target):
    """GOV-03. Caller supplies the reading at t-1. Current data is never used."""
    a, b = decimal(prior), decimal(target)
    if b <= 0:
        raise ValueError('target must be positive')
    # Local precision keeps division independent of notebook decimal settings.
    with localcontext() as ctx:
        ctx.prec = 40
        return a / b


def squared_return(weight, factor_return):
    """GOV-04. Returns use decimal units."""
    with localcontext() as ctx:
        ctx.prec = 40
        return decimal(weight) ** 2 * decimal(factor_return)


def inclusive_count(first, last):
    if type(first) is not int or type(last) is not int or first < 1 or last < first:
        raise ValueError('invalid inclusive horizons')
    return last - first + 1


def vote_direction(gains, losses, zeros=0):
    counts = (gains, losses, zeros)
    if any(type(x) is not int or x < 0 for x in counts):
        raise ValueError('nonnegative integer counts required')
    if sum(counts) != inclusive_count(FIRST, LAST):
        raise ValueError('incomplete or excessive vote count')
    # The positive divisor cannot change the sign. Zero votes affect the
    # required count but contribute nothing to the balance.
    return (gains > losses) - (gains < losses)


def momentum_direction(returns):
    """ATS-01/02. One supplied T-1 return per horizon in ascending order."""
    if not isinstance(returns, (list, tuple)) or len(returns) != inclusive_count(FIRST, LAST):
        raise ValueError('exactly one return per Equation (1) horizon required')
    values = [decimal(x) for x in returns]
    return vote_direction(sum(x > 0 for x in values), sum(x < 0 for x in values),
                          sum(x == 0 for x in values))
