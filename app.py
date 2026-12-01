"""
TRIPTOASIA DMC - MANAGEMENT & QUOTATION SYSTEM
Streamlit Web Application
Version: 2.0.0
"""

import importlib
import streamlit as st
import os
import database
import models

# Self-heal stale module cache after hot-deploy on Streamlit Cloud
if not hasattr(database, "extract_quotation_vendor_services") or not hasattr(database, "get_duty_sheets"):
    database = importlib.reload(database)
if not hasattr(models, "SIGHTSEEING_PRICING_MODES") or not hasattr(models, "build_destination_stay_details"):
    models = importlib.reload(models)
from views.dashboard import render_dashboard
from views.quotation_builder import render_quotation_builder
from views.quotations_history import render_quotations_history
from views.master_manager import render_master_manager
from views.settings import render_settings
from views.duty_sheet import render_duty_sheet
from views.vendor_communication import render_vendor_communication

# Configure Streamlit Page
st.set_page_config(
    page_title="TriptoAsia DMC • Quotation & Rate Management",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-Contrast Styling
st.markdown("""
    <style>
        /* Main background & base typography */
        .main, .stApp {
            background-color: #f8fafc !important;
            color: #0f172a !important;
        }

        /* ----------------------------------------------------
           1. SIDEBAR HIGH-CONTRAST VISIBILITY FIX
           ---------------------------------------------------- */
        section[data-testid="stSidebar"] {
            background-color: #0b3c5d !important;
        }
        section[data-testid="stSidebar"] * {
            color: #ffffff;
        }

        /* Radio Options Text in Sidebar (Maximum Readability) */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
            background: rgba(255, 255, 255, 0.08) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            border-radius: 8px !important;
            padding: 8px 14px !important;
            margin-bottom: 6px !important;
            cursor: pointer !important;
            transition: all 0.2s ease !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {
            background: rgba(255, 255, 255, 0.18) !important;
            border-color: #d9b310 !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label p,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label span,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label div {
            color: #ffffff !important;
            font-size: 13.5px !important;
            font-weight: 600 !important;
        }
        /* Active / Selected Radio item */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) {
            background: rgba(217, 179, 16, 0.25) !important;
            border: 1.5px solid #d9b310 !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) p,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) span {
            color: #fde047 !important;
            font-weight: 700 !important;
        }
        /* Radio circle color */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] input[type="radio"] {
            accent-color: #d9b310 !important;
        }

        /* ----------------------------------------------------
           2. MAIN AREA INPUTS & COMPONENTS CONTRAST
           ---------------------------------------------------- */
        /* Text inputs, selectboxes, date pickers, number inputs */
        div[data-baseweb="input"] input,
        div[data-baseweb="select"] div,
        div[data-baseweb="base-input"] input {
            background-color: #ffffff !important;
            color: #0f172a !important;
            font-weight: 500 !important;
        }
        div[data-baseweb="select"] span {
            color: #0f172a !important;
        }
        
        /* Buttons */
        .stButton > button {
            border-radius: 6px !important;
            font-weight: 600 !important;
            border: 1px solid #cbd5e1 !important;
            background-color: #ffffff !important;
            color: #0b3c5d !important;
            transition: all 0.15s ease !important;
        }
        .stButton > button:hover {
            border-color: #0b3c5d !important;
            background-color: #f1f5f9 !important;
            color: #0b3c5d !important;
        }
        
        /* Primary button */
        button[kind="primary"] {
            background-color: #0b3c5d !important;
            border-color: #0b3c5d !important;
            color: #ffffff !important;
        }
        button[kind="primary"]:hover {
            background-color: #13537e !important;
            border-color: #13537e !important;
            color: #ffffff !important;
        }

        /* Card container */
        .metric-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 14px 18px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        }

        /* ----------------------------------------------------
           3. MOBILE-FIRST RESPONSIVE ADAPTATIONS (Module 1)
           ---------------------------------------------------- */
        @media (max-width: 768px) {
            .stApp {
                padding: 4px !important;
            }
            .main .block-container {
                padding: 0.8rem 0.4rem 3rem 0.4rem !important;
                max-width: 100% !important;
            }
            /* Touch-friendly buttons and inputs */
            .stButton > button {
                min-height: 42px !important;
                font-size: 13.5px !important;
            }
            /* Smooth overflow handling */
            div[data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
            }
        }
    </style>
""", unsafe_allow_html=True)

def render_login_page():
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.png")
    
    col_l, col_m, col_r = st.columns([1, 1.8, 1])
    with col_m:
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        if os.path.exists(logo_path):
            st.markdown("<div style='text-align: center; margin-bottom: 16px;'>", unsafe_allow_html=True)
            st.image(logo_path, width=280)
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown("""
                <div style='text-align: center; margin-bottom: 20px;'>
                    <div style='font-size: 40px;'>🌴</div>
                    <div style='font-size: 24px; font-weight: 800; color: #0b3c5d;'>TRIPTOASIA DMC</div>
                    <div style='font-size: 13px; color: #64748b; font-weight: 600;'>Thailand Inbound Specialist &bull; DMC Portal</div>
                </div>
            """, unsafe_allow_html=True)

        with st.container():
            st.markdown("""
                <div style="background: #ffffff; border: 1px solid #cbd5e1; border-top: 4px solid #0b3c5d; border-radius: 10px; padding: 24px; box-shadow: 0 4px 16px rgba(0,0,0,0.06); margin-bottom: 16px;">
                    <div style="font-size: 18px; font-weight: 700; color: #0b3c5d; margin-bottom: 4px;">Staff Login</div>
                    <div style="font-size: 12px; color: #64748b; margin-bottom: 18px;">Please enter your credentials to access quotation and reservation tools.</div>
            """, unsafe_allow_html=True)

            username_input = st.text_input("Username", key="login_username", placeholder="e.g. admin or sales")
            password_input = st.text_input("Password", type="password", key="login_password", placeholder="Enter password")
            remember_me = st.checkbox("Keep me signed in on this device", value=True)

            st.markdown("</div>", unsafe_allow_html=True)

            if st.button("🔐 Sign In to DMC Portal", type="primary", use_container_width=True, key="btn_signin"):
                if username_input and password_input:
                    user = database.authenticate_user(username_input, password_input)
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.success(f"Welcome back, {user['employee_name']}!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid username, password, or account inactive.")
                else:
                    st.warning("Please provide both username and password.")

            # Quick Role Switch for instant verification
            st.markdown("<div style='margin-top: 24px; border-top: 1px solid #e2e8f0; padding-top: 16px;'></div>", unsafe_allow_html=True)
            st.caption("⚡ **Demo Fast Login (Role Testing):**")
            dcol1, dcol2 = st.columns(2)
            with dcol1:
                if st.button("👑 Super Admin (Director)", use_container_width=True, key="demo_admin"):
                    user = database.authenticate_user("admin", "Admin@2026!")
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
                if st.button("💼 Sales Exec (Rajesh)", use_container_width=True, key="demo_sales"):
                    user = database.authenticate_user("sales", "Sales@2026!")
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
            with dcol2:
                if st.button("💳 Accounts (Pooja)", use_container_width=True, key="demo_acc"):
                    user = database.authenticate_user("accounts", "Accounts@2026!")
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
                if st.button("🎫 Reservation Staff", use_container_width=True, key="demo_res"):
                    user = database.authenticate_user("reservation", "Reserv@2026!")
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()

def main():
    # Ensure database is healthy at startup
    try:
        database.init_db()
    except Exception as dbe:
        print(f"[app.py] Startup database init notice: {dbe}")

    # Check Authentication State (Module 2)
    if not st.session_state.get("authenticated", False):
        render_login_page()
        return

    current_user = st.session_state.get("user", {})
    user_role = current_user.get("role", "Sales Executive")

    # Sidebar Logo & Branding
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.png")
    if os.path.exists(logo_path):
        st.sidebar.markdown("""
            <div style="background: #ffffff; border-radius: 8px; padding: 12px 14px; text-align: center; margin-bottom: 12px; box-shadow: 0 2px 6px rgba(0,0,0,0.15);">
        """, unsafe_allow_html=True)
        st.sidebar.image(logo_path, use_container_width=True)
        st.sidebar.markdown("""
                <div style="font-size: 10px; font-weight: 700; color: #0b3c5d; letter-spacing: 0.5px; margin-top: 4px; text-transform: uppercase;">
                    Thailand Inbound Specialist
                </div>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.sidebar.markdown("""
            <div style="text-align: center; padding: 10px 0 16px 0;">
                <div style="font-size: 26px;">🌴</div>
                <div style="font-size: 18px; font-weight: 800; color: #ffffff; letter-spacing: 0.5px;">TRIPTOASIA DMC</div>
                <div style="font-size: 10px; font-weight: 700; color: #d9b310; text-transform: uppercase;">Thailand Inbound Specialist</div>
            </div>
        """, unsafe_allow_html=True)

    # User Profile & Logout Widget
    role_colors = {
        "Super Admin": "#dc2626",
        "Admin": "#ea580c",
        "Sales Manager": "#0284c7",
        "Sales Executive": "#059669",
        "Reservation Staff": "#7c3aed",
        "Accounts": "#d97706"
    }
    rc = role_colors.get(user_role, "#059669")
    st.sidebar.markdown(f"""
        <div style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; padding: 10px 14px; margin-bottom: 12px;">
            <div style="font-size: 10px; color: #cbd5e1; text-transform: uppercase; font-weight: 600;">Signed In As</div>
            <div style="font-size: 14px; font-weight: 700; color: #ffffff;">{current_user.get('employee_name', 'Staff Member')}</div>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                <span style="background: {rc}; color: #ffffff; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 10px;">{user_role}</span>
                <span style="font-size: 11px; color: #e2e8f0;">@{current_user.get('username', 'user')}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if st.sidebar.button("🚪 Sign Out", use_container_width=True, key="btn_logout"):
        st.session_state["authenticated"] = False
        st.session_state["user"] = None
        st.rerun()

    st.sidebar.markdown("---")
    
    # Role-Based Navigation Options (RBAC)
    if user_role in ["Super Admin", "Admin"]:
        menu_options = [
            "📊 Executive Dashboard",
            "📝 Create Quotation",
            "📋 Quotations & Bookings",
            "💬 Operations: Vendor Communication",
            "🗓️ Operations: Duty Sheet & Vendors",
            "🗂️ 10 Master Sheets & Rates",
            "⚙️ Settings & Bank Details"
        ]
    elif user_role in ["Sales Manager", "Sales Executive"]:
        menu_options = [
            "📊 Executive Dashboard",
            "📝 Create Quotation",
            "📋 Quotations & Bookings",
            "💬 Operations: Vendor Communication",
            "🗓️ Operations: Duty Sheet & Vendors",
            "🗂️ 10 Master Sheets & Rates"
        ]
    elif user_role == "Accounts":
        menu_options = [
            "📊 Executive Dashboard",
            "📋 Quotations & Bookings",
            "⚙️ Settings & Bank Details"
        ]
    elif user_role == "Reservation Staff":
        menu_options = [
            "💬 Operations: Vendor Communication",
            "🗓️ Operations: Duty Sheet & Vendors",
            "📋 Quotations & Bookings",
            "🗂️ 10 Master Sheets & Rates"
        ]
    else:
        menu_options = [
            "📝 Create Quotation",
            "📋 Quotations & Bookings",
            "💬 Operations: Vendor Communication",
            "🗓️ Operations: Duty Sheet & Vendors"
        ]
    
    if "active_nav_page" not in st.session_state:
        st.session_state["active_nav_page"] = menu_options[0] if menu_options else "📝 Create Quotation"

    if "nav_redirect" in st.session_state and st.session_state["nav_redirect"]:
        redirect_target = st.session_state.pop("nav_redirect")
        if redirect_target in menu_options:
            st.session_state["active_nav_page"] = redirect_target
            st.session_state["app_main_nav_radio"] = redirect_target

    if "main_nav_page" in st.session_state:
        legacy_target = st.session_state.pop("main_nav_page")
        if legacy_target in menu_options:
            st.session_state["active_nav_page"] = legacy_target
            st.session_state["app_main_nav_radio"] = legacy_target

    if st.session_state["active_nav_page"] not in menu_options:
        st.session_state["active_nav_page"] = menu_options[0] if menu_options else "📝 Create Quotation"

    def sync_nav_selection():
        st.session_state["active_nav_page"] = st.session_state.get("app_main_nav_radio", menu_options[0])

    nav_idx = menu_options.index(st.session_state["active_nav_page"]) if st.session_state["active_nav_page"] in menu_options else 0
    selected_page = st.sidebar.radio(
        "Navigation Menu",
        menu_options,
        index=nav_idx,
        key="app_main_nav_radio",
        on_change=sync_nav_selection
    )
    st.session_state["active_nav_page"] = selected_page
    
    st.sidebar.markdown("---")
    
    # Sidebar Info Card
    st.sidebar.markdown("""
        <div style="background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.22); border-radius: 8px; padding: 12px; font-size: 11.5px; color: #ffffff;">
            <div style="font-weight: 700; color: #fde047; margin-bottom: 5px; font-size: 11px;">4 PRICING METHODS ACTIVE:</div>
            <div style="margin-bottom: 2px;">&bull; <b>Hotel:</b> Per Room / Night</div>
            <div style="margin-bottom: 2px;">&bull; <b>Transfer:</b> Per Vehicle (Ceil Pax)</div>
            <div style="margin-bottom: 2px;">&bull; <b>Tour (Pax):</b> Adult/Child/Infant</div>
            <div>&bull; <b>Tour (Veh):</b> Charter Boat/Van</div>
        </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("""
        <div style="font-size: 11px; color: #cbd5e1; text-align: center; margin-top: 25px;">
            <b style="color: #ffffff;">TriptoAsia Co., Ltd.</b> &bull; Pattaya, Thailand<br>
            Version 2.0.0 &bull; Local & Web Deployment
        </div>
    """, unsafe_allow_html=True)

    # Route to Selected View
    if selected_page == "📊 Executive Dashboard":
        render_dashboard()
    elif selected_page == "📝 Create Quotation":
        render_quotation_builder()
    elif selected_page == "📋 Quotations & Bookings":
        render_quotations_history()
    elif selected_page == "💬 Operations: Vendor Communication":
        render_vendor_communication()
    elif selected_page == "🗓️ Operations: Duty Sheet & Vendors":
        render_duty_sheet()
    elif selected_page == "🗂️ 10 Master Sheets & Rates":
        render_master_manager()
    elif selected_page == "⚙️ Settings & Bank Details":
        render_settings()

if __name__ == "__main__":
    main()
