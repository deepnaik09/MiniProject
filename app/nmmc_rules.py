# File: app/nmmc_rules.py
"""
NMMC rule evaluator for UrbanPulse Building Monitor.

Provides:
 - evaluate_building(row): evaluate a single building (pandas Series) against NMMC-style rules.
 - evaluate_dataframe(df): evaluate an entire DataFrame and return a DataFrame with added columns.
 - Configurable weights and base maintenance rate (can be overridden by values in config.py).

NOTE:
 - This module is intentionally defensive about missing columns.
 - It returns:
     nmmc_compliance_score (0-100),
     maintenance_estimate_in_inr (int),
     remarks (short text),
     compliance_flags (comma-separated str)
 - Tweak BASE_RATE_PER_SQM and WEIGHTS to match local calibration.
"""

from datetime import datetime
from typing import Dict, Any
import pandas as pd

# Try to import overrides from project's config if present.
try:
    from app import config as project_config  # if config moved, adjust import
except Exception:
    try:
        import config as project_config  # fallback to top-level config.py
    except Exception:
        project_config = None

CURRENT_YEAR = datetime.now().year

# Default tunable parameters (can be overridden by adding to config.py as attributes)
BASE_RATE_PER_SQM = getattr(project_config, "BASE_RATE_PER_SQM", 150)  # INR per sqm per year
WEIGHTS = getattr(project_config, "NMMC_WEIGHTS", {
    "structural": 30,
    "legal": 20,
    "fire": 15,
    "fsi": 10,
    "access_parking": 10,
    "utilities": 8,
    "special_zone": 7
})

# Small tolerances and thresholds
FSI_TOLERANCE = getattr(project_config, "FSI_TOLERANCE", 0.02)  # 2% tolerance
AGE_MINOR_THRESHOLD = getattr(project_config, "AGE_MINOR_THRESHOLD", 30)
AGE_MAJOR_THRESHOLD = getattr(project_config, "AGE_MAJOR_THRESHOLD", 50)
AGE_BASELINE = getattr(project_config, "AGE_BASELINE", 20)  # age after which maintenance increases
AGE_RATE_PER_YEAR = getattr(project_config, "AGE_RATE_PER_YEAR", 0.02)  # 2% per year after baseline
STRUCTURAL_FAIL_MULTIPLIER = getattr(project_config, "STRUCTURAL_FAIL_MULTIPLIER", 1.5)
DAMAGE_FACTOR_PER_FLAG = getattr(project_config, "DAMAGE_FACTOR_PER_FLAG", 0.2)  # 20% per damage flag

def _safe_get(row: pd.Series, key: str, default=None):
    """Safe getter from a Series/Dict-like object."""
    if key in row:
        return row.get(key)
    # try alternative keys common in datasets
    alt_map = {
        "built_up_area_sqm": ["built_up_area", "built_area", "builtup_area_sqm"],
        "sanctioned_built_up_area": ["sanctioned_built_up_area_sqm", "sanctioned_area"],
        "construction_year": ["year_built", "built_year", "construction_year"],
        "floors": ["num_floors", "no_of_floors"],
        "occupancy_certificate": ["oc", "occupancy_cert", "occupancy_certificate"],
        "fire_noc": ["fire_noc", "fire_certificate"],
        "structural_audit_result": ["structural_audit_result", "audit_result"],
        "damage_count": ["damage_count", "damage_flags_count"],
    }
    if key in alt_map:
        for alt in alt_map[key]:
            if alt in row:
                return row.get(alt)
    return default

