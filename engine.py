from __future__ import annotations

import argparse
import copy
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from config import (
    BASE_DERIVED,
    DEMAND_STANCE,
    ELASTICITY_TAG,
    EVENTS,
    GOODS,
    INITIAL_PLAYER,
    INITIAL_WORLD,
    OMEGA_SHORTAGE,
    PARAMS,
    STRUCTURES,
    SYSTEM_EFFECTS,
    SYSTEMS,
    WHEELS,
    Elasticity,
)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


@dataclass
class PlayerChoice:
    wheel: str
    demand_stance: str
    monetary_stance: str
    credibility: str
    policy_card: str
    upgrade_system: Optional[str]


@dataclass
class PlayerState:
    name: str
    structure: str
    systems: Dict[str, int]
    q: Dict[str, float]
    K: float = INITIAL_PLAYER["K"]
    L: float = INITIAL_PLAYER["L"]
    A: float = INITIAL_PLAYER["A"]
    R: float = INITIAL_PLAYER["R"]
    H: float = INITIAL_PLAYER["H"]
    FX: float = INITIAL_PLAYER["FX"]
    D: float = INITIAL_PLAYER["D"]
    pi: float = INITIAL_PLAYER["pi"]
    u: float = INITIAL_PLAYER["u"]
    d: float = INITIAL_PLAYER["d"]
    p: float = INITIAL_PLAYER["p"]
    prev_Y: float = INITIAL_PLAYER["prev_Y"]


@dataclass
class WorldState:
    P: Dict[str, float] = field(default_factory=lambda: copy.deepcopy(INITIAL_WORLD["P"]))
    P_prev: Dict[str, float] = field(default_factory=lambda: copy.deepcopy(INITIAL_WORLD["P_prev"]))
    S_world: Dict[str, float] = field(default_factory=lambda: copy.deepcopy(INITIAL_WORLD["S_world"]))
    D_world: Dict[str, float] = field(default_factory=lambda: copy.deepcopy(INITIAL_WORLD["D_world"]))
    P_min: Dict[str, float] = field(default_factory=lambda: copy.deepcopy(INITIAL_WORLD["P_min"]))


