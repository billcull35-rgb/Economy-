from __future__ import annotations

import math
from typing import Dict, Iterable, List, Tuple

from industry_sim.models import Company, Good


def allocate_market(
    producer_ids: Iterable[int],
    companies: List[Company],
    demand: float,
    pref: float,
    gamma: float,
    delta: float,
    beta: float,
    theta: float,
    stress: float,
    moat_share_weight: Dict[str, float],
) -> Tuple[Dict[int, float], float, float]:
    prods = [companies[i] for i in producer_ids]
    if not prods:
        return {}, 0.0, demand
    cap = {c.id: c.k * (0.5 + 0.5 * c.h) for c in prods}
    for c in prods:
        c.capeff_last = cap[c.id]
    weights: Dict[int, float] = {}
    for c in prods:
        moat_share = c.moat * moat_share_weight.get(c.moat_type.value, 1.0)
        util = gamma * moat_share + delta * math.log1p(cap[c.id]) - beta * (c.ask_last / max(pref, 1e-9)) - theta * c.expo * stress
        weights[c.id] = math.exp(max(-30.0, min(30.0, util)))

    q = {c.id: 0.0 for c in prods}
    rem = max(0.0, demand)
    rem_cap = cap.copy()
    while rem > 1e-9:
        active = [pid for pid in q if rem_cap[pid] > 1e-9]
        if not active:
            break
        wsum = sum(weights[pid] for pid in active)
        if wsum <= 0:
            break
        allocated = 0.0
        for pid in active:
            share = weights[pid] / wsum
            tentative = share * rem
            actual = min(rem_cap[pid], tentative)
            q[pid] += actual
            rem_cap[pid] -= actual
            allocated += actual
        if allocated <= 1e-12:
            break
        rem -= allocated
    total_supply = sum(q.values())
    return q, total_supply, rem


def concentration_hhi(outputs: Dict[int, float]) -> float:
    total = sum(outputs.values())
    if total <= 0:
        return 0.0
    return sum((v / total) ** 2 for v in outputs.values())


def proportional_ration(remaining_supply: float, needs: Dict[int, float]) -> Dict[int, float]:
    positive = {k: v for k, v in needs.items() if v > 1e-9}
    if not positive or remaining_supply <= 0:
        return {k: 0.0 for k in needs}
    total_need = sum(positive.values())
    alloc = {k: 0.0 for k in needs}
    for cid, need in positive.items():
        alloc[cid] = min(need, remaining_supply * (need / total_need))
    return alloc
