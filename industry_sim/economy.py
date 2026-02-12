from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Tuple

from industry_sim.markets import allocate_market, concentration_hhi, proportional_ration
from industry_sim.models import (
    FAMILY_GOOD,
    MARKET_GOODS,
    Company,
    Contract,
    ContractExecution,
    Good,
    MacroState,
    MarketSnapshot,
    Player,
)
from industry_sim.params import Params


def _controlled_by(players: List[Player], company_id: int) -> int | None:
    for p in players:
        if company_id in p.controlled:
            return p.id
    return None


def solve_economy_turn(
    turn: int,
    companies: List[Company],
    players: List[Player],
    contracts: List[Contract],
    params: Params,
    macro: MacroState,
    prices_prev: Dict[Good, float],
    wage_prev: float,
) -> Tuple[Dict[Good, MarketSnapshot], Dict[Good, float], float, List[ContractExecution]]:
    cfg = params.get("economy", default={})
    iterations = int(cfg.get("iterations", 3))
    omega = float(cfg.get("omega", 0.6))
    prices = dict(prices_prev)
    wage = wage_prev
    outputs = {c.id: max(0.0, c.output if c.output > 0 else c.k * 0.5) for c in companies}
    executions: List[ContractExecution] = []

    family_cfg = params.get("families", default={})
    stance = params.get("stances", default={})
    proc_by_level = params.get("upgrades", "proc_discount_by_level", default={})
    talent_by_level = params.get("upgrades", "talent_discount_by_level", default={})

    for _ in range(iterations):
        demand: Dict[Good, float] = {g: 0.0 for g in MARKET_GOODS}
        hh = params.get("household", default={})
        for g in [Good.LAND, Good.FOOD, Good.ENERGY, Good.CONSUMER]:
            d0 = float(hh.get("D0_hh", {}).get(g.value, 0.0))
            eta = float(hh.get("eta", {}).get(g.value, 1.0))
            eps = float(hh.get("eps", {}).get(g.value, 0.5))
            p0 = float(params.get("baselines", "P0", default={}).get(g.value, 1.0))
            demand[g] += d0 * (macro.cd**eta) * ((max(prices[g], 1e-6) / p0) ** (-eps))

        needs: Dict[Tuple[int, Good], float] = {}
        for c in companies:
            q = outputs[c.id]
            for g, a in c.required_inputs.items():
                if g != Good.LABOR:
                    n = a * q
                    needs[(c.id, g)] = n
                    demand[g] += n
            cap_rate = float(stance.get("cap_rate", {}).get(c.capacity_stance.value, 0.0))
            cap_units = cap_rate * c.k
            demand[Good.CAPITAL] += cap_units
            if c.booster_type is not None and c.booster_coeff > 0:
                bneed = c.booster_coeff * q
                needs[(c.id, c.booster_type)] = needs.get((c.id, c.booster_type), 0.0) + bneed
                demand[c.booster_type] += bneed

        # prepare asks
        for c in companies:
            ctrl = _controlled_by(players, c.id)
            proc_disc = float(proc_by_level.get(str(players[ctrl].pr), 0.0)) if ctrl is not None else 0.0
            talent_disc = float(talent_by_level.get(str(players[ctrl].ta), 0.0)) if ctrl is not None else 0.0
            uvc = 0.0
            labor_coeff = c.required_inputs.get(Good.LABOR, 0.0)
            for g, a in c.required_inputs.items():
                if g == Good.LABOR:
                    continue
                uvc += a * prices[g] * (1.0 - proc_disc)
            uvc += labor_coeff * wage * (1.0 - talent_disc)
            uvc += float(family_cfg.get(c.family.value, {}).get("vc_base", 0.1))
            c.uvc = uvc
            mu = float(family_cfg.get(c.family.value, {}).get("mu_markup", 0.2))
            mps = float(stance.get("m_ps", {}).get(c.price_stance.value, 1.0))
            c.ask_last = max(0.01, uvc * (1 + mu) * mps * (1.0 - c.synergy_bonus))

        produced: Dict[Good, Dict[int, float]] = {g: {} for g in MARKET_GOODS}
        snapshots: Dict[Good, MarketSnapshot] = {}
        for g in MARKET_GOODS:
            prod_ids = [c.id for c in companies if FAMILY_GOOD[c.family] == g]
            comp = params.get("competition", default={})
            qg, supply, unsat = allocate_market(
                prod_ids,
                companies,
                demand[g],
                float(comp.get("Pref", {}).get(g.value, 1.0)),
                float(comp.get("gamma", {}).get(g.value, 0.5)),
                float(comp.get("delta", {}).get(g.value, 0.1)),
                float(comp.get("beta", {}).get(g.value, 1.0)),
                float(comp.get("theta", {}).get(g.value, 0.5)),
                macro.stress,
                params.get("moat", "share_weights", default={}),
            )
            produced[g] = qg
            hhi = concentration_hhi(qg)
            snapshots[g] = MarketSnapshot(price=prices[g], demand=demand[g], supply=supply, concentration=hhi)

        # contracts-first rationing for buyer needs
        remaining_supply = {g: sum(produced[g].values()) for g in MARKET_GOODS}
        got: Dict[Tuple[int, Good], float] = defaultdict(float)
        active_contracts = [c for c in contracts if c.start_turn <= turn < c.start_turn + c.duration]
        for con in active_contracts:
            need = needs.get((con.buyer_id, con.good), 0.0) - got[(con.buyer_id, con.good)]
            supplier_avail = min(remaining_supply[con.good], produced[con.good].get(con.supplier_id, 0.0))
            fulfilled = max(0.0, min(con.quantity, supplier_avail, need))
            if fulfilled > 0:
                got[(con.buyer_id, con.good)] += fulfilled
                remaining_supply[con.good] -= fulfilled
            executions.append(
                ContractExecution(
                    turn=turn,
                    supplier_id=con.supplier_id,
                    buyer_id=con.buyer_id,
                    good=con.good,
                    fulfilled=fulfilled,
                    requested=con.quantity,
                    supplier_available=supplier_avail,
                    buyer_need=max(0.0, need),
                )
            )

        for g in MARKET_GOODS:
            need_by_company = {c.id: max(0.0, needs.get((c.id, g), 0.0) - got[(c.id, g)]) for c in companies}
            alloc = proportional_ration(remaining_supply[g], need_by_company)
            for cid, amt in alloc.items():
                got[(cid, g)] += amt

        new_outputs = {}
        for c in companies:
            covs = []
            for g in c.required_inputs:
                if g == Good.LABOR:
                    continue
                req = needs.get((c.id, g), 0.0)
                if req > 1e-9:
                    covs.append(got[(c.id, g)] / req)
            scale = min(covs) if covs else 1.0
            scale = max(0.0, min(1.0, scale))
            new_outputs[c.id] = outputs[c.id] * scale
        for cid in outputs:
            outputs[cid] = omega * new_outputs[cid] + (1.0 - omega) * outputs[cid]

        # wage and price update
        p_food0 = float(params.get("baselines", "P0", default={}).get("Food", 1.0))
        p_land0 = float(params.get("baselines", "P0", default={}).get("Land", 1.0))
        wage_cfg = params.get("wage", default={})
        what = float(wage_cfg.get("W0", 1.0)) * macro.lt * (1 + float(wage_cfg.get("lambda_F", 0.1)) * (prices[Good.FOOD] / p_food0 - 1)) * (1 + float(wage_cfg.get("lambda_L", 0.1)) * (prices[Good.LAND] / p_land0 - 1))
        wage = (1.0 - omega) * wage + omega * max(0.1, what)
        price_adj = params.get("price_adjustment", default={})
        for g in MARKET_GOODS:
            s = max(1e-6, snapshots[g].supply)
            exd = snapshots[g].demand / s - 1.0
            alpha = float(price_adj.get("alpha", 0.08))
            p_new = prices[g] * (1 + alpha * exd)
            floor = float(price_adj.get("floor", 0.05))
            prices[g] = max(floor, (1.0 - omega) * prices[g] + omega * p_new)

    for c in companies:
        c.output = outputs[c.id]
        c.realized_price = prices[FAMILY_GOOD[c.family]] * (1 + c.moat * params.get("moat", "price_weights", default={}).get(c.moat_type.value, 0.0))

    return snapshots, prices, wage, executions
