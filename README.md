# Economy Prototype

Deterministic turn-based macroeconomy simulation prototype with:
- Solow-style productive capacity.
- GDP wheel policy allocations.
- 5-good world market with scarcity and price pressure.
- Debt, reserves, inflation, stability, and institutions feedback loops.

## Run CLI

```bash
python engine.py --players 4 --turns 20 --seed 7
```

## Run browser game (turn-by-turn)

```bash
python web_runner.py
```

Then open `http://localhost:8000` in Chrome.

In the browser UI you can:
- Start a deterministic game with Players + Seed.
- Choose **your** policy choices each turn for player P1.
- Click **Play 1 Turn** to advance one turn.
- Click map regions to view per-player dashboard popups/log details.

## Run tests

```bash
python -m unittest discover -s tests -v
```
