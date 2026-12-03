"""
Unit tests for Advanced Features in Campus Energy Waste Analyzer.
Step 2: Smart Room Monitoring (observation-based latest status & history preservation).
"""
import sys
import unittest
import tempfile
import os
import pandas as pd

sys.path.append(".")
from utils import advanced_analytics
from utils.data_manager import save_observations_to_file, load_observations_from_file


class TestSmartRoomMonitoring(unittest.TestCase):

    def setUp(self):
        self.sample_history = pd.DataFrame([
            # Room A-101: older waste incident, then latest clean observation -> should still show Yellow Warning due to >=2 past waste incidents
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-20",
                "Observation Time": "13:00",
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "SIMULATED DATA",
            },
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-21",
                "Observation Time": "13:00",
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "OFF",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 45,
                "Data Source": "SIMULATED DATA",
            },
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-22",
                "Observation Time": "10:00",
                "Occupancy Status": "Occupied",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY",
            },
            # Room ST-101: latest observation is Empty + Fans ON -> Red Potential Waste
            {
                "Block Name": "Science & Tech Block",
                "Room Number": "ST-101",
                "Room Type": "Computer Lab",
                "Observation Date": "2026-11-22",
                "Observation Time": "18:30",
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "ON",
                "Number of Lights": 8,
                "Number of Fans": 6,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY",
            },
            # Room LIB-1: clean room -> Green Normal
            {
                "Block Name": "Admin & Library Block",
                "Room Number": "LIB-1",
                "Room Type": "Library Reading Room",
                "Observation Date": "2026-11-22",
                "Observation Time": "11:00",
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "OFF",
                "Number of Lights": 12,
                "Number of Fans": 8,
                "Wattage per Light": 36,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "SIMULATED DATA",
            },
        ])

    def test_latest_status_and_history_preservation(self):
        mon_df = advanced_analytics.get_latest_room_monitoring_status(self.sample_history, tariff_inr_per_kwh=8.5)
        self.assertEqual(len(mon_df), 3)

        # ST-101 should be Red Potential Waste and sorted first
        self.assertEqual(mon_df.iloc[0]["Room Number"], "ST-101")
        self.assertEqual(mon_df.iloc[0]["Monitoring Status"], "🔴 Potential Waste")
        self.assertEqual(mon_df.iloc[0]["Data Source"], "MANUAL ENTRY")

        # A-101 latest is 2026-11-22 10:00 (Occupied), history preserved (3 obs, 2 past waste) -> Yellow Warning
        a101 = mon_df[mon_df["Room Number"] == "A-101"].iloc[0]
        self.assertEqual(a101["Latest Date"], "2026-11-22")
        self.assertEqual(a101["Occupancy Status"], "Occupied")
        self.assertEqual(a101["Total Observations"], 3)
        self.assertEqual(a101["Past Waste Incidents"], 2)
        self.assertEqual(a101["Monitoring Status"], "🟡 Warning")

        # LIB-1 should be Green Normal and keep SIMULATED DATA tag
        lib1 = mon_df[mon_df["Room Number"] == "LIB-1"].iloc[0]
        self.assertEqual(lib1["Monitoring Status"], "🟢 Normal")
        self.assertEqual(lib1["Data Source"], "SIMULATED DATA")

    def test_empty_dataset(self):
        empty_mon = advanced_analytics.get_latest_room_monitoring_status(pd.DataFrame())
        self.assertTrue(empty_mon.empty)

    def test_observation_update_persistence(self):
        # Simulate authorized update for ST-101 turning Fans OFF and verify persistence + history count
        new_obs = pd.DataFrame([{
            "Block Name": "Science & Tech Block",
            "Room Number": "ST-101",
            "Room Type": "Computer Lab",
            "Observation Date": "2026-11-22",
            "Observation Time": "19:30",
            "Occupancy Status": "Empty",
            "Lights Status": "OFF",
            "Fans Status": "OFF",
            "Number of Lights": 8,
            "Number of Fans": 6,
            "Wattage per Light": 40,
            "Wattage per Fan": 75,
            "Duration (Minutes)": 30,
            "Data Source": "MANUAL ENTRY",
        }])
        updated_df = pd.concat([self.sample_history, new_obs], ignore_index=True)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_csv = os.path.join(tmpdir, "test_obs.csv")
            self.assertTrue(save_observations_to_file(updated_df, tmp_csv))
            reloaded_df = load_observations_from_file(tmp_csv)

        mon_df = advanced_analytics.get_latest_room_monitoring_status(reloaded_df)
        st101 = mon_df[mon_df["Room Number"] == "ST-101"].iloc[0]
        self.assertEqual(st101["Fans Status"], "OFF")
        self.assertEqual(st101["Monitoring Status"], "🟢 Normal")
        self.assertEqual(st101["Total Observations"], 2)
        self.assertEqual(st101["Past Waste Incidents"], 1)


