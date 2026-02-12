from __future__ import annotations

import math
from typing import Dict, List, Tuple

from industry_sim.models import (
    FAMILY_GOOD,
    Company,
    MacroState,
    Player,
    Posture,
    RiskStance,
    TurnRecord,
    clamp,
)
from industry_sim.params import Params


def update_controls(players: List[Player], companies: List[Company]) -> None:
    for p in players:
        p.controlled.clear()
        for c in companies:
            if p.own.get(c.id, 0.0) >= 0.5:
                p.controlled.add(c.id)


def compute_overload(players: List[Player], companies: List[Company], params: Params) -> Dict[int, float]:
    comp_map = {c.id: c for c in companies}
    out: Dict[int, float] = {}
    for p in players:
        total_comp = 0.0
        for cid in p.controlled:
            c = comp_map[cid]
            comp0 = float(params.get("families", c.family.value, default={}).get("comp0", 1.0))
            total_comp += comp0 * (1 + float(params.get("overload", "k_log", default=0.1)) * math.log1p(c.k))
        bw = float(params.get("overload", "BW0", default=5.0)) + float(params.get("overload", "BW_per_level", default=1.0)) * p.mb
        p.overload = max(0.0, total_comp / max(bw, 1e-6) - 1.0)
        out[p.id] = p.overload
    return out


def resolve_financials(
    turn: int,
    companies: List[Company],
    players: List[Player],
    macro: MacroState,
    params: Params,
) -> Tuple[Dict[int, float], Dict[int, float], Dict[int, float], Dict[int, float]]:
    fam = params.get("families", default={})
    stances = params.get("stances", default={})
    risk_cfg = params.get("risk", default={})
    tax_rate = float(params.get("tax", "rate", default=0.25))
    payout_base = params.get("dividends", "family_payout", default={})

    ownership = {(p.id, c.id): p.own.get(c.id, 0.0) for p in players for c in companies}
    controls = {(p.id, c.id): (c.id in p.controlled) for p in players for c in companies}

    holding_interest: Dict[int, float] = {}
    holding_overhead: Dict[int, float] = {}

    for c in companies:
        fc_mult = float(stances.get("m_people", {}).get(c.people_stance.value, 1.0))
        fc = float(fam.get(c.family.value, {}).get("fc_base", 0.1)) * c.k * fc_mult
        cc_mult = float(risk_cfg.get("compliance_multiplier", {}).get(c.risk_stance.value, 1.0))
        compliance_cost = cc_mult * c.k * float(risk_cfg.get("cc_per_k", 0.03))
        event_base = float(risk_cfg.get("event_base", 0.02))
        risk_add = float(risk_cfg.get("event_add", {}).get(c.risk_stance.value, 0.0))
        p_event = clamp(event_base + risk_add + c.integration_turns_remaining * 0.01, 0.0, 0.9)
        event_cost = float(risk_cfg.get("event_cost_per_k", 0.1)) * c.k if p_event > 0.5 else 0.0

        leverage = c.debt / max(c.cash + 1.0, 1.0)
        ri = float(params.get("interest", "base", default=0.02)) * macro.ir + float(params.get("interest", "lev_mult", default=0.02)) * leverage
        interest = c.debt * ri

        revenue = c.realized_price * c.output
        variable = c.uvc * c.output
        op0 = revenue - variable - fc
        pretax = op0 - compliance_cost - event_cost - interest
        tax = tax_rate * pretax if pretax > 0 else 0.0
        ni = pretax - tax
        c.revenue = revenue
        c.net_income = ni
        c.cash += ni

        cap_cfg = params.get("capacity_dynamics", default={})
        if c.capacity_stance.value == "Build":
            c.h = clamp(c.h + float(cap_cfg.get("h_up", 0.01)), 0.0, 1.0)
            c.k = max(0.0, c.k + float(cap_cfg.get("k_build", 0.5)))
        elif c.capacity_stance.value == "Sweat":
            c.h = clamp(c.h - float(cap_cfg.get("h_down", 0.01)), 0.0, 1.0)
            c.k = max(0.0, c.k - float(cap_cfg.get("k_wear", 0.2)))

        eff_drift = float(stances.get("eff_drift", {}).get(c.people_stance.value, 0.0)) - (0.01 if c.h < 0.3 else 0.0)
        c.eff = clamp(c.eff + eff_drift, 0.0, 1.0)

        payout = float(payout_base.get(c.family.value, 0.2))
        controller = next((p for p in players if c.id in p.controlled), None)
        if controller is not None:
            posture_mult = float(params.get("dividends", "posture_multiplier", default={}).get(controller.posture.value, 1.0))
            payout *= posture_mult
        payout *= 1.0 + 0.3 * c.press
        payout = clamp(payout, 0.0, 1.0)
        c.dividend = max(0.0, ni) * payout
        c.cash -= c.dividend

        c.trail_earnings.append(ni)
        c.trail_sales.append(revenue)

        margin = (revenue - variable) / revenue if revenue > 0 else 0.0
        c.heat = clamp(c.heat * (1.0 - float(params.get("regulation", "heat_decay", default=0.05))) + max(0.0, margin - 0.3) * 0.1 + (0.03 if c.risk_stance == RiskStance.IGNORE else 0.0), 0.0, 1.0)

    for p in players:
        h_int = p.hdebt * float(params.get("interest", "holding_base", default=0.015)) * macro.ir
        h_ov = float(params.get("overload", "overhead_base", default=5.0)) + float(params.get("overload", "overhead_scale", default=5.0)) * p.overload + len(p.controlled) * 0.5
        holding_interest[p.id] = h_int
        holding_overhead[p.id] = h_ov

    hni: Dict[int, float] = {}
    for p in players:
        acc = 0.0
        for c in companies:
            own = p.own.get(c.id, 0.0)
            if c.id in p.controlled:
                acc += own * c.net_income
            else:
                acc += own * c.dividend
        acc -= holding_interest[p.id]
        acc -= holding_overhead[p.id]
        hni[p.id] = acc

    return hni, holding_interest, holding_overhead, controls


