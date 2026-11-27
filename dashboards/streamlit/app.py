
import streamlit as st
import pandas as pd
import joblib
import base64
from pathlib import Path

from utils.database import load_table, engine
from sqlalchemy import text

from services.bank_marketing import predict_bank_marketing
from services.paysim import predict_paysim
from services.credit_card import predict_credit_card
from services.model_loader import load_credit_card, load_paysim

# ==================================================
# BANKWISE - APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="BANKWISE",
    page_icon="ðŸ’³",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# GLOBAL THEME - BANKWISE POWER BI MATCH
# ==================================================

import base64

_bg_path = Path(__file__).parent / "assets" / "bankwise_powerbi_background.jpg"
_bg_data = base64.b64encode(_bg_path.read_bytes()).decode("ascii")
_bg_uri = f"data:image/jpeg;base64,{_bg_data}"

st.markdown("""
<style>
:root {
    --bw-deep: #001A12;
    --bw-sidebar: #002C20;
    --bw-green: #198729;
    --bw-bright: #3DF192;
    --bw-cyan: #28E8D0;
    --bw-white: #FFFFFF;
    --bw-muted: #B9D9CA;
}

/* ORIGINAL POWER BI CANVAS */
.stApp {
    background-color: var(--bw-deep);
    background-image:
        linear-gradient(rgba(0,18,12,.28), rgba(0,18,12,.38)),
        url("__BANKWISE_BG__");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: var(--bw-white);
}

/* TRANSPARENT MAIN SURFACE */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
}

/* POWER BI SIDEBAR: 184px / 1280px */
section[data-testid="stSidebar"] {
    width: 184px !important;
    min-width: 184px !important;
    max-width: 184px !important;
    background: linear-gradient(
        180deg,
        rgba(0,37,26,.98),
        rgba(0,22,16,.98)
    ) !important;
    border-right: 1px solid rgba(61,241,146,.45);
    box-shadow: 5px 0 24px rgba(0,0,0,.28);
}

section[data-testid="stSidebar"] > div {
    width: 184px !important;
}

/* SIDEBAR BRAND */
.bankwise-brand {
    padding: 12px 5px 15px;
    text-align: center;
}

.bankwise-brand img {
    width: 76px !important;
    max-width: 76px !important;
    height: auto !important;
    display: block;
    margin: 0 auto 8px;
    filter: drop-shadow(0 0 9px rgba(61,241,146,.24));
}

.bankwise-brand:after {
    content: "BANKWISE\\A Financial Intelligence\\A Dashboard";
    white-space: pre-line;
    display: block;
    color: #FFFFFF;
    font-weight: 750;
    font-size: 12px;
    line-height: 1.7;
    letter-spacing: .4px;
}

/* NAVIGATION */
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border: 1px solid transparent;
    border-radius: 5px;
    padding: 8px 7px;
    margin: 3px 0;
    font-size: 12px;
    font-weight: 650;
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(25,135,41,.28);
    border-color: rgba(61,241,146,.4);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(90deg, #126B36, #075B3A);
    border: 1px solid #3DF192;
    box-shadow: 0 0 12px rgba(61,241,146,.18);
}

/* MAIN CANVAS: 1096px */
[data-testid="stMainBlockContainer"] > div,
.main .block-container {
    max-width: 1096px !important;
    padding-top: 16px !important;
    padding-left: 10px !important;
    padding-right: 10px !important;
    padding-bottom: 25px !important;
}

/* POWER BI HEADER TYPOGRAPHY */
h1 {
    color: #FFFFFF !important;
    font-size: 28pt !important;
    font-weight: 800 !important;
    letter-spacing: -.4px;
    text-shadow: 0 2px 12px rgba(0,0,0,.65);
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(61,241,146,.30);
}

h2, h3, h4 {
    color: #FFFFFF !important;
    font-weight: 750 !important;
    text-shadow: 0 2px 8px rgba(0,0,0,.5);
}

p, label, li {
    color: #F2FFF8;
}

[data-testid="stCaptionContainer"] {
    color: #B9D9CA !important;
}

/* KPI CARDS */
[data-testid="stMetric"] {
    min-height: 121px;
    padding: 16px 12px;
    background: linear-gradient(
        145deg,
        rgba(0,49,34,.96),
        rgba(0,27,20,.96)
    );
    border: 1px solid rgba(61,241,146,.55);
    border-radius: 5px;
    box-shadow:
        0 5px 16px rgba(0,0,0,.25),
        inset 0 1px 0 rgba(61,241,146,.12);
}

[data-testid="stMetricLabel"] {
    color: #D5F5E5 !important;
    font-size: 12px !important;
    font-weight: 700 !important;
}

[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
    font-size: 27px !important;
    font-weight: 850 !important;
    text-shadow: 0 0 10px rgba(61,241,146,.22);
}

[data-testid="stMetricDelta"] {
    color: #3DF192 !important;
}

/* CHARTS AND TABLES */
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    background: rgba(0,24,17,.90);
    border: 1px solid rgba(61,241,146,.38);
    border-radius: 5px;
    overflow: hidden;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(0,31,22,.88);
    border: 1px solid rgba(61,241,146,.35);
    border-radius: 5px;
}

/* TABS */
[data-testid="stTabs"] button {
    color: #FFFFFF !important;
    font-weight: 700;
}

[data-testid="stTabs"] button[aria-selected="true"] {
    color: #3DF192 !important;
    border-bottom: 2px solid #3DF192 !important;
}

/* BUTTONS */
.stButton > button {
    color: #FFFFFF !important;
    background: linear-gradient(100deg, #126B36, #075B43);
    border: 1px solid #3DF192;
    border-radius: 5px;
    font-weight: 750;
}

.stButton > button:hover {
    background: #198729;
    border-color: #3DF192;
    box-shadow: 0 0 12px rgba(61,241,146,.25);
}

/* INPUTS */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] {
    background: rgba(0,29,21,.96);
    border-color: rgba(61,241,146,.45);
    color: #FFFFFF;
}

[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    color: #FFFFFF !important;
}

hr {
    border-color: rgba(61,241,146,.35);
}

[data-testid="stAlert"] {
    background: rgba(0,54,37,.92);
    border: 1px solid rgba(61,241,146,.4);
}

[data-testid="stExpander"] {
    background: rgba(0,32,23,.90);
    border: 1px solid rgba(61,241,146,.32);
}

footer {
    visibility: hidden;
}
</style>
""".replace("__BANKWISE_BG__", _bg_uri), unsafe_allow_html=True)

# ENTERPRISE DESIGN REFINEMENT
st.markdown("""
<style>
/* Refined background: keep the original Power BI artwork subtle */
.stApp {
    background-image:
        linear-gradient(120deg, rgba(0,13,10,.66), rgba(0,23,17,.60)),
        url("__BANKWISE_BG__");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}

/* Wider navigation: readable labels */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    width: 232px !important;
    min-width: 232px !important;
    max-width: 232px !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    white-space: nowrap;
    padding: 10px 9px !important;
    font-size: 13px !important;
    border-radius: 7px !important;
}

.bankwise-brand img {
    width: 64px !important;
    max-width: 64px !important;
    margin-bottom: 7px !important;
}

/* Premium glass dashboard surface */
.main .block-container {
    max-width: 1200px !important;
    margin-top: 14px !important;
    padding: 28px 30px 32px !important;
    background: rgba(0, 20, 15, .76) !important;
    border: 1px solid rgba(76, 220, 157, .22);
    border-radius: 15px;
    box-shadow: 0 18px 55px rgba(0,0,0,.30);
    backdrop-filter: blur(13px);
}

/* Cleaner Streamlit top bar */
[data-testid="stHeader"] {
    background: rgba(0, 18, 13, .35) !important;
}

/* Enterprise typography */
h1 {
    font-size: 29px !important;
    line-height: 1.25 !important;
    letter-spacing: -.45px !important;
    border-bottom: 1px solid rgba(76,220,157,.22) !important;
    padding-bottom: 15px !important;
    margin-bottom: 8px !important;
}

h2 {
    font-size: 22px !important;
    margin-top: 22px !important;
}

h3 {
    font-size: 18px !important;
}

[data-testid="stCaptionContainer"] {
    color: #B8D6C9 !important;
    font-size: 13px !important;
}

/* Premium KPI cards */
[data-testid="stMetric"] {
    min-height: 118px !important;
    padding: 18px 17px !important;
    background: linear-gradient(
        145deg,
        rgba(5, 57, 40, .96),
        rgba(1, 29, 22, .98)
    ) !important;
    border: 1px solid rgba(67, 220, 153, .42) !important;
    border-radius: 11px !important;
    box-shadow: 0 8px 24px rgba(0,0,0,.20) !important;
    transition: transform .2s ease, border-color .2s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    border-color: rgba(40,232,208,.8) !important;
}

[data-testid="stMetricLabel"] {
    font-size: 12px !important;
    letter-spacing: .25px;
    color: #C4E5D6 !important;
}

[data-testid="stMetricValue"] {
    font-size: 28px !important;
    font-weight: 800 !important;
}

/* Better separation for charts and tables */
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid rgba(76,220,157,.28) !important;
    border-radius: 10px !important;
    background: rgba(0,25,18,.94) !important;
    box-shadow: 0 7px 22px rgba(0,0,0,.18);
}

/* Consistent buttons */
.stButton > button {
    min-height: 40px;
    border-radius: 8px !important;
    letter-spacing: .15px;
    box-shadow: 0 4px 12px rgba(0,0,0,.16);
}

/* Responsive safety */
@media (max-width: 900px) {
    .main .block-container {
        padding: 18px 14px !important;
        margin-top: 5px !important;
    }
}
</style>
""".replace("__BANKWISE_BG__", _bg_uri), unsafe_allow_html=True)





