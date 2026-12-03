"""
Data-Driven Recommendation Engine for Campus Energy Waste Analyzer.

Generates dynamic, evidence-based recommendations for campus management, facility teams,
and department heads based on analyzed energy waste patterns:
- Room-level priority interventions (highest waste, prolonged drain, recurring habits)
- Appliance-specific corrective actions (lights-only, fans-only, combined shutdowns)
- Temporal operational policies (lunch break routines, evening sweep protocols)
- Positive reinforcement & benchmarking for model low-waste spaces
"""

from typing import List, Dict, Any, Optional
import pandas as pd
import config
import analysis


def generate_energy_recommendations(
    df: Optional[pd.DataFrame],
    tariff_inr_per_kwh: float = config.DEFAULT_ELECTRICITY_TARIFF_INR
) -> List[Dict[str, Any]]:
    """
    Dynamically generates categorized, prioritized energy-saving recommendations
    using analyzed observation data.
    
    Each recommendation item contains:
    - id: Unique recommendation code
    - title: Clear imperative heading
    - category: Category classification
    - target: Target entity (Specific Room(s), Campus Block, Time Period, or Campus-wide)
    - priority: Impact Priority (CRITICAL, HIGH, MEDIUM, LOW / COMMENDATION)
    - reason: Data-backed evidence showing why this recommendation triggered
    - proposed_action: Concrete actionable steps for facility staff or faculty
    - potential_benefit: Expected operational, financial, and environmental gain (non-guaranteed estimate)
    - estimated_waste_kwh: Associated estimated energy wasted (if applicable)
    - estimated_loss_inr: Associated estimated financial loss in INR (if applicable)
    """
    if df is None or df.empty:
        return []

    # Run analysis engine
    computed_df = analysis.compute_energy_waste_records(df, tariff_inr_per_kwh)
    summary = analysis.calculate_overall_waste_summary(df, tariff_inr_per_kwh)
    rankings_df = analysis.calculate_waste_priority_rankings(df, tariff_inr_per_kwh)
    time_df = analysis.analyze_waste_by_time_period(df, tariff_inr_per_kwh)
    types_df = analysis.analyze_waste_by_room_type(df, tariff_inr_per_kwh)

    total_incidents = summary["total_waste_incidents"]
    recommendations: List[Dict[str, Any]] = []
    rec_counter = 1

    # Case: Zero waste detected across entire dataset
    if total_incidents == 0:
        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Maintain Exemplary Energy Stewardship Protocol",
            "category": "Operational Excellence",
            "target": "Campus-Wide",
            "priority": "LOW / COMMENDATION",
            "reason": "Audits recorded zero active energy waste incidents across all audited rooms.",
            "proposed_action": "Document current room closing routines and reward facility teams for perfect compliance.",
            "potential_benefit": "Sustained operational savings and positive campus sustainability recognition.",
            "estimated_waste_kwh": 0.0,
            "estimated_loss_inr": 0.0
        })
        return recommendations

    # -------------------------------------------------------------
    # 1. Critical Top-Waste Room Interventions
    # -------------------------------------------------------------
    high_priority_rooms = rankings_df[rankings_df["Priority Category"] == "HIGH PRIORITY"]
    if not high_priority_rooms.empty:
        top_culprit = high_priority_rooms.iloc[0]
        top_kwh = top_culprit["Total Wasted (kWh)"]
        top_cost = top_culprit["Wasted Cost (INR)"]
        room_name = f"{top_culprit['Room Number']} ({top_culprit['Block Name']})"

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": f"Targeted Energy Audit & Hardware Interventions for {top_culprit['Room Number']}",
            "category": "Infrastructure & Hardware",
            "target": f"Room {room_name}",
            "priority": "CRITICAL",
            "reason": (
                f"Room {top_culprit['Room Number']} ({top_culprit['Room Type']}) ranks #1 in campus energy waste, "
                f"accounting for an estimated {top_kwh:.2f} kWh wasted (₹{top_cost:,.2f}) across "
                f"{top_culprit['Waste Incidents']} observed incidents."
            ),
            "proposed_action": (
                "1. Conduct immediate electrical panel inspection.\n"
                "2. Install passive infrared (PIR) occupancy motion sensors or a master cutoff switch at the door.\n"
                "3. Mandate laboratory/class in-charge sign-off upon departure."
            ),
            "potential_benefit": (
                f"Addressing this single room can eliminate up to an estimated {top_kwh:.2f} kWh of periodic "
                f"waste and mitigate ~₹{top_cost:,.2f} in unnecessary utility expenses."
            ),
            "estimated_waste_kwh": float(top_kwh),
            "estimated_loss_inr": float(top_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 2. Rooms with Frequent Recurring Incidents (Behavioral)
    # -------------------------------------------------------------
    recurring_rooms = rankings_df[rankings_df["Waste Incidents"] >= 3]
    if not recurring_rooms.empty:
        room_list = ", ".join(recurring_rooms["Room Number"].head(4).tolist())
        total_rec_incidents = recurring_rooms["Waste Incidents"].sum()
        total_rec_kwh = recurring_rooms["Total Wasted (kWh)"].sum()
        total_rec_cost = recurring_rooms["Wasted Cost (INR)"].sum()

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Establish Room-Level Energy Captains & Responsibility System",
            "category": "Behavioral & Governance",
            "target": f"Rooms: {room_list} (and {len(recurring_rooms)} recurrent spaces)",
            "priority": "HIGH",
            "reason": (
                f"Repeated unmonitored operation detected ({total_rec_incidents} cumulative incidents) across "
                f"spaces such as {room_list}, indicating habitual oversight rather than occasional accidents."
            ),
            "proposed_action": (
                "1. Appoint a student 'Green Monitor' or class representative for each section.\n"
                "2. Introduce a 2-minute 'Last One Out Hits The Switches' peer check protocol.\n"
                "3. Place high-visibility prompt stickers beside room exit doors."
            ),
            "potential_benefit": (
                f"Mitigates chronic behavioral energy leaks across recurrent spaces (estimated at {total_rec_kwh:.2f} kWh, "
                f"₹{total_rec_cost:,.2f}) through zero-cost student and faculty empowerment."
            ),
            "estimated_waste_kwh": float(total_rec_kwh),
            "estimated_loss_inr": float(total_rec_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 3. Dual Appliance Waste: Both Lights & Fans Left ON
    # -------------------------------------------------------------
    both_df = computed_df[computed_df["Waste_Category"] == "Both Lights & Fans"]
    if not both_df.empty:
        both_count = len(both_df)
        both_kwh = both_df["Total_Wasted_kWh"].sum()
        both_cost = both_df["Wasted_Cost_INR"].sum()
        affected_rooms = ", ".join(both_df["Room Number"].unique()[:4])

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Implement Dual-Appliance Master Cutoff & Exit Checklist",
            "category": "Policy & Operational Routine",
            "target": f"Affected Rooms: {affected_rooms}",
            "priority": "HIGH",
            "reason": (
                f"Detected {both_count} instances where BOTH lighting and ceiling fans were left running simultaneously "
                f"in empty rooms, resulting in an estimated {both_kwh:.2f} kWh (₹{both_cost:,.2f}) of compounded waste."
            ),
            "proposed_action": (
                "1. Implement a standardized end-of-class physical shutdown checklist for instructors and lab assistants.\n"
                "2. Wire a centralized sub-main MCB (Master Circuit Breaker) switch at the doorway.\n"
                "3. Integrate energy shutoff verification into daily housekeeping shift handover logs."
            ),
            "potential_benefit": (
                f"Eliminates heavy dual-load compounded drain ({both_kwh:.2f} kWh estimated) and reduces wear on "
                "fan motors and lighting ballasts."
            ),
            "estimated_waste_kwh": float(both_kwh),
            "estimated_loss_inr": float(both_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 4. Fans-Only Waste (Often Forgotten Due to Quiet Operation)
    # -------------------------------------------------------------
    fans_only_df = computed_df[computed_df["Waste_Category"] == "Fans Only"]
    if not fans_only_df.empty and len(fans_only_df) >= 2:
        fans_count = len(fans_only_df)
        fans_kwh = fans_only_df["Wasted_Fans_kWh"].sum()
        fans_cost = fans_only_df["Wasted_Cost_INR"].sum()
        sample_rooms = ", ".join(fans_only_df["Room Number"].unique()[:3])

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Institutional Ceiling Fan Shutdown Responsibility Protocol",
            "category": "Policy & Operational Routine",
            "target": f"Rooms: {sample_rooms} (Total {fans_count} fan incidents)",
            "priority": "MEDIUM",
            "reason": (
                f"Identified {fans_count} occurrences where ceiling fans remained spinning in empty rooms after lights "
                f"were switched off, generating an estimated {fans_kwh:.2f} kWh (₹{fans_cost:,.2f}) in silent losses."
            ),
            "proposed_action": (
                "1. Educate campus occupants that fans cool people, not empty rooms.\n"
                "2. Install mechanical rundown timer switches (e.g. 60-minute spring-wound or electronic timers).\n"
                "3. Mandate cleaning staff turn off fan regulators during their sweep."
            ),
            "potential_benefit": (
                f"Curbs silent parasitic fan consumption (estimated {fans_kwh:.2f} kWh, ₹{fans_cost:,.2f}) "
                "and extends electric fan lifespan."
            ),
            "estimated_waste_kwh": float(fans_kwh),
            "estimated_loss_inr": float(fans_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 5. Lights-Only Waste
    # -------------------------------------------------------------
    lights_only_df = computed_df[computed_df["Waste_Category"] == "Lights Only"]
    if not lights_only_df.empty and len(lights_only_df) >= 2:
        lights_count = len(lights_only_df)
        lights_kwh = lights_only_df["Wasted_Lights_kWh"].sum()
        lights_cost = lights_only_df["Wasted_Cost_INR"].sum()

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Immediate Post-Class Lighting Shutdown & Daylight Harvesting",
            "category": "Behavioral & Governance",
            "target": "Classrooms and Labs with Active Daylight Access",
            "priority": "MEDIUM",
            "reason": (
                f"Lighting fixtures remained illuminated in empty spaces across {lights_count} audit observations "
                f"({lights_kwh:.2f} kWh estimated wasted, ₹{lights_cost:,.2f})."
            ),
            "proposed_action": (
                "1. Maximize window daylight utilization during daytime hours; keep perimeter light banks off.\n"
                "2. Standardize room departure rule: 'Last occupant switches off lights'.\n"
                "3. Transition older fluorescent fixtures to energy-efficient LED luminaires with daylight dimming."
            ),
            "potential_benefit": (
                f"Reduces avoidable lighting energy expenditure (estimated {lights_kwh:.2f} kWh) and creates "
                "a more energy-conscious classroom culture."
            ),
            "estimated_waste_kwh": float(lights_kwh),
            "estimated_loss_inr": float(lights_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 6. Temporal Waste Pattern: Lunch Break Concentration
    # -------------------------------------------------------------
    # Detect if midday / lunch slots (12:00 - 14:30) have significant waste
    computed_df["_obs_time"] = computed_df["Observation Time"].astype(str)
    lunch_waste = computed_df[
        computed_df["Is_Waste_Incident"] &
        computed_df["_obs_time"].str.slice(0, 2).isin(["12", "13", "14"])
    ]
    if not lunch_waste.empty and len(lunch_waste) >= 3:
        lunch_incidents = len(lunch_waste)
        lunch_kwh = lunch_waste["Total_Wasted_kWh"].sum()
        lunch_cost = lunch_waste["Wasted_Cost_INR"].sum()

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Campus Lunch-Break Energy Conservation Sweep",
            "category": "Scheduling & Scheduling Routine",
            "target": "Campus-Wide (12:30 PM - 02:00 PM Break Window)",
            "priority": "HIGH",
            "reason": (
                f"Significant waste spike detected during lunch hours: {lunch_incidents} incidents generating "
                f"an estimated {lunch_kwh:.2f} kWh (₹{lunch_cost:,.2f}) as students and staff leave for meals."
            ),
            "proposed_action": (
                "1. Broadcast automated campus PA chime at 12:45 PM reminding staff to kill room switches.\n"
                "2. Assign security/housekeeping personnel to execute a quick floor sweep at 01:00 PM.\n"
                "3. Encourage faculty to lock lecture halls when stepping out for lunch."
            ),
            "potential_benefit": (
                f"Recovers an estimated {lunch_kwh:.2f} kWh during unoccupied break intervals across all academic wings."
            ),
            "estimated_waste_kwh": float(lunch_kwh),
            "estimated_loss_inr": float(lunch_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 7. Temporal Waste Pattern: Evening & After-Hours Drain
    # -------------------------------------------------------------
    evening_waste = computed_df[
        computed_df["Is_Waste_Incident"] &
        computed_df["Time_Period"].isin(["Evening (17:00-21:00)", "Night / Off-Hours (21:00-07:00)"])
    ]
    if not evening_waste.empty and len(evening_waste) >= 2:
        eve_incidents = len(evening_waste)
        eve_kwh = evening_waste["Total_Wasted_kWh"].sum()
        eve_cost = evening_waste["Wasted_Cost_INR"].sum()

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Mandatory Post-17:30 Campus Lock-Up & Master Power Cutoff",
            "category": "Scheduling & Scheduling Routine",
            "target": "Evening Academic Blocks & Workshop Areas",
            "priority": "HIGH",
            "reason": (
                f"Identified {eve_incidents} late-evening and after-hours incidents with appliances left running unattended "
                f"({eve_kwh:.2f} kWh wasted, ₹{eve_cost:,.2f})."
            ),
            "proposed_action": (
                "1. Security guards verify room switchboards during evening perimeter locking.\n"
                "2. Institute scheduled main breaker cutoffs for non-residential blocks after 06:30 PM.\n"
                "3. Require special after-hours access permits for rooms needing late night electricity."
            ),
            "potential_benefit": (
                f"Prevents overnight unattended electrical draw ({eve_kwh:.2f} kWh estimated) and reduces fire/short-circuit hazards."
            ),
            "estimated_waste_kwh": float(eve_kwh),
            "estimated_loss_inr": float(eve_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 8. Room-Type Specific Recommendation (Workshops & Heavy Labs)
    # -------------------------------------------------------------
    heavy_types = types_df[types_df["Room Type"].isin(["Mechanical Lab", "Computer Lab", "Electronics Lab"])]
    if not heavy_types.empty and heavy_types["Total Wasted (kWh)"].sum() > 0:
        heavy_kwh = heavy_types["Total Wasted (kWh)"].sum()
        heavy_cost = heavy_types["Wasted Cost (INR)"].sum()
        top_type = heavy_types.iloc[0]["Room Type"]

        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": f"Specialized Shutdown SOP for High-Connected-Load Labs ({top_type})",
            "category": "Infrastructure & Hardware",
            "target": f"Specialized Laboratories ({top_type})",
            "priority": "MEDIUM",
            "reason": (
                f"Laboratories exhibit higher connected wattages and represent an estimated {heavy_kwh:.2f} kWh "
                f"(₹{heavy_cost:,.2f}) in collective energy waste."
            ),
            "proposed_action": (
                "1. Create a laminated Step-by-Step Power-Down Procedure placed prominently beside lab doors.\n"
                "2. Require lab technicians to complete an electronic logoff and switch check before locking.\n"
                "3. Separate task lighting from general area illumination to prevent over-lighting."
            ),
            "potential_benefit": (
                f"Targets high-wattage equipment zones to yield substantial estimated savings ({heavy_kwh:.2f} kWh)."
            ),
            "estimated_waste_kwh": float(heavy_kwh),
            "estimated_loss_inr": float(heavy_cost)
        })
        rec_counter += 1

    # -------------------------------------------------------------
    # 9. Low-Waste Rooms: Commendation & Benchmarking
    # -------------------------------------------------------------
    clean_rooms = rankings_df[
        (rankings_df["Total Wasted (kWh)"] == 0) &
        (rankings_df["Total Observations"] >= 2)
    ]
    if not clean_rooms.empty:
        model_room_list = ", ".join(clean_rooms["Room Number"].head(3).tolist())
        recommendations.append({
            "id": f"REC-{rec_counter:03d}",
            "title": "Benchmark Model Energy Stewardship Practices",
            "category": "Benchmarking & Commendation",
            "target": f"Model Rooms: {model_room_list}",
            "priority": "LOW / COMMENDATION",
            "reason": (
                f"Rooms {model_room_list} recorded 0.0 kWh of energy waste across multiple audit intervals, "
                "demonstrating disciplined room shutdown practices."
            ),
            "proposed_action": (
                "1. Interview faculty and staff managing these spaces to document best practices.\n"
                "2. Feature these departments in campus sustainability newsletters.\n"
                "3. Replicate their closing routines across high-waste blocks."
            ),
            "potential_benefit": (
                "Cultivates positive reinforcement, healthy inter-departmental competition, and establishes "
                "proven local campus benchmarks."
            ),
            "estimated_waste_kwh": 0.0,
            "estimated_loss_inr": 0.0
        })
        rec_counter += 1

    # Sort recommendations by impact priority
    priority_weights = {
        "CRITICAL": 1,
        "HIGH": 2,
        "MEDIUM": 3,
        "LOW / COMMENDATION": 4
    }
    recommendations.sort(key=lambda r: priority_weights.get(r["priority"], 99))

    return recommendations
