"""
TRIPTOASIA DMC - ENHANCED CREATE QUOTATION MODULE (VERSION 2.1)
File: views/quotation_builder.py
Features:
  1. Direct Master Creation (Agent, Lead Passenger, Destination via @st.dialog)
  2. Reactive Calculation Engine for Hotels, Transfers, Sightseeing
  3. Automatic Hotel Room Allocation & Seamless Master Rate Lookup
  4. Ground Transportation with Automatic & Manual Vehicle Selection
  5. Sightseeing with Passenger Tickets & Transportation Separation
  6. Dynamic Day-Wise Itinerary Generator from Quotation Services with Edit Preservation
  7. Central Recalculation Engine & Comprehensive Service-Wise Summary
"""

import streamlit as st
from datetime import datetime, date, timedelta
import math
import database
import models
import pdf_generator
import whatsapp_builder

# =========================================================================
# STATE INITIALIZATION & REACTIVE SYNCHRONIZATION
# =========================================================================

def make_json_safe(obj):
    """Recursively convert date/datetime objects to ISO string format."""
    if isinstance(obj, (datetime, date)):
        return obj.strftime("%Y-%m-%d")
    elif isinstance(obj, dict):
        return {k: make_json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_json_safe(elem) for elem in obj]
    return obj

def init_builder_state():
    today = date.today()
    default_start = today + timedelta(days=1)
    default_end = today + timedelta(days=5)
    
    if "htl_rev" not in st.session_state:
        st.session_state["htl_rev"] = 0
    if "trf_rev" not in st.session_state:
        st.session_state["trf_rev"] = 0
    if "sgt_rev" not in st.session_state:
        st.session_state["sgt_rev"] = 0
    if "itin_rev" not in st.session_state:
        st.session_state["itin_rev"] = 0
    if "date_rev" not in st.session_state:
        st.session_state["date_rev"] = 0
        
    if "qb_start_date" not in st.session_state:
        st.session_state["qb_start_date"] = default_start
    if "qb_end_date" not in st.session_state:
        st.session_state["qb_end_date"] = default_end
    if "qb_adults" not in st.session_state:
        st.session_state["qb_adults"] = 2
    if "qb_children" not in st.session_state:
        st.session_state["qb_children"] = 0
    if "qb_infants" not in st.session_state:
        st.session_state["qb_infants"] = 0
    if "qb_destination" not in st.session_state:
        st.session_state["qb_destination"] = "Bangkok & Pattaya"
    if "qb_client_name" not in st.session_state:
        st.session_state["qb_client_name"] = ""
    if "qb_selected_agent_id" not in st.session_state:
        st.session_state["qb_selected_agent_id"] = "DIRECT"
        
    if "qb_destinations" not in st.session_state:
        s_d = st.session_state["qb_start_date"]
        st.session_state["qb_destinations"] = [
            {"destination": "Bangkok", "nights": 2, "check_in": s_d, "check_out": s_d + timedelta(days=2)},
            {"destination": "Pattaya", "nights": 2, "check_in": s_d + timedelta(days=2), "check_out": s_d + timedelta(days=4)}
        ]
        
    days, nights = models.calculate_days_and_nights(st.session_state["qb_start_date"], st.session_state["qb_end_date"])
    s_d = st.session_state["qb_start_date"]
    
    if "qb_hotels" not in st.session_state:
        st.session_state["qb_hotels"] = [
            {
                "hotel_name": "The Berkeley Hotel Pratunam (Deluxe)",
                "destination": "Bangkok",
                "room_type": "Deluxe",
                "meal_plan": "Breakfast",
                "check_in": s_d,
                "check_out": s_d + timedelta(days=2),
                "rooms": 1,
                "nights": 2,
                "rate": 2800.0,
                "currency": "THB",
                "is_auto": True
            },
            {
                "hotel_name": "Holiday Inn Pattaya (Deluxe)",
                "destination": "Pattaya",
                "room_type": "Deluxe",
                "meal_plan": "Breakfast",
                "check_in": s_d + timedelta(days=2),
                "check_out": s_d + timedelta(days=4),
                "rooms": 1,
                "nights": 2,
                "rate": 2500.0,
                "currency": "THB",
                "is_auto": True
            }
        ]
        
    if "qb_transfers" not in st.session_state:
        st.session_state["qb_transfers"] = [
            {
                "date": s_d,
                "route": "BKK Airport to Bangkok Hotel",
                "service_type": "Private",
                "vehicle_category": "Van",
                "vehicle_type": "Toyota Commuter VIP",
                "pax": 2,
                "vehicle_capacity": 9,
                "vehicles_required": 1,
                "rate": 3000.0,
                "currency": "THB",
                "is_auto": True
            },
            {
                "date": s_d + timedelta(days=2),
                "route": "Bangkok Hotel to Pattaya Hotel",
                "service_type": "Private",
                "vehicle_category": "Van",
                "vehicle_type": "Toyota Commuter VIP",
                "pax": 2,
                "vehicle_capacity": 9,
                "vehicles_required": 1,
                "rate": 2500.0,
                "currency": "THB",
                "is_auto": True
            },
            {
                "date": s_d + timedelta(days=4),
                "route": "Pattaya Hotel to BKK Airport",
                "service_type": "Private",
                "vehicle_category": "Van",
                "vehicle_type": "Toyota Commuter VIP",
                "pax": 2,
                "vehicle_capacity": 9,
                "vehicles_required": 1,
                "rate": 3000.0,
                "currency": "THB",
                "is_auto": True
            }
        ]
        
    if "qb_sightseeing" not in st.session_state:
        st.session_state["qb_sightseeing"] = [
            {
                "date": st.session_state["qb_start_date"] + timedelta(days=1),
                "attraction_name": "Coral Island Speedboat Tour",
                "destination": "Pattaya",
                "category": "Standard",
                "rate_basis": "Per Person",
                "adult_qty": 2,
                "adult_rate": 800.0,
                "child_qty": 0,
                "child_rate": 400.0,
                "infant_qty": 0,
                "infant_rate": 0.0,
                "vehicle_category": "Van",
                "vehicle_type": "Toyota Commuter VIP",
                "vehicle_capacity": 9,
                "vehicles_required": 0,
                "vehicle_rate": 0.0,
                "currency": "THB",
                "is_auto": True
            }
        ]
        
    if "qb_extras" not in st.session_state:
        st.session_state["qb_extras"] = []
    if "qb_itinerary_days" not in st.session_state:
        st.session_state["qb_itinerary_days"] = []
    if "qb_itinerary_edited" not in st.session_state:
        st.session_state["qb_itinerary_edited"] = False

def sync_multi_city_schedule():
    """Recalculates sequential dates for all destinations in qb_destinations."""
    s_date = st.session_state.get("qb_start_date", date.today() + timedelta(days=1))
    cur_in = s_date
    tot_nights = 0
    dests = st.session_state.get("qb_destinations", [])
    for d in dests:
        nts = max(1, int(d.get("nights", 1)))
        d["check_in"] = cur_in
        d["check_out"] = cur_in + timedelta(days=nts)
        d["nights"] = nts
        cur_in = d["check_out"]
        tot_nights += nts
    if st.session_state.get("qb_end_date") != cur_in:
        st.session_state["qb_end_date"] = cur_in
        st.session_state["date_rev"] = st.session_state.get("date_rev", 0) + 1
    if dests:
        st.session_state["qb_destination"] = " & ".join(d["destination"] for d in dests)
    return cur_in, tot_nights

def on_start_date_change():
    date_rev = st.session_state.get("date_rev", 0)
    new_start = st.session_state.get(f"input_start_date_{date_rev}")
    if new_start:
        st.session_state["qb_start_date"] = new_start
        sync_multi_city_schedule()
        sync_dates_and_pax()

def on_end_date_change():
    date_rev = st.session_state.get("date_rev", 0)
    new_end = st.session_state.get(f"input_end_date_{date_rev}")
    new_start = st.session_state.get("qb_start_date")
    if new_end and new_start:
        st.session_state["qb_end_date"] = new_end
        dests = st.session_state.get("qb_destinations", [])
        if dests:
            tot_n = max(1, (new_end - new_start).days)
            prev_n = sum(int(d.get("nights", 1)) for d in dests[:-1])
            dests[-1]["nights"] = max(1, tot_n - prev_n)
            sync_multi_city_schedule()
        sync_dates_and_pax()

def on_pax_change():
    st.session_state["qb_adults"] = st.session_state.get("input_adults", 2)
    st.session_state["qb_children"] = st.session_state.get("input_children", 0)
    st.session_state["qb_infants"] = st.session_state.get("input_infants", 0)
    sync_dates_and_pax()

def on_mc_dest_change(d_idx):
    val = st.session_state.get(f"mc_dest_{d_idx}")
    if val and d_idx < len(st.session_state.get("qb_destinations", [])):
        st.session_state["qb_destinations"][d_idx]["destination"] = val
        sync_multi_city_schedule()
        sync_dates_and_pax()

def on_mc_nights_change(d_idx):
    val = st.session_state.get(f"mc_nts_{d_idx}")
    if val and d_idx < len(st.session_state.get("qb_destinations", [])):
        st.session_state["qb_destinations"][d_idx]["nights"] = int(val)
        sync_multi_city_schedule()
        sync_dates_and_pax()

def regenerate_current_itinerary(force=False):
    """Regenerates day-wise tour itinerary dynamically matching entered services."""
    s_date = st.session_state.get("qb_start_date")
    e_date = st.session_state.get("qb_end_date")
    sel_dest = st.session_state.get("qb_destination", "Bangkok & Pattaya")
    if s_date and e_date:
        st.session_state["qb_itinerary_days"] = models.generate_day_wise_itinerary(
            destination=sel_dest,
            start_date=s_date,
            return_date=e_date,
            hotels=st.session_state.get("qb_hotels", []),
            transfers=st.session_state.get("qb_transfers", []),
            sightseeing=st.session_state.get("qb_sightseeing", [])
        )
        st.session_state["itin_rev"] = st.session_state.get("itin_rev", 0) + 1
        if force:
            st.session_state["qb_itinerary_edited"] = False