# FINAL ENTERPRISE FULL-WIDTH LAYOUT
st.markdown("""
<style>
/* WIDE, PERMANENT ENTERPRISE SIDEBAR */
section[data-testid="stSidebar"] {
    width: 280px !important;
    min-width: 280px !important;
    max-width: 280px !important;
    flex-shrink: 0 !important;
}

section[data-testid="stSidebar"] > div {
    width: 280px !important;
    min-width: 280px !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    min-height: 43px;
    padding: 10px 13px !important;
    white-space: nowrap !important;
    font-size: 13px !important;
    font-weight: 650 !important;
    border-radius: 7px !important;
    margin: 4px 0 !important;
}

/* USE THE WHOLE AVAILABLE SCREEN */
[data-testid="stMain"] {
    width: 100% !important;
    max-width: none !important;
}

[data-testid="stMainBlockContainer"],
[data-testid="stMainBlockContainer"] > div,
.main .block-container {
    width: 100% !important;
    max-width: none !important;
    min-width: 0 !important;
    margin: 0 !important;
    box-sizing: border-box !important;
}

/* Remove the narrow centered glass panel */
.main .block-container {
    padding: 28px clamp(22px, 3vw, 58px) 42px !important;
    background: transparent !important;
    border: 0 !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    backdrop-filter: none !important;
}

/* Full-width rows and columns */
[data-testid="stHorizontalBlock"] {
    width: 100% !important;
    max-width: none !important;
    gap: 18px !important;
}

[data-testid="column"] {
    min-width: 0 !important;
}

/* Professional page hierarchy */
h1 {
    font-size: clamp(25px, 2vw, 34px) !important;
    margin-bottom: 8px !important;
}

h2 {
    font-size: 23px !important;
    margin-top: 25px !important;
}

h3 {
    font-size: 18px !important;
}

/* Consistent enterprise surfaces */
[data-testid="stMetric"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border-radius: 10px !important;
}

[data-testid="stMetric"] {
    min-height: 125px !important;
    padding: 19px !important;
}

[data-testid="stPlotlyChart"] {
    width: 100% !important;
}

/* Tables use all available width */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    width: 100% !important;
}

/* Hide Streamlit's extra top chrome */
[data-testid="stHeader"] {
    background: rgba(0, 20, 14, .25) !important;
}

/* Responsive layout */
@media (max-width: 900px) {
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div {
        width: 250px !important;
        min-width: 250px !important;
    }

    .main .block-container {
        padding: 18px 16px 28px !important;
    }

    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
    }
}
</style>
""", unsafe_allow_html=True)



# BANKWISE PREMIUM ENTERPRISE OVERRIDE
st.markdown("""
<style>

/* =====================================================
   1. WIDE PROFESSIONAL SIDEBAR
   ===================================================== */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    width: 320px !important;
    min-width: 320px !important;
    max-width: 320px !important;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        rgba(0,43,30,.99),
        rgba(0,20,15,.99)
    ) !important;
    border-right: 1px solid rgba(61,241,146,.55) !important;
    box-shadow: 8px 0 35px rgba(0,0,0,.30);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    min-height: 54px !important;
    padding: 14px 16px !important;
    margin: 6px 0 !important;
    border-radius: 9px !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    white-space: nowrap !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(20,150,91,.24) !important;
    border-color: rgba(61,241,146,.55) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(100deg,#087C4D,#075B3C) !important;
    border: 1px solid #3DF192 !important;
    box-shadow: 0 0 18px rgba(61,241,146,.20);
}

[data-testid="stSidebar"] [data-testid="stRadio"] p {
    font-size: 15px !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    font-size: 13px !important;
}

.bankwise-brand img {
    width: 88px !important;
    max-width: 88px !important;
    margin: 15px auto !important;
}

/* =====================================================
   2. FULL-SCREEN CONTENT
   ===================================================== */
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
.main .block-container {
    width: 100% !important;
    max-width: none !important;
    box-sizing: border-box !important;
}

.main .block-container {
    padding: 38px clamp(28px, 3.2vw, 64px) 55px !important;
    margin: 0 !important;
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    backdrop-filter: none !important;
}

[data-testid="stHorizontalBlock"] {
    width: 100% !important;
    gap: 22px !important;
}

[data-testid="column"] {
    min-width: 0 !important;
}

/* =====================================================
   3. LARGE, CLEAR TYPOGRAPHY
   ===================================================== */
h1 {
    font-size: clamp(30px, 2.4vw, 40px) !important;
    line-height: 1.25 !important;
    font-weight: 850 !important;
    margin-bottom: 14px !important;
}

h2 {
    font-size: 27px !important;
    font-weight: 800 !important;
    margin-top: 30px !important;
}

h3 {
    font-size: 21px !important;
    font-weight: 800 !important;
}

p {
    line-height: 1.7 !important;
}

[data-testid="stCaptionContainer"] {
    font-size: 14px !important;
    line-height: 1.6 !important;
}

/* =====================================================
   4. PREMIUM KPI CARDS
   ===================================================== */
[data-testid="stMetric"] {
    min-height: 150px !important;
    padding: 23px 21px !important;
    border-radius: 13px !important;
    background: linear-gradient(
        145deg,
        rgba(4,65,45,.98),
        rgba(0,29,22,.98)
    ) !important;
    border: 1px solid rgba(61,241,146,.48) !important;
    box-shadow: 0 10px 28px rgba(0,0,0,.25) !important;
}

[data-testid="stMetricLabel"] {
    font-size: 14px !important;
    font-weight: 750 !important;
}

[data-testid="stMetricValue"] {
    font-size: 34px !important;
    font-weight: 850 !important;
}

[data-testid="stMetricDelta"] {
    font-size: 13px !important;
}

/* Overview custom KPI cards */
.bw-kpi {
    min-height: 155px !important;
    padding: 23px !important;
    border-radius: 13px !important;
    background: linear-gradient(145deg,
        rgba(4,65,45,.98), rgba(0,29,22,.98)) !important;
    border: 1px solid rgba(61,241,146,.48) !important;
    box-shadow: 0 10px 28px rgba(0,0,0,.23) !important;
    transition: transform .2s ease, border-color .2s ease;
}

.bw-kpi:hover,
.bw-module:hover {
    transform: translateY(-4px);
    border-color: #3DF192 !important;
}

.bw-kpi-label {
    font-size: 13px !important;
}

.bw-kpi-value {
    font-size: 35px !important;
    margin-top: 17px !important;
}

.bw-kpi-foot {
    font-size: 12px !important;
}

/* =====================================================
   5. LARGE ANALYTICS DOMAIN CARDS
   ===================================================== */
.bw-module {
    min-height: 225px !important;
    padding: 25px !important;
    border-radius: 13px !important;
    background: linear-gradient(150deg,
        rgba(3,54,39,.98), rgba(0,25,21,.98)) !important;
    border: 1px solid rgba(61,241,146,.42) !important;
    box-shadow: 0 10px 28px rgba(0,0,0,.23) !important;
    transition: transform .2s ease, border-color .2s ease;
}

.bw-module-code {
    font-size: 12px !important;
}

.bw-module h3 {
    font-size: 22px !important;
    margin: 19px 0 13px !important;
}

.bw-module p {
    font-size: 14px !important;
    line-height: 1.8 !important;
}

.bw-module-tag {
    font-size: 11px !important;
    padding: 7px 11px !important;
}

/* =====================================================
   6. CHARTS, TABLES AND INTERACTIVE CONTROLS
   ===================================================== */
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stTable"],
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px !important;
    border: 1px solid rgba(61,241,146,.35) !important;
}

[data-testid="stTabs"] button {
    font-size: 15px !important;
    font-weight: 750 !important;
    padding: 12px 18px !important;
}

.stButton > button {
    min-height: 46px !important;
    padding: 9px 20px !important;
    border-radius: 8px !important;
    font-size: 14px !important;
    font-weight: 750 !important;
}

[data-baseweb="select"] *,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    font-size: 14px !important;
}

/* Technology ecosystem */
.bw-platform {
    padding: 24px !important;
    border-radius: 12px !important;
}

.bw-platform-title {
    font-size: 16px !important;
}

.bw-tech {
    font-size: 13px !important;
    padding: 9px 13px !important;
    margin: 5px !important;
}

/* Section labels */
.bw-section-label {
    font-size: 13px !important;
    letter-spacing: 2px !important;
    margin: 30px 0 17px !important;
}

/* =====================================================
   7. RESPONSIVE FALLBACK
   ===================================================== */
@media (max-width: 900px) {
    .main .block-container {
        padding: 22px 17px !important;
    }

    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div {
        width: 270px !important;
        min-width: 270px !important;
    }

    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
    }
}
</style>
""", unsafe_allow_html=True)


