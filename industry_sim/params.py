from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict


@dataclass
class Params:
    data: Dict[str, Any]

    def get(self, *path: str, default: Any = None) -> Any:
        cur: Any = self.data
        for key in path:
            if not isinstance(cur, dict) or key not in cur:
                return default
            cur = cur[key]
        return cur

    def require(self, *path: str) -> Any:
        val = self.get(*path, default=None)
        if val is None:
            joined = ".".join(path)
            raise ValueError(f"Missing required parameter: {joined}")
        return val


def load_params(path: str = "params.json") -> Params:
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return Params(data)
