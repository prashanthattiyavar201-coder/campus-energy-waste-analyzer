"""
Synthetic data generator for campus room energy observations.
Simulates realistic academic schedule occupancy and energy wastage patterns.
"""
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from typing import List, Dict, Any
import config

def generate_synthetic_observations(
    num_records: int = 150,
    start_date: str = "2026-11-01",
    days: int = 28,
    waste_probability: float = 0.35,
    seed: int = 42
) -> pd.DataFrame:
    """
    Generate realistic synthetic energy waste observation dataset.
    
    Academic schedule realism:
    - Standard campus active hours: 08:30 to 17:30 (Monday - Friday).
    - Lunch hours (12:30 - 14:00) often see students leaving rooms empty while lights/fans stay ON.
    - Post 17:00 or late evening (17:30 - 20:00) has empty rooms where equipment was forgotten ON.
    - Weekends have high vacancy rates.
    """
    random.seed(seed)
    np.random.seed(seed)

    base_date = datetime.strptime(start_date, "%Y-%m-%d")
    records: List[Dict[str, Any]] = []

    # Define campus rooms per block
    rooms_registry = [
        {"block": "Academic Block A", "room": "A-101", "type": "Classroom"},
        {"block": "Academic Block A", "room": "A-102", "type": "Classroom"},
        {"block": "Academic Block A", "room": "A-201", "type": "Seminar Hall"},
        {"block": "Academic Block B", "room": "B-105", "type": "Classroom"},
        {"block": "Academic Block B", "room": "B-202", "type": "Faculty Room"},
        {"block": "Academic Block B", "room": "B-301", "type": "Classroom"},
        {"block": "Science & Tech Block", "room": "ST-101", "type": "Computer Lab"},
        {"block": "Science & Tech Block", "room": "ST-102", "type": "Computer Lab"},
        {"block": "Science & Tech Block", "room": "ST-204", "type": "Electronics Lab"},
        {"block": "Admin & Library Block", "room": "LIB-1", "type": "Library Reading Room"},
        {"block": "Admin & Library Block", "room": "ADM-02", "type": "Faculty Room"},
        {"block": "Engineering Workshop Block", "room": "ENG-W1", "type": "Mechanical Lab"},
        {"block": "Engineering Workshop Block", "room": "ENG-W2", "type": "Mechanical Lab"},
    ]

    time_slots = [
        ("08:45", 60, False),  # Morning opening
        ("10:15", 60, False),  # Mid morning lecture
        ("11:45", 45, False),  # Late morning
        ("13:00", 60, True),   # Lunch time (High waste risk)
        ("13:30", 45, True),   # Mid-day transition (High waste risk)
        ("15:15", 60, False),  # Afternoon session
        ("16:45", 60, False),  # Late afternoon
        ("17:45", 90, True),   # Post classes departure (High waste risk)
        ("19:00", 120, True)   # Evening / after hours (High waste risk)
    ]

    for _ in range(num_records):
        room_info = random.choice(rooms_registry)
        room_type = room_info["type"]
        specs = config.ROOM_DEFAULT_SPECS[room_type]

        # Generate date across selected period
        day_offset = random.randint(0, days)
        obs_datetime = base_date + timedelta(days=day_offset)
        is_weekend = obs_datetime.weekday() >= 5  # 5=Sat, 6=Sun
        date_str = obs_datetime.strftime("%Y-%m-%d")

        time_slot, duration, high_risk_slot = random.choice(time_slots)

        # Realistic occupancy modeling
        if is_weekend:
            # Most rooms empty on weekends
            is_occupied = random.random() < 0.15
        elif high_risk_slot:
            # During lunch or evening, rooms are more likely empty
            is_occupied = random.random() < 0.25
        else:
            # Normal working hours, mostly occupied
            is_occupied = random.random() < 0.75

        occupancy_status = "Occupied" if is_occupied else "Empty"

        # Appliance behavior
        if is_occupied:
            # When occupied, lights and fans are generally on
            lights_status = "ON" if random.random() < 0.95 else "OFF"
            fans_status = "ON" if random.random() < 0.85 else "OFF"
        else:
            # When empty, check for energy wastage incident
            # Higher probability during lunch, after hours, or if waste_probability hits
            risk_factor = 1.4 if high_risk_slot else 0.8
            p_waste = min(0.9, waste_probability * risk_factor)

            if random.random() < p_waste:
                # Waste incident! Lights or fans (or both) left ON in an empty room
                waste_type = random.choice(["both", "lights_only", "fans_only"])
                if waste_type == "both":
                    lights_status = "ON"
                    fans_status = "ON"
                elif waste_type == "lights_only":
                    lights_status = "ON"
                    fans_status = "OFF"
                else:
                    lights_status = "OFF"
                    fans_status = "ON"
            else:
                # Responsible room turn-off
                lights_status = "OFF"
                fans_status = "OFF"

        records.append({
            "Block Name": room_info["block"],
            "Room Number": room_info["room"],
            "Room Type": room_type,
            "Observation Date": date_str,
            "Observation Time": time_slot,
            "Occupancy Status": occupancy_status,
            "Lights Status": lights_status,
            "Fans Status": fans_status,
            "Number of Lights": specs["lights"],
            "Number of Fans": specs["fans"],
            "Wattage per Light": specs["light_wattage"],
            "Wattage per Fan": specs["fan_wattage"],
            "Duration (Minutes)": duration,
            "Data Source": "SIMULATED DATA"
        })

    df = pd.DataFrame(records)
    # Sort chronologically
    df["dt_sort"] = pd.to_datetime(df["Observation Date"] + " " + df["Observation Time"])
    df = df.sort_values(by="dt_sort").drop(columns=["dt_sort"]).reset_index(drop=True)
    return df
