# Implementation Plan for Industry Prototype

## Modules
- `industry_sim/params.py`: runtime loading and access of `params.json`.
- `industry_sim/models.py`: enums and dataclasses for macro, players, companies, contracts, snapshots, records.
- `industry_sim/markets.py`: softmax market allocation, capacity reallocation, concentration, proportional rationing.
- `industry_sim/economy.py`: fixed-point closed-loop demand/supply solver, wage update, contracts-first rationing.
- `industry_sim/finance.py`: company statements, dividends, heat, holding overhead/interest, HRE scoring, valuation.
- `industry_sim/mna.py`: friendly/hostile acquisition prototype, defenses, integration effects.
- `industry_sim/ai.py`: deterministic posture and directive updates.
- `industry_sim/sim.py`: initialization, turn orchestration, macro tape updates, entry hook, logging.
- `industry_sim/main.py`: CLI entrypoint (`python -m industry_sim --seed ... --turns ...`).

## Data structures
- Enum sets for families, goods, stances, defense, posture.
- Dataclasses for `Company`, `Player`, `Contract`, `MacroState`, `TurnRecord`, `SimulationResult`.
- Ownership as `Player.own[company_id]`, control as derived set where ownership >= 0.5.
- Turn ledger (`TurnRecord`) to test exact HRE update rule.

## Algorithms
- Macro dials: clamped mean reversion with Gaussian noise and event hook.
- Economy: fixed-point iterations (`N=3`, damping `omega=0.6`).
- Market allocation: utility -> softmax -> iterative capacity-constrained allocation.
- Input shortages: contracts-first rationing then proportional allocation; output scaled by tightest required input coverage.
- Financials: NI from revenue-costs-interest-tax, dividends, cash updates.
- Scoring: exact control/minority HNI rule then `HRE[t+1] = HRE[t] + HNI[t]`.
- Valuation: trailing 4-turn earnings, sales/book floor when earnings <= 0, smoothed stock price.
- M&A: slot-limited friendly buys, hostile defense hooks, integration penalties and synergy cap.

## Build order
1. Scaffold files and types.
2. Load params and initialize universe.
3. Implement macro + market/economy loop.
4. Add finance/scoring and valuation.
5. Add AI directives, contracts, and M&A.
6. Add CLI and docs.
7. Add invariants tests and run validations.
