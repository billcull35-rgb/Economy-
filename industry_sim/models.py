from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Deque, Dict, List, Optional, Set, Tuple


class Family(str, Enum):
    LAND_HOUSING = "LandHousing"
    FOOD_AGRI = "FoodAgri"
    ENERGY_UTIL = "EnergyUtil"
    CAPITAL_MFG = "CapitalMfg"
    LOGISTICS = "Logistics"
    RETAIL = "Retail"
    FINANCE = "Finance"
    TECH = "Tech"


class Good(str, Enum):
    LAND = "Land"
    FOOD = "Food"
    ENERGY = "Energy"
    CAPITAL = "Capital"
    FREIGHT = "Freight"
    CONSUMER = "Consumer"
    CREDIT = "Credit"
    SOFTWARE = "Software"
    LABOR = "Labor"


class MoatType(str, Enum):
    SCALE = "Scale"
    NETWORK = "Network"
    REGULATION = "Regulation"
    BRAND = "Brand"
    COST = "Cost"


class PriceStance(str, Enum):
    VALUE = "Value"
    BALANCED = "Balanced"
    PREMIUM = "Premium"


class CapacityStance(str, Enum):
    BUILD = "Build"
    MAINTAIN = "Maintain"
    SWEAT = "Sweat"


class PeopleStance(str, Enum):
    HIRE = "Hire"
    HOLD = "Hold"
    CUT = "Cut"


class RiskStance(str, Enum):
    COMPLY = "Comply"
    EDGE = "Edge"
    IGNORE = "Ignore"


class DefenseType(str, Enum):
    POISON_PILL = "PoisonPill"
    BUYBACK = "Buyback"
    REG_APPEAL = "RegulatoryAppeal"


class Posture(str, Enum):
    EXPAND = "Expand"
    OPTIMIZE = "Optimize"
    HARVEST = "Harvest"


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


FAMILY_GOOD: Dict[Family, Good] = {
    Family.LAND_HOUSING: Good.LAND,
    Family.FOOD_AGRI: Good.FOOD,
    Family.ENERGY_UTIL: Good.ENERGY,
    Family.CAPITAL_MFG: Good.CAPITAL,
    Family.LOGISTICS: Good.FREIGHT,
    Family.RETAIL: Good.CONSUMER,
    Family.FINANCE: Good.CREDIT,
    Family.TECH: Good.SOFTWARE,
}

FOUNDATIONAL_GOODS: Set[Good] = {Good.FOOD, Good.LAND, Good.ENERGY, Good.CAPITAL, Good.LABOR}
MARKET_GOODS: List[Good] = [
    Good.LAND,
    Good.FOOD,
    Good.ENERGY,
    Good.CAPITAL,
    Good.FREIGHT,
    Good.CONSUMER,
    Good.CREDIT,
    Good.SOFTWARE,
]


@dataclass
class MacroState:
    ir: float = 1.0
    cd: float = 1.0
    id: float = 1.0
    ep: float = 1.0
    lt: float = 1.0
    rp: float = 1.0
    stress: float = 0.0


@dataclass
class Company:
    id: int
    family: Family
    required_inputs: Dict[Good, float]
    booster_type: Optional[Good]
    booster_coeff: float
    k: float
    h: float
    eff: float
    moat: float
    moat_type: MoatType
    expo: float
    cash: float
    debt: float
    shares: float
    stock_price: float
    heat: float
    press: float
    price_stance: PriceStance
    capacity_stance: CapacityStance
    people_stance: PeopleStance
    risk_stance: RiskStance
    integration_turns_remaining: int = 0
    synergy_bonus: float = 0.0
    output: float = 0.0
    realized_price: float = 1.0
    uvc: float = 0.0
    revenue: float = 0.0
    net_income: float = 0.0
    dividend: float = 0.0
    capeff_last: float = 0.0
    ask_last: float = 0.0
    trail_earnings: Deque[float] = field(default_factory=lambda: deque(maxlen=4))
    trail_sales: Deque[float] = field(default_factory=lambda: deque(maxlen=4))


@dataclass
class Player:
    id: int
    name: str
    hcash: float
    hdebt: float
    hre: float
    mb: int
    cm: int
    ma: int
    pr: int
    rc: int
    ta: int
    posture: Posture = Posture.OPTIMIZE
    own: Dict[int, float] = field(default_factory=dict)
    controlled: Set[int] = field(default_factory=set)
    overload: float = 0.0


@dataclass
class Contract:
    supplier_id: int
    buyer_id: int
    good: Good
    start_turn: int
    duration: int
    quantity: float
    unit_price: float


@dataclass
class ContractExecution:
    turn: int
    supplier_id: int
    buyer_id: int
    good: Good
    fulfilled: float
    requested: float
    supplier_available: float
    buyer_need: float


@dataclass
class MarketSnapshot:
    price: float
    demand: float
    supply: float
    concentration: float


@dataclass
class TurnRecord:
    turn: int
    hni: Dict[int, float]
    hre_before: Dict[int, float]
    hre_after: Dict[int, float]
    holding_interest: Dict[int, float]
    holding_overhead: Dict[int, float]
    controls: Dict[Tuple[int, int], bool]
    ownership: Dict[Tuple[int, int], float]


@dataclass
class SimulationResult:
    players: List[Player]
    companies: List[Company]
    turn_records: List[TurnRecord]
    contract_executions: List[ContractExecution]
    market_history: List[Dict[Good, MarketSnapshot]]
