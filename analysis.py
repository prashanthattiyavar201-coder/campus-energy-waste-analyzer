"""
Energy Waste Analysis Engine for Campus Energy Waste Analyzer.

This module provides reusable analytical functions to:
- Detect energy waste incidents when rooms are empty and appliances remain ON.
- Compute light, fan, and combined wasted energy in kWh.
- Compute financial waste cost in Indian Rupees (₹) based on configurable tariffs.
- Compute incident counts, room frequency, breakdown by room type, and time-of-day periods.
- Gracefully handle empty datasets, missing fields, and edge cases.
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import config


def classify_time_period(time_str: str) -> str:
    """
    Classify observation time string (HH:MM) into campus operational periods:
    - Morning (07:00 - 11:59)
    - Afternoon (12:00 - 16:59)
    - Evening (17:00 - 20:59)
    - Night / Off-Hours (21:00 - 06:59)
    """
    try:
        if not isinstance(time_str, str) or ":" not in time_str:
            return "Unknown"
        hour = int(time_str.split(":")[0].strip())
        if 7 <= hour < 12:
            return "Morning (07:00-12:00)"
        elif 12 <= hour < 17:
            return "Afternoon (12:00-17:00)"
        elif 17 <= hour < 21:
            return "Evening (17:00-21:00)"
        else:
            return "Night / Off-Hours (21:00-07:00)"
    except Exception:
        return "Unknown"


def compute_energy_waste_records(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Compute appliance-level power, wasted energy (kWh), and wasted cost (INR) for each observation.
    
    Formula:
      Light Power (W) = Number of Lights * Wattage per Light
      Fan Power (W) = Number of Fans * Wattage per Fan
      Wasted Energy (kWh) = Power (W) * Duration (Minutes) / (60 * 1000)
      Wasted Cost (INR) = Wasted Energy (kWh) * Tariff Rate
      
    Flags:
      - is_empty: True if Occupancy Status == 'Empty'
      - lights_wasted: True if is_empty and Lights Status == 'ON'
      - fans_wasted: True if is_empty and Fans Status == 'ON'
      - is_waste_incident: True if lights_wasted or fans_wasted
    """
    if df is None or df.empty:
        empty_cols = list(config.REQUIRED_COLUMNS) + [
            "Light_Power_Watts", "Fan_Power_Watts",
            "Is_Empty", "Lights_Wasted", "Fans_Wasted", "Is_Waste_Incident",
            "Waste_Category",
            "Wasted_Lights_kWh", "Wasted_Fans_kWh", "Total_Wasted_kWh",
            "Wasted_Cost_INR", "Time_Period"
        ]
        return pd.DataFrame(columns=empty_cols)

    df_out = df.copy()

    # Ensure required columns exist; fill missing if necessary
    for col in ["Occupancy Status", "Lights Status", "Fans Status"]:
        if col in df_out.columns:
            df_out[col] = df_out[col].astype(str).str.strip()
        else:
            df_out[col] = "Unknown"

    # Numeric conversions with safe defaults
    df_out["Number of Lights"] = pd.to_numeric(df_out.get("Number of Lights", 0), errors="coerce").fillna(0).clip(lower=0)
    df_out["Number of Fans"] = pd.to_numeric(df_out.get("Number of Fans", 0), errors="coerce").fillna(0).clip(lower=0)
    df_out["Wattage per Light"] = pd.to_numeric(df_out.get("Wattage per Light", 0), errors="coerce").fillna(0).clip(lower=0)
    df_out["Wattage per Fan"] = pd.to_numeric(df_out.get("Wattage per Fan", 0), errors="coerce").fillna(0).clip(lower=0)
    df_out["Duration (Minutes)"] = pd.to_numeric(df_out.get("Duration (Minutes)", 0), errors="coerce").fillna(0).clip(lower=0)

    # 1. Connected load calculations (Watts)
    df_out["Light_Power_Watts"] = df_out["Number of Lights"] * df_out["Wattage per Light"]
    df_out["Fan_Power_Watts"] = df_out["Number of Fans"] * df_out["Wattage per Fan"]

    # 2. Waste conditions
    is_empty = df_out["Occupancy Status"].str.lower() == "empty"
    lights_on = df_out["Lights Status"].str.upper() == "ON"
    fans_on = df_out["Fans Status"].str.upper() == "ON"

    df_out["Is_Empty"] = is_empty
    df_out["Lights_Wasted"] = is_empty & lights_on
    df_out["Fans_Wasted"] = is_empty & fans_on
    df_out["Is_Waste_Incident"] = df_out["Lights_Wasted"] | df_out["Fans_Wasted"]

    # Categorize incident
    conditions = [
        df_out["Lights_Wasted"] & df_out["Fans_Wasted"],
        df_out["Lights_Wasted"] & (~df_out["Fans_Wasted"]),
        (~df_out["Lights_Wasted"]) & df_out["Fans_Wasted"]
    ]
    categories = ["Both Lights & Fans", "Lights Only", "Fans Only"]
    df_out["Waste_Category"] = np.select(conditions, categories, default="No Waste")

    # 3. Energy Waste calculation (kWh): Power(W) * Duration(Minutes) / 60 / 1000
    # Strictly zero when not wasted to avoid double-counting or attributing energy to occupied periods
    duration_hrs = df_out["Duration (Minutes)"] / 60.0

    df_out["Wasted_Lights_kWh"] = np.where(
        df_out["Lights_Wasted"],
        (df_out["Light_Power_Watts"] * duration_hrs) / 1000.0,
        0.0
    )

    df_out["Wasted_Fans_kWh"] = np.where(
        df_out["Fans_Wasted"],
        (df_out["Fan_Power_Watts"] * duration_hrs) / 1000.0,
        0.0
    )

    df_out["Total_Wasted_kWh"] = df_out["Wasted_Lights_kWh"] + df_out["Wasted_Fans_kWh"]

    # 4. Financial cost calculation (INR)
    effective_tariff = max(0.0, float(tariff_inr_per_kwh))
    df_out["Wasted_Cost_INR"] = df_out["Total_Wasted_kWh"] * effective_tariff

    # 5. Time Period classification
    if "Observation Time" in df_out.columns:
        df_out["Time_Period"] = df_out["Observation Time"].astype(str).apply(classify_time_period)
    else:
        df_out["Time_Period"] = "Unknown"

    return df_out


