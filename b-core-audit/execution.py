"""Pure sizing helper for sell-first re-entry. Dollar amounts, before fees.
Caller supplies confirmed balances only. No broker credentials or order API.
"""
from math import isfinite
def reentry(b_safe, b_risky, diversified, settled_available, prior_weight,
            upper=.7, target=.6, pending=False):
    values=(b_safe,b_risky,diversified,settled_available,prior_weight)
    if not all(isfinite(v) and v>=0 for v in values) or prior_weight>1:
        raise ValueError('invalid confirmed balance')
    if pending:
        return dict(action='reconcile',amount=0.)
    b=b_safe+b_risky
    total=b+diversified
    trigger=total and (prior_weight>=upper or b>=upper*total)
    transfer=max(0.,b-target*total) if trigger else 0.
    if transfer:
        return dict(action='reserve_for_diversifiers',amount=transfer)
    return dict(action='buy_risk',amount=min(b_safe,settled_available))
