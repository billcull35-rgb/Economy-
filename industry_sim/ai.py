from __future__ import annotations

from typing import List

from industry_sim.models import CapacityStance, Company, PeopleStance, Player, Posture, PriceStance, RiskStance
from industry_sim.params import Params


def choose_posture(player: Player) -> Posture:
    lev = player.hdebt / max(1.0, player.hcash + 1.0)
    if player.hcash < 50 or lev > 0.6:
        return Posture.HARVEST
    if player.overload > 0.3:
        return Posture.OPTIMIZE
    return Posture.EXPAND


def apply_directives(players: List[Player], companies: List[Company], params: Params) -> None:
    cmap = {c.id: c for c in companies}
    for p in players:
        p.posture = choose_posture(p)
        for cid in sorted(p.controlled):
            c = cmap[cid]
            # change only one stance per turn
            if p.posture == Posture.EXPAND:
                c.capacity_stance = CapacityStance.BUILD
            elif p.posture == Posture.HARVEST:
                c.price_stance = PriceStance.PREMIUM
            else:
                if c.heat > 0.5:
                    c.risk_stance = RiskStance.COMPLY
                else:
                    c.people_stance = PeopleStance.HOLD
