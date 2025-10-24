# File: app/config.py
# ===============================================================
# 🌆 UrbanPulse Building Monitor Configuration
# Combined API, Database, and NMMC Rules Settings
# ===============================================================

# ---------------------------------------------------------------------
# 🌐 API Configuration
# ---------------------------------------------------------------------
API_URLS = {
    "GOOGLE_BUILDINGS": "https://earthengine.googleapis.com/v1/projects/earthengine-legacy/assets/GOOGLE/Research/open-buildings-v3-polygons",
    "EQUINOR_MAINTENANCE": "https://equinor.github.io/maintenance-api-docs/?mock-response=true",
    "OPEN_METEO": "https://air-quality-api.open-meteo.com/v1/air-quality"
}

# Refresh data from APIs every 1 hour (in seconds)
DATA_REFRESH_INTERVAL = 3600  

# SQLite database used to store building health and evaluation data
DATABASE_URL = "sqlite:///building_health.db"

# ---------------------------------------------------------------------
# 🏗️ NMMC Rules Configuration
# ---------------------------------------------------------------------
"""
Configuration parameters for:
 - NMMC rule weighting
 - Maintenance cost estimation
 - Building age and FSI thresholds

All parameters are imported by nmmc_rules.py and dashboard.py
"""

# ---------------------------------------------------------------------
# Basic App Metadata
# ---------------------------------------------------------------------
APP_NAME = "UrbanPulse Building Monitor"
VERSION = "2.0"
AUTHOR = "Deep & GPT-5 (Upgraded with NMMC Rules Integration)"
CITY = "Navi Mumbai"
AUTHORITY = "NMMC"

# ---------------------------------------------------------------------
# NMMC Evaluation Parameters
# ---------------------------------------------------------------------

# Base rate for maintenance estimate (per m²)
BASE_RATE_PER_SQM = 150  # ₹ per sqm per year

# Weight (penalty) distribution for rule categories (total ≈ 100)
NMMC_WEIGHTS = {
    "structural": 30,        # Aging/structural issues
    "legal": 20,             # Missing OC / legal compliance
    "fire": 15,              # Missing Fire NOC
    "fsi": 10,               # Overbuilt FSI
    "access_parking": 10,    # Parking and access
    "utilities": 8,          # Water/Sewage
    "special_zone": 7        # CRZ or heritage zone restrictions
}

# ---------------------------------------------------------------------
# Thresholds & Multipliers
# ---------------------------------------------------------------------

# Acceptable FSI overbuild tolerance (2% default)
FSI_TOLERANCE = 0.02

# Building age thresholds (in years)
AGE_MINOR_THRESHOLD = 30   # minor audit required after 30 years
AGE_MAJOR_THRESHOLD = 50   # mandatory structural audit after 50 years
AGE_BASELINE = 20          # after which maintenance cost increases
AGE_RATE_PER_YEAR = 0.02   # +2% per year after baseline

# Structural failure multiplier for maintenance cost
STRUCTURAL_FAIL_MULTIPLIER = 1.5

# Damage multiplier (per damage flag)
DAMAGE_FACTOR_PER_FLAG = 0.2  # +20% cost per damage issue

# ---------------------------------------------------------------------
# 🖥️ Dashboard Display Settings
# ---------------------------------------------------------------------
SHOW_MAP = True
THEME = "light"
CURRENCY = "INR"

# ---------------------------------------------------------------------
# 🔑 Optional: API Keys or External Sources
# ---------------------------------------------------------------------
MAPBOX_TOKEN = ""
GOOGLE_API_KEY = ""

# ---------------------------------------------------------------------
# 🧠 Developer Notes
# ---------------------------------------------------------------------
"""
To adjust evaluation sensitivity:
- Increase WEIGHTS['structural'] to penalize aging more.
- Lower BASE_RATE_PER_SQM if your area has cheaper maintenance.
- Modify AGE_RATE_PER_YEAR to match your depreciation model.

To integrate more official NMMC DCR clauses:
- Add new flags in nmmc_rules.evaluate_building()
- Include environmental, seismic, or fire-safety subrules.
"""
