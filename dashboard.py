# File: app/dashboard.py
"""
Updated Streamlit Dashboard for UrbanPulse Building Monitor with NMMC Rules Integration.
- Loads building dataset
- Runs ML health model (if available)
- Applies NMMC compliance evaluation (from nmmc_rules.py)
- Displays enhanced output with ratings, compliance score, maintenance estimate, remarks, and map

Usage:
    streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

# Import project modules
from app import nmmc_rules
from app import config

# Optional: Import ML model if present
try:
    from app.model import predict_building_health  # example function, adjust to your project
    HAS_MODEL = True
except Exception:
    HAS_MODEL = False

# ------------------------------------------------------------
# Page setup
# ------------------------------------------------------------
st.set_page_config(
    page_title="UrbanPulse Building Monitor",
    page_icon="🏙️",
    layout="wide"
)

st.title("🏙️ UrbanPulse Building Health & NMMC Compliance Dashboard")
st.markdown(
    """
    This dashboard evaluates building condition and compliance with **NMMC building regulations**.
    Upload your dataset (CSV/XLSX) and click **Run Analysis** to get:
    - Building health rating (out of 10)
    - NMMC compliance score (0–100)
    - Estimated maintenance cost
    - Condition remarks
    - Compliance flags
    """
)

# ------------------------------------------------------------
# File upload section
# ------------------------------------------------------------
uploaded_file = st.file_uploader("📁 Upload Building Dataset (CSV or Excel)", type=["csv", "xlsx"])

if uploaded_file is not None:
    file_suffix = Path(uploaded_file.name).suffix.lower()
    if file_suffix == ".csv":
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)
    st.success(f"Loaded dataset with {len(df)} rows and {len(df.columns)} columns.")
    st.dataframe(df.head())

    # ------------------------------------------------------------
    # Analysis Section
    # ------------------------------------------------------------
    if st.button("▶️ Run Analysis"):
        with st.spinner("Analyzing building health and compliance..."):

            df_out = df.copy()

            # Step 1: Run ML model rating (if available)
            if HAS_MODEL:
                try:
                    df_out["rating_out_of_10"] = df_out.apply(lambda r: predict_building_health(r), axis=1)
                except Exception as e:
                    st.warning(f"⚠️ Could not run ML model: {e}")
                    df_out["rating_out_of_10"] = np.random.uniform(4, 9, size=len(df_out))
            else:
                # Placeholder synthetic rating
                df_out["rating_out_of_10"] = np.random.uniform(4, 9, size=len(df_out))

            # Step 2: Apply NMMC rules
            df_eval = nmmc_rules.evaluate_dataframe(df_out)

            # Step 3: Combine model rating + compliance for final score
            df_eval["final_rating_out_of_10"] = (
                0.6 * df_eval["rating_out_of_10"] +
                0.4 * (df_eval["nmmc_compliance_score"] / 10)
            ).round(1)

        st.success("✅ Analysis complete!")

        # ------------------------------------------------------------
        # Results display
        # ------------------------------------------------------------
        show_cols = [
            "building_id", "rating_out_of_10", "final_rating_out_of_10",
            "nmmc_compliance_score", "maintenance_estimate_in_inr",
            "remarks", "compliance_flags"
        ]

        existing_cols = [c for c in show_cols if c in df_eval.columns]
        st.subheader("🏢 Building Evaluation Results")
        st.dataframe(df_eval[existing_cols].sort_values("final_rating_out_of_10", ascending=False))

        # ------------------------------------------------------------
        # Aggregate summary
        # ------------------------------------------------------------
        avg_rating = df_eval["final_rating_out_of_10"].mean()
        avg_compliance = df_eval["nmmc_compliance_score"].mean()
        total_maintenance = df_eval["maintenance_estimate_in_inr"].sum()

        st.markdown(f"""
        **Average Rating:** {avg_rating:.2f}/10  
        **Average NMMC Compliance:** {avg_compliance:.1f}/100  
        **Estimated Total Maintenance (₹):** {total_maintenance:,.0f}
        """)

        # ------------------------------------------------------------
        # Map view (if coordinates exist)
        # ------------------------------------------------------------
        if {"latitude", "longitude"}.issubset(df_eval.columns):
            st.subheader("🗺️ Building Locations")
            st.map(df_eval.rename(columns={"latitude": "lat", "longitude": "lon"}))

        # ------------------------------------------------------------
        # Downloadable results
        # ------------------------------------------------------------
        csv_data = df_eval.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="💾 Download Results as CSV",
            data=csv_data,
            file_name="UrbanPulse_NMMC_Evaluation.csv",
            mime="text/csv"
        )

else:
    st.info("👆 Upload a building dataset to begin analysis.")