class EconomyGame:
    def __init__(self, players: List[PlayerState], seed: int) -> None:
        self.players = players
        self.world = WorldState()
        self.rng = random.Random(seed)
        self.turn = 0

    @staticmethod
    def default_players(n: int) -> List[PlayerState]:
        structures = list(STRUCTURES.keys())
        players = []
        for i in range(n):
            players.append(
                PlayerState(
                    name=f"P{i+1}",
                    structure=structures[i % len(structures)],
                    systems={s: 0 for s in SYSTEMS},
                    q={g: 1.0 for g in GOODS},
                )
            )
        return players

    def choose_ai(self, p: PlayerState, food_short_guess: float = 0.0) -> PlayerChoice:
        if p.pi > PARAMS.hot_pi or p.D > 1.4:
            return PlayerChoice("Balanced", "Austerity", "Tighten", "Independent", "Fiscal Rule", "LegalSystem")
        if p.H < 0.42 or food_short_guess > 0.25:
            return PlayerChoice("Household", "Neutral", "Hold", "Independent", "Emergency Support", "SafetyNet")
        if p.FX < 8.0:
            return PlayerChoice("External", "Neutral", "Hold", "Independent", "Trade Facilitation", "Logistics")
        return PlayerChoice("Investment", "Neutral", "Hold", "Independent", "R&D Push", "Innovation" if p.systems["Education"] >= 2 else "Education")

    def draw_event(self) -> Dict:
        event = self.rng.choice(EVENTS)
        S = copy.deepcopy(INITIAL_WORLD["S_world"])
        D = copy.deepcopy(INITIAL_WORLD["D_world"])
        for g, v in event.get("supply", {}).items():
            S[g] += v
        for g, v in event.get("demand", {}).items():
            D[g] += v
        return {"card": event, "S": S, "D": D}

    def derived_params(self, p: PlayerState, choice: PlayerChoice) -> Dict[str, float]:
        out = dict(BASE_DERIVED)
        for s, lvl in p.systems.items():
            fx = SYSTEM_EFFECTS.get(s, {})
            for k, v in fx.items():
                if k in out:
                    out[k] += lvl * v
                elif k == "eta":
                    out["eta_bonus"] += lvl * v
                elif k == "delta":
                    out["delta_bonus"] += lvl * v
        if choice.policy_card == "Trade Facilitation":
            out["tau_trade"] -= 0.08
        elif choice.policy_card == "R&D Push":
            out["g_base_sys"] += 0.004
        elif choice.policy_card == "Fiscal Rule":
            out["tax_sys"] += 0.02
        elif choice.policy_card == "Emergency Support":
            out["m_sys"] += 0.01
        out["tau_trade"] = clamp(out["tau_trade"], 0.55, 1.6)
        out["m_sys"] = clamp(out["m_sys"], 0.8, 1.3)
        out["spill"] = clamp(out["spill"], 0.0, 0.5)
        out["leak"] = clamp(out["leak"], 0.0, 0.5)
        return out

    def compute_rank(self) -> Dict[str, int]:
        ordered = sorted(self.players, key=lambda p: p.prev_Y)
        return {p.name: rank for rank, p in enumerate(ordered)}

    def capped_allocator(self, desired: Dict[str, float], weights: Dict[str, float], supply: float) -> Dict[str, float]:
        alloc = {k: 0.0 for k in desired}
        remaining_supply = supply
        active = {k for k, v in desired.items() if v > PARAMS.eps}
        while active and remaining_supply > PARAMS.eps:
            wsum = sum(weights[k] for k in active)
            if wsum <= PARAMS.eps:
                break
            changed = False
            for k in list(active):
                share = remaining_supply * (weights[k] / wsum)
                room = desired[k] - alloc[k]
                take = min(share, room)
                if take > 0:
                    alloc[k] += take
                    changed = True
                if desired[k] - alloc[k] <= PARAMS.eps:
                    active.remove(k)
            remaining_supply = max(0.0, supply - sum(alloc.values()))
            if not changed:
                break
        return alloc

    def run_turn(self, choice_overrides: Optional[Dict[str, PlayerChoice]] = None) -> Dict:
        self.turn += 1
        draw = self.draw_event()
        self.world.S_world = draw["S"]
        self.world.D_world = draw["D"]
        event = draw["card"]

        ranks = self.compute_rank()
        pre: Dict[str, Dict] = {}
        choices: Dict[str, PlayerChoice] = {}

        for p in self.players:
            if choice_overrides and p.name in choice_overrides:
                choice = choice_overrides[p.name]
            else:
                choice = self.choose_ai(p)
            choices[p.name] = choice
            structure = STRUCTURES[p.structure]
            wheel = WHEELS[choice.wheel]
            rho = DEMAND_STANCE[choice.demand_stance]
            der = self.derived_params(p, choice)

            L_eff = p.L * (1 - p.u) * (0.85 + 0.15 * p.H)
            Y_star = max(PARAMS.eps, PARAMS.Y_scale * p.A * (p.K ** structure["alpha"]) * (L_eff ** (1 - structure["alpha"])) * der["m_sys"])
            cap = {g: Y_star * structure["sector_prod"][g] * p.q[g] for g in GOODS}

            C_plan = rho * Y_star * wheel["wC"]
            I_plan = rho * Y_star * wheel["wI"]
            G_plan = rho * Y_star * wheel["wG"]
            dem_plan = {
                g: C_plan * structure["basketC"][g] + I_plan * structure["basketI"][g] + G_plan * structure["basketG"][g]
                for g in GOODS
            }

            e = clamp(PARAMS.e0 + PARAMS.e1 * wheel["wX"] + der["e_sys"], 0.0, 1.0)
            o = clamp(PARAMS.o0 + PARAMS.o1 * wheel["wX"] + der["o_sys"], 0.0, 1.0)
            offer = {g: e * cap[g] for g in GOODS}
            bid_raw = {
                g: o * max(0.0, dem_plan[g] - (cap[g] - offer[g])) / max(der["tau_trade"], PARAMS.eps)
                for g in GOODS
            }
            FX_budget = p.FX + der["credit_fx"]
            raw_cost = sum(self.world.P[g] * bid_raw[g] for g in GOODS)
            scale = min(1.0, FX_budget / max(raw_cost, PARAMS.eps))
            bid = {g: bid_raw[g] * scale for g in GOODS}

            pre[p.name] = {
                "choice": choice,
                "der": der,
                "Y_star": Y_star,
                "cap": cap,
                "C_plan": C_plan,
                "I_plan": I_plan,
                "G_plan": G_plan,
                "dem_plan": dem_plan,
                "offer": offer,
                "bid": bid,
                "FX_budget": FX_budget,
            }

        market: Dict[str, Dict] = {}
        for g in GOODS:
            supply_total = self.world.S_world[g] + sum(pre[p.name]["offer"][g] for p in self.players)
            demand_total = self.world.D_world[g] + sum(pre[p.name]["bid"][g] for p in self.players)
            traded = min(supply_total, demand_total)
            X = {p.name: 0.0 for p in self.players}
            M = {p.name: 0.0 for p in self.players}

            if supply_total >= demand_total:
                sold = traded / max(supply_total, PARAMS.eps)
                for p in self.players:
                    X[p.name] = pre[p.name]["offer"][g] * sold
                    M[p.name] = pre[p.name]["bid"][g]
            else:
                for p in self.players:
                    X[p.name] = pre[p.name]["offer"][g]
                desired = {p.name: pre[p.name]["bid"][g] for p in self.players}
                desired["world"] = self.world.D_world[g]
                weights = {
                    p.name: desired[p.name] * (1 + PARAMS.lambda_rank_R * p.R) * math.exp(-PARAMS.gamma_rank * ranks[p.name])
                    for p in self.players
                }
                weights["world"] = desired["world"]
                alloc = self.capped_allocator(desired, weights, supply_total)
                for p in self.players:
                    M[p.name] = alloc[p.name]
            market[g] = {"supply_total": supply_total, "demand_total": demand_total, "traded": traded, "X": X, "M": M}

        logs = []
        for p in self.players:
            pp = pre[p.name]
            structure = STRUCTURES[p.structure]
            ch = choices[p.name]
            cap = pp["cap"]
            dem_plan = pp["dem_plan"]
            X = {g: market[g]["X"][p.name] for g in GOODS}
            M = {g: market[g]["M"][p.name] for g in GOODS}
            dom_supply = {g: (cap[g] - X[g]) + M[g] for g in GOODS}
            dem_real = {g: min(dem_plan[g], dom_supply[g]) for g in GOODS}
            short = {g: (0.0 if dem_plan[g] <= PARAMS.eps else 1 - dem_real[g] / dem_plan[g]) for g in GOODS}

            DemC_plan = {g: pp["C_plan"] * structure["basketC"][g] for g in GOODS}
            DemI_plan = {g: pp["I_plan"] * structure["basketI"][g] for g in GOODS}
            DemG_plan = {g: pp["G_plan"] * structure["basketG"][g] for g in GOODS}
            r_g = {g: (1.0 if dem_plan[g] <= PARAMS.eps else dem_real[g] / dem_plan[g]) for g in GOODS}

            C_real = sum(r_g[g] * DemC_plan[g] for g in GOODS)
            I_real = sum(r_g[g] * DemI_plan[g] for g in GOODS)
            G_real = sum(r_g[g] * DemG_plan[g] for g in GOODS)

            dom_prod_used = {g: max(0.0, dem_real[g] - M[g]) for g in GOODS}
            prod_real = {g: X[g] + dom_prod_used[g] for g in GOODS}
            Y = sum(prod_real.values())
            util = Y / max(pp["Y_star"], PARAMS.eps)
            S = sum(OMEGA_SHORTAGE[g] * short[g] for g in GOODS)

            ease = 1 if ch.monetary_stance == "Ease" else 0
            tighten = 1 if ch.monetary_stance == "Tighten" else 0
            pol = 1 if ch.credibility == "Politicized" else 0
            ind = 1 if ch.credibility == "Independent" else 0

            m = clamp(PARAMS.m0 + PARAMS.m_ease * ease - PARAMS.m_tight * tighten + PARAMS.m_pol * pol - PARAMS.m_ind * ind, 0.0, 1.0)
            tax_rate = clamp(PARAMS.tax0 + PARAMS.taxR * p.R + pp["der"]["tax_sys"], PARAMS.tax_min, PARAMS.tax_max)
            def_share = (G_real / max(Y, PARAMS.eps)) - tax_rate
            dP_food = math.log(self.world.P["Food"] / max(self.world.P_prev["Food"], PARAMS.eps))
            dP_energy = math.log(self.world.P["Energy"] / max(self.world.P_prev["Energy"], PARAMS.eps))
            pi_target = PARAMS.pi_base + PARAMS.aS * S + PARAMS.aE * dP_energy + PARAMS.aF * dP_food + PARAMS.aM * m * max(def_share, 0) - PARAMS.aT * tighten
            pi_next = max(0.0, (1 - PARAMS.lambda_pi) * p.pi + PARAMS.lambda_pi * pi_target)

            g_real = (Y - p.prev_Y) / max(p.prev_Y, PARAMS.eps)
            g_nom = g_real + pi_next
            i_rate = clamp(PARAMS.i0 + PARAMS.i_pi * pi_next + PARAMS.i_D * p.D + PARAMS.i_pol * pol - PARAMS.i_ind * ind, PARAMS.i_min, PARAMS.i_max)
            D_next = clamp(p.D * (1 + i_rate) / max(1 + g_nom, PARAMS.eps) + def_share, 0.0, PARAMS.D_cap)

            X_rev = sum(self.world.P[g] * X[g] for g in GOODS)
            M_cost = sum(self.world.P[g] * M[g] for g in GOODS)
            NX_fx = X_rev - M_cost
            FX_next = max(0.0, p.FX + NX_fx)

            hot_flag = 1 if pi_next > PARAMS.hot_pi else 0
            u_next = clamp(p.u + PARAMS.u_slack * (0.9 - util) + PARAMS.u_hot * hot_flag - pp["der"]["retrain"] * p.systems["SafetyNet"], 0.0, 0.25)

            c_adeq = C_real / max(Y, PARAMS.eps)
            gap_C = c_adeq - structure["c_need"]
            evt_H = event.get("player", {}).get("shock_hit_H", 0.0)
            H_target = p.H + PARAMS.hC * math.tanh(PARAMS.kC * gap_C) - PARAMS.hPi * pi_next - PARAMS.hU * u_next - PARAMS.hFood * short["Food"] + evt_H
            H_next = clamp((1 - PARAMS.lambda_H) * p.H + PARAMS.lambda_H * H_target, 0.0, 1.0)

            evt_R = event.get("player", {}).get("shock_hit_R", 0.0)
            R_target = p.R + PARAMS.rG * (G_real / max(Y, PARAMS.eps)) - PARAMS.rInstab * (1 - H_next) - PARAMS.rPol * pol + evt_R
            R_next = clamp((1 - PARAMS.lambda_R) * p.R + PARAMS.lambda_R * R_target, 0.0, 1.0)

            build_ok = False
            build_spend = 0.0
            if ch.upgrade_system and p.systems[ch.upgrade_system] < 3:
                next_lvl = p.systems[ch.upgrade_system] + 1
                cost = PARAMS.cost_frac[next_lvl] * pp["Y_star"]
                if I_real >= cost:
                    build_ok = True
                    build_spend = cost
                    p.systems[ch.upgrade_system] = next_lvl

            S_I = 0.6 * short["Materials"] + 0.4 * short["Manufactures"]
            eta = clamp(PARAMS.eta0 * (0.6 + 0.4 * R_next) * (1 - PARAMS.eta_hot * hot_flag) * (1 - PARAMS.eta_SI * S_I) + pp["der"]["eta_bonus"], PARAMS.eta_min, PARAMS.eta_max)
            delta = clamp(PARAMS.delta0 * (1.2 - 0.4 * R_next) + pp["der"]["delta_bonus"], PARAMS.delta_min, PARAMS.delta_max)
            shockK_frac = event.get("player", {}).get("shock_damage_K", 0.0)
            shock_damage = shockK_frac * p.K
            I_to_K = max(0.0, I_real - build_spend)
            K_next = max(PARAMS.K_min, (1 - delta) * p.K + eta * I_to_K - shock_damage)

            RP = PARAMS.RP0 + PARAMS.RP_edu * p.systems["Education"] + PARAMS.RP_inno * p.systems["Innovation"]
            RP_depth = RP * PARAMS.depth_share
            d_next = p.d + RP_depth
            depth_bonus = 1 + PARAMS.d_max * (1 - math.exp(-PARAMS.k_d * d_next))
            q_next = {g: 1 + structure["ca"][g] * (depth_bonus - 1) for g in GOODS}
            gA = clamp(PARAMS.g0 + pp["der"]["g_base_sys"] + PARAMS.g_depth * (depth_bonus - 1) + PARAMS.g_spill * pp["der"]["spill"] - PARAMS.g_leak * pp["der"]["leak"], PARAMS.g_min, PARAMS.g_max)
            A_next = max(PARAMS.A_min, p.A * (1 + gA))

            p.K, p.A, p.R, p.H, p.FX, p.D, p.pi, p.u, p.d = K_next, A_next, R_next, H_next, FX_next, D_next, pi_next, u_next, d_next
            p.prev_Y = max(Y, PARAMS.eps)

            logs.append({
                "name": p.name,
                "structure": p.structure,
                "choice": ch,
                "Y_star": pp["Y_star"],
                "Y": Y,
                "util": util,
                "C_real": C_real,
                "I_real": I_real,
                "G_real": G_real,
                "NX_fx": NX_fx,
                "short": short,
                "S": S,
                "pi": pi_next,
                "D": D_next,
                "FX": FX_next,
                "u": u_next,
                "H": H_next,
                "R": R_next,
                "systems": dict(p.systems),
                "build_ok": build_ok,
                "offer": pp["offer"],
                "cap": cap,
                "prod_real": prod_real,
                "imports": M,
                "FX_budget": pp["FX_budget"],
                "X": X,
            })

        self.world.P_prev = dict(self.world.P)
        for g in GOODS:
            pressure = math.log((market[g]["demand_total"] + PARAMS.eps) / (market[g]["supply_total"] + PARAMS.eps))
            tag = ELASTICITY_TAG[g]
            kappa = PARAMS.kappa_normal
            if tag == Elasticity.INELASTIC:
                kappa = PARAMS.kappa_inelastic
            elif tag == Elasticity.ELASTIC:
                kappa = PARAMS.kappa_elastic
            evt_shock = event.get("price_shock", {}).get(g, 0.0)
            self.world.P[g] = max(self.world.P_min[g], self.world.P[g] * math.exp(kappa * pressure + evt_shock))

        scarce = [g for g in GOODS if market[g]["demand_total"] > market[g]["supply_total"]]
        return {"turn": self.turn, "event": event["name"], "market": market, "players": logs, "scarce_goods": scarce}


