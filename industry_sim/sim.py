from __future__ import annotations

import random
from typing import Dict, List

from industry_sim.ai import apply_directives
from industry_sim.economy import solve_economy_turn
from industry_sim.finance import compute_overload, resolve_financials, update_controls, update_hre_and_record, update_valuations
from industry_sim.mna import resolve_mna
from industry_sim.models import (
    FAMILY_GOOD,
    FOUNDATIONAL_GOODS,
    MARKET_GOODS,
    CapacityStance,
    Company,
    Contract,
    Family,
    Good,
    MacroState,
    MoatType,
    PeopleStance,
    Player,
    Posture,
    PriceStance,
    RiskStance,
    SimulationResult,
    clamp,
)
from industry_sim.params import Params, load_params


def _family_list() -> List[Family]:
    return [
        Family.LAND_HOUSING,
        Family.FOOD_AGRI,
        Family.ENERGY_UTIL,
        Family.CAPITAL_MFG,
        Family.LOGISTICS,
        Family.RETAIL,
        Family.FINANCE,
        Family.TECH,
    ]


def initialize_universe(params: Params, rng: random.Random, num_companies: int) -> tuple[List[Company], List[Player]]:
    families = _family_list()
    companies: List[Company] = []
    for i in range(num_companies):
        fam = families[i % len(families)]
        req_choices = [g for g in FOUNDATIONAL_GOODS]
        g1 = rng.choice(req_choices)
        g2 = rng.choice(req_choices)
        while g2 == g1:
            g2 = rng.choice(req_choices)
        required = {g1: rng.uniform(0.2, 0.8), g2: rng.uniform(0.2, 0.8)}
        booster = rng.choice([Good.FREIGHT, Good.CREDIT, Good.SOFTWARE, None])
        c = Company(
            id=i,
            family=fam,
            required_inputs=required,
            booster_type=booster,
            booster_coeff=rng.uniform(0.0, 0.3) if booster else 0.0,
            k=rng.uniform(10, 30),
            h=rng.uniform(0.6, 1.0),
            eff=rng.uniform(0.4, 0.9),
            moat=rng.uniform(0.0, 1.0),
            moat_type=rng.choice(list(MoatType)),
            expo=rng.uniform(0.0, 1.0),
            cash=rng.uniform(20, 80),
            debt=rng.uniform(5, 40),
            shares=rng.uniform(80, 150),
            stock_price=rng.uniform(2, 8),
            heat=rng.uniform(0.0, 0.3),
            press=rng.uniform(0.0, 1.0),
            price_stance=PriceStance.BALANCED,
            capacity_stance=CapacityStance.MAINTAIN,
            people_stance=PeopleStance.HOLD,
            risk_stance=RiskStance.EDGE,
        )
        companies.append(c)

    player_cash = float(params.get("players", "start_cash", default=400.0))
    players = [
        Player(id=0, name="Alpha", hcash=player_cash, hdebt=50.0, hre=0.0, mb=2, cm=2, ma=2, pr=2, rc=2, ta=2, posture=Posture.OPTIMIZE),
        Player(id=1, name="Beta", hcash=player_cash, hdebt=50.0, hre=0.0, mb=2, cm=2, ma=2, pr=2, rc=2, ta=2, posture=Posture.OPTIMIZE),
    ]

    # foundation draft
    draft_pool = rng.sample(companies, k=min(8, len(companies)))
    for p in players:
        pick = max(draft_pool, key=lambda c: c.cash)
        p.own[pick.id] = 0.55
        draft_pool.remove(pick)

    return companies, players


def update_macro(macro: MacroState, params: Params, rng: random.Random) -> None:
    dials = ["ir", "cd", "id", "ep", "lt", "rp"]
    for dial in dials:
        cur = getattr(macro, dial)
        mu = float(params.get("macro", dial, default={}).get("mu", 0.0))
        phi = float(params.get("macro", dial, default={}).get("phi", 0.1))
        sigma = float(params.get("macro", dial, default={}).get("sigma", 0.01))
        shock = 0.0
        nxt = clamp(cur + mu + phi * (1 - cur) + sigma * rng.gauss(0, 1) + shock, 0.0, 2.0)
        setattr(macro, dial, nxt)
    macro.stress = clamp((macro.ir + macro.ep + macro.lt + macro.rp) / 4 - 1.0, 0.0, 2.0)


