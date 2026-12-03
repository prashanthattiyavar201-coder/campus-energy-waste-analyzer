"""
Automatic PDF Report Generator for Campus Energy Waste Analyzer.

Uses Matplotlib's thread-safe Figure + PdfPages backend (no extra dependencies required)
to generate multi-page, faculty-presentation-ready PDF audit reports in memory.
"""

import io
import textwrap
from datetime import datetime
from typing import Optional, List
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages

import config
import analysis
import recommendations
from utils import advanced_analytics


def _data_source_label(df: Optional[pd.DataFrame]) -> str:
    """Return a clear, accurate label distinguishing simulated vs. verified audit data."""
    if df is None or df.empty or "Data Source" not in df.columns:
        return "NO DATA"
    total = len(df)
    sim = int((df["Data Source"] == "SIMULATED DATA").sum())
    if sim == total:
        return "SIMULATED DATA (Synthetic Audit Dataset)"
    if sim > 0:
        return f"HYBRID DATASET ({total - sim} Verified/Uploaded, {sim} Simulated)"
    return "VERIFIED AUDIT DATA (Manual / Uploaded CSV)"


def _new_page(page_num: int, total_pages_placeholder: str, data_source: str, gen_date: str) -> Figure:
    """Create a letter/A4-proportioned page figure with consistent header & footer."""
    fig = Figure(figsize=(8.27, 11.69), dpi=150)  # A4 portrait
    # Header bar
    fig.text(0.06, 0.965, "Campus Energy Waste Analyzer", fontsize=11, fontweight="bold", color="#0f5132")
    fig.text(0.94, 0.965, f"Generated: {gen_date}", fontsize=8.5, color="#555555", ha="right")
    # Thin horizontal rule under header
    ax_line = fig.add_axes([0.06, 0.955, 0.88, 0.002])
    ax_line.axhline(0.5, color="#0f5132", linewidth=1.2)
    ax_line.axis("off")

    # Footer
    fig.text(0.06, 0.025, f"Source: {data_source} | Estimates based on audit logs", fontsize=7.5, color="#666666")
    fig.text(0.94, 0.025, f"Page {page_num} of {total_pages_placeholder}", fontsize=8, color="#444444", ha="right")
    return fig


