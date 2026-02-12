from __future__ import annotations

from typing import List

from industry_sim.models import Company, DefenseType, Player
from industry_sim.params import Params


def resolve_mna(turn: int, players: List[Player], companies: List[Company], params: Params, rng) -> None:
    cfg = params.get("mna", default={})
    reg = params.get("regulation", default={})
    for p in players:
        slots = 1 + p.ma // 2
        attempts = 0
        while attempts < slots:
            attempts += 1
            targets = [c for c in companies if c.id not in p.controlled]
            if not targets:
                continue
            target = min(targets, key=lambda c: c.stock_price)
            market_float = max(0.0, 1.0 - sum(pl.own.get(target.id, 0.0) for pl in players))
            if market_float <= 0.01:
                continue
            premium = float(cfg.get("friendly_premium", 0.2))
            offer = target.stock_price * (1 + premium)
            desire = min(market_float, float(cfg.get("target_fraction", 0.2)))
            cash_needed = offer * target.shares * desire
            if p.hcash < cash_needed:
                continue
            accept_prob = min(0.95, 0.3 + premium + target.press * 0.1)
            blocked = rng.random() < (target.heat * float(reg.get("deal_block_base", 0.05)))
            if blocked:
                continue
            if rng.random() < accept_prob:
                p.hcash -= cash_needed
                p.own[target.id] = p.own.get(target.id, 0.0) + desire
                for op in players:
                    if op.id != p.id:
                        op.own[target.id] = max(0.0, op.own.get(target.id, 0.0) * (1 - 0.05))
                # hostile hook
                if rng.random() < float(cfg.get("hostile_rate", 0.1)):
                    defense = DefenseType.POISON_PILL if target.press > 0.5 else DefenseType.BUYBACK
                    if defense == DefenseType.POISON_PILL:
                        p.own[target.id] *= 0.98
                    elif defense == DefenseType.BUYBACK and target.cash > cash_needed * 0.1:
                        target.cash -= cash_needed * 0.1
                        target.shares *= 0.99
                    else:
                        if rng.random() < 0.3:
                            continue

            if p.own.get(target.id, 0.0) >= 0.5 and target.integration_turns_remaining == 0:
                target.integration_turns_remaining = int(cfg.get("integration_turns", 4))
                target.synergy_bonus = 0.0

    for c in companies:
        if c.integration_turns_remaining > 0:
            c.integration_turns_remaining -= 1
            c.eff = max(0.0, c.eff - float(cfg.get("integration_eff_penalty", 0.01)))
            if c.integration_turns_remaining == 0:
                c.synergy_bonus = min(float(cfg.get("synergy_cap", 0.08)), c.synergy_bonus + float(cfg.get("synergy_step", 0.03)))