def sync_dates_and_pax(refresh_rates=True, force_refresh_itinerary=False):
    """Reactive synchronization triggered whenever dates, multi-city nights, or guest counts change."""
    if "qb_destinations" in st.session_state and st.session_state["qb_destinations"]:
        sync_multi_city_schedule()
        
    s_date = st.session_state.get("qb_start_date", date.today() + timedelta(days=1))
    e_date = st.session_state.get("qb_end_date", date.today() + timedelta(days=5))
    adults = st.session_state.get("qb_adults", 2)
    children = st.session_state.get("qb_children", 0)
    infants = st.session_state.get("qb_infants", 0)
    total_pax = max(1, adults + children + infants)
    
    days, nights = models.calculate_days_and_nights(s_date, e_date)
    room_alloc = models.calculate_hotel_room_allocation(adults, children, infants)
    veh_alloc = models.calculate_vehicle_allocation(total_pax, mode="lowest_cost")
    
    hotels_cat = database.get_master_data("hotel_rate_master") if refresh_rates else []
    trf_cat = database.get_master_data("transfer_rate_master") if refresh_rates else []
    sgt_cat = database.get_master_data("sightseeing_rate_master") if refresh_rates else []

    # 1. Sync Hotels to Multi-City Destinations
    hotels = st.session_state.get("qb_hotels", [])
    dests = st.session_state.get("qb_destinations", [])
    if dests and len(hotels) == len(dests):
        for idx in range(len(hotels)):
            hotels[idx]["check_in"] = dests[idx]["check_in"]
            hotels[idx]["check_out"] = dests[idx]["check_out"]
            hotels[idx]["nights"] = dests[idx]["nights"]
            hotels[idx]["rooms"] = room_alloc["required_rooms"]
            hotels[idx]["destination"] = dests[idx]["destination"]
            if refresh_rates and hotels_cat:
                h_name = hotels[idx].get("hotel_name", "")
                m = next((hc for hc in hotels_cat if hc.get("hotel_name", "").lower() in h_name.lower() or h_name.lower() in hc.get("hotel_name", "").lower()), None)
                if m and "room_rate" in m:
                    hotels[idx]["rate"] = float(m["room_rate"])
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
    elif len(hotels) == 1:
        hotels[0]["check_in"] = s_date
        hotels[0]["check_out"] = e_date
        hotels[0]["nights"] = nights or 1
        hotels[0]["rooms"] = room_alloc["required_rooms"]
        if refresh_rates and hotels_cat:
            h_name = hotels[0].get("hotel_name", "")
            m = next((hc for hc in hotels_cat if hc.get("hotel_name", "").lower() in h_name.lower() or h_name.lower() in hc.get("hotel_name", "").lower()), None)
            if m and "room_rate" in m:
                hotels[0]["rate"] = float(m["room_rate"])
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
    elif hotels:
        for idx, h in enumerate(hotels):
            if dests and idx < len(dests):
                h["check_in"] = dests[idx]["check_in"]
                h["check_out"] = dests[idx]["check_out"]
                h["nights"] = dests[idx]["nights"]
            h["rooms"] = room_alloc["required_rooms"]
            if refresh_rates and hotels_cat:
                h_name = h.get("hotel_name", "")
                m = next((hc for hc in hotels_cat if hc.get("hotel_name", "").lower() in h_name.lower() or h_name.lower() in hc.get("hotel_name", "").lower()), None)
                if m and "room_rate" in m:
                    h["rate"] = float(m["room_rate"])
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1

    # 2. Sync Transfers
    transfers = st.session_state.get("qb_transfers", [])
    if transfers:
        transfers[0]["date"] = s_date
        transfers[0]["pax"] = total_pax
        transfers[-1]["date"] = e_date
        transfers[-1]["pax"] = total_pax
        
        if dests and len(dests) > 1:
            for d_i in range(len(dests) - 1):
                trf_idx = d_i + 1
                if trf_idx < len(transfers) - 1:
                    transfers[trf_idx]["date"] = dests[d_i]["check_out"]
                    transfers[trf_idx]["pax"] = total_pax
                    
        for t in transfers:
            t["pax"] = total_pax
            cap = t.get("vehicle_capacity", veh_alloc["capacity"])
            auto_v = max(1, math.ceil(total_pax / cap))
            if t.get("is_auto", True):
                t["vehicles_required"] = auto_v
            if refresh_rates and trf_cat:
                r_text = t.get("route", "").lower()
                m = next((tc for tc in trf_cat if tc.get("pickup_location", "").lower() in r_text and tc.get("drop_location", "").lower() in r_text), None)
                if m and "rate_per_vehicle" in m:
                    t["rate"] = float(m["rate_per_vehicle"])
        st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1

    # 3. Sync Sightseeing
    sightseeing = st.session_state.get("qb_sightseeing", [])
    for s in sightseeing:
        s["adult_qty"] = adults
        s["child_qty"] = children
        s["infant_qty"] = infants
        if s.get("vehicle_rate", 0) > 0 or "VEHICLE" in str(s.get("rate_basis", "")).upper():
            v_req = max(1, math.ceil(total_pax / s.get("vehicle_capacity", 9)))
            s["vehicles_required"] = v_req
        if refresh_rates and sgt_cat:
            a_name = s.get("attraction_name", "").lower()
            m = next((sc for sc in sgt_cat if sc.get("attraction_name", "").lower() in a_name or a_name in sc.get("attraction_name", "").lower()), None)
            if m:
                if "adult_rate" in m: s["adult_rate"] = float(m["adult_rate"])
                if "child_rate" in m: s["child_rate"] = float(m["child_rate"])
                if "vehicle_rate" in m: s["vehicle_rate"] = float(m["vehicle_rate"])
    st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1

    # 4. Regenerate Itinerary if day count changed, forced, or not manually edited
    cur_itin = st.session_state.get("qb_itinerary_days", [])
    if (not cur_itin 
        or len(cur_itin) != days 
        or force_refresh_itinerary 
        or not st.session_state.get("qb_itinerary_edited", False)):
        regenerate_current_itinerary(force=force_refresh_itinerary)

def load_quotation_into_builder(quote_record):
    """Loads a saved quotation dictionary into active session state for editing or revision."""
    details = quote_record.get("details", {})
    payload = details.get("payload", {})
    
    st.session_state["qb_edit_mode"] = True
    st.session_state["qb_edit_quote_id"] = quote_record.get("quotation_id")
    st.session_state["qb_edit_base_id"] = quote_record.get("base_id")
    st.session_state["qb_edit_revision"] = quote_record.get("revision", 0)
    
    st.session_state["qb_client_name"] = payload.get("client_name", quote_record.get("client_name", "Valued Guest"))
    st.session_state["qb_selected_agent_id"] = payload.get("agent_id", quote_record.get("agent_id", "DIRECT"))
    st.session_state["qb_destination"] = payload.get("destination", quote_record.get("destination", "Bangkok & Pattaya"))
    st.session_state["qb_adults"] = quote_record.get("adults", payload.get("adults", 2))
    st.session_state["qb_children"] = quote_record.get("children", payload.get("children", 0))
    st.session_state["qb_infants"] = quote_record.get("infants", payload.get("infants", 0))
    
    s_date_str = payload.get("travel_start_date") or quote_record.get("travel_start_date")
    e_date_str = payload.get("return_date") or quote_record.get("return_date")
    if s_date_str:
        try:
            st.session_state["qb_start_date"] = datetime.strptime(s_date_str.split()[0], "%Y-%m-%d").date()
        except Exception:
            pass
    if e_date_str:
        try:
            st.session_state["qb_end_date"] = datetime.strptime(e_date_str.split()[0], "%Y-%m-%d").date()
        except Exception:
            pass

    # Load Multi-City Destinations (Module 3)
    if "destinations" in payload and isinstance(payload["destinations"], list) and payload["destinations"]:
        loaded_dests = []
        for d in payload["destinations"]:
            d_copy = dict(d)
            for dkey in ("check_in", "check_out"):
                if isinstance(d_copy.get(dkey), str):
                    try:
                        d_copy[dkey] = datetime.strptime(d_copy[dkey].split()[0], "%Y-%m-%d").date()
                    except Exception:
                        pass
            loaded_dests.append(d_copy)
        st.session_state["qb_destinations"] = loaded_dests
    else:
        dest_val = payload.get("destination", quote_record.get("destination", "Bangkok & Pattaya"))
        s_d = st.session_state.get("qb_start_date", date.today() + timedelta(days=1))
        e_d = st.session_state.get("qb_end_date", s_d + timedelta(days=4))
        calc_nts = max(1, (e_d - s_d).days)
        st.session_state["qb_destinations"] = [
            {"destination": dest_val, "nights": calc_nts, "check_in": s_d, "check_out": e_d}
        ]
            
    if "hotels" in payload and isinstance(payload["hotels"], list):
        st.session_state["qb_hotels"] = []
        for h in payload["hotels"]:
            item = dict(h)
            for dkey in ("check_in", "check_out"):
                if isinstance(item.get(dkey), str):
                    try:
                        item[dkey] = datetime.strptime(item[dkey].split()[0], "%Y-%m-%d").date()
                    except Exception:
                        pass
            st.session_state["qb_hotels"].append(item)
            
    if "transfers" in payload and isinstance(payload["transfers"], list):
        st.session_state["qb_transfers"] = []
        for t in payload["transfers"]:
            item = dict(t)
            if isinstance(item.get("date"), str):
                try:
                    item["date"] = datetime.strptime(item["date"].split()[0], "%Y-%m-%d").date()
                except Exception:
                    pass
            st.session_state["qb_transfers"].append(item)
            
    if "sightseeing" in payload and isinstance(payload["sightseeing"], list):
        st.session_state["qb_sightseeing"] = []
        for s in payload["sightseeing"]:
            item = dict(s)
            if isinstance(item.get("date"), str):
                try:
                    item["date"] = datetime.strptime(item["date"].split()[0], "%Y-%m-%d").date()
                except Exception:
                    pass
            st.session_state["qb_sightseeing"].append(item)
            
    if "extra_services" in payload and isinstance(payload["extra_services"], list):
        st.session_state["qb_extras"] = payload["extra_services"]
        
    if "itinerary_days" in payload and isinstance(payload["itinerary_days"], list):
        st.session_state["qb_itinerary_days"] = payload["itinerary_days"]
        st.session_state["qb_itinerary_edited"] = True

    st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
    st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
    st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1
    st.session_state["itin_rev"] = st.session_state.get("itin_rev", 0) + 1
    st.session_state["date_rev"] = st.session_state.get("date_rev", 0) + 1
    st.session_state["input_adults"] = st.session_state["qb_adults"]
    st.session_state["input_children"] = st.session_state["qb_children"]
    st.session_state["input_infants"] = st.session_state["qb_infants"]
    for idx, d in enumerate(st.session_state.get("qb_destinations", [])):
        st.session_state[f"mc_dest_{idx}"] = d.get("destination", "Bangkok")
        st.session_state[f"mc_nts_{idx}"] = d.get("nights", 2)

# =========================================================================
# DIRECT MASTER CREATION POPUPS (Requirement 2)
# =========================================================================