def _render_table(ax, df: pd.DataFrame, col_widths: Optional[List[float]] = None, font_size: float = 7.5) -> None:
    """Render a clean styled Matplotlib table inside an axes."""
    ax.axis("off")
    if df.empty:
        ax.text(0.5, 0.5, "No records available.", ha="center", va="center", fontsize=9, color="#666666")
        return

    cell_text = []
    for _, row in df.iterrows():
        cell_text.append([str(v) for v in row.tolist()])

    tbl = ax.table(
        cellText=cell_text,
        colLabels=list(df.columns),
        loc="upper center",
        cellLoc="left",
        colWidths=col_widths,
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(font_size)
    tbl.scale(1.0, 1.35)

    for (r_idx, c_idx), cell in tbl.get_celld().items():
        cell.set_edgecolor("#dee2e6")
        if r_idx == 0:
            cell.set_facecolor("#0f5132")
            cell.set_text_props(color="white", fontweight="bold")
        elif r_idx % 2 == 1:
            cell.set_facecolor("#f8fbf9")
        else:
            cell.set_facecolor("#ffffff")


def generate_audit_pdf_report(
    df: Optional[pd.DataFrame],
    report_type: str = "full",
    selected_room: Optional[str] = None,
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR,
    emission_factor_kg_per_kwh: float = config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH,
    reduction_percentage: float = 35.0,
    filter_summary: str = "All Available Records",
) -> bytes:
    """
    Generate a multi-page PDF executive audit report in memory and return PDF bytes.

    Args:
        df: Filtered observation DataFrame.
        report_type: 'full' for Full Campus Report, or 'room' for Room-Wise Report.
        selected_room: Room Number when report_type == 'room'.
        tariff_inr_per_kwh: Electricity rate in INR/kWh.
        emission_factor_kg_per_kwh: Grid CO2 emission factor in kg CO2/kWh.
        reduction_percentage: Target reduction % for savings & carbon projections.
        filter_summary: Human-readable string of active filters.
    """
    gen_date = datetime.now().strftime("%Y-%m-%d %H:%M")

    working_df = df.copy() if df is not None else pd.DataFrame(columns=config.REQUIRED_COLUMNS)
    if report_type == "room" and selected_room and not working_df.empty:
        working_df = working_df[working_df["Room Number"] == selected_room].copy()

    data_source = _data_source_label(working_df)

    # Precompute all metrics using existing reusable modules
    computed_df = analysis.compute_energy_waste_records(working_df, tariff_inr_per_kwh)
    summary = analysis.calculate_overall_waste_summary(working_df, tariff_inr_per_kwh)
    room_df = analysis.analyze_waste_by_room(working_df, tariff_inr_per_kwh)
    time_df = analysis.analyze_waste_by_time_period(working_df, tariff_inr_per_kwh)
    rank_df = analysis.calculate_waste_priority_rankings(working_df, tariff_inr_per_kwh)
    recs_list = recommendations.generate_energy_recommendations(working_df, tariff_inr_per_kwh)
    sim_res = analysis.simulate_energy_savings(working_df, reduction_percentage, tariff_inr_per_kwh)
    co2_res = advanced_analytics.calculate_carbon_footprint_summary(
        working_df, emission_factor_kg_per_kwh, reduction_percentage, tariff_inr_per_kwh
    )

    total_rooms = int(working_df["Room Number"].nunique()) if not working_df.empty else 0
    empty_obs = int(computed_df["Is_Empty"].sum()) if not computed_df.empty else 0

    total_pages = 3 if (not working_df.empty) else 1
    pages: List[Figure] = []

    # ---------------------------------------------------------
    # PAGE 1: Cover, Overview, KPIs & Core Charts
    # ---------------------------------------------------------
    fig1 = _new_page(1, str(total_pages), data_source, gen_date)
    title_str = (
        f"Room-Wise Energy Audit Report: {selected_room}"
        if report_type == "room" and selected_room
        else "Full Campus Energy Waste Audit Report"
    )
    fig1.text(0.06, 0.915, title_str, fontsize=17, fontweight="bold", color="#1a1a1a")
    fig1.text(0.06, 0.892, f"Scope / Filters: {filter_summary}", fontsize=9, color="#444444")
    fig1.text(0.06, 0.874, f"Data Source: {data_source}", fontsize=9, fontweight="bold", color="#856404" if "SIMULATED" in data_source else "#0f5132")

    overview_txt = textwrap.fill(
        "This report summarizes electricity wastage identified from room occupancy and appliance (lights & fans) "
        "audit observations. All energy (kWh), cost (Rs.), savings, and CO2 figures are observational estimates "
        "intended for campus sustainability decision support, not verified utility meter readings.",
        width=98,
    )
    fig1.text(0.06, 0.825, overview_txt, fontsize=8.8, color="#333333", va="top")

    # KPI Summary Box
    kpi_lines = [
        ("Total Monitored Rooms", f"{total_rooms}", "Total Observations", f"{summary['total_observations']}"),
        ("Empty Room Observations", f"{empty_obs}", "Potential Waste Incidents", f"{summary['total_waste_incidents']} ({summary['waste_incident_rate_pct']}%)"),
        ("Est. Wasted Electricity", f"{summary['total_wasted_kwh']:.3f} kWh", "Est. Electricity Cost", f"Rs. {summary['total_wasted_cost_inr']:,.2f}"),
        ("Lights Wasted (Est.)", f"{summary['wasted_lights_kwh']:.3f} kWh", "Fans Wasted (Est.)", f"{summary['wasted_fans_kwh']:.3f} kWh"),
    ]
    ax_kpi = fig1.add_axes([0.06, 0.635, 0.88, 0.145])
    ax_kpi.axis("off")
    kpi_df = pd.DataFrame(kpi_lines, columns=["Metric", "Value", "Metric ", "Value "])
    _render_table(ax_kpi, kpi_df, col_widths=[0.27, 0.23, 0.27, 0.23], font_size=8.5)

    if working_df.empty:
        fig1.text(
            0.5, 0.45,
            "No observation records available under the selected filters.\n"
            "Load Demo Mode or add audit records to generate full analytics and charts.",
            ha="center", va="center", fontsize=11, color="#666666"
        )
        pages.append(fig1)
    else:
        # Chart 1 (Left): Top 5 Rooms Producing Most Waste
        ax_c1 = fig1.add_axes([0.09, 0.36, 0.38, 0.22])
        top5 = room_df.head(5)
        if not top5.empty and top5["Total Wasted (kWh)"].sum() > 0:
            ax_c1.barh(top5["Room Number"][::-1], top5["Total Wasted (kWh)"][::-1], color="#d9534f")
            ax_c1.set_title("Top 5 Waste-Producing Rooms (kWh)", fontsize=9.5, fontweight="bold")
            ax_c1.set_xlabel("Est. Wasted Energy (kWh)", fontsize=8)
            ax_c1.tick_params(labelsize=7.5)
        else:
            ax_c1.text(0.5, 0.5, "No room waste detected", ha="center", va="center", fontsize=8.5)
            ax_c1.set_title("Top 5 Waste-Producing Rooms (kWh)", fontsize=9.5, fontweight="bold")

        # Chart 2 (Right): Lights vs Fans Wastage
        ax_c2 = fig1.add_axes([0.56, 0.36, 0.38, 0.22])
        lights_kwh = summary["wasted_lights_kwh"]
        fans_kwh = summary["wasted_fans_kwh"]
        if (lights_kwh + fans_kwh) > 0:
            ax_c2.bar(["Lights", "Fans"], [lights_kwh, fans_kwh], color=["#f39c12", "#2980b9"], width=0.45)
            ax_c2.set_title("Lights vs. Fans Wastage (kWh)", fontsize=9.5, fontweight="bold")
            ax_c2.set_ylabel("Est. Wasted Energy (kWh)", fontsize=8)
            ax_c2.tick_params(labelsize=8)
        else:
            ax_c2.text(0.5, 0.5, "Zero appliance waste detected", ha="center", va="center", fontsize=8.5)
            ax_c2.set_title("Lights vs. Fans Wastage (kWh)", fontsize=9.5, fontweight="bold")

        # Chart 3 (Bottom): Waste by Time Period
        ax_c3 = fig1.add_axes([0.09, 0.08, 0.85, 0.20])
        if not time_df.empty and time_df["Total Wasted (kWh)"].sum() > 0:
            ax_c3.bar(time_df["Time Period"], time_df["Total Wasted (kWh)"], color="#198754", width=0.45)
            ax_c3.set_title("Estimated Energy Waste by Time Period (kWh)", fontsize=9.5, fontweight="bold")
            ax_c3.set_ylabel("Est. Wasted (kWh)", fontsize=8)
            ax_c3.tick_params(axis="x", labelsize=7.5)
            ax_c3.tick_params(axis="y", labelsize=8)
        else:
            ax_c3.text(0.5, 0.5, "No time-period waste data available", ha="center", va="center", fontsize=8.5)
            ax_c3.set_title("Estimated Energy Waste by Time Period (kWh)", fontsize=9.5, fontweight="bold")

        pages.append(fig1)

        # ---------------------------------------------------------
        # PAGE 2: Room-Wise Analysis & Priority Rankings
        # ---------------------------------------------------------
        fig2 = _new_page(2, str(total_pages), data_source, gen_date)
        fig2.text(0.06, 0.915, "Room-Wise Waste Analysis & Priority Rankings", fontsize=14, fontweight="bold", color="#1a1a1a")

        fig2.text(0.06, 0.885, "1. Room-Wise Energy Waste Breakdown (Top 12 Rooms)", fontsize=10.5, fontweight="bold", color="#0f5132")
        ax_rm = fig2.add_axes([0.06, 0.51, 0.88, 0.36])
        rm_tbl_df = room_df[[
            "Room Number", "Block Name", "Room Type", "Waste Incidents",
            "Wasted Lights (kWh)", "Wasted Fans (kWh)", "Total Wasted (kWh)", "Wasted Cost (INR)"
        ]].head(12).copy()
        rm_tbl_df["Wasted Cost (INR)"] = rm_tbl_df["Wasted Cost (INR)"].map(lambda x: f"Rs. {x:,.2f}")
        rm_tbl_df = rm_tbl_df.rename(columns={"Wasted Cost (INR)": "Est. Cost"})
        _render_table(ax_rm, rm_tbl_df, col_widths=[0.09, 0.21, 0.16, 0.10, 0.11, 0.11, 0.11, 0.11], font_size=6.8)

        fig2.text(0.06, 0.475, "2. Waste Priority Rankings (Multi-Factor Score: 0-100)", fontsize=10.5, fontweight="bold", color="#0f5132")
        ax_rk = fig2.add_axes([0.06, 0.08, 0.88, 0.38])
        rk_tbl_df = rank_df[[
            "Rank", "Room Number", "Room Type", "Priority Category", "Priority Score",
            "Waste Incidents", "Total Wasted (kWh)", "Wasted Cost (INR)"
        ]].head(12).copy()
        rk_tbl_df["Wasted Cost (INR)"] = rk_tbl_df["Wasted Cost (INR)"].map(lambda x: f"Rs. {x:,.2f}")
        rk_tbl_df = rk_tbl_df.rename(columns={"Wasted Cost (INR)": "Est. Cost"})
        _render_table(ax_rk, rk_tbl_df, col_widths=[0.06, 0.11, 0.17, 0.16, 0.11, 0.12, 0.14, 0.13], font_size=7.0)

        pages.append(fig2)

        # ---------------------------------------------------------
        # PAGE 3: Recommendations, Savings, Carbon & Methodology
        # ---------------------------------------------------------
        fig3 = _new_page(3, str(total_pages), data_source, gen_date)
        fig3.text(0.06, 0.915, "Recommendations, Savings, Carbon & Methodology", fontsize=14, fontweight="bold", color="#1a1a1a")

        # Recommendations summary
        fig3.text(0.06, 0.885, "1. Top Data-Driven Recommendations", fontsize=10.5, fontweight="bold", color="#0f5132")
        y_pos = 0.862
        for rec in recs_list[:4]:
            line = f"[{rec['priority']}] {rec['title']} (Target: {rec['target']})"
            wrapped = textwrap.fill(line, width=96)
            fig3.text(0.06, y_pos, wrapped, fontsize=8.0, fontweight="bold", color="#222222", va="top")
            y_pos -= 0.022 * (wrapped.count("\n") + 1)
            reason_wrapped = textwrap.fill(f"Rationale: {rec['reason']}", width=102)
            fig3.text(0.08, y_pos, reason_wrapped, fontsize=7.5, color="#444444", va="top")
            y_pos -= 0.020 * (reason_wrapped.count("\n") + 1) + 0.008

        # Savings & Carbon Estimates Table
        fig3.text(0.06, 0.56, f"2. Potential Savings ({reduction_percentage:.0f}% Target) & Carbon Footprint Estimates", fontsize=10.5, fontweight="bold", color="#0f5132")
        ax_sc = fig3.add_axes([0.06, 0.39, 0.88, 0.155])
        sc_rows = [
            ("Est. Sample Energy Saved", f"{sim_res['saved_kwh']:.2f} kWh", "Est. Total Waste CO2", f"{co2_res['total_co2_kg']:.2f} kg CO2"),
            ("Est. Sample Cost Saved", f"Rs. {sim_res['saved_cost_inr']:,.2f}", "Est. CO2 Saved (Sample)", f"{co2_res['saved_co2_kg']:.2f} kg CO2"),
            ("Projected Monthly Savings", f"Rs. {sim_res['projected_monthly_saved_inr']:,.2f} (24 days)", "Projected Annual CO2 Saved", f"{co2_res['projected_annual_co2_saved_kg']:.1f} kg CO2/yr"),
            ("Projected Annual Savings", f"Rs. {sim_res['projected_annual_saved_inr']:,.2f} (240 days)", "Emission Factor Used", f"{co2_res['emission_factor_kg_per_kwh']:.2f} kg CO2/kWh"),
        ]
        sc_df = pd.DataFrame(sc_rows, columns=["Savings Metric", "Estimate", "Carbon Metric", "Estimate "])
        _render_table(ax_sc, sc_df, col_widths=[0.24, 0.26, 0.24, 0.26], font_size=7.5)

        # Methodology, Formulas, Assumptions & Limitations
        fig3.text(0.06, 0.355, "3. Data Collection Methodology, Formulas, Assumptions & Limitations", fontsize=10.5, fontweight="bold", color="#0f5132")
        meth_text = (
            "• Data Collection: Structured room-level observations (manual audits, validated CSV uploads, or labeled synthetic schedules).\n"
            "• Energy Formula: Power (W) = Count x Wattage;  Wasted Energy (kWh) = Power (W) x Duration (min) / 60 / 1000 (flagged only when Empty & ON).\n"
            f"• Cost & Carbon Formulas: Cost = Wasted kWh x Rs. {tariff_inr_per_kwh:.2f}/kWh;  CO2 (kg) = Wasted kWh x {emission_factor_kg_per_kwh:.2f} kg CO2/kWh.\n"
            "• Priority Score: 0-100 normalized score = (40% kWh) + (25% Cost) + (20% Incidents) + (15% Duration).\n"
            "• Projections: Monthly = Daily Avg x 24 active days; Annual = Daily Avg x 240 academic days (excludes holidays/breaks).\n"
            "• Limitations: Figures are observational estimates, NOT continuous smart-meter telemetry or guaranteed savings; excludes HVAC."
        )
        fig3.text(0.06, 0.335, meth_text, fontsize=7.6, color="#333333", va="top", linespacing=1.45)

        pages.append(fig3)

    # Render all pages into in-memory PDF bytes
    pdf_buffer = io.BytesIO()
    with PdfPages(pdf_buffer) as pdf:
        for fig in pages:
            pdf.savefig(fig)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()