def update_hre_and_record(
    turn: int,
    players: List[Player],
    companies: List[Company],
    hni: Dict[int, float],
    holding_interest: Dict[int, float],
    holding_overhead: Dict[int, float],
    controls: Dict[tuple[int, int], bool],
) -> TurnRecord:
    before = {p.id: p.hre for p in players}
    for p in players:
        p.hre += hni[p.id]
    after = {p.id: p.hre for p in players}
    ownership = {(p.id, c.id): p.own.get(c.id, 0.0) for p in players for c in companies}
    return TurnRecord(
        turn=turn,
        hni=hni,
        hre_before=before,
        hre_after=after,
        holding_interest=holding_interest,
        holding_overhead=holding_overhead,
        controls=controls,
        ownership=ownership,
    )


def update_valuations(companies: List[Company], params: Params) -> None:
    val = params.get("valuation", default={})
    smooth = float(val.get("smoothing", 0.4))
    pe = float(val.get("pe_multiple", 8.0))
    floor_sales = float(val.get("sales_floor_mult", 0.2))
    floor_book = float(val.get("book_floor_mult", 0.1))
    for c in companies:
        e = sum(c.trail_earnings) / len(c.trail_earnings) if c.trail_earnings else 0.0
        eps = e / max(c.shares, 1e-6)
        if e > 0:
            target = max(0.05, eps * pe)
        else:
            sales_ps = (sum(c.trail_sales) / max(1, len(c.trail_sales))) / max(c.shares, 1e-6)
            book_ps = max(0.0, (c.cash - c.debt) / max(c.shares, 1e-6))
            target = max(0.05, floor_sales * sales_ps + floor_book * book_ps)
        c.stock_price = max(0.01, (1.0 - smooth) * c.stock_price + smooth * target)