# SIDEBAR - NAVIGATION
# ==================================================

with st.sidebar:

    logo_path = Path(__file__).parent / "assets" / "bankwise_powerbi_logo.png"
    logo_base64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")

    st.markdown(
        f"""
        <div class="bankwise-brand">
            <img src="data:image/png;base64,{logo_base64}"
                 alt="BANKWISE Logo" width="100%">
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "Overview",
            "Banking Analytics",
            "Machine Learning",
            "Prediction Center",
            "Upload New Data",
            "ETL Automation",
            "Power BI Integration",
            "Monitoring & Testing"
        ],
        key="main_navigation"
    )

    st.divider()

    st.caption("BANKWISE PLATFORM")
    st.success("System Online")
    st.caption("Data Warehouse: PostgreSQL")


# ==================================================
# PAGE 1 - OVERVIEW
# ==================================================

if page == "Overview":

    # EXECUTIVE OVERVIEW
    st.markdown("""
    <style>
    .bw-hero {
        padding: 27px 30px;
        border-radius: 14px;
        background: linear-gradient(115deg,
            rgba(0,65,43,.96), rgba(0,35,31,.92));
        border: 1px solid rgba(61,241,146,.38);
        box-shadow: 0 12px 32px rgba(0,0,0,.25);
        margin-bottom: 22px;
        position: relative;
        overflow: hidden;
    }
    .bw-eyebrow {
        color: #53E9B0;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 10px;
    }
    .bw-hero h1 {
        font-size: 30px;
        color: #FFFFFF;
        border: 0;
        padding: 0;
        margin: 0 0 9px 0;
        letter-spacing: -.5px;
    }
    .bw-hero p {
        color: #C1DED1;
        font-size: 13px;
        margin: 0;
        line-height: 1.7;
    }
    .bw-status {
        display: inline-block;
        margin-top: 17px;
        padding: 6px 11px;
        border-radius: 30px;
        color: #7CFFC1;
        background: rgba(0,220,130,.12);
        border: 1px solid rgba(61,241,146,.38);
        font-size: 11px;
        font-weight: 750;
        letter-spacing: .5px;
    }
    .bw-section-label {
        color: #65E8B5;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.7px;
        text-transform: uppercase;
        margin: 25px 0 13px 0;
    }
    .bw-kpi {
        min-height: 122px;
        padding: 18px;
        border-radius: 11px;
        background: linear-gradient(145deg,
            rgba(4,57,41,.97), rgba(0,28,22,.98));
        border: 1px solid rgba(61,241,146,.34);
        box-shadow: 0 8px 22px rgba(0,0,0,.19);
    }
    .bw-kpi-label {
        color: #B9D9CA;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: .7px;
        text-transform: uppercase;
    }
    .bw-kpi-value {
        color: #FFFFFF;
        font-size: 27px;
        font-weight: 850;
        margin-top: 13px;
        line-height: 1.2;
    }
    .bw-kpi-foot {
        color: #63E7B0;
        font-size: 10px;
        margin-top: 8px;
    }
    .bw-module {
        min-height: 190px;
        padding: 20px 18px;
        border-radius: 11px;
        background: linear-gradient(150deg,
            rgba(3,48,36,.97), rgba(0,25,21,.98));
        border: 1px solid rgba(61,241,146,.30);
        box-shadow: 0 8px 22px rgba(0,0,0,.18);
    }
    .bw-module-code {
        color: #58E9B1;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1.5px;
    }
    .bw-module h3 {
        color: #FFFFFF;
        font-size: 17px;
        font-weight: 800;
        margin: 15px 0 9px 0;
    }
    .bw-module p {
        color: #B9D9CA;
        font-size: 12px;
        line-height: 1.7;
        min-height: 42px;
    }
    .bw-module-tag {
        display: inline-block;
        margin-top: 10px;
        padding: 5px 9px;
        color: #75F4BD;
        background: rgba(0,210,130,.10);
        border: 1px solid rgba(61,241,146,.25);
        border-radius: 4px;
        font-size: 10px;
        font-weight: 700;
    }
    .bw-platform {
        padding: 18px 20px;
        background: rgba(0,36,27,.88);
        border: 1px solid rgba(61,241,146,.25);
        border-radius: 10px;
    }
    .bw-platform-title {
        color: #FFFFFF;
        font-size: 13px;
        font-weight: 800;
        margin-bottom: 12px;
    }
    .bw-tech {
        display: inline-block;
        padding: 7px 11px;
        margin: 3px 5px 3px 0;
        border-radius: 5px;
        background: rgba(0,100,66,.22);
        border: 1px solid rgba(61,241,146,.25);
        color: #D8F8E9;
        font-size: 11px;
        font-weight: 650;
    }
    .bw-footer {
        margin-top: 22px;
        padding-top: 15px;
        border-top: 1px solid rgba(61,241,146,.22);
        color: #8EAEA0;
        font-size: 10px;
        letter-spacing: .5px;
    }
    </style>

    <div class="bw-hero">
        <div class="bw-eyebrow">BANKWISE | FINANCIAL INTELLIGENCE PLATFORM</div>
        <h1>Executive Banking Overview</h1>
        <p>
            An integrated analytics environment for customer intelligence,
            transaction monitoring and machine learning-powered fraud detection.
        </p>
        <div class="bw-status"> &nbsp; PLATFORM OVERVIEW</div>
    </div>

    <div class="bw-section-label">Platform at a glance</div>
    """, unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4, gap="medium")

    with k1:
        st.markdown("""
        <div class="bw-kpi">
            <div class="bw-kpi-label">Data Domains</div>
            <div class="bw-kpi-value">03</div>
            <div class="bw-kpi-foot">Banking  Credit  Payments</div>
        </div>
        """, unsafe_allow_html=True)

    with k2:
        st.markdown("""
        <div class="bw-kpi">
            <div class="bw-kpi-label">Gold Tables</div>
            <div class="bw-kpi-value">08</div>
            <div class="bw-kpi-foot">Curated analytical datasets</div>
        </div>
        """, unsafe_allow_html=True)

    with k3:
        st.markdown("""
        <div class="bw-kpi">
            <div class="bw-kpi-label">Gold Records</div>
            <div class="bw-kpi-value">956</div>
            <div class="bw-kpi-foot">Aggregated analytical records</div>
        </div>
        """, unsafe_allow_html=True)

    with k4:
        st.markdown("""
        <div class="bw-kpi">
            <div class="bw-kpi-label">Data Warehouse</div>
            <div class="bw-kpi-value" style="font-size:22px">PostgreSQL</div>
            <div class="bw-kpi-foot">Central analytical storage</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="bw-section-label">Analytics & intelligence domains</div>
    """, unsafe_allow_html=True)

    m1, m2, m3 = st.columns(3, gap="medium")

    with m1:
        st.markdown("""
        <div class="bw-module">
            <div class="bw-module-code">01 / CUSTOMER INTELLIGENCE</div>
            <h3>Bank Marketing</h3>
            <p>Campaign performance, customer segmentation and subscription propensity analysis.</p>
            <span class="bw-module-tag">PREDICTIVE ANALYTICS</span>
        </div>
        """, unsafe_allow_html=True)

    with m2:
        st.markdown("""
        <div class="bw-module">
            <div class="bw-module-code">02 / FRAUD INTELLIGENCE</div>
            <h3>Credit Card Fraud</h3>
            <p>Transaction monitoring, fraud patterns and machine learning-based risk detection.</p>
            <span class="bw-module-tag">FRAUD DETECTION</span>
        </div>
        """, unsafe_allow_html=True)

    with m3:
        st.markdown("""
        <div class="bw-module">
            <div class="bw-module-code">03 / PAYMENT INTELLIGENCE</div>
            <h3>PaySim</h3>
            <p>Financial transaction behavior, payment types and suspicious activity analysis.</p>
            <span class="bw-module-tag">TRANSACTION ANALYTICS</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="bw-section-label">Enterprise data platform</div>
    <div class="bw-platform">
        <div class="bw-platform-title">Technology ecosystem</div>
        <span class="bw-tech">Python</span>
        <span class="bw-tech">Pandas</span>
        <span class="bw-tech">Scikit-learn</span>
        <span class="bw-tech">XGBoost</span>
        <span class="bw-tech">PostgreSQL</span>
        <span class="bw-tech">Streamlit</span>
        <span class="bw-tech">Power BI</span>
        <span class="bw-tech">ETL Automation</span>
    </div>
    <div class="bw-footer">
        BANKWISE &nbsp;&nbsp; ENTERPRISE BANKING ANALYTICS
        <span style="float:right">2026</span>
    </div>
    """, unsafe_allow_html=True)


# PAGE 2 - BANKING ANALYTICS
# ==================================================

elif page == "Banking Analytics":

    @st.fragment(run_every="10s")
    def render_banking_analytics():

        st.title("Banking Analytics")

        st.caption(
            "Explore and analyze banking datasets."
        )

        dataset = st.radio(
            "Select Dataset",
            [
                "Bank Marketing",
                "Credit Card Fraud",
                "PaySim"
            ],
            horizontal=True
        )

        st.divider()

        # ==================================================
        # BANK MARKETING
        # ==================================================

        if dataset == "Bank Marketing":

            try:
                monthly = load_table(
                    "bank_marketing", "monthly"
                )

                segments = load_table(
                    "bank_marketing", "segments"
                )

            except Exception as e:
                st.error(f"Database loading error: {e}")
                st.stop()

            st.title("Bank Marketing Analytics")

            st.caption(
                "Campaign Performance & Customer Intelligence"
            )

            st.divider()

            # DATA PROCESSING

            total_contacts = int(
                monthly["total_contacts"].sum()
            )

            total_subscriptions = int(
                monthly["total_subscriptions"].sum()
            )

            conversion_rate = (
                total_subscriptions / total_contacts * 100
                if total_contacts > 0 else 0
            )

            total_segment_contacts = segments[
                "total_contacts"
            ].sum()

            average_duration = (
                (
                    segments["average_call_duration"]
                    * segments["total_contacts"]
                ).sum() / total_segment_contacts
                if total_segment_contacts > 0 else 0
            )

            # KPIs

            st.subheader("Campaign Performance")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Contacts",
                f"{total_contacts:,}"
            )

            col2.metric(
                "Total Subscriptions",
                f"{total_subscriptions:,}"
            )

            col3.metric(
                "Conversion Rate",
                f"{conversion_rate:.2f}%"
            )

            col4.metric(
                "Average Call Duration",
                f"{average_duration:.1f} sec"
            )

            st.divider()

            # MONTHLY PERFORMANCE

            st.subheader("Monthly Performance")

            month_order = [
                "jan", "feb", "mar", "apr",
                "may", "jun", "jul", "aug",
                "sep", "oct", "nov", "dec"
            ]

            monthly["month"] = (
                monthly["month"].astype(str).str.lower()
            )

            monthly["month"] = pd.Categorical(
                monthly["month"],
                categories=month_order,
                ordered=True
            )

            monthly = monthly.sort_values("month")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Contacts vs Subscriptions"
                )

                chart_data = monthly.set_index("month")[
                    [
                        "total_contacts",
                        "total_subscriptions"
                    ]
                ]

                st.bar_chart(
                    chart_data,
                    color=["#00C982", "#20E69A"]
                )

            with col2:

                st.markdown(
                    "#### Monthly Conversion Rate"
                )

                conversion_data = monthly.set_index(
                    "month"
                )[["conversion_rate"]]

                st.line_chart(
                    conversion_data,
                    color="#00C982"
                )

            st.divider()

            # CUSTOMER SEGMENTATION

            st.subheader("Customer Segmentation")

            col1, col2, col3 = st.columns(3)

            with col1:

                selected_job = st.selectbox(
                    "Job",
                    ["All"] + sorted(
                        segments["job"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            with col2:

                selected_education = st.selectbox(
                    "Education",
                    ["All"] + sorted(
                        segments["education"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            with col3:

                selected_marital = st.selectbox(
                    "Marital Status",
                    ["All"] + sorted(
                        segments["marital"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            filtered = segments.copy()

            if selected_job != "All":
                filtered = filtered[
                    filtered["job"] == selected_job
                ]

            if selected_education != "All":
                filtered = filtered[
                    filtered["education"] == selected_education
                ]

            if selected_marital != "All":
                filtered = filtered[
                    filtered["marital"] == selected_marital
                ]

            st.caption(
                f"{len(filtered):,} customer segments matching filters"
            )

            # SEGMENT CHARTS

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Subscriptions by Job"
                )

                job_data = (
                    filtered.groupby("job")[
                        "total_subscriptions"
                    ]
                    .sum()
                    .sort_values(ascending=False)
                )

                st.bar_chart(
                    job_data,
                    color="#00C982"
                )

            with col2:

                st.markdown(
                    "#### Subscriptions by Education"
                )

                education_data = (
                    filtered.groupby("education")[
                        "total_subscriptions"
                    ]
                    .sum()
                    .sort_values(ascending=False)
                )

                st.bar_chart(
                    education_data,
                    color="#20E69A"
                )

            st.divider()

            # SEGMENT DETAILS

            st.subheader("Customer Segment Details")

            display_columns = [
                "job",
                "marital",
                "education",
                "total_contacts",
                "total_subscriptions",
                "average_balance",
                "average_age",
                "conversion_rate"
            ]

            st.dataframe(
                filtered[display_columns],
                use_container_width=True,
                hide_index=True
            )

        # ==================================================
        # CREDIT CARD FRAUD
        # ==================================================

        elif dataset == "Credit Card Fraud":

            st.title("Credit Card Fraud Analytics")

            st.caption(
                "Fraud Detection & Transaction Intelligence"
            )

            try:
                kpis = load_table(
                    "creditcard", "fraud_kpis"
                )

                by_class = load_table(
                    "creditcard", "fraud_by_class"
                )

                hourly = load_table(
                    "creditcard", "fraud_hourly"
                )

            except Exception as e:
                st.error(f"Database loading error: {e}")
                st.stop()

            if kpis.empty or by_class.empty or hourly.empty:
                st.warning("No data available in PostgreSQL.")
                st.stop()

            # FILTERS

            st.subheader("Transaction Filters")

            col1, col2 = st.columns(2)

            with col1:

                min_hour = int(hourly["elapsed_hour"].min())
                max_hour = int(hourly["elapsed_hour"].max())

                selected_hours = st.slider(
                    "Elapsed Hour Range",
                    min_value=min_hour,
                    max_value=max_hour,
                    value=(min_hour, max_hour)
                )

            with col2:

                selected_category = st.selectbox(
                    "Transaction Category (Details)",
                    ["All", "Fraud", "Legitimate"]
                )

            filtered_hourly = hourly[
                (hourly["elapsed_hour"] >= selected_hours[0]) &
                (hourly["elapsed_hour"] <= selected_hours[1])
            ].copy()

            filtered_class = by_class.copy()

            if selected_category != "All":

                filtered_class = filtered_class[
                    filtered_class["transaction_category"]
                    == selected_category
                ]

            # FILTERED KPIs

            total_transactions = int(
                filtered_hourly["total_transactions"].sum()
            )

            fraud_transactions = int(
                filtered_hourly["fraud_transactions"].sum()
            )

            legitimate_transactions = (
                total_transactions - fraud_transactions
            )

            fraud_rate = (
                fraud_transactions / total_transactions * 100
                if total_transactions > 0 else 0
            )

            total_fraud_amount = float(
                filtered_hourly["fraud_amount"].sum()
            )

            average_fraud_amount = (
                total_fraud_amount / fraud_transactions
                if fraud_transactions > 0 else 0
            )

            # MAIN KPIs

            st.subheader("Fraud Performance")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Transactions",
                f"{total_transactions:,}"
            )

            col2.metric(
                "Fraud Transactions",
                f"{fraud_transactions:,}"
            )

            col3.metric(
                "Legitimate Transactions",
                f"{legitimate_transactions:,}"
            )

            col4.metric(
                "Fraud Rate",
                f"{fraud_rate:.3f}%"
            )

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Fraud Amount",
                f"{total_fraud_amount:,.2f}"
            )

            col2.metric(
                "Average Fraud Amount",
                f"{average_fraud_amount:,.2f}"
            )

            st.divider()

            # FRAUD VS LEGITIMATE

            st.subheader(
                "Fraud vs Legitimate Transactions"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Distribution"
                )

                transaction_data = by_class.set_index(
                    "transaction_category"
                )[["total_transactions"]]

                st.bar_chart(
                    transaction_data,
                    color="#00C982"
                )

            with col2:

                st.markdown(
                    "#### Transaction Amount Comparison"
                )

                amount_data = by_class.set_index(
                    "transaction_category"
                )[["total_amount"]]

                st.bar_chart(
                    amount_data,
                    color="#20E69A"
                )

            st.divider()

            # HOURLY ANALYSIS

            st.subheader("Elapsed Hour Analysis")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transactions by Elapsed Hour"
                )

                transactions_chart = (
                    filtered_hourly.set_index(
                        "elapsed_hour"
                    )[["total_transactions"]]
                )

                st.bar_chart(
                    transactions_chart,
                    color="#00C982"
                )

            with col2:

                st.markdown(
                    "#### Fraud Transactions by Elapsed Hour"
                )

                fraud_chart = (
                    filtered_hourly.set_index(
                        "elapsed_hour"
                    )[["fraud_transactions"]]
                )

                st.bar_chart(
                    fraud_chart,
                    color="#E07878"
                )

            # FRAUD RATE

            st.subheader("Fraud Rate Evolution")

            fraud_rate_chart = (
                filtered_hourly.set_index(
                    "elapsed_hour"
                )[["fraud_rate_percent"]]
            )

            st.line_chart(
                fraud_rate_chart,
                color="#00C982"
            )

            st.divider()

            # TABLES

            st.subheader("Transaction Class Details")

            st.dataframe(
                filtered_class,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Hourly Transaction Details")

            st.dataframe(
                filtered_hourly,
                use_container_width=True,
                hide_index=True
            )

        # ==================================================
        # PAYSIM ANALYTICS
        # ==================================================

        elif dataset == "PaySim":

            st.title("PaySim Analytics")

            st.caption(
                "Financial Transactions & Fraud Intelligence"
            )

            # LOAD GOLD TABLES

            try:

                kpis = load_table(
                    "paysim", "kpis"
                )

                by_type = load_table(
                    "paysim", "by_type"
                )

                by_step = load_table(
                    "paysim", "by_step"
                )

            except Exception as e:

                st.error(
                    f"Database loading error: {e}"
                )
                st.stop()

            if kpis.empty or by_type.empty or by_step.empty:

                st.warning(
                    "No PaySim data available."
                )
                st.stop()

            # ======================================
            # KPI CALCULATIONS
            # ======================================

            total_transactions = int(
                kpis["total_transactions"].iloc[0]
            )

            total_fraud = int(
                kpis["fraud_transactions"].iloc[0]
            )

            total_legitimate = int(
                kpis["legitimate_transactions"].iloc[0]
            )

            fraud_rate = float(
                kpis["fraud_rate_percent"].iloc[0]
            )

            total_amount = float(
                kpis["total_amount"].iloc[0]
            )

            average_transaction = float(
                kpis["average_transaction_amount"].iloc[0]
            )

            total_fraud_amount = float(
                kpis["total_fraud_amount"].iloc[0]
            )

            average_fraud_amount = float(
                kpis["average_fraud_amount"].iloc[0]
            )

            flagged_fraud = int(
                kpis["flagged_fraud_transactions"].iloc[0]
            )

            # ======================================
            # MAIN KPIs
            # ======================================

            st.subheader("Transaction Performance")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Transactions",
                f"{total_transactions:,}"
            )

            col2.metric(
                "Fraud Transactions",
                f"{total_fraud:,}"
            )

            col3.metric(
                "Legitimate Transactions",
                f"{total_legitimate:,}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Fraud Rate",
                f"{fraud_rate:.3f}%"
            )

            col2.metric(
                "Total Transaction Amount",
                f"{total_amount:,.2f}"
            )

            col3.metric(
                "Average Transaction Amount",
                f"{average_transaction:,.2f}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Fraud Amount",
                f"{total_fraud_amount:,.2f}"
            )

            col2.metric(
                "Average Fraud Amount",
                f"{average_fraud_amount:,.2f}"
            )

            col3.metric(
                "Flagged Fraud Transactions",
                f"{flagged_fraud:,}"
            )

            st.divider()

            # ======================================
            # TRANSACTION TYPE FILTER
            # ======================================

            st.subheader("Transaction Type Analysis")

            selected_type = st.selectbox(
                "Select Transaction Type",
                ["All"] + sorted(
                    by_type["type"]
                    .dropna()
                    .unique()
                    .tolist()
                )
            )

            filtered_type = by_type.copy()

            if selected_type != "All":

                filtered_type = filtered_type[
                    filtered_type["type"] == selected_type
                ]

            # ======================================
            # TYPE CHARTS
            # ======================================

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transactions by Type"
                )

                type_transactions = (
                    filtered_type.set_index(
                        "type"
                    )[["total_transactions"]]
                )

                st.bar_chart(
                    type_transactions,
                    color="#00C982"
                )

            with col2:

                st.markdown(
                    "#### Transaction Amount by Type"
                )

                type_amount = (
                    filtered_type.set_index(
                        "type"
                    )[["total_amount"]]
                )

                st.bar_chart(
                    type_amount,
                    color="#20E69A"
                )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Fraud Transactions by Type"
                )

                type_fraud = (
                    filtered_type.set_index(
                        "type"
                    )[["fraud_transactions"]]
                )

                st.bar_chart(
                    type_fraud,
                    color="#E07878"
                )

            with col2:

                st.markdown(
                    "#### Fraud Rate by Type"
                )

                type_rate = (
                    filtered_type.set_index(
                        "type"
                    )[["fraud_rate_percent"]]
                )

                st.bar_chart(
                    type_rate,
                    color="#00C982"
                )

            st.divider()

            # ======================================
            # STEP FILTER
            # ======================================

            st.subheader("Transaction Analysis by Step")

            min_step = int(
                by_step["step"].min()
            )

            max_step = int(
                by_step["step"].max()
            )

            selected_steps = st.slider(
                "Select Step Range",
                min_value=min_step,
                max_value=max_step,
                value=(min_step, max_step)
            )

            filtered_step = by_step[
                (by_step["step"] >= selected_steps[0]) &
                (by_step["step"] <= selected_steps[1])
            ].copy()

            # ======================================
            # STEP CHARTS
            # ======================================

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Volume by Step"
                )

                step_transactions = (
                    filtered_step.set_index(
                        "step"
                    )[["total_transactions"]]
                )

                st.line_chart(
                    step_transactions,
                    color="#00C982"
                )

            with col2:

                st.markdown(
                    "#### Fraud Transactions by Step"
                )

                step_fraud = (
                    filtered_step.set_index(
                        "step"
                    )[["fraud_transactions"]]
                )

                st.line_chart(
                    step_fraud,
                    color="#E07878"
                )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Amount by Step"
                )

                step_amount = (
                    filtered_step.set_index(
                        "step"
                    )[["total_amount"]]
                )

                st.line_chart(
                    step_amount,
                    color="#20E69A"
                )

            with col2:

                st.markdown(
                    "#### Fraud Rate by Step"
                )

                step_rate = (
                    filtered_step.set_index(
                        "step"
                    )[["fraud_rate_percent"]]
                )

                st.line_chart(
                    step_rate,
                    color="#00C982"
                )

            st.divider()

            # ======================================
            # DATA TABLES
            # ======================================

            st.subheader("Transaction Type Details")

            st.dataframe(
                filtered_type,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Step Details")

            st.dataframe(
                filtered_step,
                use_container_width=True,
                hide_index=True
            )



    # ==================================================
    # PAGE 3 - MACHINE LEARNING
    # ==================================================

    render_banking_analytics()


elif page == "Machine Learning":

    st.title("Machine Learning")
    st.caption(
        "Model Registry, Performance Evaluation & Model Intelligence"
    )

    st.divider()

    # ==============================================
    # MODEL REGISTRY
    # ==============================================

    model_specs = [
        {
            "name": "Bank Marketing",
            "task": "Customer Subscription Prediction",
            "path": Path("models/bank_marketing_rf.pkl"),
            "threshold": 0.23,
            "algorithm": "Random Forest",
            "features": 15,
            "preprocessor": "Available"
        },
        {
            "name": "Credit Card Fraud",
            "task": "Fraudulent Transaction Detection",
            "path": Path("models/random_forest_smote.joblib"),
            "threshold": 0.14,
            "algorithm": "Random Forest + SMOTE",
            "features": 30,
            "preprocessor": "SMOTE applied during training"
        },
        {
            "name": "PaySim",
            "task": "Mobile Money Fraud Detection",
            "path": Path("models/random_forest_paysim.pkl"),
            "threshold": 0.70,
            "algorithm": "Random Forest",
            "features": 7,
            "preprocessor": "Available"
        }
    ]

    # ==============================================
    # MODEL EVALUATION RESULTS
    # ==============================================

    evaluation_data = pd.DataFrame([
        {
            "Dataset": "Bank Marketing",
            "Model": "Random Forest",
            "Accuracy": 0.7513,
            "Precision": 0.2772,
            "Recall": 0.6994,
            "F1-score": 0.3968,
            "ROC-AUC": 0.7894,
            "PR-AUC": 0.4250,
            "Threshold": 0.23
        },
        {
            "Dataset": "Credit Card Fraud",
            "Model": "Random Forest + SMOTE",
            "Accuracy": 0.9987,
            "Precision": 0.5630,
            "Recall": 0.8000,
            "F1-score": 0.6600,
            "ROC-AUC": 0.9515,
            "PR-AUC": 0.7988,
            "Threshold": 0.14
        },
        {
            "Dataset": "PaySim",
            "Model": "Random Forest",
            "Accuracy": 0.9997,
            "Precision": 0.9634,
            "Recall": 0.7687,
            "F1-score": 0.8551,
            "ROC-AUC": 0.9986,
            "PR-AUC": 0.8817,
            "Threshold": 0.70
        }
    ])

    # ==============================================
    # REGISTRY SUMMARY
    # ==============================================

    st.subheader("Model Registry")

    loaded_count = sum(
        spec["path"].exists()
        for spec in model_specs
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Registered Models", 3)
    col2.metric("Model Artifacts Found", loaded_count)
    col3.metric("Prediction Tasks", 3)

    st.divider()

    # ==============================================
    # MODEL CARDS
    # ==============================================

    st.subheader("Registered Models")

    cards = st.columns(3)

    for index, spec in enumerate(model_specs):

        with cards[index]:

            st.markdown(f"### {spec['name']}")
            st.caption(spec["task"])

            if spec["path"].exists():
                st.success("Model Artifact Available")
            else:
                st.error("Model Artifact Missing")

            st.write(f"**Algorithm:** {spec['algorithm']}")
            st.write(f"**Features:** {spec['features']}")
            st.write(f"**Threshold:** {spec['threshold']:.0%}")
            st.write(f"**Preprocessor:** {spec['preprocessor']}")

            st.caption(
                f"Artifact: {spec['path'].as_posix()}"
            )

    st.divider()

    # ==============================================
    # MODEL PERFORMANCE EVALUATION
    # ==============================================

    st.subheader("Model Performance Evaluation")

    st.caption(
        "Evaluation results obtained from the trained models "
        "using their respective test datasets."
    )

    selected_evaluation = st.selectbox(
        "Select Model",
        evaluation_data["Dataset"].tolist()
    )

    selected_result = evaluation_data[
        evaluation_data["Dataset"] == selected_evaluation
    ].iloc[0]

    st.markdown("### Performance Indicators")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Accuracy",
        f"{selected_result['Accuracy']:.2%}"
    )

    col2.metric(
        "Precision",
        f"{selected_result['Precision']:.2%}"
    )

    col3.metric(
        "Recall",
        f"{selected_result['Recall']:.2%}"
    )

    col4.metric(
        "F1-score",
        f"{selected_result['F1-score']:.2%}"
    )

    col5.metric(
        "ROC-AUC",
        f"{selected_result['ROC-AUC']:.4f}"
    )

    st.metric(
        "PR-AUC",
        f"{selected_result['PR-AUC']:.4f}"
    )

    st.divider()

    # ==============================================
    # PERFORMANCE COMPARISON
    # ==============================================

    st.subheader("Performance Comparison")

    comparison_metrics = [
        "Accuracy",
        "Precision",
        "Recall",
        "F1-score",
        "ROC-AUC",
        "PR-AUC"
    ]

    comparison_chart = evaluation_data.set_index(
        "Dataset"
    )[comparison_metrics]

    st.bar_chart(
        comparison_chart,
        height=450
    )

    st.divider()

    # ==============================================
    # DETAILED EVALUATION RESULTS
    # ==============================================

    st.subheader("Detailed Evaluation Results")

    display_evaluation = evaluation_data.copy()

    for metric in comparison_metrics:
        display_evaluation[metric] = (
            display_evaluation[metric] * 100
        ).round(2).astype(str) + "%"

    display_evaluation["Threshold"] = (
        display_evaluation["Threshold"] * 100
    ).round(2).astype(str) + "%"

    st.dataframe(
        display_evaluation,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # ==============================================
    # THRESHOLD ANALYSIS
    # ==============================================

    st.subheader("Decision Threshold Analysis")

    threshold_data = evaluation_data[
        [
            "Dataset",
            "Threshold",
            "Precision",
            "Recall",
            "F1-score"
        ]
    ].copy()

    for metric in [
        "Threshold",
        "Precision",
        "Recall",
        "F1-score"
    ]:
        threshold_data[metric] = (
            threshold_data[metric] * 100
        ).round(2)

    st.dataframe(
        threshold_data,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Thresholds are selected according to the optimization "
        "strategy used during model development."
    )

    st.divider()

    # ==============================================
    # MACHINE LEARNING WORKFLOW
    # ==============================================

    st.subheader("BANKWISE Machine Learning Workflow")

    workflow_cols = st.columns(4)

    workflow_steps = [
        (
            "01 - Data Preparation",
            "Data cleaning, encoding and preprocessing."
        ),
        (
            "02 - Model Training",
            "Random Forest training and SMOTE balancing."
        ),
        (
            "03 - Model Evaluation",
            "Performance measurement and threshold optimization."
        ),
        (
            "04 - Prediction",
            "Fraud detection and customer subscription prediction."
        )
    ]

    for col, (title, description) in zip(
        workflow_cols,
        workflow_steps
    ):
        with col:
            st.markdown(f"**{title}**")
            st.caption(description)

    st.divider()



# ==================================================
# PAGE 4 - PREDICTION CENTER
# ==================================================

elif page == "Prediction Center":

    st.title("Prediction Center")

    st.caption(
        "Run real-time predictions using the BANKWISE machine learning models."
    )

    st.divider()

    selected_model = st.selectbox(
        "Select Prediction Model",
        ["Bank Marketing", "Credit Card Fraud", "PaySim Fraud"],
        key="prediction_model"
    )

    st.divider()

    # ==================================================
    # BANK MARKETING PREDICTION
    # ==================================================

    if selected_model == "Bank Marketing":

        st.subheader("Customer Subscription Prediction")
        st.caption("Enter customer and campaign information to estimate the probability of subscription.")

        with st.form("bank_marketing_prediction_form"):
            col1, col2, col3 = st.columns(3)

            with col1:
                age = st.number_input("Age", min_value=18, max_value=100, value=35, step=1)
                job = st.selectbox("Job", [
                    "admin.", "blue-collar", "entrepreneur", "housemaid",
                    "management", "retired", "self-employed", "services",
                    "student", "technician", "unemployed", "unknown"
                ])
                marital = st.selectbox("Marital Status", ["divorced", "married", "single"])
                education = st.selectbox("Education", ["primary", "secondary", "tertiary", "unknown"])
                default = st.selectbox("Credit in Default", ["no", "yes"])

            with col2:
                balance = st.number_input("Account Balance", value=1000.0, step=100.0)
                housing = st.selectbox("Housing Loan", ["no", "yes"])
                loan = st.selectbox("Personal Loan", ["no", "yes"])
                contact = st.selectbox("Contact Type", ["cellular", "telephone", "unknown"])
                day = st.number_input("Last Contact Day", min_value=1, max_value=31, value=15, step=1)

            with col3:
                month = st.selectbox("Last Contact Month", [
                    "jan", "feb", "mar", "apr", "may", "jun",
                    "jul", "aug", "sep", "oct", "nov", "dec"
                ])
                campaign = st.number_input("Contacts During This Campaign", min_value=1, value=1, step=1)
                pdays = st.number_input("Days Since Previous Contact", min_value=-1, value=-1, step=1)
                previous = st.number_input("Previous Contacts", min_value=0, value=0, step=1)
                poutcome = st.selectbox("Previous Campaign Outcome", ["failure", "other", "success", "unknown"])

            submitted = st.form_submit_button("Predict Subscription", use_container_width=True)

        if submitted:
            input_data = {
                "age": age,
                "job": job,
                "marital": marital,
                "education": education,
                "default": default,
                "balance": balance,
                "housing": housing,
                "loan": loan,
                "contact": contact,
                "day": day,
                "month": month,
                "campaign": campaign,
                "pdays": pdays,
                "previous": previous,
                "poutcome": poutcome
            }

            try:
                result = predict_bank_marketing(input_data)
                st.divider()
                st.subheader("Prediction Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Predicted Class", result["label"])
                col2.metric("Subscription Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")
                if result["prediction"] == 1:
                    st.success("The model predicts that this customer is likely to subscribe.")
                else:
                    st.info("The model predicts that this customer is unlikely to subscribe.")
            except Exception as e:
                st.error(f"Prediction error: {e}")

    # ==================================================
    # CREDIT CARD FRAUD PREDICTION
    # ==================================================

    elif selected_model == "Credit Card Fraud":

        st.subheader("Credit Card Transaction Fraud Detection")
        st.caption(
            "Enter the transaction features used by the trained model. "
            "The form loads the exact feature names and order from the model bundle."
        )

        try:
            credit_card_bundle = load_credit_card()
            credit_card_features = list(credit_card_bundle["feature_names"])
        except Exception as e:
            st.error(f"Could not load Credit Card model features: {e}")
            st.stop()

        with st.form("credit_card_prediction_form"):
            st.markdown("#### Transaction Features")
            feature_values = {}
            feature_columns = st.columns(4)

            for index, feature_name in enumerate(credit_card_features):
                with feature_columns[index % 4]:
                    if feature_name == "Time":
                        default_value = 0.0
                        step_value = 1.0
                    elif feature_name == "Amount":
                        default_value = 100.0
                        step_value = 1.0
                    else:
                        default_value = 0.0
                        step_value = 0.1

                    feature_values[feature_name] = st.number_input(
                        feature_name,
                        value=float(default_value),
                        step=float(step_value),
                        format="%.6f",
                        key=f"credit_card_feature_{feature_name}"
                    )

            submitted = st.form_submit_button(
                "Detect Fraud", use_container_width=True
            )

        if submitted:
            try:
                result = predict_credit_card(feature_values)
                st.divider()
                st.subheader("Fraud Detection Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Transaction Status", result["label"])
                col2.metric("Fraud Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")

                if result["prediction"] == 1:
                    st.error(
                        "Warning: the model classifies this transaction "
                        "as potentially fraudulent."
                    )
                else:
                    st.success(
                        "The model classifies this transaction as legitimate."
                    )
            except Exception as e:
                st.error(f"Prediction error: {e}")

    # ==================================================
    # PAYSIM FRAUD PREDICTION
    # ==================================================

    elif selected_model == "PaySim Fraud":

        st.subheader("PaySim Transaction Fraud Detection")
        st.caption("Enter the transaction details to evaluate its fraud probability.")

        with st.form("paysim_prediction_form"):
            col1, col2 = st.columns(2)

            with col1:
                step = st.number_input("Step", min_value=1, value=1, step=1)
                transaction_type = st.selectbox(
                    "Transaction Type", ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
                )
                amount = st.number_input("Transaction Amount", min_value=0.0, value=1000.0, step=100.0)
                oldbalance_org = st.number_input("Origin Old Balance", min_value=0.0, value=5000.0, step=100.0)

            with col2:
                newbalance_orig = st.number_input("Origin New Balance", min_value=0.0, value=4000.0, step=100.0)
                oldbalance_dest = st.number_input("Destination Old Balance", min_value=0.0, value=0.0, step=100.0)
                newbalance_dest = st.number_input("Destination New Balance", min_value=0.0, value=1000.0, step=100.0)

            submitted = st.form_submit_button("Detect Fraud", use_container_width=True)

        if submitted:
            input_data = {
                "step": step,
                "type": transaction_type,
                "amount": amount,
                "oldbalanceOrg": oldbalance_org,
                "newbalanceOrig": newbalance_orig,
                "oldbalanceDest": oldbalance_dest,
                "newbalanceDest": newbalance_dest
            }

            try:
                result = predict_paysim(input_data)
                st.divider()
                st.subheader("Fraud Detection Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Transaction Status", result["label"])
                col2.metric("Fraud Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")
                if result["prediction"] == 1:
                    st.error("Warning: the model classifies this transaction as potentially fraudulent.")
                else:
                    st.success("The model classifies this transaction as legitimate.")
            except Exception as e:
                st.error(f"Prediction error: {e}")


# ==================================================

# ==================================================
# PAGE 5 - UPLOAD NEW DATA
# ==================================================

elif page == "Upload New Data":

    st.title("Data Import Center")
    st.caption("Upload, preview and validate banking datasets.")

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Supported Formats", "CSV / Excel")
    col2.metric(
        "Upload Status",
        "Ready" if "uploaded_df" not in st.session_state else "Data Loaded"
    )
    col3.metric(
        "Rows Imported",
        f"{len(st.session_state['uploaded_df']):,}"
        if "uploaded_df" in st.session_state else "0"
    )

    st.divider()

    st.subheader("Upload Dataset")

    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        key="bankwise_upload"
    )

    if uploaded_file is not None:

        try:
            if uploaded_file.name.lower().endswith(".csv"):
                uploaded_df = pd.read_csv(uploaded_file)
            else:
                uploaded_df = pd.read_excel(uploaded_file)

            st.session_state["uploaded_df"] = uploaded_df.copy()
            st.session_state["uploaded_filename"] = uploaded_file.name

            st.success("Dataset uploaded successfully.")

        except Exception as e:
            st.error(f"File reading error: {e}")

    if "uploaded_df" in st.session_state:

        df = st.session_state["uploaded_df"]

        st.divider()
        st.subheader("Dataset Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Rows", f"{len(df):,}")
        col2.metric("Total Columns", f"{len(df.columns):,}")
        col3.metric("Missing Values", f"{int(df.isna().sum().sum()):,}")
        col4.metric("Duplicate Rows", f"{int(df.duplicated().sum()):,}")

        st.divider()

        st.subheader("Data Preview")

        st.dataframe(
            df.head(100),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Column Information")

        column_info = pd.DataFrame({
            "Column": df.columns,
            "Data Type": df.dtypes.astype(str).values,
            "Missing Values": df.isna().sum().values,
            "Unique Values": df.nunique().values
        })

        st.dataframe(
            column_info,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Data Validation")

        if df.empty:
            st.error("The uploaded dataset is empty.")

        elif len(df.columns) == 0:
            st.error("No columns detected.")

        else:
            st.success("Dataset structure is valid.")

            if df.isna().sum().sum() > 0:
                st.warning("Missing values detected. Use ETL Automation to clean them.")
            else:
                st.success("No missing values detected.")

            if df.duplicated().sum() > 0:
                st.warning("Duplicate records detected.")
            else:
                st.success("No duplicate records detected.")

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            csv_data = df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Dataset as CSV",
                data=csv_data,
                file_name="bankwise_dataset.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col2:
            if st.button("Clear Uploaded Dataset", use_container_width=True):
                st.session_state.pop("uploaded_df", None)
                st.session_state.pop("uploaded_filename", None)
                st.rerun()




# ==================================================
# PAGE 6 - ETL AUTOMATION
# ==================================================

elif page == "ETL Automation":

    st.title("ETL Automation Center")
    st.caption("Extract, Transform and Prepare Banking Data.")

    st.divider()

    silver_dir = Path(__file__).resolve().parents[2] / "data" / "silver"

    datasets = {
        "Bank Marketing": ("bank_marketing_clean.csv", ";", None),
        "Credit Card Fraud": ("creditcard_clean.csv", ",", None),
        "PaySim": ("paysim_clean.csv", ",", 100_000),
    }

    source_options = list(datasets.keys())

    if "uploaded_df" in st.session_state:
        source_options.append("Uploaded Dataset")

    selected_source = st.selectbox(
        "Select Source Dataset",
        source_options
    )

    if selected_source == "Uploaded Dataset":
        source_df = st.session_state["uploaded_df"].copy()
        source_description = "Manually uploaded dataset"
    else:
        filename, separator, row_limit = datasets[selected_source]
        source_path = silver_dir / filename

        if not source_path.exists():
            st.error(f"Dataset file not found: {filename}")
            st.stop()

        @st.cache_data(show_spinner="Loading dataset...")
        def load_etl_source(path, sep, limit):
            return pd.read_csv(path, sep=sep, nrows=limit)

        try:
            source_df = load_etl_source(
                str(source_path), separator, row_limit
            )
            source_description = filename
        except Exception as e:
            st.error(f"Dataset loading error: {e}")
            st.stop()

        if row_limit:
            st.info(
                "PaySim interactive ETL uses the first 100,000 rows "
                "to avoid loading the entire 499 MB file into memory. "
                "The original Silver dataset is not modified."
            )

    st.success(f"Source loaded: {selected_source}")

    st.subheader("ETL Pipeline Overview")

    workflow_cols = st.columns(3)
    workflow_cols[0].markdown("### 01 | EXTRACT")
    workflow_cols[0].caption("Load data from Silver or uploaded files.")

    workflow_cols[1].markdown("### 02 | TRANSFORM")
    workflow_cols[1].caption("Clean and prepare the dataset.")

    workflow_cols[2].markdown("### 03 | LOAD")
    workflow_cols[2].caption("Export the processed result.")

    st.divider()

    st.subheader("Source Dataset")

    col1, col2, col3 = st.columns(3)

    col1.metric("Source Rows", f"{len(source_df):,}")
    col2.metric("Source Columns", f"{len(source_df.columns):,}")
    col3.metric(
        "Source Duplicates",
        f"{source_df.duplicated().sum():,}"
    )

    st.caption(f"Source: {source_description}")

    st.divider()
    st.subheader("Transformation Configuration")

    remove_duplicates = st.checkbox(
        "Remove duplicate records", value=True
    )

    remove_empty_columns = st.checkbox(
        "Remove completely empty columns", value=True
    )

    clean_column_names = st.checkbox(
        "Clean column names", value=True
    )

    missing_strategy = st.selectbox(
        "Missing Values Strategy",
        [
            "Keep missing values",
            "Remove rows with missing values",
            "Fill numeric values with median",
            "Fill numeric values with 0",
            "Fill missing values with Unknown"
        ]
    )

    st.divider()

    if st.button(
        "Run ETL Pipeline",
        type="primary",
        use_container_width=True
    ):

        transformed_df = source_df.copy()

        try:
            if clean_column_names:
                transformed_df.columns = [
                    str(col).strip().replace(" ", "_")
                    for col in transformed_df.columns
                ]

            if remove_empty_columns:
                transformed_df = transformed_df.dropna(
                    axis=1, how="all"
                )

            if remove_duplicates:
                transformed_df = transformed_df.drop_duplicates()

            if missing_strategy == "Remove rows with missing values":
                transformed_df = transformed_df.dropna()

            elif missing_strategy == "Fill numeric values with median":
                numeric_columns = transformed_df.select_dtypes(
                    include="number"
                ).columns

                for col in numeric_columns:
                    median_value = transformed_df[col].median()
                    if pd.notna(median_value):
                        transformed_df[col] = transformed_df[col].fillna(
                            median_value
                        )

            elif missing_strategy == "Fill numeric values with 0":
                numeric_columns = transformed_df.select_dtypes(
                    include="number"
                ).columns

                transformed_df[numeric_columns] = (
                    transformed_df[numeric_columns].fillna(0)
                )

            elif missing_strategy == "Fill missing values with Unknown":
                transformed_df = transformed_df.fillna("Unknown")

            st.session_state["etl_result"] = transformed_df
            st.session_state["etl_source_rows"] = len(source_df)
            st.session_state["etl_source_name"] = selected_source

            st.success("ETL Pipeline executed successfully!")

        except Exception as e:
            st.error(f"ETL Pipeline Error: {e}")

    if "etl_result" in st.session_state:

        result_df = st.session_state["etl_result"]

        st.divider()
        st.subheader("ETL Execution Results")

        st.caption(
            f"Processed source: {st.session_state.get('etl_source_name', 'Dataset')}"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Rows Before",
            f"{st.session_state['etl_source_rows']:,}"
        )

        col2.metric("Rows After", f"{len(result_df):,}")

        col3.metric(
            "Duplicates Remaining",
            f"{result_df.duplicated().sum():,}"
        )

        col4.metric(
            "Missing Values Remaining",
            f"{result_df.isna().sum().sum():,}"
        )

        st.divider()
        st.subheader("Transformed Dataset")

        st.dataframe(
            result_df.head(100),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Processed Dataset",
            data=result_df.to_csv(index=False).encode("utf-8"),
            file_name="bankwise_processed_data.csv",
            mime="text/csv",
            use_container_width=True
        )


# ==================================================
# PAGE 7 - POWER BI INTEGRATION
# ==================================================

elif page == "Power BI Integration":

    st.title("Power BI Refresh Integration")

    st.caption(
        "Integration between BANKWISE and Power BI Desktop."
    )

    st.divider()

    st.success("Power BI refresh integration is implemented.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Refresh Automation")
        st.markdown("""
        - Power Automate Desktop integration
        - Refresh triggered after successful Gold processing
        - Flow: `BANKWISE_POWERBI_REFRESH`
        """)

    with col2:
        st.subheader("Data Warehouse")
        st.markdown("""
        - PostgreSQL Data Warehouse
        - Three integrated datasets
        - Eight Gold analytical tables
        """)

    st.divider()

    st.subheader("Integration Workflow")

    st.markdown("""
    1. New CSV files are detected by BANKWISE.
    2. Data validation and batch predictions are executed.
    3. Gold analytical tables are refreshed.
    4. Power Automate Desktop launches the Power BI refresh flow.
    """)

    st.info(
        "Power BI Desktop must be open for the desktop automation "
        "to perform the refresh."
    )

    st.caption(
        "Integration and Desktop refresh were tested successfully."
    )


# PAGE 8 - MONITORING & TESTING
# ==================================================

elif page == "Monitoring & Testing":

    st.title("Monitoring & Testing")

    st.caption(
        "Live monitoring of incoming files, batch predictions "
        "and PostgreSQL processing activity."
    )

    st.divider()

    def render_monitoring():

        st.subheader("System Monitoring")

        try:
            with engine.connect() as connection:

                database_status = connection.execute(
                    text("""
                        SELECT
                            current_database() AS database_name,
                            current_user AS database_user,
                            NOW() AS checked_at
                    """)
                ).mappings().one()

                files_summary = pd.read_sql_query(
                    text("""
                        SELECT
                            COUNT(*) AS total_files,
                            COUNT(*) FILTER (WHERE status = 'pending') AS pending_files,
                            COUNT(*) FILTER (WHERE status = 'processing') AS processing_files,
                            COUNT(*) FILTER (WHERE status = 'completed') AS completed_files,
                            COUNT(*) FILTER (WHERE status = 'failed') AS failed_files,
                            COALESCE(SUM(total_rows), 0) AS total_rows,
                            COALESCE(SUM(processed_rows), 0) AS processed_rows
                        FROM public.processed_files
                    """),
                    connection
                )

                recent_files = pd.read_sql_query(
                    text("""
                        SELECT
                            file_id, dataset_name, file_name, status,
                            total_rows, processed_rows, error_message,
                            created_at, started_at, completed_at
                        FROM public.processed_files
                        ORDER BY created_at DESC
                        LIMIT 100
                    """),
                    connection
                )

                prediction_summaries = []
                evaluation_summaries = []

                prediction_schemas = [
                    ("Bank Marketing", "bank_marketing"),
                    ("Credit Card Fraud", "creditcard"),
                    ("PaySim", "paysim"),
                ]

                for dataset_label, schema_name in prediction_schemas:

                    prediction_row = connection.execute(
                        text(f'''
                            SELECT
                                COUNT(*) AS total_predictions,
                                COUNT(*) FILTER (
                                    WHERE actual_label IS NOT NULL
                                ) AS labeled_predictions,
                                MAX(created_at) AS last_prediction
                            FROM "{schema_name}".predictions
                        ''')
                    ).mappings().one()

                    prediction_summaries.append({
                        "Dataset": dataset_label,
                        "Predictions": int(prediction_row["total_predictions"] or 0),
                        "With Actual Label": int(prediction_row["labeled_predictions"] or 0),
                        "Last Prediction": prediction_row["last_prediction"],
                    })

                    evaluation_row = connection.execute(
                        text(f'''
                            SELECT
                                COUNT(*) AS labeled_rows,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = prediction::text
                                ) AS correct_predictions,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '1'
                                      AND prediction::text = '1'
                                ) AS true_positive,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '0'
                                      AND prediction::text = '1'
                                ) AS false_positive,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '0'
                                      AND prediction::text = '0'
                                ) AS true_negative,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '1'
                                      AND prediction::text = '0'
                                ) AS false_negative
                            FROM "{schema_name}".predictions
                            WHERE actual_label IS NOT NULL
                        ''')
                    ).mappings().one()

                    labeled = int(evaluation_row["labeled_rows"] or 0)
                    tp = int(evaluation_row["true_positive"] or 0)
                    fp = int(evaluation_row["false_positive"] or 0)
                    tn = int(evaluation_row["true_negative"] or 0)
                    fn = int(evaluation_row["false_negative"] or 0)

                    if labeled:
                        accuracy = (tp + tn) / labeled
                        precision = tp / (tp + fp) if (tp + fp) else 0.0
                        recall = tp / (tp + fn) if (tp + fn) else 0.0
                        f1_score = (
                            2 * precision * recall / (precision + recall)
                            if (precision + recall) else 0.0
                        )

                        evaluation_summaries.append({
                            "Dataset": dataset_label,
                            "Labeled Rows": labeled,
                            "Accuracy": accuracy,
                            "Precision": precision,
                            "Recall": recall,
                            "F1-score": f1_score,
                        })

        except Exception as e:
            st.error(f"Monitoring database error: {e}")
            st.caption(
                "Verify PostgreSQL access and the processed_files and predictions tables."
            )
            return

        summary = files_summary.iloc[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("Database", database_status["database_name"])
        col2.metric("Connection User", database_status["database_user"])
        col3.metric(
            "Last Check",
            pd.Timestamp(database_status["checked_at"]).strftime("%H:%M:%S")
        )

        st.divider()
        st.subheader("Incoming Files")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Files", f"{int(summary['total_files']):,}")
        col2.metric("Pending", f"{int(summary['pending_files']):,}")
        col3.metric("Processing", f"{int(summary['processing_files']):,}")
        col4.metric("Failed", f"{int(summary['failed_files']):,}")

        col1, col2, col3 = st.columns(3)
        col1.metric("Completed Files", f"{int(summary['completed_files']):,}")
        col2.metric("Total Rows", f"{int(summary['total_rows']):,}")
        col3.metric("Processed Rows", f"{int(summary['processed_rows']):,}")

        st.divider()
        st.subheader("File Processing Status")

        status_data = pd.DataFrame({
            "Status": ["Pending", "Processing", "Completed", "Failed"],
            "Files": [
                int(summary["pending_files"]),
                int(summary["processing_files"]),
                int(summary["completed_files"]),
                int(summary["failed_files"]),
            ],
        }).set_index("Status")

        st.bar_chart(status_data, color="#00C982")

        st.subheader("Recent Incoming Files")

        if recent_files.empty:
            st.info("No incoming files have been registered yet.")
        else:
            st.dataframe(recent_files, use_container_width=True, hide_index=True)

            failed_files = recent_files[
                recent_files["status"].astype(str).str.lower() == "failed"
            ]

            if not failed_files.empty:
                st.subheader("Processing Errors")
                st.dataframe(
                    failed_files[
                        ["file_id", "dataset_name", "file_name", "error_message"]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

        st.divider()
        st.subheader("Prediction Monitoring")

        prediction_df = pd.DataFrame(prediction_summaries)
        st.dataframe(prediction_df, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Model Evaluation")

        if evaluation_summaries:
            evaluation_df = pd.DataFrame(evaluation_summaries)

            for metric in ["Accuracy", "Precision", "Recall", "F1-score"]:
                evaluation_df[metric] = (
                    evaluation_df[metric] * 100
                ).round(2).astype(str) + "%"

            st.caption(
                "Metrics use only rows with an actual_label. "
                "The positive class is assumed to be 1."
            )
            st.dataframe(
                evaluation_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "Evaluation is unavailable because no prediction rows "
                "contain actual_label values."
            )

        st.divider()
        st.caption(
            "Monitoring reads existing PostgreSQL tables; "
            "it does not create duplicate tables."
        )

    if hasattr(st, "fragment"):
        @st.fragment(run_every=10)
        def monitoring_fragment():
            render_monitoring()

        monitoring_fragment()
        st.caption("Automatic refresh: every 10 seconds.")
    else:
        st.warning(
            "Automatic refresh requires a Streamlit version supporting "
            "st.fragment. Monitoring remains available after a manual rerun."
        )
        render_monitoring()


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "BANKWISE | 2026 | Intelligent Banking Analytics"
)

