"""
Data utilities for file storage, CSV validation, and template generation.
"""
import os
import io
import pandas as pd
from typing import Tuple, Optional
import config

def ensure_data_directory() -> None:
    """Ensure data directory exists."""
    os.makedirs(config.DATA_DIR, exist_ok=True)

def get_empty_observations_dataframe() -> pd.DataFrame:
    """Return an empty DataFrame with the required schema."""
    return pd.DataFrame(columns=config.REQUIRED_COLUMNS)

def get_csv_template() -> str:
    """Generate a clean CSV template string containing the required columns and a sample row."""
    sample_data = {
        "Block Name": ["Academic Block A"],
        "Room Number": ["A-101"],
        "Room Type": ["Classroom"],
        "Observation Date": ["2026-11-20"],
        "Observation Time": ["14:30"],
        "Occupancy Status": ["Empty"],
        "Lights Status": ["ON"],
        "Fans Status": ["ON"],
        "Number of Lights": [6],
        "Number of Fans": [4],
        "Wattage per Light": [40],
        "Wattage per Fan": [75],
        "Duration (Minutes)": [60],
        "Data Source": ["TEMPLATE"]
    }
    df = pd.DataFrame(sample_data)
    return df.to_csv(index=False)

def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, str, Optional[pd.DataFrame]]:
    """
    Validates uploaded or created DataFrame against required columns and types.
    Handles missing values, strips string whitespaces, and standardizes data types.
    """
    if df is None or df.empty:
        return False, "The provided dataset is empty.", None

    # Check for missing required columns (excluding Data Source which can be imputed if missing)
    core_columns = [c for c in config.REQUIRED_COLUMNS if c != "Data Source"]
    missing_cols = [c for c in core_columns if c not in df.columns]
    if missing_cols:
        return False, f"Missing required columns: {', '.join(missing_cols)}", None

    df_cleaned = df.copy()

    # If Data Source is not present, mark as UPLOADED CSV
    if "Data Source" not in df_cleaned.columns:
        df_cleaned["Data Source"] = "UPLOADED CSV"
    else:
        df_cleaned["Data Source"] = df_cleaned["Data Source"].fillna("UPLOADED CSV")

    # Clean text columns
    text_cols = ["Block Name", "Room Number", "Room Type", "Occupancy Status", "Lights Status", "Fans Status", "Data Source"]
    for col in text_cols:
        df_cleaned[col] = df_cleaned[col].astype(str).str.strip()

    # Validate categorical domains
    valid_occupancy = {"occupied", "empty"}
    valid_switch = {"on", "off"}

    # Standardize casing for categorical values
    df_cleaned["Occupancy Status"] = df_cleaned["Occupancy Status"].str.capitalize()
    df_cleaned["Lights Status"] = df_cleaned["Lights Status"].str.upper()
    df_cleaned["Fans Status"] = df_cleaned["Fans Status"].str.upper()

    invalid_occ = df_cleaned[~df_cleaned["Occupancy Status"].str.lower().isin(valid_occupancy)]
    if not invalid_occ.empty:
        return False, f"Invalid values in 'Occupancy Status'. Expected 'Occupied' or 'Empty'. Found: {invalid_occ['Occupancy Status'].iloc[0]}", None

    invalid_lights = df_cleaned[~df_cleaned["Lights Status"].str.lower().isin(valid_switch)]
    if not invalid_lights.empty:
        return False, f"Invalid values in 'Lights Status'. Expected 'ON' or 'OFF'. Found: {invalid_lights['Lights Status'].iloc[0]}", None

    invalid_fans = df_cleaned[~df_cleaned["Fans Status"].str.lower().isin(valid_switch)]
    if not invalid_fans.empty:
        return False, f"Invalid values in 'Fans Status'. Expected 'ON' or 'OFF'. Found: {invalid_fans['Fans Status'].iloc[0]}", None

    # Numeric conversion & validation
    numeric_cols = ["Number of Lights", "Number of Fans", "Wattage per Light", "Wattage per Fan", "Duration (Minutes)"]
    for col in numeric_cols:
        df_cleaned[col] = pd.to_numeric(df_cleaned[col], errors="coerce")
        if df_cleaned[col].isna().any():
            return False, f"Non-numeric or missing values found in column '{col}'.", None
        if (df_cleaned[col] < 0).any():
            return False, f"Negative numbers found in column '{col}'.", None

    # Ensure valid Date and Time strings
    df_cleaned["Observation Date"] = df_cleaned["Observation Date"].astype(str).str.strip()
    df_cleaned["Observation Time"] = df_cleaned["Observation Time"].astype(str).str.strip()

    # Reorder according to config
    df_cleaned = df_cleaned[config.REQUIRED_COLUMNS]

    return True, "Dataset validated successfully.", df_cleaned

def save_observations_to_file(df: pd.DataFrame, filepath: str = config.OBSERVATIONS_CSV) -> bool:
    """Save observations DataFrame to disk."""
    try:
        ensure_data_directory()
        df.to_csv(filepath, index=False)
        return True
    except Exception as e:
        print(f"Error saving observations: {e}")
        return False

def load_observations_from_file(filepath: str = config.OBSERVATIONS_CSV) -> pd.DataFrame:
    """Load observations from file if exists, otherwise return empty DataFrame."""
    ensure_data_directory()
    if os.path.exists(filepath):
        try:
            df = pd.read_csv(filepath)
            valid, _, cleaned_df = validate_dataframe(df)
            if valid and cleaned_df is not None:
                return cleaned_df
        except Exception:
            pass
    return get_empty_observations_dataframe()
