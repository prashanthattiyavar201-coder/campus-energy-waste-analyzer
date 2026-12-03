"""
Advanced Analytics Utilities for Campus Energy Waste Analyzer.
Reuses core calculations from analysis.py without duplicating energy/cost formulas.
"""

from typing import Optional
import pandas as pd
import config
import analysis


def get_latest_room_monitoring_status(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> pd.DataFrame:
    """
    Build a room-wise observation monitoring summary using the latest recorded
    observation for each room while preserving full historical counts.

    Note: This is strictly observation-based monitoring from recorded audit logs,
    not live IoT sensor telemetry.
    """
    columns = [
        "Block Name",
        "Room Number",
        "Room Type",
        "Latest Date",
        "Latest Time",
        "Occupancy Status",
        "Lights Status",
        "Fans Status",
        "Waste Category",
        "Connected Load (W)",
        "Est. Latest Waste (kWh)",
        "Est. Latest Cost (INR)",
        "Monitoring Status",
        "Total Observations",
        "Past Waste Incidents",
        "Data Source",
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)

    computed_df = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    computed_df["_row_order"] = range(len(computed_df))
    computed_df["_obs_dt"] = pd.to_datetime(
        computed_df["Observation Date"].astype(str).str.strip()
        + " "
        + computed_df["Observation Time"].astype(str).str.strip(),
        errors="coerce",
    )

    # Aggregate historical counts per room without losing history
    history_stats = computed_df.groupby(["Block Name", "Room Number"], as_index=False).agg(
        Total_Observations=("Room Number", "count"),
        Past_Waste_Incidents=("Is_Waste_Incident", "sum"),
    )

    # Sort chronologically (using original row order as tie-breaker) and take latest per room
    latest_df = (
        computed_df.sort_values(by=["_obs_dt", "_row_order"], ascending=[True, True], na_position="first")
        .groupby(["Block Name", "Room Number"], as_index=False)
        .tail(1)
        .copy()
    )

    latest_df = latest_df.merge(history_stats, on=["Block Name", "Room Number"], how="left")

    # Connected load (Watts) = Lights power + Fans power
    latest_df["Connected Load (W)"] = (
        latest_df["Light_Power_Watts"] + latest_df["Fan_Power_Watts"]
    ).round(0).astype(int)

    # Determine status: Red (Potential Waste), Yellow (Warning), Green (Normal)
    statuses = []
    for _, row in latest_df.iterrows():
        if bool(row["Is_Waste_Incident"]):
            statuses.append("🔴 Potential Waste")
        elif int(row["Past_Waste_Incidents"]) >= 2 or (
            str(row["Occupancy Status"]).strip().lower() == "occupied"
            and str(row["Lights Status"]).strip().upper() == "OFF"
            and str(row["Fans Status"]).strip().upper() == "OFF"
        ):
            statuses.append("🟡 Warning")
        else:
            statuses.append("🟢 Normal")

    latest_df["Monitoring Status"] = statuses

    result = pd.DataFrame({
        "Block Name": latest_df["Block Name"],
        "Room Number": latest_df["Room Number"],
        "Room Type": latest_df["Room Type"],
        "Latest Date": latest_df["Observation Date"],
        "Latest Time": latest_df["Observation Time"],
        "Occupancy Status": latest_df["Occupancy Status"],
        "Lights Status": latest_df["Lights Status"],
        "Fans Status": latest_df["Fans Status"],
        "Waste Category": latest_df["Waste_Category"],
        "Connected Load (W)": latest_df["Connected Load (W)"],
        "Est. Latest Waste (kWh)": latest_df["Total_Wasted_kWh"].round(3),
        "Est. Latest Cost (INR)": latest_df["Wasted_Cost_INR"].round(2),
        "Monitoring Status": latest_df["Monitoring Status"],
        "Total Observations": latest_df["Total_Observations"].astype(int),
        "Past Waste Incidents": latest_df["Past_Waste_Incidents"].astype(int),
        "Data Source": latest_df["Data Source"],
    })

    # Sort with Potential Waste first, then Warning, then Normal, then Room Number
    priority_order = {"🔴 Potential Waste": 0, "🟡 Warning": 1, "🟢 Normal": 2}
    result["_sort"] = result["Monitoring Status"].map(priority_order).fillna(3)
    result = (
        result.sort_values(by=["_sort", "Block Name", "Room Number"])
        .drop(columns=["_sort"])
        .reset_index(drop=True)
    )
    return result


# =============================================================
# STEP 2: SMART ALERT SYSTEM
# =============================================================

ALERT_COLUMNS = [
    "Alert Key",
    "Alert Type",
    "Alert Title",
    "Description",
    "Block Name",
    "Room Number",
    "Alert Date",
    "Severity",
    "Reason",
    "Recommended Action",
    "Status",
    "Data Source",
    "Resolved At",
]


def load_alert_history(filepath: str = config.ALERT_HISTORY_CSV) -> pd.DataFrame:
    """Load persisted alert history from CSV, returning an empty typed DataFrame if absent."""
    import os
    if os.path.exists(filepath):
        try:
            df = pd.read_csv(filepath, dtype=str).fillna("")
            if not df.empty and all(c in df.columns for c in ALERT_COLUMNS):
                return df[ALERT_COLUMNS].copy()
        except Exception:
            pass
    return pd.DataFrame(columns=ALERT_COLUMNS)


def save_alert_history(df: pd.DataFrame, filepath: str = config.ALERT_HISTORY_CSV) -> bool:
    """Persist alert history DataFrame to disk."""
    import os
    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df[ALERT_COLUMNS].to_csv(filepath, index=False)
        return True
    except Exception:
        return False


def generate_smart_alerts(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    thresholds: Optional[dict] = None,
) -> pd.DataFrame:
    """
    Generate alerts from actual observation records using analysis.py functions.
    Alert types:
      1. Repeated Waste Alert
      2. High Energy Waste Alert
      3. High Financial Loss Alert
      4. Time-Based Alert
      5. Unusual Pattern Alert (when >= 4 observation days exist)
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=ALERT_COLUMNS)

    cfg = dict(config.ALERT_DEFAULTS)
    if thresholds:
        cfg.update(thresholds)

    computed_df = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    room_df = analysis.analyze_waste_by_room(df, tariff_inr_per_kwh)
    time_df = analysis.analyze_waste_by_time_period(df, tariff_inr_per_kwh)
    daily_df = analysis.analyze_daily_waste_trends(df, tariff_inr_per_kwh)

    if computed_df.empty:
        return pd.DataFrame(columns=ALERT_COLUMNS)

    # Latest observation date per room & overall
    latest_date_overall = str(computed_df["Observation Date"].dropna().max()) if "Observation Date" in computed_df.columns else ""
    room_latest_dates = (
        computed_df.groupby(["Block Name", "Room Number"])["Observation Date"]
        .max()
        .to_dict()
        if "Observation Date" in computed_df.columns
        else {}
    )

    sim_count = int((computed_df["Data Source"] == "SIMULATED DATA").sum()) if "Data Source" in computed_df.columns else 0
    if sim_count == len(computed_df):
        overall_source = "SIMULATED DATA"
    elif sim_count > 0:
        overall_source = "HYBRID DATA"
    else:
        overall_source = "VERIFIED AUDIT DATA"

    alerts = []

    # 1. Repeated Waste Alert
    rep_min = int(cfg["repeated_incidents_min"])
    for _, row in room_df[room_df["Waste Incidents"] >= rep_min].iterrows():
        block = row["Block Name"]
        room = row["Room Number"]
        incidents = int(row["Waste Incidents"])
        total_obs = int(row["Total Observations"])
        rate = float(row["Incident Rate (%)"])
        sev = "High" if incidents >= rep_min + 2 or rate >= 60.0 else "Medium"
        alerts.append({
            "Alert Key": f"RepeatedWaste|{block}|{room}",
            "Alert Type": "Repeated Waste Alert",
            "Alert Title": f"Repeated Idle Appliance Waste in {room}",
            "Description": f"Room {room} ({row['Room Type']}) had lights/fans left ON while empty in {incidents} of {total_obs} audits.",
            "Block Name": block,
            "Room Number": room,
            "Alert Date": str(room_latest_dates.get((block, room), latest_date_overall)),
            "Severity": sev,
            "Reason": f"Observed {incidents} waste incidents ({rate:.1f}% incident rate), exceeding threshold of {rep_min}.",
            "Recommended Action": "Assign a room-level energy monitor and place exit switch-off reminders by the door.",
            "Status": "Active",
            "Data Source": overall_source,
            "Resolved At": "",
        })

    # 2. High Energy Waste Alert
    kwh_min = float(cfg["high_energy_kwh_min"])
    if not room_df.empty and room_df["Total Wasted (kWh)"].sum() > 0:
        mean_kwh = float(room_df["Total Wasted (kWh)"].mean())
        std_kwh = float(room_df["Total Wasted (kWh)"].std()) if len(room_df) > 1 else 0.0
        dynamic_kwh_cutoff = max(kwh_min, mean_kwh + std_kwh)
        high_kwh_rooms = room_df[room_df["Total Wasted (kWh)"] >= min(kwh_min, dynamic_kwh_cutoff)]
        # Focus on rooms exceeding the configured high-energy threshold
        high_kwh_rooms = room_df[room_df["Total Wasted (kWh)"] >= kwh_min]
        for _, row in high_kwh_rooms.iterrows():
            block = row["Block Name"]
            room = row["Room Number"]
            kwh = float(row["Total Wasted (kWh)"])
            sev = "High" if kwh >= kwh_min * 1.75 else "Medium"
            alerts.append({
                "Alert Key": f"HighEnergy|{block}|{room}",
                "Alert Type": "High Energy Waste Alert",
                "Alert Title": f"High Estimated Energy Waste in {room} ({kwh:.2f} kWh)",
                "Description": f"Estimated {kwh:.2f} kWh wasted across {int(row['Waste Incidents'])} incidents in {room}.",
                "Block Name": block,
                "Room Number": room,
                "Alert Date": str(room_latest_dates.get((block, room), latest_date_overall)),
                "Severity": sev,
                "Reason": f"Estimated wasted energy ({kwh:.2f} kWh) exceeds the {kwh_min:.1f} kWh alert threshold.",
                "Recommended Action": "Inspect connected lighting/fan circuits and evaluate occupancy sensors or master cutoff switches.",
                "Status": "Active",
                "Data Source": overall_source,
                "Resolved At": "",
            })

    # 3. High Financial Loss Alert
    cost_min = float(cfg["high_cost_inr_min"])
    for _, row in room_df[room_df["Wasted Cost (INR)"] >= cost_min].head(5).iterrows():
        block = row["Block Name"]
        room = row["Room Number"]
        cost = float(row["Wasted Cost (INR)"])
        sev = "High" if cost >= cost_min * 1.5 else "Medium"
        alerts.append({
            "Alert Key": f"HighCost|{block}|{room}",
            "Alert Type": "High Financial Loss Alert",
            "Alert Title": f"High Estimated Financial Loss in {room} (₹{cost:,.2f})",
            "Description": f"Estimated electricity loss of ₹{cost:,.2f} at ₹{tariff_inr_per_kwh:.2f}/kWh in {room}.",
            "Block Name": block,
            "Room Number": room,
            "Alert Date": str(room_latest_dates.get((block, room), latest_date_overall)),
            "Severity": sev,
            "Reason": f"Estimated financial loss (₹{cost:,.2f}) exceeds ₹{cost_min:,.2f} threshold.",
            "Recommended Action": "Prioritize this room for immediate shutdown compliance checks to curb recurring utility loss.",
            "Status": "Active",
            "Data Source": overall_source,
            "Resolved At": "",
        })

    # 4. Time-Based Alert
    rate_min = float(cfg["time_period_rate_pct"])
    for _, row in time_df.iterrows():
        period = str(row["Time Period"])
        inc_rate = float(row["Incident Rate (%)"])
        inc_count = int(row["Waste Incidents"])
        if inc_count >= 2 and inc_rate >= rate_min:
            sev = "High" if inc_rate >= 50.0 else ("Medium" if inc_rate >= 35.0 else "Low")
            alerts.append({
                "Alert Key": f"TimeBased|{period}",
                "Alert Type": "Time-Based Alert",
                "Alert Title": f"Frequent Waste During {period}",
                "Description": f"{inc_count} waste incidents ({inc_rate:.1f}% rate, {float(row['Total Wasted (kWh)']):.2f} kWh) occurred during {period}.",
                "Block Name": "Campus-Wide",
                "Room Number": "Multiple Rooms",
                "Alert Date": latest_date_overall,
                "Severity": sev,
                "Reason": f"Waste incident rate ({inc_rate:.1f}%) during {period} exceeds {rate_min:.0f}% threshold.",
                "Recommended Action": f"Schedule targeted floor sweeps and switch-off announcements during {period}.",
                "Status": "Active",
                "Data Source": overall_source,
                "Resolved At": "",
            })

    # 5. Unusual Pattern Alert (requires >= 4 observation days)
    if len(daily_df) >= 4:
        spike_mult = float(cfg["unusual_spike_multiplier"])
        prior_avg = float(daily_df["Total Wasted (kWh)"].iloc[:-1].mean())
        latest_day = daily_df.iloc[-1]
        latest_kwh = float(latest_day["Total Wasted (kWh)"])
        latest_day_str = str(latest_day["Observation Date"])

        if prior_avg > 0 and latest_kwh >= prior_avg * spike_mult and (latest_kwh - prior_avg) >= 0.5:
            ratio = latest_kwh / prior_avg
            sev = "High" if ratio >= 2.0 else "Medium"
            alerts.append({
                "Alert Key": f"UnusualPattern|{latest_day_str}",
                "Alert Type": "Unusual Pattern Alert",
                "Alert Title": f"Unusual Daily Waste Spike on {latest_day_str}",
                "Description": f"Estimated waste on {latest_day_str} reached {latest_kwh:.2f} kWh vs. prior daily average of {prior_avg:.2f} kWh.",
                "Block Name": "Campus-Wide",
                "Room Number": "All Audited",
                "Alert Date": latest_day_str,
                "Severity": sev,
                "Reason": f"Latest day waste ({latest_kwh:.2f} kWh) is {ratio:.1f}x higher than the prior {len(daily_df)-1}-day average.",
                "Recommended Action": f"Audit schedule changes or forgotten evening lock-ups on {latest_day_str}.",
                "Status": "Active",
                "Data Source": overall_source,
                "Resolved At": "",
            })

    if not alerts:
        return pd.DataFrame(columns=ALERT_COLUMNS)

    alerts_df = pd.DataFrame(alerts)[ALERT_COLUMNS].drop_duplicates(subset=["Alert Key"]).reset_index(drop=True)
    return alerts_df


def sync_and_get_alerts(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    history_filepath: str = config.ALERT_HISTORY_CSV,
    thresholds: Optional[dict] = None,
    persist: bool = True,
) -> pd.DataFrame:
    """
    Merge newly generated alerts with local alert history without duplicating active alerts.
    Preserves resolved status across reruns.
    """
    new_alerts = generate_smart_alerts(df, tariff_inr_per_kwh, thresholds)
    history_df = load_alert_history(history_filepath)

    if history_df.empty and new_alerts.empty:
        return pd.DataFrame(columns=ALERT_COLUMNS)

    merged_map = {}
    for _, row in history_df.iterrows():
        merged_map[str(row["Alert Key"])] = row.to_dict()

    for _, row in new_alerts.iterrows():
        key = str(row["Alert Key"])
        if key in merged_map:
            existing = merged_map[key]
            # Preserve Resolved status & timestamp; update metrics/description
            row_dict = row.to_dict()
            row_dict["Status"] = existing.get("Status", "Active")
            row_dict["Resolved At"] = existing.get("Resolved At", "")
            merged_map[key] = row_dict
        else:
            merged_map[key] = row.to_dict()

    combined = pd.DataFrame(list(merged_map.values()))[ALERT_COLUMNS]
    sev_order = {"High": 0, "Medium": 1, "Low": 2}
    stat_order = {"Active": 0, "Resolved": 1}
    combined["_st"] = combined["Status"].map(stat_order).fillna(2)
    combined["_sv"] = combined["Severity"].map(sev_order).fillna(3)
    combined = (
        combined.sort_values(by=["_st", "_sv", "Alert Date"], ascending=[True, True, False])
        .drop(columns=["_st", "_sv"])
        .reset_index(drop=True)
    )

    if persist:
        save_alert_history(combined, history_filepath)
    return combined


def update_alert_status(
    alert_key: str,
    new_status: str,
    history_filepath: str = config.ALERT_HISTORY_CSV,
) -> bool:
    """Mark an alert as Resolved or Active in local alert history."""
    from datetime import datetime
    history_df = load_alert_history(history_filepath)
    if history_df.empty:
        return False

    mask = history_df["Alert Key"] == alert_key
    if not mask.any():
        return False

    history_df["Status"] = history_df["Status"].fillna("Active").astype(str)
    history_df["Resolved At"] = history_df["Resolved At"].fillna("").astype(str)
    history_df.loc[mask, "Status"] = new_status
    if new_status == "Resolved":
        history_df.loc[mask, "Resolved At"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    else:
        history_df.loc[mask, "Resolved At"] = ""

    return save_alert_history(history_df, history_filepath)


# =============================================================
# STEP 3: CAMPUS ENERGY HEATMAP
# =============================================================

HEATMAP_COLUMNS = [
    "Block Name",
    "Room Number",
    "Room Type",
    "Total Observations",
    "Waste Incidents",
    "Incident Rate (%)",
    "Wasted Lights (kWh)",
    "Wasted Fans (kWh)",
    "Total Wasted (kWh)",
    "Wasted Cost (INR)",
    "Waste Tier",
    "Tier Code",
    "Slot Index",
]


def build_campus_heatmap_data(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    min_observations: int = 2,
    low_kwh_cutoff: float = 1.0,
    high_kwh_cutoff: float = 2.5,
) -> pd.DataFrame:
    """
    Build illustrative campus block-and-room heatmap dataset using analysis.analyze_waste_by_room().
    Rooms with fewer than `min_observations` records are explicitly classified as 'Unknown'
    (never 'Low Waste') to avoid misleading conclusions from insufficient data.

    Tier Codes:
      0 -> Unknown (Insufficient data)
      1 -> Low Waste (Green)
      2 -> Medium Waste (Yellow)
      3 -> High Waste (Red)
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=HEATMAP_COLUMNS)

    room_df = analysis.analyze_waste_by_room(df, tariff_inr_per_kwh)
    if room_df.empty:
        return pd.DataFrame(columns=HEATMAP_COLUMNS)

    hm = room_df.copy()
    tiers = []
    codes = []

    for _, row in hm.iterrows():
        obs_count = int(row["Total Observations"])
        wasted_kwh = float(row["Total Wasted (kWh)"])

        if obs_count < int(min_observations):
            tiers.append("Unknown")
            codes.append(0)
        elif wasted_kwh < float(low_kwh_cutoff):
            tiers.append("Low Waste")
            codes.append(1)
        elif wasted_kwh < float(high_kwh_cutoff):
            tiers.append("Medium Waste")
            codes.append(2)
        else:
            tiers.append("High Waste")
            codes.append(3)

    hm["Waste Tier"] = tiers
    hm["Tier Code"] = codes

    # Deterministic illustrative layout order per block
    hm = hm.sort_values(by=["Block Name", "Room Number"]).reset_index(drop=True)
    hm["Slot Index"] = hm.groupby("Block Name").cumcount() + 1

    return hm[HEATMAP_COLUMNS]