def run_simulation(seed: int = 1, turns: int = 200, companies_count: int = 48, silent: bool = False, params_path: str = "params.json") -> SimulationResult:
    params = load_params(params_path)
    rng = random.Random(seed)
    companies, players = initialize_universe(params, rng, companies_count)
    macro = MacroState()
    prices = {g: float(params.get("baselines", "P0", default={}).get(g.value, 1.0)) for g in MARKET_GOODS}
    wage = float(params.get("wage", "W0", default=1.0))
    contracts: List[Contract] = []
    turn_records = []
    market_history = []
    contract_execs = []

    for t in range(1, turns + 1):
        update_macro(macro, params, rng)
        update_controls(players, companies)
        compute_overload(players, companies, params)
        apply_directives(players, companies, params)

        # new contracts bounded by MA
        for p in players:
            create_limit = 1 + p.ma // 3
            made = 0
            for cid in sorted(p.controlled):
                if made >= create_limit:
                    break
                buyer = rng.randrange(len(companies))
                if buyer == cid:
                    continue
                seller = next(c for c in companies if c.id == cid)
                good = FAMILY_GOOD[seller.family]
                q = min(2.0, seller.k * 0.05)
                contracts.append(Contract(cid, buyer, good, t, 4, q, prices[good] * 1.02))
                made += 1

        snaps, prices, wage, execs = solve_economy_turn(t, companies, players, contracts, params, macro, prices, wage)
        contract_execs.extend(execs)
        hni, h_interest, h_overhead, controls = resolve_financials(t, companies, players, macro, params)
        rec = update_hre_and_record(t, players, companies, hni, h_interest, h_overhead, controls)
        turn_records.append(rec)
        update_valuations(companies, params)
        resolve_mna(t, players, companies, params, rng)

        # entry hook
        if t % 20 == 0:
            margin = sum(max(0.0, c.net_income) for c in companies) / max(1.0, sum(max(1.0, c.revenue) for c in companies))
            if margin > float(params.get("entry", "margin_threshold", default=0.2)) and len(companies) < 80:
                fam = rng.choice(_family_list())
                nid = len(companies)
                companies.append(
                    Company(
                        id=nid,
                        family=fam,
                        required_inputs={Good.LABOR: 0.5, Good.CAPITAL: 0.3},
                        booster_type=None,
                        booster_coeff=0.0,
                        k=8.0,
                        h=0.7,
                        eff=0.5,
                        moat=0.1,
                        moat_type=MoatType.COST,
                        expo=0.3,
                        cash=20.0,
                        debt=5.0,
                        shares=100.0,
                        stock_price=2.0,
                        heat=0.0,
                        press=0.2,
                        price_stance=PriceStance.VALUE,
                        capacity_stance=CapacityStance.MAINTAIN,
                        people_stance=PeopleStance.HOLD,
                        risk_stance=RiskStance.COMPLY,
                    )
                )

        market_history.append(snaps)
        if not silent:
            p0, p1 = players
            key_goods = [Good.FOOD, Good.ENERGY, Good.CAPITAL]
            markets = " | ".join(f"{g.value}:P{snaps[g].price:.2f} D{snaps[g].demand:.1f} S{snaps[g].supply:.1f}" for g in key_goods)
            print(
                f"T{t:03d} IR:{macro.ir:.2f} CD:{macro.cd:.2f} LT:{macro.lt:.2f} RP:{macro.rp:.2f} || "
                f"{p0.name} HRE:{p0.hre:.1f} HC:{p0.hcash:.1f} HD:{p0.hdebt:.1f} CTRL:{len(p0.controlled)} OL:{p0.overload:.2f} || "
                f"{p1.name} HRE:{p1.hre:.1f} HC:{p1.hcash:.1f} HD:{p1.hdebt:.1f} CTRL:{len(p1.controlled)} OL:{p1.overload:.2f} || {markets}"
            )

    return SimulationResult(players=players, companies=companies, turn_records=turn_records, contract_executions=contract_execs, market_history=market_history)