class TestSmartAlertSystem(unittest.TestCase):

    def setUp(self):
        # Dataset crafted to trigger all 5 alert types
        self.alert_data = pd.DataFrame([
            # Day 1-3: moderate baseline (0.54 kWh/day) in A-101 during Afternoon (13:00)
            {
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-20", "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-21", "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-22", "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            # Day 4: big spike in ENG-W1 (600W + 540W = 1140W * 2h = 2.28 kWh)
            {
                "Block Name": "Engineering Workshop Block", "Room Number": "ENG-W1", "Room Type": "Mechanical Lab",
                "Observation Date": "2026-11-23", "Observation Time": "13:30",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 10, "Number of Fans": 6, "Wattage per Light": 60, "Wattage per Fan": 90,
                "Duration (Minutes)": 120, "Data Source": "MANUAL ENTRY"
            },
        ])

    def test_all_five_alert_types(self):
        alerts = advanced_analytics.generate_smart_alerts(self.alert_data, tariff_inr_per_kwh=10.0)
        types = set(alerts["Alert Type"].tolist())
        self.assertIn("Repeated Waste Alert", types)
        self.assertIn("High Energy Waste Alert", types)
        self.assertIn("High Financial Loss Alert", types)
        self.assertIn("Time-Based Alert", types)
        self.assertIn("Unusual Pattern Alert", types)
        # Ensure no duplicate Alert Keys
        self.assertEqual(len(alerts), alerts["Alert Key"].nunique())

    def test_alert_history_resolution_and_deduplication(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            hist_path = os.path.join(tmpdir, "alert_history.csv")
            synced1 = advanced_analytics.sync_and_get_alerts(self.alert_data, tariff_inr_per_kwh=10.0, history_filepath=hist_path)
            initial_count = len(synced1)
            self.assertGreater(initial_count, 0)

            # Sync again -> no duplicates
            synced2 = advanced_analytics.sync_and_get_alerts(self.alert_data, tariff_inr_per_kwh=10.0, history_filepath=hist_path)
            self.assertEqual(len(synced2), initial_count)

            # Resolve first alert and verify persistence across next sync
            first_key = synced2.iloc[0]["Alert Key"]
            self.assertTrue(advanced_analytics.update_alert_status(first_key, "Resolved", history_filepath=hist_path))

            synced3 = advanced_analytics.sync_and_get_alerts(self.alert_data, tariff_inr_per_kwh=10.0, history_filepath=hist_path)
            resolved_row = synced3[synced3["Alert Key"] == first_key].iloc[0]
            self.assertEqual(resolved_row["Status"], "Resolved")
            self.assertTrue(len(str(resolved_row["Resolved At"])) > 0)

    def test_empty_dataset_alerts(self):
        empty_alerts = advanced_analytics.generate_smart_alerts(pd.DataFrame())
        self.assertTrue(empty_alerts.empty)


class TestCampusEnergyHeatmap(unittest.TestCase):

    def test_heatmap_tiers_and_unknown_classification(self):
        df = pd.DataFrame([
            # Room A-101: 1 observation only -> MUST be Unknown (not Low Waste) when min_observations=2
            {
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-20", "Observation Time": "10:00",
                "Occupancy Status": "Empty", "Lights Status": "OFF", "Fans Status": "OFF",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            # Room B-101: 2 clean observations -> Low Waste (0.0 kWh)
            {
                "Block Name": "Academic Block B", "Room Number": "B-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-20", "Observation Time": "10:00",
                "Occupancy Status": "Occupied", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block B", "Room Number": "B-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-21", "Observation Time": "10:00",
                "Occupancy Status": "Empty", "Lights Status": "OFF", "Fans Status": "OFF",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
            # Room ENG-W1: 2 high waste observations -> High Waste (>= 2.5 kWh)
            {
                "Block Name": "Engineering Workshop Block", "Room Number": "ENG-W1", "Room Type": "Mechanical Lab",
                "Observation Date": "2026-11-20", "Observation Time": "18:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 10, "Number of Fans": 6, "Wattage per Light": 60, "Wattage per Fan": 90,
                "Duration (Minutes)": 120, "Data Source": "MANUAL ENTRY"  # 2.28 kWh
            },
            {
                "Block Name": "Engineering Workshop Block", "Room Number": "ENG-W1", "Room Type": "Mechanical Lab",
                "Observation Date": "2026-11-21", "Observation Time": "18:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 10, "Number of Fans": 6, "Wattage per Light": 60, "Wattage per Fan": 90,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"   # 1.14 kWh -> total 3.42 kWh
            },
        ])

        hm = advanced_analytics.build_campus_heatmap_data(df, tariff_inr_per_kwh=10.0, min_observations=2)
        self.assertEqual(len(hm), 3)

        a101 = hm[hm["Room Number"] == "A-101"].iloc[0]
        self.assertEqual(a101["Waste Tier"], "Unknown")
        self.assertEqual(a101["Tier Code"], 0)

        b101 = hm[hm["Room Number"] == "B-101"].iloc[0]
        self.assertEqual(b101["Waste Tier"], "Low Waste")
        self.assertEqual(b101["Tier Code"], 1)

        eng1 = hm[hm["Room Number"] == "ENG-W1"].iloc[0]
        self.assertEqual(eng1["Waste Tier"], "High Waste")
        self.assertEqual(eng1["Tier Code"], 3)
        self.assertAlmostEqual(eng1["Total Wasted (kWh)"], 3.42, places=2)
        self.assertAlmostEqual(eng1["Wasted Cost (INR)"], 34.2, places=2)

        rt = advanced_analytics.build_room_time_heatmap_matrix(df)
        self.assertIn("ENG-W1", rt.index)

    def test_empty_heatmap(self):
        self.assertTrue(advanced_analytics.build_campus_heatmap_data(pd.DataFrame()).empty)
        self.assertTrue(advanced_analytics.build_room_time_heatmap_matrix(pd.DataFrame()).empty)


class TestEnergyWastePrediction(unittest.TestCase):

    def setUp(self):
        # 6 days of observations so OLS trend forecast has sufficient data (>= 5 days)
        rows = []
        for i, day in enumerate(["2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]):
            # High-risk room A-101: wasted every day (5/6 days)
            rows.append({
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": day, "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON" if i > 0 else "OFF", "Fans Status": "ON" if i > 0 else "OFF",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            })
            # Low-risk room LIB-1: clean every day (0/6 days)
            rows.append({
                "Block Name": "Admin & Library Block", "Room Number": "LIB-1", "Room Type": "Library Reading Room",
                "Observation Date": day, "Observation Time": "10:00",
                "Occupancy Status": "Occupied", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 12, "Number of Fans": 8, "Wattage per Light": 36, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            })
        self.df_6days = pd.DataFrame(rows)

    def test_room_risk_and_patterns(self):
        risk_df = advanced_analytics.predict_room_waste_risk(self.df_6days, tariff_inr_per_kwh=8.5)
        self.assertEqual(len(risk_df), 2)
        self.assertEqual(risk_df.iloc[0]["Room Number"], "A-101")
        self.assertEqual(risk_df.iloc[0]["Risk Level"], "🔴 High Risk")
        self.assertEqual(risk_df.iloc[0]["Primary Wasted Appliance"], "Both Lights & Fans")

        lib = risk_df[risk_df["Room Number"] == "LIB-1"].iloc[0]
        self.assertEqual(lib["Risk Level"], "🟢 Low Risk")
        self.assertEqual(lib["Est. Expected Waste / Audit (kWh)"], 0.0)

        wt = advanced_analytics.analyze_weekday_time_patterns(self.df_6days)
        self.assertFalse(wt.empty)

    def test_forecast_sufficient_and_insufficient_days(self):
        # Sufficient (>= 5 days)
        fc_ok = advanced_analytics.forecast_daily_waste_trend(self.df_6days, tariff_inr_per_kwh=10.0, forecast_days=7)
        self.assertTrue(fc_ok["sufficient_for_trend"])
        self.assertEqual(fc_ok["audit_days_count"], 6)
        self.assertEqual(len(fc_ok["forecast_df"]), 7)
        self.assertTrue((fc_ok["forecast_df"]["Estimated Wasted (kWh)"] >= 0).all())

        # Insufficient (< 5 days): 2 days only -> must NOT extrapolate trend
        df_2days = self.df_6days[self.df_6days["Observation Date"].isin(["2026-11-15", "2026-11-16"])]
        fc_short = advanced_analytics.forecast_daily_waste_trend(df_2days)
        self.assertFalse(fc_short["sufficient_for_trend"])
        self.assertEqual(fc_short["audit_days_count"], 2)
        self.assertTrue(fc_short["forecast_df"].empty)

    def test_empty_prediction(self):
        self.assertTrue(advanced_analytics.predict_room_waste_risk(pd.DataFrame()).empty)
        fc_empty = advanced_analytics.forecast_daily_waste_trend(pd.DataFrame())
        self.assertFalse(fc_empty["sufficient_for_trend"])


class TestCarbonFootprintCalculator(unittest.TestCase):

    def setUp(self):
        # 1.00 kWh total wasted: Lights = 0.40 kWh, Fans = 0.60 kWh
        self.co2_df = pd.DataFrame([
            {
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": "2026-11-20", "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON", "Fans Status": "ON",
                "Number of Lights": 10, "Number of Fans": 8, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            },
        ])

    def test_carbon_calculations_and_custom_factor(self):
        # Default 0.82 kg CO2/kWh -> 1.00 * 0.82 = 0.82 kg CO2
        res_def = advanced_analytics.calculate_carbon_footprint_summary(
            self.co2_df, emission_factor_kg_per_kwh=0.82, reduction_percentage=50.0
        )
        self.assertAlmostEqual(res_def["total_wasted_kwh"], 1.0, places=3)
        self.assertAlmostEqual(res_def["total_co2_kg"], 0.82, places=3)
        self.assertAlmostEqual(res_def["lights_co2_kg"], 0.40 * 0.82, places=3)
        self.assertAlmostEqual(res_def["fans_co2_kg"], 0.60 * 0.82, places=3)
        self.assertAlmostEqual(res_def["saved_co2_kg"], 0.41, places=3)
        self.assertAlmostEqual(res_def["remaining_co2_kg"], 0.41, places=3)
        self.assertIn("Central Electricity Authority", res_def["emission_factor_source"])

        # Custom factor 0.50 kg CO2/kWh -> 1.00 * 0.50 = 0.50 kg CO2
        res_cust = advanced_analytics.calculate_carbon_footprint_summary(
            self.co2_df, emission_factor_kg_per_kwh=0.50, reduction_percentage=20.0
        )
        self.assertAlmostEqual(res_cust["total_co2_kg"], 0.50, places=3)
        self.assertIn("User-provided custom emission factor", res_cust["emission_factor_source"])

        by_room = advanced_analytics.calculate_carbon_by_room(self.co2_df, 0.82)
        by_block = advanced_analytics.calculate_carbon_by_block(self.co2_df, 0.82)
        by_type = advanced_analytics.calculate_carbon_by_room_type(self.co2_df, 0.82)
        self.assertAlmostEqual(by_room.iloc[0]["Est. Total CO2 (kg)"], 0.82, places=3)
        self.assertAlmostEqual(by_block.iloc[0]["Est. Total CO2 (kg)"], 0.82, places=3)
        self.assertAlmostEqual(by_type.iloc[0]["Est. Total CO2 (kg)"], 0.82, places=3)

    def test_empty_carbon(self):
        empty_res = advanced_analytics.calculate_carbon_footprint_summary(pd.DataFrame())
        self.assertEqual(empty_res["total_co2_kg"], 0.0)
        self.assertTrue(advanced_analytics.calculate_carbon_by_room(pd.DataFrame()).empty)
        self.assertTrue(advanced_analytics.calculate_carbon_by_block(pd.DataFrame()).empty)
        self.assertTrue(advanced_analytics.calculate_carbon_by_room_type(pd.DataFrame()).empty)


class TestPDFReportGenerator(unittest.TestCase):

    def setUp(self):
        from data_generator import generate_synthetic_observations
        self.sample_df = generate_synthetic_observations(num_records=60, seed=7)

    def test_full_campus_pdf_generation(self):
        from utils import pdf_report
        pdf_bytes = pdf_report.generate_audit_pdf_report(
            self.sample_df,
            report_type="full",
            tariff_inr_per_kwh=8.5,
            emission_factor_kg_per_kwh=0.82,
            reduction_percentage=35.0,
        )
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", pdf_bytes[-64:])
        self.assertGreater(len(pdf_bytes), 10000)

    def test_room_wise_and_empty_pdf_generation(self):
        from utils import pdf_report
        first_room = str(self.sample_df["Room Number"].iloc[0])
        room_pdf = pdf_report.generate_audit_pdf_report(
            self.sample_df,
            report_type="room",
            selected_room=first_room,
        )
        self.assertTrue(room_pdf.startswith(b"%PDF-"))
        self.assertGreater(len(room_pdf), 5000)

        empty_pdf = pdf_report.generate_audit_pdf_report(pd.DataFrame(), report_type="full")
        self.assertTrue(empty_pdf.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", empty_pdf[-64:])


class TestGreenCampusLeaderboard(unittest.TestCase):

    def test_leaderboard_fairness_and_improvement(self):
        rows = []
        # 1. LIB-1: 5 clean observations across 5 days -> Gold Efficient, Maintained Zero Waste
        for d in ["2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19"]:
            rows.append({
                "Block Name": "Admin & Library Block", "Room Number": "LIB-1", "Room Type": "Library Reading Room",
                "Observation Date": d, "Observation Time": "10:00",
                "Occupancy Status": "Empty", "Lights Status": "OFF", "Fans Status": "OFF",
                "Number of Lights": 12, "Number of Fans": 8, "Wattage per Light": 36, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            })

        # 2. A-101: 4 observations across 4 days: earlier 2 wasted, recent 2 clean -> Improved!
        for idx, d in enumerate(["2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18"]):
            is_waste = idx < 2
            rows.append({
                "Block Name": "Academic Block A", "Room Number": "A-101", "Room Type": "Classroom",
                "Observation Date": d, "Observation Time": "13:00",
                "Occupancy Status": "Empty", "Lights Status": "ON" if is_waste else "OFF", "Fans Status": "ON" if is_waste else "OFF",
                "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
                "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
            })

        # 3. SPARSE-1: Only 1 clean observation -> MUST NOT win Gold; must be Unranked / Insufficient Data
        rows.append({
            "Block Name": "Academic Block B", "Room Number": "SPARSE-1", "Room Type": "Classroom",
            "Observation Date": "2026-11-19", "Observation Time": "10:00",
            "Occupancy Status": "Empty", "Lights Status": "OFF", "Fans Status": "OFF",
            "Number of Lights": 6, "Number of Fans": 4, "Wattage per Light": 40, "Wattage per Fan": 75,
            "Duration (Minutes)": 60, "Data Source": "MANUAL ENTRY"
        })

        df = pd.DataFrame(rows)
        lb = advanced_analytics.calculate_green_leaderboard(df, tariff_inr_per_kwh=8.5, min_observations=3)
        room_lb = lb["room_leaderboard"]
        block_lb = lb["block_leaderboard"]

        self.assertEqual(len(room_lb), 3)
        self.assertEqual(len(block_lb), 3)

        # LIB-1 should be #1 Gold Efficient with Maintained Zero Waste
        self.assertEqual(room_lb.iloc[0]["Room Number"], "LIB-1")
        self.assertEqual(room_lb.iloc[0]["Rank"], "1")
        self.assertEqual(room_lb.iloc[0]["Performance Tier"], "🥇 Gold Efficient")
        self.assertEqual(room_lb.iloc[0]["Trend vs. Earlier Period"], "Maintained Zero Waste")

        # A-101 should show Improved
        a101 = room_lb[room_lb["Room Number"] == "A-101"].iloc[0]
        self.assertIn("Improved", a101["Trend vs. Earlier Period"])

        # SPARSE-1 must be Unranked & Insufficient Data
        sp = room_lb[room_lb["Room Number"] == "SPARSE-1"].iloc[0]
        self.assertEqual(sp["Rank"], "Unranked")
        self.assertEqual(sp["Performance Tier"], "⚪ Insufficient Data")
        self.assertEqual(sp["Trend vs. Earlier Period"], "Insufficient History (< 4 obs)")

    def test_empty_leaderboard(self):
        lb = advanced_analytics.calculate_green_leaderboard(pd.DataFrame())
        self.assertTrue(lb["room_leaderboard"].empty)
        self.assertTrue(lb["block_leaderboard"].empty)


if __name__ == "__main__":
    unittest.main()
