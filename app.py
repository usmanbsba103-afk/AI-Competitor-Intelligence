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


# --- 4. HIGH-CLARITY LIGHT/DARK THEME & GOOGLE-STYLE AUTH STYLING ---
def apply_safe_theme():
    is_dark = st.session_state.authenticated and (st.session_state.theme_mode == "Dark")

    if is_dark:
        bg_main = "#0B1120"
        bg_card = "#111827"
        bg_sidebar = "#0F172A"
        text_bright = "#FFFFFF"
        text_sub = "#E2E8F0"
        border_col = "#334155"
        soft_tint = "#1E1B4B"
        accent = "#6366F1"
        accent_2 = "#EC4899"
        hero_bg = "linear-gradient(135deg, #1E1B4B 0%, #312E81 100%)"
        glass_bg = "linear-gradient(145deg, #1E293B, #0F172A)"
        glass_border = "rgba(255, 255, 255, 0.22)"
        knob_pos = "translateX(84px)"
        knob_bg = "#334155"
        left_op = "1"
        right_op = "0"
    else:
        bg_main = "#F8FAFC"
        bg_card = "#FFFFFF"
        bg_sidebar = "#FFFFFF"
        text_bright = "#0F172A"
        text_sub = "#334155"
        border_col = "#CBD5E1"
        soft_tint = "#EEF2FF"
        accent = "#0F766E"
        accent_2 = "#1D4ED8"
        hero_bg = "linear-gradient(135deg, #ECFDF5 0%, #EFF6FF 100%)"
        glass_bg = "linear-gradient(145deg, #E2E8F0, #CBD5E1)"
        glass_border = "#FFFFFF"
        knob_pos = "translateX(0px)"
        knob_bg = "#FFFFFF"
        left_op = "0"
        right_op = "1"

    st.markdown(
        f"""
        <style>
        /* Ensure Streamlit top bar never clips title banner */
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
        section[data-testid="stSidebar"] h3 {{
            color: {text_bright} !important;
        }}
        .stMarkdown p, .stMarkdown li, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
        label[data-testid="stWidgetLabel"] p, div[data-testid="stCaptionContainer"] p,
        div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"] {{
            color: {text_bright} !important;
        }}

        /* Stylish Emerald-Teal & Royal Indigo Top Title Banner with Hover Glow Highlight */
        .brand-top-banner {{
            background: linear-gradient(135deg, #064E3B 0%, #0F766E 48%, #1E3A8A 100%);
            padding: 1.9rem 2.2rem;
            border-radius: 20px;
            border: 2px solid rgba(52, 211, 153, 0.35);
            box-shadow: 0 12px 30px rgba(6, 78, 59, 0.22);
            text-align: center;
            margin-top: 0.4rem;
            margin-bottom: 1.5rem;
            transition: all 0.35s cubic-bezier(0.22, 1, 0.36, 1);
            cursor: pointer;
        }}
        .brand-top-banner:hover {{
            transform: translateY(-4px) scale(1.01);
            background: linear-gradient(135deg, #047857 0%, #0D9488 50%, #2563EB 100%);
            border-color: #6EE7B7;
            box-shadow: 0 20px 44px rgba(13, 148, 136, 0.42), 0 0 24px rgba(110, 231, 183, 0.35);
        }}
        .brand-logo-badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.32);
            color: #ECFDF5 !important;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            padding: 5px 16px;
            border-radius: 999px;
            margin-bottom: 0.75rem;
            transition: all 0.3s ease;
        }}
        .brand-top-banner:hover .brand-logo-badge {{
            background: rgba(255, 255, 255, 0.24);
            border-color: #FDE68A;
            color: #FEF3C7 !important;
        }}
        .brand-main-title {{
            background: linear-gradient(90deg, #FFFFFF 0%, #A7F3D0 50%, #FDE68A 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2.25rem;
            font-weight: 900;
            margin: 0;
            line-height: 1.22;
            letter-spacing: -0.02em;
            transition: all 0.3s ease;
        }}
        .brand-top-banner:hover .brand-main-title {{
            background: linear-gradient(90deg, #FEF08A 0%, #FFFFFF 50%, #6EE7B7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            letter-spacing: -0.01em;
        }}
        .brand-tagline {{
            color: #D1FAE5 !important;
            font-size: 0.96rem;
            font-weight: 500;
            margin: 0.55rem 0 0 0;
            transition: color 0.3s ease;
        }}
        .brand-top-banner:hover .brand-tagline {{
            color: #FFFFFF !important;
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
            background: linear-gradient(90deg, #0F766E, #2563EB, #10B981);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }}
        .google-head-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: #0F172A !important;
            margin: 0;
        }}
        .google-head-sub {{
            font-size: 0.92rem;
            color: #475569 !important;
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
            color: #FFFFFF !important;
            opacity: {left_op};
            transition: opacity 0.3s ease;
        }}
        .glass-lbl-right {{
            position: absolute;
            right: 22px;
            font-size: 1rem;
            font-weight: 700;
            color: #0F172A !important;
            opacity: {right_op};
            transition: opacity 0.3s ease;
        }}

        /* Dashboard Hero Header */
        .hero-box {{
            background: {hero_bg};
            padding: 1.7rem 2rem;
            border-radius: 16px;
            border: 1px solid {border_col};
            border-left: 7px solid {accent};
            margin-bottom: 1.3rem;
            box-shadow: 0 8px 24px rgba(15, 118, 110, 0.12);
            transition: all 0.3s ease;
        }}
        .hero-box:hover {{
            border-color: {accent};
            box-shadow: 0 12px 28px rgba(15, 118, 110, 0.22);
        }}
        .hero-tag {{
            display: inline-block;
            background: {accent};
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
            border: 1px solid {border_col};
            border-top: 4px solid {accent};
            border-radius: 14px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            transition: all 0.25s ease;
            cursor: pointer;
            min-height: 125px;
        }}
        .kpi-card:hover {{
            transform: translateY(-4px);
            border-color: {accent};
            background-color: {soft_tint};
            box-shadow: 0 10px 24px rgba(15, 118, 110, 0.18);
        }}
        .kpi-label {{
            font-size: 0.78rem;
            font-weight: 800;
            text-transform: uppercase;
            color: {text_sub} !important;
            margin-bottom: 0.35rem;
        }}
        .kpi-value {{
            font-size: 1.6rem;
            font-weight: 800;
            color: {text_bright} !important;
        }}
        .kpi-hint {{
            font-size: 0.76rem;
            color: {accent} !important;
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

        /* Chart Takeaway Box */
        .chart-note {{
            background-color: {soft_tint};
            border-left: 4px solid {accent};
            padding: 0.72rem 1rem;
            border-radius: 8px;
            font-size: 0.88rem;
            color: {text_bright} !important;
            margin-top: -0.35rem;
            margin-bottom: 1.3rem;
            font-weight: 600;
        }}

        /* Primary Gradient Buttons */
        .stButton > button, .stDownloadButton > button, div[data-testid="stFormSubmitButton"] > button {{
            background: linear-gradient(135deg, #0F766E 0%, #1D4ED8 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.96rem !important;
            padding: 0.6rem 1.2rem !important;
            box-shadow: 0 4px 12px rgba(15, 118, 110, 0.25) !important;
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
    # Suppress browser saved-address/email autofill dropdowns cleanly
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

    # Stylish Full-Width Top Title Banner with Hover Highlight
    _, banner_col, _ = st.columns([0.45, 2.3, 0.45])
    with banner_col:
        st.markdown(
            """
            <div class="brand-top-banner">
                <div class="brand-logo-badge">✦ STRATEX AI • FMS ENTERPRISE SUITE</div>
                <h1 class="brand-main-title">AI-Powered Competitor Intelligence &amp; Market Analysis</h1>
                <p class="brand-tagline">Strategic Market Benchmarking • Automated SWOT Intelligence • Econometric Profit Simulator</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Centered Google-Style Authentication Box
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
                u_in = st.text_input(
                    "Email or Username",
                    placeholder="Enter your email or username",
                )
                p_in = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                )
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
                new_u = st.text_input(
                    "Email or Username",
                    placeholder="Enter your email or username",
                )
                new_p = st.text_input(
                    "Create Password",
                    type="password",
                    placeholder="Create your password",
                )
                conf_p = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Confirm your password",
                )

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
    bg = "#111827" if is_dark else "#FFFFFF"
    fg = "#FFFFFF" if is_dark else "#0F172A"
    grid = "#1E293B" if is_dark else "#E2E8F0"
    fig.update_layout(
        plot_bgcolor=bg,
        paper_bgcolor=bg,
        font=dict(color=fg, size=12),
        title_font=dict(color=fg, size=15),
        xaxis=dict(gridcolor=grid, tickfont=dict(color=fg), title_font=dict(color=fg)),
        yaxis=dict(gridcolor=grid, tickfont=dict(color=fg), title_font=dict(color=fg)),
        legend=dict(font=dict(color=fg)),
        margin=dict(t=60, b=35, l=30, r=30),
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


def generate_swot(df: pd.DataFrame) -> dict:
    total_rows = len(df)
    cat_col = find_column(df, ["competitor", "brand", "product", "category", "territory", "name"], numeric_only=False)
    p_col = find_column(df, ["price", "salesamount", "revenue", "amount", "sales", "cost"], numeric_only=True)
    r_col = find_column(df, ["rating", "score", "review", "satisfaction"], numeric_only=True)

    if cat_col and p_col:
        grouped = df.groupby(cat_col)[p_col].agg(["mean", "sum", "count"]).reset_index().sort_values("sum", ascending=False)
        top_p = grouped.iloc[0]
        bot_p = grouped.iloc[-1]
        hi_avg = grouped.loc[grouped["mean"].idxmax()]
        lo_avg = grouped.loc[grouped["mean"].idxmin()]

        avg_all = df[p_col].mean()
        med_all = df[p_col].median()
        sum_all = df[p_col].sum()
        top_share = (top_p["sum"] / sum_all * 100) if sum_all else 0
        top2_share = (grouped.head(2)["sum"].sum() / sum_all * 100) if sum_all else 0
        spread = hi_avg["mean"] - lo_avg["mean"]

        r_note = ""
        if r_col and r_col != p_col:
            r_grp = df.groupby(cat_col)[r_col].mean()
            r_note = f" Customer satisfaction peaks with **{r_grp.idxmax()}** ({r_grp.max():.2f}/5.0)."

        return {
            "summary": f"Statistical SWOT Audit of **{total_rows:,} records** across **{grouped[cat_col].nunique()} competitors/segments** (Total {p_col}: **PKR {sum_all:,.0f}** | Mean: **PKR {avg_all:,.2f}**).",
            "strengths": [
                f"**Market Leadership by {top_p[cat_col]}:** Leads with **PKR {top_p['sum']:,.0f}** (**{top_share:.1f}%** of total market volume).",
                f"**Strong Sector Baseline:** Average {p_col} sits at **PKR {avg_all:,.2f}** (Median: **PKR {med_all:,.2f}**).{r_note}",
                f"**Multi-Competitor Visibility:** Tracks **{grouped[cat_col].nunique()} distinct players** for accurate benchmarking.",
            ],
            "weaknesses": [
                f"**High Market Concentration:** Top 2 players control **{top2_share:.1f}%** of total {p_col}, leaving tail segments under-monetized.",
                f"**Lagging Segment ({bot_p[cat_col]}):** Generates only **PKR {bot_p['sum']:,.0f}** (**{(bot_p['sum']/sum_all*100) if sum_all else 0:.1f}%** share).",
                f"**Wide Price Dispersion:** A **PKR {spread:,.2f}** gap separates **{hi_avg[cat_col]}** (PKR {hi_avg['mean']:,.0f}) from **{lo_avg[cat_col]}** (PKR {lo_avg['mean']:,.0f}).",
            ],
            "opportunities": [
                f"**Mid-Market Value Corridor (PKR {lo_avg['mean']:,.0f} – PKR {avg_all:,.0f}):** Capture price-sensitive buyers switching from **{hi_avg[cat_col]}**.",
                f"**Scale {top_p[cat_col]}'s Winning Strategy:** Replicating top-segment tactics across mid-tier segments can lift volume by **15%–25%**.",
                f"**Premium Upsell Above Median (PKR {med_all:,.0f}):** Introduce bundled warranties and loyalty tiers for high-ticket customers.",
            ],
            "threats": [
                f"**Budget Price War from {lo_avg[cat_col]}:** Priced at **PKR {lo_avg['mean']:,.0f}** (**{((avg_all - lo_avg['mean'])/avg_all*100) if avg_all else 0:.1f}%** below market average).",
                f"**Dependency on {top_p[cat_col]} ({top_share:.1f}%):** Over-reliance on a single segment exposes revenue to competitive disruption.",
                f"**Margin Pressure at Top Tier:** Offerings above **PKR {hi_avg['mean']:,.0f}** risk churn without superior perceived quality.",
            ],
            "actions": [
                f"**1. Price Calibration (0–30 Days):** Position core SKU near **PKR {avg_all:,.0f}** and validate optimal price in the **What-If Profit Simulator** tab.",
                f"**2. Defend Leader Share ({top_p[cat_col]}):** Lock in top-tier buyers with retention bundles.",
                f"**3. Reposition {bot_p[cat_col]} (30–60 Days):** Audit promotional gaps or reallocate budget to top-3 performers.",
            ],
        }

    return {
        "summary": f"Dataset audit of **{total_rows:,} records**.",
        "strengths": [f"Structured dataset with {total_rows:,} records."],
        "weaknesses": ["Numeric price/sales column not found."],
        "opportunities": ["Upload numeric sales/price columns for full modeling."],
        "threats": ["Limited quantitative tracking."],
        "actions": ["1. Upload a CSV/Excel file with numeric columns."],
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


# --- 7. SIDEBAR ---
with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.display_name}")
    st.caption(f"Signed in as: `{st.session_state.current_user}`")
    if st.button("Sign out", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.current_user = ""
        st.session_state.display_name = ""
        st.rerun()

    st.divider()
    st.markdown("### 📂 Upload Market Data")
    uploaded_files = st.file_uploader(
        "Upload 1 or More CSV / Excel Files",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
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
            st.success(f"Loaded {len(names)} file(s) ({len(df):,} rows)")
        else:
            df = load_sample_data()
            file_label = "Default Benchmark"
    else:
        df = load_sample_data()
        file_label = "Default Benchmark"
        st.info("Showing Default Benchmark Data")

    st.download_button(
        label="Download Sample Template",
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
        <p class="hero-sub">Crystal-Clear Visual Benchmarking, Competitor Duel, Data-Driven SWOT &amp; Econometric Profit Simulator</p>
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
        "📊 Executive Visual Analytics & Duel",
        "🧠 Comprehensive SWOT Intelligence",
        "🎛️ Advanced What-If Profit Simulator",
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
        st.subheader(f"4-Angle Visual Intelligence ({profile_name})")
        st.caption("Clean, zero-overlap charts with exact labels so every insight is effortless to read at a glance.")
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

    palette = ["#0F766E", "#1D4ED8", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#14B8A6"]

    if selected_cat and num_cols:
        agg_spec = {}
        for col in set([c for c in [price_col, rating_col, share_col, volume_col] if c]):
            agg_spec[col] = "mean" if col in [price_col, rating_col] else "sum"

        summary_df = df.groupby(selected_cat, as_index=False).agg(agg_spec).head(12)

        # ROW 1: Graph 1 + Graph 2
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
                    title=f"1. Competitor Pricing Comparison ({price_col})",
                    color_discrete_sequence=palette,
                )
                fig1.update_traces(
                    texttemplate="PKR %{text:,.0f}",
                    textposition="outside",
                    cliponaxis=False,
                )
                fig1.add_hline(
                    y=avg_p,
                    line_dash="dash",
                    line_color="#EF4444",
                    annotation_text=f"Market Avg: PKR {avg_p:,.0f}",
                    annotation_position="top right",
                )
                fig1.update_yaxes(range=[0, max_p * 1.18])
                fig1.update_layout(showlegend=False)
                st.plotly_chart(style_chart(fig1), use_container_width=True)
                st.markdown(
                    f"<div class='chart-note'><b>Pricing Takeaway:</b> <b>{p_df.iloc[0][selected_cat]}</b> has the highest price (PKR {p_df.iloc[0][price_col]:,.0f}), while <b>{p_df.iloc[-1][selected_cat]}</b> is the most affordable (PKR {p_df.iloc[-1][price_col]:,.0f}).</div>",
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
                    title=f"2. Customer Satisfaction & Quality Ranking ({rating_col})",
                    color_discrete_sequence=palette,
                )
                fig2.update_traces(
                    texttemplate="★ %{text:,.2f}",
                    textposition="outside",
                    cliponaxis=False,
                )
                fig2.update_xaxes(range=[0, max_r * 1.18])
                fig2.update_layout(showlegend=False)
                st.plotly_chart(style_chart(fig2), use_container_width=True)
                top_r = r_df.iloc[-1]
                st.markdown(
                    f"<div class='chart-note'><b>Quality Takeaway:</b> <b>{top_r[selected_cat]}</b> leads in customer satisfaction with a score of <b>{top_r[rating_col]:,.2f}</b>.</div>",
                    unsafe_allow_html=True,
                )

        # ROW 2: Graph 3 + Graph 4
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
                    title=f"3. Market Share Breakdown (% of {share_col})",
                    color_discrete_sequence=palette,
                )
                fig3.update_traces(
                    textposition="inside",
                    textinfo="percent+label",
                    pull=[0.06 if i == 0 else 0 for i in range(len(s_df))],
                    hovertemplate="<b>%{label}</b><br>Value: %{value:,.0f}<br>Market Share: %{percent}<extra></extra>",
                )
                fig3.add_annotation(
                    text=f"<b>Total</b><br>{tot_s:,.0f}",
                    x=0.5,
                    y=0.5,
                    font_size=14,
                    showarrow=False,
                )
                st.plotly_chart(style_chart(fig3), use_container_width=True)
                pct_s = (s_df.iloc[0][share_col] / tot_s * 100) if tot_s else 0
                st.markdown(
                    f"<div class='chart-note'><b>Market Share Takeaway:</b> <b>{s_df.iloc[0][selected_cat]}</b> captures the largest slice of the market at <b>{pct_s:.1f}%</b>.</div>",
                    unsafe_allow_html=True,
                )

        with g4:
            target_vol = volume_col if volume_col else (price_col or num_cols[0])
            v_df = summary_df.sort_values(target_vol, ascending=False).copy()
            max_v = v_df[target_vol].max()
            fig4 = go.Figure()
            fig4.add_trace(
                go.Scatter(
                    x=v_df[selected_cat],
                    y=v_df[target_vol],
                    mode="lines+markers+text",
                    text=v_df[target_vol].apply(lambda x: f"{x:,.0f}"),
                    textposition="top center",
                    fill="tozeroy",
                    fillcolor="rgba(15, 118, 110, 0.14)",
                    line=dict(color="#0F766E", width=3.5),
                    marker=dict(size=12, color="#1D4ED8", line=dict(width=2, color="#FFFFFF")),
                    name=target_vol,
                )
            )
            fig4.update_yaxes(range=[0, max_v * 1.22])
            fig4.update_layout(
                title=f"4. Demand & Sales Volume Curve ({target_vol})",
                xaxis_title=selected_cat,
                yaxis_title=target_vol,
                showlegend=False,
            )
            st.plotly_chart(style_chart(fig4), use_container_width=True)
            st.markdown(
                f"<div class='chart-note'><b>Demand Takeaway:</b> <b>{v_df.iloc[0][selected_cat]}</b> leads overall demand with <b>{v_df.iloc[0][target_vol]:,.0f}</b> units/volume.</div>",
                unsafe_allow_html=True,
            )

        # HEAD-TO-HEAD COMPETITOR DUEL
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

    st.divider()
    st.subheader("📋 Dataset Preview (Top 500 Rows)")
    st.dataframe(df.head(500), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("🧠 Comprehensive Data-Driven SWOT & Strategic Roadmap")
    if st.button("Generate Full Executive SWOT Report"):
        swot = generate_swot(df)
        st.info(swot["summary"])
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### 📈 Strengths")
            for x in swot["strengths"]:
                st.markdown(f"- {x}")
            st.markdown("### 💡 Opportunities")
            for x in swot["opportunities"]:
                st.markdown(f"- {x}")
        with c2:
            st.markdown("### ⚠️ Weaknesses")
            for x in swot["weaknesses"]:
                st.markdown(f"- {x}")
            st.markdown("### 🛡️ Threats")
            for x in swot["threats"]:
                st.markdown(f"- {x}")
        st.divider()
        st.markdown("### 🚩 Prioritized Strategic Action Roadmap")
        for a in swot["actions"]:
            st.markdown(a)

# --- TAB 3: ECONOMETRIC & GAME-THEORY WHAT-IF SIMULATOR (2 DYNAMIC CHARTS) ---
with tab3:
    st.subheader("🎛️ Advanced Econometric & Game-Theory What-If Simulator")
    st.caption(
        "Adjust any lever below—both executive graphs and the live P&L statement update instantaneously."
    )

    cat_sim = find_column(df, ["competitor", "brand", "product", "category", "name"], numeric_only=False)
    p_sim = find_column(df, ["price", "cost", "unitprice", "amount", "salesamount"], numeric_only=True)
    v_sim = find_column(df, ["monthly_sales", "sales", "quantity", "volume", "units"], numeric_only=True)
    s_sim = find_column(df, ["market_share", "share"], numeric_only=True)

    empirical_e = estimate_empirical_elasticity(df, p_sim, v_sim)
    market_avg_price = float(df[p_sim].mean()) if p_sim else 4500.0
    total_mkt_vol = float(df[v_sim].sum()) if (v_sim and v_sim != p_sim) else 7700.0

    base_p = market_avg_price
    base_v = float(df[v_sim].mean()) if (v_sim and v_sim != p_sim) else 1850.0
    base_share = 24.0

    top_c1, top_c2 = st.columns([1.2, 1.8])
    with top_c1:
        if cat_sim and not df[cat_sim].dropna().empty:
            b_list = df[cat_sim].dropna().astype(str).unique().tolist()
            target_b = st.selectbox("1. Select Brand / Segment to Simulate:", options=b_list, index=0)
            b_df = df[df[cat_sim].astype(str) == target_b]
            if p_sim:
                base_p = float(b_df[p_sim].mean())
            if v_sim and v_sim != p_sim:
                base_v = float(b_df[v_sim].mean())
            if s_sim and s_sim in b_df.columns:
                base_share = float(b_df[s_sim].mean())
            else:
                base_share = round((base_v / total_mkt_vol * 100) if total_mkt_vol > 0 else 24.0, 1)
        else:
            target_b = "My_Brand"

    with top_c2:
        elasticity_mode = st.selectbox(
            "2. Customer Price Elasticity Regime:",
            options=[
                f"Auto-Calibrated from Dataset (E = {empirical_e})",
                "Highly Price-Sensitive Retail (E = -1.85)",
                "Balanced Consumer Goods (E = -1.25)",
                "Brand-Loyal / Essential Goods (E = -0.65)",
            ],
            index=0,
        )
        if "-1.85" in elasticity_mode:
            elasticity = -1.85
        elif "-1.25" in elasticity_mode:
            elasticity = -1.25
        elif "-0.65" in elasticity_mode:
            elasticity = -0.65
        else:
            elasticity = empirical_e

    # ROW 1 SLIDERS
    s1, s2, s3 = st.columns(3)
    with s1:
        p_chg = st.slider("Your Price Adjustment (%)", -35, 35, 0, 1)
    with s2:
        var_cost_pct = st.slider("Variable Unit Cost (% of Base Price)", 20, 80, 50, 2)
    with s3:
        promo_spend_pct = st.slider("Marketing & Promo Spend (% of Revenue)", 0, 25, 5, 1)

    # ROW 2 SLIDERS
    s4, s5, s6 = st.columns(3)
    with s4:
        rival_reaction_pct = st.slider(
            "Competitor Price Reaction (%)",
            -25,
            15,
            0,
            1,
            help="Simulates rivals cutting or raising their prices in response to your move.",
        )
    with s5:
        quality_boost_pct = st.slider(
            "Product Quality / Loyalty Upgrade (%)",
            0,
            25,
            0,
            1,
            help="Higher quality reduces price sensitivity and lifts organic demand.",
        )
    with s6:
        fixed_cost = st.number_input("Monthly Fixed Overhead (PKR)", min_value=0, value=450000, step=50000)

    # --- ECONOMETRIC & CROSS-ELASTICITY ENGINE ---
    new_p = float(base_p * (1.0 + p_chg / 100.0))
    rival_factor = 1.0 + (rival_reaction_pct / 100.0)
    effective_price_ratio = (new_p / base_p) / (rival_factor ** 0.55) if base_p > 0 else 1.0

    effective_elasticity = min(-0.2, elasticity * (1.0 - quality_boost_pct * 0.012))
    price_demand_factor = effective_price_ratio ** effective_elasticity

    base_mkt_lift = 1.0 + 0.09 * np.sqrt(5.0)
    new_mkt_lift = 1.0 + 0.09 * np.sqrt(float(promo_spend_pct))
    mkt_multiplier = new_mkt_lift / base_mkt_lift
    quality_demand_lift = 1.0 + (quality_boost_pct * 0.008)

    new_v = float(base_v * price_demand_factor * mkt_multiplier * quality_demand_lift)

    base_unit_cost = float(base_p * (var_cost_pct / 100.0))
    new_unit_cost = float(base_unit_cost * (1.0 + quality_boost_pct * 0.004))

    old_mkt_cost = float((base_p * base_v) * 0.05)
    new_mkt_cost = float((new_p * new_v) * (promo_spend_pct / 100.0))

    old_rev = float(base_p * base_v)
    new_rev = float(new_p * new_v)

    old_total_cost = float((base_unit_cost * base_v) + old_mkt_cost + fixed_cost)
    new_total_cost = float((new_unit_cost * new_v) + new_mkt_cost + fixed_cost)

    old_net_profit = float(old_rev - old_total_cost)
    new_net_profit = float(new_rev - new_total_cost)

    old_margin_pct = (old_net_profit / old_rev * 100) if old_rev > 0 else 0.0
    new_margin_pct = (new_net_profit / new_rev * 100) if new_rev > 0 else 0.0

    other_mkt_vol = max(1000.0, total_mkt_vol - base_v)
    new_share_pct = float((new_v / (new_v + other_mkt_vol)) * 100.0)
    share_delta = new_share_pct - base_share

    rev_d = ((new_rev - old_rev) / old_rev * 100) if old_rev else 0.0
    prof_d = ((new_net_profit - old_net_profit) / abs(old_net_profit) * 100) if old_net_profit else 0.0
    vol_d = ((new_v - base_v) / base_v * 100) if base_v else 0.0

    # 6 LIVE EXECUTIVE METRICS
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Simulated Price", f"PKR {new_p:,.0f}", f"{p_chg:+}%")
    m2.metric("Projected Volume", f"{new_v:,.0f}", f"{vol_d:+.1f}%")
    m3.metric("Projected Revenue", f"PKR {new_rev:,.0f}", f"{rev_d:+.1f}%")
    m4.metric("True Net Profit", f"PKR {new_net_profit:,.0f}", f"{prof_d:+.1f}%")
    m5.metric("Net Profit Margin", f"{new_margin_pct:.1f}%", f"{new_margin_pct - old_margin_pct:+.1f} pts")
    m6.metric("Est. Market Share", f"{new_share_pct:.1f}%", f"{share_delta:+.1f}%")

    # --- 2 SUPER-ATTRACTIVE, LIVE SYNCHRONIZED GRAPHS ---
    sweep_pcts = np.arange(-35, 36, 2)
    sweep_prices = base_p * (1.0 + sweep_pcts / 100.0)
    sweep_eff_ratios = (sweep_prices / base_p) / (rival_factor ** 0.55)
    sweep_vols = base_v * (sweep_eff_ratios ** effective_elasticity) * mkt_multiplier * quality_demand_lift
    sweep_revs = sweep_prices * sweep_vols
    sweep_costs = (new_unit_cost * sweep_vols) + (sweep_revs * (promo_spend_pct / 100.0)) + fixed_cost
    sweep_profits = sweep_revs - sweep_costs

    opt_idx = int(np.argmax(sweep_profits))
    opt_price = float(sweep_prices[opt_idx])
    opt_profit = float(sweep_profits[opt_idx])
    opt_pct = int(sweep_pcts[opt_idx])

    g_left, g_right = st.columns(2)

    with g_left:
        fig_opt = go.Figure()
        fig_opt.add_trace(
            go.Scatter(
                x=sweep_prices,
                y=sweep_revs,
                mode="lines",
                name="Gross Revenue",
                line=dict(color="#0EA5E9", width=2.5, dash="dot"),
            )
        )
        fig_opt.add_trace(
            go.Scatter(
                x=sweep_prices,
                y=sweep_costs,
                mode="lines",
                name="Total Cost",
                line=dict(color="#F59E0B", width=2.5, dash="dash"),
            )
        )
        fig_opt.add_trace(
            go.Scatter(
                x=sweep_prices,
                y=sweep_profits,
                mode="lines",
                name="True Net Profit",
                fill="tozeroy",
                fillcolor="rgba(15, 118, 110, 0.14)",
                line=dict(color="#0F766E", width=4),
            )
        )
        fig_opt.add_trace(
            go.Scatter(
                x=[new_p],
                y=[new_net_profit],
                mode="markers+text",
                name="Current Slider",
                text=[f"You: PKR {new_p:,.0f}"],
                textposition="top center",
                marker=dict(color="#EC4899", size=14, line=dict(width=2, color="#FFFFFF")),
            )
        )
        fig_opt.add_trace(
            go.Scatter(
                x=[opt_price],
                y=[opt_profit],
                mode="markers+text",
                name="Optimal Peak",
                text=[f"★ Peak: PKR {opt_price:,.0f}"],
                textposition="bottom center",
                marker=dict(color="#10B981", size=16, symbol="star", line=dict(width=1.5, color="#FFFFFF")),
            )
        )
        fig_opt.add_hline(y=0, line_dash="solid", line_color="#EF4444", line_width=1.5)
        fig_opt.update_layout(
            title=f"1. Live Profit Optimization & Breakeven Curve (Eff. E = {effective_elasticity:.2f})",
            xaxis_title="Simulated Unit Price (PKR)",
            yaxis_title="Monthly Financial Value (PKR)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_chart(fig_opt), use_container_width=True)

    with g_right:
        comp_bars = pd.DataFrame(
            {
                "Category": [
                    "Gross Revenue",
                    "Gross Revenue",
                    "Total Operating Cost",
                    "Total Operating Cost",
                    "True Net Profit",
                    "True Net Profit",
                ],
                "Scenario": [
                    "Current Baseline",
                    "Simulated Strategy",
                    "Current Baseline",
                    "Simulated Strategy",
                    "Current Baseline",
                    "Simulated Strategy",
                ],
                "Amount_PKR": [
                    old_rev,
                    new_rev,
                    old_total_cost,
                    new_total_cost,
                    old_net_profit,
                    new_net_profit,
                ],
            }
        )
        max_bar = max(comp_bars["Amount_PKR"].max(), 1.0)
        fig_comp = px.bar(
            comp_bars,
            x="Category",
            y="Amount_PKR",
            color="Scenario",
            barmode="group",
            text="Amount_PKR",
            title=f"2. Baseline vs. Simulated Financial Impact ({target_b})",
            color_discrete_map={"Current Baseline": "#94A3B8", "Simulated Strategy": "#0F766E"},
        )
        fig_comp.update_traces(
            texttemplate="PKR %{text:,.0f}",
            textposition="outside",
            cliponaxis=False,
        )
        fig_comp.update_yaxes(range=[min(0, comp_bars["Amount_PKR"].min() * 1.15), max_bar * 1.22])
        fig_comp.update_layout(
            xaxis_title="",
            yaxis_title="Amount (PKR)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_chart(fig_comp), use_container_width=True)

    # LIVE P&L TABLE & AI RECOMMENDATION
    contribution_margin = new_p - new_unit_cost - (new_p * (promo_spend_pct / 100.0))
    breakeven_units = (fixed_cost / contribution_margin) if contribution_margin > 0 else float("inf")

    comp_tbl = pd.DataFrame(
        {
            "Financial Metric": [
                "Unit Selling Price (PKR)",
                "Monthly Sales Volume (Units)",
                "Gross Revenue (PKR)",
                "Variable + Quality Cost (PKR)",
                "Marketing & Promo Spend (PKR)",
                "Monthly Fixed Overhead (PKR)",
                "True Net Profit (PKR)",
                "Breakeven Sales Volume (Units)",
            ],
            "Current Baseline": [
                f"{base_p:,.0f}",
                f"{base_v:,.0f}",
                f"{old_rev:,.0f}",
                f"{(base_unit_cost * base_v):,.0f}",
                f"{old_mkt_cost:,.0f}",
                f"{fixed_cost:,.0f}",
                f"{old_net_profit:,.0f}",
                f"{(fixed_cost / max(1.0, (base_p - base_unit_cost - base_p * 0.05))):,.0f}",
            ],
            "Simulated Strategy": [
                f"{new_p:,.0f} ({p_chg:+}%)",
                f"{new_v:,.0f} ({vol_d:+.1f}%)",
                f"{new_rev:,.0f} ({rev_d:+.1f}%)",
                f"{(new_unit_cost * new_v):,.0f}",
                f"{new_mkt_cost:,.0f}",
                f"{fixed_cost:,.0f}",
                f"{new_net_profit:,.0f} ({prof_d:+.1f}%)",
                f"{breakeven_units:,.0f}" if breakeven_units != float("inf") else "Unprofitable Margin",
            ],
        }
    )
    st.markdown("#### 📊 Live Baseline vs. Simulated P&L Breakdown")
    st.dataframe(comp_tbl, use_container_width=True, hide_index=True)

    if new_net_profit >= old_net_profit:
        st.success(
            f"**AI Pricing Recommendation:** Under your current cost and competitor settings, maximum monthly profit (**PKR {opt_profit:,.0f}**) is achieved at **PKR {opt_price:,.0f}** ({opt_pct:+}% vs baseline)."
        )
    else:
        st.warning(
            f"**Margin Alert:** Current settings reduce net profit by **PKR {abs(new_net_profit - old_net_profit):,.0f}**. Adjusting price toward **PKR {opt_price:,.0f}** ({opt_pct:+}%) maximizes profitability."
        )

    rep = (
        f"ADVANCED ECONOMETRIC & GAME-THEORY SIMULATION REPORT\n"
        f"Brand: {target_b} | Effective Elasticity: {effective_elasticity:.2f}\n\n"
        f"Price: PKR {base_p:,.2f} -> PKR {new_p:,.2f} ({p_chg:+}%) | Rival Reaction: {rival_reaction_pct:+}%\n"
        f"Volume: {base_v:,.0f} -> {new_v:,.0f} ({vol_d:+.1f}%) | Market Share: {base_share:.1f}% -> {new_share_pct:.1f}%\n"
        f"Revenue: PKR {old_rev:,.2f} -> PKR {new_rev:,.2f} ({rev_d:+.1f}%)\n"
        f"True Net Profit: PKR {old_net_profit:,.2f} -> PKR {new_net_profit:,.2f} ({prof_d:+.1f}%)\n"
        f"Profit-Maximizing Optimal Price: PKR {opt_price:,.2f} (Max Net Profit: PKR {opt_profit:,.2f})\n"
    )
    st.download_button(
        label="Download Full Simulation Brief (.txt)",
        data=rep.encode("utf-8"),
        file_name=f"{target_b}_advanced_simulation.txt",
        mime="text/plain",
    )
