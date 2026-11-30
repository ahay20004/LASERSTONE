"""Physical quantities, separate from legacy heuristic scores."""
from math import isfinite
from numbers import Real

def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    return float(value)

def decay_rates(phi_f, lifetime_s):
    """Single-state first-order model; all rates in s^-1."""
    phi = _finite(phi_f, "phi_f")
    tau = _finite(lifetime_s, "lifetime_s")
    if not 0 <= phi <= 1 or tau <= 0:
        raise ValueError("Require 0 <= phi_f <= 1 and lifetime_s > 0")
    kr, knr = phi / tau, (1 - phi) / tau
    if not all(isfinite(v) for v in (kr, knr, kr + knr)):
        raise ValueError("Non-finite decay rate")
    return {"k_r_s_inv": kr, "k_nr_s_inv": knr,
            "model": "SINGLE_STATE_FIRST_ORDER",
            "claim_scope": "MODEL_DERIVED_NOT_EXPERIMENTALLY_VALIDATED"}

def optical_power_ratio(output_power_w, pump_power_w):
    """Power ratio for explicitly supplied powers; not a laser proof."""
    out = _finite(output_power_w, "output_power_w")
    pump = _finite(pump_power_w, "pump_power_w")
    if out < 0 or pump <= 0:
        raise ValueError("Require nonnegative output and positive pump power")
    ratio = out / pump
    if not isfinite(ratio):
        raise ValueError("Non-finite power ratio")
    return {"optical_power_ratio": ratio,
            "requires_energy_balance_review": ratio > 1,
            "claim_scope": "INPUT_DERIVED_POWER_RATIO_ONLY"}

def legacy_heuristic_score(score):
    """Preserve legacy score without interpreting it as a physical efficiency."""
    value = _finite(score, "score")
    if not 0 <= value <= 100:
        raise ValueError("Score must be between 0 and 100")
    return {"heuristic_score": value, "scale": "0_TO_100",
            "physical_efficiency": None}
