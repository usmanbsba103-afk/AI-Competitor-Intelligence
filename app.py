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


# --- 4. ULTRA-AESTHETIC ROYAL PLUM, ROSE-GOLD & LUMINOUS TEAL PALETTE ---
def apply_safe_theme():
    is_dark = st.session_state.authenticated and (st.session_state.theme_mode == "Dark")

    if is_dark:
        bg_main = "#110F1A"
        bg_card = "#1A1728"
        bg_sidebar = "#151221"
        input_bg = "#231F36"
        text_bright = "#F8F7FC"
        text_sub = "#CFCBE0"
        border_col = "#342E4F"
        soft_tint = "#241E3D"
        accent = "#8B5CF6"
        accent_2 = "#F43F5E"
        accent_3 = "#14B8A6"
        hero_bg = "linear-gradient(135deg, #241744 0%, #1B182E 52%, #3B1733 100%)"
        glass_bg = "linear-gradient(145deg, #26213D, #171426)"
        glass_border = "rgba(139, 92, 246, 0.55)"
        knob_pos = "translateX(84px)"
        knob_bg = "#8B5CF6"
        left_op = "1"
        right_op = "0"
        sb_card_bg = "linear-gradient(145deg, #1E1A2E, #161324)"
        sb_hover_bg = "linear-gradient(145deg, #2B214A, #211B36)"
    else:
        bg_main = "#F6F4FA"
        bg_card = "#FFFFFF"
        bg_sidebar = "#EFEBF7"
        input_bg = "#FFFFFF"
        text_bright = "#181429"
        text_sub = "#433D5C"
        border_col = "#DDD6FE"
        soft_tint = "#F3E8FF"
        accent = "#6D28D9"
        accent_2 = "#DB2777"
        accent_3 = "#0D9488"
        hero_bg = "linear-gradient(135deg, #F3E8FF 0%, #FCE7F3 52%, #CCFBF1 100%)"
        glass_bg = "linear-gradient(145deg, #E9E2F5, #D8CEEB)"
        glass_border = "#FFFFFF"
        knob_pos = "translateX(0px)"
        knob_bg = "#FFFFFF"
        left_op = "0"
        right_op = "1"
        sb_card_bg = "linear-gradient(145deg, #FFFFFF, #F5F1FC)"
        sb_hover_bg = "linear-gradient(145deg, #F3E8FF, #FCE7F3)"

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
            box-shadow: 0 6px 18px rgba(109, 40, 217, 0.08);
            transition: all 0.3s ease;
            cursor: pointer;
        }}
        .sb-profile-card:hover {{
            transform: translateY(-3px);
            background: {sb_hover_bg};
            border-color: {accent_2};
            box-shadow: 0 12px 26px rgba(219, 39, 119, 0.22);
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
            background: linear-gradient(135deg, #6D28D9 0%, #DB2777 100%);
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
            background: rgba(13, 148, 136, 0.14);
            border: 1px solid rgba(13, 148, 136, 0.45);
            color: {accent_3} !important;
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
            box-shadow: 0 10px 22px rgba(219, 39, 119, 0.22);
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
            background: linear-gradient(135deg, #6D28D9 0%, #DB2777 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stFileUploader"]:hover {{
            transform: translateY(-2px);
            border-style: solid !important;
            border-color: {accent_2} !important;
            box-shadow: 0 10px 24px rgba(109, 40, 217, 0.22);
        }}
        .sb-file-status {{
            background: {sb_card_bg};
            border: 1.5px solid {border_col};
            border-left: 4px solid {accent_3};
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
            border-color: {accent_3};
            background: {sb_hover_bg};
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            background: linear-gradient(135deg, #312E4A 0%, #1E1B2E 100%) !important;
            border: 1px solid {border_col} !important;
            transition: all 0.28s ease !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background: linear-gradient(135deg, #E11D48 0%, #BE185D 100%) !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 20px rgba(225, 29, 72, 0.35) !important;
        }}

        /* Top Login Title Banner */
        .brand-top-banner {{
            background: linear-gradient(135deg, #3B0764 0%, #6D28D9 52%, #BE185D 100%);
            padding: 1.9rem 2.2rem;
            border-radius: 20px;
            border: 2px solid rgba(244, 114, 182, 0.45);
            box-shadow: 0 14px 34px rgba(109, 40, 217, 0.28);
            text-align: center;
            margin-top: 0.4rem;
            margin-bottom: 1.5rem;
            transition: all 0.35s ease;
            cursor: pointer;
        }}
        .brand-top-banner:hover {{
            transform: translateY(-4px) scale(1.01);
            background: linear-gradient(135deg, #4C1D95 0%, #7C3AED 50%, #DB2777 100%);
            border-color: #FBCFE8;
            box-shadow: 0 20px 44px rgba(219, 39, 119, 0.35);
        }}
        .brand-logo-badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #FCE7F3 !important;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            padding: 5px 16px;
            border-radius: 999px;
            margin-bottom: 0.75rem;
        }}
        .brand-main-title {{
            background: linear-gradient(90deg, #FFFFFF 0%, #FBCFE8 50%, #99F6E4 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2.25rem;
            font-weight: 900;
            margin: 0;
            line-height: 1.22;
        }}
        .brand-tagline {{
            color: #F3E8FF !important;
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
            background: linear-gradient(90deg, #6D28D9, #DB2777, #0D9488);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }}
        .google-head-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: #181429 !important;
            margin: 0;
        }}
        .google-head-sub {{
            font-size: 0.92rem;
            color: #433D5C !important;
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
            box-shadow: 0 8px 20px rgba(109, 40, 217, 0.16);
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
            color: #F8F7FC !important;
            opacity: {left_op};
        }}
        .glass-lbl-right {{
            position: absolute;
            right: 22px;
            font-size: 1rem;
            font-weight: 700;
            color: #181429 !important;
            opacity: {right_op};
        }}

        /* Dashboard Hero Header */
        .hero-box {{
            background: {hero_bg};
            padding: 1.7rem 2rem;
            border-radius: 18px;
            border: 1.5px solid {border_col};
            border-left: 7px solid {accent};
            margin-bottom: 1.35rem;
            box-shadow: 0 10px 28px rgba(109, 40, 217, 0.12);
            transition: all 0.3s ease;
        }}
        .hero-box:hover {{
            border-color: {accent_2};
            box-shadow: 0 14px 32px rgba(219, 39, 119, 0.2);
        }}
        .hero-tag {{
            display: inline-block;
            background: linear-gradient(90deg, #6D28D9, #DB2777);
            color: #FFFFFF !important;
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 4px 14px;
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

        /* Top 4 Self-Explanatory KPI Highlight Cards */
        .kpi-card {{
            background: {bg_card};
            border: 1.5px solid {border_col};
            border-top: 5px solid {accent};
            border-radius: 16px;
            padding: 1.15rem 1.2rem;
            box-shadow: 0 6px 18px rgba(109, 40, 217, 0.07);
            transition: all 0.28s ease;
            cursor: pointer;
            height: 100%;
            min-height: 185px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .kpi-card:hover {{
            transform: translateY(-4px);
            border-color: {accent_2};
            background-color: {soft_tint};
            box-shadow: 0 12px 26px rgba(219, 39, 119, 0.2);
        }}
        .kpi-badge {{
            display: inline-block;
            background: {soft_tint};
            border: 1px solid {accent};
            color: {accent} !important;
            font-size: 0.7rem;
            font-weight: 800;
            text-transform: uppercase;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 0.4rem;
            width: fit-content;
        }}
        .kpi-label {{
            font-size: 0.84rem;
            font-weight: 800;
            color: {text_bright} !important;
            margin-bottom: 0.25rem;
        }}
        .kpi-value {{
            font-size: 1.45rem;
            font-weight: 900;
            color: {accent} !important;
            margin: 0.15rem 0 0.35rem 0;
        }}
        .kpi-meaning {{
            font-size: 0.78rem;
            color: {text_sub} !important;
            border-top: 1px dashed {border_col};
            padding-top: 0.45rem;
            line-height: 1.42;
        }}

        /* Empty Workspace Onboarding Card */
        .upload-prompt-box {{
            background: {bg_card};
            border: 2px dashed {accent};
            border-radius: 20px;
            padding: 2.6rem 2rem;
            text-align: center;
            margin: 1rem 0 1.5rem 0;
            box-shadow: 0 10px 30px rgba(109, 40, 217, 0.08);
        }}
        .upload-prompt-icon {{
            font-size: 3rem;
            margin-bottom: 0.5rem;
        }}
        .upload-prompt-title {{
            font-size: 1.5rem;
            font-weight: 900;
            color: {text_bright} !important;
            margin-bottom: 0.4rem;
        }}
        .upload-prompt-sub {{
            font-size: 0.96rem;
            color: {text_sub} !important;
            max-width: 640px;
            margin: 0 auto 1rem auto;
            line-height: 1.55;
        }}
        .upload-step-row {{
            display: flex;
            justify-content: center;
            gap: 14px;
            flex-wrap: wrap;
            margin-top: 0.8rem;
        }}
        .upload-step-pill {{
            background: {soft_tint};
            border: 1px solid {accent};
            color: {accent} !important;
            font-size: 0.82rem;
            font-weight: 800;
            padding: 6px 14px;
            border-radius: 999px;
        }}

        /* Self-Explanatory Simulator 4-Card System */
        .sim-explain-card {{
            background: {bg_card};
            border: 1.5px solid {border_col};
            border-top: 5px solid {accent};
            border-radius: 15px;
            padding: 1.1rem 1.15rem;
            box-shadow: 0 6px 16px rgba(109, 40, 217, 0.07);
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
            box-shadow: 0 12px 26px rgba(219, 39, 119, 0.22);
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
        .swot-card-s {{ border-left: 6px solid #0D9488; }}
        .swot-card-w {{ border-left: 6px solid #F59E0B; }}
        .swot-card-o {{ border-left: 6px solid #6D28D9; }}
        .swot-card-t {{ border-left: 6px solid #DB2777; }}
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

        /* Individual Competitor Deep-Dive Banner */
        .comp-swot-header {{
            background: {hero_bg};
            border: 1.5px solid {border_col};
            border-left: 6px solid {accent_2};
            border-radius: 14px;
            padding: 1rem 1.3rem;
            margin: 0.6rem 0 1rem 0;
        }}
        .comp-swot-name {{
            font-size: 1.25rem;
            font-weight: 900;
            color: {text_bright} !important;
            margin: 0;
        }}
        .comp-swot-stats {{
            font-size: 0.85rem;
            font-weight: 700;
            color: {accent} !important;
            margin-top: 0.25rem;
        }}

        /* Primary Gradient Buttons */
        .stButton > button, .stDownloadButton > button, div[data-testid="stFormSubmitButton"] > button {{
            background: linear-gradient(135deg, #6D28D9 0%, #DB2777 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            font-size: 0.95rem !important;
            padding: 0.6rem 1.2rem !important;
            box-shadow: 0 4px 14px rgba(109, 40, 217, 0.25) !important;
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
def get_sample_template_df():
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
    bg = "#1A1728" if is_dark else "#FFFFFF"
    fg = "#F8F7FC" if is_dark else "#181429"
    grid = "#2B2642" if is_dark else "#EDE9FE"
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


def build_kpis(df: pd.DataFrame | None, file_label: str) -> list:
    if df is None or df.empty:
        return [
            {
                "badge": "1 • Dataset Volume",
                "label": "Total Records Analyzed",
                "value": "Awaiting File",
                "meaning": "<b>What this shows:</b> Counts the total rows & columns from your uploaded Excel/CSV file once imported.",
            },
            {
                "badge": "2 • Price Benchmark",
                "label": "Market Average Price",
                "value": "Awaiting File",
                "meaning": "<b>What this shows:</b> Calculates the average market price across all competitors/products in your dataset.",
            },
            {
                "badge": "3 • Quality Score",
                "label": "Customer Satisfaction",
                "value": "Awaiting File",
                "meaning": "<b>What this shows:</b> Measures overall customer rating & product quality score (out of 5.0) across brands.",
            },
            {
                "badge": "4 • Top Performer",
                "label": "Market Leader",
                "value": "Awaiting File",
                "meaning": "<b>What this shows:</b> Identifies the #1 brand or segment leading the market in sales volume or market share.",
            },
        ]

    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    total_rows = len(df)

    kpis = [
        {
            "badge": "1 • Dataset Volume",
            "label": "Total Records Analyzed",
            "value": f"{total_rows:,} Rows",
            "meaning": f"<b>What this shows:</b> Total rows loaded from <b>{file_label}</b> across <b>{len(df.columns)} columns</b>.",
        }
    ]

    p_col = find_column(df, ["price", "salesamount", "revenue", "amount", "sales", "cost"], numeric_only=True)
    if p_col:
        kpis.append(
            {
                "badge": "2 • Price Benchmark",
                "label": f"Average {p_col}",
                "value": f"PKR {df[p_col].mean():,.0f}",
                "meaning": f"<b>What this shows:</b> Mean {p_col} across your data (Range: <b>PKR {df[p_col].min():,.0f} – {df[p_col].max():,.0f}</b>).",
            }
        )
    else:
        kpis.append(
            {
                "badge": "2 • Data Health",
                "label": "Data Completeness",
                "value": f"{(1 - df.isna().mean().mean()) * 100:.1f}%",
                "meaning": f"<b>What this shows:</b> Percentage of clean, non-empty records verified across {total_rows:,} rows.",
            }
        )

    r_col = find_column(df, ["rating", "score", "review", "satisfaction"], numeric_only=True)
    if r_col and any(k in r_col.lower() for k in ["rating", "score", "review", "satisfaction"]):
        kpis.append(
            {
                "badge": "3 • Quality Score",
                "label": f"Average {r_col}",
                "value": f"{df[r_col].mean():.2f} / 5.0",
                "meaning": f"<b>What this shows:</b> Average customer satisfaction rating (Peak: <b>{df[r_col].max():.2f}</b> | Low: <b>{df[r_col].min():.2f}</b>).",
            }
        )
    else:
        others = [c for c in num_cols if c != p_col]
        if others:
            sec = others[0]
            kpis.append(
                {
                    "badge": "3 • Total Volume",
                    "label": f"Total {sec}",
                    "value": f"{df[sec].sum():,.0f}",
                    "meaning": f"<b>What this shows:</b> Cumulative {sec} across all records (Average: <b>{df[sec].mean():,.1f}</b> per row).",
                }
            )
        else:
            kpis.append(
                {
                    "badge": "3 • Segments",
                    "label": "Distinct Categories",
                    "value": f"{df[cat_cols[0]].nunique():,}" if cat_cols else "0",
                    "meaning": "<b>What this shows:</b> Number of unique brands or categories identified in your dataset.",
                }
            )

    n_col = find_column(df, ["competitor", "brand", "product", "category", "territory", "name"], numeric_only=False)
    s_col = find_column(df, ["share", "salesamount", "revenue", "sales", "price"], numeric_only=True)
    if n_col and s_col and "competitor_name" in [c.lower() for c in df.columns]:
        leader = df.loc[df[s_col].idxmax()]
        kpis.append(
            {
                "badge": "4 • Top Performer",
                "label": "Market Leader",
                "value": str(leader[n_col]),
                "meaning": f"<b>What this shows:</b> Leads the market with <b>{leader[s_col]}% share</b> ({leader.get('Key_Advantage', 'Top rank')}).",
            }
        )
    elif n_col and not df[n_col].dropna().empty:
        vc = df[n_col].dropna().value_counts()
        kpis.append(
            {
                "badge": "4 • Top Performer",
                "label": f"Leading {n_col}",
                "value": str(vc.index[0])[:20],
                "meaning": f"<b>What this shows:</b> Top-ranked segment with <b>{vc.iloc[0]:,} records</b> (<b>{(vc.iloc[0]/total_rows)*100:.1f}%</b> share).",
            }
        )
    else:
        kpis.append(
            {
                "badge": "4 • Structure",
                "label": "Dataset Columns",
                "value": f"{len(df.columns)} Fields",
                "meaning": "<b>What this shows:</b> Total attributes available for competitor benchmarking.",
            }
        )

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
        grp_lead = grp.sort_values(lead_metric, ascending=False).reset_index(drop=True)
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
            avg_r = None
            r_strength = f"<b>Consistent Data Coverage:</b> All <b>{len(grp)}</b> market segments have complete pricing records for accurate side-by-side comparison."
            r_weakness = "<b>Missing Customer Rating Metric:</b> Adding customer review scores will strengthen brand-equity diagnostics."

        sweet_spot = round((avg_price + float(lo_p[p_col])) / 2, 0)

        # --- INDIVIDUAL COMPETITOR-BY-COMPETITOR SWOT PROFILES ---
        individual_swots = {}
        matrix_rows = []
        tot_vol = float(grp[v_col].sum()) if (v_col and v_col in grp.columns) else tot_lead

        for idx, row in grp_lead.iterrows():
            cname = str(row[cat_col])
            c_price = float(row[p_col])
            p_diff_pct = ((c_price - avg_price) / avg_price * 100) if avg_price else 0.0
            c_lead_val = float(row[lead_metric])
            c_share_pct = (c_lead_val / tot_lead * 100) if tot_lead else 0.0
            rank_num = idx + 1

            c_rating = float(row[r_col]) if (r_col and r_col in grp.columns) else None
            c_vol = float(row[v_col]) if (v_col and v_col in grp.columns) else None

            c_strengths = []
            c_weaknesses = []
            c_opps = []
            c_threats = []

            # Strengths logic
            if rank_num == 1:
                c_strengths.append(f"<b>#1 Market Leader:</b> Holds the highest position with <b>{c_share_pct:.1f}%</b> market share ({c_lead_val:,.0f} in {lead_metric}).")
            elif rank_num <= 3:
                c_strengths.append(f"<b>Top-3 Market Contender (Rank #{rank_num}):</b> Commands a strong <b>{c_share_pct:.1f}%</b> share of total sector volume.")
            else:
                c_strengths.append(f"<b>Focused Niche Presence:</b> Maintains an active foothold with <b>{c_share_pct:.1f}%</b> share across <b>{int((df[cat_col].astype(str) == cname).sum())}</b> catalog records.")

            if c_rating is not None:
                if avg_r is not None and c_rating >= avg_r:
                    c_strengths.append(f"<b>Above-Average Customer Trust:</b> Rated <b>{c_rating:.2f}/5.0</b> (higher than sector average of {avg_r:.2f}/5.0), supporting repeat purchases.")
                else:
                    c_weaknesses.append(f"<b>Below-Average Customer Rating:</b> Scores <b>{c_rating:.2f}/5.0</b> vs. market average <b>{avg_r:.2f}/5.0</b>, risking customer churn.")

            if c_price < avg_price:
                c_strengths.append(f"<b>Competitive Price Advantage:</b> Priced at <b>PKR {c_price:,.0f}</b> (<b>{abs(p_diff_pct):.1f}% cheaper</b> than market average PKR {avg_price:,.0f}).")
            else:
                c_strengths.append(f"<b>Strong Brand Pricing Power:</b> Commands a premium average price of <b>PKR {c_price:,.0f}</b> (<b>+{p_diff_pct:.1f}%</b> above market average).")

            # Weaknesses logic
            if c_price > avg_price * 1.15:
                c_weaknesses.append(f"<b>High Price Barrier:</b> Average price (<b>PKR {c_price:,.0f}</b>) is significantly above market average, restricting mass-market adoption.")
            elif c_price < avg_price * 0.85:
                c_weaknesses.append(f"<b>Thin Unit Margin Risk:</b> Low price point (<b>PKR {c_price:,.0f}</b>) leaves limited profit buffer if supply costs rise.")
            else:
                c_weaknesses.append(f"<b>Mid-Tier Differentiation Challenge:</b> Priced near market average (<b>PKR {c_price:,.0f}</b>), making it harder to stand out without strong promotions.")

            if rank_num > 2:
                gap_to_leader = float(leader[lead_metric]) - c_lead_val
                c_weaknesses.append(f"<b>Scale Deficit vs. Leader:</b> Trails #1 player <b>{leader[cat_col]}</b> by <b>{gap_to_leader:,.0f}</b> in {lead_metric}.")

            # Opportunities logic
            if c_price > avg_price:
                c_opps.append(f"<b>Launch a Mid-Tier Entry Line:</b> Introducing a variant near <b>PKR {avg_price:,.0f}</b> can capture budget-conscious buyers without hurting flagship prestige.")
            else:
                c_opps.append(f"<b>Gradual Value Upsell (+5% to +8%):</b> Strong affordability allows introducing bundled warranty/VIP perks to lift average revenue per unit.")

            c_opps.append(f"<b>Target Under-Served Segments:</b> Expanding promotional reach can lift {cname}'s share from <b>{c_share_pct:.1f}%</b> toward <b>{min(45.0, c_share_pct + 4.5):.1f}%</b>.")

            # Threats logic
            if str(lo_p[cat_col]) != cname:
                c_threats.append(f"<b>Price Undercutting by {lo_p[cat_col]}:</b> Budget rival <b>{lo_p[cat_col]}</b> (PKR {lo_p[p_col]:,.0f}) threatens price-sensitive customers.")
            else:
                c_threats.append(f"<b>Margin Erosion & Quality Perception:</b> Competing solely as the lowest-price player (PKR {c_price:,.0f}) risks brand dilution.")

            if str(leader[cat_col]) != cname:
                c_threats.append(f"<b>Dominance of {leader[cat_col]}:</b> Market leader <b>{leader[cat_col]}</b> ({leader_pct:.1f}% share) can use aggressive discounts to block expansion.")
            else:
                c_threats.append("<b>Challenger Encroachment:</b> Mid-priced competitors offering high satisfaction scores can chip away at #1 share.")

            # Specific Counter-Strategy Recommendation
            if rank_num == 1:
                counter_rec = f"<b>Defend #1 Leadership:</b> Protect {cname}'s {c_share_pct:.1f}% share by bundling loyalty rewards and matching mid-tier promotions rather than cutting flagship prices."
            elif c_price > avg_price:
                counter_rec = f"<b>How to Beat {cname}:</b> Undercut {cname}'s premium price (PKR {c_price:,.0f}) by 10%–15% while highlighting equal or better customer satisfaction ratings."
            else:
                counter_rec = f"<b>How to Beat {cname}:</b> Out-position {cname} on superior product quality, warranty, and reliability rather than fighting a low-margin price war at PKR {c_price:,.0f}."

            stat_line = f"Rank #{rank_num} of {len(grp_lead)} • Avg Price: PKR {c_price:,.0f} ({p_diff_pct:+.1f}% vs Market) • Share: {c_share_pct:.1f}%"
            if c_rating is not None:
                stat_line += f" • Rating: {c_rating:.2f}/5.0"

            individual_swots[cname] = {
                "stats": stat_line,
                "strengths": c_strengths,
                "weaknesses": c_weaknesses,
                "opportunities": c_opps,
                "threats": c_threats,
                "recommendation": counter_rec,
            }

            matrix_rows.append(
                {
                    "Rank": rank_num,
                    "Competitor": cname,
                    "Avg Price (PKR)": f"PKR {c_price:,.0f}",
                    "Rating": f"{c_rating:.2f}/5.0" if c_rating is not None else "N/A",
                    "Share (%)": f"{c_share_pct:.1f}%",
                    "Core Strength": c_strengths[0].replace("<b>", "").replace("</b>", ""),
                    "Key Vulnerability": c_weaknesses[0].replace("<b>", "").replace("</b>", ""),
                }
            )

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
            "individual_swots": individual_swots,
            "matrix_df": pd.DataFrame(matrix_rows),
        }

    return {
        "overview": f"Audit of <b>{total_rows:,} records</b>.",
        "strengths": ["Structured dataset loaded."],
        "weaknesses": ["Numeric columns missing."],
        "opportunities": ["Upload numeric sales/price columns."],
        "threats": ["Limited quantitative tracking."],
        "recommendations": [{"horizon": "Step 1", "action": "Upload a CSV or Excel file with numeric columns."}],
        "individual_swots": {},
        "matrix_df": pd.DataFrame(),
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
            <div class="sb-data-sub">Upload your Excel (.xlsx) or CSV file to unlock live analytics</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Drop Excel or CSV Files Here",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    df = None
    file_label = "No File Uploaded"
    status_text = "⏳ Waiting for Excel / CSV File Upload"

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
            status_text = f"✅ Active: {len(names)} File(s) • {len(df):,} Rows"

    st.markdown(f'<div class="sb-file-status">{status_text}</div>', unsafe_allow_html=True)

    st.download_button(
        label="⬇ Download Sample CSV Template",
        data=get_sample_template_df().to_csv(index=False).encode("utf-8"),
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
profile_name = detect_dataset_profile(df) if df is not None else "Awaiting Market Dataset Upload"
st.markdown(
    f"""
    <div class="hero-box">
        <div class="hero-tag">STRATEX AI • {profile_name}</div>
        <h1 class="hero-heading">AI-Powered Competitor Intelligence &amp; Market Analysis</h1>
        <p class="hero-sub">Upload your Excel or CSV market file on the left to generate instant Visual Charts, SWOT Audit &amp; 12-Month Profit Forecast</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- 10. TOP 4 SELF-EXPLANATORY KPI HIGHLIGHT CARDS ---
kpis = build_kpis(df, file_label)
k_cols = st.columns(4)
for idx, kpi in enumerate(kpis):
    with k_cols[idx]:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div>
                    <div class="kpi-badge">{kpi['badge']}</div>
                    <div class="kpi-label">{kpi['label']}</div>
                    <div class="kpi-value">{kpi['value']}</div>
                </div>
                <div class="kpi-meaning">{kpi['meaning']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.divider()

# --- 11. IF NO FILE UPLOADED YET: SHOW CLEAN ONBOARDING STATE ---
if df is None or df.empty:
    st.markdown(
        """
        <div class="upload-prompt-box">
            <div class="upload-prompt-icon">📂✨</div>
            <div class="upload-prompt-title">Ready for Your Market Data — Upload an Excel or CSV File</div>
            <div class="upload-prompt-sub">
                No pre-loaded numbers are shown until you import your own file. Use the <b>Market Data Hub</b> on the left sidebar to upload your <b>.xlsx</b> or <b>.csv</b> spreadsheet, and all 3 intelligence modules will activate automatically.
            </div>
            <div class="upload-step-row">
                <div class="upload-step-pill">1. Click "Browse files" on Left Sidebar</div>
                <div class="upload-step-pill">2. Select Your Excel (.xlsx) or CSV File</div>
                <div class="upload-step-pill">3. Explore Charts, SWOT &amp; 12-Mo Forecast</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()


# --- 12. MAIN TABS (POPULATED DYNAMICALLY FROM UPLOADED EXCEL/CSV) ---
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

    palette = ["#6D28D9", "#DB2777", "#0D9488", "#D97706", "#8B5CF6", "#EC4899", "#14B8A6"]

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
                    line_color="#DB2777",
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
                        Compares each competitor's price against the dashed rose <b>Market Average line (PKR {avg_p:,.0f})</b>.<br>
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

# --- TAB 2: OVERALL MARKET SWOT + INDIVIDUAL COMPETITOR-BY-COMPETITOR SWOT ---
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

    # PART A: OVERALL MARKET SWOT
    st.markdown("### 🌐 Part 1: Overall Industry & Market SWOT")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f"""
            <div class="swot-card swot-card-s">
                <div class="swot-title">📈 1. Market Strengths (Internal Advantages)</div>
                <div class="swot-sub">What is working well across the industry right now:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['strengths']])}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="swot-card swot-card-o">
                <div class="swot-title">💡 3. Market Opportunities (Growth Areas)</div>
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
                <div class="swot-title">⚠️ 2. Market Weaknesses (Structural Gaps)</div>
                <div class="swot-sub">Vulnerabilities and imbalances visible in the current dataset:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['weaknesses']])}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="swot-card swot-card-t">
                <div class="swot-title">🛡️ 4. Market Threats (External Risks)</div>
                <div class="swot-sub">Competitor actions and market pressures that could hurt profits:</div>
                {''.join([f'<div class="swot-item">• {item}</div>' for item in swot['threats']])}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # PART B: INDIVIDUAL COMPETITOR-BY-COMPETITOR SWOT ANALYSIS
    indiv = swot.get("individual_swots", {})
    if indiv:
        st.divider()
        st.markdown("### 🔍 Part 2: Individual Competitor-by-Competitor SWOT Deep Dive")
        st.caption("Select any competitor below to inspect their specific Strengths, Weaknesses, Opportunities, Threats, and Counter-Strategy.")

        comp_names = list(indiv.keys())
        view_options = ["Show All Competitors (Complete Breakdown)"] + comp_names
        chosen_view = st.selectbox("Select Competitor for Individual SWOT Analysis:", options=view_options, index=0)

        targets_to_render = comp_names if chosen_view.startswith("Show All") else [chosen_view]

        for cname in targets_to_render:
            cdata = indiv[cname]
            st.markdown(
                f"""
                <div class="comp-swot-header">
                    <div class="comp-swot-name">🏢 Competitor Profile: {cname}</div>
                    <div class="comp-swot-stats">{cdata['stats']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            ic1, ic2 = st.columns(2)
            with ic1:
                st.markdown(
                    f"""
                    <div class="swot-card swot-card-s">
                        <div class="swot-title">📈 Strengths ({cname})</div>
                        {''.join([f'<div class="swot-item">• {x}</div>' for x in cdata['strengths']])}
                    </div>
                    <div class="swot-card swot-card-o">
                        <div class="swot-title">💡 Opportunities ({cname})</div>
                        {''.join([f'<div class="swot-item">• {x}</div>' for x in cdata['opportunities']])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with ic2:
                st.markdown(
                    f"""
                    <div class="swot-card swot-card-w">
                        <div class="swot-title">⚠️ Weaknesses ({cname})</div>
                        {''.join([f'<div class="swot-item">• {x}</div>' for x in cdata['weaknesses']])}
                    </div>
                    <div class="swot-card swot-card-t">
                        <div class="swot-title">🛡️ Threats ({cname})</div>
                        {''.join([f'<div class="swot-item">• {x}</div>' for x in cdata['threats']])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.markdown(
                f"""
                <div class="chart-explain-box">
                    <div class="chart-explain-title">🎯 Strategic Action Against {cname}</div>
                    {cdata['recommendation']}
                </div>
                """,
                unsafe_allow_html=True,
            )

        if not swot["matrix_df"].empty:
            st.markdown("#### 📊 All-Competitors Summary Matrix")
            st.dataframe(swot["matrix_df"], use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🎯 Actionable Strategic Recommendations (Step-by-Step Roadmap)")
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
            color_discrete_map={"Before (Current)": "#A78BFA", "After (Your Plan)": "#6D28D9"},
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
                Compares <b>Before (Soft Lavender)</b> vs. <b>After Your Plan (Royal Plum)</b>.<br>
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
                line=dict(color="#DB2777", width=2.5, dash="dash"),
            )
        )
        fig_fut.add_trace(
            go.Scatter(
                x=months_12,
                y=expected_profit_12m,
                mode="lines+markers",
                name="Your Plan (Expected)",
                fill="tozeroy",
                fillcolor="rgba(109, 40, 217, 0.14)",
                line=dict(color="#6D28D9", width=3.8),
                marker=dict(size=8, color="#6D28D9"),
            )
        )
        fig_fut.add_trace(
            go.Scatter(
                x=months_12,
                y=baseline_profit_12m,
                mode="lines",
                name="No-Change Baseline",
                line=dict(color="#0D9488", width=2.2, dash="dot"),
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
                • <b>Royal Plum Line (Your Plan):</b> Grows from <b>PKR {new_profit:,.0f}/mo</b> today to <b>PKR {month12_profit:,.0f}/mo</b> in Month 12 (Total 1-Year Profit: <b>PKR {total_12m_profit:,.0f}</b>).<br>
                • <b>Rose-Gold Dashed Line (Best-Case):</b> Reaches <b>PKR {bullish_profit_12m[-1]:,.0f}/mo</b> if market demand accelerates.<br>
                • <b>Teal Dotted Line (No Change):</b> Stays flat around <b>PKR {baseline_profit_12m[-1]:,.0f}/mo</b> if no action is taken.
            </div>
            """,
            unsafe_allow_html=True,
        )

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
