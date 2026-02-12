from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List


GOODS: List[str] = ["Food", "Energy", "Materials", "Manufactures", "Services"]


class Elasticity(str, Enum):
    INELASTIC = "inelastic"
    NORMAL = "normal"
    ELASTIC = "elastic"


WHEELS: Dict[str, Dict[str, float]] = {
    "Balanced": {"wC": 0.30, "wI": 0.30, "wG": 0.25, "wX": 0.15},
    "Household": {"wC": 0.45, "wI": 0.20, "wG": 0.25, "wX": 0.10},
    "Investment": {"wC": 0.20, "wI": 0.50, "wG": 0.20, "wX": 0.10},
    "State": {"wC": 0.25, "wI": 0.20, "wG": 0.45, "wX": 0.10},
    "External": {"wC": 0.25, "wI": 0.25, "wG": 0.20, "wX": 0.30},
}

DEMAND_STANCE = {"Austerity": 0.85, "Neutral": 1.0, "Stimulus": 1.15}

SYSTEMS = [
    "Education",
    "Logistics",
    "EnergyGrid",
    "FinancialSystem",
    "LegalSystem",
    "SafetyNet",
    "Innovation",
]

OMEGA_SHORTAGE = {
    "Food": 0.30,
    "Energy": 0.25,
    "Materials": 0.15,
    "Manufactures": 0.15,
    "Services": 0.15,
}

STRUCTURES = {
    "AgriCore": {
        "alpha": 0.35,
        "sector_prod": {
            "Food": 0.35,
            "Energy": 0.15,
            "Materials": 0.20,
            "Manufactures": 0.10,
            "Services": 0.20,
        },
        "basketC": {"Food": 0.35, "Energy": 0.20, "Materials": 0.10, "Manufactures": 0.15, "Services": 0.20},
        "basketI": {"Food": 0.05, "Energy": 0.15, "Materials": 0.35, "Manufactures": 0.35, "Services": 0.10},
        "basketG": {"Food": 0.15, "Energy": 0.20, "Materials": 0.20, "Manufactures": 0.15, "Services": 0.30},
        "c_need": 0.28,
        "ca": {"Food": 0.45, "Energy": 0.10, "Materials": 0.15, "Manufactures": 0.10, "Services": 0.20},
    },
    "Industrial": {
        "alpha": 0.45,
        "sector_prod": {"Food": 0.10, "Energy": 0.15, "Materials": 0.25, "Manufactures": 0.35, "Services": 0.15},
        "basketC": {"Food": 0.22, "Energy": 0.20, "Materials": 0.12, "Manufactures": 0.20, "Services": 0.26},
        "basketI": {"Food": 0.03, "Energy": 0.20, "Materials": 0.32, "Manufactures": 0.35, "Services": 0.10},
        "basketG": {"Food": 0.10, "Energy": 0.18, "Materials": 0.22, "Manufactures": 0.20, "Services": 0.30},
        "c_need": 0.26,
        "ca": {"Food": 0.10, "Energy": 0.15, "Materials": 0.25, "Manufactures": 0.35, "Services": 0.15},
    },
    "EnergyHub": {
        "alpha": 0.40,
        "sector_prod": {"Food": 0.08, "Energy": 0.45, "Materials": 0.17, "Manufactures": 0.10, "Services": 0.20},
        "basketC": {"Food": 0.25, "Energy": 0.24, "Materials": 0.10, "Manufactures": 0.13, "Services": 0.28},
        "basketI": {"Food": 0.02, "Energy": 0.30, "Materials": 0.28, "Manufactures": 0.25, "Services": 0.15},
        "basketG": {"Food": 0.10, "Energy": 0.25, "Materials": 0.18, "Manufactures": 0.12, "Services": 0.35},
        "c_need": 0.24,
        "ca": {"Food": 0.08, "Energy": 0.50, "Materials": 0.12, "Manufactures": 0.10, "Services": 0.20},
    },
    "ServiceTech": {
        "alpha": 0.38,
        "sector_prod": {"Food": 0.10, "Energy": 0.10, "Materials": 0.12, "Manufactures": 0.18, "Services": 0.50},
        "basketC": {"Food": 0.20, "Energy": 0.15, "Materials": 0.08, "Manufactures": 0.20, "Services": 0.37},
        "basketI": {"Food": 0.02, "Energy": 0.12, "Materials": 0.18, "Manufactures": 0.28, "Services": 0.40},
        "basketG": {"Food": 0.08, "Energy": 0.15, "Materials": 0.15, "Manufactures": 0.17, "Services": 0.45},
        "c_need": 0.25,
        "ca": {"Food": 0.08, "Energy": 0.10, "Materials": 0.12, "Manufactures": 0.20, "Services": 0.50},
    },
}

ELASTICITY_TAG = {
    "Food": Elasticity.INELASTIC,
    "Energy": Elasticity.INELASTIC,
    "Materials": Elasticity.NORMAL,
    "Manufactures": Elasticity.NORMAL,
    "Services": Elasticity.ELASTIC,
}


