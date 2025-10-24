# File: app/model.py
"""
Model module for UrbanPulse Building Monitor.
Provides:
    predict_building_health(row)
You can replace the simple heuristic below with your trained ML model.
"""

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------
# Simple Heuristic (Baseline)
# ---------------------------------------------------------------------

def predict_building_health(row: pd.Series) -> float:
    """
    Predicts building health rating (0–10 scale).

    You can replace this logic with your ML model inference.
    Expected features (optional):
        - age / construction_year
        - damage_count
        - maintenance_history
        - structural_audit_result
        - environmental_score
        - occupancy_type
    """
    # Estimate age
    try:
        year = int(row.get("construction_year", 2020))
        age = 2025 - year
    except Exception:
        age = 10

    # Damage / structure modifiers
    damage = row.get("damage_count", 0) or 0
    audit = str(row.get("structural_audit_result", "pass")).lower()

    # Base health
    rating = 9.0

    # Age penalty
    if age > 20:
        rating -= (age - 20) * 0.05
    if age > 50:
        rating -= 1.0

    # Structural audit penalty
    if "fail" in audit or "not" in audit:
        rating -= 2.0

    # Damage penalty
    rating -= damage * 0.3

    # Clamp between 0–10
    return float(np.clip(rating, 0, 10))


# ---------------------------------------------------------------------
# Optional: Load a trained model (if available)
# ---------------------------------------------------------------------
"""
If you have a trained ML model saved (e.g., joblib file), you can load it like this:

import joblib

_model = joblib.load("models/building_health_model.pkl")

def predict_building_health(row):
    features = [
        row.get("feature1"), row.get("feature2"), ...
    ]
    rating = _model.predict([features])[0]
    return float(np.clip(rating, 0, 10))
"""
