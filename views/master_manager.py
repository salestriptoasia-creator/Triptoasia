"""
TRIPTOASIA DMC - MASTER DATA MANAGER & EXCEL EXPORT/IMPORT
File: views/master_manager.py
Provides full CRUD (View, Add, Edit, Delete) across all 10 DMC Master Sheets.
"""

import streamlit as st
import pandas as pd
import io
import re
from datetime import datetime
import database

MASTERS_META = [
    {
        "table": "destination_master",
        "name": "01_DESTINATION_MASTER",
        "title": "Destinations & City Gateways",
        "pk_col": "destination_id",
        "label_col": "destination_name",
        "id_prefix": "DST",
        "fields": [
            {"key": "destination_id", "label": "Destination ID", "type": "id"},
            {"key": "destination_name", "label": "Destination / City Name", "type": "text", "required": True},
            {"key": "country", "label": "Country", "type": "text", "default": "Thailand"},
            {"key": "airport_code", "label": "Airport Code (IATA)", "type": "text"},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"},
            {"key": "remarks", "label": "Remarks / Gateway Info", "type": "textarea"}
        ]
    },
    {
        "table": "supplier_master",
        "name": "02_SUPPLIER_MASTER",
        "title": "Vendors & Suppliers Master (WhatsApp Ready)",
        "pk_col": "supplier_id",
        "label_col": "supplier_name",
        "id_prefix": "SUP",
        "fields": [
            {"key": "supplier_id", "label": "Vendor / Supplier ID", "type": "id"},
            {"key": "supplier_name", "label": "Vendor / Supplier Name", "type": "text", "required": True},
            {"key": "service_type", "label": "Vendor Category", "type": "select", "options": ["Hotels", "Transfers & Vehicles", "Sightseeing & Boats", "Sightseeing", "Transfers & Boats", "Tour Guides", "Extra Services", "General Supplier"], "default": "Hotels"},
            {"key": "contact_person", "label": "Contact Person", "type": "text"},
            {"key": "phone", "label": "Mobile Number", "type": "text"},
            {"key": "whatsapp_number", "label": "WhatsApp Number (with Country Code, e.g. +66...)", "type": "text"},
            {"key": "email", "label": "Email", "type": "text"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok & Pattaya"},
            {"key": "preferred_language", "label": "Preferred Language", "type": "select", "options": ["English", "Thai", "Hindi", "Mandarin", "Arabic"], "default": "English"},
            {"key": "payment_terms", "label": "Payment Terms", "type": "select", "options": ["Advance Deposit", "Credit 7 Days", "Credit 15 Days", "Credit 30 Days", "Weekly Settlement", "Advance Voucher"], "default": "Advance Deposit"},
            {"key": "bank_details", "label": "Bank Details", "type": "textarea"},
            {"key": "remarks", "label": "Remarks", "type": "textarea"},
            {"key": "is_global", "label": "Global Service (All Destinations)", "type": "bool", "default": 0},
            {"key": "status", "label": "Vendor Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "vehicle_master",
        "name": "03_VEHICLE_MASTER",
        "title": "Vehicles & Capacity Master",
        "pk_col": "vehicle_id",
        "label_col": "vehicle_name",
        "id_prefix": "VEH",
        "fields": [
            {"key": "vehicle_id", "label": "Vehicle ID", "type": "id"},
            {"key": "vehicle_name", "label": "Vehicle Model / Name", "type": "text", "required": True},
            {"key": "vehicle_category", "label": "Vehicle Category", "type": "select", "options": ["Sedan", "SUV", "MPV", "Van", "Commuter", "Minibus", "Mini Bus", "Coach", "Luxury Coach"], "default": "Van"},
            {"key": "seating_capacity", "label": "Seating Capacity (Seats)", "type": "number", "default": 10, "admin_capacity": True},
            {"key": "recommended_passenger_capacity", "label": "Recommended Passenger Capacity (w/ Luggage)", "type": "number", "default": 8, "admin_capacity": True},
            {"key": "max_passenger_capacity", "label": "Maximum Passenger Capacity", "type": "number", "default": 10, "admin_capacity": True},
            {"key": "luggage_capacity", "label": "Luggage Capacity (Bags)", "type": "number", "default": 8, "admin_capacity": True},
            {"key": "country", "label": "Country", "type": "text", "default": "Thailand"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok"},
            {"key": "is_global", "label": "Global Fleet (All Destinations)", "type": "bool", "default": 0},
            {"key": "air_conditioning", "label": "Air Conditioning", "type": "select", "options": ["Yes", "No"], "default": "Yes"},
            {"key": "supplier", "label": "Supplier / Fleet Partner", "type": "text", "default": "ABC Transport"},
            {"key": "status", "label": "Vehicle Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"},
            {"key": "remarks", "label": "Remarks", "type": "textarea"}
        ]
    },
    {
        "table": "hotel_rate_master",
        "name": "04_HOTEL_RATE_MASTER",
        "title": "Hotels & Room Contract Rates",
        "pk_col": "hotel_id",
        "label_col": "hotel_name",
        "id_prefix": "HTL",
        "fields": [
            {"key": "hotel_id", "label": "Hotel ID", "type": "id"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok", "required": True},
            {"key": "hotel_name", "label": "Hotel Name", "type": "text", "required": True},
            {"key": "star_category", "label": "Star Rating", "type": "select", "options": ["3 Star", "4 Star", "5 Star", "Luxury", "Boutique", "Resort"], "default": "4 Star"},
            {"key": "room_type", "label": "Room Category", "type": "select", "options": ["Standard", "Superior", "Deluxe", "Executive", "Suite", "Family Room", "Pool Villa"], "default": "Deluxe"},
            {"key": "meal_plan", "label": "Meal Plan", "type": "select", "options": ["Room Only", "Breakfast", "Half Board", "Full Board", "All Inclusive"], "default": "Breakfast"},
            {"key": "occupancy", "label": "Standard Occupancy", "type": "text", "default": "2 Adults"},
            {"key": "extra_bed_rate", "label": "Extra Bed Rate", "type": "number", "default": 1000.0},
            {"key": "child_rate", "label": "Child Rate (No Bed)", "type": "number", "default": 500.0},
            {"key": "room_rate", "label": "Room Rate / Night (Net)", "type": "number", "default": 2500.0, "required": True},
            {"key": "currency", "label": "Currency", "type": "select", "options": ["THB", "USD", "INR", "EUR"], "default": "THB"},
            {"key": "supplier", "label": "Supplier / Contract Source", "type": "text", "default": "Hotel Direct"},
            {"key": "valid_from", "label": "Valid From (DD-MM-YYYY)", "type": "text", "default": "01-01-2026"},
            {"key": "valid_to", "label": "Valid To (DD-MM-YYYY)", "type": "text", "default": "31-12-2026"},
            {"key": "is_global", "label": "Global (Show in All Destinations)", "type": "bool", "default": 0},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "transfer_rate_master",
        "name": "05_TRANSFER_RATE_MASTER",
        "title": "Transfers & Vehicle Routes",
        "pk_col": "transfer_id",
        "label_col": "pickup_location",
        "id_prefix": "TRF",
        "fields": [
            {"key": "transfer_id", "label": "Transfer ID", "type": "id"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok", "required": True},
            {"key": "pickup_location", "label": "Pickup Location", "type": "text", "required": True},
            {"key": "drop_location", "label": "Drop Location", "type": "text", "required": True},
            {"key": "transfer_type", "label": "Transfer Type", "type": "select", "options": ["Private", "SIC"], "default": "Private"},
            {"key": "vehicle_name", "label": "Vehicle Name", "type": "vehicle_select", "default": "Toyota Commuter"},
            {"key": "vehicle_capacity", "label": "Vehicle Capacity (Pax)", "type": "number", "default": 10},
            {"key": "rate_per_vehicle", "label": "Rate per Vehicle (Net)", "type": "number", "default": 2500.0, "required": True},
            {"key": "currency", "label": "Currency", "type": "select", "options": ["THB", "USD", "INR", "EUR"], "default": "THB"},
            {"key": "supplier", "label": "Supplier / Fleet Partner", "type": "text", "default": "ABC Transport"},
            {"key": "valid_from", "label": "Valid From (DD-MM-YYYY)", "type": "text", "default": "01-01-2026"},
            {"key": "valid_to", "label": "Valid To (DD-MM-YYYY)", "type": "text", "default": "31-12-2026"},
            {"key": "is_global", "label": "Global / Inter-City Service", "type": "bool", "default": 0},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "sightseeing_rate_master",
        "name": "06_SIGHTSEEING_RATE_MASTER",
        "title": "Sightseeing Attractions & Tours",
        "pk_col": "sightseeing_id",
        "label_col": "attraction_name",
        "id_prefix": "SGT",
        "fields": [
            {"key": "sightseeing_id", "label": "Sightseeing ID", "type": "id"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Pattaya", "required": True},
            {"key": "attraction_name", "label": "Attraction / Tour Name", "type": "text", "required": True},
            {"key": "ticket_category", "label": "Ticket Category", "type": "select", "options": ["Standard", "Premium", "VIP", "Private Tour", "SIC Tour"], "default": "Standard"},
            {"key": "rate_basis", "label": "Pricing Mode / Rate Basis", "type": "select", "options": ["Per Person – SIC", "Private Vehicle", "Combined Pricing", "Ticket Only", "Vehicle Only", "Per Person", "Per Vehicle"], "default": "Per Person – SIC"},
            {"key": "vehicle_category", "label": "Vehicle Category (if applicable)", "type": "select", "options": ["", "Sedan", "SUV", "MPV", "Van", "Commuter", "Minibus", "Coach"], "default": ""},
            {"key": "vehicle_name", "label": "Vehicle Name (if applicable)", "type": "vehicle_select_optional", "default": "-- None / Tour Ticket Only --"},
            {"key": "adult_rate", "label": "Adult Rate", "type": "number", "default": 800.0},
            {"key": "child_rate", "label": "Child Rate", "type": "number", "default": 400.0},
            {"key": "infant_rate", "label": "Infant Rate", "type": "number", "default": 0.0},
            {"key": "vehicle_rate", "label": "Vehicle Rate", "type": "number", "default": 0.0},
            {"key": "default_start_time", "label": "Default Start Time (HH:MM)", "type": "text", "default": "09:00"},
            {"key": "default_end_time", "label": "Default End Time (HH:MM)", "type": "text", "default": "14:00"},
            {"key": "service_description", "label": "Custom Service Description (Optional)", "type": "text", "default": ""},
            {"key": "supplier", "label": "Supplier / Operator", "type": "text", "default": "Coral Marine"},
            {"key": "currency", "label": "Currency", "type": "select", "options": ["THB", "USD", "INR", "EUR"], "default": "THB"},
            {"key": "valid_from", "label": "Valid From (DD-MM-YYYY)", "type": "text", "default": "01-01-2026"},
            {"key": "valid_to", "label": "Valid To (DD-MM-YYYY)", "type": "text", "default": "31-12-2026"},
            {"key": "inclusions", "label": "Inclusions", "type": "text", "default": "Transfer, Admission"},
            {"key": "exclusions", "label": "Exclusions", "type": "text", "default": "Personal Expenses"},
            {"key": "is_global", "label": "Global Service (All Destinations)", "type": "bool", "default": 0},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "guide_rate_master",
        "name": "07_GUIDE_RATE_MASTER",
        "title": "Tour Guides & Language Rates",
        "pk_col": "guide_id",
        "label_col": "language",
        "id_prefix": "GDE",
        "fields": [
            {"key": "guide_id", "label": "Guide ID", "type": "id"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok", "required": True},
            {"key": "language", "label": "Language Spoken", "type": "select", "options": ["English", "Hindi", "Mandarin", "Spanish", "Russian", "Arabic", "German", "Thai"], "default": "English"},
            {"key": "service_type", "label": "Service Type", "type": "select", "options": ["City Tour", "Full Day Excursion", "VIP Escort", "Airport Meet & Greet"], "default": "City Tour"},
            {"key": "full_day_rate", "label": "Full Day Rate (Net)", "type": "number", "default": 2500.0},
            {"key": "half_day_rate", "label": "Half Day Rate (Net)", "type": "number", "default": 1500.0},
            {"key": "currency", "label": "Currency", "type": "select", "options": ["THB", "USD", "INR", "EUR"], "default": "THB"},
            {"key": "supplier", "label": "Guide Agency / Direct", "type": "text", "default": "Thai Guide Association"},
            {"key": "is_global", "label": "Global Service (All Destinations)", "type": "bool", "default": 0},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "extra_service_master",
        "name": "08_EXTRA_SERVICE_MASTER",
        "title": "Extra Services & Fast Track",
        "pk_col": "service_id",
        "label_col": "service_name",
        "id_prefix": "SRV",
        "fields": [
            {"key": "service_id", "label": "Service ID", "type": "id"},
            {"key": "destination", "label": "Destination", "type": "text", "default": "Bangkok", "required": True},
            {"key": "service_name", "label": "Service Name", "type": "text", "required": True},
            {"key": "category", "label": "Category", "type": "select", "options": ["Airport VIP Fast Track", "SIM Card", "Travel Insurance", "Meal Coupon", "Luggage Delivery"], "default": "Airport VIP Fast Track"},
            {"key": "rate_basis", "label": "Rate Basis", "type": "select", "options": ["Per Person", "Per Service", "Per Day"], "default": "Per Person"},
            {"key": "net_rate", "label": "Net Rate", "type": "number", "default": 1200.0},
            {"key": "currency", "label": "Currency", "type": "select", "options": ["THB", "USD", "INR", "EUR"], "default": "THB"},
            {"key": "supplier", "label": "Supplier / Vendor", "type": "text", "default": "Airport Fast Track Service"},
            {"key": "is_global", "label": "Global Service (All Destinations)", "type": "bool", "default": 0},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "agent_markup_master",
        "name": "10_AGENT_MARKUP_MASTER",
        "title": "Agent Profiles & Markup Policy",
        "pk_col": "agent_id",
        "label_col": "company_name",
        "id_prefix": "AGT",
        "fields": [
            {"key": "agent_id", "label": "Agent ID", "type": "id"},
            {"key": "company_name", "label": "Agency / Company Name", "type": "text", "required": True},
            {"key": "contact_person", "label": "Contact Person", "type": "text"},
            {"key": "city", "label": "City", "type": "text", "default": "Mumbai"},
            {"key": "country", "label": "Country", "type": "text", "default": "India"},
            {"key": "phone", "label": "Phone / Mobile", "type": "text"},
            {"key": "email", "label": "Email", "type": "text"},
            {"key": "default_currency", "label": "Billing Currency", "type": "select", "options": ["THB", "INR", "USD", "EUR"], "default": "THB"},
            {"key": "default_markup_percent", "label": "Default Markup (%)", "type": "number", "default": 20.0},
            {"key": "fixed_markup", "label": "Fixed Markup Amount", "type": "number", "default": 0.0},
            {"key": "credit_limit", "label": "Credit Limit", "type": "number", "default": 0.0},
            {"key": "payment_terms", "label": "Payment Terms", "type": "select", "options": ["Advance", "Credit 7 Days", "Credit 15 Days", "Credit 30 Days"], "default": "Advance"},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    },
    {
        "table": "lead_passenger_master",
        "name": "11_LEAD_PASSENGER_MASTER",
        "title": "Lead Passenger & Client Master",
        "pk_col": "passenger_id",
        "label_col": "passenger_name",
        "id_prefix": "PAX",
        "fields": [
            {"key": "passenger_id", "label": "Passenger ID", "type": "id"},
            {"key": "passenger_name", "label": "Lead Passenger Name", "type": "text", "required": True},
            {"key": "mobile_number", "label": "Mobile Number", "type": "text"},
            {"key": "whatsapp_number", "label": "WhatsApp Number", "type": "text"},
            {"key": "email", "label": "Email Address", "type": "text"},
            {"key": "nationality", "label": "Nationality", "type": "text", "default": "Indian"},
            {"key": "country", "label": "Country", "type": "text", "default": "India"},
            {"key": "city", "label": "City", "type": "text", "default": "New Delhi"},
            {"key": "passport_number", "label": "Passport Number", "type": "text"},
            {"key": "remarks", "label": "Remarks / Preferences", "type": "textarea"},
            {"key": "status", "label": "Status", "type": "select", "options": ["Active", "Inactive"], "default": "Active"}
        ]
    }
]

def get_next_id(table_name, pk_col, prefix):
    """Calculates next sequential primary key ID."""
    records = database.get_master_data(table_name)
    max_num = 0
    for r in records:
        val = str(r.get(pk_col, ""))
        m = re.search(r"(\d+)$", val)
        if m:
            n = int(m.group(1))
            if n > max_num:
                max_num = n
    return f"{prefix}{max_num + 1:04d}"

@st.dialog("✏️ Edit Master Record")
def dialog_quick_edit_record(cur_meta, record):
    table_name = cur_meta["table"]
    pk_col = cur_meta["pk_col"]
    pk_val = str(record.get(pk_col, ""))
    user_role = (st.session_state.get("user") or {}).get("role", "Sales Executive")
    can_edit_capacity = user_role in ("Super Admin", "Admin", "Sales Manager")
    st.write(f"Editing **{cur_meta['name']}** &bull; ID: `{pk_val}`")
    if table_name == "vehicle_master" and not can_edit_capacity:
        st.info("ℹ️ Only authorised Administrators / Managers can modify vehicle seating capacities.")

    edit_data = {}
    f_cols = st.columns(2)
    for idx, f in enumerate(cur_meta["fields"]):
        col_target = f_cols[idx % 2]
        with col_target:
            f_key = f["key"]
            f_label = f["label"]
            f_type = f["type"]
            cur_val = record.get(f_key, "")
            is_cap_locked = bool(f.get("admin_capacity")) and not can_edit_capacity

            if f_type == "id":
                st.text_input(f"{f_label} (Primary Key)", value=str(cur_val), disabled=True, key=f"d_edit_ro_{f_key}")
                edit_data[f_key] = cur_val
            elif f_type == "text":
                edit_data[f_key] = st.text_input(f_label, value=str(cur_val) if cur_val is not None else "", key=f"d_edit_{f_key}")
            elif f_type == "textarea":
                edit_data[f_key] = st.text_area(f_label, value=str(cur_val) if cur_val is not None else "", key=f"d_edit_{f_key}")
            elif f_type == "number":
                num_v = float(cur_val) if cur_val not in (None, "") else float(f.get("default", 0.0))
                edit_data[f_key] = st.number_input(f_label, value=num_v, disabled=is_cap_locked, key=f"d_edit_{f_key}")
            elif f_type == "bool":
                edit_data[f_key] = 1 if st.checkbox(f_label, value=bool(cur_val), key=f"d_edit_{f_key}") else 0
            elif f_type == "select":
                opts = list(f.get("options", []))
                cur_str = str(cur_val or "")
                if cur_str and cur_str not in opts:
                    opts = opts + [cur_str]
                s_idx = opts.index(cur_str) if cur_str in opts else 0
                edit_data[f_key] = st.selectbox(f_label, opts, index=s_idx, key=f"d_edit_{f_key}")
            elif f_type in ["vehicle_select", "vehicle_select_optional"]:
                veh_list = database.get_master_data("vehicle_master")
                v_options = list(dict.fromkeys([v["vehicle_name"] for v in veh_list if v.get("vehicle_name")]))
                if f_type == "vehicle_select_optional":
                    v_options = ["-- None / Tour Ticket Only --"] + v_options
                cur_v = str(cur_val or "")
                if not cur_v and f_type == "vehicle_select_optional":
                    cur_v = "-- None / Tour Ticket Only --"
                if cur_v and cur_v not in v_options:
                    v_options = [cur_v] + v_options
                s_idx = v_options.index(cur_v) if cur_v in v_options else 0
                edit_data[f_key] = st.selectbox(f_label, v_options, index=s_idx, key=f"d_edit_{f_key}")

    st.markdown("---")
    if st.button("💾 Save Changes", type="primary", use_container_width=True, key="btn_save_dialog_master"):
        if "vehicle_name" in edit_data:
            sel_v = edit_data.get("vehicle_name", "")
            if sel_v and sel_v != "-- None / Tour Ticket Only --":
                veh_list = database.get_master_data("vehicle_master")
                matched_v = next((v for v in veh_list if v.get("vehicle_name") == sel_v), None)
                if matched_v:
                    edit_data["vehicle_id"] = matched_v["vehicle_id"]
                    if table_name == "transfer_rate_master":
                        edit_data["vehicle_capacity"] = matched_v.get("recommended_passenger_capacity") or matched_v.get("seating_capacity", 10)
            else:
                edit_data["vehicle_name"] = ""
                edit_data["vehicle_id"] = ""
        if table_name == "sightseeing_rate_master":
            edit_data["pricing_mode"] = edit_data.get("rate_basis", "Per Person – SIC")
        database.update_master_record(table_name, pk_col, pk_val, edit_data)
        st.success(f"Record {pk_val} updated successfully!")
        st.rerun()

def render_master_manager():
    st.markdown("""
        <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 16px 20px; border-radius: 8px; color: white; margin-bottom: 16px;">
            <div style="font-size: 20px; font-weight: 700;">🗂️ DMC Master Rates & Catalogs</div>
            <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Comprehensive View, Add, Edit & Delete Operations Across All Masters</div>
        </div>
    """, unsafe_allow_html=True)
    
    top_col1, top_col2 = st.columns([2.5, 1.5])
    
    with top_col1:
        master_options = [f"{m['name']} — {m['title']}" for m in MASTERS_META]
        sel_idx = st.selectbox("Select Master Sheet to Manage", range(len(master_options)), format_func=lambda x: master_options[x])
        cur_meta = MASTERS_META[sel_idx]
        
    with top_col2:
        st.write("")
        st.write("")
        # 1-Click Excel Export of ALL Masters
        excel_buffer = export_all_masters_to_excel()
        st.download_button(
            label="📊 Export All 10 Masters to Excel (.xlsx)",
            data=excel_buffer,
            file_name="TriptoAsia_DMC_10_Masters.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    # Fetch current records
    table_name = cur_meta["table"]
    pk_col = cur_meta["pk_col"]
    label_col = cur_meta["label_col"]
    records = database.get_master_data(table_name)
    df = pd.DataFrame(records)
    
    # Replace vehicle_id with vehicle_name in displayed DataFrame for transfers & sightseeing
    if table_name in ["transfer_rate_master", "sightseeing_rate_master"] and not df.empty:
        veh_master = database.get_master_data("vehicle_master")
        v_map = {v["vehicle_id"]: v["vehicle_name"] for v in veh_master}
        if "vehicle_name" not in df.columns:
            df["vehicle_name"] = ""
        df["vehicle_name"] = df["vehicle_name"].fillna("")
        for idx_r, r_v in df.iterrows():
            if not df.at[idx_r, "vehicle_name"] and r_v.get("vehicle_id"):
                df.at[idx_r, "vehicle_name"] = v_map.get(r_v["vehicle_id"], r_v["vehicle_id"])
        
        # Position vehicle_name exactly where vehicle_id was, removing raw vehicle_id
        cols = list(df.columns)
        if "vehicle_id" in cols:
            v_idx = cols.index("vehicle_id")
            cols.remove("vehicle_id")
            if "vehicle_name" in cols:
                cols.remove("vehicle_name")
            cols.insert(v_idx, "vehicle_name")
            df = df[cols]
    
    # 5 TABS: View, Add, Edit, Delete, Bulk Sync
    tab_view, tab_add, tab_edit, tab_del, tab_bulk = st.tabs([
        f"📋 View Records ({len(df)})",
        "➕ Add New Record",
        "✏️ Edit Record",
        "🗑️ Delete Record",
        "📤 Bulk Excel/CSV Sync"
    ])
    
    # =========================================================================
    # TAB 1: VIEW & SEARCH
    # =========================================================================
    with tab_view:
        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("Total Records", len(df))
        with m2:
            active_cnt = len(df[df["status"] == "Active"]) if not df.empty and "status" in df.columns else len(df)
            st.metric("Active Records", active_cnt)
        with m3:
            inactive_cnt = len(df[df["status"] == "Inactive"]) if not df.empty and "status" in df.columns else 0
            st.metric("Inactive Records", inactive_cnt)
            
        st.markdown("---")
        
        if not df.empty:
            sc1, sc2 = st.columns([3, 1])
            with sc1:
                s_query = st.text_input(f"Filter records in {cur_meta['name']}", placeholder="Search by name, ID, destination, or supplier...")
            with sc2:
                # CSV Export for this master
                csv_bytes = df.to_csv(index=False).encode('utf-8')
                st.write("")
                st.download_button(
                    label="⬇️ Download CSV",
                    data=csv_bytes,
                    file_name=f"{cur_meta['name']}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
                
            if s_query:
                filtered_df = df[df.astype(str).apply(lambda row: row.str.contains(s_query, case=False).any(), axis=1)]
            else:
                filtered_df = df
                
            st.caption("💡 *Click any row in the table below to select, edit, or delete it.*")
            selection = st.dataframe(
                filtered_df,
                use_container_width=True,
                height=380,
                on_select="rerun",
                selection_mode="single-row",
                key=f"df_master_{cur_meta['name']}"
            )
            
            clicked_rows = []
            if hasattr(selection, "selection") and hasattr(selection.selection, "rows"):
                clicked_rows = selection.selection.rows
            elif isinstance(selection, dict) and "selection" in selection and "rows" in selection["selection"]:
                clicked_rows = selection["selection"]["rows"]
                
            if clicked_rows and 0 <= clicked_rows[0] < len(filtered_df):
                sel_row = filtered_df.iloc[clicked_rows[0]].to_dict()
                sel_pk = sel_row.get(pk_col)
                st.markdown(f"""
                    <div style="background: #e0f2fe; border: 1px solid #7dd3fc; border-radius: 8px; padding: 10px 16px; margin: 10px 0;">
                        <span style="color:#0369a1; font-weight:700;">Selected Record:</span> <code>{sel_pk}</code> &bull; <i>{sel_row.get(label_col, '')}</i>
                    </div>
                """, unsafe_allow_html=True)
                act_c1, act_c2 = st.columns([1, 1])
                with act_c1:
                    if st.button(f"✏️ Quick Edit '{sel_pk}'", key=f"btn_edit_row_{sel_pk}", type="primary", use_container_width=True):
                        dialog_quick_edit_record(cur_meta, sel_row)
                with act_c2:
                    if st.button(f"🗑️ Delete Record '{sel_pk}'", key=f"btn_del_row_{sel_pk}", use_container_width=True):
                        database.delete_master_record(table_name, pk_col, sel_pk)
                        st.success(f"Record {sel_pk} deleted.")
                        st.rerun()
        else:
            st.info(f"No records currently exist in {cur_meta['name']}. Use the '➕ Add New Record' tab to create one!")

    # =========================================================================
    # TAB 2: ADD NEW RECORD
    # =========================================================================
    with tab_add:
        st.markdown(f"#### ➕ Create New Record in `{cur_meta['name']}`")
        st.caption(f"Add a new rate or catalog entry into `{cur_meta['title']}`.")
        
        next_suggested_id = get_next_id(table_name, pk_col, cur_meta["id_prefix"])
        new_record_data = {}
        
        # Two-column dynamic form
        f_cols = st.columns(2)
        for idx, f in enumerate(cur_meta["fields"]):
            col_target = f_cols[idx % 2]
            with col_target:
                f_key = f["key"]
                f_label = f["label"]
                f_type = f["type"]
                
                if f_type == "id":
                    new_record_data[f_key] = st.text_input(
                        f"{f_label} (Primary Key)",
                        value=next_suggested_id,
                        key=f"add_{table_name}_{f_key}"
                    )
                elif f_type == "text":
                    def_val = f.get("default", "")
                    new_record_data[f_key] = st.text_input(
                        f_label,
                        value=def_val,
                        key=f"add_{table_name}_{f_key}"
                    )
                elif f_type == "textarea":
                    def_val = f.get("default", "")
                    new_record_data[f_key] = st.text_area(
                        f_label,
                        value=def_val,
                        key=f"add_{table_name}_{f_key}",
                        height=68
                    )
                elif f_type == "number":
                    def_val = float(f.get("default", 0.0))
                    new_record_data[f_key] = st.number_input(
                        f_label,
                        value=def_val,
                        key=f"add_{table_name}_{f_key}"
                    )
                elif f_type == "bool":
                    new_record_data[f_key] = 1 if st.checkbox(
                        f_label,
                        value=bool(f.get("default", 0)),
                        key=f"add_{table_name}_{f_key}"
                    ) else 0
                elif f_type == "select":
                    opts = f.get("options", [])
                    def_val = f.get("default", opts[0] if opts else "")
                    def_idx = opts.index(def_val) if def_val in opts else 0
                    new_record_data[f_key] = st.selectbox(
                        f_label,
                        opts,
                        index=def_idx,
                        key=f"add_{table_name}_{f_key}"
                    )
                elif f_type in ["vehicle_select", "vehicle_select_optional"]:
                    veh_list = database.get_master_data("vehicle_master")
                    v_options = [v["vehicle_name"] for v in veh_list if v.get("vehicle_name")]
                    v_options = list(dict.fromkeys(v_options))
                    if f_type == "vehicle_select_optional":
                        v_options = ["-- None / Tour Ticket Only --"] + v_options
                    def_val = f.get("default", v_options[0] if v_options else "")
                    def_idx = v_options.index(def_val) if def_val in v_options else 0
                    new_record_data[f_key] = st.selectbox(
                        f_label,
                        v_options,
                        index=def_idx,
                        key=f"add_{table_name}_{f_key}"
                    )
                    
        st.markdown("---")
        if st.button("💾 Save New Record", type="primary", key=f"btn_add_{table_name}"):
            # Validate required fields
            pk_val = str(new_record_data.get(pk_col, "")).strip()
            if not pk_val:
                st.error(f"Error: {pk_col} cannot be empty.")
            else:
                try:
                    # Auto-resolve linked vehicle_id and capacity for vehicle masters
                    if "vehicle_name" in new_record_data:
                        sel_v = new_record_data.get("vehicle_name", "")
                        if sel_v and sel_v != "-- None / Tour Ticket Only --":
                            veh_list = database.get_master_data("vehicle_master")
                            matched_v = next((v for v in veh_list if v.get("vehicle_name") == sel_v), None)
                            if matched_v:
                                new_record_data["vehicle_id"] = matched_v["vehicle_id"]
                                if table_name == "transfer_rate_master":
                                    if new_record_data.get("vehicle_capacity") in [10, 0, None]:
                                        new_record_data["vehicle_capacity"] = matched_v.get("seating_capacity", 10)
                        else:
                            new_record_data["vehicle_name"] = ""
                            new_record_data["vehicle_id"] = ""

                    if table_name == "sightseeing_rate_master":
                        new_record_data["pricing_mode"] = new_record_data.get("rate_basis", "Per Person – SIC")
                    cur_user = (st.session_state.get("user") or {}).get("employee_name", "Admin")
                    if table_name not in ("lead_passenger_master",):
                        new_record_data["created_by"] = cur_user
                    new_record_data["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    database.insert_master_record(table_name, new_record_data)
                    st.success(f"✅ Record '{pk_val}' created successfully in {cur_meta['name']}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error inserting record: {str(e)}")

    # =========================================================================
    # TAB 3: EDIT EXISTING RECORD
    # =========================================================================
    with tab_edit:
        st.markdown(f"#### ✏️ Edit Existing Record in `{cur_meta['name']}`")
        if df.empty:
            st.info("No records available to edit.")
        else:
            # Select record to edit
            record_options = []
            for r in records:
                pk_v = r.get(pk_col, "")
                lbl_v = r.get(label_col, "")
                record_options.append(f"{pk_v} — {lbl_v}")
                
            sel_rec_str = st.selectbox(
                "Choose Record to Edit",
                record_options,
                key=f"sel_edit_{table_name}"
            )
            sel_pk = sel_rec_str.split(" — ")[0]
            curr_rec = next((r for r in records if str(r.get(pk_col)) == sel_pk), None)
            
            if curr_rec:
                st.markdown(f"**Modifying Record:** `{sel_pk}`")
                edit_record_data = {}
                e_cols = st.columns(2)
                
                for idx, f in enumerate(cur_meta["fields"]):
                    col_target = e_cols[idx % 2]
                    with col_target:
                        f_key = f["key"]
                        f_label = f["label"]
                        f_type = f["type"]
                        cur_val = curr_rec.get(f_key, "")
                        
                        if f_type == "id":
                            # Primary key is read-only during edit
                            st.text_input(
                                f"{f_label} (Read-only)",
                                value=str(cur_val),
                                disabled=True,
                                key=f"edit_ro_{table_name}_{f_key}"
                            )
                            edit_record_data[f_key] = cur_val
                        elif f_type == "text":
                            edit_record_data[f_key] = st.text_input(
                                f_label,
                                value=str(cur_val or ""),
                                key=f"edit_{table_name}_{f_key}"
                            )
                        elif f_type == "textarea":
                            edit_record_data[f_key] = st.text_area(
                                f_label,
                                value=str(cur_val or ""),
                                key=f"edit_{table_name}_{f_key}",
                                height=68
                            )
                        elif f_type == "number":
                            try:
                                num_v = float(cur_val) if cur_val not in (None, "") else float(f.get("default", 0.0))
                            except ValueError:
                                num_v = 0.0
                            user_role = (st.session_state.get("user") or {}).get("role", "Sales Executive")
                            cap_disabled = bool(f.get("admin_capacity")) and user_role not in ("Super Admin", "Admin", "Sales Manager")
                            edit_record_data[f_key] = st.number_input(
                                f_label,
                                value=num_v,
                                disabled=cap_disabled,
                                key=f"edit_{table_name}_{f_key}"
                            )
                        elif f_type == "bool":
                            edit_record_data[f_key] = 1 if st.checkbox(
                                f_label,
                                value=bool(cur_val),
                                key=f"edit_{table_name}_{f_key}"
                            ) else 0
                        elif f_type == "select":
                            opts = f.get("options", [])
                            cur_v_str = str(cur_val or "")
                            # If current value is not in options, append it
                            if cur_v_str and cur_v_str not in opts:
                                opts = opts + [cur_v_str]
                            def_idx = opts.index(cur_v_str) if cur_v_str in opts else 0
                            edit_record_data[f_key] = st.selectbox(
                                f_label,
                                opts,
                                index=def_idx,
                                key=f"edit_{table_name}_{f_key}"
                            )
                        elif f_type in ["vehicle_select", "vehicle_select_optional"]:
                            veh_list = database.get_master_data("vehicle_master")
                            v_options = [v["vehicle_name"] for v in veh_list if v.get("vehicle_name")]
                            v_options = list(dict.fromkeys(v_options))
                            if f_type == "vehicle_select_optional":
                                v_options = ["-- None / Tour Ticket Only --"] + v_options
                            
                            cur_v_val = str(cur_val or "")
                            if not cur_v_val and curr_rec.get("vehicle_id"):
                                v_match = next((v for v in veh_list if v.get("vehicle_id") == curr_rec["vehicle_id"]), None)
                                if v_match:
                                    cur_v_val = v_match["vehicle_name"]
                            if not cur_v_val and f_type == "vehicle_select_optional":
                                cur_v_val = "-- None / Tour Ticket Only --"
                            if cur_v_val and cur_v_val not in v_options:
                                v_options = [cur_v_val] + v_options
                            def_idx = v_options.index(cur_v_val) if cur_v_val in v_options else 0
                            edit_record_data[f_key] = st.selectbox(
                                f_label,
                                v_options,
                                index=def_idx,
                                key=f"edit_{table_name}_{f_key}"
                            )
                            
                st.markdown("---")
                if st.button("💾 Update Record", type="primary", key=f"btn_edit_{table_name}"):
                    try:
                        # Auto-resolve linked vehicle_id and capacity for vehicle masters
                        if "vehicle_name" in edit_record_data:
                            sel_v = edit_record_data.get("vehicle_name", "")
                            if sel_v and sel_v != "-- None / Tour Ticket Only --":
                                veh_list = database.get_master_data("vehicle_master")
                                matched_v = next((v for v in veh_list if v.get("vehicle_name") == sel_v), None)
                                if matched_v:
                                    edit_record_data["vehicle_id"] = matched_v["vehicle_id"]
                                    if table_name == "transfer_rate_master":
                                        if edit_record_data.get("vehicle_capacity") in [10, 0, None]:
                                            edit_record_data["vehicle_capacity"] = matched_v.get("seating_capacity", 10)
                            else:
                                edit_record_data["vehicle_name"] = ""
                                edit_record_data["vehicle_id"] = ""

                        database.update_master_record(table_name, pk_col, sel_pk, edit_record_data)
                        st.success(f"✅ Record '{sel_pk}' updated successfully in {cur_meta['name']}!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error updating record: {str(e)}")

    # =========================================================================
    # TAB 4: DELETE RECORD
    # =========================================================================
    with tab_del:
        st.markdown(f"#### 🗑️ Delete Record from `{cur_meta['name']}`")
        if df.empty:
            st.info("No records available to delete.")
        else:
            del_options = []
            for r in records:
                pk_v = r.get(pk_col, "")
                lbl_v = r.get(label_col, "")
                del_options.append(f"{pk_v} — {lbl_v}")
                
            sel_del_str = st.selectbox(
                "Choose Record to Delete",
                del_options,
                key=f"sel_del_{table_name}"
            )
            del_pk = sel_del_str.split(" — ")[0]
            del_rec = next((r for r in records if str(r.get(pk_col)) == del_pk), None)
            
            if del_rec:
                # Preview record details in an alert box
                st.warning(f"⚠️ Are you sure you want to delete **{del_pk}** ({del_rec.get(label_col, '')})?")
                
                # Show key details in a 3-column summary
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.write(f"**ID:** {del_pk}")
                    st.write(f"**Name / Label:** {del_rec.get(label_col, '-')}")
                with c2:
                    st.write(f"**Destination:** {del_rec.get('destination', del_rec.get('city', '-'))}")
                    st.write(f"**Supplier:** {del_rec.get('supplier', '-')}")
                with c3:
                    st.write(f"**Status:** {del_rec.get('status', 'Active')}")
                    rate_display = del_rec.get('room_rate') or del_rec.get('rate_per_vehicle') or del_rec.get('adult_rate') or del_rec.get('full_day_rate') or del_rec.get('net_rate') or del_rec.get('default_markup_percent') or '-'
                    st.write(f"**Rate / Value:** {rate_display}")
                
                st.markdown("---")
                confirm_del = st.checkbox(
                    f"Yes, permanently delete '{del_pk}' from {cur_meta['name']}",
                    key=f"chk_del_{table_name}_{del_pk}"
                )
                
                if st.button("🗑️ Permanently Delete Record", disabled=not confirm_del, key=f"btn_del_{table_name}"):
                    try:
                        database.delete_master_record(table_name, pk_col, del_pk)
                        st.success(f"🗑️ Record '{del_pk}' has been permanently deleted.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error deleting record: {str(e)}")

    # =========================================================================
    # TAB 5: BULK EXCEL / CSV UPLOAD
    # =========================================================================
    with tab_bulk:
        st.markdown(f"#### 📤 Bulk Excel / CSV Data Upload for `{cur_meta['name']}`")
        st.caption(f"Upload an updated Excel (.xlsx) or CSV file to replace or synchronize `{cur_meta['name']}` in bulk.")
        
        uploaded_file = st.file_uploader(f"Choose file for {cur_meta['name']}", type=["xlsx", "csv"], key=f"bulk_up_{table_name}")
        if uploaded_file:
            try:
                if uploaded_file.name.endswith(".xlsx"):
                    new_df = pd.read_excel(uploaded_file)
                else:
                    new_df = pd.read_csv(uploaded_file)
                    
                st.write(f"Preview of uploaded file (**{len(new_df)} rows**):")
                st.dataframe(new_df.head(5), use_container_width=True)
                
                if st.button("Confirm Bulk Import & Overwrite Table", type="primary", key=f"btn_bulk_{table_name}"):
                    conn = database.get_connection()
                    new_df.to_sql(cur_meta["table"], conn, if_exists="replace", index=False)
                    conn.close()
                    st.success(f"Successfully imported {len(new_df)} records into {cur_meta['name']}!")
                    st.rerun()
            except Exception as e:
                st.error(f"Import Error: {str(e)}")

def export_all_masters_to_excel():
    """Generates an in-memory Excel workbook with all master sheets."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for m in MASTERS_META:
            data = database.get_master_data(m["table"])
            df = pd.DataFrame(data)
            
            # Format vehicle_name for transfers & sightseeing
            if m["table"] in ["transfer_rate_master", "sightseeing_rate_master"] and not df.empty:
                veh_master = database.get_master_data("vehicle_master")
                v_map = {v["vehicle_id"]: v["vehicle_name"] for v in veh_master}
                if "vehicle_name" not in df.columns:
                    df["vehicle_name"] = ""
                df["vehicle_name"] = df["vehicle_name"].fillna("")
                for idx_r, r_v in df.iterrows():
                    if not df.at[idx_r, "vehicle_name"] and r_v.get("vehicle_id"):
                        df.at[idx_r, "vehicle_name"] = v_map.get(r_v["vehicle_id"], r_v["vehicle_id"])
                cols = list(df.columns)
                if "vehicle_id" in cols:
                    v_idx = cols.index("vehicle_id")
                    cols.remove("vehicle_id")
                    if "vehicle_name" in cols:
                        cols.remove("vehicle_name")
                    cols.insert(v_idx, "vehicle_name")
                    df = df[cols]

            sheet_title = m["name"][:31]  # Excel max sheet title is 31 chars
            df.to_excel(writer, sheet_name=sheet_title, index=False)
    return output.getvalue()