def build_room_time_heatmap_matrix(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """
    Pivot estimated wasted kWh by Room Number (rows) and Time Period (columns)
    for temporal hotspot visualization.
    """
    period_cols = [
        "Morning (07:00-12:00)",
        "Afternoon (12:00-17:00)",
        "Evening (17:00-21:00)",
        "Night / Off-Hours (21:00-07:00)",
    ]
    if df is None or df.empty:
        return pd.DataFrame()

    computed = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    if computed.empty:
        return pd.DataFrame()

    pivot = computed.pivot_table(
        index="Room Number",
        columns="Time_Period",
        values="Total_Wasted_kWh",
        aggfunc="sum",
        fill_value=0.0,
    )

    ordered_cols = [c for c in period_cols if c in pivot.columns] + [
        c for c in pivot.columns if c not in period_cols
    ]
    return pivot[ordered_cols].round(3)


# =============================================================
# STEP 4: ENERGY WASTE PREDICTION (STATISTICAL ESTIMATES)
# =============================================================

PREDICTION_RISK_COLUMNS = [
    "Room Number",
    "Block Name",
    "Room Type",
    "Risk Level",
    "Total Observations",
    "Waste Incidents",
    "Waste Frequency (%)",
    "Primary Wasted Appliance",
    "Peak Risk Period",
    "Peak Risk Weekday",
    "Est. Expected Waste / Audit (kWh)",
    "Est. Expected Cost / Audit (INR)",
    "Prediction Factors",
]


def predict_room_waste_risk(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """
    Transparent, historical-frequency-based room waste risk assessment & expected
    next-audit waste estimate.

    Does NOT claim ML training or fabricated accuracy percentages.
    Risk tiers:
      - High Risk: Waste Frequency >= 50% OR (Waste Incidents >= 3 and Frequency >= 30%)
      - Medium Risk: 20% <= Waste Frequency < 50% OR Waste Incidents >= 2
      - Low Risk: Waste Frequency < 20% and Waste Incidents < 2
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=PREDICTION_RISK_COLUMNS)

    computed = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    room_summary = analysis.analyze_waste_by_room(df, tariff_inr_per_kwh)
    if room_summary.empty:
        return pd.DataFrame(columns=PREDICTION_RISK_COLUMNS)

    computed["_dt"] = pd.to_datetime(computed["Observation Date"], errors="coerce")
    computed["_weekday"] = computed["_dt"].dt.day_name().fillna("Unknown")

    rows = []
    for _, r in room_summary.iterrows():
        block = r["Block Name"]
        room = r["Room Number"]
        total_obs = int(r["Total Observations"])
        incidents = int(r["Waste Incidents"])
        freq_pct = float(r["Incident Rate (%)"])
        total_kwh = float(r["Total Wasted (kWh)"])
        total_cost = float(r["Wasted Cost (INR)"])

        room_waste_rows = computed[
            (computed["Block Name"] == block)
            & (computed["Room Number"] == room)
            & (computed["Is_Waste_Incident"])
        ]

        if room_waste_rows.empty:
            primary_app = "None"
            peak_period = "None"
            peak_day = "None"
        else:
            primary_app = str(room_waste_rows["Waste_Category"].mode().iloc[0])
            peak_period = str(room_waste_rows["Time_Period"].mode().iloc[0])
            peak_day = str(room_waste_rows["_weekday"].mode().iloc[0])

        # Risk classification
        if freq_pct >= 50.0 or (incidents >= 3 and freq_pct >= 30.0):
            risk_level = "🔴 High Risk"
        elif freq_pct >= 20.0 or incidents >= 2:
            risk_level = "🟡 Medium Risk"
        else:
            risk_level = "🟢 Low Risk"

        # Expected waste per audit = empirical mean waste across all audits of that room
        exp_kwh = round(total_kwh / total_obs, 3) if total_obs > 0 else 0.0
        exp_cost = round(total_cost / total_obs, 2) if total_obs > 0 else 0.0

        if incidents == 0:
            factors = f"0 waste incidents across {total_obs} recorded audits."
        else:
            factors = (
                f"{incidents}/{total_obs} audits wasted ({freq_pct:.1f}%); "
                f"most frequent on {peak_day} during {peak_period}; "
                f"primarily {primary_app}."
            )

        rows.append({
            "Room Number": room,
            "Block Name": block,
            "Room Type": r["Room Type"],
            "Risk Level": risk_level,
            "Total Observations": total_obs,
            "Waste Incidents": incidents,
            "Waste Frequency (%)": round(freq_pct, 1),
            "Primary Wasted Appliance": primary_app,
            "Peak Risk Period": peak_period,
            "Peak Risk Weekday": peak_day,
            "Est. Expected Waste / Audit (kWh)": exp_kwh,
            "Est. Expected Cost / Audit (INR)": exp_cost,
            "Prediction Factors": factors,
        })

    out = pd.DataFrame(rows)
    risk_order = {"🔴 High Risk": 0, "🟡 Medium Risk": 1, "🟢 Low Risk": 2}
    out["_rk"] = out["Risk Level"].map(risk_order).fillna(3)
    return (
        out.sort_values(by=["_rk", "Waste Frequency (%)", "Est. Expected Waste / Audit (kWh)"], ascending=[True, False, False])
        .drop(columns=["_rk"])
        .reset_index(drop=True)
    )


def analyze_weekday_time_patterns(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """
    Analyze historical waste patterns by Weekday and Time Period.
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=["Weekday", "Time Period", "Waste Incidents", "Total Wasted (kWh)"])

    computed = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    computed["_dt"] = pd.to_datetime(computed["Observation Date"], errors="coerce")
    computed["Weekday"] = computed["_dt"].dt.day_name().fillna("Unknown")

    grouped = computed.groupby(["Weekday", "Time_Period"], as_index=False).agg(
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
    )
    grouped = grouped.rename(columns={
        "Time_Period": "Time Period",
        "Waste_Incidents": "Waste Incidents",
        "Total_Wasted_kWh": "Total Wasted (kWh)",
    })
    grouped["Total Wasted (kWh)"] = grouped["Total Wasted (kWh)"].round(3)

    day_order = {
        "Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
        "Friday": 4, "Saturday": 5, "Sunday": 6, "Unknown": 7
    }
    grouped["_do"] = grouped["Weekday"].map(day_order).fillna(8)
    return grouped.sort_values(by=["_do", "Time Period"]).drop(columns=["_do"]).reset_index(drop=True)


def forecast_daily_waste_trend(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    forecast_days: int = 7,
) -> dict:
    """
    Statistical 7-day waste trend estimate using OLS linear regression (numpy.polyfit)
    on daily observed wasted kWh when >= 5 distinct observation days exist.

    If < 5 days exist, avoids extrapolating a trend line and returns an empirical
    historical-average summary instead.
    """
    import numpy as np

    daily_df = analysis.analyze_daily_waste_trends(df, tariff_inr_per_kwh)
    if daily_df.empty:
        return {
            "sufficient_for_trend": False,
            "audit_days_count": 0,
            "method": "Insufficient Data (0 days)",
            "historical_df": daily_df,
            "forecast_df": pd.DataFrame(columns=["Observation Date", "Estimated Wasted (kWh)", "Estimated Cost (INR)"]),
            "daily_avg_kwh": 0.0,
            "trend_slope_kwh_per_day": 0.0,
        }

    daily_df = daily_df.copy()
    daily_df["_dt"] = pd.to_datetime(daily_df["Observation Date"], errors="coerce")
    daily_df = daily_df.dropna(subset=["_dt"]).sort_values("_dt").reset_index(drop=True)
    n_days = len(daily_df)
    daily_avg = float(daily_df["Total Wasted (kWh)"].mean()) if n_days > 0 else 0.0

    if n_days < 5:
        return {
            "sufficient_for_trend": False,
            "audit_days_count": n_days,
            "method": f"Historical Average Risk Assessment (< 5 distinct days: {n_days} found)",
            "historical_df": daily_df.drop(columns=["_dt"]),
            "forecast_df": pd.DataFrame(columns=["Observation Date", "Estimated Wasted (kWh)", "Estimated Cost (INR)"]),
            "daily_avg_kwh": round(daily_avg, 3),
            "trend_slope_kwh_per_day": 0.0,
        }

    # OLS linear regression over numeric day index
    x = np.arange(n_days, dtype=float)
    y = daily_df["Total Wasted (kWh)"].astype(float).values
    slope, intercept = np.polyfit(x, y, 1)

    last_dt = daily_df["_dt"].iloc[-1]
    future_rows = []
    for i in range(1, int(forecast_days) + 1):
        f_dt = last_dt + pd.Timedelta(days=i)
        pred_kwh = max(0.0, float(slope * (n_days - 1 + i) + intercept))
        future_rows.append({
            "Observation Date": f_dt.strftime("%Y-%m-%d"),
            "Estimated Wasted (kWh)": round(pred_kwh, 3),
            "Estimated Cost (INR)": round(pred_kwh * float(tariff_inr_per_kwh), 2),
        })

    return {
        "sufficient_for_trend": True,
        "audit_days_count": n_days,
        "method": "Statistical Linear Trend (NumPy OLS) on Daily Observed Waste",
        "historical_df": daily_df.drop(columns=["_dt"]),
        "forecast_df": pd.DataFrame(future_rows),
        "daily_avg_kwh": round(daily_avg, 3),
        "trend_slope_kwh_per_day": round(float(slope), 4),
    }


# =============================================================
# STEP 5: CARBON FOOTPRINT CALCULATOR (ESTIMATES)
# =============================================================

def calculate_carbon_footprint_summary(
    df: Optional[pd.DataFrame],
    emission_factor_kg_per_kwh: float = config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH,
    reduction_percentage: float = 35.0,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> dict:
    """
    Estimate CO2 emissions (kg and tonnes) from wasted electricity using:
      CO2 emissions (kg) = Wasted electricity (kWh) * Emission factor (kg CO2/kWh)

    Reuses analysis.calculate_overall_waste_summary() and analysis.simulate_energy_savings().
    """
    factor = max(0.0, float(emission_factor_kg_per_kwh))
    is_default = abs(factor - config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH) < 1e-6
    factor_source = (
        config.EMISSION_FACTOR_SOURCE
        if is_default
        else f"User-provided custom emission factor ({factor:.3f} kg CO2/kWh)."
    )

    if df is None or df.empty:
        return {
            "emission_factor_kg_per_kwh": factor,
            "emission_factor_source": factor_source,
            "total_wasted_kwh": 0.0,
            "total_co2_kg": 0.0,
            "total_co2_tonnes": 0.0,
            "lights_co2_kg": 0.0,
            "fans_co2_kg": 0.0,
            "reduction_percentage": float(reduction_percentage),
            "saved_co2_kg": 0.0,
            "remaining_co2_kg": 0.0,
            "projected_monthly_co2_saved_kg": 0.0,
            "projected_annual_co2_saved_kg": 0.0,
        }

    summary = analysis.calculate_overall_waste_summary(df, tariff_inr_per_kwh)
    sim = analysis.simulate_energy_savings(df, reduction_percentage=reduction_percentage, tariff_inr_per_kwh=tariff_inr_per_kwh)

    total_kwh = float(summary["total_wasted_kwh"])
    lights_kwh = float(summary["wasted_lights_kwh"])
    fans_kwh = float(summary["wasted_fans_kwh"])

    total_co2_kg = round(total_kwh * factor, 3)
    lights_co2_kg = round(lights_kwh * factor, 3)
    fans_co2_kg = round(fans_kwh * factor, 3)
    saved_co2_kg = round(float(sim["saved_kwh"]) * factor, 3)
    remaining_co2_kg = round(float(sim["remaining_wasted_kwh"]) * factor, 3)
    monthly_co2_saved_kg = round(float(sim["projected_monthly_saved_kwh"]) * factor, 2)
    annual_co2_saved_kg = round(float(sim["projected_annual_saved_kwh"]) * factor, 2)

    return {
        "emission_factor_kg_per_kwh": factor,
        "emission_factor_source": factor_source,
        "total_wasted_kwh": total_kwh,
        "total_co2_kg": total_co2_kg,
        "total_co2_tonnes": round(total_co2_kg / 1000.0, 4),
        "lights_co2_kg": lights_co2_kg,
        "fans_co2_kg": fans_co2_kg,
        "reduction_percentage": float(sim["reduction_percentage"]),
        "saved_co2_kg": saved_co2_kg,
        "remaining_co2_kg": remaining_co2_kg,
        "projected_monthly_co2_saved_kg": monthly_co2_saved_kg,
        "projected_annual_co2_saved_kg": annual_co2_saved_kg,
    }


def calculate_carbon_by_room(
    df: Optional[pd.DataFrame],
    emission_factor_kg_per_kwh: float = config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """Calculate estimated CO2 emissions (kg) per room using analyze_waste_by_room()."""
    factor = max(0.0, float(emission_factor_kg_per_kwh))
    room_df = analysis.analyze_waste_by_room(df, tariff_inr_per_kwh)
    if room_df.empty:
        return pd.DataFrame(columns=[
            "Block Name", "Room Number", "Room Type", "Total Wasted (kWh)",
            "Est. Lights CO2 (kg)", "Est. Fans CO2 (kg)", "Est. Total CO2 (kg)"
        ])
    out = room_df[["Block Name", "Room Number", "Room Type", "Total Wasted (kWh)"]].copy()
    out["Est. Lights CO2 (kg)"] = (room_df["Wasted Lights (kWh)"] * factor).round(3)
    out["Est. Fans CO2 (kg)"] = (room_df["Wasted Fans (kWh)"] * factor).round(3)
    out["Est. Total CO2 (kg)"] = (room_df["Total Wasted (kWh)"] * factor).round(3)
    return out.sort_values(by="Est. Total CO2 (kg)", ascending=False).reset_index(drop=True)


def calculate_carbon_by_block(
    df: Optional[pd.DataFrame],
    emission_factor_kg_per_kwh: float = config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """Calculate estimated CO2 emissions (kg) grouped by campus block."""
    by_room = calculate_carbon_by_room(df, emission_factor_kg_per_kwh, tariff_inr_per_kwh)
    if by_room.empty:
        return pd.DataFrame(columns=[
            "Block Name", "Total Wasted (kWh)", "Est. Lights CO2 (kg)", "Est. Fans CO2 (kg)", "Est. Total CO2 (kg)"
        ])
    grouped = by_room.groupby("Block Name", as_index=False).agg({
        "Total Wasted (kWh)": "sum",
        "Est. Lights CO2 (kg)": "sum",
        "Est. Fans CO2 (kg)": "sum",
        "Est. Total CO2 (kg)": "sum",
    })
    for c in ["Total Wasted (kWh)", "Est. Lights CO2 (kg)", "Est. Fans CO2 (kg)", "Est. Total CO2 (kg)"]:
        grouped[c] = grouped[c].round(3)
    return grouped.sort_values(by="Est. Total CO2 (kg)", ascending=False).reset_index(drop=True)


def calculate_carbon_by_room_type(
    df: Optional[pd.DataFrame],
    emission_factor_kg_per_kwh: float = config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
) -> pd.DataFrame:
    """Calculate estimated CO2 emissions (kg) grouped by room type."""
    factor = max(0.0, float(emission_factor_kg_per_kwh))
    type_df = analysis.analyze_waste_by_room_type(df, tariff_inr_per_kwh)
    if type_df.empty:
        return pd.DataFrame(columns=[
            "Room Type", "Total Wasted (kWh)", "Est. Lights CO2 (kg)", "Est. Fans CO2 (kg)", "Est. Total CO2 (kg)"
        ])
    out = type_df[["Room Type", "Total Wasted (kWh)"]].copy()
    out["Est. Lights CO2 (kg)"] = (type_df["Wasted Lights (kWh)"] * factor).round(3)
    out["Est. Fans CO2 (kg)"] = (type_df["Wasted Fans (kWh)"] * factor).round(3)
    out["Est. Total CO2 (kg)"] = (type_df["Total Wasted (kWh)"] * factor).round(3)
    return out.sort_values(by="Est. Total CO2 (kg)", ascending=False).reset_index(drop=True)


# =============================================================
# STEP 7: GREEN CAMPUS LEADERBOARD (FAIR EFFICIENCY SCORING)
# =============================================================

def _compute_period_improvement(sub_df: pd.DataFrame) -> str:
    """
    Compare chronological earlier half vs. recent half of observations.
    Requires >= 4 observations across >= 2 distinct dates; otherwise returns
    'Insufficient History' without inventing improvement percentages.
    """
    if sub_df.empty or len(sub_df) < 4:
        return "Insufficient History (< 4 obs)"
    distinct_dates = sub_df["Observation Date"].dropna().nunique()
    if distinct_dates < 2:
        return "Insufficient History (< 2 days)"

    ordered = sub_df.sort_values(by=["_dt", "_row_order"], ascending=[True, True])
    mid = len(ordered) // 2
    earlier = ordered.iloc[:mid]
    recent = ordered.iloc[mid:]

    earlier_avg = float(earlier["Total_Wasted_kWh"].mean())
    recent_avg = float(recent["Total_Wasted_kWh"].mean())
    delta = earlier_avg - recent_avg

    if earlier_avg == 0.0 and recent_avg == 0.0:
        return "Maintained Zero Waste"
    if delta > 0.01:
        if earlier_avg > 0:
            pct = (delta / earlier_avg) * 100.0
            return f"Improved (-{delta:.3f} kWh/obs, -{pct:.1f}%)"
        return f"Improved (-{delta:.3f} kWh/obs)"
    if delta < -0.01:
        return f"Regressed (+{abs(delta):.3f} kWh/obs)"
    return "Stable"


def _score_leaderboard_group(
    computed_df: pd.DataFrame,
    group_cols: list,
    min_observations: int = 3,
) -> pd.DataFrame:
    """
    Compute fair, transparent Green Efficiency Score (0-100) for rooms or blocks:
      - Clean Audit Component (45%): 45 * (1 - Incident_Rate / 100)
      - Low Energy Intensity Component (35%): 35 * (1 - Norm(Waste_kWh_per_Hour))
      - Observation Coverage Component (20%): 20 * min(1, Total_Obs / target_coverage)

    Entities with Total_Observations < min_observations are marked '⚪ Insufficient Data'
    and ranked below eligible entities so sparse data is never rewarded.
    """
    if computed_df.empty:
        return pd.DataFrame()

    df_work = computed_df.copy()
    df_work["_row_order"] = range(len(df_work))
    df_work["_dt"] = pd.to_datetime(
        df_work["Observation Date"].astype(str).str.strip()
        + " "
        + df_work["Observation Time"].astype(str).str.strip(),
        errors="coerce",
    )
    df_work["_obs_hours"] = pd.to_numeric(df_work["Duration (Minutes)"], errors="coerce").fillna(0).clip(lower=0) / 60.0

    grouped = df_work.groupby(group_cols, as_index=False).agg(
        Total_Observations=("Room Number", "count"),
        Waste_Incidents=("Is_Waste_Incident", "sum"),
        Monitoring_Hours=("_obs_hours", "sum"),
        Total_Wasted_kWh=("Total_Wasted_kWh", "sum"),
        Wasted_Cost_INR=("Wasted_Cost_INR", "sum"),
    )

    grouped["Incident Rate (%)"] = ((grouped["Waste_Incidents"] / grouped["Total_Observations"]) * 100.0).round(1)
    grouped["Clean Audit Rate (%)"] = (100.0 - grouped["Incident Rate (%)"]).round(1)
    grouped["Est. Waste / Obs (kWh)"] = (grouped["Total_Wasted_kWh"] / grouped["Total_Observations"]).round(3)
    grouped["Est. Waste / Hour (kWh/hr)"] = [
        round(w / h, 4) if h > 0 else 0.0
        for w, h in zip(grouped["Total_Wasted_kWh"], grouped["Monitoring_Hours"])
    ]

    # Target coverage = max(min_observations, median observations across eligible/all entities, at least 5)
    eligible_mask = grouped["Total_Observations"] >= int(min_observations)
    median_obs = float(grouped["Total_Observations"].median()) if not grouped.empty else float(min_observations)
    target_cov = max(float(min_observations), median_obs, 5.0)

    # Normalize waste intensity among eligible entities (or all if none eligible)
    intensity_series = grouped.loc[eligible_mask, "Est. Waste / Hour (kWh/hr)"] if eligible_mask.any() else grouped["Est. Waste / Hour (kWh/hr)"]
    max_int = float(intensity_series.max()) if not intensity_series.empty else 0.0

    scores = []
    tiers = []
    improvements = []

    for idx, row in grouped.iterrows():
        obs = int(row["Total_Observations"])
        clean_rate = float(row["Clean Audit Rate (%)"]) / 100.0
        waste_hr = float(row["Est. Waste / Hour (kWh/hr)"])

        # Lookup subset for chronological improvement check
        sub_mask = pd.Series(True, index=df_work.index)
        for gc in group_cols:
            sub_mask &= (df_work[gc] == row[gc])
        improvements.append(_compute_period_improvement(df_work[sub_mask]))

        if obs < int(min_observations):
            scores.append(0.0)
            tiers.append("⚪ Insufficient Data")
        else:
            norm_int = min(1.0, waste_hr / max_int) if max_int > 0 else 0.0
            clean_pts = 45.0 * clean_rate
            intensity_pts = 35.0 * (1.0 - norm_int)
            coverage_pts = 20.0 * min(1.0, obs / target_cov)
            score = round(clean_pts + intensity_pts + coverage_pts, 1)
            scores.append(score)

            if score >= 85.0:
                tiers.append("🥇 Gold Efficient")
            elif score >= 70.0:
                tiers.append("🥈 Silver Efficient")
            elif score >= 50.0:
                tiers.append("🥉 Bronze Efficient")
            else:
                tiers.append("🔧 Needs Improvement")

    grouped["Efficiency Score"] = scores
    grouped["Performance Tier"] = tiers
    grouped["Trend vs. Earlier Period"] = improvements
    grouped["Eligible"] = eligible_mask

    grouped["Total_Wasted_kWh"] = grouped["Total_Wasted_kWh"].round(3)
    grouped["Wasted_Cost_INR"] = grouped["Wasted_Cost_INR"].round(2)
    grouped["Monitoring_Hours"] = grouped["Monitoring_Hours"].round(1)

    grouped = grouped.rename(columns={
        "Total_Observations": "Total Observations",
        "Waste_Incidents": "Waste Incidents",
        "Monitoring_Hours": "Monitoring Hours",
        "Total_Wasted_kWh": "Est. Wasted (kWh)",
        "Wasted_Cost_INR": "Est. Cost (INR)",
    })

    # Sort eligible entities first by Efficiency Score descending, then fewest wasted kWh, then higher observations
    grouped = grouped.sort_values(
        by=["Eligible", "Efficiency Score", "Est. Wasted (kWh)", "Total Observations"],
        ascending=[False, False, True, False],
    ).reset_index(drop=True)

    # Assign Rank (1..N for eligible, 'Unranked' for Insufficient Data)
    ranks = []
    r_num = 1
    for is_el in grouped["Eligible"]:
        if is_el:
            ranks.append(str(r_num))
            r_num += 1
        else:
            ranks.append("Unranked")
    grouped.insert(0, "Rank", ranks)
    return grouped.drop(columns=["Eligible"])


def calculate_green_leaderboard(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    min_observations: int = 3,
) -> dict:
    """
    Build both Room-Wise and Campus Block-Wise Green Campus Leaderboards.
    """
    if df is None or df.empty:
        return {"room_leaderboard": pd.DataFrame(), "block_leaderboard": pd.DataFrame()}

    computed = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    room_lb = _score_leaderboard_group(computed, ["Block Name", "Room Number", "Room Type"], min_observations=min_observations)
    block_lb = _score_leaderboard_group(computed, ["Block Name"], min_observations=min_observations)
    return {"room_leaderboard": room_lb, "block_leaderboard": block_lb}





