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

## Run browser-friendly local viewer

```bash
python web_runner.py
```

Then open `http://localhost:8000` in Chrome and click **Run**.

## Run tests

```bash
python -m unittest discover -s tests -v
```
