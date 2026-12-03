"""
Unit tests for Step 3 Energy Waste Analysis Engine.
Tests:
- Power calculations (Lights and Fans)
- Energy waste kWh calculations (appliance-specific and combined)
- Financial cost calculations at configurable tariffs
- Detection of waste conditions (Empty + Lights ON, Empty + Fans ON, Both, Neither, Occupied)
- Avoidance of double counting
- Room, Room Type, and Time Period aggregations
- Edge cases: Empty dataframe, zero waste incidents, invalid/missing data types
"""
import sys
import unittest
import pandas as pd
import numpy as np

# Add project root to sys.path
sys.path.append(".")
import config
import analysis


class TestEnergyWasteAnalysisEngine(unittest.TestCase):

    def setUp(self):
        # Sample controlled observation records
        self.sample_data = pd.DataFrame([
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-20",
                "Observation Time": "13:30",
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,  # 240 W
                "Wattage per Fan": 75,    # 300 W
                "Duration (Minutes)": 60, # 1 hr -> Lights: 0.24 kWh, Fans: 0.30 kWh, Total: 0.54 kWh
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-102",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-20",
                "Observation Time": "10:00",
                "Occupancy Status": "Occupied",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60, # Occupied -> Wasted: 0 kWh
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Science & Tech Block",
                "Room Number": "ST-101",
                "Room Type": "Computer Lab",
                "Observation Date": "2026-11-20",
                "Observation Time": "18:00",
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "ON",
                "Number of Lights": 8,
                "Number of Fans": 6,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,    # Fans: 450 W
                "Duration (Minutes)": 120, # 2 hrs -> Fans: 0.90 kWh, Lights: 0.0 kWh
                "Data Source": "SIMULATED DATA"
            },
            {
                "Block Name": "Academic Block B",
                "Room Number": "B-201",
                "Room Type": "Faculty Room",
                "Observation Date": "2026-11-20",
                "Observation Time": "19:30",
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "OFF",
                "Number of Lights": 4,
                "Number of Fans": 2,
                "Wattage per Light": 30,  # Lights: 120 W
                "Wattage per Fan": 70,
                "Duration (Minutes)": 30, # 0.5 hr -> Lights: 0.06 kWh, Fans: 0.0 kWh
                "Data Source": "SIMULATED DATA"
            },
            {
                "Block Name": "Admin & Library Block",
                "Room Number": "LIB-1",
                "Room Type": "Library Reading Room",
                "Observation Date": "2026-11-20",
                "Observation Time": "22:00",
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "OFF",
                "Number of Lights": 12,
                "Number of Fans": 8,
                "Wattage per Light": 36,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60, # Turned off properly -> Wasted: 0 kWh
                "Data Source": "MANUAL ENTRY"
            }
        ])

    def test_power_and_energy_calculations(self):
        """Test exact mathematical formulas for power, kWh, and cost."""
        computed = analysis.compute_energy_waste_records(self.sample_data, tariff_inr_per_kwh=10.0)

        # Record 0: Empty, Both ON, 60 mins
        # Light Power: 6 * 40 = 240 W; Fan Power: 4 * 75 = 300 W
        # Wasted Lights kWh: 240 * 60 / 60 / 1000 = 0.24 kWh
        # Wasted Fans kWh: 300 * 60 / 60 / 1000 = 0.30 kWh
        # Total Wasted: 0.54 kWh. Cost at ₹10/kWh: ₹5.40
        row0 = computed.iloc[0]
        self.assertEqual(row0["Light_Power_Watts"], 240)
        self.assertEqual(row0["Fan_Power_Watts"], 300)
        self.assertTrue(row0["Is_Waste_Incident"])
        self.assertEqual(row0["Waste_Category"], "Both Lights & Fans")
        self.assertAlmostEqual(row0["Wasted_Lights_kWh"], 0.24, places=4)
        self.assertAlmostEqual(row0["Wasted_Fans_kWh"], 0.30, places=4)
        self.assertAlmostEqual(row0["Total_Wasted_kWh"], 0.54, places=4)
        self.assertAlmostEqual(row0["Wasted_Cost_INR"], 5.40, places=4)

        # Record 1: Occupied, Both ON -> Waste MUST be 0.0 (No double counting or misattributing occupied energy)
        row1 = computed.iloc[1]
        self.assertFalse(row1["Is_Waste_Incident"])
        self.assertEqual(row1["Waste_Category"], "No Waste")
        self.assertEqual(row1["Wasted_Lights_kWh"], 0.0)
        self.assertEqual(row1["Wasted_Fans_kWh"], 0.0)
        self.assertEqual(row1["Total_Wasted_kWh"], 0.0)
        self.assertEqual(row1["Wasted_Cost_INR"], 0.0)

        # Record 2: Empty, Fans Only ON, 120 mins
        # Fans Power: 6 * 75 = 450 W; 450 * 120 / 60 / 1000 = 0.90 kWh
        row2 = computed.iloc[2]
        self.assertTrue(row2["Is_Waste_Incident"])
        self.assertEqual(row2["Waste_Category"], "Fans Only")
        self.assertEqual(row2["Wasted_Lights_kWh"], 0.0)
        self.assertAlmostEqual(row2["Wasted_Fans_kWh"], 0.90, places=4)
        self.assertAlmostEqual(row2["Total_Wasted_kWh"], 0.90, places=4)
        self.assertAlmostEqual(row2["Wasted_Cost_INR"], 9.00, places=4)

        # Record 3: Empty, Lights Only ON, 30 mins
        # Lights Power: 4 * 30 = 120 W; 120 * 30 / 60 / 1000 = 0.06 kWh
        row3 = computed.iloc[3]
        self.assertTrue(row3["Is_Waste_Incident"])
        self.assertEqual(row3["Waste_Category"], "Lights Only")
        self.assertAlmostEqual(row3["Wasted_Lights_kWh"], 0.06, places=4)
        self.assertEqual(row3["Wasted_Fans_kWh"], 0.0)
        self.assertAlmostEqual(row3["Total_Wasted_kWh"], 0.06, places=4)
        self.assertAlmostEqual(row3["Wasted_Cost_INR"], 0.60, places=4)

        # Record 4: Empty, Both OFF -> No waste
        row4 = computed.iloc[4]
        self.assertFalse(row4["Is_Waste_Incident"])
        self.assertEqual(row4["Total_Wasted_kWh"], 0.0)

    def test_overall_summary(self):
        """Test overall summary metrics aggregation."""
        summary = analysis.calculate_overall_waste_summary(self.sample_data, tariff_inr_per_kwh=10.0)

        self.assertEqual(summary["total_observations"], 5)
        self.assertEqual(summary["total_waste_incidents"], 3)
        self.assertEqual(summary["both_lights_fans_incidents"], 1)
        self.assertEqual(summary["lights_only_incidents"], 1)
        self.assertEqual(summary["fans_only_incidents"], 1)
        self.assertEqual(summary["waste_incident_rate_pct"], 60.0)

        # Total kWh: 0.24 (Lights) + 0.06 (Lights) = 0.30 kWh
        # Fans kWh: 0.30 + 0.90 = 1.20 kWh
        # Combined: 1.50 kWh
        self.assertAlmostEqual(summary["wasted_lights_kwh"], 0.30, places=2)
        self.assertAlmostEqual(summary["wasted_fans_kwh"], 1.20, places=2)
        self.assertAlmostEqual(summary["total_wasted_kwh"], 1.50, places=2)
        self.assertAlmostEqual(summary["total_wasted_cost_inr"], 15.00, places=2)

    def test_configurable_tariff(self):
        """Test tariff rate change calculation."""
        summary_85 = analysis.calculate_overall_waste_summary(self.sample_data, tariff_inr_per_kwh=8.5)
        # 1.5 kWh * 8.5 INR/kWh = 12.75 INR
        self.assertAlmostEqual(summary_85["total_wasted_cost_inr"], 12.75, places=2)

    def test_room_aggregation(self):
        """Test room-level frequency and metrics."""
        room_df = analysis.analyze_waste_by_room(self.sample_data, tariff_inr_per_kwh=10.0)
        self.assertEqual(len(room_df), 5)
        # ST-101 has highest wasted kWh (0.90 kWh)
        top_room = room_df.iloc[0]
        self.assertEqual(top_room["Room Number"], "ST-101")
        self.assertAlmostEqual(top_room["Total Wasted (kWh)"], 0.90, places=2)

    def test_room_type_aggregation(self):
        """Test room type aggregation."""
        type_df = analysis.analyze_waste_by_room_type(self.sample_data, tariff_inr_per_kwh=10.0)
        # Computer Lab (0.90 kWh) should lead, followed by Classroom (0.54 kWh)
        self.assertEqual(type_df.iloc[0]["Room Type"], "Computer Lab")
        self.assertAlmostEqual(type_df.iloc[0]["Share of Total Waste (%)"], 60.0, places=1)

    def test_time_period_classification(self):
        """Test time classification into operational periods."""
        self.assertEqual(analysis.classify_time_period("08:30"), "Morning (07:00-12:00)")
        self.assertEqual(analysis.classify_time_period("13:15"), "Afternoon (12:00-17:00)")
        self.assertEqual(analysis.classify_time_period("18:45"), "Evening (17:00-21:00)")
        self.assertEqual(analysis.classify_time_period("22:10"), "Night / Off-Hours (21:00-07:00)")

    def test_edge_cases(self):
        """Test empty datasets, zero waste datasets, missing/dirty values."""
        # 1. None / Empty DataFrame
        empty_summary = analysis.calculate_overall_waste_summary(pd.DataFrame())
        self.assertEqual(empty_summary["total_observations"], 0)
        self.assertEqual(empty_summary["total_wasted_kwh"], 0.0)

        empty_room_df = analysis.analyze_waste_by_room(pd.DataFrame())
        self.assertTrue(empty_room_df.empty)

        # 2. Zero waste incidents dataset
        zero_waste_data = pd.DataFrame([{
            "Block Name": "Academic Block A",
            "Room Number": "A-101",
            "Room Type": "Classroom",
            "Observation Date": "2026-11-20",
            "Observation Time": "10:00",
            "Occupancy Status": "Occupied",
            "Lights Status": "ON",
            "Fans Status": "ON",
            "Number of Lights": 6,
            "Number of Fans": 4,
            "Wattage per Light": 40,
            "Wattage per Fan": 75,
            "Duration (Minutes)": 60,
            "Data Source": "MANUAL ENTRY"
        }])
        zw_summary = analysis.calculate_overall_waste_summary(zero_waste_data)
        self.assertEqual(zw_summary["total_observations"], 1)
        self.assertEqual(zw_summary["total_waste_incidents"], 0)
        self.assertEqual(zw_summary["total_wasted_kwh"], 0.0)
        self.assertEqual(zw_summary["total_wasted_cost_inr"], 0.0)

        # 3. Missing/NaN values in numeric fields
        dirty_data = pd.DataFrame([{
            "Block Name": "Academic Block A",
            "Room Number": "A-101",
            "Room Type": "Classroom",
            "Observation Date": "2026-11-20",
            "Observation Time": "10:00",
            "Occupancy Status": "Empty",
            "Lights Status": "ON",
            "Fans Status": "ON",
            "Number of Lights": None,
            "Number of Fans": np.nan,
            "Wattage per Light": 40,
            "Wattage per Fan": 75,
            "Duration (Minutes)": 60
        }])
        dirty_summary = analysis.calculate_overall_waste_summary(dirty_data)
        self.assertEqual(dirty_summary["total_observations"], 1)
        self.assertEqual(dirty_summary["total_wasted_kwh"], 0.0)

    def test_priority_ranking_system(self):
        """Test multi-factor priority scoring and categorization."""
        ranked_df = analysis.calculate_waste_priority_rankings(self.sample_data, tariff_inr_per_kwh=10.0)
        self.assertEqual(len(ranked_df), 5)
        self.assertIn("Priority Category", ranked_df.columns)
        self.assertIn("Priority Score", ranked_df.columns)
        self.assertIn("Primary Reason", ranked_df.columns)

        # ST-101 (0.90 kWh, 120 mins) should be top ranked HIGH PRIORITY
        top_ranked = ranked_df.iloc[0]
        self.assertEqual(top_ranked["Room Number"], "ST-101")
        self.assertEqual(top_ranked["Priority Category"], "HIGH PRIORITY")
        self.assertGreaterEqual(top_ranked["Priority Score"], 60.0)

        # LIB-1 (0 kWh, 0 incidents) should be ranked LOW PRIORITY
        zero_waste_room = ranked_df[ranked_df["Room Number"] == "LIB-1"].iloc[0]
        self.assertEqual(zero_waste_room["Priority Category"], "LOW PRIORITY")
        self.assertEqual(zero_waste_room["Total Wasted (kWh)"], 0.0)
        self.assertIn("No active energy wastage", zero_waste_room["Primary Reason"])

        # Test empty dataframe returns empty rankings
        empty_ranked = analysis.calculate_waste_priority_rankings(pd.DataFrame())
        self.assertTrue(empty_ranked.empty)

    def test_energy_savings_simulator(self):
        """Test savings simulator logic, linear scaling, and projections."""
        # Baseline in sample_data: 1.50 kWh total waste, ₹15.00 cost at ₹10/kWh
        # Case 1: 50% Reduction
        sim_50 = analysis.simulate_energy_savings(self.sample_data, reduction_percentage=50.0, tariff_inr_per_kwh=10.0)
        self.assertEqual(sim_50["reduction_percentage"], 50.0)
        self.assertAlmostEqual(sim_50["baseline_wasted_kwh"], 1.50, places=2)
        self.assertAlmostEqual(sim_50["saved_kwh"], 0.75, places=2)
        self.assertAlmostEqual(sim_50["saved_cost_inr"], 7.50, places=2)
        self.assertAlmostEqual(sim_50["remaining_wasted_kwh"], 0.75, places=2)
        self.assertAlmostEqual(sim_50["remaining_wasted_cost_inr"], 7.50, places=2)

        # Monthly (24 days) and Annual (240 days) projections from 1 observation day
        # Daily saved: 0.75 kWh, ₹7.50
        # Monthly saved: 0.75 * 24 = 18.0 kWh, ₹180.00
        # Annual saved: 0.75 * 240 = 180.0 kWh, ₹1800.00
        self.assertAlmostEqual(sim_50["projected_monthly_saved_kwh"], 18.0, places=1)
        self.assertAlmostEqual(sim_50["projected_monthly_saved_inr"], 180.0, places=1)
        self.assertAlmostEqual(sim_50["projected_annual_saved_kwh"], 180.0, places=1)
        self.assertAlmostEqual(sim_50["projected_annual_saved_inr"], 1800.0, places=1)

        # Case 2: 0% and 100% Reduction boundary tests
        sim_0 = analysis.simulate_energy_savings(self.sample_data, reduction_percentage=0.0, tariff_inr_per_kwh=10.0)
        self.assertEqual(sim_0["saved_kwh"], 0.0)
        self.assertEqual(sim_0["remaining_wasted_kwh"], 1.50)

        sim_100 = analysis.simulate_energy_savings(self.sample_data, reduction_percentage=100.0, tariff_inr_per_kwh=10.0)
        self.assertEqual(sim_100["saved_kwh"], 1.50)
        self.assertEqual(sim_100["remaining_wasted_kwh"], 0.0)

        # Case 3: Empty dataset
        sim_empty = analysis.simulate_energy_savings(pd.DataFrame(), reduction_percentage=40.0)
        self.assertEqual(sim_empty["saved_kwh"], 0.0)
        self.assertEqual(sim_empty["saved_cost_inr"], 0.0)


if __name__ == "__main__":
    unittest.main()


