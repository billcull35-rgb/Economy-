from __future__ import annotations

import argparse

from industry_sim.sim import run_simulation


def main() -> None:
    parser = argparse.ArgumentParser(description="Industry turn-based economic simulation")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--turns", type=int, default=200)
    parser.add_argument("--companies", type=int, default=48)
    parser.add_argument("--silent", action="store_true")
    parser.add_argument("--params", type=str, default="params.json")
    args = parser.parse_args()

    result = run_simulation(seed=args.seed, turns=args.turns, companies_count=args.companies, silent=args.silent, params_path=args.params)
    leaderboard = sorted(result.players, key=lambda p: p.hre, reverse=True)
    print("\nFinal Leaderboard (by Holding Retained Earnings)")
    for rank, p in enumerate(leaderboard, start=1):
        print(f"{rank}. {p.name}: HRE={p.hre:.2f} HCASH={p.hcash:.2f} HDEBT={p.hdebt:.2f}")


if __name__ == "__main__":
    main()
