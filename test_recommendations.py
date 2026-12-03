"""
Unit tests for Step 6: Data-Driven Recommendation Engine.
Tests dynamic trigger rules, categories, priority sorting, benefits, and zero/empty data edge cases.
"""
import sys
import unittest
import pandas as pd

sys.path.append(".")
import config
import analysis
import recommendations
from data_generator import generate_synthetic_observations


class TestRecommendationEngine(unittest.TestCase):

    def setUp(self):
        # Controlled dataset for specific triggers
        self.test_data = pd.DataFrame([
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-20",
                "Observation Time": "13:00",  # Lunch period
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-21",
                "Observation Time": "13:30",  # Lunch period
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Academic Block A",
                "Room Number": "A-101",
                "Room Type": "Classroom",
                "Observation Date": "2026-11-22",
                "Observation Time": "13:15",  # Lunch period
                "Occupancy Status": "Empty",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 6,
                "Number of Fans": 4,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Science & Tech Block",
                "Room Number": "ST-101",
                "Room Type": "Computer Lab",
                "Observation Date": "2026-11-20",
                "Observation Time": "18:30",  # Evening
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "ON",
                "Number of Lights": 8,
                "Number of Fans": 6,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 120,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Science & Tech Block",
                "Room Number": "ST-101",
                "Room Type": "Computer Lab",
                "Observation Date": "2026-11-21",
                "Observation Time": "19:00",  # Evening
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "ON",
                "Number of Lights": 8,
                "Number of Fans": 6,
                "Wattage per Light": 40,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 90,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Admin & Library Block",
                "Room Number": "LIB-1",
                "Room Type": "Library Reading Room",
                "Observation Date": "2026-11-20",
                "Observation Time": "10:00",
                "Occupancy Status": "Occupied",
                "Lights Status": "ON",
                "Fans Status": "ON",
                "Number of Lights": 12,
                "Number of Fans": 8,
                "Wattage per Light": 36,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY"
            },
            {
                "Block Name": "Admin & Library Block",
                "Room Number": "LIB-1",
                "Room Type": "Library Reading Room",
                "Observation Date": "2026-11-21",
                "Observation Time": "11:00",
                "Occupancy Status": "Empty",
                "Lights Status": "OFF",
                "Fans Status": "OFF",
                "Number of Lights": 12,
                "Number of Fans": 8,
                "Wattage per Light": 36,
                "Wattage per Fan": 75,
                "Duration (Minutes)": 60,
                "Data Source": "MANUAL ENTRY"
            }
        ])

    def test_dynamic_recommendation_generation(self):
        """Verify dynamic rules trigger corresponding recommendations."""
        recs = recommendations.generate_energy_recommendations(self.test_data, tariff_inr_per_kwh=10.0)
        self.assertGreater(len(recs), 0)

        titles = [r["title"] for r in recs]
        categories = [r["category"] for r in recs]
        priorities = [r["priority"] for r in recs]

        # 1. Check Top culprit hardware recommendation
        self.assertTrue(any("Targeted Energy Audit" in t for t in titles))

        # 2. Check Recurring incidents recommendation (A-101 has 3 incidents)
        self.assertTrue(any("Room-Level Energy Captains" in t for t in titles))

        # 3. Check Dual-Appliance Master Cutoff recommendation (A-101 has both ON in empty room)
        self.assertTrue(any("Dual-Appliance Master Cutoff" in t for t in titles))

        # 4. Check Fans-only recommendation (ST-101 has 2 fans-only incidents)
        self.assertTrue(any("Ceiling Fan Shutdown" in t for t in titles))

        # 5. Check Lunch-break recommendation (3 lunch incidents)
        self.assertTrue(any("Lunch-Break Energy Conservation" in t for t in titles))

        # 6. Check Low-waste commendation (LIB-1 has 0 kWh waste across 2 observations)
        self.assertTrue(any("Benchmark Model Energy Stewardship" in t for t in titles))

        # Verify sorted by priority (CRITICAL/HIGH first)
        self.assertIn(priorities[0], ["CRITICAL", "HIGH"])

    def test_empty_dataframe(self):
        """Test graceful handling of empty datasets."""
        recs = recommendations.generate_energy_recommendations(pd.DataFrame())
        self.assertEqual(len(recs), 0)

    def test_zero_waste_dataset(self):
        """Test dataset where zero waste occurs."""
        zero_waste_df = pd.DataFrame([{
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
        recs = recommendations.generate_energy_recommendations(zero_waste_df)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["category"], "Operational Excellence")
        self.assertIn("Exemplary Energy Stewardship", recs[0]["title"])


if __name__ == "__main__":
    unittest.main()
