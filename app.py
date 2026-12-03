"""
Campus Energy Waste Analyzer - Main Streamlit Application Entrypoint
Step 4: Energy Waste Analysis Dashboard & Data Management System
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime

import config
from utils.data_manager import (
    ensure_data_directory,
    validate_dataframe,
    save_observations_to_file,
    load_observations_from_file,
    get_csv_template,
    get_empty_observations_dataframe
)
from data_generator import generate_synthetic_observations
import analysis
import recommendations
from utils import advanced_analytics, pdf_report

# -------------------------------------------------------------
# Streamlit Page Setup
# -------------------------------------------------------------
st.set_page_config(
    page_title="Campus Energy Waste Analyzer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="auto"
)

# Custom Styling: Premium Dark SaaS Theme (Zenith-inspired)
st.markdown(
    """
    <style>
    /* Global Canvas & Typography */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: #111827 !important;
        color: #F9FAFB !important;
    }
    header[data-testid="stHeader"] {
        background-color: rgba(17, 24, 39, 0.85) !important;
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #1F2937;
    }
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1400px;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #F9FAFB !important;
        letter-spacing: -0.015em;
    }
    p, span, label, .stMarkdown, .stCaption {
        color: #F9FAFB;
    }
    [data-testid="stCaptionContainer"], .stCaption {
        color: #9CA3AF !important;
    }
    hr {
        border-color: #374151 !important;
    }

    /* Dark Navy Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #0B1220 !important;
        border-right: 1px solid #1F2937 !important;
    }
    @media (min-width: 769px) {
        section[data-testid="stSidebar"] {
            width: 268px !important;
            min-width: 268px !important;
            max-width: 268px !important;
        }
    }
    @media (max-width: 768px) {
        section[data-testid="stSidebar"] {
            width: 272px !important;
            max-width: 82vw !important;
        }
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 0.85rem !important;
        padding-bottom: 1rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.30rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        margin: 0 !important;
        line-height: 1.3 !important;
    }
    section[data-testid="stSidebar"] hr {
        margin: 0.65rem 0 !important;
        border-color: #1F2937 !important;
    }
    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        background: linear-gradient(135deg, rgba(34, 197, 94, 0.14) 0%, #0B1220 100%);
        border: 1px solid #283548;
        border-left: 4px solid #22C55E;
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 10px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    .sidebar-brand-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 8px;
        background: rgba(34, 197, 94, 0.16);
        border: 1px solid rgba(34, 197, 94, 0.45);
        color: #22C55E;
        font-size: 1.05rem;
        flex-shrink: 0;
    }
    .sidebar-brand-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #F9FAFB;
        line-height: 1.2;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .sidebar-brand-sub {
        font-size: 0.72rem;
        color: #9CA3AF;
        margin-top: 2px;
        line-height: 1.2;
    }
    .nav-group-label {
        display: block;
        font-size: 0.67rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: #94A3B8;
        margin: 14px 2px 6px 2px;
        padding: 4px 4px 5px 4px;
        border-bottom: 1px solid rgba(55, 65, 81, 0.55);
    }
    .nav-group-label.first-group {
        margin-top: 4px;
    }

    /* Sidebar Navigation Buttons (Uniform Icons, Compact & Responsive) */
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        border-radius: 8px !important;
        padding: 0 10px !important;
        height: 36px !important;
        min-height: 36px !important;
        font-size: 0.83rem !important;
        line-height: 1.25 !important;
        transition: all 0.15s ease-in-out !important;
        margin: 0 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button [data-testid="stIconMaterial"] {
        font-size: 1.02rem !important;
        width: 20px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        margin-right: 6px !important;
        flex-shrink: 0 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button p {
        font-size: 0.83rem !important;
        line-height: 1.25 !important;
        text-align: left !important;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        margin: 0 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] {
        background: rgba(34, 197, 94, 0.14) !important;
        color: #F9FAFB !important;
        border: 1px solid rgba(34, 197, 94, 0.42) !important;
        border-left: 3.5px solid #22C55E !important;
        font-weight: 600 !important;
        box-shadow: 0 2px 8px rgba(34, 197, 94, 0.12) !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] [data-testid="stIconMaterial"] {
        color: #4ADE80 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"] {
        background-color: transparent !important;
        color: #9CA3AF !important;
        border: 1px solid transparent !important;
        font-weight: 500 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]:hover {
        background-color: rgba(31, 41, 55, 0.85) !important;
        color: #F9FAFB !important;
        border-color: #374151 !important;
    }
    .sidebar-section-card {
        background-color: rgba(31, 41, 55, 0.55);
        border: 1px solid #283548;
        border-radius: 10px;
        padding: 10px 12px 8px 12px;
        margin-top: 4px;
        margin-bottom: 4px;
    }
    .sidebar-section-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 0.78rem;
        font-weight: 700;
        color: #F9FAFB;
        margin-bottom: 4px;
    }
    .sidebar-tariff-pill {
        background: rgba(34, 197, 94, 0.16);
        border: 1px solid rgba(34, 197, 94, 0.4);
        color: #4ADE80;
        font-size: 0.7rem;
        font-weight: 700;
        padding: 1px 7px;
        border-radius: 999px;
        font-variant-numeric: tabular-nums;
    }
    @media (max-height: 820px), (max-width: 768px) {
        section[data-testid="stSidebar"] .block-container {
            padding-top: 0.65rem !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
            padding: 0.24rem 0.55rem !important;
            min-height: 1.78rem !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button p {
            font-size: 0.79rem !important;
        }
        .nav-group-label {
            margin: 6px 2px 2px 2px;
        }
    }

    /* Welcome Banner & KPI Cards */
    .welcome-hero-banner {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-left: 4px solid #22C55E;
        border-radius: 14px;
        padding: 16px 22px;
        margin-bottom: 10px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
    }
    .welcome-hero-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
        margin-bottom: 6px;
    }
    .welcome-hero-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        color: #22C55E;
    }
    .welcome-hero-pill {
        font-size: 0.7rem;
        font-weight: 600;
        color: #9CA3AF;
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid #334155;
        border-radius: 999px;
        padding: 3px 10px;
    }
    .welcome-hero-title {
        margin: 0 0 4px 0;
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #F9FAFB;
        line-height: 1.25;
    }
    .welcome-hero-sub {
        margin: 0;
        font-size: 0.88rem;
        color: #9CA3AF;
        line-height: 1.48;
        max-width: 920px;
    }
    .welcome-disclosure-strip {
        background: rgba(56, 189, 248, 0.08);
        border: 1px solid rgba(56, 189, 248, 0.24);
        border-radius: 8px;
        padding: 8px 14px;
        font-size: 0.81rem;
        color: #CBD5E1;
        line-height: 1.4;
        margin-bottom: 10px;
    }
    .welcome-kpi-card {
        background: linear-gradient(180deg, #1F2937 0%, #172030 100%);
        border: 1px solid #374151;
        border-radius: 12px;
        padding: 16px 18px;
        min-height: 142px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
        margin-bottom: 10px;
        transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
    }
    .welcome-kpi-card:hover {
        transform: translateY(-2px);
        border-color: rgba(249, 250, 251, 0.28) !important;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.34);
    }
    .welcome-kpi-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        margin-bottom: 8px;
    }
    .welcome-kpi-label {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9CA3AF;
        line-height: 1.3;
    }
    .welcome-kpi-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 9px;
        font-size: 1rem;
        flex-shrink: 0;
    }
    .welcome-kpi-value {
        font-size: 1.72rem;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.01em;
        color: #F9FAFB;
        line-height: 1.2;
        margin: 2px 0;
    }
    .welcome-kpi-sub {
        font-size: 0.77rem;
        margin-top: 6px;
        font-weight: 600;
        line-height: 1.3;
    }

    /* Guided Workflow Stepper & Stage Cards */
    .workflow-header-card {
        background: linear-gradient(135deg, #1A2332 0%, #111827 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }
    .workflow-stepper-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-top: 10px;
        flex-wrap: wrap;
    }
    .workflow-step-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        flex: 1 1 130px;
        justify-content: center;
    }
    .workflow-step-chip.done {
        background: rgba(34, 197, 94, 0.14);
        border: 1px solid rgba(34, 197, 94, 0.40);
        color: #4ADE80;
    }
    .workflow-step-chip.current {
        background: rgba(56, 189, 248, 0.15);
        border: 1px solid rgba(56, 189, 248, 0.50);
        color: #38BDF8;
    }
    .workflow-step-chip.pending {
        background: rgba(31, 41, 55, 0.7);
        border: 1px solid #374151;
        color: #9CA3AF;
    }
    .workflow-stage-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        flex-shrink: 0;
    }
    .workflow-stage-badge.done {
        background: rgba(34, 197, 94, 0.20);
        border: 1px solid rgba(34, 197, 94, 0.50);
        color: #4ADE80;
    }
    .workflow-stage-badge.current {
        background: rgba(56, 189, 248, 0.20);
        border: 1px solid rgba(56, 189, 248, 0.55);
        color: #38BDF8;
    }
    .workflow-stage-badge.pending {
        background: rgba(55, 65, 81, 0.55);
        border: 1px solid #4B5563;
        color: #9CA3AF;
    }
    .workflow-state-pill {
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.02em;
    }
    .workflow-state-pill.done {
        background: rgba(34, 197, 94, 0.16);
        color: #4ADE80;
        border: 1px solid rgba(34, 197, 94, 0.35);
    }
    .workflow-state-pill.current {
        background: rgba(56, 189, 248, 0.16);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.40);
    }
    .workflow-state-pill.pending {
        background: rgba(156, 163, 175, 0.12);
        color: #9CA3AF;
        border: 1px solid rgba(156, 163, 175, 0.25);
    }

    /* Modern Rounded KPI Metric Cards (Consistent Across All 12 Modules) */
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, #1F2937 0%, #172030 100%) !important;
        border: 1px solid #374151 !important;
        border-top: 3px solid #22C55E !important;
        border-radius: 12px !important;
        padding: 14px 16px !important;
        min-height: 108px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
        transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: rgba(34, 197, 94, 0.55) !important;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.32);
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.62rem !important;
        font-weight: 700 !important;
        font-variant-numeric: tabular-nums;
        color: #F9FAFB !important;
        letter-spacing: -0.01em;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.74rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9CA3AF !important;
    }
    div[data-testid="stMetricDelta"] {
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }

    /* Main Content Buttons, Inputs, Selectboxes, Sliders, Uploaders, Tabs, Expanders & Alerts */
    div[data-testid="stWidgetLabel"] label,
    div[data-testid="stWidgetLabel"] p {
        color: #E5E7EB !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
    }

    [data-testid="stMain"] div[data-testid="stButton"] > button,
    [data-testid="stMain"] div[data-testid="stDownloadButton"] > button,
    [data-testid="stFormSubmitButton"] > button {
        transition: all 0.16s ease-in-out !important;
        border-radius: 9px !important;
        padding: 0.45rem 0.95rem !important;
        font-size: 0.88rem !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button:focus-visible,
    [data-testid="stMain"] div[data-testid="stDownloadButton"] > button:focus-visible,
    [data-testid="stFormSubmitButton"] > button:focus-visible {
        outline: 2px solid rgba(34, 197, 94, 0.65) !important;
        outline-offset: 2px !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="primary"],
    [data-testid="stMain"] div[data-testid="stDownloadButton"] > button,
    [data-testid="stFormSubmitButton"] > button {
        background-color: #22C55E !important;
        color: #0B1220 !important;
        border: 1px solid #22C55E !important;
        font-weight: 700 !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="primary"]:hover,
    [data-testid="stMain"] div[data-testid="stDownloadButton"] > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        background-color: #16A34A !important;
        border-color: #16A34A !important;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(34, 197, 94, 0.28) !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="secondary"] {
        background-color: #1F2937 !important;
        color: #F9FAFB !important;
        border: 1px solid #374151 !important;
        font-weight: 600 !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="secondary"]:hover {
        border-color: #38BDF8 !important;
        color: #38BDF8 !important;
        background-color: rgba(56, 189, 248, 0.10) !important;
        transform: translateY(-1px);
    }

    /* Text Inputs, Search Fields, Number Inputs, Date Pickers & Dropdowns */
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="base-input"] {
        background-color: #161F2E !important;
        border: 1px solid #374151 !important;
        color: #F9FAFB !important;
        border-radius: 9px !important;
        transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
    }
    div[data-baseweb="select"] > div:hover,
    div[data-baseweb="input"] > div:hover,
    div[data-baseweb="base-input"]:hover {
        border-color: #4B5563 !important;
    }
    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="base-input"]:focus-within {
        border-color: #22C55E !important;
        box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.22) !important;
    }
    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    div[data-baseweb="textarea"] textarea {
        color: #F9FAFB !important;
    }
    div[data-baseweb="input"] input::placeholder,
    div[data-baseweb="base-input"] input::placeholder,
    div[data-baseweb="textarea"] textarea::placeholder {
        color: #9CA3AF !important;
        opacity: 0.85 !important;
    }
    ul[data-baseweb="menu"] {
        background-color: #1F2937 !important;
        border: 1px solid #374151 !important;
        border-radius: 10px !important;
    }
    ul[data-baseweb="menu"] li:hover {
        background-color: rgba(34, 197, 94, 0.14) !important;
    }
    span[data-baseweb="tag"] {
        background-color: rgba(34, 197, 94, 0.18) !important;
        border: 1px solid rgba(34, 197, 94, 0.40) !important;
        color: #4ADE80 !important;
        border-radius: 6px !important;
    }

    /* Sliders */
    div[data-testid="stSlider"] [role="slider"] {
        background-color: #22C55E !important;
        border: 2px solid #F9FAFB !important;
        box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.22) !important;
    }
    div[data-testid="stSlider"] [data-testid="stTickBar"] {
        color: #9CA3AF !important;
    }

    /* File Uploader */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #161F2E !important;
        border: 1.5px dashed #4B5563 !important;
        border-radius: 12px !important;
        padding: 14px !important;
        transition: border-color 0.16s ease, background-color 0.16s ease !important;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #22C55E !important;
        background-color: rgba(34, 197, 94, 0.06) !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background-color: #1F2937 !important;
        color: #F9FAFB !important;
        border: 1px solid #374151 !important;
        border-radius: 8px !important;
    }
    [data-testid="stFileUploaderDropzone"] button:hover {
        border-color: #22C55E !important;
        color: #4ADE80 !important;
    }

    /* Expanders & Tabs */
    div[data-testid="stExpander"] {
        background-color: #1F2937 !important;
        border: 1px solid #374151 !important;
        border-radius: 12px !important;
        transition: border-color 0.15s ease !important;
    }
    div[data-testid="stExpander"]:hover {
        border-color: #4B5563 !important;
    }
    div[data-testid="stExpander"] summary {
        color: #F9FAFB !important;
        font-weight: 600 !important;
    }
    div[data-baseweb="tab-list"] {
        gap: 6px !important;
        border-bottom: 1px solid #374151 !important;
        margin-bottom: 10px !important;
    }
    button[data-baseweb="tab"] {
        color: #9CA3AF !important;
        font-weight: 600 !important;
        border-radius: 8px 8px 0 0 !important;
        padding: 8px 14px !important;
        transition: color 0.15s ease, background-color 0.15s ease !important;
    }
    button[data-baseweb="tab"]:hover {
        color: #F9FAFB !important;
        background-color: rgba(55, 65, 81, 0.35) !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #22C55E !important;
        border-bottom-color: #22C55E !important;
        background-color: rgba(34, 197, 94, 0.08) !important;
    }

    /* Success, Warning, Error & Info Alerts */
    div[data-testid="stAlert"] {
        border-radius: 10px !important;
        border: 1px solid #374151 !important;
        padding: 10px 14px !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
        background-color: rgba(34, 197, 94, 0.12) !important;
        border-color: rgba(34, 197, 94, 0.38) !important;
        border-left: 4px solid #22C55E !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {
        background-color: rgba(245, 158, 11, 0.12) !important;
        border-color: rgba(245, 158, 11, 0.38) !important;
        border-left: 4px solid #F59E0B !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {
        background-color: rgba(239, 68, 68, 0.12) !important;
        border-color: rgba(239, 68, 68, 0.40) !important;
        border-left: 4px solid #EF4444 !important;
    }
    div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {
        background-color: rgba(56, 189, 248, 0.10) !important;
        border-color: rgba(56, 189, 248, 0.35) !important;
        border-left: 4px solid #38BDF8 !important;
    }
    div[data-testid="stSpinner"] > div {
        color: #22C55E !important;
        font-weight: 600 !important;
    }
    div[data-testid="stToast"] {
        background-color: #1F2937 !important;
        border: 1px solid #22C55E !important;
        border-radius: 10px !important;
        color: #F9FAFB !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35) !important;
    }
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: #0B1220;
    }
    ::-webkit-scrollbar-thumb {
        background: #374151;
        border-radius: 999px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #4B5563;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #374151 !important;
        border-radius: 12px !important;
        background-color: #1F2937 !important;
    }

    /* Charts & Data Tables (Dark SaaS Framing) */
    div[data-testid="stPlotlyChart"] {
        background: linear-gradient(180deg, #1F2937 0%, #172030 100%) !important;
        border: 1px solid #374151 !important;
        border-radius: 12px !important;
        padding: 10px 12px 4px 12px !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
        margin-bottom: 12px !important;
    }
    div[data-testid="stDataFrame"] {
        background-color: #1F2937 !important;
        border: 1px solid #374151 !important;
        border-radius: 12px !important;
        padding: 6px !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.20);
        overflow: hidden;
    }
    div[data-testid="stTable"] {
        background-color: #1F2937 !important;
        border: 1px solid #374151 !important;
        border-radius: 12px !important;
        overflow: hidden;
    }
    div[data-testid="stTable"] th {
        background-color: #111827 !important;
        color: #D1D5DB !important;
        font-weight: 700 !important;
        border-bottom: 1px solid #374151 !important;
    }
    div[data-testid="stTable"] td {
        color: #F9FAFB !important;
        border-bottom: 1px solid rgba(55, 65, 81, 0.55) !important;
    }

    /* Data Source Badges (Dark Mode) */
    .badge-simulated {
        display: inline-block;
        background-color: rgba(245, 158, 11, 0.14);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.40);
        padding: 6px 12px;
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
    }
    .badge-real {
        display: inline-block;
        background-color: rgba(34, 197, 94, 0.14);
        color: #4ADE80;
        border: 1px solid rgba(34, 197, 94, 0.40);
        padding: 6px 12px;
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
    }

    /* Overflow Prevention & Responsive Breakpoints (Desktop / Laptop / Tablet / Mobile) */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        max-width: 100vw;
        overflow-x: hidden;
    }
    div[data-testid="stPlotlyChart"],
    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        max-width: 100% !important;
        overflow-x: auto !important;
    }

    /* Laptop (<= 1280px) */
    @media (max-width: 1280px) {
        [data-testid="stMain"] .block-container {
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.48rem !important;
        }
        .welcome-kpi-value {
            font-size: 1.54rem;
        }
    }

    /* Tablet (<= 1024px) */
    @media (max-width: 1024px) {
        [data-testid="stMain"] div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
            gap: 0.75rem !important;
        }
        .welcome-kpi-card {
            min-height: 126px;
        }
        .workflow-step-chip {
            flex: 1 1 115px;
        }
    }

    /* Smaller Screens / Mobile (<= 768px) */
    @media (max-width: 768px) {
        [data-testid="stMain"] .block-container {
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
            padding-top: 1rem !important;
        }
        .welcome-hero-banner {
            padding: 14px 16px;
        }
        .welcome-hero-title {
            font-size: 1.38rem;
        }
        .welcome-kpi-value {
            font-size: 1.42rem;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.32rem !important;
        }
    }
    @media (max-width: 640px) {
        [data-testid="stMain"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            min-width: 100% !important;
            flex: 1 1 100% !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True
)

ensure_data_directory()

# Initialize Session State
if "observations_df" not in st.session_state:
    saved_df = load_observations_from_file()
    if not saved_df.empty:
        st.session_state.observations_df = saved_df
    else:
        # Pre-seed with sample simulated data on first load for instant insight exploration
        init_sim_df = generate_synthetic_observations(num_records=120, seed=42)
        st.session_state.observations_df = init_sim_df
        save_observations_to_file(init_sim_df)

if "tariff_rate" not in st.session_state:
    st.session_state.tariff_rate = config.DEFAULT_ELECTRICITY_TARIFF_INR

if "demo_mode_active" not in st.session_state:
    st.session_state.demo_mode_active = False

if "nav_mode" not in st.session_state:
    st.session_state.nav_mode = "🏠 Welcome & Guided Tour"

if "workflow_progress" not in st.session_state:
    st.session_state.workflow_progress = {
        "data_ready": not st.session_state.observations_df.empty,
        "analytics_viewed": False,
        "rankings_viewed": False,
        "recommendations_viewed": False,
        "simulator_viewed": False
    }


def _navigate_to(target_module: str) -> None:
    """Callback to switch active sidebar navigation module cleanly."""
    st.session_state.nav_mode = target_module


def _load_demo_dataset() -> None:
    """Load simulated_energy_observations.csv into session state without overwriting saved disk data."""
    demo_df = load_observations_from_file(config.SAMPLE_SIMULATED_CSV)
    if demo_df.empty:
        demo_df = generate_synthetic_observations(num_records=150, days=30, seed=42)
    st.session_state.observations_df = demo_df
    st.session_state.demo_mode_active = True
    st.session_state.workflow_progress["data_ready"] = True


def _restore_saved_dataset() -> None:
    """Restore saved working dataset from disk and exit Demo Mode."""
    saved_df = load_observations_from_file(config.OBSERVATIONS_CSV)
    st.session_state.observations_df = saved_df
    st.session_state.demo_mode_active = False
    st.session_state.workflow_progress["data_ready"] = not saved_df.empty


def _render_page_header(eyebrow: str, title: str, subtitle: str, accent: str = "#22C55E") -> None:
    """Render a consistent dark SaaS hero header with live data-source badge across feature modules."""
    df_cur = st.session_state.get("observations_df")
    total_recs = len(df_cur) if df_cur is not None else 0
    sim_recs = int((df_cur["Data Source"] == "SIMULATED DATA").sum()) if total_recs > 0 and "Data Source" in df_cur.columns else 0
    real_recs = total_recs - sim_recs

    if st.session_state.get("demo_mode_active", False):
        pill_bg, pill_border, pill_fg, pill_txt = "rgba(245, 158, 11, 0.14)", "rgba(245, 158, 11, 0.42)", "#FBBF24", f"🎮 Demo Mode ({total_recs} Simulated)"
    elif total_recs == 0:
        pill_bg, pill_border, pill_fg, pill_txt = "rgba(156, 163, 175, 0.12)", "rgba(156, 163, 175, 0.35)", "#9CA3AF", "⚠️ No Dataset Loaded"
    elif sim_recs > 0 and real_recs == 0:
        pill_bg, pill_border, pill_fg, pill_txt = "rgba(245, 158, 11, 0.14)", "rgba(245, 158, 11, 0.42)", "#FBBF24", f"⚠️ Simulated Data ({total_recs})"
    elif sim_recs > 0 and real_recs > 0:
        pill_bg, pill_border, pill_fg, pill_txt = "rgba(56, 189, 248, 0.14)", "rgba(56, 189, 248, 0.40)", "#38BDF8", f"ℹ️ Hybrid ({real_recs} Real / {sim_recs} Sim)"
    else:
        pill_bg, pill_border, pill_fg, pill_txt = "rgba(34, 197, 94, 0.14)", "rgba(34, 197, 94, 0.40)", "#4ADE80", f"✅ Verified Audit Data ({real_recs})"

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
            border: 1px solid #334155;
            border-left: 4px solid {accent};
            border-radius: 14px;
            padding: 16px 22px;
            margin-bottom: 14px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
        ">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:5px;">
                <span style="font-size: 0.72rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; color: {accent};">
                    {eyebrow}
                </span>
                <span style="background:{pill_bg}; border:1px solid {pill_border}; color:{pill_fg}; font-size:0.72rem; font-weight:700; padding:3px 10px; border-radius:999px;">
                    {pill_txt}
                </span>
            </div>
            <h1 style="margin: 0 0 5px 0; font-size: 1.62rem; font-weight: 700; letter-spacing: -0.02em; color: #F9FAFB; line-height: 1.25;">{title}</h1>
            <p style="margin: 0; font-size: 0.89rem; color: #9CA3AF; line-height: 1.48;">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def _render_empty_state(title: str, description: str, key_prefix: str) -> None:
    """Render a consistent dark SaaS empty state with quick Demo Mode and Data Collection actions."""
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(180deg, #1F2937 0%, #161F2E 100%);
            border: 1px dashed #4B5563;
            border-radius: 12px;
            padding: 24px 22px;
            text-align: center;
            margin: 12px 0 14px 0;
        ">
            <div style="font-size: 1.6rem; margin-bottom: 6px;">📭</div>
            <div style="font-size: 1.02rem; font-weight: 700; color: #F9FAFB; margin-bottom: 4px;">{title}</div>
            <div style="font-size: 0.86rem; color: #9CA3AF; max-width: 560px; margin: 0 auto; line-height: 1.45;">{description}</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    e_col1, e_col2, e_col3, e_col4 = st.columns([1, 1.3, 1.3, 1])
    with e_col2:
        st.button(
            "🎮 Load Demo Mode",
            key=f"empty_demo_{key_prefix}",
            on_click=_load_demo_dataset,
            type="primary",
            use_container_width=True,
        )
    with e_col3:
        st.button(
            "📥 Add / Upload Data",
            key=f"empty_data_{key_prefix}",
            on_click=_navigate_to,
            args=("📥 Data Collection & Ingestion",),
            use_container_width=True,
        )


def _style_fig(fig):
    """Apply unified dark SaaS Plotly styling with crisp typography, subtle grids, and green/blue/purple palette."""
    layout_kwargs = dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.45)",
        colorway=["#22C55E", "#38BDF8", "#8B5CF6", "#4ADE80", "#60A5FA", "#A78BFA"],
        font=dict(color="#F9FAFB", family="sans-serif", size=12),
        title_font=dict(color="#F9FAFB", size=14),
        legend=dict(
            bgcolor="rgba(15, 23, 42, 0.65)",
            bordercolor="#374151",
            borderwidth=1,
            font=dict(color="#D1D5DB", size=11),
        ),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#22C55E",
            font=dict(color="#F9FAFB", size=12, family="sans-serif"),
        ),
        margin=dict(t=48, l=18, r=18, b=20),
    )
    if not fig.layout.height:
        layout_kwargs["height"] = 370
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        gridcolor="rgba(55, 65, 81, 0.35)",
        gridwidth=1,
        zerolinecolor="#374151",
        tickfont=dict(color="#9CA3AF", size=11),
        title_font=dict(color="#D1D5DB", size=12),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="rgba(55, 65, 81, 0.35)",
        gridwidth=1,
        zerolinecolor="#374151",
        tickfont=dict(color="#9CA3AF", size=11),
        title_font=dict(color="#D1D5DB", size=12),
        automargin=True,
    )
    return fig