@st.dialog("➕ Add New Agent / B2B Partner")
def dialog_add_agent():
    st.markdown("Create a new travel agent / partner directly without leaving your quotation.")
    with st.form("form_add_agent", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            company_name = st.text_input("Agency / Company Name *", placeholder="e.g. Skyline Travel India")
            contact_person = st.text_input("Contact Person", placeholder="e.g. Mr. Vikram Malhotra")
            mobile_number = st.text_input("Mobile Number", placeholder="e.g. +91 98111 55667")
            whatsapp_number = st.text_input("WhatsApp Number", placeholder="e.g. +91 98111 55667")
            email_address = st.text_input("Email Address", placeholder="e.g. vikram@skylinetravel.in")
            agent_type = st.selectbox("Agent Type / Terms", ["Advance", "Credit 7 Days", "Credit 15 Days", "Credit 30 Days"])
        with c2:
            country = st.text_input("Country", value="India")
            city = st.text_input("City", placeholder="e.g. New Delhi")
            address = st.text_area("Address", placeholder="Office address...")
            default_currency = st.selectbox("Default Currency", ["THB", "INR", "USD", "EUR"], index=0)
            default_markup = st.number_input("Default Markup (%)", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)
            
        fc1, fc2 = st.columns([1, 1])
        with fc1:
            submit_btn = st.form_submit_button("💾 Save Agent", type="primary", use_container_width=True)
        with fc2:
            cancel_btn = st.form_submit_button("Cancel", use_container_width=True)
            
        if cancel_btn:
            st.rerun()
            
        if submit_btn:
            if not company_name.strip():
                st.error("Agency / Company Name is required.")
                return
                
            existing_agents = database.get_master_data("agent_markup_master")
            if any(a.get("company_name", "").strip().lower() == company_name.strip().lower() for a in existing_agents):
                st.error(f"An agent with the name '{company_name}' already exists.")
                return
                
            next_num = len(existing_agents) + 1
            new_id = f"AGT{next_num:04d}"
            
            record = {
                "agent_id": new_id,
                "company_name": company_name.strip(),
                "contact_person": contact_person.strip(),
                "phone": mobile_number.strip(),
                "email": email_address.strip(),
                "city": city.strip(),
                "country": country.strip(),
                "default_currency": default_currency,
                "default_markup_percent": float(default_markup),
                "fixed_markup": 0.0,
                "credit_limit": 0.0,
                "payment_terms": agent_type,
                "status": status
            }
            
            database.insert_master_record("agent_markup_master", record)
            st.session_state["qb_selected_agent_id"] = new_id
            st.success(f"✅ Agent '{company_name}' ({new_id}) created and selected!")
            st.rerun()

@st.dialog("➕ Add New Lead Passenger / Client")
def dialog_add_passenger():
    st.markdown("Add a new lead passenger directly to the master directory.")
    with st.form("form_add_pax", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            pax_name = st.text_input("Lead Passenger / Client Name *", placeholder="e.g. Mr. Sanjay Mehra")
            mobile_number = st.text_input("Mobile Number", placeholder="e.g. +91 98200 44556")
            whatsapp_number = st.text_input("WhatsApp Number", placeholder="e.g. +91 98200 44556")
            email = st.text_input("Email Address", placeholder="e.g. sanjay.mehra@gmail.com")
            nationality = st.text_input("Nationality", value="Indian")
        with c2:
            country = st.text_input("Country", value="India")
            city = st.text_input("City", placeholder="e.g. Mumbai")
            passport_number = st.text_input("Passport Number (Optional)", placeholder="e.g. Z9876543")
            remarks = st.text_area("Remarks / Preferences", placeholder="e.g. Pure vegetarian, high floor room...")
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)
            
        fc1, fc2 = st.columns([1, 1])
        with fc1:
            submit_btn = st.form_submit_button("💾 Save Passenger", type="primary", use_container_width=True)
        with fc2:
            cancel_btn = st.form_submit_button("Cancel", use_container_width=True)
            
        if cancel_btn:
            st.rerun()
            
        if submit_btn:
            if not pax_name.strip():
                st.error("Passenger / Client Name is required.")
                return
                
            existing_pax = database.get_master_data("lead_passenger_master")
            if any(p.get("passenger_name", "").strip().lower() == pax_name.strip().lower() for p in existing_pax):
                st.error(f"Passenger '{pax_name}' already exists in directory.")
                return
                
            next_num = len(existing_pax) + 1
            new_id = f"PAX{next_num:04d}"
            
            record = {
                "passenger_id": new_id,
                "passenger_name": pax_name.strip(),
                "mobile_number": mobile_number.strip(),
                "whatsapp_number": whatsapp_number.strip(),
                "email": email.strip(),
                "nationality": nationality.strip(),
                "country": country.strip(),
                "city": city.strip(),
                "passport_number": passport_number.strip(),
                "remarks": remarks.strip(),
                "status": status,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            database.insert_master_record("lead_passenger_master", record)
            st.session_state["qb_client_name"] = pax_name.strip()
            st.success(f"✅ Passenger '{pax_name}' saved and selected!")
            st.rerun()

@st.dialog("➕ Add New Primary Destination")
def dialog_add_destination():
    st.markdown("Add a new travel destination directly to the destination master.")
    with st.form("form_add_dest", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            dest_name = st.text_input("Destination Name *", placeholder="e.g. Hua Hin")
            country = st.text_input("Country", value="Thailand")
            city_region = st.text_input("City / Region / Airport Code", placeholder="e.g. HHQ / Prachuap Khiri Khan")
        with c2:
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)
            description = st.text_area("Description / Remarks", placeholder="e.g. Royal beach resort and golf gateway")
            
        fc1, fc2 = st.columns([1, 1])
        with fc1:
            submit_btn = st.form_submit_button("💾 Save Destination", type="primary", use_container_width=True)
        with fc2:
            cancel_btn = st.form_submit_button("Cancel", use_container_width=True)
            
        if cancel_btn:
            st.rerun()
            
        if submit_btn:
            if not dest_name.strip():
                st.error("Destination Name is required.")
                return
                
            existing_dests = database.get_master_data("destination_master")
            if any(d.get("destination_name", "").strip().lower() == dest_name.strip().lower() for d in existing_dests):
                st.error(f"Destination '{dest_name}' already exists.")
                return
                
            next_num = len(existing_dests) + 1
            new_id = f"DST{next_num:04d}"
            
            record = {
                "destination_id": new_id,
                "destination_name": dest_name.strip(),
                "country": country.strip(),
                "airport_code": city_region.strip(),
                "status": status,
                "remarks": description.strip()
            }
            
            database.insert_master_record("destination_master", record)
            st.session_state["qb_destination"] = dest_name.strip()
            st.success(f"✅ Destination '{dest_name}' saved and selected!")
            st.rerun()

# =========================================================================
# MAIN RENDER FUNCTION
# =========================================================================

def render_quotation_builder():
    init_builder_state()
    
    # Load Master Catalogs
    agents = database.get_master_data("agent_markup_master")
    hotels_catalog = database.get_master_data("hotel_rate_master")
    transfers_catalog = database.get_master_data("transfer_rate_master")
    sightseeing_catalog = database.get_master_data("sightseeing_rate_master")
    destinations = database.get_master_data("destination_master")
    passengers = database.get_master_data("lead_passenger_master")
    settings = database.get_settings()
    
    # Edit Mode Banner
    is_edit_mode = st.session_state.get("qb_edit_mode", False)
    edit_qid = st.session_state.get("qb_edit_quote_id", "")
    edit_rev = st.session_state.get("qb_edit_revision", 0)
    
    if is_edit_mode:
        st.markdown(f"""
            <div style="background: linear-gradient(135deg, #b45309 0%, #78350f 100%); padding: 12px 18px; border-radius: 8px; color: white; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 15px; font-weight: 700;">✏️ EDITING QUOTATION: {edit_qid} (Revision R{edit_rev})</span>
                    <div style="font-size: 11px; color: #fde68a;">Modifying existing quotation in place. Saving updates the original record while preserving its Quote ID.</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
            <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 14px 20px; border-radius: 8px; color: white; margin-bottom: 14px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 20px; font-weight: 700;">🌴 TriptoAsia &bull; Intelligent Quotation Builder</div>
                        <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Version 2.0 &bull; Direct Master Creation &bull; Dynamic Allocations &bull; Day-Wise Program Generator</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.1); padding: 5px 12px; border-radius: 6px; font-size: 11px; color: #fde047; text-align: right;">
                        ⚡ Intelligent Calculation Engine Active
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # =========================================================================
    # 1. PARAMETERS & DIRECT MASTER CREATION (Requirement 2)
    # =========================================================================
    with st.expander("1. Quotation Parameters & Client Info", expanded=True):
        pcol1, pcol2, pcol3, pcol4, pcol5 = st.columns([1.8, 1.8, 1.4, 0.9, 1.4])
        
        # A. AGENT MASTER SELECTION & DIRECT (+) CREATION
        with pcol1:
            agent_options = ["-- Direct B2B Partner --"] + [f"{a['agent_id']} - {a['company_name']} ({a.get('city', '')})" for a in agents]
            cur_agent_id = st.session_state.get("qb_selected_agent_id", "DIRECT")
            
            default_agent_idx = 0
            for idx, a_opt in enumerate(agent_options):
                if cur_agent_id != "DIRECT" and a_opt.startswith(cur_agent_id):
                    default_agent_idx = idx
                    break
                    
            ag_col_sel, ag_col_btn = st.columns([0.84, 0.16])
            with ag_col_sel:
                sel_agent_str = st.selectbox("Select Partner / Agent", agent_options, index=default_agent_idx, key="sel_agent_box")
            with ag_col_btn:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_agent_popup", help="Create new Agent directly in Master without leaving"):
                    dialog_add_agent()
                    
            selected_agent_dict = None
            if sel_agent_str != "-- Direct B2B Partner --":
                sel_aid = sel_agent_str.split(" - ")[0]
                selected_agent_dict = next((a for a in agents if a["agent_id"] == sel_aid), None)
                if selected_agent_dict:
                    st.session_state["qb_selected_agent_id"] = sel_aid
            else:
                st.session_state["qb_selected_agent_id"] = "DIRECT"

        # B. LEAD PASSENGER MASTER & DIRECT (+) CREATION
        with pcol2:
            pax_options = [p["passenger_name"] for p in passengers if p.get("passenger_name")]
            if not pax_options:
                pax_options = ["-- New Guest / Enter Name --"]
            cur_pax = st.session_state.get("qb_client_name", "")
            if cur_pax and cur_pax not in pax_options:
                pax_options.insert(0, cur_pax)
                
            pax_col_sel, pax_col_btn = st.columns([0.84, 0.16])
            with pax_col_sel:
                sel_pax = st.selectbox("Lead Passenger / Client Name", pax_options, index=pax_options.index(cur_pax) if cur_pax in pax_options else 0, key="sel_pax_box")
                if sel_pax == "-- New Guest / Enter Name --":
                    custom_pax = st.text_input("Guest Name", value="", placeholder="Enter Client Name", key="qb_custom_pax_in", label_visibility="collapsed")
                    st.session_state["qb_client_name"] = custom_pax.strip() if custom_pax.strip() else "Valued Guest"
                else:
                    st.session_state["qb_client_name"] = sel_pax
            with pax_col_btn:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_pax_popup", help="Create new Lead Passenger directly in Master"):
                    dialog_add_passenger()

        # C. PRIMARY DESTINATION MASTER & DIRECT (+) CREATION
        with pcol3:
            dest_options = [d["destination_name"] for d in destinations if d.get("destination_name")]
            if "Bangkok & Pattaya" not in dest_options:
                dest_options.insert(0, "Bangkok & Pattaya")
            cur_dest = st.session_state.get("qb_destination", "Bangkok & Pattaya")
            if cur_dest not in dest_options:
                dest_options.insert(0, cur_dest)
                
            dst_col_sel, dst_col_btn = st.columns([0.82, 0.18])
            with dst_col_sel:
                sel_dest = st.selectbox("Primary Destination", dest_options, index=dest_options.index(cur_dest) if cur_dest in dest_options else 0, key="sel_dest_box")
                st.session_state["qb_destination"] = sel_dest
            with dst_col_btn:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_dest_popup", help="Create new Destination directly in Master"):
                    dialog_add_destination()

        # D. CURRENCY
        with pcol4:
            default_cur = selected_agent_dict.get("default_currency", "THB") if selected_agent_dict else "THB"
            cur_index = ["THB", "INR", "USD", "EUR"].index(default_cur) if default_cur in ["THB", "INR", "USD", "EUR"] else 0
            currency = st.selectbox("Currency", ["THB", "INR", "USD", "EUR"], index=cur_index, key="sel_currency_box")

        # E. ISSUING OFFICE
        with pcol5:
            def_off = settings.get("DEFAULT_ISSUING_OFFICE", "Thailand Office (Pattaya)")
            issuing_office = st.selectbox(
                "Issuing Office",
                ["Thailand Office (Pattaya)", "India Office (Rajkot, Gujarat)"],
                index=0 if "Thailand" in def_off else 1
            )

        # Dates & Pax Row
        dcol1, dcol2, dcol3, dcol4, pcol_a, pcol_c, pcol_i, pcol_t = st.columns([1.4, 1.4, 0.7, 0.7, 0.9, 0.9, 0.9, 1.1])
        
        date_rev = st.session_state.get("date_rev", 0)
        with dcol1:
            start_date = st.date_input(
                "Travel Start Date",
                value=st.session_state["qb_start_date"],
                key=f"input_start_date_{date_rev}",
                on_change=on_start_date_change
            )
            st.session_state["qb_start_date"] = start_date
                
        with dcol2:
            end_date = st.date_input(
                "Return Date",
                value=st.session_state["qb_end_date"],
                key=f"input_end_date_{date_rev}",
                on_change=on_end_date_change
            )
            st.session_state["qb_end_date"] = end_date
                
        days, nights = models.calculate_days_and_nights(start_date, end_date)
        with dcol3:
            st.metric("Days", days)
        with dcol4:
            st.metric("Nights", nights)
            
        with pcol_a:
            adults = st.number_input(
                "Adults",
                min_value=1,
                max_value=200,
                value=st.session_state["qb_adults"],
                step=1,
                key="input_adults",
                on_change=on_pax_change
            )
            st.session_state["qb_adults"] = adults
                
        with pcol_c:
            children = st.number_input(
                "Children",
                min_value=0,
                max_value=50,
                value=st.session_state["qb_children"],
                step=1,
                key="input_children",
                on_change=on_pax_change
            )
            st.session_state["qb_children"] = children
                
        with pcol_i:
            infants = st.number_input(
                "Infants",
                min_value=0,
                max_value=30,
                value=st.session_state["qb_infants"],
                step=1,
                key="input_infants",
                on_change=on_pax_change
            )
            st.session_state["qb_infants"] = infants
            
        total_pax = adults + children + infants
        with pcol_t:
            st.metric("Total Pax", f"{total_pax} Guests")

        room_alloc = models.calculate_hotel_room_allocation(adults, children, infants)
        veh_alloc = models.calculate_vehicle_allocation(total_pax, mode="lowest_cost")

        # Multi-City Destination & Stay Distribution Planner (Module 3)
        st.markdown("<hr style='margin: 12px 0 8px 0; border: none; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)
        st.markdown("""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <div style="font-weight: 700; color: #0b3c5d; font-size: 13.5px;">🗺️ Multi-City Tour Planner & Stay Distribution</div>
                <div style="font-size: 11px; color: #64748b;">Sequential Date Chaining &bull; City-Wise Hotel & Transfer Allocation</div>
            </div>
        """, unsafe_allow_html=True)
        
        dest_master_names = [d["destination_name"] for d in destinations if d.get("destination_name")]
        if not dest_master_names:
            dest_master_names = ["Bangkok", "Pattaya", "Phuket", "Krabi", "Chiang Mai", "Koh Samui"]
            
        m_head1, m_head2, m_head3, m_head4, m_head5 = st.columns([2.4, 1.2, 1.6, 1.6, 0.6])
        with m_head1: st.caption("DESTINATION CITY")
        with m_head2: st.caption("NIGHTS")
        with m_head3: st.caption("CHECK-IN")
        with m_head4: st.caption("CHECK-OUT")
        with m_head5: st.caption("")
        
        d_to_del = None
        for d_idx, c_stay in enumerate(st.session_state["qb_destinations"]):
            mc_c1, mc_c2, mc_c3, mc_c4, mc_c5 = st.columns([2.4, 1.2, 1.6, 1.6, 0.6])
            
            with mc_c1:
                cur_c_name = c_stay.get("destination", "Bangkok")
                if cur_c_name not in dest_master_names:
                    dest_master_names.append(cur_c_name)
                c_idx = dest_master_names.index(cur_c_name) if cur_c_name in dest_master_names else 0
                sel_c_name = st.selectbox(
                    f"City #{d_idx+1}",
                    dest_master_names,
                    index=c_idx,
                    key=f"mc_dest_{d_idx}",
                    on_change=on_mc_dest_change,
                    args=(d_idx,),
                    label_visibility="collapsed"
                )
                    
            with mc_c2:
                nts_val = st.number_input(
                    f"Nights #{d_idx+1}",
                    min_value=1,
                    max_value=30,
                    value=c_stay.get("nights", 2),
                    step=1,
                    key=f"mc_nts_{d_idx}",
                    on_change=on_mc_nights_change,
                    args=(d_idx,),
                    label_visibility="collapsed"
                )
                if nts_val != c_stay.get("nights"):
                    c_stay["nights"] = int(nts_val)
                    sync_multi_city_schedule()
                    sync_dates_and_pax()
                    st.rerun()
                    
            with mc_c3:
                cin_val = c_stay.get("check_in", start_date)
                cin_str = cin_val.strftime("%d %b %Y (%a)") if isinstance(cin_val, (date, datetime)) else str(cin_val)
                st.markdown(f"<div style='padding-top: 6px; font-size: 12px; color: #1e293b; font-weight: 600;'>📅 {cin_str}</div>", unsafe_allow_html=True)
                
            with mc_c4:
                cout_val = c_stay.get("check_out", end_date)
                cout_str = cout_val.strftime("%d %b %Y (%a)") if isinstance(cout_val, (date, datetime)) else str(cout_val)
                st.markdown(f"<div style='padding-top: 6px; font-size: 12px; color: #1e293b; font-weight: 600;'>📅 {cout_str}</div>", unsafe_allow_html=True)
                
            with mc_c5:
                if len(st.session_state["qb_destinations"]) > 1:
                    if st.button("✕", key=f"mc_del_{d_idx}", help="Remove this city"):
                        d_to_del = d_idx
                        
        if d_to_del is not None:
            st.session_state["qb_destinations"].pop(d_to_del)
            sync_multi_city_schedule()
            sync_dates_and_pax()
            st.rerun()
            
        mc_btn1, mc_btn2, mc_btn3 = st.columns([1.6, 2.0, 2.2])
        with mc_btn1:
            if st.button("➕ Add City / Destination", key="btn_add_mc_city"):
                existing = [x["destination"] for x in st.session_state["qb_destinations"]]
                next_city = next((cand for cand in dest_master_names if cand not in existing), "Phuket")
                st.session_state["qb_destinations"].append({
                    "destination": next_city,
                    "nights": 2,
                    "check_in": st.session_state["qb_end_date"],
                    "check_out": st.session_state["qb_end_date"] + timedelta(days=2)
                })
                sync_multi_city_schedule()
                sync_dates_and_pax()
                st.rerun()
                
        with mc_btn2:
            if st.button("🏨 Sync Hotels to Multi-City", key="btn_sync_mc_hotels"):
                new_hotels = []
                for city_stay in st.session_state["qb_destinations"]:
                    c_name = city_stay["destination"]
                    matched_h = next((h for h in hotels_catalog if c_name.lower() in h.get("destination", "").lower()), None)
                    if not matched_h:
                        matched_h = hotels_catalog[0] if hotels_catalog else {
                            "hotel_name": f"{c_name} Central Hotel",
                            "destination": c_name,
                            "room_type": "Deluxe",
                            "room_rate": 2500.0,
                            "meal_plan": "Breakfast",
                            "currency": "THB"
                        }
                    new_hotels.append({
                        "hotel_name": f"{matched_h['hotel_name']} ({matched_h.get('room_type', 'Deluxe')})",
                        "destination": matched_h.get("destination", c_name),
                        "check_in": city_stay["check_in"],
                        "check_out": city_stay["check_out"],
                        "rooms": room_alloc["required_rooms"],
                        "nights": city_stay["nights"],
                        "rate": float(matched_h.get("room_rate", 2400.0)),
                        "currency": matched_h.get("currency", "THB"),
                        "room_type": matched_h.get("room_type", "Deluxe"),
                        "meal_plan": matched_h.get("meal_plan", "Breakfast"),
                        "is_auto": True
                    })
                st.session_state["qb_hotels"] = new_hotels
                st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
                regenerate_current_itinerary(force=True)
                st.success(f"✅ Created {len(new_hotels)} hotels aligned with multi-city schedule!")
                st.rerun()

        with mc_btn3:
            if st.button("🚐 Sync Inter-City Transfers", key="btn_sync_mc_transfers"):
                dests = st.session_state["qb_destinations"]
                new_transfers = []
                c0 = dests[0]["destination"]
                new_transfers.append({
                    "date": dests[0]["check_in"],
                    "route": f"BKK Airport to {c0} Hotel",
                    "service_type": "Private",
                    "vehicle_category": veh_alloc["category"],
                    "vehicle_type": veh_alloc["vehicle_name"],
                    "vehicle_capacity": veh_alloc["capacity"],
                    "pax": total_pax,
                    "vehicles_required": veh_alloc["required_vehicles"],
                    "rate": 3000.0,
                    "currency": "THB",
                    "is_auto": True
                })
                for idx in range(len(dests) - 1):
                    c_from = dests[idx]["destination"]
                    c_to = dests[idx + 1]["destination"]
                    new_transfers.append({
                        "date": dests[idx]["check_out"],
                        "route": f"{c_from} Hotel to {c_to} Hotel",
                        "service_type": "Private",
                        "vehicle_category": veh_alloc["category"],
                        "vehicle_type": veh_alloc["vehicle_name"],
                        "vehicle_capacity": veh_alloc["capacity"],
                        "pax": total_pax,
                        "vehicles_required": veh_alloc["required_vehicles"],
                        "rate": 2500.0,
                        "currency": "THB",
                        "is_auto": True
                    })
                cN = dests[-1]["destination"]
                new_transfers.append({
                    "date": dests[-1]["check_out"],
                    "route": f"{cN} Hotel to BKK Airport",
                    "service_type": "Private",
                    "vehicle_category": veh_alloc["category"],
                    "vehicle_type": veh_alloc["vehicle_name"],
                    "vehicle_capacity": veh_alloc["capacity"],
                    "pax": total_pax,
                    "vehicles_required": veh_alloc["required_vehicles"],
                    "rate": 3000.0,
                    "currency": "THB",
                    "is_auto": True
                })
                st.session_state["qb_transfers"] = new_transfers
                st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
                regenerate_current_itinerary(force=True)
                st.success(f"✅ Generated {len(new_transfers)} transfer routes including inter-city!")
                st.rerun()

    # =========================================================================
    # CENTRAL INTELLIGENT ALLOCATIONS (Requirements 3, 4, 7)
    # =========================================================================
    room_alloc = models.calculate_hotel_room_allocation(adults, children, infants)
    veh_alloc = models.calculate_vehicle_allocation(total_pax, mode="lowest_cost")
    
    st.markdown(f"""
        <div style="background: #f8fafc; border-left: 4px solid #0b3c5d; border-radius: 6px; padding: 12px 16px; margin: 12px 0; font-size: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <div>
                    <span style="font-weight: 700; color: #0b3c5d;">🧠 Intelligent Allocation Engine:</span>
                    <span style="margin-left: 10px; color: #334155;">🏨 <b>Rooms:</b> {room_alloc['summary']}</span>
                    <span style="margin-left: 15px; color: #334155;">🚐 <b>Vehicle:</b> {veh_alloc['required_vehicles']} &times; {veh_alloc['vehicle_name']} ({veh_alloc['category']}, Cap: {veh_alloc['capacity']} pax)</span>
                    <span style="margin-left: 15px; color: #334155;">🗓️ <b>Program:</b> {days} Days / {nights} Nights</span>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    btn_bar1, btn_bar2, btn_bar3 = st.columns([2.0, 1.8, 1.2])
    with btn_bar1:
        if st.button("⚡ Auto-Allocate & Optimize All Services", type="primary", use_container_width=True):
            auto_plan = models.suggest_itinerary_services(
                destination=sel_dest,
                start_date=start_date,
                return_date=end_date,
                adults=adults,
                children=children,
                infants=infants,
                hotels_catalog=hotels_catalog,
                transfers_catalog=transfers_catalog,
                sightseeing_catalog=sightseeing_catalog,
                destinations_list=st.session_state.get("qb_destinations", [])
            )
            st.session_state["qb_hotels"] = auto_plan["hotels"]
            st.session_state["qb_transfers"] = auto_plan["transfers"]
            st.session_state["qb_sightseeing"] = auto_plan["sightseeing"]
            st.session_state["qb_itinerary_days"] = auto_plan["itinerary_days"]
            st.session_state["qb_itinerary_edited"] = False
            st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
            st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
            st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1
            st.session_state["itin_rev"] = st.session_state.get("itin_rev", 0) + 1
            st.success(f"✅ All services auto-allocated for {adults} Adults, {children} Children ({days} Days / {nights} Nights)!")
            st.rerun()
            
    with btn_bar2:
        if st.button("🔄 Sync Dates, Quantities & Rates from Master", use_container_width=True):
            sync_dates_and_pax(refresh_rates=True, force_refresh_itinerary=True)
            st.success("✅ Dates, allocations, master rates, and itinerary synchronized!")
            st.rerun()
            
    with btn_bar3:
        if is_edit_mode:
            if st.button("✕ Exit Edit Mode", use_container_width=True):
                st.session_state["qb_edit_mode"] = False
                st.session_state["qb_edit_quote_id"] = None
                init_builder_state()
                st.rerun()

    # =========================================================================
    # 2. HOTEL ACCOMMODATIONS (Requirement 3 - Room Allocation & Rate Bug Fix)
    # =========================================================================
    st.markdown("### 🏨 2. Hotel Accommodations")
    st.caption("Pricing Basis: **Per Room / Per Night**. Rate fetching matches Hotel + Room Category + Date Validity + Meal Plan.")
    
    total_manual_rooms = sum(h.get("rooms", 1) for h in st.session_state["qb_hotels"])
    if total_manual_rooms < room_alloc["required_rooms"]:
        st.warning(f"⚠️ **Occupancy Warning**: {adults} Adults and {children} Children require at least **{room_alloc['required_rooms']} rooms** under standard hotel occupancy. You currently have {total_manual_rooms} room(s) allocated.")

    h_to_delete = []
    
    # Table header
    hth1, hth2, hth3, hth4, hth5, hth6, hth7, hth8 = st.columns([2.6, 1.2, 1.2, 0.8, 0.8, 1.2, 1.2, 0.5])
    with hth1: st.markdown("<b style='font-size:11px; color:#475569;'>HOTEL & ROOM CATEGORY</b>", unsafe_allow_html=True)
    with hth2: st.markdown("<b style='font-size:11px; color:#475569;'>CHECK-IN</b>", unsafe_allow_html=True)
    with hth3: st.markdown("<b style='font-size:11px; color:#475569;'>CHECK-OUT</b>", unsafe_allow_html=True)
    with hth4: st.markdown("<b style='font-size:11px; color:#475569;'>ROOMS</b>", unsafe_allow_html=True)
    with hth5: st.markdown("<b style='font-size:11px; color:#475569;'>NIGHTS</b>", unsafe_allow_html=True)
    with hth6: st.markdown("<b style='font-size:11px; color:#475569;'>RATE/NIGHT</b>", unsafe_allow_html=True)
    with hth7: st.markdown("<b style='font-size:11px; color:#475569;'>TOTAL AMOUNT</b>", unsafe_allow_html=True)
    with hth8: st.write("")

    htl_rev = st.session_state.get("htl_rev", 0)
    for idx, h in enumerate(st.session_state["qb_hotels"]):
        with st.container():
            hc1, hc2, hc3, hc4, hc5, hc6, hc7, hc8 = st.columns([2.6, 1.2, 1.2, 0.8, 0.8, 1.2, 1.2, 0.5])
            
            with hc1:
                # Master options format: Hotel Name – Destination – Room Category – Rate/Night – Meal Plan
                hotel_options = ["-- Custom Hotel Entry --"] + [
                    f"{item['hotel_name']} – {item['destination']} – {item['room_type']} – ฿{float(item['room_rate']):,.2f}/Night – {item['meal_plan']}"
                    for item in hotels_catalog
                ]
                
                # Determine default selection
                cur_hname = h.get("hotel_name", "")
                cur_rtype = h.get("room_type", "")
                matched_idx = 0
                for opt_idx, opt in enumerate(hotel_options):
                    if cur_hname and cur_hname in opt and (not cur_rtype or cur_rtype in opt):
                        matched_idx = opt_idx
                        break
                        
                sel_master = st.selectbox(
                    f"Hotel Master #{idx+1}",
                    hotel_options,
                    index=matched_idx,
                    key=f"h_master_{idx}_{htl_rev}",
                    label_visibility="collapsed"
                )
                
                # Check if user switched master selection
                last_sel_key = f"h_last_sel_{idx}_{htl_rev}"
                if st.session_state.get(last_sel_key) != sel_master:
                    st.session_state[last_sel_key] = sel_master
                    if sel_master != "-- Custom Hotel Entry --":
                        parts = sel_master.split(" – ")
                        sel_h_name = parts[0].strip()
                        sel_h_dest = parts[1].strip() if len(parts) > 1 else ""
                        sel_h_rtype = parts[2].strip() if len(parts) > 2 else ""
                        
                        matched_rate = models.fetch_applicable_hotel_rate(
                            hotels_catalog=hotels_catalog,
                            hotel_name=sel_h_name,
                            room_type=sel_h_rtype,
                            travel_date=h.get("check_in", start_date),
                            destination=sel_h_dest
                        )
                        
                        if matched_rate:
                            h["hotel_name"] = matched_rate["hotel_name"]
                            h["destination"] = matched_rate.get("destination", sel_dest)
                            h["room_type"] = matched_rate["room_type"]
                            h["meal_plan"] = matched_rate.get("meal_plan", "Breakfast")
                            h["rate"] = float(matched_rate["room_rate"])
                            h["currency"] = matched_rate.get("currency", "THB")
                            st.session_state[f"h_name_{idx}_{htl_rev}"] = matched_rate["hotel_name"]
                            st.session_state[f"h_rate_{idx}_{htl_rev}"] = float(matched_rate["room_rate"])
                        else:
                            h["hotel_name"] = sel_h_name
                            h["room_type"] = sel_h_rtype
                            st.session_state[f"h_name_{idx}_{htl_rev}"] = sel_h_name
                            
                custom_name = st.text_input(
                    f"Name #{idx+1}",
                    value=h.get("hotel_name", "Holiday Inn Pattaya"),
                    key=f"h_name_{idx}_{htl_rev}",
                    label_visibility="collapsed"
                )
                h["hotel_name"] = custom_name
                
            with hc2:
                cin = st.date_input(f"Check-In #{idx+1}", value=h.get("check_in", start_date), key=f"h_in_{idx}_{htl_rev}", label_visibility="collapsed")
                h["check_in"] = cin
            with hc3:
                cout = st.date_input(f"Check-Out #{idx+1}", value=h.get("check_out", end_date), key=f"h_out_{idx}_{htl_rev}", label_visibility="collapsed")
                h["check_out"] = cout
            with hc4:
                rooms = st.number_input(f"Rooms #{idx+1}", min_value=1, max_value=100, value=h.get("rooms", room_alloc["required_rooms"]), key=f"h_rooms_{idx}_{htl_rev}", label_visibility="collapsed")
                if rooms != room_alloc["required_rooms"]:
                    h["is_auto"] = False
                h["rooms"] = rooms
            with hc5:
                calc_h_nights = max(1, (h["check_out"] - h["check_in"]).days) if h.get("check_out") and h.get("check_in") else nights or 1
                nts = st.number_input(f"Nights #{idx+1}", min_value=1, max_value=60, value=calc_h_nights, key=f"h_nts_{idx}_{htl_rev}", label_visibility="collapsed")
                h["nights"] = nts
            with hc6:
                rate = st.number_input(f"Rate/Nt #{idx+1}", min_value=0.0, value=float(h.get("rate", 2500.0)), step=100.0, key=f"h_rate_{idx}_{htl_rev}", label_visibility="collapsed")
                h["rate"] = rate
            with hc7:
                line_cost = rooms * nts * rate
                badge = "<span style='background:#dbeafe; color:#1e40af; font-size:9px; padding:2px 5px; border-radius:3px;'>AUTO</span>" if h.get("is_auto", True) else "<span style='background:#fef3c7; color:#92400e; font-size:9px; padding:2px 5px; border-radius:3px;'>MANUAL</span>"
                st.markdown(f"<div style='padding-top: 6px; font-weight: 700; color: #0b3c5d;'>฿ {line_cost:,.2f} {badge}</div>", unsafe_allow_html=True)
            with hc8:
                if st.button("✕", key=f"h_del_{idx}", help="Remove hotel"):
                    h_to_delete.append(idx)
                    
    for idx in sorted(h_to_delete, reverse=True):
        st.session_state["qb_hotels"].pop(idx)
    if h_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
        st.rerun()
        
    h_btn_c1, h_btn_c2 = st.columns([1.5, 2.5])
    with h_btn_c1:
        if st.button("➕ Add Hotel", key="btn_add_hotel"):
            st.session_state["qb_hotels"].append({
                "hotel_name": "Berkeley Hotel Pratunam",
                "destination": sel_dest,
                "room_type": "Deluxe",
                "meal_plan": "Breakfast",
                "check_in": start_date,
                "check_out": end_date,
                "rooms": room_alloc["required_rooms"],
                "nights": nights or 1,
                "rate": 2400.0,
                "currency": "THB",
                "is_auto": True
            })
            regenerate_current_itinerary(force=True)
            st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
            st.rerun()
    with h_btn_c2:
        if st.button("⚡ Auto-Allocate Room Quantities", key="btn_auto_rooms"):
            for idx, h in enumerate(st.session_state["qb_hotels"]):
                h["rooms"] = room_alloc["required_rooms"]
                h["is_auto"] = True
            st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
            st.success(f"Rooms re-allocated to {room_alloc['required_rooms']} room(s) based on {adults} Adults, {children} Children.")
            st.rerun()

    # =========================================================================
    # 3. GROUND TRANSPORTATION & TRANSFERS (Requirement 4 - Vehicle Selection)
    # =========================================================================
    st.markdown("### 🚐 3. Ground Transportation & Transfers")
    st.caption("Pricing Basis: **Per Vehicle**. Required Vehicles = $\\lceil \\text{Total Pax} / \\text{Vehicle Capacity} \\rceil$. Formula: $\\text{Vehicles} \\times \\text{Rate}$.")

    t_to_delete = []
    
    # Table header
    tth1, tth2, tth3, tth4, tth5, tth6, tth7, tth8 = st.columns([1.3, 2.4, 1.2, 0.7, 0.8, 1.1, 1.2, 0.5])
    with tth1: st.markdown("<b style='font-size:11px; color:#475569;'>SERVICE DATE</b>", unsafe_allow_html=True)
    with tth2: st.markdown("<b style='font-size:11px; color:#475569;'>ROUTE & PICKUP / DROP</b>", unsafe_allow_html=True)
    with tth3: st.markdown("<b style='font-size:11px; color:#475569;'>VEHICLE CATEGORY</b>", unsafe_allow_html=True)
    with tth4: st.markdown("<b style='font-size:11px; color:#475569;'>PAX</b>", unsafe_allow_html=True)
    with tth5: st.markdown("<b style='font-size:11px; color:#475569;'>VEHICLES</b>", unsafe_allow_html=True)
    with tth6: st.markdown("<b style='font-size:11px; color:#475569;'>RATE/VEHICLE</b>", unsafe_allow_html=True)
    with tth7: st.markdown("<b style='font-size:11px; color:#475569;'>TOTAL AMOUNT</b>", unsafe_allow_html=True)
    with tth8: st.write("")

    fleet_categories = {
        "Sedan": 3,
        "SUV": 4,
        "Innova": 6,
        "Van": 9,
        "Mini Bus": 18,
        "Coach": 35,
        "Large Coach": 45
    }

    # If transfers list became empty, initialize it
    if not st.session_state["qb_transfers"]:
        st.session_state["qb_transfers"] = [
            {
                "date": start_date,
                "route": f"BKK Airport to {sel_dest} Hotel",
                "service_type": "Private",
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": total_pax,
                "vehicle_capacity": veh_alloc["capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 3000.0,
                "currency": "THB",
                "is_auto": True
            },
            {
                "date": end_date,
                "route": f"{sel_dest} Hotel to BKK Airport",
                "service_type": "Private",
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": total_pax,
                "vehicle_capacity": veh_alloc["capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 3000.0,
                "currency": "THB",
                "is_auto": True
            }
        ]

    trf_rev = st.session_state.get("trf_rev", 0)
    for idx, t in enumerate(st.session_state["qb_transfers"]):
        with st.container():
            tc1, tc2, tc3, tc4, tc5, tc6, tc7, tc8 = st.columns([1.3, 2.4, 1.2, 0.7, 0.8, 1.1, 1.2, 0.5])
            
            with tc1:
                t_date = st.date_input(f"Date #{idx+1}", value=t.get("date", start_date), key=f"t_date_{idx}_{trf_rev}", label_visibility="collapsed")
                t["date"] = t_date
                
            with tc2:
                trf_options = ["-- Custom Route Entry --"] + [
                    f"{item['pickup_location']} to {item['drop_location']} – ฿{float(item['rate_per_vehicle']):,.2f} ({item['transfer_type']})"
                    for item in transfers_catalog
                ]
                
                cur_route = t.get("route", "")
                cur_opt_idx = 0
                for opt_idx, opt in enumerate(trf_options):
                    if cur_route and cur_route in opt:
                        cur_opt_idx = opt_idx
                        break
                        
                sel_trf = st.selectbox(f"Pick Transfer #{idx+1}", trf_options, index=cur_opt_idx, key=f"t_master_{idx}_{trf_rev}", label_visibility="collapsed")
                
                last_trf_key = f"t_last_sel_{idx}_{trf_rev}"
                if st.session_state.get(last_trf_key) != sel_trf:
                    st.session_state[last_trf_key] = sel_trf
                    if sel_trf != "-- Custom Route Entry --":
                        matched_trf = next((item for item in transfers_catalog if f"{item['pickup_location']} to {item['drop_location']}" in sel_trf), None)
                        if matched_trf:
                            new_route = f"{matched_trf['pickup_location']} to {matched_trf['drop_location']}"
                            t["route"] = new_route
                            t["rate"] = float(matched_trf["rate_per_vehicle"])
                            t["service_type"] = matched_trf["transfer_type"]
                            st.session_state[f"t_route_{idx}_{trf_rev}"] = new_route
                            st.session_state[f"t_rate_{idx}_{trf_rev}"] = float(matched_trf["rate_per_vehicle"])
                            
                route_text = st.text_input(f"Route #{idx+1}", value=t.get("route", "BKK Airport to Pattaya Hotel"), key=f"t_route_{idx}_{trf_rev}", label_visibility="collapsed")
                t["route"] = route_text
                
            with tc3:
                cur_cat = t.get("vehicle_category", veh_alloc["category"])
                cat_keys = list(fleet_categories.keys())
                cat_idx = cat_keys.index(cur_cat) if cur_cat in cat_keys else 3
                sel_cat = st.selectbox(f"Vehicle #{idx+1}", cat_keys, index=cat_idx, key=f"t_vcat_{idx}_{trf_rev}", label_visibility="collapsed")
                t["vehicle_category"] = sel_cat
                cap_val = fleet_categories[sel_cat]
                t["vehicle_capacity"] = cap_val
                
            with tc4:
                pax_val = st.number_input(f"Pax #{idx+1}", min_value=1, max_value=200, value=t.get("pax", total_pax), key=f"t_pax_{idx}_{trf_rev}", label_visibility="collapsed")
                t["pax"] = pax_val
                
            with tc5:
                auto_vehs = math.ceil(pax_val / cap_val)
                def_vehs = t.get("vehicles_required", auto_vehs)
                vehs = st.number_input(f"Vehicles #{idx+1}", min_value=1, max_value=30, value=def_vehs, key=f"t_veh_{idx}_{trf_rev}", label_visibility="collapsed")
                if vehs != auto_vehs:
                    t["is_auto"] = False
                t["vehicles_required"] = vehs
                if vehs * cap_val < pax_val:
                    st.caption("<span style='color:#dc2626; font-size:9.5px;'>⚠️ Under-capacity</span>", unsafe_allow_html=True)
                    
            with tc6:
                t_rate = st.number_input(f"Rate #{idx+1}", min_value=0.0, value=float(t.get("rate", 3000.0)), step=100.0, key=f"t_rate_{idx}_{trf_rev}", label_visibility="collapsed")
                t["rate"] = t_rate
                
            with tc7:
                line_cost = vehs * t_rate
                badge = "<span style='background:#dbeafe; color:#1e40af; font-size:9px; padding:2px 5px; border-radius:3px;'>AUTO</span>" if t.get("is_auto", True) else "<span style='background:#fef3c7; color:#92400e; font-size:9px; padding:2px 5px; border-radius:3px;'>MANUAL</span>"
                st.markdown(f"<div style='padding-top: 6px; font-weight: 700; color: #0b3c5d;'>฿ {line_cost:,.2f} {badge}</div>", unsafe_allow_html=True)
                
            with tc8:
                if st.button("✕", key=f"t_del_{idx}", help="Remove transfer"):
                    t_to_delete.append(idx)
                    
    for idx in sorted(t_to_delete, reverse=True):
        st.session_state["qb_transfers"].pop(idx)
    if t_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
        st.rerun()
        
    t_btn_c1, t_btn_c2 = st.columns([1.5, 2.5])
    with t_btn_c1:
        if st.button("➕ Add Transfer", key="btn_add_transfer"):
            st.session_state["qb_transfers"].append({
                "date": end_date,
                "route": f"Pattaya Hotel to BKK Airport",
                "service_type": "Private",
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": total_pax,
                "vehicle_capacity": veh_alloc["capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 3000.0,
                "currency": "THB",
                "is_auto": True
            })
            regenerate_current_itinerary(force=True)
            st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
            st.rerun()
    with t_btn_c2:
        if st.button("⚡ Optimize Fleet to Lowest Cost", key="btn_opt_fleet"):
            for idx, t in enumerate(st.session_state["qb_transfers"]):
                t["vehicle_category"] = veh_alloc["category"]
                t["vehicle_capacity"] = veh_alloc["capacity"]
                t["vehicles_required"] = veh_alloc["required_vehicles"]
                t["is_auto"] = True
            st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1
            st.success(f"Optimized to {veh_alloc['required_vehicles']} &times; {veh_alloc['vehicle_name']} ({veh_alloc['category']}, Cap: {veh_alloc['capacity']} pax).")
            st.rerun()

    # =========================================================================
    # 4. SIGHTSEEING ATTRACTIONS & TOURS (Requirement 5 - Separate Components)
    # =========================================================================
    st.markdown("### 🏛️ 4. Sightseeing Attractions & Tours")
    st.caption("Pricing Basis: **Passenger Tickets** (Adult, Child, Infant) + **Transportation** (Separate Vehicle Allocation).")

    s_to_delete = []

    if not st.session_state.get("qb_sightseeing"):
        st.info("ℹ️ **No sightseeing attractions or tours added.** (This quotation is configured for **Hotel Accommodations & Ground Transfers only**). Click **➕ Add Sightseeing Attraction** below if you wish to add tours.")
    else:
        # Table header
        sth1, sth2, sth3, sth4, sth5, sth6, sth7, sth8 = st.columns([1.2, 2.3, 1.1, 1.4, 1.2, 1.0, 1.3, 0.5])
        with sth1: st.markdown("<b style='font-size:11px; color:#475569;'>SERVICE DATE</b>", unsafe_allow_html=True)
        with sth2: st.markdown("<b style='font-size:11px; color:#475569;'>ATTRACTION & TOUR</b>", unsafe_allow_html=True)
        with sth3: st.markdown("<b style='font-size:11px; color:#475569;'>PRICING BASIS</b>", unsafe_allow_html=True)
        with sth4: st.markdown("<b style='font-size:11px; color:#475569;'>PAX TICKET QUANTITIES</b>", unsafe_allow_html=True)
        with sth5: st.markdown("<b style='font-size:11px; color:#475569;'>TICKET RATES (A/C)</b>", unsafe_allow_html=True)
        with sth6: st.markdown("<b style='font-size:11px; color:#475569;'>VEHICLE CHARGE</b>", unsafe_allow_html=True)
        with sth7: st.markdown("<b style='font-size:11px; color:#475569;'>TOTAL AMOUNT</b>", unsafe_allow_html=True)
        with sth8: st.write("")

        sgt_rev = st.session_state.get("sgt_rev", 0)
        for idx, s in enumerate(st.session_state["qb_sightseeing"]):
            with st.container():
                sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8 = st.columns([1.2, 2.3, 1.1, 1.4, 1.2, 1.0, 1.3, 0.5])
                
                with sc1:
                    s_date = st.date_input(f"Date #{idx+1}", value=s.get("date", start_date + timedelta(days=1)), key=f"s_date_{idx}_{sgt_rev}", label_visibility="collapsed")
                    s["date"] = s_date
                    
                with sc2:
                    sgt_options = ["-- Custom Tour Entry --"] + [
                        f"{item['attraction_name']} ({item['destination']}) – [{item['rate_basis']}]"
                        for item in sightseeing_catalog
                    ]
                    
                    cur_tour = s.get("attraction_name", "")
                    cur_opt_idx = 0
                    for opt_idx, opt in enumerate(sgt_options):
                        if cur_tour and cur_tour in opt:
                            cur_opt_idx = opt_idx
                            break
                            
                    sel_sgt = st.selectbox(f"Pick Tour #{idx+1}", sgt_options, index=cur_opt_idx, key=f"s_master_{idx}_{sgt_rev}", label_visibility="collapsed")
                    
                    last_sgt_key = f"s_last_sel_{idx}_{sgt_rev}"
                    if st.session_state.get(last_sgt_key) != sel_sgt:
                        st.session_state[last_sgt_key] = sel_sgt
                        if sel_sgt != "-- Custom Tour Entry --":
                            matched_sgt = next((item for item in sightseeing_catalog if item['attraction_name'] in sel_sgt), None)
                            if matched_sgt:
                                s["attraction_name"] = matched_sgt["attraction_name"]
                                s["destination"] = matched_sgt.get("destination", sel_dest)
                                s["category"] = matched_sgt.get("ticket_category", "Standard")
                                s["rate_basis"] = matched_sgt.get("rate_basis", "Per Person")
                                s["adult_rate"] = float(matched_sgt.get("adult_rate", 800.0))
                                s["child_rate"] = float(matched_sgt.get("child_rate", 400.0))
                                s["infant_rate"] = float(matched_sgt.get("infant_rate", 0.0))
                                s["vehicle_rate"] = float(matched_sgt.get("vehicle_rate", 0.0))
                                
                                st.session_state[f"s_name_{idx}_{sgt_rev}"] = matched_sgt["attraction_name"]
                                st.session_state[f"s_ar_{idx}_{sgt_rev}"] = float(matched_sgt.get("adult_rate", 800.0))
                                st.session_state[f"s_cr_{idx}_{sgt_rev}"] = float(matched_sgt.get("child_rate", 400.0))
                                st.session_state[f"s_vr_{idx}_{sgt_rev}"] = float(matched_sgt.get("vehicle_rate", 0.0))
                                
                    tour_name = st.text_input(f"Tour Name #{idx+1}", value=s.get("attraction_name", "Coral Island Speedboat Tour"), key=f"s_name_{idx}_{sgt_rev}", label_visibility="collapsed")
                    s["attraction_name"] = tour_name
                    
                with sc3:
                    basis = st.selectbox(
                        f"Basis #{idx+1}",
                        ["Per Person", "Per Vehicle", "Combined (Tickets + Vehicle)"],
                        index=0 if s.get("rate_basis") == "Per Person" else (1 if s.get("rate_basis") == "Per Vehicle" else 2),
                        key=f"s_basis_{idx}_{sgt_rev}",
                        label_visibility="collapsed"
                    )
                    s["rate_basis"] = basis
                    
                with sc4:
                    sq1, sq2 = st.columns(2)
                    with sq1:
                        a_q = st.number_input(f"Adults #{idx+1}", min_value=0, max_value=200, value=s.get("adult_qty", adults), key=f"s_aq_{idx}_{sgt_rev}")
                        s["adult_qty"] = a_q
                    with sq2:
                        c_q = st.number_input(f"Kids #{idx+1}", min_value=0, max_value=50, value=s.get("child_qty", children), key=f"s_cq_{idx}_{sgt_rev}")
                        s["child_qty"] = c_q
                        
                with sc5:
                    sr1, sr2 = st.columns(2)
                    with sr1:
                        a_r = st.number_input(f"Adult Rate #{idx+1}", min_value=0.0, value=float(s.get("adult_rate", 800.0)), step=50.0, key=f"s_ar_{idx}_{sgt_rev}")
                        s["adult_rate"] = a_r
                    with sr2:
                        c_r = st.number_input(f"Child Rate #{idx+1}", min_value=0.0, value=float(s.get("child_rate", 400.0)), step=50.0, key=f"s_cr_{idx}_{sgt_rev}")
                        s["child_rate"] = c_r
                        
                with sc6:
                    v_r = st.number_input(f"Veh Rate #{idx+1}", min_value=0.0, value=float(s.get("vehicle_rate", 0.0)), step=100.0, key=f"s_vr_{idx}_{sgt_rev}")
                    s["vehicle_rate"] = v_r
                    if v_r > 0 or basis != "Per Person":
                        v_cnt = max(1, math.ceil(total_pax / s.get("vehicle_capacity", 9)))
                        s["vehicles_required"] = v_cnt
                    else:
                        s["vehicles_required"] = 0
                        
                with sc7:
                    ticket_cost = (a_q * a_r) + (c_q * c_r) + (s.get("infant_qty", 0) * float(s.get("infant_rate", 0)))
                    transport_cost = s.get("vehicles_required", 0) * v_r
                    
                    if basis == "Per Vehicle":
                        line_total = transport_cost
                    elif basis == "Combined (Tickets + Vehicle)" or v_r > 0:
                        line_total = ticket_cost + transport_cost
                    else:
                        line_total = ticket_cost
                        
                    s["total_amount"] = line_total
                    badge = "<span style='background:#dbeafe; color:#1e40af; font-size:9px; padding:2px 5px; border-radius:3px;'>AUTO</span>" if s.get("is_auto", True) else "<span style='background:#fef3c7; color:#92400e; font-size:9px; padding:2px 5px; border-radius:3px;'>MANUAL</span>"
                    st.markdown(f"<div style='padding-top: 24px; font-weight: 700; color: #0b3c5d;'>฿ {line_total:,.2f} {badge}</div>", unsafe_allow_html=True)
                    
                with sc8:
                    st.write("")
                    st.write("")
                    if st.button("✕", key=f"s_del_{idx}", help="Remove tour"):
                        s_to_delete.append(idx)
                        
    for idx in sorted(s_to_delete, reverse=True):
        st.session_state["qb_sightseeing"].pop(idx)
    if s_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1
        st.rerun()
        
    s_btn_c1, s_btn_c2 = st.columns([1.6, 2.4])
    with s_btn_c1:
        if st.button("➕ Add Sightseeing Attraction", key="btn_add_tour"):
            st.session_state["qb_sightseeing"].append({
                "date": start_date + timedelta(days=1),
                "attraction_name": "Coral Island Speedboat Tour",
                "destination": sel_dest,
                "category": "Standard",
                "rate_basis": "Per Person",
                "adult_qty": adults,
                "adult_rate": 800.0,
                "child_qty": children,
                "child_rate": 400.0,
                "infant_qty": infants,
                "infant_rate": 0.0,
                "vehicle_category": "Van",
                "vehicle_type": "Toyota Commuter VIP",
                "vehicle_capacity": 9,
                "vehicles_required": 0,
                "vehicle_rate": 0.0,
                "currency": "THB",
                "is_auto": True
            })
            regenerate_current_itinerary(force=True)
            st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1
            st.rerun()
    with s_btn_c2:
        if st.session_state.get("qb_sightseeing"):
            if st.button("🗑️ Clear All Tours (Hotel & Transfer Only)", key="btn_clear_all_tours", help="Remove all sightseeing tours if client only needs Hotel and Transfers"):
                st.session_state["qb_sightseeing"] = []
                regenerate_current_itinerary(force=True)
                st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1
                st.rerun()

    # =========================================================================
    # 5. DYNAMIC DAY-WISE TOUR ITINERARY & PROGRAM (Requirement 6)
    # =========================================================================
    st.markdown("### 🗺️ 5. Day-Wise Tour Itinerary & Program")
    st.caption("Dynamically generated from actual entered services (Hotels, Transfers, Sightseeing). Supports manual overrides with edit preservation.")

    cur_itin = st.session_state.get("qb_itinerary_days", [])
    if not cur_itin or len(cur_itin) != days:
        regenerate_current_itinerary(force=True)

    itin_col1, itin_col2 = st.columns([2.0, 2.0])
    with itin_col1:
        if st.button("⚡ Generate Itinerary from Services", use_container_width=True):
            regenerate_current_itinerary(force=True)
            st.success("✅ Itinerary regenerated from entered services!")
            st.rerun()
            
    with itin_col2:
        if st.button("↩️ Reset to Automatic", use_container_width=True):
            regenerate_current_itinerary(force=True)
            st.success("✅ Itinerary reset to default auto-generated program.")
            st.rerun()

    itin_rev = st.session_state.get("itin_rev", 0)
    with st.expander("Preview & Edit Complete Day-by-Day Program Schedule", expanded=True):
        for d_idx, day_item in enumerate(st.session_state["qb_itinerary_days"]):
            st.markdown(f"""
                <div style="background:#f1f5f9; border-left:3px solid #0b3c5d; padding:6px 12px; border-radius:4px; margin-bottom:8px;">
                    <b>📅 {day_item.get('display_date', f'Day {d_idx+1}')}</b> &bull; <span style="color:#0b3c5d; font-weight:600;">{day_item.get('title', '')}</span>
                </div>
            """, unsafe_allow_html=True)
            
            d_c1, d_c2 = st.columns([1.5, 2.5])
            with d_c1:
                new_title = st.text_input(
                    f"Day {day_item.get('day_number', d_idx+1)} Title",
                    value=day_item.get("title", ""),
                    key=f"itin_title_{d_idx}_{itin_rev}"
                )
                if new_title != day_item.get("title"):
                    day_item["title"] = new_title
                    st.session_state["qb_itinerary_edited"] = True
                    
                overnight_txt = day_item.get("overnight", "")
                if overnight_txt:
                    st.caption(f"🏨 <b>Stay:</b> {overnight_txt}", unsafe_allow_html=True)
                    
            with d_c2:
                new_desc = st.text_area(
                    f"Day {day_item.get('day_number', d_idx+1)} Description",
                    value=day_item.get("description", ""),
                    height=70,
                    key=f"itin_desc_{d_idx}_{itin_rev}"
                )
                if new_desc != day_item.get("description"):
                    day_item["description"] = new_desc
                    st.session_state["qb_itinerary_edited"] = True
                    
            st.markdown("<hr style='margin: 4px 0 10px 0; border: none; border-top: 1px dashed #cbd5e1;'>", unsafe_allow_html=True)

    # =========================================================================
    # 6. MARKUP, FINANCIAL POLICY & CENTRAL CALCULATION ENGINE (Requirement 7 & 8)
    # =========================================================================
    st.markdown("### 💰 6. Markup & Financial Policy")
    mcol1, mcol2, mcol3 = st.columns(3)
    
    default_markup_val = selected_agent_dict.get("default_markup_percent", 20.0) if selected_agent_dict else 20.0
    with mcol1:
        markup_type = st.selectbox("Markup Basis", ["Percentage (%)", "Fixed Amount"], index=0)
    with mcol2:
        markup_value = st.number_input("Markup Value", min_value=0.0, value=float(default_markup_val), step=1.0)
    with mcol3:
        rounding_policy = st.selectbox("Rounding Policy", ["Nearest 10", "Nearest 1", "Nearest 100", "None"], index=0)

    office_snapshot = database.get_document_company_snapshot(issuing_office)
    
    payload = {
        "quotation_id": edit_qid if is_edit_mode else "QTN-DRAFT",
        "client_name": st.session_state["qb_client_name"],
        "agent_id": selected_agent_dict["agent_id"] if selected_agent_dict else "DIRECT",
        "agent_name": selected_agent_dict["company_name"] if selected_agent_dict else "Direct Partner",
        "destination": sel_dest,
        "destinations": st.session_state.get("qb_destinations", []),
        "currency": currency,
        "issuing_office": issuing_office,
        "company_snapshot": office_snapshot,
        "travel_start_date": start_date.strftime("%Y-%m-%d"),
        "return_date": end_date.strftime("%Y-%m-%d"),
        "adults": adults,
        "children": children,
        "infants": infants,
        "markup_type": "PERCENTAGE" if "%" in markup_type else "FIXED",
        "markup_value": markup_value,
        "rounding_policy": rounding_policy.replace(" ", "_").upper(),
        "hotels": st.session_state["qb_hotels"],
        "transfers": st.session_state["qb_transfers"],
        "sightseeing": st.session_state["qb_sightseeing"],
        "extra_services": st.session_state["qb_extras"],
        "itinerary_days": st.session_state["qb_itinerary_days"]
    }
    
    calc = models.calculate_quotation_totals(payload)
    
    # SERVICE-WISE FINANCIAL SUMMARY CARD (Requirement 8)
    st.markdown(f"""
        <div style="background: #0b3c5d; color: white; border-radius: 10px; padding: 18px 24px; margin-top: 15px; box-shadow: 0 4px 12px rgba(11,60,93,0.15);">
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 14px; margin-bottom: 12px;">
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">1. Hotel Total</div>
                    <div style="font-size: 17px; font-weight: 700;">{currency} {calc['total_hotel_cost']:,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">2. Transfer Total</div>
                    <div style="font-size: 17px; font-weight: 700;">{currency} {calc['total_transfer_cost']:,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">3. Tour Tickets</div>
                    <div style="font-size: 17px; font-weight: 700;">{currency} {calc.get('total_sightseeing_tickets', 0.0):,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">4. Tour Transport</div>
                    <div style="font-size: 17px; font-weight: 700;">{currency} {calc.get('total_sightseeing_transport', 0.0):,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">Total Net Cost</div>
                    <div style="font-size: 17px; font-weight: 700; color: #6ee7b7;">{currency} {calc['total_net_cost']:,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">Markup Amount</div>
                    <div style="font-size: 17px; font-weight: 700;">{currency} {calc['markup_amount']:,.2f}</div>
                </div>
                <div>
                    <div style="color: #93c5fd; font-size: 11px; text-transform: uppercase;">Selling / Pax</div>
                    <div style="font-size: 17px; font-weight: 700; color: #fde047;">{currency} {calc['selling_per_pax']:,.2f}</div>
                </div>
            </div>
            <div style="border-top: 1px solid rgba(255,255,255,0.2); padding-top: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                <div>
                    <div style="font-size: 15px; font-weight: 700;">GRAND SELLING PRICE ({currency})</div>
                    <div style="font-size: 11px; color: #cbd5e1;">Issued by: <b>{office_snapshot.get('legal_name')}</b> ({issuing_office})</div>
                </div>
                <div style="font-size: 28px; font-weight: 800; color: #fde047;">{currency} {calc['final_selling_price']:,.2f}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # =========================================================================
    # ACTION CONTROLS & SAVE / REVISION LOGIC
    # =========================================================================
    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
    act_col1, act_col2, act_col3, act_col4 = st.columns([1.6, 2.0, 2.0, 1.2])
    
    with act_col1:
        safe_payload = make_json_safe(payload)
        if is_edit_mode:
            if st.button("💾 Update Quotation", type="primary", use_container_width=True):
                database.update_existing_quotation(edit_qid, safe_payload, calc, modified_by="Admin")
                st.success(f"✅ Quotation {edit_qid} updated successfully!")
                st.session_state["last_saved_quote_id"] = edit_qid
        else:
            if st.button("💾 Save Quotation", type="primary", use_container_width=True):
                saved_id = database.save_quotation(safe_payload, calc, status="Draft")
                st.success(f"✅ Quotation saved successfully! ID: **{saved_id}**")
                st.session_state["last_saved_quote_id"] = saved_id
                
    with act_col2:
        current_qid = st.session_state.get("last_saved_quote_id", edit_qid if is_edit_mode else "QTN-2026-DRAFT")
        try:
            pdf_bytes = pdf_generator.generate_quotation_pdf(payload, calc, current_qid, settings, office_snapshot)
            st.download_button(
                label="⬇️ Download PDF Document",
                data=pdf_bytes,
                file_name=f"Quotation_{current_qid}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"PDF Generation Error: {str(e)}")
            
    with act_col3:
        current_qid = st.session_state.get("last_saved_quote_id", edit_qid if is_edit_mode else "QTN-2026-DRAFT")
        wa_text = whatsapp_builder.build_whatsapp_message(payload, calc, current_qid, settings, office_snapshot)
        wa_url = whatsapp_builder.get_whatsapp_web_url(wa_text)
        st.markdown(
            f"""
            <a href="{wa_url}" target="_blank" style="text-decoration:none;">
                <div style="background-color: #25d366; color: white; padding: 9px 16px; border-radius: 8px; text-align: center; font-weight: 600; font-size: 14px;">
                    💬 Open in WhatsApp
                </div>
            </a>
            """,
            unsafe_allow_html=True
        )
        
    with act_col4:
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state["qb_edit_mode"] = False
            st.session_state["qb_edit_quote_id"] = None
            st.session_state["qb_hotels"] = []
            st.session_state["qb_transfers"] = []
            st.session_state["qb_sightseeing"] = []
            st.session_state["qb_itinerary_days"] = []
            # Clear all item widget keys
            for k in list(st.session_state.keys()):
                if k.startswith(("h_", "t_", "s_", "itin_")):
                    del st.session_state[k]
            init_builder_state()
            st.rerun()

    # WhatsApp Text Expander
    with st.expander("📋 View & Copy Formatted WhatsApp Quotation Text", expanded=False):
        st.text_area("WhatsApp Message Text", value=wa_text, height=240)
        st.caption("Select and copy above text to paste directly into any WhatsApp client.")
