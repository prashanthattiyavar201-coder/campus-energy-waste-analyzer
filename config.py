"""
Configuration settings, constants, and schema definitions for Campus Energy Waste Analyzer.
"""
from pathlib import Path
from typing import Dict, List, Any

# Required columns for energy waste observation dataset
REQUIRED_COLUMNS: List[str] = [
    "Block Name",
    "Room Number",
    "Room Type",
    "Observation Date",
    "Observation Time",
    "Occupancy Status",
    "Lights Status",
    "Fans Status",
    "Number of Lights",
    "Number of Fans",
    "Wattage per Light",
    "Wattage per Fan",
    "Duration (Minutes)",
    "Data Source"  # Distinguishes 'MANUAL ENTRY', 'UPLOADED CSV', 'SIMULATED DATA'
]

# Standard options for campus infrastructure
ROOM_TYPES: List[str] = [
    "Classroom",
    "Computer Lab",
    "Electronics Lab",
    "Mechanical Lab",
    "Seminar Hall",
    "Faculty Room",
    "Library Reading Room"
]

BLOCK_NAMES: List[str] = [
    "Academic Block A",
    "Academic Block B",
    "Science & Tech Block",
    "Admin & Library Block",
    "Engineering Workshop Block"
]

OCCUPANCY_STATUSES: List[str] = ["Occupied", "Empty"]
SWITCH_STATUSES: List[str] = ["ON", "OFF"]

# Default equipment configurations by room type: (lights_count, fans_count, light_watt, fan_watt)
ROOM_DEFAULT_SPECS: Dict[str, Dict[str, int]] = {
    "Classroom": {
        "lights": 6,
        "fans": 4,
        "light_wattage": 40,
        "fan_wattage": 75
    },
    "Computer Lab": {
        "lights": 8,
        "fans": 6,
        "light_wattage": 40,
        "fan_wattage": 75
    },
    "Electronics Lab": {
        "lights": 8,
        "fans": 4,
        "light_wattage": 40,
        "fan_wattage": 75
    },
    "Mechanical Lab": {
        "lights": 10,
        "fans": 6,
        "light_wattage": 60,
        "fan_wattage": 90
    },
    "Seminar Hall": {
        "lights": 16,
        "fans": 8,
        "light_wattage": 40,
        "fan_wattage": 80
    },
    "Faculty Room": {
        "lights": 4,
        "fans": 2,
        "light_wattage": 30,
        "fan_wattage": 70
    },
    "Library Reading Room": {
        "lights": 12,
        "fans": 8,
        "light_wattage": 36,
        "fan_wattage": 75
    }
}

# Resolve paths relative to project root
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = str(BASE_DIR / "data")
OBSERVATIONS_CSV = str(BASE_DIR / "data" / "campus_energy_observations.csv")
SAMPLE_SIMULATED_CSV = str(BASE_DIR / "data" / "simulated_energy_observations.csv")
TEMPLATE_CSV = str(BASE_DIR / "data" / "observation_template.csv")
ALERT_HISTORY_CSV = str(BASE_DIR / "data" / "alert_history.csv")

# Default Smart Alert Thresholds
ALERT_DEFAULTS: Dict[str, float] = {
    "repeated_incidents_min": 3,
    "high_energy_kwh_min": 2.0,
    "high_cost_inr_min": 20.0,
    "time_period_rate_pct": 35.0,
    "unusual_spike_multiplier": 1.5,
}

# Electricity Tariff & Assumptions
DEFAULT_ELECTRICITY_TARIFF_INR: float = 8.50  # Commercial / Institutional rate in Rupees per kWh
DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH: float = 0.82  # Central Electricity Authority (CEA) India baseline grid factor
EMISSION_FACTOR_SOURCE: str = (
    "Default 0.82 kg CO2/kWh based on the Central Electricity Authority (CEA), India CO2 Baseline Database "
    "for the Indian Power Sector (configurable by user)."
)

ANALYTICAL_ASSUMPTIONS: Dict[str, str] = {
    "calculation_method": (
        "Calculated energy figures represent estimated energy losses based on observational audit logs "
        "(appliance switch state and duration in minutes), NOT verified continuous smart meter readings."
    ),
    "tariff_rate": f"Default institutional electricity tariff is assumed at ₹{DEFAULT_ELECTRICITY_TARIFF_INR:.2f} per kWh.",
    "power_rating": (
        "Appliance power is computed as (Count × Wattage). When custom wattage is not provided, standard campus "
        "specifications (e.g. 30W-60W for LED/Fluorescent tube lights and 70W-90W for ceiling fans) are utilized."
    ),
    "waste_condition": (
        "Energy waste is flagged exclusively when Occupancy Status is 'Empty' and at least one appliance group "
        "(Lights or Fans) has a status of 'ON'."
    )
}

# Guided User Experience: 5-Stage Workflow & Glossary
GUIDED_WORKFLOW_STEPS: List[Dict[str, str]] = [
    {
        "key": "data_ready",
        "title": "1. Load or Enter Audit Data",
        "module": "📥 Data Collection & Ingestion",
        "description": "Use Demo Mode, upload a campus audit CSV, or record manual room observations."
    },
    {
        "key": "analytics_viewed",
        "title": "2. Explore Energy Analytics",
        "module": "📊 Energy Analytics Dashboard",
        "description": "Inspect campus-wide KPIs, room/block waste charts, and time-of-day trends."
    },
    {
        "key": "rankings_viewed",
        "title": "3. Check Waste Priority Rankings",
        "module": "🎯 Waste Priority Ranking",
        "description": "Identify HIGH, MEDIUM, and LOW priority rooms using transparent multi-factor scoring."
    },
    {
        "key": "recommendations_viewed",
        "title": "4. Review Actionable Recommendations",
        "module": "💡 Actionable Recommendations",
        "description": "View data-backed hardware, behavioral, and scheduling interventions."
    },
    {
        "key": "simulator_viewed",
        "title": "5. Simulate Energy & Cost Savings",
        "module": "💰 Energy Savings Simulator",
        "description": "Model 0%–100% waste reduction targets and responsible monthly/annual projections."
    }
]

GLOSSARY_TERMS: List[Dict[str, str]] = [
    {
        "term": "kWh (Kilowatt-hour)",
        "definition": "The standard unit of electrical energy. Using a 1,000-Watt (1 kW) load for 1 hour consumes 1 kWh (1 electricity unit)."
    },
    {
        "term": "Connected Load (Watts)",
        "definition": "Total rated power of appliances in a room: (Number of Lights × Light Wattage) + (Number of Fans × Fan Wattage)."
    },
    {
        "term": "Waste Incident",
        "definition": "A recorded observation where Occupancy Status is 'Empty' while Lights Status or Fans Status (or both) is 'ON'."
    },
    {
        "term": "Electricity Tariff (₹ / kWh)",
        "definition": "The institutional electricity rate per unit (kWh) in Indian Rupees, configurable in the left sidebar."
    },
    {
        "term": "Priority Score (0–100)",
        "definition": "A normalized multi-factor score combining Wasted kWh (40%), Cost (25%), Incident Frequency (20%), and Waste Duration (15%)."
    },
    {
        "term": "Simulated vs. Verified Audit Data",
        "definition": "Rows tagged 'SIMULATED DATA' are synthetically generated for demonstration; 'MANUAL ENTRY' and 'UPLOADED CSV' represent real recorded observations."
    },
    {
        "term": "Observational Estimate",
        "definition": "All kWh, cost, and projection figures are estimates derived from recorded audit status and duration — not live IoT smart-meter telemetry."
    }
]


