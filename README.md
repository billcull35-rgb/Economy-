# Industry Prototype

A deterministic, parameter-driven, headless turn-based economic strategy prototype in Python 3.11+.

## Run a 200-turn simulation

```bash
python -m industry_sim --seed 1 --turns 200
```

Optional flags:

- `--companies 48` to change starting company count.
- `--silent` to suppress per-turn logs and only print leaderboard.
- `--params params.json` to load an alternate parameter file.

## Change parameters

All tunable constants are in `params.json`.

Examples:
- Macro behavior: `macro.*`
- Household demand and elasticity: `household.*`
- Competition and allocation coefficients: `competition.*`
- Financial policy and valuation: `dividends.*`, `interest.*`, `valuation.*`

After edits, rerun simulation command above.

## Run tests

```bash
python -m unittest discover -s tests -v
```

Tests validate key invariants:
- Ownership conservation
- Control rule correctness
- Positive prices/shares and no NaN values
- HRE exact scoring update
- Capacity allocation bounds
- Contract fulfillment bounds