def calculate_overall_waste_summary(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> Dict[str, Any]:
    """
    Computes aggregated summary KPIs:
    - Total observations
    - Total waste incidents and rate (%)
    - Breakdown of incidents (Lights only, Fans only, Both)
    - Total wasted energy (kWh) from lights, fans, and combined
    - Total estimated financial loss in INR
    - Average waste duration per incident
    - Tariff and assumptions applied
    """
    if df is None or df.empty:
        return {
            "total_observations": 0,
            "total_waste_incidents": 0,
            "waste_incident_rate_pct": 0.0,
            "both_lights_fans_incidents": 0,
            "lights_only_incidents": 0,
            "fans_only_incidents": 0,
            "wasted_lights_kwh": 0.0,
            "wasted_fans_kwh": 0.0,
            "total_wasted_kwh": 0.0,
            "total_wasted_cost_inr": 0.0,
            "avg_waste_duration_minutes": 0.0,
            "applied_tariff_inr_per_kwh": float(tariff_inr_per_kwh),
            "assumptions": config.ANALYTICAL_ASSUMPTIONS
        }

    # Ensure energy records are computed
    df_computed = compute_energy_waste_records(df, tariff_inr_per_kwh)
    total_obs = len(df_computed)
    waste_df = df_computed[df_computed["Is_Waste_Incident"]]

    total_incidents = len(waste_df)
    waste_rate = (total_incidents / total_obs * 100.0) if total_obs > 0 else 0.0

    both_count = int((waste_df["Waste_Category"] == "Both Lights & Fans").sum())
    lights_only_count = int((waste_df["Waste_Category"] == "Lights Only").sum())
    fans_only_count = int((waste_df["Waste_Category"] == "Fans Only").sum())

    wasted_lights_kwh = float(waste_df["Wasted_Lights_kWh"].sum())
    wasted_fans_kwh = float(waste_df["Wasted_Fans_kWh"].sum())
    total_wasted_kwh = float(waste_df["Total_Wasted_kWh"].sum())
    total_wasted_cost = float(waste_df["Wasted_Cost_INR"].sum())
    avg_duration = float(waste_df["Duration (Minutes)"].mean()) if total_incidents > 0 else 0.0

    return {
        "total_observations": total_obs,
        "total_waste_incidents": total_incidents,
        "waste_incident_rate_pct": round(waste_rate, 2),
        "both_lights_fans_incidents": both_count,
        "lights_only_incidents": lights_only_count,
        "fans_only_incidents": fans_only_count,
        "wasted_lights_kwh": round(wasted_lights_kwh, 3),
        "wasted_fans_kwh": round(wasted_fans_kwh, 3),
        "total_wasted_kwh": round(total_wasted_kwh, 3),
        "total_wasted_cost_inr": round(total_wasted_cost, 2),
        "avg_waste_duration_minutes": round(avg_duration, 1),
        "applied_tariff_inr_per_kwh": float(tariff_inr_per_kwh),
        "assumptions": config.ANALYTICAL_ASSUMPTIONS
    }


def analyze_waste_by_room(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Computes waste frequency, wasted kWh, and financial cost grouped by individual room.
    Returns DataFrame sorted descending by total wasted kWh.
    """
    columns = [
        "Block Name", "Room Number", "Room Type",
        "Total Observations", "Waste Incidents", "Incident Rate (%)",
        "Wasted Lights (kWh)", "Wasted Fans (kWh)", "Total Wasted (kWh)",
        "Wasted Cost (INR)"
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    df_computed = compute_energy_waste_records(df, tariff_inr_per_kwh)

    # Group by room identity
    group_cols = ["Block Name", "Room Number", "Room Type"]
    
    # Pre-calculate duration of waste specifically
    df_computed["Waste_Duration_Minutes"] = np.where(
        df_computed["Is_Waste_Incident"],
        df_computed["Duration (Minutes)"],
        0.0
    )

    grouped = df_computed.groupby(group_cols, as_index=False).agg(
        Total_Observations=("Room Number", "count"),
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Total_Waste_Duration_Minutes=("Waste_Duration_Minutes", "sum"),
        Wasted_Lights_kWh=("Wasted_Lights_kWh", "sum"),
        Wasted_Fans_kWh=("Wasted_Fans_kWh", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
        Wasted_Cost_INR=("Wasted_Cost_INR", "sum")
    )

    grouped["Incident Rate (%)"] = (
        (grouped["Waste_Incidents"] / grouped["Total_Observations"]) * 100.0
    ).round(1)

    grouped["Total_Waste_Duration_Minutes"] = grouped["Total_Waste_Duration_Minutes"].round(0).astype(int)
    grouped["Wasted_Lights_kWh"] = grouped["Wasted_Lights_kWh"].round(3)
    grouped["Wasted_Fans_kWh"] = grouped["Wasted_Fans_kWh"].round(3)
    grouped["Total_Wasted_kWh"] = grouped["Total_Wasted_kWh"].round(3)
    grouped["Wasted_Cost_INR"] = grouped["Wasted_Cost_INR"].round(2)

    grouped = grouped.rename(columns={
        "Total_Observations": "Total Observations",
        "Waste_Incidents": "Waste Incidents",
        "Total_Waste_Duration_Minutes": "Waste Duration (Minutes)",
        "Wasted_Lights_kWh": "Wasted Lights (kWh)",
        "Wasted_Fans_kWh": "Wasted Fans (kWh)",
        "Total_Wasted_kWh": "Total Wasted (kWh)",
        "Wasted_Cost_INR": "Wasted Cost (INR)"
    })

    return grouped.sort_values(by="Total Wasted (kWh)", ascending=False).reset_index(drop=True)



def analyze_waste_by_room_type(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Computes energy waste metrics grouped by Room Type.
    Returns DataFrame sorted descending by Total Wasted (kWh).
    """
    columns = [
        "Room Type", "Total Observations", "Waste Incidents", "Incident Rate (%)",
        "Wasted Lights (kWh)", "Wasted Fans (kWh)", "Total Wasted (kWh)",
        "Wasted Cost (INR)", "Share of Total Waste (%)"
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    df_computed = compute_energy_waste_records(df, tariff_inr_per_kwh)

    grouped = df_computed.groupby("Room Type", as_index=False).agg(
        Total_Observations=("Room Type", "count"),
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Wasted_Lights_kWh=("Wasted_Lights_kWh", "sum"),
        Wasted_Fans_kWh=("Wasted_Fans_kWh", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
        Wasted_Cost_INR=("Wasted_Cost_INR", "sum")
    )

    total_campus_waste_kwh = grouped["Total_Wasted_kWh"].sum()

    grouped["Incident Rate (%)"] = (
        (grouped["Waste_Incidents"] / grouped["Total_Observations"]) * 100.0
    ).round(1)

    if total_campus_waste_kwh > 0:
        grouped["Share of Total Waste (%)"] = (
            (grouped["Total_Wasted_kWh"] / total_campus_waste_kwh) * 100.0
        ).round(1)
    else:
        grouped["Share of Total Waste (%)"] = 0.0

    grouped["Wasted_Lights_kWh"] = grouped["Wasted_Lights_kWh"].round(3)
    grouped["Wasted_Fans_kWh"] = grouped["Wasted_Fans_kWh"].round(3)
    grouped["Total_Wasted_kWh"] = grouped["Total_Wasted_kWh"].round(3)
    grouped["Wasted_Cost_INR"] = grouped["Wasted_Cost_INR"].round(2)

    grouped = grouped.rename(columns={
        "Total_Observations": "Total Observations",
        "Waste_Incidents": "Waste Incidents",
        "Wasted_Lights_kWh": "Wasted Lights (kWh)",
        "Wasted_Fans_kWh": "Wasted Fans (kWh)",
        "Total_Wasted_kWh": "Total Wasted (kWh)",
        "Wasted_Cost_INR": "Wasted Cost (INR)"
    })

    return grouped.sort_values(by="Total Wasted (kWh)", ascending=False).reset_index(drop=True)


def analyze_waste_by_time_period(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Computes energy waste breakdown by time slot period (Morning, Afternoon, Evening, Night).
    Returns DataFrame sorted in operational daily order.
    """
    columns = [
        "Time Period", "Total Observations", "Waste Incidents", "Incident Rate (%)",
        "Wasted Lights (kWh)", "Wasted Fans (kWh)", "Total Wasted (kWh)",
        "Wasted Cost (INR)"
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    df_computed = compute_energy_waste_records(df, tariff_inr_per_kwh)

    grouped = df_computed.groupby("Time_Period", as_index=False).agg(
        Total_Observations=("Time_Period", "count"),
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Wasted_Lights_kWh=("Wasted_Lights_kWh", "sum"),
        Wasted_Fans_kWh=("Wasted_Fans_kWh", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
        Wasted_Cost_INR=("Wasted_Cost_INR", "sum")
    )

    grouped["Incident Rate (%)"] = (
        (grouped["Waste_Incidents"] / grouped["Total_Observations"]) * 100.0
    ).round(1)

    grouped["Wasted_Lights_kWh"] = grouped["Wasted_Lights_kWh"].round(3)
    grouped["Wasted_Fans_kWh"] = grouped["Wasted_Fans_kWh"].round(3)
    grouped["Total_Wasted_kWh"] = grouped["Total_Wasted_kWh"].round(3)
    grouped["Wasted_Cost_INR"] = grouped["Wasted_Cost_INR"].round(2)

    grouped = grouped.rename(columns={
        "Time_Period": "Time Period",
        "Total_Observations": "Total Observations",
        "Waste_Incidents": "Waste Incidents",
        "Wasted_Lights_kWh": "Wasted Lights (kWh)",
        "Wasted_Fans_kWh": "Wasted Fans (kWh)",
        "Total_Wasted_kWh": "Total Wasted (kWh)",
        "Wasted_Cost_INR": "Wasted Cost (INR)"
    })

    # Order according to day sequence
    period_order = {
        "Morning (07:00-12:00)": 1,
        "Afternoon (12:00-17:00)": 2,
        "Evening (17:00-21:00)": 3,
        "Night / Off-Hours (21:00-07:00)": 4,
        "Unknown": 5
    }
    grouped["sort_idx"] = grouped["Time Period"].map(period_order).fillna(99)
    return grouped.sort_values(by="sort_idx").drop(columns=["sort_idx"]).reset_index(drop=True)


def analyze_daily_waste_trends(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Computes daily energy waste timeline and financial losses.
    Returns DataFrame sorted chronologically by Observation Date.
    """
    columns = [
        "Observation Date", "Total Observations", "Waste Incidents",
        "Wasted Lights (kWh)", "Wasted Fans (kWh)", "Total Wasted (kWh)",
        "Wasted Cost (INR)"
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    df_computed = compute_energy_waste_records(df, tariff_inr_per_kwh)

    if "Observation Date" not in df_computed.columns:
        return pd.DataFrame(columns=columns)

    grouped = df_computed.groupby("Observation Date", as_index=False).agg(
        Total_Observations=("Observation Date", "count"),
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Wasted_Lights_kWh=("Wasted_Lights_kWh", "sum"),
        Wasted_Fans_kWh=("Wasted_Fans_kWh", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
        Wasted_Cost_INR=("Wasted_Cost_INR", "sum")
    )

    grouped["Wasted_Lights_kWh"] = grouped["Wasted_Lights_kWh"].round(3)
    grouped["Wasted_Fans_kWh"] = grouped["Wasted_Fans_kWh"].round(3)
    grouped["Total_Wasted_kWh"] = grouped["Total_Wasted_kWh"].round(3)
    grouped["Wasted_Cost_INR"] = grouped["Wasted_Cost_INR"].round(2)

    grouped = grouped.rename(columns={
        "Total_Observations": "Total Observations",
        "Waste_Incidents": "Waste Incidents",
        "Wasted_Lights_kWh": "Wasted Lights (kWh)",
        "Wasted_Fans_kWh": "Wasted Fans (kWh)",
        "Total_Wasted_kWh": "Total Wasted (kWh)",
        "Wasted_Cost_INR": "Wasted Cost (INR)"
    })

    # Sort chronologically by date
    grouped["dt"] = pd.to_datetime(grouped["Observation Date"], errors="coerce")
    return grouped.sort_values(by="dt").drop(columns=["dt"]).reset_index(drop=True)


def calculate_waste_priority_rankings(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Computes a transparent, multi-factor Waste Priority Score (0-100) to rank campus rooms.
    
    Objective:
      Pinpoint high-impact rooms where facility managers should intervene first.
      
    Multi-Factor Normalization (Min-Max scaled relative to campus peers):
      1. Energy Waste Component (40% Weight): Total Wasted (kWh)
      2. Financial Loss Component (25% Weight): Total Wasted Cost (INR)
      3. Incident Frequency Component (20% Weight): Number of Waste Incidents
      4. Waste Duration Component (15% Weight): Cumulative Minutes appliances were wasted

    Composite Score Formula:
      Score = (Norm_kWh * 40) + (Norm_Cost * 25) + (Norm_Freq * 20) + (Norm_Duration * 15)

    Priority Categories:
      - HIGH PRIORITY: Score >= 60 (or top critical rooms with > 0 waste)
      - MEDIUM PRIORITY: 25 <= Score < 60
      - LOW PRIORITY: Score < 25 (or zero waste rooms)
      
    Transparent Reason Generation:
      Generates clear explanatory rationale based on the driving component(s).
    """
    columns = [
        "Rank", "Block Name", "Room Number", "Room Type",
        "Priority Category", "Priority Score", "Primary Reason",
        "Total Observations", "Waste Incidents", "Waste Duration (Minutes)",
        "Total Wasted (kWh)", "Wasted Cost (INR)",
        "Incident Rate (%)"
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    room_df = analyze_waste_by_room(df, tariff_inr_per_kwh)
    if room_df.empty:
        return pd.DataFrame(columns=columns)

    # Filter rooms that have at least some observations
    df_rank = room_df.copy()

    # Extract raw metrics
    raw_kwh = df_rank["Total Wasted (kWh)"].astype(float)
    raw_cost = df_rank["Wasted Cost (INR)"].astype(float)
    raw_incidents = df_rank["Waste Incidents"].astype(float)
    raw_duration = df_rank["Waste Duration (Minutes)"].astype(float)

    def normalize(series: pd.Series) -> pd.Series:
        max_val = series.max()
        min_val = series.min()
        if max_val == min_val:
            return pd.Series(1.0 if max_val > 0 else 0.0, index=series.index)
        return (series - min_val) / (max_val - min_val)

    norm_kwh = normalize(raw_kwh)
    norm_cost = normalize(raw_cost)
    norm_incidents = normalize(raw_incidents)
    norm_duration = normalize(raw_duration)

    # Composite 0-100 score
    scores = (
        (norm_kwh * 40.0) +
        (norm_cost * 25.0) +
        (norm_incidents * 20.0) +
        (norm_duration * 15.0)
    ).round(1)

    df_rank["Priority Score"] = scores

    # Generate transparent explanations for facility managers
    reasons = []
    categories = []

    for idx, row in df_rank.iterrows():
        kwh = row["Total Wasted (kWh)"]
        incidents = row["Waste Incidents"]
        duration = row["Waste Duration (Minutes)"]
        score = row["Priority Score"]

        if kwh == 0 or incidents == 0:
            category = "LOW PRIORITY"
            reason = "No active energy wastage detected during observation intervals."
        elif score >= 55.0:
            category = "HIGH PRIORITY"
            if norm_kwh.loc[idx] >= 0.7:
                reason = f"Severe energy drain ({kwh:.2f} kWh wasted) across {incidents} incidents."
            elif norm_duration.loc[idx] >= 0.7:
                reason = f"Prolonged unattended run time ({duration} mins wasted) requiring urgent sensor check."
            else:
                reason = f"Consistently high waste across power, incidents, and duration ({score} score)."
        elif score >= 25.0:
            category = "MEDIUM PRIORITY"
            if norm_incidents.loc[idx] >= 0.5:
                reason = f"Frequent recurring incidents ({incidents} times) despite moderate wattage."
            else:
                reason = f"Moderate cumulative waste ({kwh:.2f} kWh, ₹{row['Wasted Cost (INR)']:.2f})."
        else:
            category = "LOW PRIORITY"
            reason = f"Minor isolated waste ({kwh:.2f} kWh); minimal financial and grid impact."

        categories.append(category)
        reasons.append(reason)

    df_rank["Priority Category"] = categories
    df_rank["Primary Reason"] = reasons

    # Sort descending by priority score and wasted kWh
    df_rank = df_rank.sort_values(
        by=["Priority Score", "Total Wasted (kWh)", "Waste Incidents"],
        ascending=[False, False, False]
    ).reset_index(drop=True)

    df_rank.insert(0, "Rank", range(1, len(df_rank) + 1))

    return df_rank[[
        "Rank", "Block Name", "Room Number", "Room Type",
        "Priority Category", "Priority Score", "Primary Reason",
        "Total Observations", "Waste Incidents", "Waste Duration (Minutes)",
        "Total Wasted (kWh)", "Wasted Cost (INR)",
        "Incident Rate (%)"
    ]]


def simulate_energy_savings(
    df: Optional[pd.DataFrame],
    reduction_percentage: float = 25.0,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> Dict[str, Any]:
    """
    Simulates potential energy and financial savings under user-selected waste reduction targets (0% - 100%).
    
    Includes responsible, transparent monthly and annual projections based on:
    - Observed daily waste run-rate across the distinct dates in the dataset.
    - Academic calendar assumptions (e.g. 24 operational days per month, 240 active academic days/year).
    - Clear disclaimers that projections are estimates, not guaranteed outcomes.
    """
    reduction_pct = max(0.0, min(100.0, float(reduction_percentage)))
    reduction_ratio = reduction_pct / 100.0

    if df is None or df.empty:
        return {
            "reduction_percentage": reduction_pct,
            "baseline_wasted_kwh": 0.0,
            "baseline_wasted_cost_inr": 0.0,
            "saved_kwh": 0.0,
            "saved_cost_inr": 0.0,
            "remaining_wasted_kwh": 0.0,
            "remaining_wasted_cost_inr": 0.0,
            "projected_daily_saved_kwh": 0.0,
            "projected_daily_saved_inr": 0.0,
            "projected_monthly_saved_kwh": 0.0,
            "projected_monthly_saved_inr": 0.0,
            "projected_annual_saved_kwh": 0.0,
            "projected_annual_saved_inr": 0.0,
            "audit_days_count": 0,
            "tariff_inr_per_kwh": float(tariff_inr_per_kwh),
            "projection_assumptions": {}
        }

    summary = calculate_overall_waste_summary(df, tariff_inr_per_kwh)
    baseline_kwh = summary["total_wasted_kwh"]
    baseline_cost = summary["total_wasted_cost_inr"]

    # Savings calculations
    saved_kwh = round(baseline_kwh * reduction_ratio, 3)
    saved_cost = round(baseline_cost * reduction_ratio, 2)
    remaining_kwh = round(baseline_kwh - saved_kwh, 3)
    remaining_cost = round(baseline_cost - saved_cost, 2)

    # Determine unique observation dates in sample to establish daily run-rate
    if "Observation Date" in df.columns:
        unique_dates = df["Observation Date"].dropna().unique()
        audit_days_count = max(1, len(unique_dates))
    else:
        audit_days_count = 1

    daily_avg_waste_kwh = baseline_kwh / audit_days_count
    daily_saved_kwh = daily_avg_waste_kwh * reduction_ratio
    daily_saved_inr = daily_saved_kwh * float(tariff_inr_per_kwh)

    # Responsible academic calendar assumptions
    # Standard Indian colleges operate ~24 active teaching/lab days/month and ~240 active academic days/year
    academic_days_per_month = 24
    academic_days_per_year = 240

    projected_monthly_kwh = round(daily_saved_kwh * academic_days_per_month, 2)
    projected_monthly_inr = round(daily_saved_inr * academic_days_per_month, 2)

    projected_annual_kwh = round(daily_saved_kwh * academic_days_per_year, 2)
    projected_annual_inr = round(daily_saved_inr * academic_days_per_year, 2)

    assumptions = {
        "audit_sample_period_days": audit_days_count,
        "daily_observed_baseline_waste_kwh": round(daily_avg_waste_kwh, 2),
        "active_days_per_month": academic_days_per_month,
        "active_academic_days_per_year": academic_days_per_year,
        "projection_rationale": (
            f"Projections are extrapolated from an observed {audit_days_count}-day audit sample "
            f"averaging {daily_avg_waste_kwh:.2f} kWh/day of detected waste. Monthly figures assume "
            f"{academic_days_per_month} operational days/month; annual figures assume "
            f"{academic_days_per_year} regular academic calendar days (excluding vacations and semester breaks)."
        )
    }

    return {
        "reduction_percentage": reduction_pct,
        "baseline_wasted_kwh": baseline_kwh,
        "baseline_wasted_cost_inr": baseline_cost,
        "saved_kwh": saved_kwh,
        "saved_cost_inr": saved_cost,
        "remaining_wasted_kwh": remaining_kwh,
        "remaining_wasted_cost_inr": remaining_cost,
        "projected_daily_saved_kwh": round(daily_saved_kwh, 2),
        "projected_daily_saved_inr": round(daily_saved_inr, 2),
        "projected_monthly_saved_kwh": projected_monthly_kwh,
        "projected_monthly_saved_inr": projected_monthly_inr,
        "projected_annual_saved_kwh": projected_annual_kwh,
        "projected_annual_saved_inr": projected_annual_inr,
        "audit_days_count": audit_days_count,
        "tariff_inr_per_kwh": float(tariff_inr_per_kwh),
        "projection_assumptions": assumptions
    }