# Automatically update progress based on current dataset & visited module
if not st.session_state.observations_df.empty:
    st.session_state.workflow_progress["data_ready"] = True

_module_to_step = {
    "📊 Energy Analytics Dashboard": "analytics_viewed",
    "🎯 Waste Priority Ranking": "rankings_viewed",
    "💡 Actionable Recommendations": "recommendations_viewed",
    "💰 Energy Savings Simulator": "simulator_viewed"
}
if st.session_state.nav_mode in _module_to_step:
    st.session_state.workflow_progress[_module_to_step[st.session_state.nav_mode]] = True

# -------------------------------------------------------------
# Sidebar: Navigation, Filters, and Configurations
# -------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">⚡</div>
            <div>
                <div class="sidebar-brand-title">Campus Energy</div>
                <div class="sidebar-brand-sub">Waste &amp; Sustainability Analyzer</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    nav_groups = [
        ("Overview", [
            "🏠 Welcome & Guided Tour",
            "📊 Energy Analytics Dashboard",
        ]),
        ("Monitoring & Hotspots", [
            "🏢 Smart Room Monitoring",
            "🚨 Smart Alert System",
            "🗺️ Campus Energy Heatmap",
        ]),
        ("Intelligence & Carbon", [
            "🔮 Energy Waste Prediction",
            "🎯 Waste Priority Ranking",
            "💡 Actionable Recommendations",
            "💰 Energy Savings Simulator",
            "🌍 Carbon Footprint Calculator",
        ]),
        ("Reports & Data", [
            "🏆 Green Campus Leaderboard",
            "📄 PDF Audit Reports",
            "📥 Data Collection & Ingestion",
        ]),
    ]

    nav_icon_map = {
        "🏠 Welcome & Guided Tour": ":material/home:",
        "📊 Energy Analytics Dashboard": ":material/analytics:",
        "🏢 Smart Room Monitoring": ":material/meeting_room:",
        "🚨 Smart Alert System": ":material/notifications_active:",
        "🗺️ Campus Energy Heatmap": ":material/grid_view:",
        "🔮 Energy Waste Prediction": ":material/trending_up:",
        "🎯 Waste Priority Ranking": ":material/track_changes:",
        "💡 Actionable Recommendations": ":material/lightbulb:",
        "💰 Energy Savings Simulator": ":material/savings:",
        "🌍 Carbon Footprint Calculator": ":material/public:",
        "🏆 Green Campus Leaderboard": ":material/emoji_events:",
        "📄 PDF Audit Reports": ":material/picture_as_pdf:",
        "📥 Data Collection & Ingestion": ":material/upload_file:",
    }

    for g_idx, (group_title, group_items) in enumerate(nav_groups):
        grp_cls = "nav-group-label first-group" if g_idx == 0 else "nav-group-label"
        st.markdown(f'<div class="{grp_cls}">{group_title}</div>', unsafe_allow_html=True)
        for opt in group_items:
            is_active = (st.session_state.nav_mode == opt)
            display_label = opt.split(" ", 1)[1] if " " in opt else opt
            st.button(
                display_label,
                icon=nav_icon_map.get(opt),
                key=f"nav_btn_{opt}",
                on_click=_navigate_to,
                args=(opt,),
                type="primary" if is_active else "secondary",
                use_container_width=True,
                help=f"Open {display_label}"
            )

    nav_mode = st.session_state.nav_mode

    st.divider()
    completed_steps = sum(1 for v in st.session_state.workflow_progress.values() if v)
    total_steps = len(config.GUIDED_WORKFLOW_STEPS)
    st.caption(f"Guided Progress: **{completed_steps}/{total_steps}** stages explored")
    st.progress(completed_steps / total_steps)

    st.divider()

    # Tariff Configuration
    st.markdown(
        f"""
        <div class="sidebar-section-card">
            <div class="sidebar-section-header">
                <span>⚙️ Tariff Configuration</span>
                <span class="sidebar-tariff-pill">₹{float(st.session_state.tariff_rate):.2f}/kWh</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    tariff_input = st.number_input(
        "Electricity Tariff (₹ / kWh)",
        min_value=1.0,
        max_value=30.0,
        value=float(st.session_state.tariff_rate),
        step=0.25,
        help="Institutional electricity rate in Indian Rupees per kilowatt-hour."
    )
    st.session_state.tariff_rate = tariff_input

    # Analytical Assumption Badge
    with st.expander("ℹ️ Calculation Assumptions"):
        st.caption(
            "• **Estimations**: Values are based on observed durations & appliance wattage, not continuous meter feeds.\n"
            "• **Waste Condition**: Room is EMPTY while Lights or Fans remain ON.\n"
            f"• **Tariff Rate**: ₹{tariff_input:.2f} per kWh.\n"
            "• **Double Counting**: Avoided by calculating individual appliance power linearly."
        )

    st.divider()

    # Template Download in Sidebar
    template_csv = get_csv_template()
    st.download_button(
        label="📥 Download CSV Template",
        data=template_csv,
        file_name="campus_energy_observation_template.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Dataset wipe action
    if not st.session_state.observations_df.empty:
        if st.button("🗑️ Clear Working Dataset", type="secondary", use_container_width=True):
            st.session_state.observations_df = get_empty_observations_dataframe()
            save_observations_to_file(st.session_state.observations_df)
            st.rerun()

# =============================================================
# VIEW 0: WELCOME & GUIDED TOUR
# =============================================================
if nav_mode == "🏠 Welcome & Guided Tour":

    raw_df = st.session_state.observations_df
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum()) if total_recs > 0 else 0
    real_recs = total_recs - sim_recs

    # Compact Zenith-style Welcome Banner
    st.markdown(
        """
        <div class="welcome-hero-banner">
            <div class="welcome-hero-top">
                <span class="welcome-hero-eyebrow">Campus Sustainability &amp; Waste Intelligence</span>
                <span class="welcome-hero-pill">Observational Audit Estimates</span>
            </div>
            <h1 class="welcome-hero-title">⚡ Campus Energy Waste Analyzer</h1>
            <p class="welcome-hero-sub">
                Identify, quantify, and reduce electricity wastage across classrooms, laboratories, and common rooms
                by analyzing room occupancy audit logs alongside active lights and fans.
            </p>
        </div>
        <div class="welcome-disclosure-strip">
            ℹ️ <strong>Estimate Disclosure:</strong> All energy (<code>kWh</code>), cost (<code>₹</code>), and savings
            figures are estimates computed from recorded audit status and duration — not live IoT smart-meter telemetry.
        </div>
        """,
        unsafe_allow_html=True
    )

    # Data Source Disclosure & Quick Actions
    badge_col, ctrl_col1, ctrl_col2 = st.columns([2.2, 1, 1])
    with badge_col:
        if st.session_state.demo_mode_active:
            st.markdown(
                f'<div class="badge-simulated">🎮 DEMO MODE ACTIVE — Viewing {total_recs} SIMULATED DATA records (saved disk dataset preserved).</div>',
                unsafe_allow_html=True
            )
        elif total_recs == 0:
            st.warning("⚠️ No dataset loaded. Load Demo Mode or add observations in Data Collection.")
        elif sim_recs > 0 and real_recs == 0:
            st.markdown(
                f'<div class="badge-simulated">⚠️ SIMULATED DATA — {total_recs} synthetic audit records loaded.</div>',
                unsafe_allow_html=True
            )
        elif sim_recs > 0 and real_recs > 0:
            st.markdown(
                f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                f'<div class="badge-real">✅ VERIFIED AUDIT DATA — {real_recs} field-recorded / uploaded observations.</div>',
                unsafe_allow_html=True
            )

    with ctrl_col1:
        st.button(
            "🎮 Load Demo Mode",
            on_click=_load_demo_dataset,
            use_container_width=True,
            type="primary" if total_recs == 0 else "secondary",
            help="Loads data/simulated_energy_observations.csv in memory without overwriting your saved working dataset."
        )

    with ctrl_col2:
        if st.session_state.demo_mode_active:
            st.button(
                "↩️ Restore Saved Data",
                on_click=_restore_saved_dataset,
                use_container_width=True,
                help="Exit Demo Mode and reload your saved dataset from data/campus_energy_observations.csv."
            )
        else:
            st.button(
                "📥 Add / Upload Data",
                on_click=_navigate_to,
                args=("📥 Data Collection & Ingestion",),
                use_container_width=True,
                help="Go to Data Collection to enter manual observations or upload a CSV."
            )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 4 Modern Dashboard-Style KPI Cards (using actual existing calculations)
    welcome_summary = analysis.calculate_overall_waste_summary(
        raw_df, tariff_inr_per_kwh=st.session_state.tariff_rate
    )
    welcome_sim = analysis.simulate_energy_savings(
        raw_df, reduction_percentage=35.0, tariff_inr_per_kwh=st.session_state.tariff_rate
    )

    kpi_cards = [
        {
            "icon": "⚡",
            "label": "Total Energy Wasted (kWh)",
            "value": f"{welcome_summary['total_wasted_kwh']:.2f} kWh",
            "sub": f"Est. across {welcome_summary['total_observations']} recorded audits",
            "accent": "#22C55E",
            "icon_bg": "rgba(34, 197, 94, 0.14)",
            "icon_border": "rgba(34, 197, 94, 0.35)",
        },
        {
            "icon": "💰",
            "label": "Estimated Electricity Cost (₹)",
            "value": f"₹{welcome_summary['total_wasted_cost_inr']:,.2f}",
            "sub": f"At tariff ₹{st.session_state.tariff_rate:.2f} / kWh",
            "accent": "#38BDF8",
            "icon_bg": "rgba(56, 189, 248, 0.14)",
            "icon_border": "rgba(56, 189, 248, 0.35)",
        },
        {
            "icon": "🚨",
            "label": "Total Waste Incidents",
            "value": f"{welcome_summary['total_waste_incidents']}",
            "sub": f"{welcome_summary['waste_incident_rate_pct']:.1f}% of audited intervals",
            "accent": "#F59E0B",
            "icon_bg": "rgba(245, 158, 11, 0.14)",
            "icon_border": "rgba(245, 158, 11, 0.35)",
        },
        {
            "icon": "🌱",
            "label": "Potential Energy Savings",
            "value": f"{welcome_sim['saved_kwh']:.2f} kWh",
            "sub": f"Est. ₹{welcome_sim['saved_cost_inr']:,.2f} at 35% reduction",
            "accent": "#8B5CF6",
            "icon_bg": "rgba(139, 92, 246, 0.14)",
            "icon_border": "rgba(139, 92, 246, 0.35)",
        },
    ]

    k_cols = st.columns(4)
    for idx_k, card in enumerate(kpi_cards):
        with k_cols[idx_k]:
            st.markdown(
                f"""
                <div class="welcome-kpi-card" style="border-top: 3px solid {card['accent']};">
                    <div>
                        <div class="welcome-kpi-header">
                            <span class="welcome-kpi-label">{card['label']}</span>
                            <span class="welcome-kpi-icon" style="background:{card['icon_bg']}; border:1px solid {card['icon_border']};">
                                {card['icon']}
                            </span>
                        </div>
                        <div class="welcome-kpi-value">{card['value']}</div>
                    </div>
                    <div class="welcome-kpi-sub" style="color:{card['accent']};">
                        {card['sub']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.divider()

    # Redesigned 5-Stage Guided Workflow (Optional, Beginner-Friendly)
    completed_count = sum(1 for v in st.session_state.workflow_progress.values() if v)
    total_stages = len(config.GUIDED_WORKFLOW_STEPS)
    progress_pct = int(round((completed_count / total_stages) * 100)) if total_stages > 0 else 0

    # Determine the first incomplete stage to highlight as "current"
    current_stage_key = None
    for s_item in config.GUIDED_WORKFLOW_STEPS:
        if not st.session_state.workflow_progress.get(s_item["key"], False):
            current_stage_key = s_item["key"]
            break

    stepper_chips_html = ""
    for idx_chip, s_chip in enumerate(config.GUIDED_WORKFLOW_STEPS, 1):
        c_key = s_chip["key"]
        if st.session_state.workflow_progress.get(c_key, False):
            c_cls, c_icon = "done", "✓"
        elif c_key == current_stage_key:
            c_cls, c_icon = "current", "▶"
        else:
            c_cls, c_icon = "pending", f"0{idx_chip}"
        short_name = s_chip["title"].split(" ", 1)[-1] if " " in s_chip["title"] else s_chip["title"]
        stepper_chips_html += (
            f"<span class='workflow-step-chip {c_cls}'>"
            f"<span>{c_icon}</span><span>{idx_chip}. {short_name}</span>"
            f"</span>"
        )

    st.markdown(
        f"""
        <div class="workflow-header-card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
                <div>
                    <div style="font-size:1.08rem; font-weight:700; color:#F9FAFB;">
                        🧭 5-Stage Guided Workflow <span style="font-size:0.78rem; font-weight:500; color:#9CA3AF;">(Optional)</span>
                    </div>
                    <div style="font-size:0.82rem; color:#9CA3AF; margin-top:2px;">
                        New here? Follow these 5 steps in order to go from raw audit logs to actionable savings — or jump to any module in the sidebar anytime.
                    </div>
                </div>
                <div style="text-align:right;">
                    <span style="background:rgba(34, 197, 94, 0.16); border:1px solid rgba(34, 197, 94, 0.4); color:#4ADE80; padding:4px 12px; border-radius:999px; font-size:0.78rem; font-weight:700; font-variant-numeric:tabular-nums;">
                        {completed_count} / {total_stages} Completed ({progress_pct}%)
                    </span>
                </div>
            </div>
            <div style="background:#0F172A; border-radius:999px; height:7px; margin-top:10px; overflow:hidden; border:1px solid #283548;">
                <div style="width:{progress_pct}%; height:100%; background:linear-gradient(90deg, #22C55E 0%, #4ADE80 100%); border-radius:999px; transition:width 0.3s ease;"></div>
            </div>
            <div class="workflow-stepper-row">
                {stepper_chips_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    for idx_s, step in enumerate(config.GUIDED_WORKFLOW_STEPS, 1):
        step_key = step["key"]
        is_done = st.session_state.workflow_progress.get(step_key, False)
        is_current = (not is_done) and (step_key == current_stage_key)

        if is_done:
            state_cls = "done"
            badge_text = "✓"
            pill_txt = "✅ Completed"
            action_label = "Revisit →"
            action_type = "secondary"
        elif is_current:
            state_cls = "current"
            badge_text = f"0{idx_s}"
            pill_txt = "▶ Next Step"
            action_label = "Continue →"
            action_type = "primary"
        else:
            state_cls = "pending"
            badge_text = f"0{idx_s}"
            pill_txt = "⏳ Pending"
            action_label = "Open →"
            action_type = "secondary"

        with st.container(border=True):
            s_col1, s_col2, s_col3 = st.columns([3.3, 1.05, 0.95])
            with s_col1:
                st.markdown(
                    f"<div style='display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:2px;'>"
                    f"<span class='workflow-stage-badge {state_cls}'>{badge_text}</span>"
                    f"<span style='font-weight:700; font-size:0.96rem; color:#F9FAFB;'>{step['title']}</span>"
                    f"<span class='workflow-state-pill {state_cls}'>{pill_txt}</span>"
                    f"</div>",
                    unsafe_allow_html=True
                )
                st.caption(step["description"])
            with s_col2:
                st.button(
                    action_label,
                    key=f"goto_{step_key}",
                    on_click=_navigate_to,
                    args=(step["module"],),
                    type=action_type,
                    use_container_width=True,
                    help=f"Open {step['module']} directly."
                )
            with s_col3:
                toggle_label = "Mark Pending" if is_done else "Mark Done"
                if st.button(toggle_label, key=f"toggle_{step_key}", use_container_width=True):
                    st.session_state.workflow_progress[step_key] = not is_done
                    st.rerun()

    st.divider()

    # Help & Technical Glossary
    st.markdown("### 📖 Help & Technical Glossary")
    with st.expander("Click to expand simple explanations of key energy & analytics terms", expanded=True):
        for item in config.GLOSSARY_TERMS:
            st.markdown(f"- **{item['term']}:** {item['definition']}")

    with st.expander("🚀 Quick Tips for New Users", expanded=False):
        st.markdown(
            """
            1. **Start Fast with Demo Mode:** Click **🎮 Load Demo Mode** above to explore realistic campus schedules without altering saved files.
            2. **Adjust Electricity Tariff:** Use the **⚙️ Tariff Configuration** box in the left sidebar to match your college's ₹/kWh rate.
            3. **Use Your Own Audit Data:** Go to **📥 Data Collection & Ingestion**, download the CSV template from the sidebar, fill in room audits, and upload it.
            4. **No Lock-In:** You never have to finish one step to use another — all modules are always unlocked in the sidebar.
            """
        )


# =============================================================
# VIEW: SMART ROOM MONITORING (OBSERVATION-BASED)
# =============================================================
elif nav_mode == "🏢 Smart Room Monitoring":

    _render_page_header(
        "Observation-Based Audit",
        "🏢 Smart Room Monitoring",
        "Inspect the latest recorded audit status for every monitored campus room. Highlights unoccupied rooms with lights or fans left ON while preserving full observation history.",
        accent="#22C55E"
    )
    st.info(
        "ℹ️ **Observation-Based Monitoring:** Statuses reflect the latest recorded audit observation per room "
        "(manual entry, uploaded CSV, or simulated sample) — **not** live IoT sensor telemetry."
    )

    raw_df = st.session_state.observations_df

    # Data Source Origin Banner
    if not raw_df.empty:
        total_recs = len(raw_df)
        sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
        real_recs = total_recs - sim_recs
        if sim_recs > 0 and real_recs == 0:
            st.markdown(
                '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Room statuses derived from synthetic audit records.</div>',
                unsafe_allow_html=True
            )
        elif sim_recs > 0 and real_recs > 0:
            st.markdown(
                f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<div class="badge-real">✅ VERIFIED AUDIT DATA — Room statuses derived from recorded field observations.</div>',
                unsafe_allow_html=True
            )
        st.write("")

    if raw_df.empty:
        st.warning("⚠️ No room observations available yet. Use the form below or Data Collection to add an observation.")
    else:
        monitoring_df = advanced_analytics.get_latest_room_monitoring_status(
            raw_df,
            tariff_inr_per_kwh=st.session_state.tariff_rate
        )

        # Summary KPIs
        total_monitored = len(monitoring_df)
        empty_rooms_count = int((monitoring_df["Occupancy Status"] == "Empty").sum())
        waste_rooms_count = int((monitoring_df["Monitoring Status"] == "🔴 Potential Waste").sum())
        warning_rooms_count = int((monitoring_df["Monitoring Status"] == "🟡 Warning").sum())
        normal_rooms_count = int((monitoring_df["Monitoring Status"] == "🟢 Normal").sum())

        st.markdown("### 📌 Latest Room Status Overview")
        m_k1, m_k2, m_k3, m_k4, m_k5 = st.columns(5)
        with m_k1:
            st.metric("Monitored Rooms", f"{total_monitored}", help="Unique rooms with at least one recorded observation")
        with m_k2:
            st.metric("Empty Rooms", f"{empty_rooms_count}", help="Rooms recorded as Empty in their latest observation")
        with m_k3:
            st.metric("🔴 Potential Waste", f"{waste_rooms_count}", delta="Empty + ON" if waste_rooms_count > 0 else "None", delta_color="inverse")
        with m_k4:
            st.metric("🟡 Warning", f"{warning_rooms_count}", help="Rooms with recurring waste history or unusual dark occupied status")
        with m_k5:
            st.metric("🟢 Normal", f"{normal_rooms_count}", help="Rooms with normal latest observation and low/no waste history")

        st.divider()

        # Filters & Search
        with st.expander("🔍 Filter & Search Monitored Rooms", expanded=True):
            rf_col1, rf_col2, rf_col3, rf_col4 = st.columns(4)
            with rf_col1:
                mon_blocks = ["All"] + sorted(list(monitoring_df["Block Name"].dropna().unique()))
                sel_mon_block = st.selectbox("Block", options=mon_blocks, key="mon_block")
            with rf_col2:
                mon_types = ["All"] + sorted(list(monitoring_df["Room Type"].dropna().unique()))
                sel_mon_type = st.selectbox("Room Type", options=mon_types, key="mon_type")
            with rf_col3:
                mon_rooms = ["All"] + sorted(list(monitoring_df["Room Number"].dropna().unique()))
                sel_mon_room = st.selectbox("Room Number", options=mon_rooms, key="mon_room")
            with rf_col4:
                mon_statuses = ["All", "🔴 Potential Waste", "🟡 Warning", "🟢 Normal"]
                sel_mon_status = st.selectbox("Status", options=mon_statuses, key="mon_status")

            search_query = st.text_input(
                "🔎 Search Room Table (by Room Number, Block, Room Type, or Data Source)",
                value="",
                placeholder="Type e.g. A-101, Lab, Workshop, MANUAL ENTRY...",
                key="mon_search"
            ).strip()

        filtered_mon = monitoring_df.copy()
        if sel_mon_block != "All":
            filtered_mon = filtered_mon[filtered_mon["Block Name"] == sel_mon_block]
        if sel_mon_type != "All":
            filtered_mon = filtered_mon[filtered_mon["Room Type"] == sel_mon_type]
        if sel_mon_room != "All":
            filtered_mon = filtered_mon[filtered_mon["Room Number"] == sel_mon_room]
        if sel_mon_status != "All":
            filtered_mon = filtered_mon[filtered_mon["Monitoring Status"] == sel_mon_status]
        if search_query:
            q = search_query.lower()
            mask = (
                filtered_mon["Room Number"].astype(str).str.lower().str.contains(q, na=False)
                | filtered_mon["Block Name"].astype(str).str.lower().str.contains(q, na=False)
                | filtered_mon["Room Type"].astype(str).str.lower().str.contains(q, na=False)
                | filtered_mon["Data Source"].astype(str).str.lower().str.contains(q, na=False)
            )
            filtered_mon = filtered_mon[mask]

        st.caption(f"Showing **{len(filtered_mon)}** of **{total_monitored}** monitored rooms.")

        if filtered_mon.empty:
            st.info("No monitored rooms match the selected filters or search query.")
        else:
            # Color-coded Room Status Cards Grid (3 columns)
            st.markdown("### 🏫 Room Status Cards")
            card_cols = st.columns(3)
            for idx, (_, row) in enumerate(filtered_mon.iterrows()):
                status_val = row["Monitoring Status"]
                if status_val == "🔴 Potential Waste":
                    border, pill_bg, pill_fg = "#EF4444", "rgba(239, 68, 68, 0.16)", "#FCA5A5"
                elif status_val == "🟡 Warning":
                    border, pill_bg, pill_fg = "#F59E0B", "rgba(245, 158, 11, 0.16)", "#FCD34D"
                else:
                    border, pill_bg, pill_fg = "#22C55E", "rgba(34, 197, 94, 0.16)", "#86EFAC"

                src_tag = "SIMULATED" if row["Data Source"] == "SIMULATED DATA" else row["Data Source"]
                with card_cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div style="
                            background-color: #1F2937;
                            border: 1px solid #374151;
                            border-left: 5px solid {border};
                            border-radius: 12px;
                            padding: 14px 16px;
                            margin-bottom: 12px;
                            color: #F9FAFB;
                            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
                        ">
                            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                                <strong style="font-size:1.0rem; color:#F9FAFB;">{row['Room Number']} — {row['Room Type']}</strong>
                                <span style="background:{pill_bg}; color:{pill_fg}; padding:2px 8px; border-radius:10px; font-size:0.72rem; font-weight:700; white-space:nowrap;">{status_val}</span>
                            </div>
                            <div style="font-size:0.80rem; color:#9CA3AF; margin-top:4px;">
                                <strong style="color:#D1D5DB;">Block:</strong> {row['Block Name']}
                            </div>
                            <div style="font-size:0.82rem; margin-top:8px; color:#E5E7EB;">
                                <strong>Occupancy:</strong> {row['Occupancy Status']} &nbsp;|&nbsp;
                                <strong>Lights:</strong> {row['Lights Status']} &nbsp;|&nbsp;
                                <strong>Fans:</strong> {row['Fans Status']}
                            </div>
                            <div style="font-size:0.76rem; margin-top:8px; color:#9CA3AF;">
                                <strong>Latest Audit:</strong> {row['Latest Date']} {row['Latest Time']} &nbsp;|&nbsp;
                                <strong>Source:</strong> {src_tag}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

            # Searchable & Highlighted Room Table
            st.markdown("### 📋 Searchable Room Monitoring Table")

            def _style_monitoring_row(r):
                st_val = r["Monitoring Status"]
                if st_val == "🔴 Potential Waste":
                    return ["background-color: rgba(239, 68, 68, 0.22); font-weight: 600;"] * len(r)
                elif st_val == "🟡 Warning":
                    return ["background-color: rgba(245, 158, 11, 0.18);"] * len(r)
                return ["background-color: rgba(34, 197, 94, 0.14);"] * len(r)

            styled_mon = filtered_mon.style.apply(_style_monitoring_row, axis=1).format({
                "Est. Latest Waste (kWh)": "{:.3f}",
                "Est. Latest Cost (INR)": "₹{:.2f}"
            })
            st.dataframe(styled_mon, use_container_width=True, height=380)

            mon_csv = filtered_mon.to_csv(index=False)
            st.download_button(
                label="📤 Export Room Monitoring Status as CSV",
                data=mon_csv,
                file_name="campus_room_monitoring_status.csv",
                mime="text/csv",
                use_container_width=True
            )

    st.divider()

    # Authorized Observation Update Form (Preserves Full History)
    with st.expander("✏️ Authorized Update: Record New Room Observation (Preserves History)", expanded=False):
        st.caption(
            "Appends a new timestamped observation record to update a room's latest status while keeping all historical records intact."
        )
        auth_role = st.selectbox(
            "Auditor Role *",
            options=["Viewer (Read-Only)", "Facility Auditor", "Faculty / Lab In-Charge", "Student Green Monitor"],
            index=0,
            key="mon_auth_role",
            help="Select an authorized auditor role to unlock observation submission."
        )

        if auth_role == "Viewer (Read-Only)":
            st.info("Select an authorized role (`Facility Auditor`, `Faculty / Lab In-Charge`, or `Student Green Monitor`) to add or update room observations.")
        else:
            with st.form("mon_update_form", clear_on_submit=False):
                u_c1, u_c2, u_c3 = st.columns(3)
                with u_c1:
                    u_block = st.selectbox("Block Name *", options=config.BLOCK_NAMES, key="mon_u_block")
                    existing_room_opts = sorted(list(raw_df["Room Number"].dropna().unique())) if not raw_df.empty else []
                    u_room = st.text_input(
                        "Room Number *",
                        value=existing_room_opts[0] if existing_room_opts else "A-101",
                        placeholder="e.g. A-101, ST-101"
                    ).strip().upper()
                    u_type = st.selectbox("Room Type *", options=config.ROOM_TYPES, key="mon_u_type")

                with u_c2:
                    u_date = st.date_input("Observation Date *", value=date.today(), key="mon_u_date")
                    u_time = st.time_input("Observation Time *", value=datetime.now().time().replace(second=0, microsecond=0), key="mon_u_time")
                    u_duration = st.number_input("Duration (Minutes) *", min_value=1, max_value=720, value=60, step=5, key="mon_u_dur")

                with u_c3:
                    u_occ = st.radio("Occupancy Status *", options=config.OCCUPANCY_STATUSES, horizontal=True, key="mon_u_occ")
                    u_lights = st.radio("Lights Status *", options=config.SWITCH_STATUSES, horizontal=True, key="mon_u_lights")
                    u_fans = st.radio("Fans Status *", options=config.SWITCH_STATUSES, horizontal=True, key="mon_u_fans")

                u_spec = config.ROOM_DEFAULT_SPECS.get(u_type, {"lights": 6, "fans": 4, "light_wattage": 40, "fan_wattage": 75})
                u_sc1, u_sc2, u_sc3, u_sc4 = st.columns(4)
                with u_sc1:
                    u_nl = st.number_input("Lights Count", min_value=0, max_value=100, value=u_spec["lights"], key="mon_u_nl")
                with u_sc2:
                    u_nf = st.number_input("Fans Count", min_value=0, max_value=50, value=u_spec["fans"], key="mon_u_nf")
                with u_sc3:
                    u_wl = st.number_input("Watt / Light (W)", min_value=1, max_value=500, value=u_spec["light_wattage"], key="mon_u_wl")
                with u_sc4:
                    u_wf = st.number_input("Watt / Fan (W)", min_value=1, max_value=500, value=u_spec["fan_wattage"], key="mon_u_wf")

                u_submitted = st.form_submit_button("✅ Record Room Observation Update", type="primary", use_container_width=True)

                if u_submitted:
                    if not u_room:
                        st.error("Validation Error: Room Number is required.")
                    else:
                        new_obs = {
                            "Block Name": u_block,
                            "Room Number": u_room,
                            "Room Type": u_type,
                            "Observation Date": u_date.strftime("%Y-%m-%d"),
                            "Observation Time": u_time.strftime("%H:%M"),
                            "Occupancy Status": u_occ,
                            "Lights Status": u_lights,
                            "Fans Status": u_fans,
                            "Number of Lights": int(u_nl),
                            "Number of Fans": int(u_nf),
                            "Wattage per Light": float(u_wl),
                            "Wattage per Fan": float(u_wf),
                            "Duration (Minutes)": int(u_duration),
                            "Data Source": "MANUAL ENTRY"
                        }
                        st.session_state.observations_df = pd.concat(
                            [st.session_state.observations_df, pd.DataFrame([new_obs])],
                            ignore_index=True
                        )
                        if not st.session_state.demo_mode_active:
                            save_observations_to_file(st.session_state.observations_df)
                            st.success(f"Recorded new observation for {u_room} by {auth_role}. History preserved and saved!")
                        else:
                            st.success(f"Recorded observation for {u_room} in Demo Mode session (saved disk file untouched).")
                        st.rerun()


# =============================================================
# VIEW: SMART ALERT SYSTEM
# =============================================================
elif nav_mode == "🚨 Smart Alert System":

    _render_page_header(
        "Audit Anomaly Detection",
        "🚨 Smart Energy Waste Alert System",
        "Detects repeated waste, high energy drain, high financial loss, peak waste periods, and unusual daily spikes from recorded campus observation logs.",
        accent="#EF4444"
    )
    st.info(
        "ℹ️ **Audit-Log Alerts:** Alerts are generated from your available observation dataset (not real-time push notifications). "
        "Resolved alerts are stored locally in `data/alert_history.csv` and duplicate active alerts are suppressed."
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records for Smart Alerts",
            "Load Demo Mode to explore sample alerts or add field observations in Data Collection.",
            key_prefix="alerts"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
    real_recs = total_recs - sim_recs
    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Alerts generated from synthetic audit records.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Alerts generated from recorded field observations.</div>',
            unsafe_allow_html=True
        )
    st.write("")

    # Configurable Alert Thresholds
    with st.expander("⚙️ Alert Detection Thresholds", expanded=False):
        t_c1, t_c2, t_c3, t_c4 = st.columns(4)
        with t_c1:
            th_rep = st.number_input("Min Repeated Incidents", min_value=2, max_value=20, value=int(config.ALERT_DEFAULTS["repeated_incidents_min"]), step=1)
        with t_c2:
            th_kwh = st.number_input("High Energy Threshold (kWh)", min_value=0.5, max_value=50.0, value=float(config.ALERT_DEFAULTS["high_energy_kwh_min"]), step=0.5)
        with t_c3:
            th_cost = st.number_input("High Loss Threshold (₹)", min_value=5.0, max_value=500.0, value=float(config.ALERT_DEFAULTS["high_cost_inr_min"]), step=5.0)
        with t_c4:
            th_rate = st.number_input("Time-Period Rate (%)", min_value=10.0, max_value=100.0, value=float(config.ALERT_DEFAULTS["time_period_rate_pct"]), step=5.0)

    thresholds = {
        "repeated_incidents_min": th_rep,
        "high_energy_kwh_min": th_kwh,
        "high_cost_inr_min": th_cost,
        "time_period_rate_pct": th_rate,
        "unusual_spike_multiplier": config.ALERT_DEFAULTS["unusual_spike_multiplier"],
    }

    # Sync alerts with local history (avoid persisting Demo Mode simulated alerts over real history if in Demo Mode)
    if st.session_state.demo_mode_active:
        if "demo_alerts_df" not in st.session_state:
            st.session_state.demo_alerts_df = advanced_analytics.generate_smart_alerts(
                raw_df, tariff_inr_per_kwh=st.session_state.tariff_rate, thresholds=thresholds
            )
        else:
            # Merge with demo session resolutions without touching disk
            fresh_demo = advanced_analytics.generate_smart_alerts(
                raw_df, tariff_inr_per_kwh=st.session_state.tariff_rate, thresholds=thresholds
            )
            prev_status = st.session_state.demo_alerts_df.set_index("Alert Key")[["Status", "Resolved At"]].to_dict("index")
            for idx_a, r_a in fresh_demo.iterrows():
                k = r_a["Alert Key"]
                if k in prev_status:
                    fresh_demo.at[idx_a, "Status"] = prev_status[k]["Status"]
                    fresh_demo.at[idx_a, "Resolved At"] = prev_status[k]["Resolved At"]
            st.session_state.demo_alerts_df = fresh_demo
        alerts_df = st.session_state.demo_alerts_df
    else:
        alerts_df = advanced_analytics.sync_and_get_alerts(
            raw_df,
            tariff_inr_per_kwh=st.session_state.tariff_rate,
            thresholds=thresholds,
            persist=True
        )

    # Alert KPIs
    total_alerts = len(alerts_df)
    unresolved_count = int((alerts_df["Status"] == "Active").sum()) if not alerts_df.empty else 0
    resolved_count = int((alerts_df["Status"] == "Resolved").sum()) if not alerts_df.empty else 0
    high_active_count = int(((alerts_df["Status"] == "Active") & (alerts_df["Severity"] == "High")).sum()) if not alerts_df.empty else 0

    st.markdown("### 📌 Alert Summary")
    ak1, ak2, ak3, ak4 = st.columns(4)
    with ak1:
        st.metric("Total Alerts", f"{total_alerts}")
    with ak2:
        st.metric("Unresolved (Active)", f"{unresolved_count}", delta="Action Needed" if unresolved_count > 0 else "Clear", delta_color="inverse")
    with ak3:
        st.metric("Resolved Alerts", f"{resolved_count}")
    with ak4:
        st.metric("High Severity Active", f"{high_active_count}")

    st.divider()

    if alerts_df.empty:
        st.success("🎉 No alerts triggered under the current thresholds and observation dataset.")
    else:
        # Filters: Severity, Room, Status, Date
        with st.expander("🔍 Filter Alerts", expanded=True):
            af1, af2, af3, af4 = st.columns(4)
            with af1:
                sel_sev = st.selectbox("Severity", options=["All", "High", "Medium", "Low"], key="al_sev")
            with af2:
                al_rooms = ["All"] + sorted(list(alerts_df["Room Number"].dropna().unique()))
                sel_al_room = st.selectbox("Room", options=al_rooms, key="al_room")
            with af3:
                sel_al_status = st.selectbox("Status", options=["All", "Active", "Resolved"], key="al_status")
            with af4:
                al_dates = pd.to_datetime(alerts_df["Alert Date"], errors="coerce").dropna()
                if not al_dates.empty:
                    min_ad, max_ad = al_dates.min().date(), al_dates.max().date()
                    sel_al_date = st.date_input("Date Range", value=(min_ad, max_ad), min_value=min_ad, max_value=max_ad, key="al_date")
                else:
                    sel_al_date = None

        filtered_alerts = alerts_df.copy()
        if sel_sev != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["Severity"] == sel_sev]
        if sel_al_room != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["Room Number"] == sel_al_room]
        if sel_al_status != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["Status"] == sel_al_status]
        if isinstance(sel_al_date, (tuple, list)) and len(sel_al_date) == 2:
            sd, ed = sel_al_date
            filtered_alerts["_ad"] = pd.to_datetime(filtered_alerts["Alert Date"], errors="coerce").dt.date
            filtered_alerts = filtered_alerts[
                filtered_alerts["_ad"].isna() | ((filtered_alerts["_ad"] >= sd) & (filtered_alerts["_ad"] <= ed))
            ].drop(columns=["_ad"])

        st.caption(f"Showing **{len(filtered_alerts)}** of **{total_alerts}** alerts.")

        if filtered_alerts.empty:
            st.info("No alerts match the selected filter criteria.")
        else:
            for idx_row, a_row in filtered_alerts.iterrows():
                sev = a_row["Severity"]
                is_resolved = a_row["Status"] == "Resolved"
                if is_resolved:
                    border_c, badge_bg, badge_fg = "#6B7280", "rgba(107, 114, 128, 0.18)", "#D1D5DB"
                elif sev == "High":
                    border_c, badge_bg, badge_fg = "#EF4444", "rgba(239, 68, 68, 0.18)", "#FCA5A5"
                elif sev == "Medium":
                    border_c, badge_bg, badge_fg = "#F59E0B", "rgba(245, 158, 11, 0.18)", "#FCD34D"
                else:
                    border_c, badge_bg, badge_fg = "#38BDF8", "rgba(56, 189, 248, 0.18)", "#7DD3FC"

                with st.container(border=True):
                    c_left, c_right = st.columns([4, 1])
                    with c_left:
                        status_tag = f"✅ RESOLVED ({a_row['Resolved At']})" if is_resolved else "🔴 ACTIVE"
                        st.markdown(
                            f"<div style='border-left: 5px solid {border_c}; background:#1F2937; padding:12px 16px; border-radius:8px; color:#F9FAFB;'>"
                            f"<div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;'>"
                            f"<strong style='font-size:1.02rem; color:{badge_fg};'>[{sev.upper()}] {a_row['Alert Title']}</strong>"
                            f"<span style='background:{badge_bg}; color:{badge_fg}; padding:2px 9px; border-radius:10px; font-size:0.75rem; font-weight:600;'>{a_row['Alert Type']} • {status_tag}</span>"
                            f"</div>"
                            f"<div style='font-size:0.84rem; color:#9CA3AF; margin-bottom:4px;'><strong>Room:</strong> {a_row['Room Number']} &nbsp;|&nbsp; "
                            f"<strong>Block:</strong> {a_row['Block Name']} &nbsp;|&nbsp; <strong>Date:</strong> {a_row['Alert Date']}</div>"
                            f"<div style='font-size:0.88rem; color:#F9FAFB; margin-bottom:4px;'>{a_row['Description']}</div>"
                            f"<div style='font-size:0.83rem; color:#9CA3AF; margin-bottom:4px;'><strong>Why generated:</strong> {a_row['Reason']}</div>"
                            f"<div style='font-size:0.83rem; color:#4ADE80;'><strong>Recommended action:</strong> {a_row['Recommended Action']}</div>"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                    with c_right:
                        st.write("")
                        btn_label = "↩️ Reopen" if is_resolved else "✅ Mark Resolved"
                        new_st = "Active" if is_resolved else "Resolved"
                        if st.button(btn_label, key=f"res_{a_row['Alert Key']}", use_container_width=True):
                            if st.session_state.demo_mode_active:
                                mask_d = st.session_state.demo_alerts_df["Alert Key"] == a_row["Alert Key"]
                                st.session_state.demo_alerts_df.loc[mask_d, "Status"] = new_st
                                st.session_state.demo_alerts_df.loc[mask_d, "Resolved At"] = (
                                    datetime.now().strftime("%Y-%m-%d %H:%M") if new_st == "Resolved" else ""
                                )
                            else:
                                advanced_analytics.update_alert_status(a_row["Alert Key"], new_st)
                            st.rerun()

            st.divider()
            al_csv = filtered_alerts.to_csv(index=False)
            st.download_button(
                label="📤 Export Filtered Alerts as CSV",
                data=al_csv,
                file_name="campus_energy_alerts.csv",
                mime="text/csv",
                use_container_width=True
            )


# =============================================================
# VIEW: CAMPUS ENERGY HEATMAP
# =============================================================
elif nav_mode == "🗺️ Campus Energy Heatmap":

    _render_page_header(
        "Spatial & Temporal Hotspots",
        "🗺️ Campus Energy Waste Heatmap",
        "Interactive visual map of estimated electricity wastage across campus blocks and rooms. Rooms with insufficient observations are marked Unknown rather than Low Waste.",
        accent="#F59E0B"
    )
    st.info(
        "ℹ️ **Illustrative Layout:** Because architectural CAD floor plans are not used, blocks and rooms are arranged "
        "in an illustrative grid derived strictly from your recorded observation dataset."
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or add room audit records in Data Collection to view this module.",
            key_prefix="feature_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
    real_recs = total_recs - sim_recs
    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Heatmap computed from synthetic audit records.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Heatmap computed from recorded field observations.</div>',
            unsafe_allow_html=True
        )
    st.write("")

    # Filters
    with st.expander("🔍 Heatmap Filters & Classification Settings", expanded=True):
        hf1, hf2, hf3, hf4 = st.columns(4)

        date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
        min_d = date_series.min().date() if not date_series.empty else date.today()
        max_d = date_series.max().date() if not date_series.empty else date.today()

        with hf1:
            hm_date_range = st.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="hm_date")
        with hf2:
            hm_blocks = ["All"] + sorted(list(raw_df["Block Name"].dropna().unique()))
            sel_hm_block = st.selectbox("Campus Block", options=hm_blocks, key="hm_block")
        with hf3:
            hm_types = ["All"] + sorted(list(raw_df["Room Type"].dropna().unique()))
            sel_hm_type = st.selectbox("Room Type", options=hm_types, key="hm_type")
        with hf4:
            min_obs_req = st.slider(
                "Min Audits for Rating",
                min_value=1,
                max_value=5,
                value=2,
                help="Rooms with fewer than this many observations are shown as Unknown instead of Low Waste.",
                key="hm_min_obs"
            )

    # Filter raw_df
    df_hm_filtered = raw_df.copy()
    if isinstance(hm_date_range, (tuple, list)) and len(hm_date_range) == 2:
        sd, ed = hm_date_range
        df_hm_filtered["_d"] = pd.to_datetime(df_hm_filtered["Observation Date"], errors="coerce").dt.date
        df_hm_filtered = df_hm_filtered[(df_hm_filtered["_d"] >= sd) & (df_hm_filtered["_d"] <= ed)].drop(columns=["_d"])
    if sel_hm_block != "All":
        df_hm_filtered = df_hm_filtered[df_hm_filtered["Block Name"] == sel_hm_block]
    if sel_hm_type != "All":
        df_hm_filtered = df_hm_filtered[df_hm_filtered["Room Type"] == sel_hm_type]

    if df_hm_filtered.empty:
        st.info("No observation records match the selected filters.")
        st.stop()

    hm_df = advanced_analytics.build_campus_heatmap_data(
        df_hm_filtered,
        tariff_inr_per_kwh=st.session_state.tariff_rate,
        min_observations=min_obs_req,
    )

    # Clear Color Legend (Dark Mode)
    st.markdown(
        """
        **Color Legend (Estimated Wastage):** &nbsp;
        <span style="background:rgba(34,197,94,0.18); color:#86EFAC; border:1px solid rgba(34,197,94,0.4); padding:4px 10px; border-radius:6px; font-weight:600;">🟢 Green: Low (&lt; 1.0 kWh)</span> &nbsp;
        <span style="background:rgba(245,158,11,0.18); color:#FCD34D; border:1px solid rgba(245,158,11,0.4); padding:4px 10px; border-radius:6px; font-weight:600;">🟡 Yellow: Medium (1.0 – 2.49 kWh)</span> &nbsp;
        <span style="background:rgba(239,68,68,0.18); color:#FCA5A5; border:1px solid rgba(239,68,68,0.4); padding:4px 10px; border-radius:6px; font-weight:600;">🔴 Red: High (&ge; 2.5 kWh)</span> &nbsp;
        <span style="background:rgba(107,114,128,0.22); color:#D1D5DB; border:1px solid rgba(107,114,128,0.4); padding:4px 10px; border-radius:6px; font-weight:600;">⚪ Gray: Unknown (&lt; Min Audits)</span>
        """,
        unsafe_allow_html=True
    )
    st.write("")

    # Build 2D Illustrative Block x Room Slot Heatmap
    blocks_list = sorted(hm_df["Block Name"].unique().tolist())
    max_slots = int(hm_df["Slot Index"].max()) if not hm_df.empty else 1

    z_matrix = []
    text_matrix = []
    hover_matrix = []

    for blk in blocks_list:
        blk_rows = hm_df[hm_df["Block Name"] == blk].set_index("Slot Index")
        z_row, t_row, h_row = [], [], []
        for slot in range(1, max_slots + 1):
            if slot in blk_rows.index:
                r = blk_rows.loc[slot]
                z_row.append(float(r["Tier Code"]))
                t_row.append(f"{r['Room Number']}<br>{r['Total Wasted (kWh)']:.2f} kWh")
                h_row.append(
                    f"<b>Room: {r['Room Number']}</b> ({r['Room Type']})<br>"
                    f"Block: {blk}<br>"
                    f"Tier: {r['Waste Tier']}<br>"
                    f"Est. Wasted: {r['Total Wasted (kWh)']:.3f} kWh<br>"
                    f"Est. Cost: ₹{r['Wasted Cost (INR)']:,.2f}<br>"
                    f"Incidents: {int(r['Waste Incidents'])} / {int(r['Total Observations'])} audits"
                )
            else:
                z_row.append(None)
                t_row.append("")
                h_row.append("")
        z_matrix.append(z_row)
        text_matrix.append(t_row)
        hover_matrix.append(h_row)

    # Discrete 4-tier colorscale mapped to [0, 1, 2, 3]
    discrete_scale = [
        [0.00, "#374151"], [0.24, "#374151"],  # 0: Unknown (Slate Gray)
        [0.25, "#16A34A"], [0.49, "#16A34A"],  # 1: Low Waste (Green)
        [0.50, "#D97706"], [0.74, "#D97706"],  # 2: Medium Waste (Amber)
        [0.75, "#DC2626"], [1.00, "#DC2626"],  # 3: High Waste (Red)
    ]

    fig_hm = go.Figure(
        data=go.Heatmap(
            z=z_matrix,
            x=[f"Room Slot {i}" for i in range(1, max_slots + 1)],
            y=blocks_list,
            text=text_matrix,
            texttemplate="%{text}",
            textfont={"size": 12, "color": "#F9FAFB"},
            hovertext=hover_matrix,
            hoverinfo="text",
            colorscale=discrete_scale,
            zmin=0,
            zmax=3,
            showscale=False,
            xgap=6,
            ygap=6,
        )
    )
    fig_hm.update_layout(
        title="Illustrative Campus Block & Room Energy Waste Heatmap",
        xaxis=dict(showticklabels=False, title="Illustrative Room Positions (Not Architectural Coordinates)"),
        yaxis=dict(title="Campus Block", autorange="reversed"),
        height=max(300, 95 * len(blocks_list) + 90),
        margin=dict(l=20, r=20, t=50, b=30),
    )
    _style_fig(fig_hm)
    st.plotly_chart(fig_hm, use_container_width=True)

    # Detailed Room Inspector
    st.divider()
    st.subheader("🔎 Detailed Room Information")
    room_options = hm_df["Room Number"].tolist()
    selected_hm_room = st.selectbox("Select a Room to Inspect Details", options=room_options, key="hm_detail_room")

    room_detail = hm_df[hm_df["Room Number"] == selected_hm_room].iloc[0]
    d_c1, d_c2, d_c3, d_c4, d_c5 = st.columns(5)
    with d_c1:
        st.metric("Room / Block", f"{room_detail['Room Number']}", delta=room_detail["Block Name"], delta_color="off")
    with d_c2:
        st.metric("Room Type", f"{room_detail['Room Type']}")
    with d_c3:
        st.metric("Waste Tier", f"{room_detail['Waste Tier']}", delta=f"{int(room_detail['Total Observations'])} audits", delta_color="off")
    with d_c4:
        st.metric("Est. Wasted Energy", f"{room_detail['Total Wasted (kWh)']:.3f} kWh", delta=f"{int(room_detail['Waste Incidents'])} incidents", delta_color="inverse")
    with d_c5:
        st.metric("Est. Financial Loss", f"₹{room_detail['Wasted Cost (INR)']:,.2f}", help=f"Lights: {room_detail['Wasted Lights (kWh)']:.3f} kWh | Fans: {room_detail['Wasted Fans (kWh)']:.3f} kWh")

    # Temporal Room x Time Period Heatmap
    with st.expander("🕒 Room × Time-of-Day Waste Intensity Heatmap (kWh)", expanded=False):
        rt_matrix = advanced_analytics.build_room_time_heatmap_matrix(df_hm_filtered, tariff_inr_per_kwh=st.session_state.tariff_rate)
        if not rt_matrix.empty:
            fig_rt = px.imshow(
                rt_matrix,
                text_auto=".2f",
                aspect="auto",
                color_continuous_scale="YlOrRd",
                labels=dict(x="Time Period", y="Room Number", color="Est. Wasted (kWh)"),
                title="Estimated Energy Waste (kWh) by Room & Time Period"
            )
            fig_rt.update_layout(height=max(320, 32 * len(rt_matrix) + 100), margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_rt)
            st.plotly_chart(fig_rt, use_container_width=True)
        else:
            st.info("No time-period breakdown available for the current selection.")


# =============================================================
# VIEW: ENERGY WASTE PREDICTION (STATISTICAL ESTIMATES)
# =============================================================
elif nav_mode == "🔮 Energy Waste Prediction":

    _render_page_header(
        "Statistical Risk Estimates",
        "🔮 Energy Waste Prediction & Risk Assessment",
        "Analyzes historical observation frequency, weekday/time patterns, and appliance trends to identify rooms at risk of future electricity wastage.",
        accent="#8B5CF6"
    )
    st.info(
        "ℹ️ **Statistical Estimate Disclaimer:** Predictions are **statistical estimates** derived from historical audit "
        "frequency and linear trend analysis — **not** a trained machine learning model or guaranteed future outcome. "
        "No fabricated accuracy or confidence percentages are displayed."
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or add room audit records in Data Collection to view this module.",
            key_prefix="feature_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
    real_recs = total_recs - sim_recs
    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Risk estimates derived from synthetic audit records.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Risk estimates derived from recorded field observations.</div>',
            unsafe_allow_html=True
        )
    st.write("")

    # Filters: Date Range & Room Selection
    with st.expander("🔍 Select Rooms & Date Range", expanded=True):
        pf1, pf2 = st.columns(2)
        date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
        min_d = date_series.min().date() if not date_series.empty else date.today()
        max_d = date_series.max().date() if not date_series.empty else date.today()

        with pf1:
            pred_date_range = st.date_input("Historical Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="pred_date")
        with pf2:
            pred_rooms = sorted(list(raw_df["Room Number"].dropna().unique()))
            sel_pred_rooms = st.multiselect("Select Room(s) (leave empty for all)", options=pred_rooms, default=[], key="pred_rooms")

    df_pred_filtered = raw_df.copy()
    if isinstance(pred_date_range, (tuple, list)) and len(pred_date_range) == 2:
        sd, ed = pred_date_range
        df_pred_filtered["_d"] = pd.to_datetime(df_pred_filtered["Observation Date"], errors="coerce").dt.date
        df_pred_filtered = df_pred_filtered[(df_pred_filtered["_d"] >= sd) & (df_pred_filtered["_d"] <= ed)].drop(columns=["_d"])
    if sel_pred_rooms:
        df_pred_filtered = df_pred_filtered[df_pred_filtered["Room Number"].isin(sel_pred_rooms)]

    if df_pred_filtered.empty:
        st.info("No observation records match the selected room/date filters.")
        st.stop()

    risk_df = advanced_analytics.predict_room_waste_risk(df_pred_filtered, tariff_inr_per_kwh=st.session_state.tariff_rate)
    wt_df = advanced_analytics.analyze_weekday_time_patterns(df_pred_filtered, tariff_inr_per_kwh=st.session_state.tariff_rate)
    forecast_info = advanced_analytics.forecast_daily_waste_trend(df_pred_filtered, tariff_inr_per_kwh=st.session_state.tariff_rate, forecast_days=7)

    # Risk KPIs
    high_risk_n = int((risk_df["Risk Level"] == "🔴 High Risk").sum())
    med_risk_n = int((risk_df["Risk Level"] == "🟡 Medium Risk").sum())
    low_risk_n = int((risk_df["Risk Level"] == "🟢 Low Risk").sum())

    st.markdown("### 🚦 Room Waste Risk Overview")
    pk1, pk2, pk3, pk4 = st.columns(4)
    with pk1:
        st.metric("🔴 High-Risk Rooms", f"{high_risk_n}", help="Waste frequency >= 50% or >= 3 incidents (>= 30%)")
    with pk2:
        st.metric("🟡 Medium-Risk Rooms", f"{med_risk_n}", help="Waste frequency 20%–49% or >= 2 incidents")
    with pk3:
        st.metric("🟢 Low-Risk Rooms", f"{low_risk_n}", help="Waste frequency < 20% and < 2 incidents")
    with pk4:
        st.metric("Audit Days Analyzed", f"{forecast_info['audit_days_count']}", help=forecast_info["method"])

    st.divider()

    # Historical Pattern & 7-Day Statistical Trend Chart
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.subheader("📈 Historical Waste & 7-Day Statistical Trend (Estimate)")
        hist_df = forecast_info["historical_df"]
        f_df = forecast_info["forecast_df"]

        if forecast_info["sufficient_for_trend"] and not hist_df.empty:
            fig_fc = go.Figure()
            fig_fc.add_trace(go.Scatter(
                x=hist_df["Observation Date"],
                y=hist_df["Total Wasted (kWh)"],
                mode="lines+markers",
                name="Historical Observed (kWh)",
                line=dict(color="#38BDF8", width=2.5),
            ))
            fig_fc.add_trace(go.Scatter(
                x=f_df["Observation Date"],
                y=f_df["Estimated Wasted (kWh)"],
                mode="lines+markers",
                name="7-Day Linear Trend Estimate (kWh)",
                line=dict(color="#F59E0B", width=2.5, dash="dash"),
            ))
            fig_fc.update_layout(
                title=f"Daily Observed vs. 7-Day Statistical Trend (Slope: {forecast_info['trend_slope_kwh_per_day']:+.3f} kWh/day)",
                xaxis_title="Date",
                yaxis_title="Estimated Wasted Energy (kWh)",
                height=370,
                margin=dict(l=20, r=20, t=40, b=20),
                legend=dict(x=0.01, y=0.99),
            )
            _style_fig(fig_fc)
            st.plotly_chart(fig_fc, use_container_width=True)
        else:
            st.warning(
                f"⚠️ **Insufficient Longitudinal Data for Trend Extrapolation:** Found only **{forecast_info['audit_days_count']}** "
                f"distinct observation day(s) (minimum 5 required). Showing historical frequency risk assessment instead; "
                f"observed daily average is **{forecast_info['daily_avg_kwh']:.3f} kWh/day**."
            )
            if not hist_df.empty:
                fig_hist = px.bar(
                    hist_df,
                    x="Observation Date",
                    y="Total Wasted (kWh)",
                    title="Observed Daily Waste (Insufficient Days for Trend Forecast)",
                    color_discrete_sequence=["#38BDF8"],
                )
                fig_hist.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20))
                _style_fig(fig_hist)
                st.plotly_chart(fig_hist, use_container_width=True)

    with col_p2:
        st.subheader("📅 Waste Patterns by Weekday & Time Period")
        if not wt_df.empty and wt_df["Total Wasted (kWh)"].sum() > 0:
            fig_wt = px.bar(
                wt_df,
                x="Weekday",
                y="Total Wasted (kWh)",
                color="Time Period",
                barmode="stack",
                hover_data=["Waste Incidents"],
                title="Historical Wasted Energy by Day of Week & Shift (kWh)",
                color_discrete_sequence=["#22C55E", "#38BDF8", "#F59E0B", "#8B5CF6"],
            )
            fig_wt.update_layout(height=370, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_wt)
            st.plotly_chart(fig_wt, use_container_width=True)
        else:
            st.info("No waste patterns detected across weekdays/time periods for this selection.")

    # Room-Wise Risk Table & Prediction Factors
    st.subheader("📋 Room-Wise Waste Risk & Prediction Factors")

    def _style_risk_row(r):
        rl = r["Risk Level"]
        if rl == "🔴 High Risk":
            return ["background-color: rgba(239, 68, 68, 0.22); font-weight: 600;"] * len(r)
        elif rl == "🟡 Medium Risk":
            return ["background-color: rgba(245, 158, 11, 0.18);"] * len(r)
        return ["background-color: rgba(34, 197, 94, 0.14);"] * len(r)

    styled_risk = risk_df.style.apply(_style_risk_row, axis=1).format({
        "Waste Frequency (%)": "{:.1f}%",
        "Est. Expected Waste / Audit (kWh)": "{:.3f}",
        "Est. Expected Cost / Audit (INR)": "₹{:.2f}",
    })
    st.dataframe(styled_risk, use_container_width=True, height=380)

    # Data Availability & Model Limitations
    with st.expander("📖 Data Availability & Model Limitations", expanded=True):
        st.markdown(
            f"""
            - **Records Analyzed:** `{len(df_pred_filtered)}` observation records across `{forecast_info['audit_days_count']}` distinct day(s) and `{len(risk_df)}` room(s).
            - **Method Used:** `{forecast_info['method']}` combined with empirical room-level incident frequency.
            - **Limitations:**
              1. No machine learning or neural model has been trained on external weather, timetable, or smart-meter datasets.
              2. Predictions assume future room usage resembles the sampled audit period.
              3. Rooms with very few observations may show high or low percentages due to small sample size.
              4. All projected figures are **estimates**, not guaranteed future outcomes.
            """
        )


# =============================================================
# VIEW: CARBON FOOTPRINT CALCULATOR (ESTIMATES)
# =============================================================
elif nav_mode == "🌍 Carbon Footprint Calculator":

    _render_page_header(
        "Emissions & Sustainability Impact",
        "🌍 Campus Carbon Footprint Calculator",
        "Estimates carbon dioxide (CO₂) emissions associated with wasted campus electricity using: CO₂ emissions (kg) = Wasted electricity (kWh) × Emission factor (kg CO₂/kWh).",
        accent="#22C55E"
    )
    st.info(
        "ℹ️ **Emission Estimates:** All CO₂ figures are **estimates** calculated from observational energy waste "
        "and the selected grid emission factor — not verified utility emissions."
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or add room audit records in Data Collection to view this module.",
            key_prefix="feature_module"
        )
        st.stop()

    # Data Source Origin Banner (do not mix simulated and real without clear labelling)
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
    real_recs = total_recs - sim_recs
    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Carbon estimates derived from synthetic audit records.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records (not mixed silently).</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Carbon estimates derived from recorded field observations.</div>',
            unsafe_allow_html=True
        )
    st.write("")

    # Configuration Controls
    with st.expander("⚙️ Emission Factor & Reduction Simulation Controls", expanded=True):
        cf1, cf2 = st.columns(2)
        with cf1:
            emission_factor = st.number_input(
                "Electricity Emission Factor (kg CO₂ / kWh)",
                min_value=0.05,
                max_value=2.50,
                value=float(config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH),
                step=0.01,
                key="co2_factor",
                help="Grid carbon intensity factor. Default 0.82 kg CO2/kWh reflects the CEA India baseline."
            )
        with cf2:
            co2_reduction_target = st.slider(
                "Target Waste Reduction for CO₂ Savings (%)",
                min_value=0,
                max_value=100,
                value=35,
                step=5,
                key="co2_red_target",
                help="Linked to the Energy Savings Simulator to project potential emission reductions."
            )

    co2_summary = advanced_analytics.calculate_carbon_footprint_summary(
        raw_df,
        emission_factor_kg_per_kwh=emission_factor,
        reduction_percentage=float(co2_reduction_target),
        tariff_inr_per_kwh=st.session_state.tariff_rate,
    )
    co2_room_df = advanced_analytics.calculate_carbon_by_room(raw_df, emission_factor, st.session_state.tariff_rate)
    co2_block_df = advanced_analytics.calculate_carbon_by_block(raw_df, emission_factor, st.session_state.tariff_rate)
    co2_type_df = advanced_analytics.calculate_carbon_by_room_type(raw_df, emission_factor, st.session_state.tariff_rate)

    st.caption(f"📌 **Emission Factor Source:** {co2_summary['emission_factor_source']}")

    # KPI Cards
    st.markdown("### 📌 Estimated Carbon Footprint Summary")
    ck1, ck2, ck3, ck4, ck5 = st.columns(5)
    with ck1:
        st.metric("Est. Total Emissions", f"{co2_summary['total_co2_kg']:,.2f} kg CO₂", help=f"From {co2_summary['total_wasted_kwh']:.2f} kWh wasted")
    with ck2:
        st.metric("Metric Tonnes CO₂", f"{co2_summary['total_co2_tonnes']:.4f} t", help="Total estimated CO₂ in metric tonnes")
    with ck3:
        st.metric("Est. CO₂ Saved", f"{co2_summary['saved_co2_kg']:,.2f} kg", delta=f"-{co2_reduction_target}% waste", help="Potential sample CO₂ reduction")
    with ck4:
        st.metric("Remaining Emissions", f"{co2_summary['remaining_co2_kg']:,.2f} kg", help="Estimated residual CO₂ after intervention")
    with ck5:
        st.metric("Projected Annual Reduction", f"{co2_summary['projected_annual_co2_saved_kg']:,.1f} kg/yr", help="Based on 240 academic days/year (estimate)")

    st.divider()

    # Charts Row 1: By Campus Block & By Room Type
    cc1, cc2 = st.columns(2)
    with cc1:
        st.subheader("1. Estimated Emissions by Campus Block")
        if not co2_block_df.empty and co2_block_df["Est. Total CO2 (kg)"].sum() > 0:
            fig_cb = px.bar(
                co2_block_df,
                x="Block Name",
                y="Est. Total CO2 (kg)",
                color="Block Name",
                text="Est. Total CO2 (kg)",
                hover_data=["Total Wasted (kWh)", "Est. Lights CO2 (kg)", "Est. Fans CO2 (kg)"],
                title="Estimated CO₂ Emissions by Campus Block (kg CO₂)",
            )
            fig_cb.update_traces(texttemplate="%{text:.2f} kg", textposition="outside")
            fig_cb.update_layout(showlegend=False, xaxis_tickangle=-25, height=370, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_cb)
            st.plotly_chart(fig_cb, use_container_width=True)
        else:
            st.info("No block-level emissions detected.")

    with cc2:
        st.subheader("2. Estimated Emissions by Room Type")
        if not co2_type_df.empty and co2_type_df["Est. Total CO2 (kg)"].sum() > 0:
            fig_ct = px.pie(
                co2_type_df,
                values="Est. Total CO2 (kg)",
                names="Room Type",
                hole=0.42,
                title="Share of Estimated CO₂ Emissions by Room Type",
                color_discrete_sequence=["#22C55E", "#38BDF8", "#8B5CF6", "#F59E0B", "#EF4444", "#10B981", "#60A5FA"],
            )
            fig_ct.update_traces(textposition="inside", textinfo="percent+label")
            fig_ct.update_layout(height=370, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_ct)
            st.plotly_chart(fig_ct, use_container_width=True)
        else:
            st.info("No room-type emissions detected.")

    # Charts Row 2: Lights vs Fans & Current vs Future Emissions
    cc3, cc4 = st.columns(2)
    with cc3:
        st.subheader("3. Lights vs. Fans CO₂ Emissions")
        if (co2_summary["lights_co2_kg"] + co2_summary["fans_co2_kg"]) > 0:
            app_co2_df = pd.DataFrame({
                "Appliance Group": ["Lights", "Fans"],
                "Est. CO2 (kg)": [co2_summary["lights_co2_kg"], co2_summary["fans_co2_kg"]],
            })
            fig_ca = px.bar(
                app_co2_df,
                x="Appliance Group",
                y="Est. CO2 (kg)",
                color="Appliance Group",
                text="Est. CO2 (kg)",
                color_discrete_map={"Lights": "#F59E0B", "Fans": "#38BDF8"},
                title="Estimated CO₂ Emissions: Lights vs. Fans (kg CO₂)",
            )
            fig_ca.update_traces(texttemplate="%{text:.2f} kg", textposition="outside")
            fig_ca.update_layout(showlegend=False, height=360, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_ca)
            st.plotly_chart(fig_ca, use_container_width=True)
        else:
            st.info("Zero appliance CO₂ emissions detected.")

    with cc4:
        st.subheader("4. Current vs. Potential Future Emissions")
        comp_co2_df = pd.DataFrame({
            "Scenario": ["Current Est. Emissions", "Potential CO₂ Saved", "Remaining Est. Emissions"],
            "CO2 (kg)": [co2_summary["total_co2_kg"], co2_summary["saved_co2_kg"], co2_summary["remaining_co2_kg"]],
        })
        fig_cf = px.bar(
            comp_co2_df,
            x="Scenario",
            y="CO2 (kg)",
            color="Scenario",
            text="CO2 (kg)",
            color_discrete_map={
                "Current Est. Emissions": "#EF4444",
                "Potential CO₂ Saved": "#22C55E",
                "Remaining Est. Emissions": "#F59E0B",
            },
            title=f"Emission Reduction Potential at {co2_reduction_target}% Target (kg CO₂)",
        )
        fig_cf.update_traces(texttemplate="%{text:.2f} kg", textposition="outside")
        fig_cf.update_layout(showlegend=False, height=360, margin=dict(l=20, r=20, t=40, b=20))
        _style_fig(fig_cf)
        st.plotly_chart(fig_cf, use_container_width=True)

    # Room-wise Carbon Table & CSV Export
    st.subheader("📋 Room-Wise Estimated Carbon Emissions")
    st.dataframe(
        co2_room_df.style.format({
            "Total Wasted (kWh)": "{:.3f}",
            "Est. Lights CO2 (kg)": "{:.3f}",
            "Est. Fans CO2 (kg)": "{:.3f}",
            "Est. Total CO2 (kg)": "{:.3f}",
        }),
        use_container_width=True,
        height=350,
    )

    co2_export_df = co2_room_df.copy()
    co2_export_df["Emission Factor (kg CO2/kWh)"] = emission_factor
    co2_export_df["Factor Source"] = co2_summary["emission_factor_source"]
    co2_csv = co2_export_df.to_csv(index=False)
    st.download_button(
        label="📤 Export Carbon Footprint Analysis as CSV",
        data=co2_csv,
        file_name="campus_carbon_footprint_estimates.csv",
        mime="text/csv",
        use_container_width=True,
    )


# =============================================================
# VIEW: AUTOMATIC PDF REPORT GENERATOR
# =============================================================
elif nav_mode == "📄 PDF Audit Reports":

    _render_page_header(
        "Executive Documentation",
        "📄 Automatic PDF Audit Report Generator",
        "Generate formatted, multi-page PDF reports suitable for faculty presentations and campus management reviews. Reports reflect your active filters, tariff rate, and data-source labels.",
        accent="#38BDF8"
    )

    raw_df = st.session_state.observations_df

    # Data Source Origin Banner
    if not raw_df.empty:
        total_recs = len(raw_df)
        sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
        real_recs = total_recs - sim_recs
        if sim_recs > 0 and real_recs == 0:
            st.markdown(
                '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Generated PDF will be clearly labelled as SIMULATED DATA.</div>',
                unsafe_allow_html=True
            )
        elif sim_recs > 0 and real_recs > 0:
            st.markdown(
                f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<div class="badge-real">✅ VERIFIED AUDIT DATA — Generated PDF reflects field-recorded / uploaded observations.</div>',
                unsafe_allow_html=True
            )
        st.write("")

    with st.expander("⚙️ Report Scope & Parameters", expanded=True):
        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            report_mode = st.radio(
                "Report Type",
                options=["Full Campus Report", "Room-Wise Report"],
                horizontal=True,
                key="pdf_mode"
            )
        with rc2:
            pdf_emission_factor = st.number_input(
                "Emission Factor (kg CO₂/kWh)",
                min_value=0.05,
                max_value=2.50,
                value=float(config.DEFAULT_EMISSION_FACTOR_KG_CO2_PER_KWH),
                step=0.01,
                key="pdf_co2_factor"
            )
        with rc3:
            pdf_reduction_pct = st.slider(
                "Savings Target (%)",
                min_value=0,
                max_value=100,
                value=35,
                step=5,
                key="pdf_red_pct"
            )

        rf1, rf2, rf3 = st.columns(3)
        if not raw_df.empty:
            date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
            min_d = date_series.min().date() if not date_series.empty else date.today()
            max_d = date_series.max().date() if not date_series.empty else date.today()
            with rf1:
                pdf_date_range = st.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="pdf_date")
            with rf2:
                pdf_blocks = ["All"] + sorted(list(raw_df["Block Name"].dropna().unique()))
                sel_pdf_block = st.selectbox("Campus Block", options=pdf_blocks, key="pdf_block")
            with rf3:
                pdf_types = ["All"] + sorted(list(raw_df["Room Type"].dropna().unique()))
                sel_pdf_type = st.selectbox("Room Type", options=pdf_types, key="pdf_type")
        else:
            pdf_date_range = None
            sel_pdf_block = "All"
            sel_pdf_type = "All"

    # Apply filters
    df_pdf = raw_df.copy() if not raw_df.empty else get_empty_observations_dataframe()
    if not df_pdf.empty:
        if isinstance(pdf_date_range, (tuple, list)) and len(pdf_date_range) == 2:
            sd, ed = pdf_date_range
            df_pdf["_d"] = pd.to_datetime(df_pdf["Observation Date"], errors="coerce").dt.date
            df_pdf = df_pdf[(df_pdf["_d"] >= sd) & (df_pdf["_d"] <= ed)].drop(columns=["_d"])
        if sel_pdf_block != "All":
            df_pdf = df_pdf[df_pdf["Block Name"] == sel_pdf_block]
        if sel_pdf_type != "All":
            df_pdf = df_pdf[df_pdf["Room Type"] == sel_pdf_type]

    sel_pdf_room = None
    if report_mode == "Room-Wise Report" and not df_pdf.empty:
        avail_pdf_rooms = sorted(list(df_pdf["Room Number"].dropna().unique()))
        sel_pdf_room = st.selectbox("Select Room for Room-Wise Report", options=avail_pdf_rooms, key="pdf_room_sel")

    # Preview Metrics
    preview_df = df_pdf[df_pdf["Room Number"] == sel_pdf_room] if (report_mode == "Room-Wise Report" and sel_pdf_room) else df_pdf
    prev_summary = analysis.calculate_overall_waste_summary(preview_df, tariff_inr_per_kwh=st.session_state.tariff_rate)
    prev_co2 = advanced_analytics.calculate_carbon_footprint_summary(
        preview_df, emission_factor_kg_per_kwh=pdf_emission_factor, reduction_percentage=float(pdf_reduction_pct), tariff_inr_per_kwh=st.session_state.tariff_rate
    )

    st.markdown("### 📋 Report Content Preview")
    pk1, pk2, pk3, pk4, pk5 = st.columns(5)
    with pk1:
        st.metric("Monitored Rooms", f"{preview_df['Room Number'].nunique() if not preview_df.empty else 0}")
    with pk2:
        st.metric("Observations", f"{prev_summary['total_observations']}")
    with pk3:
        st.metric("Waste Incidents", f"{prev_summary['total_waste_incidents']}")
    with pk4:
        st.metric("Est. Wasted", f"{prev_summary['total_wasted_kwh']:.2f} kWh")
    with pk5:
        st.metric("Est. Cost / CO₂", f"₹{prev_summary['total_wasted_cost_inr']:,.2f}", delta=f"{prev_co2['total_co2_kg']:.2f} kg CO₂", delta_color="off")

    filter_parts = [f"Block: {sel_pdf_block}", f"Type: {sel_pdf_type}"]
    if isinstance(pdf_date_range, (tuple, list)) and len(pdf_date_range) == 2:
        filter_parts.append(f"Dates: {pdf_date_range[0]} to {pdf_date_range[1]}")
    filter_summary_str = " | ".join(filter_parts)

    st.divider()
    with st.spinner("Preparing PDF report..."):
        pdf_bytes = pdf_report.generate_audit_pdf_report(
            df=df_pdf,
            report_type="room" if report_mode == "Room-Wise Report" else "full",
            selected_room=sel_pdf_room,
            tariff_inr_per_kwh=float(st.session_state.tariff_rate),
            emission_factor_kg_per_kwh=float(pdf_emission_factor),
            reduction_percentage=float(pdf_reduction_pct),
            filter_summary=filter_summary_str,
        )

    out_filename = (
        f"campus_energy_report_{sel_pdf_room}.pdf"
        if (report_mode == "Room-Wise Report" and sel_pdf_room)
        else "campus_energy_full_audit_report.pdf"
    )
    st.download_button(
        label=f"📥 Download {report_mode} (PDF)",
        data=pdf_bytes,
        file_name=out_filename,
        mime="application/pdf",
        type="primary",
        use_container_width=True,
    )
    st.caption("Includes project overview, KPIs, Top 5 rooms, Lights vs. Fans & Time-Period charts, priority rankings, recommendations, savings, carbon footprint, methodology, formulas, and limitations.")


# =============================================================
# VIEW: GREEN CAMPUS LEADERBOARD
# =============================================================
elif nav_mode == "🏆 Green Campus Leaderboard":

    _render_page_header(
        "Efficiency Recognition",
        "🏆 Green Campus Energy Efficiency Leaderboard",
        "Recognizes the most energy-efficient campus rooms and blocks while highlighting spaces needing improvement. Rooms with insufficient observations are marked Insufficient Data.",
        accent="#22C55E"
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or add room audit records in Data Collection to view this module.",
            key_prefix="feature_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = int((raw_df["Data Source"] == "SIMULATED DATA").sum())
    real_recs = total_recs - sim_recs
    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Leaderboard computed from synthetic audit records.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded and {sim_recs} SIMULATED DATA records.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Leaderboard computed from recorded field observations.</div>',
            unsafe_allow_html=True
        )
    st.write("")

    # Filters
    with st.expander("🔍 Leaderboard Filters & Fairness Threshold", expanded=True):
        lf1, lf2, lf3, lf4 = st.columns(4)
        date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
        min_d = date_series.min().date() if not date_series.empty else date.today()
        max_d = date_series.max().date() if not date_series.empty else date.today()

        with lf1:
            lb_date_range = st.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="lb_date")
        with lf2:
            lb_blocks = ["All"] + sorted(list(raw_df["Block Name"].dropna().unique()))
            sel_lb_block = st.selectbox("Campus Block", options=lb_blocks, key="lb_block")
        with lf3:
            lb_types = ["All"] + sorted(list(raw_df["Room Type"].dropna().unique()))
            sel_lb_type = st.selectbox("Room Type", options=lb_types, key="lb_type")
        with lf4:
            min_lb_obs = st.slider(
                "Min Audits to Qualify",
                min_value=2,
                max_value=10,
                value=3,
                help="Minimum observations required before a room/block can receive a ranked efficiency score.",
                key="lb_min_obs"
            )

    df_lb_filtered = raw_df.copy()
    if isinstance(lb_date_range, (tuple, list)) and len(lb_date_range) == 2:
        sd, ed = lb_date_range
        df_lb_filtered["_d"] = pd.to_datetime(df_lb_filtered["Observation Date"], errors="coerce").dt.date
        df_lb_filtered = df_lb_filtered[(df_lb_filtered["_d"] >= sd) & (df_lb_filtered["_d"] <= ed)].drop(columns=["_d"])
    if sel_lb_block != "All":
        df_lb_filtered = df_lb_filtered[df_lb_filtered["Block Name"] == sel_lb_block]
    if sel_lb_type != "All":
        df_lb_filtered = df_lb_filtered[df_lb_filtered["Room Type"] == sel_lb_type]

    if df_lb_filtered.empty:
        st.info("No observation records match the selected filters.")
        st.stop()

    lb_res = advanced_analytics.calculate_green_leaderboard(
        df_lb_filtered,
        tariff_inr_per_kwh=st.session_state.tariff_rate,
        min_observations=min_lb_obs,
    )
    room_lb = lb_res["room_leaderboard"]
    block_lb = lb_res["block_leaderboard"]

    # Highlight Top Efficient & Needs Improvement Rooms
    eligible_rooms = room_lb[room_lb["Rank"] != "Unranked"]
    st.markdown("### 🌟 Efficiency Spotlight")
    sp1, sp2 = st.columns(2)
    with sp1:
        st.markdown("##### 🏆 Most Energy-Efficient Rooms")
        if eligible_rooms.empty:
            st.info(f"No rooms meet the minimum {min_lb_obs} observations threshold yet.")
        else:
            for _, top_r in eligible_rooms.head(3).iterrows():
                st.success(
                    f"**#{top_r['Rank']} {top_r['Room Number']}** ({top_r['Room Type']}, {top_r['Block Name']}) — "
                    f"Score: **{top_r['Efficiency Score']}/100** ({top_r['Performance Tier']}) | "
                    f"Clean Rate: **{top_r['Clean Audit Rate (%)']}%** | Wasted: **{top_r['Est. Wasted (kWh)']:.3f} kWh**"
                )
    with sp2:
        st.markdown("##### 🔧 Rooms Needing Improvement")
        needs_imp = eligible_rooms.sort_values(by=["Efficiency Score", "Est. Wasted (kWh)"], ascending=[True, False]).head(3)
        if needs_imp.empty:
            st.info("No eligible rooms available.")
        else:
            for _, low_r in needs_imp.iterrows():
                st.warning(
                    f"**#{low_r['Rank']} {low_r['Room Number']}** ({low_r['Room Type']}, {low_r['Block Name']}) — "
                    f"Score: **{low_r['Efficiency Score']}/100** ({low_r['Performance Tier']}) | "
                    f"Incidents: **{int(low_r['Waste Incidents'])}** | Wasted: **{low_r['Est. Wasted (kWh)']:.3f} kWh**"
                )

    # Transparent Scoring Methodology
    with st.expander("📖 Fair Scoring Methodology & Anti-Bias Rules", expanded=False):
        st.markdown(
            f"""
            **Green Efficiency Score (0 – 100 Points)** for eligible rooms/blocks (`>= {min_lb_obs}` audits):
            - **Clean Audit Rate (45% Weight):** `45 × (1 - Incident Rate)` — rewards rooms consistently switched OFF when empty.
            - **Low Energy Intensity (35% Weight):** `35 × (1 - Normalized kWh per Monitoring Hour)` — fairly compares rooms across different monitoring durations.
            - **Observation Coverage (20% Weight):** `20 × min(1, Observations / Target Coverage)` — prevents rooms with few audits from outranking thoroughly audited rooms.

            **Fairness Safeguards:**
            - Entities with `< {min_lb_obs}` observations are marked **⚪ Insufficient Data (Unranked)** and cannot win Gold/Silver/Bronze.
            - **Trend vs. Earlier Period** compares the chronological first half vs. second half *only* when `>= 4` observations exist across `>= 2` days; otherwise it reports **Insufficient History**.
            """
        )

    st.divider()

    # Visual Ranking Charts
    vc1, vc2 = st.columns(2)
    with vc1:
        st.subheader("📊 Room Efficiency Scores")
        if not eligible_rooms.empty:
            fig_rlb = px.bar(
                eligible_rooms.head(15),
                x="Room Number",
                y="Efficiency Score",
                color="Performance Tier",
                text="Efficiency Score",
                hover_data=["Block Name", "Est. Wasted (kWh)", "Waste Incidents", "Est. Waste / Hour (kWh/hr)", "Trend vs. Earlier Period"],
                color_discrete_map={
                    "🥇 Gold Efficient": "#22C55E",
                    "🥈 Silver Efficient": "#38BDF8",
                    "🥉 Bronze Efficient": "#F59E0B",
                    "🔧 Needs Improvement": "#EF4444",
                },
                title="Top Ranked Campus Rooms by Green Efficiency Score",
            )
            fig_rlb.update_traces(texttemplate="%{text:.1f}", textposition="outside")
            fig_rlb.update_layout(yaxis=dict(range=[0, 112]), height=380, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_rlb)
            st.plotly_chart(fig_rlb, use_container_width=True)
        else:
            st.info("No eligible rooms to chart under current minimum observation threshold.")

    with vc2:
        st.subheader("🏛️ Campus Block Efficiency Comparison")
        eligible_blocks = block_lb[block_lb["Rank"] != "Unranked"]
        if not eligible_blocks.empty:
            fig_blb = px.bar(
                eligible_blocks,
                x="Block Name",
                y="Efficiency Score",
                color="Performance Tier",
                text="Efficiency Score",
                hover_data=["Est. Wasted (kWh)", "Waste Incidents", "Clean Audit Rate (%)", "Trend vs. Earlier Period"],
                color_discrete_map={
                    "🥇 Gold Efficient": "#22C55E",
                    "🥈 Silver Efficient": "#38BDF8",
                    "🥉 Bronze Efficient": "#F59E0B",
                    "🔧 Needs Improvement": "#EF4444",
                },
                title="Campus Block-Wise Green Efficiency Score",
            )
            fig_blb.update_traces(texttemplate="%{text:.1f}", textposition="outside")
            fig_blb.update_layout(yaxis=dict(range=[0, 112]), xaxis_tickangle=-20, height=380, margin=dict(l=20, r=20, t=40, b=20))
            _style_fig(fig_blb)
            st.plotly_chart(fig_blb, use_container_width=True)
        else:
            st.info("No eligible blocks to chart under current minimum observation threshold.")

    # Tabs for Room-Wise & Block-Wise Tables + Exports
    tab_lb_room, tab_lb_block = st.tabs(["🚪 Room-Wise Leaderboard", "🏛️ Campus Block-Wise Leaderboard"])

    def _style_lb_row(r):
        tier = r["Performance Tier"]
        if tier == "🥇 Gold Efficient":
            return ["background-color: rgba(34, 197, 94, 0.20); font-weight: 600;"] * len(r)
        if tier == "🥈 Silver Efficient":
            return ["background-color: rgba(56, 189, 248, 0.16);"] * len(r)
        if tier == "🥉 Bronze Efficient":
            return ["background-color: rgba(245, 158, 11, 0.16);"] * len(r)
        if tier == "🔧 Needs Improvement":
            return ["background-color: rgba(239, 68, 68, 0.20);"] * len(r)
        return ["background-color: rgba(107, 114, 128, 0.14);"] * len(r)

    with tab_lb_room:
        st.dataframe(
            room_lb.style.apply(_style_lb_row, axis=1).format({
                "Efficiency Score": "{:.1f}",
                "Clean Audit Rate (%)": "{:.1f}%",
                "Incident Rate (%)": "{:.1f}%",
                "Est. Wasted (kWh)": "{:.3f}",
                "Est. Cost (INR)": "₹{:.2f}",
                "Est. Waste / Obs (kWh)": "{:.3f}",
                "Est. Waste / Hour (kWh/hr)": "{:.4f}",
            }),
            use_container_width=True,
            height=400,
        )
        st.download_button(
            label="📤 Export Room-Wise Leaderboard as CSV",
            data=room_lb.to_csv(index=False),
            file_name="campus_green_room_leaderboard.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with tab_lb_block:
        st.dataframe(
            block_lb.style.apply(_style_lb_row, axis=1).format({
                "Efficiency Score": "{:.1f}",
                "Clean Audit Rate (%)": "{:.1f}%",
                "Incident Rate (%)": "{:.1f}%",
                "Est. Wasted (kWh)": "{:.3f}",
                "Est. Cost (INR)": "₹{:.2f}",
                "Est. Waste / Obs (kWh)": "{:.3f}",
                "Est. Waste / Hour (kWh/hr)": "{:.4f}",
            }),
            use_container_width=True,
            height=300,
        )
        st.download_button(
            label="📤 Export Block-Wise Leaderboard as CSV",
            data=block_lb.to_csv(index=False),
            file_name="campus_green_block_leaderboard.csv",
            mime="text/csv",
            use_container_width=True,
        )


# =============================================================
# VIEW 1: ENERGY ANALYTICS DASHBOARD
# =============================================================
elif nav_mode == "📊 Energy Analytics Dashboard":

    _render_page_header(
        "Campus Energy Intelligence",
        "⚡ Campus Energy Waste Analytics Dashboard",
        "Analyze electricity wastage across classrooms, computer labs, and academic halls caused by active lighting and fans in unoccupied spaces.",
        accent="#22C55E"
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records in Working Dataset",
            "Load Demo Mode, add records in Data Collection, or generate a sample dataset below.",
            key_prefix="analytics"
        )
        if st.button("🎲 Generate Sample Dataset Now", type="primary"):
            sim_df = generate_synthetic_observations(num_records=120, seed=42)
            st.session_state.observations_df = sim_df
            save_observations_to_file(sim_df)
            st.rerun()
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = len(raw_df[raw_df["Data Source"] == "SIMULATED DATA"])
    real_recs = total_recs - sim_recs

    if sim_recs > 0 and real_recs == 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Synthetically generated campus schedule & energy audit observations.</div>',
            unsafe_allow_html=True
        )
    elif sim_recs > 0 and real_recs > 0:
        st.markdown(
            f'<div class="badge-simulated">ℹ️ HYBRID DATASET — {real_recs} Real/Uploaded records and {sim_recs} SIMULATED DATA records.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Displaying 100% field recorded / uploaded observations.</div>',
            unsafe_allow_html=True
        )

    st.write("")

    # ---------------------------------------------------------
    # Dashboard Filters Section
    # ---------------------------------------------------------
    with st.expander("🔍 Interactive Dashboard Filters", expanded=True):
        col_f1, col_f2, col_f3, col_f4 = st.columns(4)

        # Date range detection
        date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
        min_date = date_series.min().date() if not date_series.empty else date.today()
        max_date = date_series.max().date() if not date_series.empty else date.today()

        with col_f1:
            date_filter = st.date_input(
                "Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                help="Filter observation records by date interval."
            )

        with col_f2:
            room_type_options = ["All"] + sorted(list(raw_df["Room Type"].dropna().unique()))
            selected_room_type = st.selectbox("Room Type", options=room_type_options)

        with col_f3:
            block_options = ["All"] + sorted(list(raw_df["Block Name"].dropna().unique()))
            selected_block = st.selectbox("Campus Block", options=block_options)

        with col_f4:
            available_rooms = sorted(list(raw_df["Room Number"].dropna().unique()))
            selected_rooms = st.multiselect("Specific Room(s)", options=available_rooms, default=[])

    # Apply Filters
    df_filtered = raw_df.copy()

    # Apply Date Filter
    if isinstance(date_filter, (tuple, list)) and len(date_filter) == 2:
        start_d, end_d = date_filter
        df_filtered["_parsed_date"] = pd.to_datetime(df_filtered["Observation Date"], errors="coerce").dt.date
        df_filtered = df_filtered[
            (df_filtered["_parsed_date"] >= start_d) & (df_filtered["_parsed_date"] <= end_d)
        ].drop(columns=["_parsed_date"])

    # Apply Room Type Filter
    if selected_room_type != "All":
        df_filtered = df_filtered[df_filtered["Room Type"] == selected_room_type]

    # Apply Block Filter
    if selected_block != "All":
        df_filtered = df_filtered[df_filtered["Block Name"] == selected_block]

    # Apply Room Numbers Filter
    if selected_rooms:
        df_filtered = df_filtered[df_filtered["Room Number"].isin(selected_rooms)]

    if df_filtered.empty:
        st.info("No records match the selected filter criteria. Please broaden your filter selections.")
        st.stop()

    # ---------------------------------------------------------
    # Core Computations via analysis.py
    # ---------------------------------------------------------
    computed_df = analysis.compute_energy_waste_records(df_filtered, tariff_inr_per_kwh=tariff_input)
    summary_stats = analysis.calculate_overall_waste_summary(df_filtered, tariff_inr_per_kwh=tariff_input)
    rooms_waste_df = analysis.analyze_waste_by_room(df_filtered, tariff_inr_per_kwh=tariff_input)
    types_waste_df = analysis.analyze_waste_by_room_type(df_filtered, tariff_inr_per_kwh=tariff_input)
    time_waste_df = analysis.analyze_waste_by_time_period(df_filtered, tariff_inr_per_kwh=tariff_input)
    daily_waste_df = analysis.analyze_daily_waste_trends(df_filtered, tariff_inr_per_kwh=tariff_input)

    total_rooms_monitored = df_filtered["Room Number"].nunique()
    empty_room_observations = int((computed_df["Is_Empty"]).sum())

    # ---------------------------------------------------------
    # KPI Summary Cards
    # ---------------------------------------------------------
    st.markdown("### 📌 Key Performance Indicators")
    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5, kpi_col6 = st.columns(6)

    with kpi_col1:
        st.metric("Rooms Monitored", f"{total_rooms_monitored}", help="Unique rooms audited in filtered dataset")
    with kpi_col2:
        st.metric("Total Observations", f"{summary_stats['total_observations']}", help="Total observation time windows recorded")
    with kpi_col3:
        st.metric("Empty Observations", f"{empty_room_observations}", help="Occasions where rooms were completely vacant")
    with kpi_col4:
        st.metric(
            "Waste Incidents",
            f"{summary_stats['total_waste_incidents']}",
            delta=f"{summary_stats['waste_incident_rate_pct']}% of audits",
            delta_color="inverse",
            help="Incidents where appliances were left running in empty rooms"
        )
    with kpi_col5:
        st.metric(
            "Wasted Energy",
            f"{summary_stats['total_wasted_kwh']:.2f} kWh",
            help=f"Lights: {summary_stats['wasted_lights_kwh']:.2f} kWh | Fans: {summary_stats['wasted_fans_kwh']:.2f} kWh"
        )
    with kpi_col6:
        st.metric(
            "Estimated Loss",
            f"₹{summary_stats['total_wasted_cost_inr']:.2f}",
            help=f"At tariff of ₹{tariff_input:.2f} per kWh"
        )

    st.divider()

    # ---------------------------------------------------------
    # Visualizations Section
    # ---------------------------------------------------------
    st.markdown("### 📈 Campus Energy Inefficiency Visualizations")

    # ROW 1: Energy Waste by Room & Top 5 Waste Producing Rooms
    row1_col1, row1_col2 = st.columns(2)

    with row1_col1:
        st.subheader("1. Energy Waste by Room")
        if not rooms_waste_df.empty and rooms_waste_df["Total Wasted (kWh)"].sum() > 0:
            fig_room = px.bar(
                rooms_waste_df.head(15),
                x="Room Number",
                y="Total Wasted (kWh)",
                color="Block Name",
                hover_data=["Waste Incidents", "Wasted Cost (INR)", "Incident Rate (%)"],
                title="Total Energy Wasted by Individual Room (kWh)",
                labels={"Total Wasted (kWh)": "Wasted Energy (kWh)", "Room Number": "Room"},
                color_discrete_sequence=["#22C55E", "#38BDF8", "#8B5CF6", "#4ADE80", "#60A5FA", "#A78BFA"]
            )
            fig_room.update_layout(xaxis_tickangle=-45, margin=dict(l=20, r=20, t=40, b=20), height=380)
            _style_fig(fig_room)
            st.plotly_chart(fig_room, use_container_width=True)
        else:
            st.info("No energy waste detected across rooms for the current filter selection.")

    with row1_col2:
        st.subheader("6. Top 5 Rooms Producing Most Waste")
        top5_df = rooms_waste_df.head(5)
        if not top5_df.empty and top5_df["Total Wasted (kWh)"].sum() > 0:
            fig_top5 = px.bar(
                top5_df,
                y="Room Number",
                x="Total Wasted (kWh)",
                orientation="h",
                text="Total Wasted (kWh)",
                color="Total Wasted (kWh)",
                color_continuous_scale="Reds",
                hover_data=["Block Name", "Waste Incidents", "Wasted Cost (INR)"],
                title="Top 5 Critical Waste Culprits (kWh)",
                labels={"Total Wasted (kWh)": "Wasted Energy (kWh)", "Room Number": "Room"}
            )
            fig_top5.update_layout(
                yaxis=dict(autorange="reversed"),
                margin=dict(l=20, r=20, t=40, b=20),
                height=380,
                coloraxis_showscale=False
            )
            fig_top5.update_traces(texttemplate="%{text:.2f} kWh", textposition="outside")
            _style_fig(fig_top5)
            st.plotly_chart(fig_top5, use_container_width=True)
        else:
            st.info("No high-waste rooms detected.")

    # ROW 2: Waste by Room Type & Lights vs Fans Breakdown
    row2_col1, row2_col2 = st.columns(2)

    with row2_col1:
        st.subheader("2. Energy Waste by Room Type")
        if not types_waste_df.empty and types_waste_df["Total Wasted (kWh)"].sum() > 0:
            fig_type = px.pie(
                types_waste_df,
                values="Total Wasted (kWh)",
                names="Room Type",
                hole=0.42,
                title="Proportion of Total Energy Waste by Room Classification",
                color_discrete_sequence=["#22C55E", "#38BDF8", "#8B5CF6", "#4ADE80", "#60A5FA", "#A78BFA"]
            )
            fig_type.update_traces(textposition="inside", textinfo="percent+label")
            fig_type.update_layout(margin=dict(l=20, r=20, t=40, b=20), height=360)
            _style_fig(fig_type)
            st.plotly_chart(fig_type, use_container_width=True)
        else:
            st.info("No room type waste records available.")

    with row2_col2:
        st.subheader("4. Lights Waste vs. Fans Waste")
        lights_kwh = summary_stats["wasted_lights_kwh"]
        fans_kwh = summary_stats["wasted_fans_kwh"]

        if (lights_kwh + fans_kwh) > 0:
            appliance_df = pd.DataFrame({
                "Appliance": ["Lighting Inefficiency", "Fan Inefficiency"],
                "Wasted_kWh": [lights_kwh, fans_kwh],
                "Cost_INR": [
                    round(lights_kwh * tariff_input, 2),
                    round(fans_kwh * tariff_input, 2)
                ]
            })
            fig_app = px.bar(
                appliance_df,
                x="Appliance",
                y="Wasted_kWh",
                color="Appliance",
                text="Wasted_kWh",
                hover_data=["Cost_INR"],
                title="Wasted Energy: Lights vs. Fans (kWh)",
                color_discrete_map={"Lighting Inefficiency": "#F59E0B", "Fan Inefficiency": "#38BDF8"},
                labels={"Wasted_kWh": "Wasted Energy (kWh)"}
            )
            fig_app.update_traces(texttemplate="%{text:.2f} kWh", textposition="outside")
            fig_app.update_layout(showlegend=False, margin=dict(l=20, r=20, t=40, b=20), height=360)
            _style_fig(fig_app)
            st.plotly_chart(fig_app, use_container_width=True)
        else:
            st.info("Zero wasted appliance energy detected.")

    # ROW 3: Waste by Time of Day & Daily Waste Trends
    row3_col1, row3_col2 = st.columns(2)

    with row3_col1:
        st.subheader("3. Energy Waste by Time of Day")
        if not time_waste_df.empty and time_waste_df["Total Wasted (kWh)"].sum() > 0:
            fig_time = px.bar(
                time_waste_df,
                x="Time Period",
                y=["Wasted Lights (kWh)", "Wasted Fans (kWh)"],
                barmode="stack",
                title="Temporal Waste Distribution Across Operational Shifts (kWh)",
                labels={"value": "Wasted Energy (kWh)", "variable": "Appliance Group"},
                color_discrete_sequence=["#F59E0B", "#38BDF8"]
            )
            fig_time.update_layout(margin=dict(l=20, r=20, t=40, b=20), height=360, legend_title="")
            _style_fig(fig_time)
            st.plotly_chart(fig_time, use_container_width=True)
        else:
            st.info("No time period waste records available.")

    with row3_col2:
        st.subheader("5. Daily Waste Trends")
        if not daily_waste_df.empty and daily_waste_df["Total Wasted (kWh)"].sum() > 0:
            fig_daily = go.Figure()
            fig_daily.add_trace(go.Scatter(
                x=daily_waste_df["Observation Date"],
                y=daily_waste_df["Total Wasted (kWh)"],
                mode="lines+markers",
                name="Wasted Energy (kWh)",
                line=dict(color="#22C55E", width=3),
                marker=dict(size=6)
            ))
            fig_daily.add_trace(go.Bar(
                x=daily_waste_df["Observation Date"],
                y=daily_waste_df["Waste Incidents"],
                name="Incident Count",
                yaxis="y2",
                marker=dict(color="rgba(239, 68, 68, 0.35)")
            ))
            fig_daily.update_layout(
                title="Daily Timeline: Total Waste (kWh) & Incident Counts",
                xaxis=dict(title="Observation Date"),
                yaxis=dict(title="Energy Wasted (kWh)", side="left"),
                yaxis2=dict(title="Incidents Count", overlaying="y", side="right", showgrid=False),
                margin=dict(l=20, r=20, t=40, b=20),
                height=360,
                legend=dict(x=0.01, y=0.99)
            )
            _style_fig(fig_daily)
            st.plotly_chart(fig_daily, use_container_width=True)
        else:
            st.info("Daily timeline trend requires multi-day observations.")

    # ROW 4: Empty Rooms with Lights or Fans ON (Status Breakdown)
    st.subheader("7. Empty Rooms with Lights or Fans ON (Active Waste Audit)")
    empty_waste_records = computed_df[computed_df["Is_Waste_Incident"]]

    if not empty_waste_records.empty:
        col_w1, col_w2 = st.columns([1, 2])
        with col_w1:
            cat_counts = empty_waste_records["Waste_Category"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Incident Count"]
            fig_cat = px.pie(
                cat_counts,
                values="Incident Count",
                names="Category",
                title="Distribution of Waste Scenarios",
                color="Category",
                color_discrete_map={
                    "Both Lights & Fans": "#EF4444",
                    "Lights Only": "#F59E0B",
                    "Fans Only": "#38BDF8"
                }
            )
            fig_cat.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=340)
            _style_fig(fig_cat)
            st.plotly_chart(fig_cat, use_container_width=True)

        with col_w2:
            st.markdown("##### 🚨 Active Waste Incidents Log")
            display_cols = [
                "Observation Date", "Observation Time", "Block Name", "Room Number",
                "Room Type", "Waste_Category", "Duration (Minutes)",
                "Total_Wasted_kWh", "Wasted_Cost_INR"
            ]
            st_df = empty_waste_records[display_cols].rename(columns={
                "Waste_Category": "Waste Scenario",
                "Total_Wasted_kWh": "Wasted (kWh)",
                "Wasted_Cost_INR": "Cost (₹)"
            })
            st.dataframe(st_df, use_container_width=True, height=300)
    else:
        st.success("🎉 No active energy waste incidents detected under current filter selection.")


# =============================================================
# VIEW 2: WASTE PRIORITY RANKING
# =============================================================
elif nav_mode == "🎯 Waste Priority Ranking":

    _render_page_header(
        "Intervention Prioritization",
        "🎯 Campus Waste Priority Ranking",
        "A multi-factor prioritization engine designed for facility managers to identify which campus spaces require urgent intervention, automated timers, motion sensors, or awareness campaigns.",
        accent="#F59E0B"
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or navigate to Data Collection & Ingestion to add audit records.",
            key_prefix="analysis_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = len(raw_df[raw_df["Data Source"] == "SIMULATED DATA"])
    if sim_recs > 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Rankings generated from synthetic audit observations.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Rankings based on recorded field observations.</div>',
            unsafe_allow_html=True
        )

    st.write("")

    # Filter section for Priority Rankings
    with st.expander("🔍 Filter Priority Ranking Scope", expanded=True):
        col_rf1, col_rf2, col_rf3, col_rf4 = st.columns(4)

        date_series = pd.to_datetime(raw_df["Observation Date"], errors="coerce").dropna()
        min_date = date_series.min().date() if not date_series.empty else date.today()
        max_date = date_series.max().date() if not date_series.empty else date.today()

        with col_rf1:
            rank_date_filter = st.date_input(
                "Audit Period",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="rank_date_filter"
            )

        with col_rf2:
            rank_room_types = ["All"] + sorted(list(raw_df["Room Type"].dropna().unique()))
            selected_rank_type = st.selectbox("Room Classification", options=rank_room_types, key="rank_type_filter")

        with col_rf3:
            rank_blocks = ["All"] + sorted(list(raw_df["Block Name"].dropna().unique()))
            selected_rank_block = st.selectbox("Campus Block", options=rank_blocks, key="rank_block_filter")

        with col_rf4:
            priority_filter = st.selectbox(
                "Filter by Priority Tier",
                options=["All Tiers", "HIGH PRIORITY", "MEDIUM PRIORITY", "LOW PRIORITY"],
                index=0
            )

    # Apply Filters to dataset
    df_rank_filtered = raw_df.copy()

    if isinstance(rank_date_filter, (tuple, list)) and len(rank_date_filter) == 2:
        start_d, end_d = rank_date_filter
        df_rank_filtered["_parsed_date"] = pd.to_datetime(df_rank_filtered["Observation Date"], errors="coerce").dt.date
        df_rank_filtered = df_rank_filtered[
            (df_rank_filtered["_parsed_date"] >= start_d) & (df_rank_filtered["_parsed_date"] <= end_d)
        ].drop(columns=["_parsed_date"])

    if selected_rank_type != "All":
        df_rank_filtered = df_rank_filtered[df_rank_filtered["Room Type"] == selected_rank_type]

    if selected_rank_block != "All":
        df_rank_filtered = df_rank_filtered[df_rank_filtered["Block Name"] == selected_rank_block]

    if df_rank_filtered.empty:
        st.info("No observation records match the selected filter criteria.")
        st.stop()

    # Calculate Priority Rankings
    full_ranking_df = analysis.calculate_waste_priority_rankings(
        df_rank_filtered,
        tariff_inr_per_kwh=st.session_state.tariff_rate
    )

    if full_ranking_df.empty:
        st.info("No rooms found in the selected dataset.")
        st.stop()

    # Filter by Priority Tier if chosen
    display_ranking_df = full_ranking_df.copy()
    if priority_filter != "All Tiers":
        display_ranking_df = display_ranking_df[display_ranking_df["Priority Category"] == priority_filter]

    # Priority Summary Metrics
    high_count = int((full_ranking_df["Priority Category"] == "HIGH PRIORITY").sum())
    med_count = int((full_ranking_df["Priority Category"] == "MEDIUM PRIORITY").sum())
    low_count = int((full_ranking_df["Priority Category"] == "LOW PRIORITY").sum())
    total_wasted_cost = full_ranking_df["Wasted Cost (INR)"].sum()

    st.markdown("### 🚦 Priority Distribution Overview")
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)

    with p_col1:
        st.metric(
            "🔴 High Priority Rooms",
            f"{high_count}",
            delta="Immediate Action Required" if high_count > 0 else "None",
            delta_color="inverse"
        )
    with p_col2:
        st.metric("🟡 Medium Priority Rooms", f"{med_count}", help="Scheduled inspection & occupancy checks recommended")
    with p_col3:
        st.metric("🟢 Low Priority Rooms", f"{low_count}", help="Optimal behavior or negligible waste")
    with p_col4:
        st.metric(
            "Total Potential Savings",
            f"₹{total_wasted_cost:,.2f}",
            help=f"Estimated institutional savings achievable at ₹{st.session_state.tariff_rate:.2f}/kWh"
        )

    st.write("")

    # Transparent Scoring Methodology Accordion
    with st.expander("📖 Transparent Multi-Factor Priority Scoring Model (0 - 100 Points)", expanded=False):
        st.markdown(
            """
            To avoid arbitrary or opaque rankings, rooms are evaluated using a normalized multi-criteria formula:
            
            $$\\text{Priority Score} = (\\text{Norm}_{\\text{kWh}} \\times 40) + (\\text{Norm}_{\\text{Cost}} \\times 25) + (\\text{Norm}_{\\text{Incidents}} \\times 20) + (\\text{Norm}_{\\text{Duration}} \\times 15)$$
            
            - **Wasted Energy (40% Weight)**: Directly penalizes heavy grid draw from high-wattage equipment.
            - **Financial Loss (25% Weight)**: Quantifies economic waste using the configured tariff (₹/kWh).
            - **Incident Frequency (20% Weight)**: Captures habitual negligence and recurring human behavior patterns.
            - **Cumulative Duration (15% Weight)**: Measures hours unattended appliances were left running.
            
            **Priority Categorization Thresholds**:
            - 🔴 **HIGH PRIORITY**: Score $\\ge 55$ points (High drain or prolonged unmonitored operation).
            - 🟡 **MEDIUM PRIORITY**: $25 \\le$ Score $< 55$ points (Recurring waste with moderate wattage).
            - 🟢 **LOW PRIORITY**: Score $< 25$ points or $0$ kWh waste (Isolated or no waste detected).
            
            *Note: All numerical outputs are **estimates** based on observation intervals and connected loads.*
            """
        )

    # Visual Priority Ranking Chart
    st.subheader("📊 Visual Room Priority Ranking Chart")
    plot_df = full_ranking_df.head(15).copy()

    if not plot_df.empty and plot_df["Total Wasted (kWh)"].sum() > 0:
        fig_rank = px.bar(
            plot_df,
            x="Room Number",
            y="Priority Score",
            color="Priority Category",
            text="Priority Score",
            hover_data=[
                "Block Name", "Room Type", "Total Wasted (kWh)",
                "Wasted Cost (INR)", "Waste Incidents", "Primary Reason"
            ],
            title="Room Priority Scores and Severity Tiers (Top 15 Rooms)",
            color_discrete_map={
                "HIGH PRIORITY": "#EF4444",
                "MEDIUM PRIORITY": "#F59E0B",
                "LOW PRIORITY": "#22C55E"
            },
            labels={"Priority Score": "Priority Score (0-100)", "Room Number": "Campus Room"}
        )
        fig_rank.update_traces(textposition="outside")
        fig_rank.update_layout(yaxis=dict(range=[0, 110]), margin=dict(l=20, r=20, t=40, b=20), height=380)
        _style_fig(fig_rank)
        st.plotly_chart(fig_rank, use_container_width=True)
    else:
        st.info("No rooms have priority scores greater than zero.")

    # High-Waste Rooms Spotlight
    st.subheader("📋 Ranked Campus Rooms Priority Table")
    st.caption("Rooms sorted by overall priority score, wasted energy, and incident frequency.")

    # Table formatting and color highlighting
    def highlight_priority_rows(row):
        cat = row["Priority Category"]
        if cat == "HIGH PRIORITY":
            return ["background-color: rgba(239, 68, 68, 0.22); font-weight: 600;"] * len(row)
        elif cat == "MEDIUM PRIORITY":
            return ["background-color: rgba(245, 158, 11, 0.18);"] * len(row)
        else:
            return ["background-color: rgba(34, 197, 94, 0.14);"] * len(row)

    styled_table = display_ranking_df.style.apply(highlight_priority_rows, axis=1).format({
        "Priority Score": "{:.1f}",
        "Total Wasted (kWh)": "{:.3f}",
        "Wasted Cost (INR)": "₹{:.2f}",
        "Incident Rate (%)": "{:.1f}%"
    })

    st.dataframe(
        styled_table,
        use_container_width=True,
        height=420
    )

    # CSV Export
    st.write("")
    col_rk_exp1, col_rk_exp2 = st.columns([2, 2])
    with col_rk_exp1:
        rank_csv = display_ranking_df.to_csv(index=False)
        st.download_button(
            label="📤 Export Priority Rankings as CSV",
            data=rank_csv,
            file_name="campus_energy_waste_priority_rankings.csv",
            mime="text/csv",
            use_container_width=True
        )
    with col_rk_exp2:
        st.caption(
            "💡 **Facility Action Tip**: Assign student green volunteers or smart motion sensors first to "
            f"**{high_count} HIGH PRIORITY** rooms to achieve the fastest return on energy conservation."
        )


# =============================================================
# VIEW 3: ACTIONABLE RECOMMENDATIONS
# =============================================================
elif nav_mode == "💡 Actionable Recommendations":

    _render_page_header(
        "Evidence-Based Interventions",
        "💡 Data-Driven Energy Recommendations",
        "Actionable, evidence-based conservation policies and hardware recommendations dynamically generated from observed campus energy waste patterns.",
        accent="#22C55E"
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or navigate to Data Collection & Ingestion to add audit records.",
            key_prefix="analysis_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = len(raw_df[raw_df["Data Source"] == "SIMULATED DATA"])
    if sim_recs > 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Recommendations derived from synthetic audit logs.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Recommendations formulated from empirical field observations.</div>',
            unsafe_allow_html=True
        )

    st.write("")

    # Filter recommendations scope
    with st.expander("🔍 Filter Recommendations Scope", expanded=False):
        col_rec1, col_rec2 = st.columns(2)
        with col_rec1:
            cat_filter = st.selectbox(
                "Filter by Action Category",
                options=[
                    "All Categories",
                    "Infrastructure & Hardware",
                    "Behavioral & Governance",
                    "Policy & Operational Routine",
                    "Scheduling & Scheduling Routine",
                    "Benchmarking & Commendation",
                    "Operational Excellence"
                ]
            )
        with col_rec2:
            prio_filter = st.selectbox(
                "Filter by Impact Priority",
                options=["All Priorities", "CRITICAL", "HIGH", "MEDIUM", "LOW / COMMENDATION"]
            )

    # Generate recommendations from live dataset
    recs_list = recommendations.generate_energy_recommendations(
        raw_df,
        tariff_inr_per_kwh=st.session_state.tariff_rate
    )

    # Apply filters
    filtered_recs = recs_list.copy()
    if cat_filter != "All Categories":
        filtered_recs = [r for r in filtered_recs if r["category"] == cat_filter]
    if prio_filter != "All Priorities":
        filtered_recs = [r for r in filtered_recs if r["priority"] == prio_filter]

    # Metrics Row
    crit_count = sum(1 for r in recs_list if r["priority"] == "CRITICAL")
    high_count = sum(1 for r in recs_list if r["priority"] == "HIGH")
    med_count = sum(1 for r in recs_list if r["priority"] == "MEDIUM")
    low_count = sum(1 for r in recs_list if r["priority"] == "LOW / COMMENDATION")

    st.markdown("### 📋 Executive Recommendations Overview")
    r_col1, r_col2, r_col3, r_col4 = st.columns(4)
    with r_col1:
        st.metric("Critical Interventions", f"{crit_count}", help="Immediate hardware or panel checks")
    with r_col2:
        st.metric("High-Impact Policies", f"{high_count}", help="Operational schedule sweeps & responsibility rules")
    with r_col3:
        st.metric("Medium-Priority Actions", f"{med_count}", help="Appliance-specific protocols and timers")
    with r_col4:
        st.metric("Model Benchmarks", f"{low_count}", help="Zero-waste spaces recognized for good habits")

    st.caption("ℹ️ *All estimated savings are non-guaranteed approximations derived from audit observations.*")
    st.divider()

    if not filtered_recs:
        st.info("No recommendations match the selected category and priority filter.")
    else:
        # Display recommendations cards (Dark SaaS Styling)
        for rec in filtered_recs:
            prio = rec["priority"]
            if prio == "CRITICAL":
                border_color = "#EF4444"
                badge_bg = "rgba(239, 68, 68, 0.18)"
                badge_fg = "#FCA5A5"
                icon = "🚨"
            elif prio == "HIGH":
                border_color = "#F59E0B"
                badge_bg = "rgba(245, 158, 11, 0.18)"
                badge_fg = "#FCD34D"
                icon = "⚡"
            elif prio == "MEDIUM":
                border_color = "#38BDF8"
                badge_bg = "rgba(56, 189, 248, 0.18)"
                badge_fg = "#7DD3FC"
                icon = "🔧"
            else:
                border_color = "#22C55E"
                badge_bg = "rgba(34, 197, 94, 0.18)"
                badge_fg = "#86EFAC"
                icon = "🌱"

            st.markdown(
                f"""
                <div style="
                    border-left: 5px solid {border_color};
                    background-color: #1F2937;
                    border-radius: 12px;
                    padding: 18px 22px;
                    margin-bottom: 18px;
                    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.20);
                    border-top: 1px solid #374151;
                    border-right: 1px solid #374151;
                    border-bottom: 1px solid #374151;
                ">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 8px;">
                        <span style="font-weight: 700; font-size: 1.08rem; color: #F9FAFB;">{icon} {rec['title']}</span>
                        <div>
                            <span style="background-color: {badge_bg}; color: {badge_fg}; font-size: 0.76rem; font-weight: 700; padding: 4px 10px; border-radius: 12px; margin-right: 6px;">
                                {rec['priority']}
                            </span>
                            <span style="background-color: rgba(139, 92, 246, 0.16); color: #C4B5FD; font-size: 0.76rem; font-weight: 600; padding: 4px 10px; border-radius: 12px;">
                                {rec['category']}
                            </span>
                        </div>
                    </div>
                    <div style="font-size: 0.86rem; color: #9CA3AF; margin-bottom: 10px;">
                        <strong style="color:#D1D5DB;">Target Focus:</strong> {rec['target']}
                    </div>
                    <div style="margin-bottom: 12px; font-size: 0.91rem; color: #E5E7EB; line-height: 1.5;">
                        <strong style="color:#F9FAFB;">Data-Backed Rationale:</strong> {rec['reason']}
                    </div>
                    <div style="background-color: #111827; border: 1px solid #374151; border-left: 3px solid #38BDF8; padding: 10px 14px; border-radius: 8px; margin-bottom: 10px; font-size: 0.88rem; color: #D1D5DB;">
                        <strong style="color:#F9FAFB;">Recommended Implementation Actions:</strong><br/>
                        {rec['proposed_action'].replace(chr(10), '<br/>')}
                    </div>
                    <div style="font-size: 0.87rem; color: #4ADE80; font-weight: 600;">
                        💡 <strong>Potential Benefit:</strong> {rec['potential_benefit']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    # Export Recommendations as CSV
    st.divider()
    recs_df = pd.DataFrame(recs_list)
    recs_csv = recs_df.to_csv(index=False)
    st.download_button(
        label="📤 Export All Energy Recommendations as CSV",
        data=recs_csv,
        file_name="campus_energy_recommendations.csv",
        mime="text/csv",
        use_container_width=True
    )


# =============================================================
# VIEW 4: ENERGY SAVINGS SIMULATOR
# =============================================================
elif nav_mode == "💰 Energy Savings Simulator":

    _render_page_header(
        "Scenario & Financial Modeling",
        "💰 Campus Energy Savings Simulator",
        "Model potential electricity conservation scenarios, estimate financial return on investment, and explore responsible monthly and annual utility bill reductions.",
        accent="#22C55E"
    )

    raw_df = st.session_state.observations_df

    if raw_df.empty:
        _render_empty_state(
            "No Observation Records Available",
            "Load Demo Mode or navigate to Data Collection & Ingestion to add audit records.",
            key_prefix="analysis_module"
        )
        st.stop()

    # Data Source Origin Banner
    total_recs = len(raw_df)
    sim_recs = len(raw_df[raw_df["Data Source"] == "SIMULATED DATA"])
    if sim_recs > 0:
        st.markdown(
            '<div class="badge-simulated">⚠️ DISPLAYING SIMULATED DATA — Savings modelled from synthetic audit patterns.</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="badge-real">✅ VERIFIED AUDIT DATA — Savings projected from empirical field audit observations.</div>',
            unsafe_allow_html=True
        )

    st.write("")

    # Interactive Simulation Controller
    if "sim_target_reduction" not in st.session_state:
        st.session_state.sim_target_reduction = 35

    def _set_sim_target(val: int) -> None:
        st.session_state.sim_target_reduction = val

    st.subheader("🎛️ Interactive Reduction Target Control")
    col_sim_ctrl1, col_sim_ctrl2 = st.columns([3, 1])

    with col_sim_ctrl1:
        target_reduction = st.slider(
            "Target Energy Waste Reduction (%):",
            min_value=0,
            max_value=100,
            step=5,
            key="sim_target_reduction",
            help="Select the targeted percentage of observed energy waste to eliminate through policy or sensors."
        )

    with col_sim_ctrl2:
        st.metric(
            label="Applied Tariff Rate",
            value=f"₹{st.session_state.tariff_rate:.2f} / kWh",
            help="Tariff can be adjusted from the sidebar."
        )

    # Quick scenario presets
    st.markdown("###### Quick Scenario Presets:")
    col_pre1, col_pre2, col_pre3, col_pre4 = st.columns(4)
    with col_pre1:
        st.button("🌱 Conservative (15%)", on_click=_set_sim_target, args=(15,), use_container_width=True)
    with col_pre2:
        st.button("⚡ Moderate / Policy (35%)", on_click=_set_sim_target, args=(35,), use_container_width=True)
    with col_pre3:
        st.button("🚀 Aggressive / Sensors (60%)", on_click=_set_sim_target, args=(60,), use_container_width=True)
    with col_pre4:
        st.button("🎯 Zero-Waste Goal (100%)", on_click=_set_sim_target, args=(100,), use_container_width=True)

    # Run Simulation Logic
    sim_results = analysis.simulate_energy_savings(
        raw_df,
        reduction_percentage=float(target_reduction),
        tariff_inr_per_kwh=float(st.session_state.tariff_rate)
    )

    st.divider()

    # Key Simulated Metric Cards
    st.markdown(f"### 📊 Simulation Outcomes at **{target_reduction}% Waste Reduction**")
    m_col1, m_col2, m_col3, m_col4, m_col5 = st.columns(5)

    with m_col1:
        st.metric(
            "Sample Energy Saved",
            f"{sim_results['saved_kwh']:.2f} kWh",
            help=f"Eliminates {target_reduction}% of the {sim_results['baseline_wasted_kwh']:.2f} kWh audit waste"
        )
    with m_col2:
        st.metric(
            "Sample Cost Saved",
            f"₹{sim_results['saved_cost_inr']:,.2f}",
            help=f"Direct financial savings during the {sim_results['audit_days_count']} observation days"
        )
    with m_col3:
        st.metric(
            "Remaining Waste",
            f"{sim_results['remaining_wasted_kwh']:.2f} kWh",
            delta=f"-{target_reduction}% reduction",
            delta_color="normal",
            help="Residual energy waste after intervention"
        )
    with m_col4:
        st.metric(
            "Projected Monthly Savings",
            f"₹{sim_results['projected_monthly_saved_inr']:,.2f}",
            help=f"Based on {sim_results['projected_monthly_saved_kwh']:.1f} kWh/month (24 operating days)"
        )
    with m_col5:
        st.metric(
            "Projected Annual Savings",
            f"₹{sim_results['projected_annual_saved_inr']:,.2f}",
            help=f"Based on {sim_results['projected_annual_saved_kwh']:.1f} kWh/year (240 academic days)"
        )

    st.caption("ℹ️ *All simulation figures are non-guaranteed estimates based on observational audit intervals and rated appliance wattages.*")
    st.write("")

    # Visual Comparison Charts
    st.markdown("### 📈 Visual Impact & Comparative Projections")
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.subheader("1. Before vs. After Intervention (kWh)")
        comp_df = pd.DataFrame({
            "State": [
                "1. Baseline Waste (Current)",
                "2. Potential Energy Saved",
                "3. Residual Remaining Waste"
            ],
            "Energy_kWh": [
                sim_results["baseline_wasted_kwh"],
                sim_results["saved_kwh"],
                sim_results["remaining_wasted_kwh"]
            ],
            "Cost_INR": [
                sim_results["baseline_wasted_cost_inr"],
                sim_results["saved_cost_inr"],
                sim_results["remaining_wasted_cost_inr"]
            ]
        })

        fig_comp = px.bar(
            comp_df,
            x="State",
            y="Energy_kWh",
            color="State",
            text="Energy_kWh",
            hover_data=["Cost_INR"],
            title=f"Sample Energy Impact Comparison at {target_reduction}% Reduction Target",
            color_discrete_map={
                "1. Baseline Waste (Current)": "#EF4444",
                "2. Potential Energy Saved": "#22C55E",
                "3. Residual Remaining Waste": "#F59E0B"
            },
            labels={"Energy_kWh": "Energy (kWh)", "State": "Intervention Phase"}
        )
        fig_comp.update_traces(texttemplate="%{text:.2f} kWh", textposition="outside")
        fig_comp.update_layout(showlegend=False, margin=dict(l=20, r=20, t=40, b=20), height=380)
        _style_fig(fig_comp)
        st.plotly_chart(fig_comp, use_container_width=True)

    with col_chart2:
        st.subheader("2. Multi-Scenario Sensitivity Analysis")
        # Generate multi-scenario comparison table & curve
        scenario_percentages = [10, 25, 40, 50, 75, 100]
        scenario_rows = []
        for p in scenario_percentages:
            res = analysis.simulate_energy_savings(raw_df, reduction_percentage=p, tariff_inr_per_kwh=st.session_state.tariff_rate)
            scenario_rows.append({
                "Target (%)": f"{p}%",
                "Reduction_Num": p,
                "Saved kWh": res["saved_kwh"],
                "Saved (₹)": res["saved_cost_inr"],
                "Monthly Saved (₹)": res["projected_monthly_saved_inr"],
                "Annual Saved (₹)": res["projected_annual_saved_inr"]
            })

        scenarios_df = pd.DataFrame(scenario_rows)
        fig_curve = go.Figure()
        fig_curve.add_trace(go.Bar(
            x=scenarios_df["Target (%)"],
            y=scenarios_df["Saved (₹)"],
            name="Sample Saved (₹)",
            marker_color="#38BDF8"
        ))
        fig_curve.add_trace(go.Scatter(
            x=scenarios_df["Target (%)"],
            y=scenarios_df["Annual Saved (₹)"],
            name="Projected Annual (₹)",
            yaxis="y2",
            line=dict(color="#22C55E", width=3),
            marker=dict(size=7)
        ))
        fig_curve.update_layout(
            title="Savings Sensitivity across Target Scenarios (10% - 100%)",
            xaxis=dict(title="Reduction Target"),
            yaxis=dict(title="Sample Cost Saved (₹)", side="left"),
            yaxis2=dict(title="Projected Annual Saved (₹)", overlaying="y", side="right", showgrid=False),
            margin=dict(l=20, r=20, t=40, b=20),
            height=380,
            legend=dict(x=0.01, y=0.99)
        )
        _style_fig(fig_curve)
        st.plotly_chart(fig_curve, use_container_width=True)

    # Detailed Multi-Scenario Table
    with st.expander("📋 View Comparative Multi-Scenario Projections Table", expanded=False):
        st.dataframe(
            scenarios_df[["Target (%)", "Saved kWh", "Saved (₹)", "Monthly Saved (₹)", "Annual Saved (₹)"]].style.format({
                "Saved kWh": "{:.2f}",
                "Saved (₹)": "₹{:,.2f}",
                "Monthly Saved (₹)": "₹{:,.2f}",
                "Annual Saved (₹)": "₹{:,.2f}"
            }),
            use_container_width=True
        )

    # Projection Methodology & Assumptions Transparency
    st.write("")
    with st.expander("📖 Responsible Projection Methodology & Assumptions", expanded=True):
        st.markdown(
            f"""
            ##### Why Projections Are Extrapolated Responsibly:
            Blindly scaling a single hour or day of audit logs to 365 days produces unrealistic claims. 
            This simulator applies academic operational reality:
            
            1. **Daily Run-Rate**:
               - Total baseline waste observed in dataset: **{sim_results['baseline_wasted_kwh']:.2f} kWh** (₹{sim_results['baseline_wasted_cost_inr']:,.2f}).
               - Unique audit days in dataset: **{sim_results['audit_days_count']} days**.
               - Average daily observed baseline waste: **{sim_results['projection_assumptions']['daily_observed_baseline_waste_kwh']:.2f} kWh / day**.
            
            2. **Academic Calendar Normalization**:
               - **Monthly Projections**: Based on **24 active operational days per month** (accounting for Sunday shutdowns and alternate Saturday closures).
               - **Annual Projections**: Based on **240 active academic days per year** (excluding semester breaks, exam vacations, and gazetted holidays).
            
            - **Daily Saved**: (Sample Wasted kWh / Audit Days) * (Reduction % / 100)
            - **Monthly Saved (₹)**: Daily Saved (kWh) * 24 days * Tariff Rate (₹/kWh)
            - **Annual Saved (₹)**: Daily Saved (kWh) * 240 days * Tariff Rate (₹/kWh)
            """
        )

    # CSV Export of Simulation Projections
    st.divider()
    col_sim_exp1, col_sim_exp2 = st.columns([2, 2])
    with col_sim_exp1:
        sim_export_df = pd.DataFrame([{
            "Reduction Target (%)": target_reduction,
            "Tariff Rate (INR/kWh)": st.session_state.tariff_rate,
            "Baseline Wasted (kWh)": sim_results["baseline_wasted_kwh"],
            "Baseline Cost (INR)": sim_results["baseline_wasted_cost_inr"],
            "Estimated Saved (kWh)": sim_results["saved_kwh"],
            "Estimated Saved (INR)": sim_results["saved_cost_inr"],
            "Remaining Wasted (kWh)": sim_results["remaining_wasted_kwh"],
            "Remaining Cost (INR)": sim_results["remaining_wasted_cost_inr"],
            "Projected Monthly Saved (kWh)": sim_results["projected_monthly_saved_kwh"],
            "Projected Monthly Saved (INR)": sim_results["projected_monthly_saved_inr"],
            "Projected Annual Saved (kWh)": sim_results["projected_annual_saved_kwh"],
            "Projected Annual Saved (INR)": sim_results["projected_annual_saved_inr"]
        }])
        sim_csv = sim_export_df.to_csv(index=False)
        st.download_button(
            label="📤 Export Simulation Scenario as CSV",
            data=sim_csv,
            file_name=f"campus_energy_simulation_{target_reduction}pct.csv",
            mime="text/csv",
            use_container_width=True
        )
    with col_sim_exp2:
        st.caption(
            "💡 **Executive Takeaway**: Achieving a modest **35% reduction** in idle appliance waste "
            f"can save an estimated **₹{sim_results['projected_annual_saved_inr']:,.2f} annually**, "
            "sufficient to fund campus smart sensor upgrades."
        )


# =============================================================
# VIEW 5: DATA COLLECTION & INGESTION
# =============================================================



else:
    _render_page_header(
        "Audit Data Management",
        "📥 Campus Energy Data Collection & Ingestion",
        "Record real field observations, upload spreadsheet audits, or simulate realistic campus schedules.",
        accent="#38BDF8"
    )

    tab_manual, tab_upload, tab_generate, tab_preview = st.tabs([
        "📝 Manual Observation Entry",
        "📁 CSV Dataset Upload",
        "🎲 Synthetic Data Generator",
        "📊 Dataset Preview & Management"
    ])

    # TAB 1: Manual Observation Entry
    with tab_manual:
        st.subheader("Record Single Room Energy Observation")
        st.caption("Use this form during physical campus energy audits to log live room observations.")

        with st.form("manual_entry_form", clear_on_submit=False):
            col1, col2, col3 = st.columns(3)

            with col1:
                block_name = st.selectbox("Block Name *", options=config.BLOCK_NAMES)
                room_number = st.text_input("Room Number *", placeholder="e.g. A-101, LAB-3, LH-2").strip()
                room_type = st.selectbox("Room Type *", options=config.ROOM_TYPES)

            with col2:
                obs_date = st.date_input("Observation Date *", value=date.today())
                obs_time = st.time_input("Observation Time *", value=datetime.now().time().replace(second=0, microsecond=0))
                duration_minutes = st.number_input("Observation Duration (Minutes) *", min_value=1, max_value=720, value=60, step=5)

            with col3:
                occupancy_status = st.radio("Occupancy Status *", options=config.OCCUPANCY_STATUSES, horizontal=True)
                lights_status = st.radio("Lights Status *", options=config.SWITCH_STATUSES, horizontal=True)
                fans_status = st.radio("Fans Status *", options=config.SWITCH_STATUSES, horizontal=True)

            st.markdown("##### Appliance Specifications")
            spec_col1, spec_col2, spec_col3, spec_col4 = st.columns(4)

            default_spec = config.ROOM_DEFAULT_SPECS.get(room_type, {"lights": 6, "fans": 4, "light_wattage": 40, "fan_wattage": 75})

            with spec_col1:
                num_lights = st.number_input("Number of Lights *", min_value=0, max_value=100, value=default_spec["lights"], step=1)
            with spec_col2:
                num_fans = st.number_input("Number of Fans *", min_value=0, max_value=50, value=default_spec["fans"], step=1)
            with spec_col3:
                watt_per_light = st.number_input("Wattage per Light (W) *", min_value=1, max_value=500, value=default_spec["light_wattage"], step=5)
            with spec_col4:
                watt_per_fan = st.number_input("Wattage per Fan (W) *", min_value=1, max_value=500, value=default_spec["fan_wattage"], step=5)

            if occupancy_status == "Empty" and (lights_status == "ON" or fans_status == "ON"):
                st.warning("⚠️ Energy Waste Alert: Lights or fans are running in an empty room!")

            submitted = st.form_submit_button("➕ Add Observation Record", use_container_width=True, type="primary")

            if submitted:
                if not room_number:
                    st.error("Validation Error: Please provide a valid Room Number.")
                else:
                    new_record = {
                        "Block Name": block_name,
                        "Room Number": room_number.upper(),
                        "Room Type": room_type,
                        "Observation Date": obs_date.strftime("%Y-%m-%d"),
                        "Observation Time": obs_time.strftime("%H:%M"),
                        "Occupancy Status": occupancy_status,
                        "Lights Status": lights_status,
                        "Fans Status": fans_status,
                        "Number of Lights": int(num_lights),
                        "Number of Fans": int(num_fans),
                        "Wattage per Light": float(watt_per_light),
                        "Wattage per Fan": float(watt_per_fan),
                        "Duration (Minutes)": int(duration_minutes),
                        "Data Source": "MANUAL ENTRY"
                    }

                    new_row_df = pd.DataFrame([new_record])
                    st.session_state.observations_df = pd.concat([st.session_state.observations_df, new_row_df], ignore_index=True)
                    save_observations_to_file(st.session_state.observations_df)
                    st.success(f"Observation recorded successfully for Room {room_number.upper()} ({block_name})!")
                    st.rerun()

    # TAB 2: CSV Dataset Upload
    with tab_upload:
        st.subheader("Upload Campus Energy Audit CSV")
        st.caption("Upload pre-recorded campus observation spreadsheets. Download the template from the sidebar if needed.")

        uploaded_file = st.file_uploader("Select a CSV file to upload", type=["csv"], accept_multiple_files=False)

        if uploaded_file is not None:
            try:
                uploaded_df = pd.read_csv(uploaded_file)
                st.write(f"Detected **{len(uploaded_df)}** rows in uploaded file.")
                
                is_valid, validation_msg, validated_df = validate_dataframe(uploaded_df)
                
                if is_valid and validated_df is not None:
                    st.success(f"Validation Passed: {validation_msg}")
                    st.dataframe(validated_df.head(5), use_container_width=True)

                    col_up1, col_up2 = st.columns(2)
                    with col_up1:
                        merge_mode = st.radio(
                            "How would you like to handle existing data?",
                            options=["Append to existing records", "Replace existing records"],
                            index=0
                        )

                    with col_up2:
                        st.write("")
                        st.write("")
                        if st.button("Confirm and Ingest Uploaded CSV", type="primary", use_container_width=True):
                            if merge_mode == "Append to existing records":
                                st.session_state.observations_df = pd.concat(
                                    [st.session_state.observations_df, validated_df],
                                    ignore_index=True
                                ).drop_duplicates()
                            else:
                                st.session_state.observations_df = validated_df

                            save_observations_to_file(st.session_state.observations_df)
                            st.success(f"Dataset successfully updated! Total observations: {len(st.session_state.observations_df)}")
                            st.rerun()
                else:
                    st.error(f"Validation Failed: {validation_msg}")
                    st.info("Tip: Ensure your CSV matches the schema in the downloadable CSV template from the sidebar.")
            except Exception as e:
                st.error(f"Error reading CSV file: {str(e)}")

    # TAB 3: Synthetic Data Generator
    with tab_generate:
        st.subheader("Realistic Synthetic Data Generation")
        st.markdown(
            "Generate realistic simulated campus observation datasets modeling classrooms, computer labs, "
            "seminar halls, and workshops over normal schedules, lunch hours, weekends, and after-hours waste incidents."
        )

        with st.expander("⚙️ Simulation Parameters", expanded=True):
            sim_col1, sim_col2, sim_col3 = st.columns(3)
            with sim_col1:
                num_samples = st.slider("Number of Observations", min_value=20, max_value=500, value=120, step=10)
            with sim_col2:
                waste_rate = st.slider("Energy Wastage Tendency", min_value=0.10, max_value=0.80, value=0.35, step=0.05,
                                      help="Likelihood of empty rooms having lights or fans left ON.")
            with sim_col3:
                day_span = st.slider("Time Span (Days)", min_value=7, max_value=60, value=30, step=1)

            sim_seed = st.number_input("Random Seed (for reproducibility)", min_value=1, max_value=99999, value=42)

        col_gen1, col_gen2 = st.columns([2, 3])
        with col_gen1:
            generate_btn = st.button("🎲 Generate Realistic Sample Dataset", type="primary", use_container_width=True)

        if generate_btn:
            with st.spinner("Simulating campus schedules and energy patterns..."):
                sim_df = generate_synthetic_observations(
                    num_records=num_samples,
                    days=day_span,
                    waste_probability=waste_rate,
                    seed=int(sim_seed)
                )

                st.session_state.observations_df = sim_df
                save_observations_to_file(sim_df)

            st.success(f"Generated {len(sim_df)} observations labeled as SIMULATED DATA.")
            st.rerun()

    # TAB 4: Dataset Preview & Management
    with tab_preview:
        st.subheader("Observation Dataset Inspection & Export")

        df_current = st.session_state.observations_df

        if df_current.empty:
            st.info("No observation records found. Add records manually, upload a CSV, or generate a synthetic dataset.")
        else:
            st.markdown("##### 🔍 Filter Records")
            f_col1, f_col2, f_col3, f_col4 = st.columns(4)

            with f_col1:
                available_blocks = ["All"] + sorted(list(df_current["Block Name"].dropna().unique()))
                selected_block = st.selectbox("Block", options=available_blocks, key="tab4_block")

            with f_col2:
                available_room_types = ["All"] + sorted(list(df_current["Room Type"].dropna().unique()))
                selected_type = st.selectbox("Room Type", options=available_room_types, key="tab4_type")

            with f_col3:
                available_rooms = ["All"] + sorted(list(df_current["Room Number"].dropna().unique()))
                selected_room = st.selectbox("Room Number", options=available_rooms, key="tab4_room")

            with f_col4:
                available_occupancy = ["All"] + sorted(list(df_current["Occupancy Status"].dropna().unique()))
                selected_occupancy = st.selectbox("Occupancy", options=available_occupancy, key="tab4_occ")

            f2_col1, f2_col2 = st.columns([2, 2])
            with f2_col1:
                sources = ["All"] + sorted(list(df_current["Data Source"].dropna().unique()))
                selected_source = st.selectbox("Data Source", options=sources, key="tab4_source")
            with f2_col2:
                waste_only = st.checkbox("Show Waste Incidents Only (Empty rooms with Lights/Fans ON)", value=False, key="tab4_waste_only")

            # Apply filtering
            filtered_df = df_current.copy()

            if selected_block != "All":
                filtered_df = filtered_df[filtered_df["Block Name"] == selected_block]
            if selected_type != "All":
                filtered_df = filtered_df[filtered_df["Room Type"] == selected_type]
            if selected_room != "All":
                filtered_df = filtered_df[filtered_df["Room Number"] == selected_room]
            if selected_occupancy != "All":
                filtered_df = filtered_df[filtered_df["Occupancy Status"] == selected_occupancy]
            if selected_source != "All":
                filtered_df = filtered_df[filtered_df["Data Source"] == selected_source]
            if waste_only:
                filtered_df = filtered_df[
                    (filtered_df["Occupancy Status"] == "Empty") &
                    ((filtered_df["Lights Status"] == "ON") | (filtered_df["Fans Status"] == "ON"))
                ]

            st.caption(f"Showing **{len(filtered_df)}** of **{len(df_current)}** total observations.")

            def highlight_waste_row(row):
                is_waste = (row["Occupancy Status"] == "Empty") and (row["Lights Status"] == "ON" or row["Fans Status"] == "ON")
                if is_waste:
                    return ["background-color: rgba(255, 75, 75, 0.15)"] * len(row)
                return [""] * len(row)

            try:
                styled_df = filtered_df.style.apply(highlight_waste_row, axis=1)
                st.dataframe(styled_df, use_container_width=True, height=400)
            except Exception:
                st.dataframe(filtered_df, use_container_width=True, height=400)

            st.divider()
            col_exp1, col_exp2 = st.columns([2, 2])
            with col_exp1:
                csv_export = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📤 Export Filtered Observations as CSV",
                    data=csv_export,
                    file_name="campus_energy_observations_export.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with col_exp2:
                all_csv_export = df_current.to_csv(index=False)
                st.download_button(
                    label="📦 Export Entire Dataset as CSV",
                    data=all_csv_export,
                    file_name="campus_energy_all_observations.csv",
                    mime="text/csv",
                    use_container_width=True
                )