def evaluate_building(row: pd.Series) -> Dict[str, Any]:
    """
    Evaluate one building row (pandas Series or dict-like) and return a dict with:
      - nmmc_compliance_score: float (0-100)
      - maintenance_estimate_in_inr: int
      - remarks: str
      - compliance_flags: str (comma-separated)
    """
    penalties = 0.0
    flags = []

    # --- Get fields safely ---
    construction_year = _safe_get(row, "construction_year", None)
    try:
        age = (CURRENT_YEAR - int(construction_year)) if construction_year else 0
    except Exception:
        age = 0

    structural_audit_result = _safe_get(row, "structural_audit_result", None)
    occupancy_certificate = _safe_get(row, "occupancy_certificate", False)
    fire_noc = _safe_get(row, "fire_noc", False)
    occupancy_type = str(_safe_get(row, "occupancy_type", "") or "").strip().lower()
    sanctioned = _safe_get(row, "sanctioned_built_up_area", None)
    actual = _safe_get(row, "built_up_area_sqm", None)
    provided_parking = _safe_get(row, "parking_slots_provided", None)
    required_parking = _safe_get(row, "required_parking_slots", None)
    water_conn = _safe_get(row, "water_connection", True)
    sewage_conn = _safe_get(row, "sewage_connection", True)
    crz_flag = bool(_safe_get(row, "crz_zone", False))
    heritage_flag = bool(_safe_get(row, "heritage_zone", False))
    damage_count = _safe_get(row, "damage_count", 0) or 0

    # Ensure numeric types where possible
    try:
        actual = float(actual) if actual is not None else None
    except Exception:
        actual = None
    try:
        sanctioned = float(sanctioned) if sanctioned is not None else None
    except Exception:
        sanctioned = None

    # --- Structural checks & age based penalties ---
    structural_fail = False
    if structural_audit_result is not None:
        s = str(structural_audit_result).lower()
        if s in ("fail", "failed", "no", "not ok", "not_passed"):
            structural_fail = True

    if structural_fail:
        penalties += WEIGHTS.get("structural", 30)
        flags.append("structural_issue")
    else:
        if age >= AGE_MAJOR_THRESHOLD:
            penalties += WEIGHTS.get("structural", 30)
            flags.append("aged_building")
        elif age >= AGE_MINOR_THRESHOLD:
            penalties += WEIGHTS.get("structural", 30) * 0.5
            flags.append("aged_building_minor")

    # --- Legal / Occupancy Certificate ---
    if not (bool(occupancy_certificate) and str(occupancy_certificate).strip().lower() not in ("false","0","none","nan","")):
        penalties += WEIGHTS.get("legal", 20)
        flags.append("no_OC")

    # --- Fire safety: apply mainly for commercial/institutional/mixed-use high risk types ---
    if occupancy_type in ("commercial", "institutional", "assembly", "mixed", "industrial"):
        if not (bool(fire_noc) and str(fire_noc).strip().lower() not in ("false","0","none","nan","")):
            penalties += WEIGHTS.get("fire", 15)
            flags.append("no_fire_noc")

    # --- FSI / Overbuilt ---
    if sanctioned and actual:
        try:
            # Excess beyond small tolerance
            if actual > sanctioned * (1 + FSI_TOLERANCE):
                penalties += WEIGHTS.get("fsi", 10)
                flags.append("excess_FSI")
        except Exception:
            pass

    # --- Parking / Access ---
    if required_parking is not None and provided_parking is not None:
        try:
            if float(provided_parking) < float(required_parking):
                penalties += WEIGHTS.get("access_parking", 10)
                flags.append("insufficient_parking")
        except Exception:
            pass

    # --- Utilities ---
    if not (bool(water_conn) and bool(sewage_conn)):
        penalties += WEIGHTS.get("utilities", 8)
        flags.append("utilities_missing")

    # --- Special zones ---
    if crz_flag or heritage_flag:
        penalties += WEIGHTS.get("special_zone", 7) * 0.7
        flags.append("special_zone_restrictions")

    # Cap penalties and compute compliance score
    penalties = min(penalties, 100.0)
    compliance_score = max(0.0, 100.0 - penalties)

    # --- Maintenance estimate calculation ---
    # Use actual built-up area if available, else sanctioned area, else 0
    built_up = actual or sanctioned or 0.0
    try:
        base_cost = float(built_up) * float(BASE_RATE_PER_SQM)
    except Exception:
        base_cost = 0.0

    # Age factor: increases for years beyond baseline
    age_factor = 1.0
    if age > AGE_BASELINE:
        age_factor += (age - AGE_BASELINE) * AGE_RATE_PER_YEAR

    structural_penalty_mul = STRUCTURAL_FAIL_MULTIPLIER if structural_fail else 1.0
    damage_factor = 1.0 + (float(damage_count) * DAMAGE_FACTOR_PER_FLAG)

    maintenance_estimate = int(round(base_cost * age_factor * structural_penalty_mul * damage_factor))

    # --- Remarks logic ---
    if "structural_issue" in flags:
        remarks = "Immediate structural audit & major repairs required"
    elif "no_OC" in flags and compliance_score < 70:
        remarks = "Legal non-compliance: apply for OC"
    elif compliance_score < 50:
        remarks = "Needs significant repairs / compliance work"
    elif compliance_score < 75:
        remarks = "Minor repairs recommended"
    else:
        remarks = "Good condition"

    # Build return structure
    return {
        "nmmc_compliance_score": round(float(compliance_score), 1),
        "maintenance_estimate_in_inr": maintenance_estimate,
        "remarks": remarks,
        "compliance_flags": ",".join(flags) if flags else "ok"
    }


def evaluate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply evaluate_building to every row in df and return a new DataFrame with added columns:
      - nmmc_compliance_score
      - maintenance_estimate_in_inr
      - remarks
      - compliance_flags

    This uses DataFrame.apply(row-wise) for clarity. If your dataset is very large, consider
    vectorizing or chunking for performance.
    """
    if df is None or len(df) == 0:
        # return empty additions
        return df

    # Apply evaluation row-wise and expand results
    results = df.apply(lambda r: evaluate_building(r), axis=1).tolist()
    results_df = pd.DataFrame(results, index=df.index)

    out_df = pd.concat([df.reset_index(drop=True), results_df.reset_index(drop=True)], axis=1)
    return out_df