@dataclass(frozen=True)
class Parameters:
    Y_scale: float = 100.0
    eps: float = 1e-9
    small_tol: float = 1e-6

    # External wedge
    e0: float = 0.15
    e1: float = 0.80
    o0: float = 0.20
    o1: float = 0.65
    lambda_rank_R: float = 0.15
    gamma_rank: float = 0.25

    # Monetary / inflation
    m0: float = 0.20
    m_ease: float = 0.18
    m_tight: float = 0.12
    m_pol: float = 0.12
    m_ind: float = 0.08
    tax0: float = 0.18
    taxR: float = 0.10
    tax_min: float = 0.10
    tax_max: float = 0.40
    pi_base: float = 0.02
    aS: float = 0.12
    aE: float = 0.08
    aF: float = 0.07
    aM: float = 0.10
    aT: float = 0.015
    lambda_pi: float = 0.35

    # Debt dynamics
    i0: float = 0.02
    i_pi: float = 0.60
    i_D: float = 0.06
    i_pol: float = 0.02
    i_ind: float = 0.015
    i_min: float = 0.005
    i_max: float = 0.35
    D_cap: float = 3.5

    # Displacement & stability
    hot_pi: float = 0.08
    u_slack: float = 0.04
    u_hot: float = 0.015
    hC: float = 0.06
    kC: float = 6.0
    hPi: float = 0.25
    hU: float = 0.30
    hFood: float = 0.15
    lambda_H: float = 0.35
    lambda_R: float = 0.30
    rG: float = 0.10
    rInstab: float = 0.10
    rPol: float = 0.05

    # Build / capital
    cost_frac: tuple = (0.0, 0.05, 0.08, 0.12)
    eta0: float = 0.25
    eta_hot: float = 0.18
    eta_SI: float = 0.30
    eta_min: float = 0.05
    eta_max: float = 0.45
    delta0: float = 0.05
    delta_min: float = 0.02
    delta_max: float = 0.10
    K_min: float = 0.10

    # Tech/depth
    RP0: float = 1.0
    RP_edu: float = 0.35
    RP_inno: float = 0.45
    depth_share: float = 0.65
    d_max: float = 0.40
    k_d: float = 0.08
    g0: float = 0.005
    g_depth: float = 0.03
    g_spill: float = 0.02
    g_leak: float = 0.02
    g_min: float = -0.01
    g_max: float = 0.07
    A_min: float = 0.2

    # Pricing
    kappa_inelastic: float = 0.18
    kappa_normal: float = 0.12
    kappa_elastic: float = 0.08


PARAMS = Parameters()

INITIAL_PLAYER = {
    "K": 1.0,
    "L": 1.0,
    "A": 1.0,
    "R": 0.5,
    "H": 0.5,
    "FX": 20.0,
    "D": 0.6,
    "pi": 0.02,
    "u": 0.05,
    "d": 0.0,
    "p": 0.0,
    "prev_Y": 90.0,
}

INITIAL_WORLD = {
    "P": {g: 1.0 for g in GOODS},
    "P_prev": {g: 1.0 for g in GOODS},
    "S_world": {g: 200.0 for g in GOODS},
    "D_world": {g: 200.0 for g in GOODS},
    "P_min": {g: 0.2 for g in GOODS},
}

SYSTEM_EFFECTS = {
    "Education": {"g_base": 0.004, "retrain": 0.006},
    "Logistics": {"tau_trade": -0.05, "spill": 0.02},
    "EnergyGrid": {"m_sys": 0.02, "leak": -0.01},
    "FinancialSystem": {"credit_fx": 3.0, "eta": 0.01},
    "LegalSystem": {"delta": -0.004, "tax_sys": 0.01},
    "SafetyNet": {"retrain": 0.012, "m_sys": 0.01},
    "Innovation": {"g_base": 0.006, "spill": 0.025},
}

BASE_DERIVED = {
    "tau_trade": 1.0,
    "credit_fx": 0.0,
    "g_base_sys": 0.003,
    "spill": 0.02,
    "leak": 0.02,
    "retrain": 0.00,
    "m_sys": 1.0,
    "eta_bonus": 0.0,
    "delta_bonus": 0.0,
    "tax_sys": 0.0,
    "e_sys": 0.0,
    "o_sys": 0.0,
}

# Turn-only event deck
EVENTS = [
    {"name": "Bumper Harvest", "supply": {"Food": 35}, "demand": {}, "price_shock": {"Food": -0.04}, "player": {}},
    {"name": "Energy Crunch", "supply": {"Energy": -28}, "demand": {"Energy": 18}, "price_shock": {"Energy": 0.06}, "player": {}},
    {"name": "Shipping Snarls", "supply": {"Manufactures": -20, "Materials": -12}, "demand": {}, "price_shock": {"Manufactures": 0.05}, "player": {}},
    {"name": "Construction Boom", "supply": {}, "demand": {"Materials": 26, "Manufactures": 22}, "price_shock": {"Materials": 0.04}, "player": {}},
    {"name": "Service Slump", "supply": {"Services": -20}, "demand": {"Services": -15}, "price_shock": {"Services": 0.02}, "player": {}},
    {"name": "Food Panic", "supply": {"Food": -22}, "demand": {"Food": 16}, "price_shock": {"Food": 0.05}, "player": {"shock_hit_H": -0.04}},
    {"name": "Tech Transfer", "supply": {"Services": 20}, "demand": {"Manufactures": 12}, "price_shock": {}, "player": {"shock_hit_R": 0.03}},
    {"name": "Commodity Glut", "supply": {"Materials": 30, "Energy": 20}, "demand": {}, "price_shock": {"Materials": -0.04}, "player": {}},
    {"name": "Capital Damage Storm", "supply": {}, "demand": {}, "price_shock": {}, "player": {"shock_damage_K": 0.04}},
    {"name": "Policy Confidence", "supply": {}, "demand": {}, "price_shock": {}, "player": {"shock_hit_R": 0.04, "shock_hit_H": 0.03}},
    {"name": "Regional Blackouts", "supply": {"Energy": -24}, "demand": {"Energy": 10}, "price_shock": {"Energy": 0.04}, "player": {"shock_hit_H": -0.03}},
    {"name": "Industrial Reopening", "supply": {"Manufactures": 24}, "demand": {"Energy": 10}, "price_shock": {"Manufactures": -0.03}, "player": {}},
]