def inflation_tier(pi: float) -> str:
    if pi < 0.02:
        return "Low"
    if pi < 0.06:
        return "Warm"
    if pi < 0.10:
        return "Hot"
    return "Crisis"


def displacement_tier(u: float) -> str:
    if u < 0.06:
        return "Low"
    if u < 0.12:
        return "Manageable"
    if u < 0.18:
        return "High"
    return "Severe"


def debt_tier(d: float) -> str:
    if d < 0.6:
        return "Prudent"
    if d < 1.2:
        return "Elevated"
    if d < 2.0:
        return "Stretched"
    return "Distressed"


def format_turn(out: Dict, game: EconomyGame) -> str:
    lines = [f"\n=== Turn {out['turn']} ===", f"World Event: {out['event']}"]
    for g in GOODS:
        mk = out["market"][g]
        lines.append(f"  {g:<14} P={game.world.P[g]:.3f} S={mk['supply_total']:.1f} D={mk['demand_total']:.1f}")
    lines.append(f"  Scarce goods: {', '.join(out['scarce_goods']) if out['scarce_goods'] else 'None'}")
    for p in out["players"]:
        ch: PlayerChoice = p["choice"]
        lines.append(f"- {p['name']} [{p['structure']}] wheel={ch.wheel} demand={ch.demand_stance} money={ch.monetary_stance} cred={ch.credibility}")
        lines.append(f"  Y*={p['Y_star']:.2f} Y={p['Y']:.2f} util={p['util']:.2f} | C={p['C_real']:.2f} I={p['I_real']:.2f} G={p['G_real']:.2f} NX={p['NX_fx']:.2f}")
        short = ", ".join(f"{g}:{p['short'][g]:.2f}" for g in GOODS)
        lines.append(f"  shortages[{short}] S={p['S']:.3f}")
        lines.append(
            f"  pi={p['pi']:.3f} ({inflation_tier(p['pi'])}) D={p['D']:.2f} ({debt_tier(p['D'])}) FX={p['FX']:.2f} u={p['u']:.3f} ({displacement_tier(p['u'])}) H={p['H']:.2f} R={p['R']:.2f}"
        )
        lines.append(f"  systems={p['systems']} build_success={p['build_ok']}")
    return "\n".join(lines)


def run_cli() -> None:
    parser = argparse.ArgumentParser(description="Deterministic Economy simulation")
    parser.add_argument("--players", type=int, default=4)
    parser.add_argument("--turns", type=int, default=20)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    n = max(2, min(6, args.players))
    game = EconomyGame(EconomyGame.default_players(n), args.seed)
    for _ in range(args.turns):
        out = game.run_turn()
        print(format_turn(out, game))


if __name__ == "__main__":
    run_cli()
