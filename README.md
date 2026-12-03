# Campus Energy Waste Analyzer

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-3.1.1-150458?style=flat-square&logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-7.2.0-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Unit Tests](https://img.shields.io/badge/Unit%20Tests-29%20Passing-22C55E?style=flat-square)
![Analytics](https://img.shields.io/badge/Mode-Observational%20Audit%20Estimates-38BDF8?style=flat-square)

A Python and Streamlit data analytics and decision-support application designed to identify, quantify, prioritize, and reduce avoidable electricity wastage across college classrooms, laboratories, seminar halls, and administrative rooms caused by lighting banks and ceiling fans left **ON** when rooms are **Empty**.

> **Transparency Notice:** All energy (`kWh`), electricity cost (`₹`), carbon emission (`kg CO₂`), and projection figures computed by this application are **observational estimates** derived from recorded room audit logs (occupancy status, switch state, rated wattage, and duration)—not live IoT smart-meter telemetry. Every record carries a `Data Source` tag (`MANUAL ENTRY`, `UPLOADED CSV`, or `SIMULATED DATA`) so demonstration datasets are always distinguishable from verified audit observations.

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Key Features](#2-key-features)
- [3. System Architecture](#3-system-architecture)
- [4. Project Workflow](#4-project-workflow)
- [5. Technology Stack](#5-technology-stack)
- [6. Project Folder Structure](#6-project-folder-structure)
- [7. Installation and Setup (Windows)](#7-installation-and-setup-windows)
- [8. Application Screenshots](#8-application-screenshots)
- [9. Calculations and Methodology](#9-calculations-and-methodology)
- [10. How to Use](#10-how-to-use)
- [11. Results and Benefits](#11-results-and-benefits)
- [12. Limitations and Future Enhancements](#12-limitations-and-future-enhancements)
- [13. Additional Project Details](#13-additional-project-details)

---

## 1. Project Overview

### Introduction
Educational campuses operate dozens of classrooms, computer laboratories, engineering workshops, seminar halls, faculty offices, and library reading rooms. Significant electricity is wasted daily when lights and ceiling fans remain switched ON in unoccupied rooms—most notably during lecture transitions, lunch breaks (`12:30 – 14:00`), and after-hours (`post-17:30`).

### Problem Statement
Most colleges only meter electricity at the main campus incomer or building-block level and lack room-level IoT sub-meters or automated occupancy sensors. Without structured room-level audit analytics:
- Facility managers cannot pinpoint which specific rooms or time slots drive avoidable electricity waste.
- Maintenance teams lack an objective, multi-factor method to prioritize high-impact interventions.
- Ad-hoc paper checklists are unvalidated and difficult to convert into actionable cost, carbon, or management reports.

### Proposed Solution
**Campus Energy Waste Analyzer** provides a software-only, zero-hardware-cost analytics and decision-support platform. It ingests structured room audit logs via manual forms, schema-validated CSV uploads, or a built-in synthetic schedule generator, then computes double-count-free energy waste (`kWh`), financial loss (`₹`), carbon emissions (`kg CO₂`), multi-factor priority rankings, rule-based recommendations, academic-calendar savings projections, and downloadable A4 PDF audit reports.

### Project Objectives
1. Standardize and validate campus room energy audit collection (`MANUAL ENTRY`, `UPLOADED CSV`, and `SIMULATED DATA`).
2. Quantify wasted electricity (`kWh`), financial loss (`₹`), and carbon emissions (`kg CO₂`) strictly from unoccupied-room observations (`Occupancy == "Empty"` with `Lights == "ON"` or `Fans == "ON"`).
3. Provide an approachable **Welcome & Guided Tour** for beginners alongside direct sidebar access to all 12 analytical modules.
4. Support evidence-based campus sustainability decisions through priority scoring, configurable alerts, heatmaps, empirical risk predictions, savings simulations, and one-click PDF audit reporting.

### Target Users & Real-World Applications
- **Campus Facility & Maintenance Teams:** Identify chronic waste hotspots and schedule targeted switch-off rounds or timer/sensor retrofits.
- **College Administrators & Management:** Review estimated financial losses (`₹`), evaluate 24/240-day savings scenarios, and export PDF audit reports.
- **Student Sustainability Clubs & Energy Auditors:** Conduct structured walk-through audits, upload CSV logs, and track block/room progress on the Green Campus Leaderboard.

---

## 2. Key Features

The application includes a **Welcome & Guided Tour** homepage and **12 implemented modules** organized into four sidebar navigation groups (`Overview`, `Monitoring & Hotspots`, `Intelligence & Carbon`, and `Reports & Data`).

| Module | What It Does | How It Works | Why It Is Useful |
|---|---|---|---|
| **Welcome & Guided Tour** | Provides the executive landing page, 4 KPI cards, Demo Mode toggle, and an optional 5-stage progress tracker. | Computes live summary KPIs (`analysis.py`), tracks visited workflow stages in `st.session_state.workflow_progress`, and loads `simulated_energy_observations.csv` in memory for Demo Mode. | Helps first-time users explore the tool safely without overwriting saved disk data. |
| **1. Energy Analytics Dashboard** | Displays 6 campus KPIs, multi-criteria filters, and 7 interactive Plotly visualizations. | Filters observations by Date, Block, Room Type, and Room, then plots Room Waste, Top 5 Culprits, Room Type Share, Lights vs. Fans, Time-of-Day, Daily Trends, and an Active Waste Log. | Gives administrators an immediate visual breakdown of where and when waste occurs. |
| **2. Smart Room Monitoring** | Tracks the latest recorded audit status per room (`Potential Waste`, `Warning`, `Normal`) and supports observation updates. | `get_latest_room_monitoring_status()` evaluates each room's most recent audit and lookback history; authorized updates append new history rows. | Provides room-by-room operational visibility from audit logs without live IoT sensors. |
| **3. Smart Alert System** | Detects Repeated Waste, High Energy Waste (`kWh`), High Financial Loss (`₹`), Time-Period Hotspots, and Unusual Daily Spikes. | `sync_and_get_alerts()` evaluates 5 configurable thresholds (`config.ALERT_DEFAULTS`), deduplicates alerts, and persists resolution status in `data/alert_history.csv`. | Surfaces recurring or severe waste patterns for rapid follow-up. |
| **4. Campus Energy Heatmap** | Visualizes spatial (Block × Room) and temporal (Room × Time-of-Day) waste intensity. | `build_campus_heatmap_data()` and `build_room_time_heatmap_matrix()` color-code severity and mark sparse rooms as `Unknown`. | Makes campus-wide hotspot patterns easy to spot at a glance. |
| **5. Energy Waste Prediction** | Categorizes rooms into `High`, `Medium`, and `Low Risk` tiers and estimates 7-day waste trends. | Uses empirical room waste frequency, weekday/time hotspot matrices, and NumPy OLS linear regression (`np.polyfit`) only when `>= 5` distinct audit days exist. | Highlights likely high-risk rooms and time windows while disclosing statistical limits. |
| **6. Waste Priority Ranking** | Ranks all audited rooms on a transparent `0–100` Priority Score (`HIGH`, `MEDIUM`, `LOW`). | Normalizes Wasted kWh (`40%`), Cost (`25%`), Incident Count (`20%`), and Waste Duration (`15%`) via min-max scaling and generates plain-language reasons. | Ensures maintenance effort focuses on the highest-impact rooms first. |
| **7. Actionable Recommendations** | Generates prioritized hardware, behavioral, and scheduling interventions. | `generate_energy_recommendations()` evaluates 9 dynamic data-driven rules in `recommendations.py` based on observed waste patterns. | Translates raw numbers into concrete corrective actions. |
| **8. Energy Savings Simulator** | Models `0% – 100%` waste reduction targets with quick presets (`15%`, `35%`, `60%`, `100%`) and sensitivity curves. | `simulate_energy_savings()` extrapolates observed daily waste averages across `24` operational days/month and `240` active academic days/year. | Supports realistic budgeting and goal setting aligned with academic calendars. |
| **9. Carbon Footprint Calculator** | Estimates `kg CO₂` and `tonnes CO₂` emissions from wasted electricity and models reduction savings. | Multiplies wasted `kWh` by a configurable grid emission factor (default `0.82 kg CO₂/kWh`, CEA India baseline) with block/type/appliance breakdowns. | Connects electricity waste directly to institutional sustainability metrics. |
| **10. Green Campus Leaderboard** | Ranks rooms and blocks on a `0–100` Green Efficiency Score and tracks chronological improvement. | Combines Clean Rate (`45%`), Low Waste/Hour (`35%`), and Coverage (`20%`), marking sparse rooms as `Insufficient Data` to avoid small-sample bias. | Encourages healthy inter-block efficiency tracking without unfair small-sample rankings. |
| **11. PDF Audit Reports** | Generates downloadable multi-page A4 PDF audit reports in Full Campus or Room-Wise mode. | `generate_audit_pdf_report()` uses Matplotlib `PdfPages` to render KPIs, charts, priority tables, recommendations, savings, CO₂ estimates, formulas, and limitations. | Produces presentation-ready documentation for faculty and management reviews. |
| **12. Data Collection & Ingestion** | Handles manual audit entry, CSV template download, schema-validated CSV upload, synthetic data generation, and CSV export. | `validate_dataframe()` checks 14 required columns, standardizes categorical domains, validates non-negative numbers, and preserves `Data Source` tags. | Ensures clean, reliable audit data before any analytics run. |

---

## 3. System Architecture

```mermaid
flowchart TD
    U["User (Facility Manager / Auditor / Student)"] --> UI["Streamlit User Interface (app.py)"]

    UI --> MOD["Application Modules (Welcome + 12 Modules)"]
    subgraph MOD_GRP[" "]
        direction LR
        M1["Energy Analytics & Heatmap"]
        M2["Priority Ranking & Recommendations"]
        M3["Savings Simulator & Carbon Calculator"]
        M4["Room Monitoring, Alerts & Prediction"]
        M5["Leaderboard, PDF Reports & Data Ingestion"]
    end
    MOD --> MOD_GRP

    MOD_GRP --> PROC["Data Processing & Analytics Layer"]
    subgraph PROC_GRP[" "]
        direction LR
        P1["Schema Validation (utils/data_manager.py)"]
        P2["Pandas / NumPy Processing"]
        P3["Energy, Cost & Priority Engine (analysis.py)"]
        P4["Rules, Advanced Analytics & PdfPages (recommendations.py, utils/)"]
    end
    PROC --> PROC_GRP

    PROC_GRP --> DATA["Data & Persistence Layer (data/)"]
    subgraph DATA_GRP[" "]
        direction LR
        D1["CSV Uploads & Template (observation_template.csv)"]
        D2["Working Dataset (campus_energy_observations.csv)"]
        D3["Demo & Alert Data (simulated_energy_observations.csv, alert_history.csv)"]
    end
    DATA --> DATA_GRP

    PROC_GRP --> OUT["Outputs: Interactive Plotly Dashboards, Filtered CSVs & A4 PDF Reports"]
```

### Architecture Explanation
1. **Presentation Layer (`app.py`):** Renders the dark SaaS Streamlit interface, sidebar navigation, global electricity tariff selector, Demo Mode controls, and interactive Plotly charts.
2. **Application Modules:** Routes user interactions across the Welcome & Guided Tour and 12 specialized modules via `st.session_state.nav_mode`.
3. **Data Processing & Analytics Layer:**
   - `utils/data_manager.py` validates uploaded and stored CSVs against the 14-column schema in `config.py`.
   - `analysis.py` performs vectorized Pandas/NumPy waste detection, kWh/INR math, multi-factor priority scoring, and academic-calendar simulations.
   - `recommendations.py`, `utils/advanced_analytics.py`, and `utils/pdf_report.py` handle dynamic recommendations, monitoring, alerts, heatmaps, OLS trends, CO₂ estimates, leaderboard scoring, and A4 PDF generation.
4. **Data & Persistence Layer (`data/`):** Stores observations and alert resolution history locally in CSV files—no external database, cloud API, or live IoT hardware is required.

---

## 4. Project Workflow

```mermaid
flowchart TD
    A["Launch App (streamlit run app.py) & Open http://localhost:8501"] --> B["Welcome & Guided Tour"]
    B --> C{"Choose Data Source"}
    C -->|"Quick Demo"| D["Load Demo Mode (simulated_energy_observations.csv)"]
    C -->|"Field Audit"| E["Data Collection: Manual Entry or Validated CSV Upload"]
    D --> F["Explore Energy Analytics Dashboard (Filters & 7 Charts)"]
    E --> F
    F --> G["Identify Hotspots: Room Monitoring, Alerts, Heatmap & Priority Ranking"]
    G --> H["Review 9 Rule-Based Actionable Recommendations"]
    H --> I["Model Targets in Energy Savings Simulator (0% - 100%)"]
    I --> J["Inspect Carbon Footprint, Leaderboard & Export CSV / PDF Audit Report"]
```

---

## 5. Technology Stack

| Technology | Version (Verified) | Purpose in Project |
|---|---|---|
| **Python** | `3.10+` (`3.13`) | Core application logic, data validation, unit tests, and PDF generation. |
| **Streamlit** | `1.67.0` | Interactive web UI, sidebar navigation, forms, filters, KPIs, and session state. |
| **Pandas** | `3.1.1` | DataFrame ingestion, cleaning, groupby aggregations, filtering, and CSV export. |
| **NumPy** | `2.5.5` | Vectorized conditional calculations (`np.where`, `np.select`) and OLS linear fitting (`np.polyfit`). |
| **Plotly** | `7.2.0` | Interactive dark-themed bar charts, donut charts, heatmaps, line charts, and sensitivity curves. |
| **Matplotlib** | `3.11.2` | Static high-DPI charts and multi-page A4 PDF report rendering via `PdfPages`. |
| **CSV (Local Storage)** | Standard | Lightweight, portable persistence for observations, templates, and alert history. |

---

## 6. Project Folder Structure

```text
Campus-Energy-Waste-Analyzer/
├── .streamlit/
│   └── config.toml                        # Server config (localhost:8501, runOnSave) & dark theme
├── data/
│   ├── alert_history.csv                  # Persisted Smart Alert history & resolution states
│   ├── campus_energy_observations.csv     # Active working dataset
│   ├── observation_template.csv           # Standard 14-column CSV upload template
│   └── simulated_energy_observations.csv  # 150-row synthetic demo dataset
├── screenshots/
│   └── README.md                          # Checklist of application screenshots to capture
├── utils/
│   ├── __init__.py
│   ├── advanced_analytics.py              # Monitoring, Alerts, Heatmaps, Prediction, CO2, Leaderboard
│   ├── data_manager.py                    # CSV validation, schema enforcement & file I/O
│   └── pdf_report.py                      # Multi-page A4 PDF audit report builder (PdfPages)
├── analysis.py                            # Core kWh/INR waste, priority ranking & savings simulator
├── app.py                                 # Main Streamlit application & UI routing (13 views)
├── config.py                              # Schemas, room specs, tariff, CEA CO2 factor & glossary
├── data_generator.py                      # Synthetic academic-schedule observation generator
├── recommendations.py                     # 9-rule dynamic recommendation engine
├── requirements.txt                       # Python package dependencies
├── test_advanced_features.py              # Unit tests for monitoring, alerts, heatmap, CO2, PDF, leaderboard
├── test_analysis.py                       # Unit tests for core waste math, rankings & simulator
├── test_recommendations.py                # Unit tests for recommendation rules
├── Campus_Energy_Waste_Analyzer_Report.docx  # Editable 18-page academic project report
├── Campus_Energy_Waste_Analyzer_Report.pdf   # Exported 18-page academic project report PDF
└── README.md                              # Project documentation
```

---

## 7. Installation and Setup (Windows)

### 1. Prerequisites
- **Python 3.10 or higher** installed and added to `PATH`
- **Git** (if cloning from GitHub)
- **Windows PowerShell** and a modern web browser (Chrome or Edge)

### 2. Clone the Repository
```powershell
git clone <your-repository-url>
```

### 3. Open the Project Folder
```powershell
cd Campus-Energy-Waste-Analyzer
```

### 4. Create a Python Virtual Environment
```powershell
python -m venv venv
```

### 5. Activate the Environment in PowerShell
```powershell
.\venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)*

### 6. Install Dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### 7. Run the Streamlit Application
```powershell
streamlit run app.py
```

### 8. Open in Browser
Navigate to **`http://localhost:8501`** in your web browser.

---

## 8. Application Screenshots

> **Note:** Pre-captured screenshots are not yet stored in `screenshots/`. Capture these 8 views from `http://localhost:8501` and save them to `screenshots/` using the filenames below (see [`screenshots/README.md`](screenshots/README.md)) so they display automatically on GitHub:

1. **Welcome & Guided Tour** — `screenshots/01_welcome_guided_tour.png`
   *Dark SaaS hero banner, data-source disclosure badge, Demo Mode controls, 4 dynamic KPI cards, and 5-stage guided workflow.*
2. **Main Energy Analytics Dashboard** — `screenshots/02_main_dashboard.png`
   *6 executive KPIs, Date/Block/Room-Type/Room filters, and 7 interactive Plotly charts.*
3. **Smart Room Monitoring** — `screenshots/03_smart_room_monitoring.png`
   *Observation-based room status cards (`Potential Waste`, `Warning`, `Normal`) and searchable room table.*
4. **Smart Alert System** — `screenshots/04_smart_alerts.png`
   *Rule-based alert cards, configurable thresholds, and persistent resolution tracking.*
5. **Campus Energy Heatmap** — `screenshots/05_energy_heatmap.png`
   *Block × Room severity grid and Room × Time-of-Day waste intensity heatmap.*
6. **Energy Savings Simulator** — `screenshots/06_savings_simulator.png`
   *Interactive `0% – 100%` reduction slider, sensitivity curves, and 24/240-day academic projections.*
7. **Carbon Footprint Calculator** — `screenshots/07_carbon_footprint.png`
   *CEA-baseline CO₂ emission estimates (`0.82 kg CO₂/kWh`) with block and appliance breakdowns.*
8. **PDF Audit Report Generator** — `screenshots/08_pdf_audit_report.png`
   *Full Campus / Room-Wise PDF export controls and generated A4 report preview.*

---

## 9. Calculations and Methodology

All formulas are implemented transparently in `analysis.py`, `utils/advanced_analytics.py`, and `config.py`:

- **Connected Load (Watts):**
  $$\text{Light Power (W)} = N_{\text{lights}} \times W_{\text{light}}, \quad \text{Fan Power (W)} = N_{\text{fans}} \times W_{\text{fan}}$$
- **Waste Condition:**
  Flagged exclusively when `Occupancy Status == "Empty"` **and** (`Lights Status == "ON"` **or** `Fans Status == "ON"`). Occupied intervals strictly evaluate to `0.0 kWh` waste.
- **Estimated Wasted Energy (kWh):**
  $$\text{Wasted Energy (kWh)} = \frac{\text{Wasted Power (W)} \times \text{Duration (Minutes)}}{60 \times 1000}$$
- **Estimated Electricity Cost (₹):**
  $$\text{Wasted Cost (₹)} = \text{Wasted Energy (kWh)} \times \text{Tariff (₹/kWh)} \quad (\text{default } ₹8.50/\text{kWh})$$
- **Estimated Carbon Emissions ($\text{kg CO}_2$):**
  $$\text{CO}_2\text{ (kg)} = \text{Wasted Energy (kWh)} \times \text{Emission Factor} \quad (\text{default } 0.82\text{ kg CO}_2/\text{kWh, CEA India})$$
- **Waste Priority Score (`0–100`):**
  $$\text{Score} = 40\cdot\text{Norm}(\text{kWh}) + 25\cdot\text{Norm}(\text{Cost}) + 20\cdot\text{Norm}(\text{Incidents}) + 15\cdot\text{Norm}(\text{Duration})$$
  Rooms are categorized as `HIGH PRIORITY` (`>= 55`), `MEDIUM PRIORITY` (`25–54.9`), or `LOW PRIORITY` (`< 25`).
- **Energy Savings & Academic Projections:**
  $$\text{Saved kWh} = \text{Baseline kWh} \times \frac{\text{Reduction \%}}{100}$$
  Monthly projections assume **24 operational days/month**; annual projections assume **240 active academic days/year**.
- **Prediction Methodology:**
  Room risk tiers use empirical waste frequency and average waste per audit. The 7-day trend line uses NumPy OLS (`np.polyfit`) **only when `>= 5` distinct audit dates exist**.

### Data Provenance Distinction
- **Measured / Uploaded (`MANUAL ENTRY`, `UPLOADED CSV`):** Field-recorded observations entered by users or uploaded via validated CSVs.
- **Simulated (`SIMULATED DATA`):** Synthetic schedule records generated by `data_generator.py` for demonstration and testing.
- **Estimated:** All `kWh`, `₹`, `kg CO₂`, and projected savings values are calculated estimates, never live meter readings.

---

## 10. How to Use

1. **Start the application:** Run `streamlit run app.py` and open `http://localhost:8501`.
2. **Explore the Welcome page:** Review the 4 summary KPIs, data-source badge, and optional 5-stage Guided Workflow.
3. **Load or upload data:** Click **Load Demo Mode** to explore the 150-row simulated dataset safely, or open **Data Collection & Ingestion** to download the CSV template, log manual observations, or upload a validated CSV.
4. **Explore the dashboard:** Open **Energy Analytics Dashboard** and filter by Date, Block, Room Type, or Room.
5. **Identify high-priority waste:** Check **Waste Priority Ranking**, **Smart Room Monitoring**, and **Campus Energy Heatmap** to pinpoint critical rooms.
6. **Review alerts & recommendations:** Inspect **Smart Alert System** (and mark resolved alerts) and review **Actionable Recommendations**.
7. **Simulate savings:** Adjust the `0% – 100%` slider in **Energy Savings Simulator** (and customize the sidebar `Electricity Tariff (₹/kWh)`).
8. **Review carbon & export reports:** Open **Carbon Footprint Calculator**, **Green Campus Leaderboard**, and **PDF Audit Reports** to download CSVs or A4 PDFs.

---

## 11. Results and Benefits

- **Improved Energy Awareness:** Visualizes unoccupied-room lighting and fan waste across blocks and time slots.
- **Actionable Room Prioritization:** Replaces guesswork with a transparent `0–100` multi-factor Priority Score.
- **Targeted Monitoring & Alerts:** Tracks room status history and surfaces recurring or high-cost incidents.
- **Responsible Savings & Carbon Modeling:** Estimates potential `kWh`, `₹`, and `kg CO₂` reductions aligned with realistic 24/240-day academic calendars without claiming guaranteed outcomes.

---

## 12. Limitations and Future Enhancements

### Current Limitations
- **No Live IoT / Smart-Meter Telemetry:** Relies on periodic manual, CSV, or simulated audit logs rather than real-time hardware sensors.
- **Snapshot Granularity:** Unobserved hours between audit intervals are not measured.
- **Lighting & Fans Scope Only:** HVAC/air conditioners and heavy lab machinery are excluded from current calculations.
- **Empirical Predictions:** Risk tiers and 7-day OLS trends are statistical estimates, not machine-learning forecasts.

### Planned Future Enhancements
- Integration with MQTT/REST IoT smart plugs, PIR occupancy sensors, and sub-meters.
- Inclusion of HVAC/AC and specialized laboratory equipment profiles.
- Automated correlation with official college class timetables and automated scheduled email/PDF reports.

---

## 13. Additional Project Details

- **Data Accuracy & Assumptions:** Rated wattages default to `config.ROOM_DEFAULT_SPECS` (`30W–60W` lights, `70W–90W` fans) when custom wattages are not entered; default tariff is `₹8.50/kWh`; default emission factor is `0.82 kg CO₂/kWh` (CEA India baseline).
- **Privacy & Security Considerations:** All audit data and alert history are stored locally in CSV files (`data/`) with no external cloud transmission or personal student/staff PII required.
- **Testing & Validation:** Verified with **29 automated unit tests** across `test_analysis.py`, `test_recommendations.py`, and `test_advanced_features.py`:
  ```powershell
  .\venv\Scripts\python.exe -m unittest discover -s . -p "test_*.py"
  ```
- **Contribution Guidelines:** Fork the repository, create a feature branch, add unit tests for any analytical changes, verify `unittest discover` passes, and open a pull request.
- **License:** No license has been specified yet in this repository.
- **Author / Project Credits:** `[Author Name]` — `[Department]`, `[College Name]` (`[GitHub Profile / Email]`).
- **Acknowledgements:** Inspired by campus sustainability initiatives and powered by the open-source Python, Streamlit, Pandas, NumPy, Plotly, and Matplotlib ecosystems, using the Central Electricity Authority (CEA) India CO₂ baseline reference.
