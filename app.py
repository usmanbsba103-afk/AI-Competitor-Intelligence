import os
import json
import sqlite3
import hashlib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="STRATEX AI | Competitor Intelligence & Market Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- 2. DUAL-PERSISTENT AUTHENTICATION STORE (SQLITE + JSON BACKUP) ---
DB_PATH = "users_auth.db"
JSON_BACKUP_PATH = "registered_analysts.json"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.strip().encode()).hexdigest()


def load_json_users() -> dict:
    if os.path.exists(JSON_BACKUP_PATH):
        try:
            with open(JSON_BACKUP_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_json_users(users_dict: dict):
    try:
        with open(JSON_BACKUP_PATH, "w", encoding="utf-8") as f:
            json.dump(users_dict, f, indent=2)
    except Exception:
        pass


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            organization TEXT
        )
        """
    )
    try:
        c.execute("ALTER TABLE users ADD COLUMN organization TEXT")
    except sqlite3.OperationalError:
        pass

    default_users = {
        "admin": {
            "password_hash": hash_password("fyp2026"),
            "full_name": "Usman Naveed",
            "organization": "FMS - IIUI",
        },
        "usman@iiui.edu.pk": {
            "password_hash": hash_password("fyp2026"),
            "full_name": "Usman Naveed",
            "organization": "FMS - IIUI",
        },
    }

    backup = load_json_users()
    merged = {**default_users, **backup}
    save_json_users(merged)

    for uname, info in merged.items():
        c.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, full_name, organization) VALUES (?, ?, ?, ?)",
            (uname, info["password_hash"], info.get("full_name", uname.title()), info.get("organization", "FMS - IIUI")),
        )
    conn.commit()
    conn.close()


def register_user(
    username: str,
    password: str,
    confirm_password: str,
) -> tuple[bool, str, str]:
    uname = username.strip().lower()
    if not uname:
        return False, "Please enter an Email or Username.", ""
    if len(password.strip()) < 4:
        return False, "Password must be at least 4 characters long.", ""
    if password.strip() != confirm_password.strip():
        return False, "Passwords do not match. Please re-enter carefully.", ""

    display_name = uname.split("@")[0].replace(".", " ").replace("_", " ").title()
    org = "FMS - IIUI"
    p_hash = hash_password(password)

    backup = load_json_users()
    if uname in backup:
        return False, "An account with this Email or Username already exists. Please switch to 'Sign in'.", ""

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT username FROM users WHERE username = ?", (uname,))
    if c.fetchone():
        conn.close()
        return False, "An account with this Email or Username already exists. Please switch to 'Sign in'.", ""

    c.execute(
        "INSERT INTO users (username, password_hash, full_name, organization) VALUES (?, ?, ?, ?)",
        (uname, p_hash, display_name, org),
    )
    conn.commit()
    conn.close()

    backup[uname] = {"password_hash": p_hash, "full_name": display_name, "organization": org}
    save_json_users(backup)
    return True, "Account created successfully!", display_name


def verify_user(username: str, password: str) -> tuple[bool, str]:
    uname = username.strip().lower()
    if not uname or not password.strip():
        return False, ""
    p_hash = hash_password(password)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT password_hash, full_name FROM users WHERE username = ?", (uname,))
    row = c.fetchone()
    conn.close()

    if row and row[0] == p_hash:
        return True, row[1] or uname.title()

    backup = load_json_users()
    if uname in backup and backup[uname]["password_hash"] == p_hash:
        return True, backup[uname].get("full_name", uname.title())

    return False, ""


init_db()

# --- 3. SESSION STATE ---
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "current_user" not in st.session_state:
    st.session_state.current_user = ""
if "display_name" not in st.session_state:
    st.session_state.display_name = ""
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Light"


# --- 4. ATTRACTIVE EMERALD, AMBER-GOLD & CORAL THEME (CRYSTAL CLEAR LIGHT & DARK) ---
def apply_safe_theme():
    is_dark = st.session_state.authenticated and (st.session_state.theme_mode == "Dark")

    if is_dark:
        bg_main = "#13191D"
        bg_card = "#1B242A"
        bg_sidebar = "#171F24"
        input_bg = "#232E35"
        text_bright = "#F8FAFC"
        text_sub = "#CBD5E1"
        border_col = "#31414B"
        soft_tint = "#1E2D2B"
        accent = "#10B981"
        accent_2 = "#F59E0B"
        hero_bg = "linear-gradient(135deg, #13382E 0%, #1F2933 55%, #3B2814 100%)"
        glass_bg = "linear-gradient(145deg, #232E35, #171F24)"
        glass_border = "rgba(16, 185, 129, 0.45)"
        knob_pos = "translateX(84px)"
        knob_bg = "#10B981"
        left_op = "1"
        right_op = "0"
        sb_card_bg = "linear-gradient(145deg, #1E282F, #171F24)"
        sb_hover_bg = "linear-gradient(145deg, #163A32, #232E35)"
    else:
        bg_main = "#F6F8F7"
        bg_card = "#FFFFFF"
        bg_sidebar = "#EEF3F1"
        input_bg = "#FFFFFF"
        text_bright = "#111827"
        text_sub = "#374151"
        border_col = "#CBD5D1"
        soft_tint = "#ECFDF5"
        accent = "#059669"
        accent_2 = "#D97706"
        hero_bg = "linear-gradient(135deg, #ECFDF5 0%, #FEF3C7 100%)"
        glass_bg = "linear-gradient(145deg, #E2E8E5, #CBD5D1)"
        glass_border = "#FFFFFF"
        knob_pos = "translateX(0px)"
        knob_bg = "#FFFFFF"
        left_op = "0"
        right_op = "1"
        sb_card_bg = "linear-gradient(145deg, #FFFFFF, #F3F7F5)"
        sb_hover_bg = "linear-gradient(145deg, #ECFDF5, #FEF3C7)"

    st.markdown(
        f"""
        <style>
        .block-container {{
            padding-top: 3.6rem !important;
        }}
        .stApp {{
            background-color: {bg_main};
            color: {text_bright};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {bg_sidebar};
            border-right: 1px solid {border_col};
        }}
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] small {{
            color: {text_bright} !important;
        }}
        .stMarkdown p, .stMarkdown li, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
        label[data-testid="stWidgetLabel"] p, div[data-testid="stCaptionContainer"] p {{
            color: {text_bright} !important;
        }}

        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div {{
            background-color: {input_bg} !important;
            color: {text_bright} !important;
            border-color: {border_col} !important;
        }}
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] div,
        input {{
            color: {text_bright} !important;
        }}
        ul[role="listbox"] {{
            background-color: {bg_card} !important;
        }}
        ul[role="listbox"] li {{
            color: {text_bright} !important;
        }}
        button[data-baseweb="tab"] {{
            color: {text_sub} !important;
            font-weight: 700 !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {accent} !important;
            border-bottom-color: {accent} !important;
        }}

        /* --- SIDEBAR INTERACTIVE CARDS --- */
        .sb-profile-card {{
            background: {sb_card_bg};
            border: 1.5px solid {border_col};
            border-left: 5px solid {accent};
            border-radius: 16px;
            padding: 1rem 1.05rem;
            margin-bottom: 0.75rem;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
            transition: all 0.3s ease;
            cursor: pointer;
        }}
        .sb-profile-card:hover {{
            transform: translateY(-3px);
            background: {sb_hover_bg};
            border-color: {accent};
            box-shadow: 0 12px 24px rgba(16, 185, 129, 0.25);
        }}
        .sb-avatar-row {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        .sb-avatar {{
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background: linear-gradient(135deg, #059669 0%, #D97706 100%);
            color: #FFFFFF !important;
            font-weight: 900;
            font-size: 1.05rem;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .sb-user-name {{
            font-size: 1.02rem;
            font-weight: 800;
            color: {text_bright} !important;
            margin: 0;
        }}
        .sb-user-id {{
            font-size: 0.78rem;
            font-weight: 600;
            color: {text_sub} !important;
        }}
        .sb-status-pill {{
            display: inline-block;
            margin-top: 0.65rem;
            background: rgba(16, 185, 129, 0.16);
            border: 1px solid rgba(16, 185, 129, 0.5);
            color: {accent} !important;
            font-size: 0.72rem;
            font-weight: 800;
            padding: 2px 10px;
            border-radius: 999px;
        }}
        .sb-data-header {{
            background: {sb_card_bg};
            border: 1.5px solid {border_col};
            border-top: 4px solid {accent_2};
            border-radius: 14px;
            padding: 0.9rem 1rem;
            margin-bottom: 0.65rem;
            transition: all 0.3s ease;
            cursor: pointer;
        }}
        .sb-data-header:hover {{
            transform: translateY(-2px);
            background: {sb_hover_bg};
            border-color: {accent_2};
            box-shadow: 0 10px 22px rgba(217, 119, 6, 0.25);
        }}
        .sb-data-title {{
            font-size: 0.96rem;
            font-weight: 800;
            color: {text_bright} !important;
            margin: 0;
        }}
        .sb-data-sub {{
            font-size: 0.76rem;
            color: {text_sub} !important;
            margin-top: 3px;
        }}
        section[data-testid="stSidebar"] div[data-testid="stFileUploader"] {{
            background: {bg_card} !important;
            border: 1.5px dashed {accent} !important;
            border-radius: 14px;
            padding: 0.55rem;
            transition: all 0.3s ease;
        }}
        section[data-testid="stSidebar"] div[data-testid="stFileUploader"] section {{
            background-color: {bg_card} !important;
            color: {text_bright} !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stFileUploader"] button {{
            background: linear-gradient(135deg, #059669 0%, #D97706 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stFileUploader"]:hover {{
            transform: translateY(-2px);
            border-style: solid !important;
            border-color: {accent_2} !important;
            box-shadow: 0 10px 24px rgba(16, 185, 129, 0.25);
        }}
        .sb-file-status {{
            background: {sb_card_bg};
            border: 1.5px solid {border_col};
            border-left: 4px solid {accent};
            border-radius: 12px;
            padding: 0.72rem 0.9rem;
            margin-top: 0.55rem;
            margin-bottom: 0.7rem;
            font-size: 0.8rem;
            font-weight: 700;
            color: {text_bright} !important;
            transition: all 0.28s ease;
            cursor: pointer;
        }}
        .sb-file-status:hover {{
            transform: translateY(-2px);
            border-color: {accent};
            background: {sb_hover_bg};
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            background: linear-gradient(135deg, #374151 0%, #1F2937 100%) !important;
            border: 1px solid {border_col} !important;
            transition: all 0.28s ease !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background: linear-gradient(135deg, #DC2626 0%, #E11D48 100%) !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 20px rgba(225, 29, 72, 0.35) !important;
        }}

        /* Top Login Title Banner */
        .brand-top-banner {{
            background: linear-gradient(135deg, #064E3B 0%, #047857 52%, #B45309 100%);
            padding: 1.9rem 2.2rem;
            border-radius: 20px;
            border: 2px solid rgba(251, 191, 36, 0.45);
            box-shadow: 0 12px 30px rgba(6, 78, 59, 0.25);
            text-align: center;
            margin-top: 0.4rem;
            margin-bottom: 1.5rem;
            transition: all 0.35s ease;
            cursor: pointer;
        }}
        .brand-top-banner:hover {{
            transform: translateY(-4px) scale(1.01);
            background: linear-gradient(135deg, #047857 0%, #059669 50%, #D97706 100%);
            border-color: #FDE68A;
            box-shadow: 0 20px 44px rgba(217, 119, 6, 0.35);
        }}
        .brand-logo-badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #FEF3C7 !important;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            padding: 5px 16px;
            border-radius: 999px;
            margin-bottom: 0.75rem;
        }}
        .brand-main-title {{
            background: linear-gradient(90deg, #FFFFFF 0%, #FEF08A 50%, #A7F3D0 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2.25rem;
            font-weight: 900;
            margin: 0;
            line-height: 1.22;
        }}
        .brand-tagline {{
            color: #ECFDF5 !important;
            font-size: 0.96rem;
            font-weight: 500;
            margin: 0.55rem 0 0 0;
        }}

        /* Google-Style Clean Auth Card Header */
        .google-card-head {{
            text-align: center;
            padding-bottom: 0.5rem;
        }}
        .google-g-mark {{
            display: inline-block;
            font-size: 1.55rem;
            font-weight: 900;
            letter-spacing: 1px;
            background: linear-gradient(90deg, #059669, #D97706, #E11D48);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }}
        .google-head-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: #111827 !important;
            margin: 0;
        }}
        .google-head-sub {{
            font-size: 0.92rem;
            color: #4B5563 !important;
            margin-top: 0.25rem;
        }}

        /* 3D Glassmorphism Sliding Toggle */
        .glass-wrap {{
            display: flex;
            justify-content: flex-end;
            width: 100%;
            margin-bottom: 6px;
        }}
        .glass-pill {{
            position: relative;
            width: 146px;
            height: 52px;
            border-radius: 999px;
            background: {glass_bg};
            border: 1.5px solid {glass_border};
            box-shadow: 0 8px 20px rgba(0,0,0,0.18);
            display: flex;
            align-items: center;
            padding: 4px;
            transition: all 0.4s ease;
        }}
        .glass-knob {{
            position: relative;
            z-index: 2;
            width: 42px;
            height: 42px;
            border-radius: 50%;
            background: {knob_bg};
            box-shadow: 0 3px 8px rgba(0,0,0,0.25);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 19px;
            transform: {knob_pos};
            transition: transform 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);
        }}
        .glass-lbl-left {{
            position: absolute;
            left: 22px;
            font-size: 1rem;
            font-weight: 700;
            color: #F8FAFC !important;
            opacity: {left_op};
        }}
        .glass-lbl-right {{
            position: absolute;
            right: 22px;
            font-size: 1rem;
            font-weight: 700;
            color: #111827 !important;
            opacity: {right_op};
        }}

        /* Dashboard Hero Header */
        .hero-box {{
            background: {hero_bg};
            padding: 1.7rem 2rem;
            border-radius: 16px;
            border: 1.5px solid {border_col};
            border-left: 7px solid {accent};
            margin-bottom: 1.3rem;
            box-shadow: 0 8px 24px rgba(5, 150, 105, 0.14);
            transition: all 0.3s ease;
        }}
        .hero-box:hover {{
            border-color: {accent};
            box-shadow: 0 12px 28px rgba(5, 150, 105, 0.24);
        }}
        .hero-tag {{
            display: inline-block;
            background: linear-gradient(90deg, #059669, #D97706);
            color: #FFFFFF !important;
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 4px 12px;
            border-radius: 999px;
            margin-bottom: 0.5rem;
        }}
        .hero-heading {{
            color: {text_bright} !important;
            font-size: 2.05rem;
            font-weight: 900;
            margin: 0;
            line-height: 1.2;
        }}
        .hero-sub {{
            color: {text_sub} !important;
            font-size: 0.96rem;
            font-weight: 600;
            margin: 0.4rem 0 0 0;
        }}

        /* Interactive KPI Cards */
        .kpi-card {{
            background: {bg_card};
            border: 1.5px solid {border_col};
            border-top: 4px solid {accent};
            border-radius: 14px;
            padding: 1.15rem 1.2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
            transition: all 0.25s ease;
            cursor: pointer;
            min-height: 126px;
        }}
        .kpi-card:hover {{
            transform: translateY(-4px);
            border-color: {accent_2};
            background-color: {soft_tint};
            box-shadow: 0 10px 24px rgba(16, 185, 129, 0.2);
        }}
        .kpi-label {{
            font-size: 0.78rem;
            font-weight: 800;
            text-transform: uppercase;
            color: {text_sub} !important;
            margin-bottom: 0.35rem;
        }}
        .kpi-value {{
            font-size: 1.48rem;
            font-weight: 900;
            color: {text_bright} !important;
        }}
        .kpi-hint {{
            font-size: 0.76rem;
            color: {accent_2} !important;
            margin-top: 0.4rem;
            font-weight: 700;
        }}
        .kpi-detail {{
            max-height: 0;
            opacity: 0;
            overflow: hidden;
            transition: all 0.28s ease;
            font-size: 0.82rem;
            color: {text_bright} !important;
            background: {soft_tint};
            border: 1px solid {accent};
            border-radius: 8px;
            padding: 0 0.6rem;
            font-weight: 600;
        }}
        .kpi-card:hover .kpi-detail {{
            max-height: 95px;
            opacity: 1;
            padding: 0.45rem 0.65rem;
            margin-top: 0.5rem;
        }}
        .kpi-card:hover .kpi-hint {{
            display: none;
        }}

        /* Self-Explanatory Simulator 4-Card System */
        .sim-explain-card {{
            background: {bg_card};
            border: 1.5px solid {border_col};
            border-top: 5px solid {accent};
            border-radius: 15px;
            padding: 1.1rem 1.15rem;
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06);
            transition: all 0.28s ease;
            height: 100%;
            min-height: 205px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .sim-explain-card:hover {{
            transform: translateY(-4px);
            border-color: {accent_2};
            background: {soft_tint};
            box-shadow: 0 12px 26px rgba(16, 185, 129, 0.22);
        }}
        .sim-step-badge {{
            display: inline-block;
            background: {soft_tint};
            border: 1px solid {accent};
            color: {accent} !important;
            font-size: 0.72rem;
            font-weight: 800;
            text-transform: uppercase;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 0.45rem;
            width: fit-content;
        }}
        .sim-card-title {{
            font-size: 0.9rem;
            font-weight: 800;
            color: {text_bright} !important;
            margin-bottom: 0.25rem;
        }}
        .sim-card-val {{
            font-size: 1.38rem;
            font-weight: 900;
            color: {accent} !important;
            margin: 0.2rem 0;
            line-height: 1.2;
        }}
        .sim-card-change {{
            font-size: 0.8rem;
            font-weight: 700;
            color: {accent_2} !important;
            margin-bottom: 0.45rem;
        }}
        .sim-card-meaning {{
            font-size: 0.78rem;
            color: {text_sub} !important;
            border-top: 1px dashed {border_col};
            padding-top: 0.45rem;
            line-height: 1.4;
        }}

        /* Easy-to-Read Chart Explanation Box */
        .chart-explain-box {{
            background-color: {bg_card};
            border: 1px solid {border_col};
            border-left: 5px solid {accent};
            padding: 0.9rem 1.1rem;
            border-radius: 10px;
            font-size: 0.88rem;
            color: {text_bright} !important;
            margin-top: -0.2rem;
            margin-bottom: 1.4rem;
            line-height: 1.55;
        }}
        .chart-explain-title {{
            color: {accent} !important;
            font-weight: 800;
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 4px;
        }}

        /* SWOT Cards */
        .swot-card {{
            background: {bg_card};
            border: 1.5px solid {border_col};
            border-radius: 14px;
            padding: 1.2rem 1.35rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 14px rgba(0,0,0,0.06);
        }}
        .swot-card-s {{ border-left: 6px solid #10B981; }}
        .swot-card-w {{ border-left: 6px solid #F59E0B; }}
        .swot-card-o {{ border-left: 6px solid #0EA5E9; }}
        .swot-card-t {{ border-left: 6px solid #E11D48; }}
        .swot-title {{
            font-size: 1.12rem;
            font-weight: 900;
            color: {text_bright} !important;
            margin-bottom: 0.25rem;
        }}
        .swot-sub {{
            font-size: 0.82rem;
            color: {text_sub} !important;
            margin-bottom: 0.75rem;
            font-style: italic;
        }}
        .swot-item {{
            font-size: 0.9rem;
            color: {text_bright} !important;
            margin-bottom: 0.55rem;
            line-height: 1.48;
        }}

        /* Primary Gradient Buttons */
        .stButton > button, .stDownloadButton > button, div[data-testid="stFormSubmitButton"] > button {{
            background: linear-gradient(135deg, #059669 0%, #D97706 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            font-size: 0.95rem !important;
            padding: 0.6rem 1.2rem !important;
            box-shadow: 0 4px 12px rgba(5, 150, 105, 0.25) !important;
        }}
        .stButton > button p, .stDownloadButton > button p, div[data-testid="stFormSubmitButton"] > button p {{
            color: #FFFFFF !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return "🌙" if is_dark else "☀️"


knob_icon = apply_safe_theme()


# --- 5. GOOGLE-STYLE SIGN IN & ONE-TIME ACCOUNT CREATION PORTAL ---
def render_login():
    components.html(
        """
        <script>
        const disableAutofill = () => {
            const inputs = window.parent.document.querySelectorAll('input');
            inputs.forEach(inp => {
                inp.setAttribute('autocomplete', 'new-password');
            });
        };
        setTimeout(disableAutofill, 250);
        setTimeout(disableAutofill, 900);
        </script>
        """,
        height=0,
    )

    _, banner_col, _ = st.columns([0.45, 2.3, 0.45])
    with banner_col:
        st.markdown(
            """
            <div class="brand-top-banner">
                <div class="brand-logo-badge">✦ STRATEX AI • FMS ENTERPRISE SUITE</div>
                <h1 class="brand-main-title">AI-Powered Competitor Intelligence &amp; Market Analysis</h1>
                <p class="brand-tagline">Strategic Market Benchmarking • Automated SWOT Intelligence • 12-Month AI Future Profit Forecaster</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    _, auth_col, _ = st.columns([1.05, 1.3, 1.05])
    with auth_col:
        tab_signin, tab_register = st.tabs(["Sign in", "Create account"])

        with tab_signin:
            with st.form("google_signin_form"):
                st.markdown(
                    """
                    <div class="google-card-head">
                        <div class="google-g-mark">STRATEX</div>
                        <div class="google-head-title">Sign in</div>
                        <div class="google-head-sub">Use your STRATEX AI Analyst Account</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                u_in = st.text_input("Email or Username", placeholder="Enter your email or username")
                p_in = st.text_input("Password", type="password", placeholder="Enter your password")
                if st.form_submit_button("Sign in →", use_container_width=True):
                    ok, dname = verify_user(u_in, p_in)
                    if ok:
                        st.session_state.authenticated = True
                        st.session_state.current_user = u_in.strip().lower()
                        st.session_state.display_name = dname
                        st.rerun()
                    else:
                        st.error("Couldn't find your account or wrong password. Check your details or use 'Create account' once.")

        with tab_register:
            with st.form("google_register_form"):
                st.markdown(
                    """
                    <div class="google-card-head">
                        <div class="google-g-mark">STRATEX</div>
                        <div class="google-head-title">Create your STRATEX Account</div>
                        <div class="google-head-sub">Register once — sign in anytime with your email &amp; password</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                new_u = st.text_input("Email or Username", placeholder="Enter your email or username")
                new_p = st.text_input("Create Password", type="password", placeholder="Create your password")
                conf_p = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")

                if st.form_submit_button("Create Account & Sign in →", use_container_width=True):
                    ok, msg, dname = register_user(new_u, new_p, conf_p)
                    if ok:
                        st.session_state.authenticated = True
                        st.session_state.current_user = new_u.strip().lower()
                        st.session_state.display_name = dname
                        st.rerun()
                    else:
                        st.warning(msg)


if not st.session_state.authenticated:
    render_login()
    st.stop()


# --- 6. DATA HELPERS ---
def load_sample_data():
    return pd.DataFrame(
        {
            "Competitor_Name": ["My_Brand", "Competitor_A", "Competitor_B", "Competitor_C", "Competitor_D"],
            "Price": [4500, 4200, 5200, 3900, 4800],
            "Customer_Rating": [4.6, 4.2, 4.8, 3.9, 4.4],
            "Market_Share": [24, 28, 22, 14, 12],
            "Monthly_Sales": [1850, 2100, 1620, 1150, 980],
            "Key_Advantage": [
                "Fast delivery & warranty",
                "Aggressive discounting",
                "Premium build quality",
                "Lowest entry price",
                "Strong retail presence",
            ],
        }
    )


def find_column(df: pd.DataFrame, keywords: list, numeric_only: bool = False):
    cols = df.select_dtypes(include="number").columns.tolist() if numeric_only else df.columns.tolist()
    for kw in keywords:
        for col in cols:
            if kw in col.lower():
                return col
    return cols[0] if cols else None


def detect_dataset_profile(df: pd.DataFrame) -> str:
    cols_lower = [c.lower() for c in df.columns]
    if any(k in c for c in cols_lower for k in ["competitor", "brand", "rival", "company"]):
        return "Competitor Benchmarking Dataset"
    if any(k in c for c in cols_lower for k in ["salesamount", "revenue", "sales", "profit"]):
        return "Commercial Sales & Revenue Dataset"
    return "Multi-Attribute Market Dataset"


def style_chart(fig):
    is_dark = st.session_state.theme_mode == "Dark"
    bg = "#1B242A" if is_dark else "#FFFFFF"
    fg = "#F8FAFC" if is_dark else "#111827"
    grid = "#2B373F" if is_dark else "#E5E7EB"
    fig.update_layout(
        plot_bgcolor=bg,
        paper_bgcolor=bg,
        font=dict(color=fg, size=12),
        title_font=dict(color=fg, size=15),
        xaxis=dict(gridcolor=grid, tickfont=dict(color=fg), title_font=dict(color=fg)),
        yaxis=dict(gridcolor=grid, tickfont=dict(color=fg), title_font=dict(color=fg)),
        legend=dict(font=dict(color=fg)),
        margin=dict(t=80, b=35, l=35, r=35),
    )
    return fig


def build_kpis(df: pd.DataFrame, file_label: str) -> list:
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    total_rows = len(df)

    kpis = [
        {
            "label": "Total Records Analyzed",
            "value": f"{total_rows:,}",
            "detail": f"Source: {file_label} | {len(df.columns)} columns ({len(num_cols)} numeric).",
        }
    ]

    p_col = find_column(df, ["price", "salesamount", "revenue", "amount", "sales", "cost"], numeric_only=True)
    if p_col:
        kpis.append(
            {
                "label": f"Average {p_col}",
                "value": f"PKR {df[p_col].mean():,.0f}",
                "detail": f"Min: PKR {df[p_col].min():,.0f} | Max: PKR {df[p_col].max():,.0f} | Total: PKR {df[p_col].sum():,.0f}",
            }
        )
    else:
        kpis.append(
            {
                "label": "Data Completeness",
                "value": f"{(1 - df.isna().mean().mean()) * 100:.1f}%",
                "detail": f"Verified across {total_rows:,} rows.",
            }
        )

    r_col = find_column(df, ["rating", "score", "review", "satisfaction"], numeric_only=True)
    if r_col and any(k in r_col.lower() for k in ["rating", "score", "review", "satisfaction"]):
        kpis.append(
            {
                "label": f"Average {r_col}",
                "value": f"{df[r_col].mean():.2f} / 5.0",
                "detail": f"Highest: {df[r_col].max():.2f} | Lowest: {df[r_col].min():.2f}",
            }
        )
    else:
        others = [c for c in num_cols if c != p_col]
        if others:
            sec = others[0]
            kpis.append(
                {
                    "label": f"Total {sec}",
                    "value": f"{df[sec].sum():,.0f}",
                    "detail": f"Average: {df[sec].mean():,.2f} | Peak: {df[sec].max():,.2f}",
                }
            )
        else:
            kpis.append(
                {
                    "label": "Categories",
                    "value": f"{df[cat_cols[0]].nunique():,}" if cat_cols else "0",
                    "detail": "Distinct groups in dataset.",
                }
            )

    n_col = find_column(df, ["competitor", "brand", "product", "category", "territory", "name"], numeric_only=False)
    s_col = find_column(df, ["share", "salesamount", "revenue", "sales", "price"], numeric_only=True)
    if n_col and s_col and "competitor_name" in [c.lower() for c in df.columns]:
        leader = df.loc[df[s_col].idxmax()]
        kpis.append(
            {
                "label": "Market Leader",
                "value": str(leader[n_col]),
                "detail": f"Leads with {leader[s_col]}% share | {leader.get('Key_Advantage', 'Top rank')}",
            }
        )
    elif n_col and not df[n_col].dropna().empty:
        vc = df[n_col].dropna().value_counts()
        kpis.append(
            {
                "label": f"Top {n_col}",
                "value": str(vc.index[0])[:20],
                "detail": f"{vc.iloc[0]:,} records ({(vc.iloc[0]/total_rows)*100:.1f}% share).",
            }
        )
    else:
        kpis.append({"label": "Columns", "value": str(len(df.columns)), "detail": "Active dataset fields."})

    return kpis


def generate_detailed_swot(df: pd.DataFrame) -> dict:
    total_rows = len(df)
    cat_col = find_column(df, ["competitor", "brand", "product", "category", "territory", "name"], numeric_only=False)
    p_col = find_column(df, ["price", "salesamount", "revenue", "amount", "sales", "cost"], numeric_only=True)
    r_col = find_column(df, ["rating", "score", "review", "satisfaction"], numeric_only=True)
    v_col = find_column(df, ["monthly_sales", "sales", "quantity", "volume", "units"], numeric_only=True)
    s_col = find_column(df, ["market_share", "share"], numeric_only=True)

    if cat_col and p_col:
        agg_dict = {p_col: "mean"}
        if r_col and r_col != p_col:
            agg_dict[r_col] = "mean"
        if v_col and v_col not in agg_dict:
            agg_dict[v_col] = "sum"
        if s_col and s_col not in agg_dict:
            agg_dict[s_col] = "sum"

        grp = df.groupby(cat_col, as_index=False).agg(agg_dict)
        avg_price = float(df[p_col].mean())
        med_price = float(df[p_col].median())

        hi_p = grp.loc[grp[p_col].idxmax()]
        lo_p = grp.loc[grp[p_col].idxmin()]
        spread = float(hi_p[p_col] - lo_p[p_col])

        lead_metric = s_col if s_col else (v_col if v_col else p_col)
        grp_lead = grp.sort_values(lead_metric, ascending=False)
        leader = grp_lead.iloc[0]
        laggard = grp_lead.iloc[-1]
        tot_lead = float(grp[lead_metric].sum())
        leader_pct = (float(leader[lead_metric]) / tot_lead * 100) if tot_lead else 0
        top2_pct = (float(grp_lead.head(2)[lead_metric].sum()) / tot_lead * 100) if tot_lead else 0

        if r_col and r_col in grp.columns:
            best_r = grp.loc[grp[r_col].idxmax()]
            worst_r = grp.loc[grp[r_col].idxmin()]
            avg_r = float(grp[r_col].mean())
            r_strength = f"<b>Highest Customer Satisfaction ({best_r[cat_col]}):</b> Achieves a top rating of <b>{best_r[r_col]:.2f}/5.0</b> (above the sector average of {avg_r:.2f}/5.0), proving strong brand trust and repeat customer loyalty."
            r_weakness = f"<b>Quality Perception Gap ({worst_r[cat_col]}):</b> Holds the lowest satisfaction score at <b>{worst_r[r_col]:.2f}/5.0</b>, signaling product or service experience issues that limit customer retention."
        else:
            r_strength = f"<b>Consistent Data Coverage:</b> All <b>{len(grp)}</b> market segments have complete pricing records for accurate side-by-side comparison."
            r_weakness = "<b>Missing Customer Rating Metric:</b> Adding customer review scores will strengthen brand-equity diagnostics."

        sweet_spot = round((avg_price + float(lo_p[p_col])) / 2, 0)

        return {
            "overview": (
                f"This executive SWOT audit evaluates <b>{total_rows:,} market records</b> across <b>{len(grp)} players/segments</b>. "
                f"The market average price is <b>PKR {avg_price:,.0f}</b> (Median: <b>PKR {med_price:,.0f}</b>), with <b>{leader[cat_col]}</b> holding the largest market position."
            ),
            "strengths": [
                f"<b>Market Share & Volume Dominance ({leader[cat_col]}):</b> Leads the industry with <b>{leader[lead_metric]:,.0f}</b> in {lead_metric} (<b>{leader_pct:.1f}%</b> of total market), giving strong economies of scale and distribution power.",
                r_strength,
                f"<b>Healthy Mid-Market Price Anchor (PKR {avg_price:,.0f}):</b> The market sustains a solid average price point of <b>PKR {avg_price:,.0f}</b>, showing customers are willing to pay for reliable value rather than only ultra-cheap options.",
            ],
            "weaknesses": [
                f"<b>Heavy Top-2 Concentration ({top2_pct:.1f}%):</b> Just two players (<b>{grp_lead.iloc[0][cat_col]}</b> and <b>{grp_lead.iloc[1][cat_col] if len(grp_lead)>1 else leader[cat_col]}</b>) control <b>{top2_pct:.1f}%</b> of total {lead_metric}, leaving smaller segments under-monetized.",
                r_weakness,
                f"<b>Wide Price Gap (PKR {spread:,.0f} Spread):</b> A large gap separates premium-priced <b>{hi_p[cat_col]}</b> (PKR {hi_p[p_col]:,.0f}) from budget-priced <b>{lo_p[cat_col]}</b> (PKR {lo_p[p_col]:,.0f}), creating positioning confusion for mid-tier buyers.",
            ],
            "opportunities": [
                f"<b>Capture the 'Value Sweet Spot' (PKR {sweet_spot:,.0f} – PKR {avg_price:,.0f}):</b> Pricing slightly below the market average (PKR {avg_price:,.0f}) while maintaining high quality can attract price-sensitive buyers switching away from <b>{hi_p[cat_col]}</b>.",
                f"<b>Replicate {leader[cat_col]}'s Winning Playbook:</b> Expanding proven promotion and delivery advantages into underperforming segments (like <b>{laggard[cat_col]}</b>) can unlock <b>15%–25%</b> incremental sales growth.",
                f"<b>Premium Bundle Upselling Above PKR {med_price:,.0f}:</b> Introduce extended warranty, priority delivery, or VIP loyalty perks for customers already comfortable paying above the median price (PKR {med_price:,.0f}).",
            ],
            "threats": [
                f"<b>Aggressive Discounting Threat ({lo_p[cat_col]}):</b> <b>{lo_p[cat_col]}</b> undercuts the market at <b>PKR {lo_p[p_col]:,.0f}</b> (<b>{((avg_price - lo_p[p_col])/avg_price*100) if avg_price else 0:.1f}%</b> below average), risking a margin-eroding price war.",
                f"<b>Over-Reliance on Top Segment ({leader_pct:.1f}%):</b> High dependence on <b>{leader[cat_col]}</b> exposes overall revenue if rivals launch aggressive seasonal campaigns.",
                f"<b>Customer Churn at High Price Tiers (> PKR {hi_p[p_col]:,.0f}):</b> Any price hike above <b>PKR {hi_p[p_col]:,.0f}</b> without visible quality upgrades will push buyers toward mid-priced alternatives.",
            ],
            "recommendations": [
                {
                    "horizon": "Immediate (Days 1–30) • Pricing & Margin Optimization",
                    "action": f"Align core product pricing near the value corridor (<b>PKR {sweet_spot:,.0f} – PKR {avg_price:,.0f}</b>) instead of competing in a destructive price war with <b>{lo_p[cat_col]}</b> (PKR {lo_p[p_col]:,.0f}). Test the exact profit impact in the <b>What-If & 12-Month Future Predictor</b> tab.",
                },
                {
                    "horizon": "Short-Term (Days 31–60) • Quality & Customer Retention",
                    "action": f"Benchmark service standards against satisfaction leader <b>{best_r[cat_col] if (r_col and r_col in grp.columns) else leader[cat_col]}</b>. Add value-added bundles (warranty + fast shipping) to justify pricing above PKR {med_price:,.0f} and protect profit margins.",
                },
                {
                    "horizon": "Medium-Term (Days 61–90) • Market Share Expansion",
                    "action": f"Target <b>{laggard[cat_col]}</b>'s under-served customer base with targeted digital promotions (5%–10% promo budget) to capture an extra <b>3%–5% market share</b> over the next 12 months.",
                },
            ],
        }

    return {
        "overview": f"Audit of <b>{total_rows:,} records</b>.",
        "strengths": ["Structured dataset loaded."],
        "weaknesses": ["Numeric columns missing."],
        "opportunities": ["Upload numeric sales/price columns."],
        "threats": ["Limited quantitative tracking."],
        "recommendations": [{"horizon": "Step 1", "action": "Upload a CSV or Excel file with numeric columns."}],
    }


def estimate_empirical_elasticity(df: pd.DataFrame, p_col: str, v_col: str) -> float:
    if p_col and v_col and p_col != v_col and len(df) >= 3:
        clean = df[[p_col, v_col]].dropna()
        clean = clean[(clean[p_col] > 0) & (clean[v_col] > 0)]
        if len(clean) >= 3 and clean[p_col].nunique() >= 2:
            slope, _ = np.polyfit(np.log(clean[p_col]), np.log(clean[v_col]), 1)
            if -3.5 <= slope <= -0.2:
                return round(float(slope), 2)
    return -1.25


# --- 7. ATTRACTIVE HOVER-HIGHLIGHT LEFT SIDEBAR ---
with st.sidebar:
    parts = st.session_state.display_name.split()
    initials = (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper() if parts else "AI"

    st.markdown(
        f"""
        <div class="sb-profile-card">
            <div class="sb-avatar-row">
                <div class="sb-avatar">{initials}</div>
                <div>
                    <div class="sb-user-name">{st.session_state.display_name}</div>
                    <div class="sb-user-id">{st.session_state.current_user}</div>
                </div>
            </div>
            <div class="sb-status-pill">● Active Intelligence Session</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("⎋ Sign Out of Workspace", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.current_user = ""
        st.session_state.display_name = ""
        st.rerun()

    st.divider()

    st.markdown(
        """
        <div class="sb-data-header">
            <div class="sb-data-title">📂 Market Data Hub</div>
            <div class="sb-data-sub">Import CSV or Excel spreadsheets for instant AI benchmarking</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Drop CSV or Excel Files Here",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        dfs, names = [], []
        for f in uploaded_files:
            try:
                t_df = pd.read_csv(f) if f.name.endswith(".csv") else pd.read_excel(f)
                t_df["Source_File"] = f.name
                dfs.append(t_df)
                names.append(f.name)
            except Exception as e:
                st.error(f"Error reading {f.name}: {e}")
        if dfs:
            df = pd.concat(dfs, ignore_index=True)
            file_label = f"{len(names)} File(s): {', '.join(names)}"
            status_text = f"✅ Loaded {len(names)} File(s) • {len(df):,} Rows"
        else:
            df = load_sample_data()
            file_label = "Default Benchmark"
            status_text = "📊 Active: Default Benchmark Data"
    else:
        df = load_sample_data()
        file_label = "Default Benchmark"
        status_text = "📊 Active: Default Benchmark Data"

    st.markdown(f'<div class="sb-file-status">{status_text}</div>', unsafe_allow_html=True)

    st.download_button(
        label="⬇ Download Sample CSV Template",
        data=load_sample_data().to_csv(index=False).encode("utf-8"),
        file_name="competitor_benchmark_template.csv",
        mime="text/csv",
        use_container_width=True,
    )


# --- 8. TOP-RIGHT 3D GLASSMORPHISM SLIDING TOGGLE ---
_, top_right = st.columns([4.8, 1.2])
with top_right:
    st.markdown(
        f"""
        <div class="glass-wrap">
            <div class="glass-pill">
                <span class="glass-lbl-left">Dark</span>
                <div class="glass-knob">{knob_icon}</div>
                <span class="glass-lbl-right">Light</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    btn_txt = "Switch to Dark" if st.session_state.theme_mode == "Light" else "Switch to Light"
    if st.button(btn_txt, key="theme_toggle_btn", use_container_width=True):
        st.session_state.theme_mode = "Dark" if st.session_state.theme_mode == "Light" else "Light"
        st.rerun()


# --- 9. EXECUTIVE HERO BANNER ---
profile_name = detect_dataset_profile(df)
st.markdown(
    f"""
    <div class="hero-box">
        <div class="hero-tag">STRATEX AI • {profile_name}</div>
        <h1 class="hero-heading">AI-Powered Competitor Intelligence &amp; Market Analysis</h1>
        <p class="hero-sub">Self-Explanatory Visual Charts, Detailed SWOT &amp; Strategy Roadmap, and 12-Month AI Future Profit Forecaster</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- 10. HOVER KPI CARDS ---
kpis = build_kpis(df, file_label)
k_cols = st.columns(4)
for idx, kpi in enumerate(kpis):
    with k_cols[idx]:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{kpi['label']}</div>
                <div class="kpi-value">{kpi['value']}</div>
                <div class="kpi-hint">Hover cursor for full details</div>
                <div class="kpi-detail">{kpi['detail']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.divider()

# --- 11. MAIN TABS ---
tab1, tab2, tab3 = st.tabs(
    [
        "📊 Self-Explanatory Visual Analytics",
        "🧠 Detailed SWOT & Recommendations",
        "🔮 What-If & 12-Month AI Future Predictor",
    ]
)

with tab1:
    cat_options = df.select_dtypes(exclude="number").columns.tolist()
    default_cat = find_column(df, ["competitor", "brand", "product", "category", "territory", "name"], numeric_only=False)
    num_cols = df.select_dtypes(include="number").columns.tolist()

    price_col = find_column(df, ["price", "cost", "unitprice", "amount", "salesamount"], numeric_only=True)
    rating_col = find_column(df, ["rating", "score", "review", "satisfaction"], numeric_only=True)
    share_col = find_column(df, ["market_share", "share", "revenue", "salesamount"], numeric_only=True)
    volume_col = find_column(df, ["monthly_sales", "sales", "quantity", "volume", "units"], numeric_only=True)

    rem1 = [c for c in num_cols if c != price_col]
    if rating_col == price_col and rem1:
        rating_col = rem1[0]
    rem2 = [c for c in num_cols if c not in [price_col, rating_col]]
    if share_col in [price_col, rating_col] and rem2:
        share_col = rem2[0]
    rem3 = [c for c in num_cols if c not in [price_col, rating_col, share_col]]
    if volume_col in [price_col, rating_col, share_col] and rem3:
        volume_col = rem3[0]

    c_h, c_s = st.columns([2.2, 1])
    with c_h:
        st.subheader(f"Crystal-Clear Visual Intelligence ({profile_name})")
        st.caption("Every chart below includes exact values and a plain-English explanation so anyone can understand the market instantly.")
    with c_s:
        selected_cat = (
            st.selectbox(
                "Compare Competitor / Segment By:",
                options=cat_options,
                index=cat_options.index(default_cat) if default_cat in cat_options else 0,
            )
            if cat_options
            else None
        )

    palette = ["#059669", "#D97706", "#E11D48", "#0D9488", "#8B5CF6", "#EA580C", "#10B981"]

    if selected_cat and num_cols:
        agg_spec = {}
        for col in set([c for c in [price_col, rating_col, share_col, volume_col] if c]):
            agg_spec[col] = "mean" if col in [price_col, rating_col] else "sum"

        summary_df = df.groupby(selected_cat, as_index=False).agg(agg_spec).head(12)

        g1, g2 = st.columns(2)
        with g1:
            if price_col:
                p_df = summary_df.sort_values(price_col, ascending=False).copy()
                avg_p = p_df[price_col].mean()
                max_p = p_df[price_col].max()
                fig1 = px.bar(
                    p_df,
                    x=selected_cat,
                    y=price_col,
                    color=selected_cat,
                    text=price_col,
                    title=f"1. Price Comparison Across Competitors ({price_col})",
                    color_discrete_sequence=palette,
                )
                fig1.update_traces(texttemplate="PKR %{text:,.0f}", textposition="outside", cliponaxis=False)
                fig1.add_hline(
                    y=avg_p,
                    line_dash="dash",
                    line_color="#E11D48",
                    annotation_text=f"Market Average: PKR {avg_p:,.0f}",
                    annotation_position="top right",
                )
                fig1.update_yaxes(range=[0, max_p * 1.2], title="Price (PKR)")
                fig1.update_xaxes(title="Competitor / Brand")
                fig1.update_layout(showlegend=False)
                st.plotly_chart(style_chart(fig1), use_container_width=True)
                st.markdown(
                    f"""
                    <div class="chart-explain-box">
                        <div class="chart-explain-title">📖 How to Read This Chart</div>
                        Compares each competitor's price against the dashed red <b>Market Average line (PKR {avg_p:,.0f})</b>.<br>
                        <b>Key Finding:</b> <b>{p_df.iloc[0][selected_cat]}</b> is the most expensive (<b>PKR {p_df.iloc[0][price_col]:,.0f}</b>), while <b>{p_df.iloc[-1][selected_cat]}</b> is the cheapest (<b>PKR {p_df.iloc[-1][price_col]:,.0f}</b>).
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with g2:
            if rating_col:
                r_df = summary_df.sort_values(rating_col, ascending=True).copy()
                max_r = r_df[rating_col].max()
                fig2 = px.bar(
                    r_df,
                    x=rating_col,
                    y=selected_cat,
                    orientation="h",
                    color=selected_cat,
                    text=rating_col,
                    title=f"2. Customer Satisfaction Score ({rating_col} out of 5)",
                    color_discrete_sequence=palette,
                )
                fig2.update_traces(texttemplate="★ %{text:,.2f}", textposition="outside", cliponaxis=False)
                fig2.update_xaxes(range=[0, max_r * 1.2], title="Customer Rating (Higher = Better)")
                fig2.update_yaxes(title="")
                fig2.update_layout(showlegend=False)
                st.plotly_chart(style_chart(fig2), use_container_width=True)
                top_r = r_df.iloc[-1]
                low_r = r_df.iloc[0]
                st.markdown(
                    f"""
                    <div class="chart-explain-box">
                        <div class="chart-explain-title">📖 How to Read This Chart</div>
                        Longer bars mean happier customers and stronger product quality.<br>
                        <b>Key Finding:</b> <b>{top_r[selected_cat]}</b> ranks #1 in customer trust (<b>{top_r[rating_col]:,.2f}/5.0</b>), whereas <b>{low_r[selected_cat]}</b> has the lowest rating (<b>{low_r[rating_col]:,.2f}/5.0</b>).
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        g3, g4 = st.columns(2)
        with g3:
            if share_col:
                s_df = summary_df.sort_values(share_col, ascending=False).copy()
                tot_s = s_df[share_col].sum()
                fig3 = px.pie(
                    s_df,
                    names=selected_cat,
                    values=share_col,
                    hole=0.55,
                    title="3. Total Market Share Distribution (%)",
                    color_discrete_sequence=palette,
                )
                fig3.update_traces(
                    textposition="inside",
                    textinfo="percent+label",
                    pull=[0.06 if i == 0 else 0 for i in range(len(s_df))],
                    hovertemplate="<b>%{label}</b><br>Value: %{value:,.0f}<br>Share: %{percent}<extra></extra>",
                )
                fig3.add_annotation(text="<b>Market</b><br>100%", x=0.5, y=0.5, font_size=14, showarrow=False)
                st.plotly_chart(style_chart(fig3), use_container_width=True)
                pct_s = (s_df.iloc[0][share_col] / tot_s * 100) if tot_s else 0
                st.markdown(
                    f"""
                    <div class="chart-explain-box">
                        <div class="chart-explain-title">📖 How to Read This Chart</div>
                        Shows what percentage of total market demand each competitor controls.<br>
                        <b>Key Finding:</b> <b>{s_df.iloc[0][selected_cat]}</b> is the market leader with <b>{pct_s:.1f}%</b> share, followed by <b>{s_df.iloc[1][selected_cat] if len(s_df)>1 else s_df.iloc[0][selected_cat]}</b>.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with g4:
            target_vol = volume_col if volume_col else (price_col or num_cols[0])
            v_df = summary_df.sort_values(target_vol, ascending=False).copy()
            max_v = v_df[target_vol].max()
            fig4 = px.bar(
                v_df,
                x=selected_cat,
                y=target_vol,
                color=selected_cat,
                text=target_vol,
                title=f"4. Total Unit Sales / Demand Volume ({target_vol})",
                color_discrete_sequence=palette,
            )
            fig4.update_traces(texttemplate="%{text:,.0f} units", textposition="outside", cliponaxis=False)
            fig4.update_yaxes(range=[0, max_v * 1.2], title="Units Sold")
            fig4.update_xaxes(title="Competitor / Brand")
            fig4.update_layout(showlegend=False)
            st.plotly_chart(style_chart(fig4), use_container_width=True)
            st.markdown(
                f"""
                <div class="chart-explain-box">
                    <div class="chart-explain-title">📖 How to Read This Chart</div>
                    Displays actual unit sales volume achieved by each brand.<br>
                    <b>Key Finding:</b> <b>{v_df.iloc[0][selected_cat]}</b> sells the highest volume (<b>{v_df.iloc[0][target_vol]:,.0f} units</b>), outperforming <b>{v_df.iloc[-1][selected_cat]}</b> by <b>{(v_df.iloc[0][target_vol] - v_df.iloc[-1][target_vol]):,.0f} units</b>.
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.subheader("⚔️ Head-to-Head Competitor Comparison")
        entities = summary_df[selected_cat].astype(str).tolist()
        if len(entities) >= 2:
            h1, h2 = st.columns(2)
            with h1:
                comp_a = st.selectbox("Select Competitor A:", options=entities, index=0)
            with h2:
                comp_b = st.selectbox("Select Competitor B:", options=entities, index=1)

            row_a = summary_df[summary_df[selected_cat].astype(str) == comp_a].iloc[0]
            row_b = summary_df[summary_df[selected_cat].astype(str) == comp_b].iloc[0]
            duel_rows = []
            for m_col in [c for c in summary_df.columns if c != selected_cat]:
                va, vb = float(row_a[m_col]), float(row_b[m_col])
                if any(k in m_col.lower() for k in ["price", "cost"]):
                    win = comp_a if va < vb else (comp_b if vb < va else "Tie")
                else:
                    win = comp_a if va > vb else (comp_b if vb > va else "Tie")
                duel_rows.append(
                    {"Metric": m_col, comp_a: round(va, 2), comp_b: round(vb, 2), "Difference": round(va - vb, 2), "Advantage": win}
                )
            st.dataframe(pd.DataFrame(duel_rows), use_container_width=True, hide_index=True)

        st.subheader("🏆 Unified Competitor Scorecard")
        sc = summary_df.copy()
        if share_col and sc[share_col].sum() > 0:
            sc["Market_Share_%"] = (sc[share_col] / sc[share_col].sum() * 100).round(2)
            sc = sc.sort_values("Market_Share_%", ascending=False)
        sc.insert(0, "Rank", range(1, len(sc) + 1))
        st.dataframe(sc, use_container_width=True, hide_index=True)

# --- TAB 2: COMPREHENSIVE, CLEARLY DEFINED SWOT + RECOMMENDATIONS ---
with tab2:
    st.subheader("🧠 Complete Data-Driven SWOT Analysis & Strategic Recommendations")
    swot = generate_detailed_swot(df)

    st.markdown(
        f"""
        <div class="chart-explain-box">
            <div class="chart-explain-title">📋 Executive Market Audit Summary</div>
            {swot['overview']}
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f"""
            <div class="swot-card swot-card-s">
                <div class="swot-title">📈 1. Strengths (Internal Advantages)</div>
                <div class="swot-sub">What is working well right now based on your dataset numbers:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['strengths']])}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="swot-card swot-card-o">
                <div class="swot-title">💡 3. Opportunities (Growth Areas)</div>
                <div class="swot-sub">Untapped price gaps and expansion areas you can capture next:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['opportunities']])}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div class="swot-card swot-card-w">
                <div class="swot-title">⚠️ 2. Weaknesses (Internal Gaps)</div>
                <div class="swot-sub">Vulnerabilities and imbalances visible in the current market data:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['weaknesses']])}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="swot-card swot-card-t">
                <div class="swot-title">🛡️ 4. Threats (External Risks)</div>
                <div class="swot-sub">Competitor actions and market pressures that could hurt profits:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['threats']])}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    st.subheader("🎯 Actionable Strategic Recommendations (Step-by-Step Plan)")
    for rec in swot["recommendations"]:
        st.markdown(
            f"""
            <div class="chart-explain-box">
                <div class="chart-explain-title">{rec['horizon']}</div>
                {rec['action']}
            </div>
            """,
            unsafe_allow_html=True,
        )

# --- TAB 3: CRYSTAL-CLEAR 4-CARD WHAT-IF & 12-MONTH AI FUTURE PREDICTOR ---
with tab3:
    st.subheader("🔮 What-If Decision Simulator & 12-Month AI Future Prediction")
    st.caption("Adjust the 4 controls below. Each of the 4 result cards explains in plain language what the number means for your business.")

    cat_sim = find_column(df, ["competitor", "brand", "product", "category", "name"], numeric_only=False)
    p_sim = find_column(df, ["price", "cost", "unitprice", "amount", "salesamount"], numeric_only=True)
    v_sim = find_column(df, ["monthly_sales", "sales", "quantity", "volume", "units"], numeric_only=True)

    empirical_e = estimate_empirical_elasticity(df, p_sim, v_sim)
    base_p = float(df[p_sim].mean()) if p_sim else 4500.0
    base_v = float(df[v_sim].mean()) if (v_sim and v_sim != p_sim) else 1850.0

    # 4 SIMPLE BUSINESS CONTROLS
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns(4)
    with ctrl1:
        if cat_sim and not df[cat_sim].dropna().empty:
            b_list = df[cat_sim].dropna().astype(str).unique().tolist()
            target_b = st.selectbox("1. Select Brand to Analyze:", options=b_list, index=0)
            b_df = df[df[cat_sim].astype(str) == target_b]
            if p_sim:
                base_p = float(b_df[p_sim].mean())
            if v_sim and v_sim != p_sim:
                base_v = float(b_df[v_sim].mean())
        else:
            target_b = "My_Brand"

    with ctrl2:
        p_chg = st.slider("2. Your Price Change (%)", -30, 30, 0, 1)

    with ctrl3:
        promo_boost = st.slider("3. Marketing & Promo Boost (%)", 0, 25, 5, 1)

    with ctrl4:
        rival_chg = st.slider("4. Competitor Price Move (%)", -20, 15, 0, 1)

    # Econometric & Future Compounding Engine
    unit_cost = base_p * 0.50
    fixed_overhead = 450000.0

    new_p = base_p * (1.0 + p_chg / 100.0)
    rival_factor = 1.0 + (rival_chg / 100.0)
    eff_price_ratio = (new_p / base_p) / (rival_factor ** 0.5) if base_p > 0 else 1.0
    mkt_lift = (1.0 + 0.085 * np.sqrt(float(promo_boost))) / (1.0 + 0.085 * np.sqrt(5.0))
    new_v = base_v * (eff_price_ratio ** empirical_e) * mkt_lift

    old_rev = base_p * base_v
    new_rev = new_p * new_v

    old_cost = (unit_cost * base_v) + (old_rev * 0.05) + fixed_overhead
    new_cost = (unit_cost * new_v) + (new_rev * (promo_boost / 100.0)) + fixed_overhead

    old_profit = old_rev - old_cost
    new_profit = new_rev - new_cost

    rev_d = ((new_rev - old_rev) / old_rev * 100) if old_rev else 0.0
    prof_d = ((new_profit - old_profit) / abs(old_profit) * 100) if old_profit else 0.0
    vol_d = ((new_v - base_v) / base_v * 100) if base_v else 0.0

    # Advanced 12-Month (1-Year) Future Forecast (Expected, Bullish & Status-Quo)
    months_12 = ["Now", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12"]
    monthly_growth = 0.016 + (promo_boost - 5) * 0.0022 - max(0, p_chg) * 0.0005
    monthly_growth = max(-0.015, min(0.055, monthly_growth))

    expected_profit_12m = [new_profit * ((1 + monthly_growth * 1.1) ** i) for i in range(13)]
    bullish_profit_12m = [new_profit * ((1 + (monthly_growth + 0.012) * 1.15) ** i) for i in range(13)]
    baseline_profit_12m = [old_profit * ((1 + 0.005) ** i) for i in range(13)]
    expected_rev_12m = [new_rev * ((1 + monthly_growth) ** i) for i in range(13)]
    expected_vol_12m = [new_v * ((1 + monthly_growth) ** i) for i in range(13)]

    total_12m_profit = sum(expected_profit_12m[1:])
    month12_profit = expected_profit_12m[-1]

    # --- 4 CRYSTAL-CLEAR, SELF-EXPLANATORY RESULT CARDS ---
    c1, c2, c3, c4 = st.columns(4)
    cards_4 = [
        {
            "badge": "1 • Pricing Decision",
            "title": "New Selling Price (Per Unit)",
            "value": f"PKR {new_p:,.0f}",
            "change": f"{p_chg:+}% vs old price (PKR {base_p:,.0f})",
            "meaning": f"<b>What this means:</b> Each customer will pay <b>PKR {new_p:,.0f}</b> per item under your selected {p_chg:+}% price adjustment.",
        },
        {
            "badge": "2 • Customer Demand",
            "title": "Expected Monthly Sales",
            "value": f"{new_v:,.0f} Units / mo",
            "change": f"{vol_d:+.1f}% vs old sales ({base_v:,.0f} units)",
            "meaning": f"<b>What this means:</b> Based on your price and {promo_boost}% marketing boost, <b>{new_v:,.0f} customers</b> will buy every month.",
        },
        {
            "badge": "3 • Immediate Bottom Line",
            "title": "Current Monthly Net Profit",
            "value": f"PKR {new_profit:,.0f}",
            "change": f"{prof_d:+.1f}% vs old profit (PKR {old_profit:,.0f})",
            "meaning": "<b>What this means:</b> Your true monthly take-home profit after deducting product costs, marketing spend, and fixed overhead.",
        },
        {
            "badge": "4 • 1-Year AI Prediction",
            "title": "Month-12 Future Profit",
            "value": f"PKR {month12_profit:,.0f} / mo",
            "change": f"12-Mo Total Profit: PKR {total_12m_profit:,.0f}",
            "meaning": f"<b>What this means:</b> At <b>{monthly_growth*100:+.1f}%/mo</b> growth momentum, your monthly profit reaches <b>PKR {month12_profit:,.0f}</b> by Month 12.",
        },
    ]

    for idx, item in enumerate(cards_4):
        with [c1, c2, c3, c4][idx]:
            st.markdown(
                f"""
                <div class="sim-explain-card">
                    <div>
                        <div class="sim-step-badge">{item['badge']}</div>
                        <div class="sim-card-title">{item['title']}</div>
                        <div class="sim-card-val">{item['value']}</div>
                        <div class="sim-card-change">{item['change']}</div>
                    </div>
                    <div class="sim-card-meaning">{item['meaning']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # --- 2 CLEAN, ZERO-OVERLAP GRAPHS WITH FULL EXPLANATIONS ---
    g_left, g_right = st.columns(2)

    with g_left:
        comp_df = pd.DataFrame(
            {
                "Metric": ["Monthly Revenue", "Monthly Revenue", "Total Expenses", "Total Expenses", "Net Profit", "Net Profit"],
                "Scenario": ["Before (Current)", "After (Your Plan)", "Before (Current)", "After (Your Plan)", "Before (Current)", "After (Your Plan)"],
                "PKR": [old_rev, new_rev, old_cost, new_cost, old_profit, new_profit],
            }
        )
        max_b = max(comp_df["PKR"].max(), 1.0)
        fig_ba = px.bar(
            comp_df,
            x="Metric",
            y="PKR",
            color="Scenario",
            barmode="group",
            text="PKR",
            title=f"1. Before vs. After Financial Impact ({target_b})",
            color_discrete_map={"Before (Current)": "#9CA3AF", "After (Your Plan)": "#059669"},
        )
        fig_ba.update_traces(texttemplate="PKR %{text:,.0f}", textposition="outside", cliponaxis=False)
        fig_ba.update_yaxes(range=[min(0, comp_df["PKR"].min() * 1.15), max_b * 1.25], title="Amount in PKR")
        fig_ba.update_xaxes(title="")
        fig_ba.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
        st.plotly_chart(style_chart(fig_ba), use_container_width=True)
        st.markdown(
            f"""
            <div class="chart-explain-box">
                <div class="chart-explain-title">📖 What Graph 1 Explains</div>
                Compares <b>Before (Grey)</b> vs. <b>After Your Plan (Emerald Green)</b>.<br>
                <b>Summary:</b> Monthly revenue moves from <b>PKR {old_rev:,.0f}</b> to <b>PKR {new_rev:,.0f}</b>, while monthly net profit changes from <b>PKR {old_profit:,.0f}</b> to <b>PKR {new_profit:,.0f}</b> (<b>{prof_d:+.1f}%</b>).
            </div>
            """,
            unsafe_allow_html=True,
        )

    with g_right:
        fig_fut = go.Figure()
        fig_fut.add_trace(
            go.Scatter(
                x=months_12,
                y=bullish_profit_12m,
                mode="lines",
                name="Best-Case Growth",
                line=dict(color="#D97706", width=2.5, dash="dash"),
            )
        )
        fig_fut.add_trace(
            go.Scatter(
                x=months_12,
                y=expected_profit_12m,
                mode="lines+markers",
                name="Your Plan (Expected)",
                fill="tozeroy",
                fillcolor="rgba(16, 185, 129, 0.16)",
                line=dict(color="#059669", width=3.8),
                marker=dict(size=8, color="#059669"),
            )
        )
        fig_fut.add_trace(
            go.Scatter(
                x=months_12,
                y=baseline_profit_12m,
                mode="lines",
                name="No-Change Baseline",
                line=dict(color="#9CA3AF", width=2.2, dash="dot"),
            )
        )
        max_f = max(max(bullish_profit_12m), max(baseline_profit_12m), 1.0)
        fig_fut.update_yaxes(range=[min(0, min(expected_profit_12m) * 1.15), max_f * 1.25], title="Monthly Net Profit (PKR)")
        fig_fut.update_xaxes(title="12-Month Future Timeline (Month 1 to Month 12)")
        fig_fut.update_layout(
            title=f"2. 12-Month Future Profit Trajectory ({target_b})",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        )
        st.plotly_chart(style_chart(fig_fut), use_container_width=True)
        st.markdown(
            f"""
            <div class="chart-explain-box">
                <div class="chart-explain-title">🔮 What Graph 2 Explains (1-Year Future Outlook)</div>
                Projects your monthly net profit over the next <b>12 months</b> across 3 scenarios:<br>
                • <b>Green Line (Your Plan):</b> Grows from <b>PKR {new_profit:,.0f}/mo</b> today to <b>PKR {month12_profit:,.0f}/mo</b> in Month 12 (Total 1-Year Profit: <b>PKR {total_12m_profit:,.0f}</b>).<br>
                • <b>Gold Dashed Line (Best-Case):</b> Reaches <b>PKR {bullish_profit_12m[-1]:,.0f}/mo</b> if market demand accelerates.<br>
                • <b>Grey Dotted Line (No Change):</b> Stays flat around <b>PKR {baseline_profit_12m[-1]:,.0f}/mo</b> if no action is taken.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # CLEAR 12-MONTH MILESTONE TABLE
    milestone_idx = [0, 1, 3, 6, 9, 12]
    fut_table = pd.DataFrame(
        {
            "Future Milestone": [
                "Current Month (Start)",
                "Month 1 (Immediate Impact)",
                "Month 3 (Quarter 1)",
                "Month 6 (Half-Year)",
                "Month 9 (Quarter 3)",
                "Month 12 (1-Year Target)",
            ],
            "Selling Price": [f"PKR {new_p:,.0f}"] * 6,
            "Predicted Monthly Sales": [f"{expected_vol_12m[i]:,.0f} units" for i in milestone_idx],
            "Predicted Monthly Revenue": [f"PKR {expected_rev_12m[i]:,.0f}" for i in milestone_idx],
            "Predicted Monthly Profit": [f"PKR {expected_profit_12m[i]:,.0f}" for i in milestone_idx],
        }
    )
    st.markdown("#### 📅 12-Month Future Growth Milestones (Easy Summary)")
    st.dataframe(fut_table, use_container_width=True, hide_index=True)
