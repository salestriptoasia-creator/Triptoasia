"""
TRIPTOASIA DMC - ENHANCED CREATE QUOTATION MODULE (VERSION 3.0)
File: views/quotation_builder.py
Integrated Features (Modules 1-8 & 11):
  1. Manual Sightseeing Date Selection + Start/End Time, Duration & Conflict Warnings
  2. Save Manually Added Items to Master Data (Use Once vs Save to Master w/ Duplicate Check)
  3. Vehicle Master Capacity Integration + Automatic & Manual Vehicle Selection
  4. Combined Pricing Vehicle Breakdown, Sightseeing Vehicle Selection, SIC Mode & Dynamic Descriptions
  5. Destination-Wise Dropdown Filtering (Hotels, Transfers, Sightseeing, Vehicles + Global Services)
  6. Destination Sequence Control (Reorder Up/Down) & Complete Destination-Wise Stay Details
  7. Comprehensive Mandatory Field Validation (Inline Red Errors + Summary + Draft vs Issue)
  8. WhatsApp Quotation Preview & Dynamic Destination-Wise Night Distribution
  9. Issued Quotation Version Protection (Auto New Revision R0 -> R1)
"""

import streamlit as st
from datetime import datetime, date, time as dt_time, timedelta
import hashlib
import math
import database
import models
import pdf_generator
import whatsapp_builder


# =========================================================================
# HELPERS & STATE INITIALIZATION
# =========================================================================

def make_json_safe(obj):
    """Recursively convert date/datetime/time objects to ISO string format."""
    if isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%d %H:%M:%S")
    elif isinstance(obj, date):
        return obj.strftime("%Y-%m-%d")
    elif isinstance(obj, dt_time):
        return obj.strftime("%H:%M")
    elif isinstance(obj, dict):
        return {k: make_json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_json_safe(elem) for elem in obj]
    return obj


def _parse_time_obj(t_val, default_h=9, default_m=0):
    if isinstance(t_val, dt_time):
        return t_val
    if isinstance(t_val, str) and t_val.strip():
        for fmt in ("%H:%M", "%H:%M:%S"):
            try:
                return datetime.strptime(t_val.strip(), fmt).time()
            except Exception:
                pass
    return dt_time(default_h, default_m)


def _current_user_name():
    u = st.session_state.get("user") or {}
    return u.get("employee_name") or u.get("username") or "Staff"


def init_builder_state():
    today = date.today()
    default_start = today + timedelta(days=1)
    default_end = today + timedelta(days=5)

    for rev_key in ("htl_rev", "trf_rev", "sgt_rev", "itin_rev", "date_rev", "mc_rev"):
        if rev_key not in st.session_state:
            st.session_state[rev_key] = 0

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
        st.session_state["qb_destination"] = "Pattaya & Bangkok"
    if "qb_client_name" not in st.session_state:
        st.session_state["qb_client_name"] = ""
    if "qb_selected_agent_id" not in st.session_state:
        st.session_state["qb_selected_agent_id"] = "DIRECT"
    if "qb_edit_status" not in st.session_state:
        st.session_state["qb_edit_status"] = "Draft"
    if "qb_conflict_override" not in st.session_state:
        st.session_state["qb_conflict_override"] = False

    if "qb_destinations" not in st.session_state:
        s_d = st.session_state["qb_start_date"]
        st.session_state["qb_destinations"] = [
            {"destination_sequence": 1, "destination": "Pattaya", "nights": 2, "check_in": s_d, "check_out": s_d + timedelta(days=2)},
            {"destination_sequence": 2, "destination": "Bangkok", "nights": 2, "check_in": s_d + timedelta(days=2), "check_out": s_d + timedelta(days=4)}
        ]

    s_d = st.session_state["qb_start_date"]
    veh_alloc = models.calculate_vehicle_allocation(
        max(1, st.session_state["qb_adults"] + st.session_state["qb_children"] + st.session_state["qb_infants"])
    )

    if "qb_hotels" not in st.session_state:
        st.session_state["qb_hotels"] = [
            {
                "hotel_name": "Holiday Inn Pattaya",
                "destination": "Pattaya",
                "room_type": "Standard",
                "meal_plan": "Breakfast",
                "check_in": s_d,
                "check_out": s_d + timedelta(days=2),
                "rooms": 1,
                "nights": 2,
                "rate": 2000.0,
                "currency": "THB",
                "is_auto": True,
                "save_to_master": False
            },
            {
                "hotel_name": "Berkeley Hotel Pratunam",
                "destination": "Bangkok",
                "room_type": "Deluxe",
                "meal_plan": "Breakfast",
                "check_in": s_d + timedelta(days=2),
                "check_out": s_d + timedelta(days=4),
                "rooms": 1,
                "nights": 2,
                "rate": 2400.0,
                "currency": "THB",
                "is_auto": True,
                "save_to_master": False
            }
        ]

    if "qb_transfers" not in st.session_state:
        st.session_state["qb_transfers"] = [
            {
                "date": s_d,
                "destination": "Pattaya",
                "route": "BKK Airport to Pattaya Hotel",
                "service_type": "Private",
                "vehicle_id": veh_alloc.get("vehicle_id", ""),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": 2,
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 3000.0,
                "currency": "THB",
                "pickup_time": "14:00",
                "is_auto": True,
                "save_to_master": False
            },
            {
                "date": s_d + timedelta(days=2),
                "destination": "Pattaya & Bangkok",
                "route": "Pattaya Hotel to Bangkok Hotel",
                "service_type": "Private",
                "vehicle_id": veh_alloc.get("vehicle_id", ""),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": 2,
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 2500.0,
                "currency": "THB",
                "pickup_time": "11:00",
                "is_auto": True,
                "save_to_master": False
            },
            {
                "date": s_d + timedelta(days=4),
                "destination": "Bangkok",
                "route": "Bangkok Hotel to BKK Airport",
                "service_type": "Private",
                "vehicle_id": veh_alloc.get("vehicle_id", ""),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": 2,
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 1500.0,
                "currency": "THB",
                "pickup_time": "12:00",
                "is_auto": True,
                "save_to_master": False
            }
        ]

    if "qb_sightseeing" not in st.session_state:
        st.session_state["qb_sightseeing"] = [
            {
                "date": s_d + timedelta(days=1),
                "activity_date": s_d + timedelta(days=1),
                "start_time": "09:00",
                "end_time": "14:00",
                "duration_minutes": 300,
                "attraction_name": "Coral Island Speedboat Tour",
                "destination": "Pattaya",
                "category": "Standard",
                "rate_basis": "Per Person – SIC",
                "pricing_basis": "Per Person – SIC",
                "service_description": "Seat-in-Coach Transfer",
                "adult_qty": 2,
                "adult_rate": 800.0,
                "child_qty": 0,
                "child_rate": 400.0,
                "infant_qty": 0,
                "infant_rate": 0.0,
                "vehicle_id": "",
                "vehicle_category": "",
                "vehicle_type": "",
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": 0,
                "vehicle_quantity": 0,
                "vehicle_rate": 0.0,
                "vehicle_mode": "Auto",
                "currency": "THB",
                "is_auto": True,
                "save_to_master": False
            }
        ]

    if "qb_extras" not in st.session_state:
        st.session_state["qb_extras"] = []
    if "qb_itinerary_days" not in st.session_state:
        st.session_state["qb_itinerary_days"] = []
    if "qb_itinerary_edited" not in st.session_state:
        st.session_state["qb_itinerary_edited"] = False


def sync_multi_city_schedule():
    """Recalculates sequential destination_sequence & dates for all destinations in qb_destinations."""
    s_date = st.session_state.get("qb_start_date", date.today() + timedelta(days=1))
    cur_in = s_date
    tot_nights = 0
    dests = st.session_state.get("qb_destinations", [])
    for idx, d in enumerate(dests):
        nts = max(1, int(d.get("nights", 1)))
        d["destination_sequence"] = idx + 1
        d["check_in"] = cur_in
        d["check_out"] = cur_in + timedelta(days=nts)
        d["nights"] = nts
        cur_in = d["check_out"]
        tot_nights += nts
    if dests and st.session_state.get("qb_end_date") != cur_in:
        st.session_state["qb_end_date"] = cur_in
        st.session_state["date_rev"] = st.session_state.get("date_rev", 0) + 1
    if dests:
        st.session_state["qb_destination"] = " & ".join(d["destination"] for d in dests)
    return cur_in, tot_nights


def sync_transfers_to_destination_sequence(transfers_catalog=None, vehicles_catalog=None):
    """Recalculates arrival, inter-city, and departure transfers strictly following destination_sequence."""
    dests = st.session_state.get("qb_destinations", [])
    if not dests:
        return
    adults = int(st.session_state.get("qb_adults", 2))
    children = int(st.session_state.get("qb_children", 0))
    infants = int(st.session_state.get("qb_infants", 0))
    total_pax = max(1, adults + children + infants)
    trf_cat = transfers_catalog if transfers_catalog is not None else database.get_master_data("transfer_rate_master")
    veh_cat = vehicles_catalog if vehicles_catalog is not None else database.get_master_data("vehicle_master")
    veh_alloc = models.calculate_vehicle_allocation(total_pax, vehicles_catalog=veh_cat, destination=dests[0]["destination"])

    def _rate_for(p_kw, d_kw, default_r):
        m = next((
            t for t in trf_cat
            if p_kw.lower() in str(t.get("pickup_location", "")).lower()
            and d_kw.lower() in str(t.get("drop_location", "")).lower()
        ), None)
        if not m:
            m = next((
                t for t in trf_cat
                if d_kw.lower() in str(t.get("pickup_location", "")).lower()
                and p_kw.lower() in str(t.get("drop_location", "")).lower()
            ), None)
        return float(m.get("rate_per_vehicle", default_r)) if m else default_r

    new_transfers = []
    c0 = dests[0]["destination"]
    new_transfers.append({
        "date": dests[0]["check_in"],
        "destination": c0,
        "route": f"BKK Airport to {c0} Hotel",
        "service_type": "Private",
        "vehicle_id": veh_alloc.get("vehicle_id", ""),
        "vehicle_category": veh_alloc["category"],
        "vehicle_type": veh_alloc["vehicle_name"],
        "vehicle_capacity": veh_alloc["recommended_capacity"],
        "vehicle_max_capacity": veh_alloc["max_capacity"],
        "pax": total_pax,
        "vehicles_required": veh_alloc["required_vehicles"],
        "rate": _rate_for("airport", c0, 3000.0 if c0.lower() != "bangkok" else 1500.0),
        "currency": "THB",
        "pickup_time": "14:00",
        "is_auto": True,
        "save_to_master": False
    })

    for idx in range(len(dests) - 1):
        c_from = dests[idx]["destination"]
        c_to = dests[idx + 1]["destination"]
        new_transfers.append({
            "date": dests[idx]["check_out"],
            "destination": f"{c_from} & {c_to}",
            "route": f"{c_from} Hotel to {c_to} Hotel",
            "service_type": "Private",
            "vehicle_id": veh_alloc.get("vehicle_id", ""),
            "vehicle_category": veh_alloc["category"],
            "vehicle_type": veh_alloc["vehicle_name"],
            "vehicle_capacity": veh_alloc["recommended_capacity"],
            "vehicle_max_capacity": veh_alloc["max_capacity"],
            "pax": total_pax,
            "vehicles_required": veh_alloc["required_vehicles"],
            "rate": _rate_for(c_from, c_to, 2500.0),
            "currency": "THB",
            "pickup_time": "11:00",
            "is_auto": True,
            "save_to_master": False
        })

    cN = dests[-1]["destination"]
    new_transfers.append({
        "date": dests[-1]["check_out"],
        "destination": cN,
        "route": f"{cN} Hotel to BKK Airport",
        "service_type": "Private",
        "vehicle_id": veh_alloc.get("vehicle_id", ""),
        "vehicle_category": veh_alloc["category"],
        "vehicle_type": veh_alloc["vehicle_name"],
        "vehicle_capacity": veh_alloc["recommended_capacity"],
        "vehicle_max_capacity": veh_alloc["max_capacity"],
        "pax": total_pax,
        "vehicles_required": veh_alloc["required_vehicles"],
        "rate": _rate_for(cN, "airport", 3000.0 if cN.lower() != "bangkok" else 1500.0),
        "currency": "THB",
        "pickup_time": "12:00",
        "is_auto": True,
        "save_to_master": False
    })

    st.session_state["qb_transfers"] = new_transfers
    st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1


def regenerate_current_itinerary(force=False):
    """Regenerates day-wise tour itinerary dynamically following destination_sequence."""
    s_date = st.session_state.get("qb_start_date")
    e_date = st.session_state.get("qb_end_date")
    sel_dest = st.session_state.get("qb_destination", "Thailand")
    if s_date and e_date:
        st.session_state["qb_itinerary_days"] = models.generate_day_wise_itinerary(
            destination=sel_dest,
            start_date=s_date,
            return_date=e_date,
            hotels=st.session_state.get("qb_hotels", []),
            transfers=st.session_state.get("qb_transfers", []),
            sightseeing=st.session_state.get("qb_sightseeing", []),
            destinations_list=st.session_state.get("qb_destinations", [])
        )
        st.session_state["itin_rev"] = st.session_state.get("itin_rev", 0) + 1
        if force:
            st.session_state["qb_itinerary_edited"] = False


def sync_dates_and_pax(refresh_rates=True, force_refresh_itinerary=False):
    """
    Reactive synchronization when dates, multi-city nights, or guest counts change.
    IMPORTANT (Module 1 Req 1): NEVER overwrites manually selected sightseeing dates!
    """
    if "qb_destinations" in st.session_state and st.session_state["qb_destinations"]:
        sync_multi_city_schedule()

    s_date = st.session_state.get("qb_start_date", date.today() + timedelta(days=1))
    e_date = st.session_state.get("qb_end_date", date.today() + timedelta(days=5))
    adults = int(st.session_state.get("qb_adults", 2))
    children = int(st.session_state.get("qb_children", 0))
    infants = int(st.session_state.get("qb_infants", 0))
    total_pax = max(1, adults + children + infants)

    days, nights = models.calculate_days_and_nights(s_date, e_date)
    room_alloc = models.calculate_hotel_room_allocation(adults, children, infants)
    veh_cat = database.get_master_data("vehicle_master")
    veh_alloc = models.calculate_vehicle_allocation(total_pax, vehicles_catalog=veh_cat)

    hotels_cat = database.get_master_data("hotel_rate_master") if refresh_rates else []
    trf_cat = database.get_master_data("transfer_rate_master") if refresh_rates else []

    # 1. Sync Hotels check-in/out & room counts to destinations
    hotels = st.session_state.get("qb_hotels", [])
    dests = st.session_state.get("qb_destinations", [])
    if dests and len(hotels) == len(dests):
        for idx in range(len(hotels)):
            hotels[idx]["check_in"] = dests[idx]["check_in"]
            hotels[idx]["check_out"] = dests[idx]["check_out"]
            hotels[idx]["nights"] = dests[idx]["nights"]
            if hotels[idx].get("is_auto", True):
                hotels[idx]["rooms"] = room_alloc["required_rooms"]
            hotels[idx]["destination"] = dests[idx]["destination"]
            if refresh_rates and hotels_cat and hotels[idx].get("is_auto", True):
                h_name = hotels[idx].get("hotel_name", "")
                m = models.fetch_applicable_hotel_rate(hotels_cat, h_name, hotels[idx].get("room_type"), dests[idx]["check_in"], hotels[idx].get("meal_plan"), dests[idx]["destination"])
                if m and "room_rate" in m:
                    hotels[idx]["rate"] = float(m["room_rate"])
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
    elif hotels:
        for idx, h in enumerate(hotels):
            if dests and idx < len(dests):
                h["check_in"] = dests[idx]["check_in"]
                h["check_out"] = dests[idx]["check_out"]
                h["nights"] = dests[idx]["nights"]
                h["destination"] = dests[idx]["destination"]
            if h.get("is_auto", True):
                h["rooms"] = room_alloc["required_rooms"]
        st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1

    # 2. Sync Transfers (dates + auto vehicle count from Vehicle Master; preserve manual selections)
    transfers = st.session_state.get("qb_transfers", [])
    if transfers:
        transfers[0]["date"] = s_date
        transfers[-1]["date"] = e_date
        if dests and len(dests) > 1:
            for d_i in range(len(dests) - 1):
                trf_idx = d_i + 1
                if trf_idx < len(transfers) - 1:
                    transfers[trf_idx]["date"] = dests[d_i]["check_out"]
        for t in transfers:
            t["pax"] = total_pax
            cap = max(1, int(t.get("vehicle_capacity") or veh_alloc["recommended_capacity"]))
            if t.get("is_auto", True):
                t["vehicles_required"] = max(1, math.ceil(total_pax / cap))
            if refresh_rates and trf_cat and t.get("is_auto", True):
                r_text = str(t.get("route", "")).lower()
                m = next((tc for tc in trf_cat if str(tc.get("pickup_location", "")).lower() in r_text and str(tc.get("drop_location", "")).lower() in r_text), None)
                if m and "rate_per_vehicle" in m:
                    t["rate"] = float(m["rate_per_vehicle"])
        st.session_state["trf_rev"] = st.session_state.get("trf_rev", 0) + 1

    # 3. Sync Sightseeing pax quantities ONLY — NEVER overwrite manual sightseeing dates!
    sightseeing = st.session_state.get("qb_sightseeing", [])
    for s in sightseeing:
        mode = models.normalize_pricing_basis(
            s.get("pricing_basis") or s.get("rate_basis"),
            vehicle_rate=s.get("vehicle_rate", 0),
            adult_rate=s.get("adult_rate", 0)
        )
        if mode in ("Per Person – SIC", "Combined Pricing", "Ticket Only"):
            s["adult_qty"] = adults
            s["child_qty"] = children
            s["infant_qty"] = infants
        if mode in ("Private Vehicle", "Combined Pricing", "Vehicle Only") and s.get("vehicle_mode", "Auto") == "Auto":
            v_cap = max(1, int(s.get("vehicle_capacity") or veh_alloc["recommended_capacity"]))
            req_v = max(1, math.ceil(total_pax / v_cap))
            s["vehicles_required"] = req_v
            s["vehicle_quantity"] = req_v
    st.session_state["sgt_rev"] = st.session_state.get("sgt_rev", 0) + 1

    # 4. Regenerate Itinerary if day count changed, forced, or not manually edited
    cur_itin = st.session_state.get("qb_itinerary_days", [])
    if (not cur_itin
        or len(cur_itin) != days
        or force_refresh_itinerary
        or not st.session_state.get("qb_itinerary_edited", False)):
        regenerate_current_itinerary(force=force_refresh_itinerary)


def on_start_date_change():
    date_rev = st.session_state.get("date_rev", 0)
    new_start = st.session_state.get(f"input_start_date_{date_rev}")
    if new_start:
        st.session_state["qb_start_date"] = new_start
        sync_multi_city_schedule()
        sync_dates_and_pax(force_refresh_itinerary=not st.session_state.get("qb_itinerary_edited", False))


def on_end_date_change():
    date_rev = st.session_state.get("date_rev", 0)
    new_end = st.session_state.get(f"input_end_date_{date_rev}")
    new_start = st.session_state.get("qb_start_date")
    if new_end and new_start and new_end > new_start:
        st.session_state["qb_end_date"] = new_end
        dests = st.session_state.get("qb_destinations", [])
        if dests:
            tot_n = max(1, (new_end - new_start).days)
            prev_n = sum(int(d.get("nights", 1)) for d in dests[:-1])
            dests[-1]["nights"] = max(1, tot_n - prev_n)
            sync_multi_city_schedule()
        sync_dates_and_pax(force_refresh_itinerary=not st.session_state.get("qb_itinerary_edited", False))


def on_pax_change():
    st.session_state["qb_adults"] = st.session_state.get("input_adults", 2)
    st.session_state["qb_children"] = st.session_state.get("input_children", 0)
    st.session_state["qb_infants"] = st.session_state.get("input_infants", 0)
    sync_dates_and_pax()


def load_quotation_into_builder(quote_record):
    """Loads a saved quotation dictionary into active session state for editing or revision."""
    details = quote_record.get("details", {})
    payload = details.get("payload", {})

    st.session_state["qb_edit_mode"] = True
    st.session_state["qb_edit_quote_id"] = quote_record.get("quotation_id")
    st.session_state["qb_edit_base_id"] = quote_record.get("base_id")
    st.session_state["qb_edit_revision"] = quote_record.get("revision", 0)
    st.session_state["qb_edit_status"] = quote_record.get("status", "Draft")
    st.session_state.pop("last_saved_quote_id", None)

    st.session_state["qb_client_name"] = payload.get("client_name", quote_record.get("client_name", ""))
    st.session_state["qb_selected_agent_id"] = payload.get("agent_id", quote_record.get("agent_id", "DIRECT"))
    st.session_state["qb_destination"] = payload.get("destination", quote_record.get("destination", "Pattaya & Bangkok"))
    st.session_state["qb_adults"] = int(quote_record.get("adults", payload.get("adults", 2)) or 2)
    st.session_state["qb_children"] = int(quote_record.get("children", payload.get("children", 0)) or 0)
    st.session_state["qb_infants"] = int(quote_record.get("infants", payload.get("infants", 0)) or 0)

    s_date = models.parse_date_safe(payload.get("travel_start_date") or quote_record.get("travel_start_date"), date.today() + timedelta(days=1))
    e_date = models.parse_date_safe(payload.get("return_date") or quote_record.get("return_date"), s_date + timedelta(days=4))
    st.session_state["qb_start_date"] = s_date
    st.session_state["qb_end_date"] = e_date

    # Load destinations strictly preserving destination_sequence
    ordered_dests = models.normalize_destinations_sequence(
        payload.get("destinations"),
        start_date=s_date,
        return_date=e_date,
        fallback_destination=payload.get("destination") or quote_record.get("destination")
    )
    st.session_state["qb_destinations"] = ordered_dests

    if "hotels" in payload and isinstance(payload["hotels"], list):
        st.session_state["qb_hotels"] = []
        for h in payload["hotels"]:
            item = dict(h)
            item["check_in"] = models.parse_date_safe(item.get("check_in"), s_date)
            item["check_out"] = models.parse_date_safe(item.get("check_out"), e_date)
            item.setdefault("save_to_master", False)
            st.session_state["qb_hotels"].append(item)

    if "transfers" in payload and isinstance(payload["transfers"], list):
        st.session_state["qb_transfers"] = []
        for t in payload["transfers"]:
            item = dict(t)
            item["date"] = models.parse_date_safe(item.get("date"), s_date)
            item.setdefault("pickup_time", "10:00")
            item.setdefault("save_to_master", False)
            st.session_state["qb_transfers"].append(item)

    if "sightseeing" in payload and isinstance(payload["sightseeing"], list):
        st.session_state["qb_sightseeing"] = []
        for s in payload["sightseeing"]:
            item = dict(s)
            act_d = models.parse_date_safe(item.get("activity_date") or item.get("date"), s_date + timedelta(days=1))
            item["date"] = act_d
            item["activity_date"] = act_d
            item.setdefault("start_time", "09:00")
            item.setdefault("end_time", "14:00")
            mode = models.normalize_pricing_basis(
                item.get("pricing_basis") or item.get("rate_basis"),
                vehicle_rate=item.get("vehicle_rate", 0),
                adult_rate=item.get("adult_rate", 0)
            )
            item["pricing_basis"] = mode
            item["rate_basis"] = mode
            item.setdefault("vehicle_mode", "Manual" if item.get("vehicle_type") else "Auto")
            item.setdefault("save_to_master", False)
            st.session_state["qb_sightseeing"].append(item)

    if "extra_services" in payload and isinstance(payload["extra_services"], list):
        st.session_state["qb_extras"] = list(payload["extra_services"])

    if "itinerary_days" in payload and isinstance(payload["itinerary_days"], list) and payload["itinerary_days"]:
        st.session_state["qb_itinerary_days"] = list(payload["itinerary_days"])
        st.session_state["qb_itinerary_edited"] = any(d.get("is_custom") for d in payload["itinerary_days"])
    else:
        st.session_state["qb_itinerary_days"] = []
        st.session_state["qb_itinerary_edited"] = False

    for rk in ("htl_rev", "trf_rev", "sgt_rev", "itin_rev", "date_rev", "mc_rev"):
        st.session_state[rk] = st.session_state.get(rk, 0) + 1
    st.session_state["input_adults"] = st.session_state["qb_adults"]
    st.session_state["input_children"] = st.session_state["qb_children"]
    st.session_state["input_infants"] = st.session_state["qb_infants"]


# =========================================================================
# DIRECT MASTER CREATION DIALOGS (Module 2)
# =========================================================================

@st.dialog("➕ Add New Agent / B2B Partner")
def dialog_add_agent():
    st.markdown("Create a new travel agent / partner directly in Agent Master.")
    with st.form("form_add_agent", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            company_name = st.text_input("Agency / Company Name *", placeholder="e.g. Skyline Travel India")
            contact_person = st.text_input("Contact Person", placeholder="e.g. Mr. Vikram Malhotra")
            mobile_number = st.text_input("Mobile Number", placeholder="e.g. +91 98111 55667")
            email_address = st.text_input("Email Address", placeholder="e.g. vikram@skylinetravel.in")
            agent_type = st.selectbox("Payment Terms", ["Advance", "Credit 7 Days", "Credit 15 Days", "Credit 30 Days"])
        with c2:
            country = st.text_input("Country", value="India")
            city = st.text_input("City", placeholder="e.g. New Delhi")
            default_currency = st.selectbox("Default Currency", ["THB", "INR", "USD", "EUR"], index=0)
            default_markup = st.number_input("Default Markup (%)", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)

        fc1, fc2 = st.columns(2)
        submit_btn = fc1.form_submit_button("💾 Save Agent", type="primary", use_container_width=True)
        cancel_btn = fc2.form_submit_button("Cancel", use_container_width=True)
        if cancel_btn:
            st.rerun()
        if submit_btn:
            if not company_name.strip():
                st.error("Agency / Company Name is required.")
                return
            existing_agents = database.get_master_data("agent_markup_master")
            if any(a.get("company_name", "").strip().lower() == company_name.strip().lower() for a in existing_agents):
                st.error(f"An agent named '{company_name}' already exists.")
                return
            new_id = database.get_next_master_id("agent_markup_master", "agent_id", "AGT")
            database.insert_master_record("agent_markup_master", {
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
                "status": status,
                "created_by": _current_user_name(),
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            st.session_state["qb_selected_agent_id"] = new_id
            st.success(f"✅ Agent '{company_name}' ({new_id}) saved to Master Data!")
            st.rerun()


@st.dialog("➕ Add New Lead Passenger / Client")
def dialog_add_passenger():
    st.markdown("Add a new lead passenger directly to Lead Passenger Master.")
    with st.form("form_add_pax", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            pax_name = st.text_input("Lead Passenger / Client Name *", placeholder="e.g. Mr. Rajesh Sharma")
            mobile_number = st.text_input("Mobile Number", placeholder="e.g. +91 98200 44556")
            whatsapp_number = st.text_input("WhatsApp Number", placeholder="e.g. +91 98200 44556")
            email = st.text_input("Email Address", placeholder="e.g. rajesh@gmail.com")
            nationality = st.text_input("Nationality", value="Indian")
        with c2:
            country = st.text_input("Country", value="India")
            city = st.text_input("City", placeholder="e.g. Mumbai")
            passport_number = st.text_input("Passport Number (Optional)")
            remarks = st.text_area("Remarks / Preferences")
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)

        fc1, fc2 = st.columns(2)
        submit_btn = fc1.form_submit_button("💾 Save Passenger", type="primary", use_container_width=True)
        cancel_btn = fc2.form_submit_button("Cancel", use_container_width=True)
        if cancel_btn:
            st.rerun()
        if submit_btn:
            if not pax_name.strip():
                st.error("Passenger Name is required.")
                return
            existing_pax = database.get_master_data("lead_passenger_master")
            if any(p.get("passenger_name", "").strip().lower() == pax_name.strip().lower() for p in existing_pax):
                st.error(f"Passenger '{pax_name}' already exists.")
                return
            new_id = database.get_next_master_id("lead_passenger_master", "passenger_id", "PAX")
            database.insert_master_record("lead_passenger_master", {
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
            })
            st.session_state["qb_client_name"] = pax_name.strip()
            st.success(f"✅ Passenger '{pax_name}' saved!")
            st.rerun()


@st.dialog("➕ Add New Destination to Master")
def dialog_add_destination():
    st.markdown("Add a new travel destination directly to Destination Master.")
    with st.form("form_add_dest", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            dest_name = st.text_input("Destination Name *", placeholder="e.g. Hua Hin")
            country = st.text_input("Country", value="Thailand")
            airport_code = st.text_input("Airport Code (IATA)", placeholder="e.g. HHQ")
        with c2:
            status = st.selectbox("Status", ["Active", "Inactive"], index=0)
            remarks = st.text_area("Remarks / Description")

        fc1, fc2 = st.columns(2)
        submit_btn = fc1.form_submit_button("💾 Save Destination", type="primary", use_container_width=True)
        cancel_btn = fc2.form_submit_button("Cancel", use_container_width=True)
        if cancel_btn:
            st.rerun()
        if submit_btn:
            res = database.save_item_to_master("destination", {
                "destination_name": dest_name.strip(),
                "country": country.strip(),
                "airport_code": airport_code.strip(),
                "status": status,
                "remarks": remarks.strip()
            }, created_by=_current_user_name())
            if res["ok"]:
                st.success(f"✅ {res['message']}")
                st.rerun()
            else:
                st.error(res["message"])


@st.dialog("➕ Add New Vehicle to Vehicle Master")
def dialog_add_vehicle():
    st.markdown("Add a new vehicle with seating, recommended, max, and luggage capacities.")
    with st.form("form_add_vehicle", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            v_name = st.text_input("Vehicle Name *", placeholder="e.g. Toyota Commuter VIP")
            v_cat = st.selectbox("Vehicle Category *", models.VEHICLE_CATEGORIES, index=3)
            seat_cap = st.number_input("Seating Capacity *", min_value=1, max_value=80, value=10)
            rec_cap = st.number_input("Recommended Passenger Capacity (w/ Luggage) *", min_value=1, max_value=80, value=8)
            max_cap = st.number_input("Maximum Passenger Capacity *", min_value=1, max_value=80, value=10)
        with c2:
            lug_cap = st.number_input("Luggage Capacity (Bags)", min_value=0, max_value=100, value=8)
            v_country = st.text_input("Country", value="Thailand")
            v_dest = st.text_input("Destination", value="Bangkok & Pattaya")
            v_global = st.checkbox("Global Fleet (Available in All Destinations)", value=False)
            v_remarks = st.text_input("Remarks", placeholder="e.g. High-roof VIP van with AC")

        fc1, fc2 = st.columns(2)
        submit_btn = fc1.form_submit_button("💾 Save Vehicle to Master", type="primary", use_container_width=True)
        cancel_btn = fc2.form_submit_button("Cancel", use_container_width=True)
        if cancel_btn:
            st.rerun()
        if submit_btn:
            res = database.save_item_to_master("vehicle", {
                "vehicle_name": v_name.strip(),
                "vehicle_category": v_cat,
                "seating_capacity": int(seat_cap),
                "recommended_passenger_capacity": int(rec_cap),
                "max_passenger_capacity": int(max_cap),
                "luggage_capacity": int(lug_cap),
                "country": v_country.strip() or "Thailand",
                "destination": v_dest.strip() or "All Thailand",
                "is_global": 1 if v_global else 0,
                "remarks": v_remarks.strip(),
                "status": "Active"
            }, created_by=_current_user_name())
            if res["ok"]:
                st.success(f"✅ {res['message']}")
                st.rerun()
            else:
                st.error(res["message"])


def _persist_checked_master_items(hotels, transfers, sightseeing, created_by):
    """Persists any quotation items explicitly marked with save_to_master=True, avoiding duplicates."""
    saved_msgs = []
    for h in hotels:
        if h.get("save_to_master") and not h.get("_saved_master_id"):
            res = database.save_item_to_master("hotel", {
                "destination": h.get("destination", ""),
                "hotel_name": h.get("hotel_name", ""),
                "room_type": h.get("room_type", "Standard"),
                "meal_plan": h.get("meal_plan", "Breakfast"),
                "room_rate": float(h.get("rate") or 0.0),
                "currency": h.get("currency", "THB")
            }, created_by=created_by)
            if res["ok"]:
                h["_saved_master_id"] = res["id"]
                h["save_to_master"] = False
                saved_msgs.append(f"Hotel '{h.get('hotel_name')}' → {res['id']}")

    for t in transfers:
        if t.get("save_to_master") and not t.get("_saved_master_id"):
            route = str(t.get("route") or "")
            parts = route.split(" to ", 1) if " to " in route else [route, "Destination"]
            res = database.save_item_to_master("transfer", {
                "destination": t.get("destination", "") or parts[0].strip(),
                "pickup_location": parts[0].strip(),
                "drop_location": parts[1].strip() if len(parts) > 1 else "Drop",
                "transfer_type": t.get("service_type", "Private"),
                "vehicle_id": t.get("vehicle_id", ""),
                "vehicle_name": t.get("vehicle_type", ""),
                "vehicle_capacity": int(t.get("vehicle_capacity") or 8),
                "rate_per_vehicle": float(t.get("rate") or 0.0),
                "currency": t.get("currency", "THB")
            }, created_by=created_by)
            if res["ok"]:
                t["_saved_master_id"] = res["id"]
                t["save_to_master"] = False
                saved_msgs.append(f"Transfer '{route}' → {res['id']}")

    for s in sightseeing:
        if s.get("save_to_master") and not s.get("master_record_id"):
            mode = s.get("pricing_basis") or s.get("rate_basis") or "Per Person – SIC"
            res = database.save_item_to_master("sightseeing", {
                "destination": s.get("destination", ""),
                "attraction_name": s.get("attraction_name", ""),
                "ticket_category": s.get("category", "Standard"),
                "rate_basis": mode,
                "pricing_mode": mode,
                "vehicle_id": s.get("vehicle_id", ""),
                "vehicle_category": s.get("vehicle_category", ""),
                "vehicle_name": s.get("vehicle_type", ""),
                "adult_rate": float(s.get("adult_rate") or 0.0),
                "child_rate": float(s.get("child_rate") or 0.0),
                "infant_rate": float(s.get("infant_rate") or 0.0),
                "vehicle_rate": float(s.get("vehicle_rate") or 0.0),
                "default_start_time": str(s.get("start_time") or "09:00"),
                "default_end_time": str(s.get("end_time") or "14:00"),
                "service_description": s.get("service_description", ""),
                "currency": s.get("currency", "THB")
            }, created_by=created_by)
            if res["ok"]:
                s["master_record_id"] = res["id"]
                s["save_to_master"] = False
                saved_msgs.append(f"Sightseeing '{s.get('attraction_name')}' → {res['id']}")
    return saved_msgs


# =========================================================================
# MAIN RENDER FUNCTION
# =========================================================================

def render_quotation_builder():
    init_builder_state()

    # Load Master Catalogs live from SQLite
    agents = database.get_master_data("agent_markup_master")
    hotels_catalog = database.get_master_data("hotel_rate_master")
    transfers_catalog = database.get_master_data("transfer_rate_master")
    sightseeing_catalog = database.get_master_data("sightseeing_rate_master")
    vehicles_catalog = database.get_master_data("vehicle_master")
    destinations = database.get_master_data("destination_master")
    passengers = database.get_master_data("lead_passenger_master")
    settings = database.get_settings()

    fleet_all = models.get_vehicles_from_master(vehicles_catalog=vehicles_catalog)

    # Inline error styling helper
    st.markdown("""
        <style>
            .field-err {
                color: #dc2626;
                font-size: 11px;
                font-weight: 600;
                margin-top: -6px;
                margin-bottom: 4px;
            }
            .field-warn {
                color: #b45309;
                font-size: 11px;
                font-weight: 600;
                margin-top: -4px;
                margin-bottom: 4px;
            }
            .val-box-err {
                background: #fef2f2;
                border: 1.5px solid #ef4444;
                border-radius: 8px;
                padding: 12px 16px;
                margin: 10px 0;
            }
            .val-box-warn {
                background: #fffbeb;
                border: 1.5px solid #f59e0b;
                border-radius: 8px;
                padding: 12px 16px;
                margin: 10px 0;
            }
            .combined-card {
                background: #f0f9ff;
                border: 1px solid #7dd3fc;
                border-radius: 6px;
                padding: 8px 12px;
                margin: 4px 0 8px 0;
                font-size: 11.5px;
                color: #0c4a6e;
            }
        </style>
    """, unsafe_allow_html=True)

    # Edit Mode & Issued Protection Banner
    is_edit_mode = st.session_state.get("qb_edit_mode", False)
    edit_qid = st.session_state.get("qb_edit_quote_id", "")
    edit_rev = st.session_state.get("qb_edit_revision", 0)
    edit_status = st.session_state.get("qb_edit_status", "Draft")
    is_issued_quote = is_edit_mode and edit_status in ("Sent", "Accepted", "Confirmed")

    if is_edit_mode:
        banner_sub = (
            f"This quotation is currently '{edit_status}'. Saving changes will preserve {edit_qid} and automatically create a new revision (R{edit_rev + 1})."
            if is_issued_quote
            else f"Modifying draft quotation {edit_qid} in place."
        )
        st.markdown(f"""
            <div style="background: linear-gradient(135deg, #b45309 0%, #78350f 100%); padding: 12px 18px; border-radius: 8px; color: white; margin-bottom: 14px;">
                <span style="font-size: 15px; font-weight: 700;">✏️ EDITING QUOTATION: {edit_qid} (R{edit_rev} &bull; {edit_status})</span>
                <div style="font-size: 11.5px; color: #fde68a; margin-top: 2px;">{banner_sub}</div>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
            <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 14px 20px; border-radius: 8px; color: white; margin-bottom: 14px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 20px; font-weight: 700;">🌴 TriptoAsia &bull; Intelligent Quotation Builder</div>
                        <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Destination Sequence &bull; Timed Sightseeing &bull; Vehicle Master &bull; SIC & Combined Pricing &bull; Validation</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.1); padding: 5px 12px; border-radius: 6px; font-size: 11px; color: #fde047;">
                        ⚡ Engine v3.0 Active
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # =========================================================================
    # SECTION 1: QUOTATION PARAMETERS & DESTINATION SEQUENCE PLANNER
    # =========================================================================
    st.markdown('<div id="sec-info"></div>', unsafe_allow_html=True)
    with st.expander("1. Quotation Parameters, Client Info & Destination Sequence", expanded=True):
        pcol1, pcol2, pcol3, pcol4, pcol5 = st.columns([1.8, 1.8, 1.4, 0.9, 1.4])

        # A. Agent
        with pcol1:
            agent_options = ["-- Direct B2B Partner --"] + [
                f"{a['agent_id']} - {a['company_name']} ({a.get('city', '')})" for a in agents
            ]
            cur_agent_id = st.session_state.get("qb_selected_agent_id", "DIRECT")
            default_agent_idx = 0
            for idx, a_opt in enumerate(agent_options):
                if cur_agent_id != "DIRECT" and a_opt.startswith(cur_agent_id):
                    default_agent_idx = idx
                    break
            ag_sel, ag_btn = st.columns([0.84, 0.16])
            with ag_sel:
                sel_agent_str = st.selectbox("Partner / Agent *", agent_options, index=default_agent_idx, key="sel_agent_box")
            with ag_btn:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_agent_popup", help="Add new Agent to Master"):
                    dialog_add_agent()

            selected_agent_dict = None
            if sel_agent_str != "-- Direct B2B Partner --":
                sel_aid = sel_agent_str.split(" - ")[0]
                selected_agent_dict = next((a for a in agents if a["agent_id"] == sel_aid), None)
                st.session_state["qb_selected_agent_id"] = sel_aid if selected_agent_dict else "DIRECT"
            else:
                st.session_state["qb_selected_agent_id"] = "DIRECT"

        # B. Lead Passenger
        with pcol2:
            pax_options = ["-- Enter Custom Guest Name --"] + [p["passenger_name"] for p in passengers if p.get("passenger_name")]
            cur_pax = st.session_state.get("qb_client_name", "")
            pax_sel_col, pax_btn_col = st.columns([0.84, 0.16])
            with pax_sel_col:
                sel_idx = pax_options.index(cur_pax) if cur_pax in pax_options else 0
                sel_pax = st.selectbox("Lead Passenger / Client *", pax_options, index=sel_idx, key="sel_pax_box")
                if sel_pax == "-- Enter Custom Guest Name --":
                    custom_pax = st.text_input(
                        "Lead Passenger Name",
                        value="" if cur_pax in ("", "Valued Guest", "-- New Guest / Enter Name --") else cur_pax,
                        placeholder="Enter Lead Passenger Name *",
                        key="qb_custom_pax_in",
                        label_visibility="collapsed"
                    )
                    st.session_state["qb_client_name"] = custom_pax.strip()
                else:
                    st.session_state["qb_client_name"] = sel_pax
                if not st.session_state["qb_client_name"]:
                    st.markdown("<div class='field-err'>⚠ Lead Passenger name is required.</div>", unsafe_allow_html=True)
            with pax_btn_col:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_pax_popup", help="Add Lead Passenger to Master"):
                    dialog_add_passenger()

        # C. Primary Destination Summary (+ Add Destination Master)
        with pcol3:
            dest_master_names = [d["destination_name"] for d in destinations if d.get("destination_name")]
            if not dest_master_names:
                dest_master_names = ["Pattaya", "Bangkok", "Phuket", "Krabi", "Chiang Mai", "Koh Samui"]
            dst_sel_col, dst_btn_col = st.columns([0.82, 0.18])
            with dst_sel_col:
                seq_dest_label = " & ".join(d["destination"] for d in st.session_state.get("qb_destinations", [])) or st.session_state.get("qb_destination", "Pattaya")
                st.session_state["qb_destination"] = seq_dest_label
                st.session_state["disp_dest_seq"] = seq_dest_label
                st.text_input("Destination Sequence", value=seq_dest_label, disabled=True, key="disp_dest_seq")
            with dst_btn_col:
                st.write("")
                st.write("")
                if st.button("➕", key="btn_add_dest_popup", help="Add New Destination to Master"):
                    dialog_add_destination()

        # D. Currency
        with pcol4:
            default_cur = selected_agent_dict.get("default_currency", "THB") if selected_agent_dict else "THB"
            cur_opts = ["THB", "INR", "USD", "EUR"]
            cur_index = cur_opts.index(default_cur) if default_cur in cur_opts else 0
            currency = st.selectbox("Currency *", cur_opts, index=cur_index, key="sel_currency_box")

        # E. Issuing Office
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
                "Travel Start Date *",
                value=st.session_state["qb_start_date"],
                key=f"input_start_date_{date_rev}",
                on_change=on_start_date_change
            )
            st.session_state["qb_start_date"] = start_date
        with dcol2:
            end_date = st.date_input(
                "Return Date *",
                value=st.session_state["qb_end_date"],
                key=f"input_end_date_{date_rev}",
                on_change=on_end_date_change
            )
            st.session_state["qb_end_date"] = end_date
            if end_date <= start_date:
                st.markdown("<div class='field-err'>⚠ Return Date must be after Start Date.</div>", unsafe_allow_html=True)

        days, nights = models.calculate_days_and_nights(start_date, end_date)
        with dcol3:
            st.metric("Days", days)
        with dcol4:
            st.metric("Nights", nights)

        with pcol_a:
            adults = st.number_input("Adults *", min_value=1, max_value=200, value=int(st.session_state["qb_adults"]), step=1, key="input_adults", on_change=on_pax_change)
            st.session_state["qb_adults"] = adults
        with pcol_c:
            children = st.number_input("Children", min_value=0, max_value=50, value=int(st.session_state["qb_children"]), step=1, key="input_children", on_change=on_pax_change)
            st.session_state["qb_children"] = children
        with pcol_i:
            infants = st.number_input("Infants", min_value=0, max_value=30, value=int(st.session_state["qb_infants"]), step=1, key="input_infants", on_change=on_pax_change)
            st.session_state["qb_infants"] = infants

        total_pax = adults + children + infants
        with pcol_t:
            st.metric("Total Pax", f"{total_pax} Guests")

        # --- MULTI-CITY DESTINATION SEQUENCE PLANNER (Module 6 - Reqs 11 & 12) ---
        st.markdown("<hr style='margin: 12px 0 8px 0; border: none; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)
        st.markdown("""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <div style="font-weight: 700; color: #0b3c5d; font-size: 13.5px;">🗺️ Destination Sequence & Stay Distribution Planner</div>
                <div style="font-size: 11px; color: #64748b;">Use ▲ / ▼ to reorder destinations &bull; Itinerary, Hotels & Transfers follow exact destination sequence</div>
            </div>
        """, unsafe_allow_html=True)

        mh1, mh2, mh3, mh4, mh5, mh6 = st.columns([0.5, 2.2, 1.1, 1.5, 1.5, 1.1])
        mh1.caption("SEQ")
        mh2.caption("DESTINATION CITY *")
        mh3.caption("NIGHTS *")
        mh4.caption("CHECK-IN")
        mh5.caption("CHECK-OUT")
        mh6.caption("REORDER / DEL")

        mc_rev = st.session_state.get("mc_rev", 0)
        d_action = None
        dests_list = st.session_state["qb_destinations"]
        for d_idx, c_stay in enumerate(dests_list):
            c_stay["destination_sequence"] = d_idx + 1
            mc1, mc2, mc3, mc4, mc5, mc6 = st.columns([0.5, 2.2, 1.1, 1.5, 1.5, 1.1])
            with mc1:
                st.markdown(f"<div style='padding-top:8px; font-weight:700; color:#0b3c5d;'>#{d_idx + 1}</div>", unsafe_allow_html=True)
            with mc2:
                cur_c_name = c_stay.get("destination", dest_master_names[0])
                local_dest_opts = list(dest_master_names)
                if cur_c_name not in local_dest_opts:
                    local_dest_opts.append(cur_c_name)
                sel_c_name = st.selectbox(
                    f"City #{d_idx+1}",
                    local_dest_opts,
                    index=local_dest_opts.index(cur_c_name),
                    key=f"mc_dest_{d_idx}_{mc_rev}",
                    label_visibility="collapsed"
                )
                if sel_c_name != cur_c_name:
                    c_stay["destination"] = sel_c_name
                    sync_multi_city_schedule()
                    sync_dates_and_pax(force_refresh_itinerary=True)
                    st.rerun()
            with mc3:
                nts_val = st.number_input(
                    f"Nights #{d_idx+1}",
                    min_value=1,
                    max_value=30,
                    value=int(c_stay.get("nights", 2)),
                    step=1,
                    key=f"mc_nts_{d_idx}_{mc_rev}",
                    label_visibility="collapsed"
                )
                if int(nts_val) != int(c_stay.get("nights", 2)):
                    c_stay["nights"] = int(nts_val)
                    sync_multi_city_schedule()
                    sync_dates_and_pax(force_refresh_itinerary=True)
                    st.rerun()
            with mc4:
                cin_val = models.parse_date_safe(c_stay.get("check_in"), start_date)
                st.markdown(f"<div style='padding-top:6px; font-size:12px; color:#1e293b; font-weight:600;'>📅 {cin_val.strftime('%d %b %Y (%a)')}</div>", unsafe_allow_html=True)
            with mc5:
                cout_val = models.parse_date_safe(c_stay.get("check_out"), end_date)
                st.markdown(f"<div style='padding-top:6px; font-size:12px; color:#1e293b; font-weight:600;'>📅 {cout_val.strftime('%d %b %Y (%a)')}</div>", unsafe_allow_html=True)
            with mc6:
                rb1, rb2, rb3 = st.columns(3)
                with rb1:
                    if d_idx > 0 and st.button("▲", key=f"mc_up_{d_idx}_{mc_rev}", help="Move earlier in sequence"):
                        d_action = ("up", d_idx)
                with rb2:
                    if d_idx < len(dests_list) - 1 and st.button("▼", key=f"mc_dn_{d_idx}_{mc_rev}", help="Move later in sequence"):
                        d_action = ("down", d_idx)
                with rb3:
                    if len(dests_list) > 1 and st.button("✕", key=f"mc_del_{d_idx}_{mc_rev}", help="Remove destination"):
                        d_action = ("del", d_idx)

        if d_action:
            act_kind, act_i = d_action
            if act_kind == "up" and act_i > 0:
                dests_list[act_i - 1], dests_list[act_i] = dests_list[act_i], dests_list[act_i - 1]
                # Also swap corresponding hotels if aligned 1-to-1
                if len(st.session_state["qb_hotels"]) == len(dests_list):
                    st.session_state["qb_hotels"][act_i - 1], st.session_state["qb_hotels"][act_i] = (
                        st.session_state["qb_hotels"][act_i], st.session_state["qb_hotels"][act_i - 1]
                    )
            elif act_kind == "down" and act_i < len(dests_list) - 1:
                dests_list[act_i + 1], dests_list[act_i] = dests_list[act_i], dests_list[act_i + 1]
                if len(st.session_state["qb_hotels"]) == len(dests_list):
                    st.session_state["qb_hotels"][act_i + 1], st.session_state["qb_hotels"][act_i] = (
                        st.session_state["qb_hotels"][act_i], st.session_state["qb_hotels"][act_i + 1]
                    )
            elif act_kind == "del":
                dests_list.pop(act_i)
            sync_multi_city_schedule()
            sync_transfers_to_destination_sequence(transfers_catalog, vehicles_catalog)
            sync_dates_and_pax(force_refresh_itinerary=True)
            st.session_state["mc_rev"] = mc_rev + 1
            st.rerun()

        # Check nights mismatch inline
        sum_dest_nights = sum(int(d.get("nights", 0)) for d in dests_list)
        if sum_dest_nights != nights:
            st.markdown(f"<div class='field-err'>⚠ Destination nights ({sum_dest_nights}) do not match total travel nights ({nights}).</div>", unsafe_allow_html=True)

        mc_btn1, mc_btn2, mc_btn3 = st.columns([1.6, 2.0, 2.2])
        with mc_btn1:
            if st.button("➕ Add City / Destination", key="btn_add_mc_city"):
                existing = [x["destination"] for x in dests_list]
                next_city = next((cand for cand in dest_master_names if cand not in existing), "Phuket")
                dests_list.append({
                    "destination_sequence": len(dests_list) + 1,
                    "destination": next_city,
                    "nights": 2,
                    "check_in": st.session_state["qb_end_date"],
                    "check_out": st.session_state["qb_end_date"] + timedelta(days=2)
                })
                sync_multi_city_schedule()
                sync_dates_and_pax(force_refresh_itinerary=True)
                st.session_state["mc_rev"] = mc_rev + 1
                st.rerun()
        with mc_btn2:
            if st.button("🏨 Sync Hotels to Sequence", key="btn_sync_mc_hotels"):
                room_alloc_now = models.calculate_hotel_room_allocation(adults, children, infants)
                new_hotels = []
                for city_stay in dests_list:
                    c_name = city_stay["destination"]
                    city_htls = database.filter_master_by_destination(hotels_catalog, [c_name], include_global=True)
                    matched_h = city_htls[0] if city_htls else {
                        "hotel_name": f"{c_name} Central Hotel",
                        "destination": c_name,
                        "room_type": "Deluxe",
                        "room_rate": 2500.0,
                        "meal_plan": "Breakfast",
                        "currency": "THB"
                    }
                    new_hotels.append({
                        "hotel_name": matched_h["hotel_name"],
                        "destination": c_name,
                        "check_in": city_stay["check_in"],
                        "check_out": city_stay["check_out"],
                        "rooms": room_alloc_now["required_rooms"],
                        "nights": city_stay["nights"],
                        "rate": float(matched_h.get("room_rate", 2400.0)),
                        "currency": matched_h.get("currency", "THB"),
                        "room_type": matched_h.get("room_type", "Deluxe"),
                        "meal_plan": matched_h.get("meal_plan", "Breakfast"),
                        "is_auto": True,
                        "save_to_master": False
                    })
                st.session_state["qb_hotels"] = new_hotels
                st.session_state["htl_rev"] = st.session_state.get("htl_rev", 0) + 1
                regenerate_current_itinerary(force=True)
                st.success(f"✅ Synced {len(new_hotels)} hotel(s) to destination sequence!")
                st.rerun()
        with mc_btn3:
            if st.button("🚐 Sync Transfers to Sequence", key="btn_sync_mc_transfers"):
                sync_transfers_to_destination_sequence(transfers_catalog, vehicles_catalog)
                regenerate_current_itinerary(force=True)
                st.success("✅ Synced arrival, inter-city & departure transfers to sequence!")
                st.rerun()

    # Active selected city names for Destination-Wise Dropdown Filtering (Module 5)
    active_city_list = [d["destination"] for d in st.session_state.get("qb_destinations", []) if d.get("destination")]
    if not active_city_list:
        active_city_list = [st.session_state.get("qb_destination", "Pattaya")]

    room_alloc = models.calculate_hotel_room_allocation(adults, children, infants)
    veh_alloc = models.calculate_vehicle_allocation(
        total_pax, mode="lowest_cost", vehicles_catalog=vehicles_catalog, destination=active_city_list[0]
    )

    st.markdown(f"""
        <div style="background: #f8fafc; border-left: 4px solid #0b3c5d; border-radius: 6px; padding: 11px 16px; margin: 10px 0; font-size: 12px;">
            <span style="font-weight: 700; color: #0b3c5d;">🧠 Intelligent Allocation Engine (from Vehicle Master):</span>
            <span style="margin-left: 10px; color: #334155;">🏨 <b>Rooms:</b> {room_alloc['summary']}</span>
            <span style="margin-left: 14px; color: #334155;">🚐 <b>Suggested Fleet:</b> {veh_alloc['required_vehicles']} &times; {veh_alloc['vehicle_name']} ({veh_alloc['category']} &bull; Rec: {veh_alloc['recommended_capacity']} / Max: {veh_alloc['max_capacity']} pax)</span>
            <span style="margin-left: 14px; color: #334155;">🗓️ <b>Sequence:</b> {' → '.join(f"{d['destination']} ({d['nights']}N)" for d in st.session_state['qb_destinations'])}</span>
        </div>
    """, unsafe_allow_html=True)

    btn_bar1, btn_bar2, btn_bar3 = st.columns([2.0, 1.8, 1.2])
    with btn_bar1:
        if st.button("⚡ Auto-Allocate All Services (Sequence-Aware)", type="primary", use_container_width=True):
            auto_plan = models.suggest_itinerary_services(
                destination=st.session_state["qb_destination"],
                start_date=start_date,
                return_date=end_date,
                adults=adults,
                children=children,
                infants=infants,
                hotels_catalog=hotels_catalog,
                transfers_catalog=transfers_catalog,
                sightseeing_catalog=sightseeing_catalog,
                destinations_list=st.session_state.get("qb_destinations", []),
                vehicles_catalog=vehicles_catalog
            )
            st.session_state["qb_hotels"] = auto_plan["hotels"]
            st.session_state["qb_transfers"] = auto_plan["transfers"]
            st.session_state["qb_sightseeing"] = auto_plan["sightseeing"]
            st.session_state["qb_itinerary_days"] = auto_plan["itinerary_days"]
            st.session_state["qb_itinerary_edited"] = False
            for rk in ("htl_rev", "trf_rev", "sgt_rev", "itin_rev"):
                st.session_state[rk] = st.session_state.get(rk, 0) + 1
            st.success(f"✅ Services allocated in sequence: {' → '.join(active_city_list)}")
            st.rerun()
    with btn_bar2:
        if st.button("🔄 Sync Quantities & Rates (Preserve Manual Dates)", use_container_width=True):
            sync_dates_and_pax(refresh_rates=True, force_refresh_itinerary=True)
            st.success("✅ Synchronized quantities, rates & itinerary while preserving manual sightseeing dates!")
            st.rerun()
    with btn_bar3:
        if is_edit_mode and st.button("✕ Exit Edit Mode", use_container_width=True):
            st.session_state["qb_edit_mode"] = False
            st.session_state["qb_edit_quote_id"] = None
            st.session_state["qb_edit_status"] = "Draft"
            init_builder_state()
            st.rerun()

    # =========================================================================
    # SECTION 2: HOTEL ACCOMMODATIONS (Destination-Filtered + Save to Master)
    # =========================================================================
    st.markdown('<div id="sec-hotels"></div>', unsafe_allow_html=True)
    h_hdr1, h_hdr2 = st.columns([3.2, 1.3])
    with h_hdr1:
        st.markdown("### 🏨 2. Hotel Accommodations")
        st.caption(f"Dropdowns filtered to selected destinations ({', '.join(active_city_list)}) + global hotels. Custom entries can optionally be saved to Master Data.")
    with h_hdr2:
        show_all_hotels = st.checkbox("Show all destinations (Hotels)", value=False, key="chk_show_all_hotels")

    h_to_delete = []
    htl_rev = st.session_state.get("htl_rev", 0)
    all_city_choices = list(dict.fromkeys(active_city_list + [d["destination_name"] for d in destinations if d.get("destination_name")]))

    for idx, h in enumerate(st.session_state["qb_hotels"]):
        with st.container(border=True):
            hc_dest, hc_sel, hc_in, hc_out, hc_rm, hc_nt, hc_rt, hc_tot, hc_del = st.columns([1.1, 2.3, 1.05, 1.05, 0.65, 0.65, 1.0, 1.0, 0.4])

            with hc_dest:
                cur_h_dest = h.get("destination") or (active_city_list[idx] if idx < len(active_city_list) else active_city_list[0])
                if cur_h_dest not in all_city_choices:
                    all_city_choices.append(cur_h_dest)
                h["destination"] = st.selectbox(
                    "City", all_city_choices,
                    index=all_city_choices.index(cur_h_dest),
                    key=f"h_dest_{idx}_{htl_rev}"
                )

            with hc_sel:
                row_hotels = hotels_catalog if show_all_hotels else database.filter_master_by_destination(hotels_catalog, [h["destination"]], include_global=True)
                hotel_options = ["-- Custom Hotel Entry --"] + [
                    f"{item['hotel_name']} – {item['destination']} – {item['room_type']} – {item.get('currency','THB')} {float(item['room_rate']):,.0f}/Nt – {item['meal_plan']}"
                    for item in row_hotels
                ]
                cur_hname = str(h.get("hotel_name", "") or "")
                cur_rtype = str(h.get("room_type", "") or "")
                matched_idx = 0
                for opt_idx, opt in enumerate(hotel_options):
                    if opt_idx > 0 and cur_hname and cur_hname.lower() in opt.lower() and (not cur_rtype or cur_rtype.lower() in opt.lower()):
                        matched_idx = opt_idx
                        break

                sel_master = st.selectbox("Hotel Master", hotel_options, index=matched_idx, key=f"h_master_{idx}_{htl_rev}")
                last_sel_key = f"h_last_sel_{idx}_{htl_rev}"
                if st.session_state.get(last_sel_key) != sel_master:
                    st.session_state[last_sel_key] = sel_master
                    if sel_master != "-- Custom Hotel Entry --":
                        parts = sel_master.split(" – ")
                        sel_h_name = parts[0].strip()
                        sel_h_dest = parts[1].strip() if len(parts) > 1 else h["destination"]
                        sel_h_rtype = parts[2].strip() if len(parts) > 2 else "Standard"
                        matched_rate = models.fetch_applicable_hotel_rate(
                            hotels_catalog=hotels_catalog,
                            hotel_name=sel_h_name,
                            room_type=sel_h_rtype,
                            travel_date=h.get("check_in", start_date),
                            destination=sel_h_dest
                        )
                        if matched_rate:
                            h["hotel_name"] = matched_rate["hotel_name"]
                            h["destination"] = matched_rate.get("destination", h["destination"])
                            h["room_type"] = matched_rate["room_type"]
                            h["meal_plan"] = matched_rate.get("meal_plan", "Breakfast")
                            h["rate"] = float(matched_rate["room_rate"])
                            h["currency"] = matched_rate.get("currency", "THB")
                            st.session_state[f"h_name_{idx}_{htl_rev}"] = matched_rate["hotel_name"]
                            st.session_state[f"h_rate_{idx}_{htl_rev}"] = float(matched_rate["room_rate"])

                custom_name = st.text_input("Hotel Name *", value=h.get("hotel_name", ""), key=f"h_name_{idx}_{htl_rev}", placeholder="Hotel Name")
                h["hotel_name"] = custom_name
                if not custom_name.strip():
                    st.markdown("<div class='field-err'>⚠ Hotel name required</div>", unsafe_allow_html=True)

            with hc_in:
                cin = st.date_input("Check-In", value=models.parse_date_safe(h.get("check_in"), start_date), key=f"h_in_{idx}_{htl_rev}")
                h["check_in"] = cin
            with hc_out:
                cout = st.date_input("Check-Out", value=models.parse_date_safe(h.get("check_out"), end_date), key=f"h_out_{idx}_{htl_rev}")
                h["check_out"] = cout
                if cout <= cin:
                    st.markdown("<div class='field-err'>⚠ Check-out must be after check-in</div>", unsafe_allow_html=True)
            with hc_rm:
                rooms = st.number_input("Rooms", min_value=1, max_value=100, value=int(h.get("rooms", room_alloc["required_rooms"])), key=f"h_rooms_{idx}_{htl_rev}")
                if rooms != room_alloc["required_rooms"]:
                    h["is_auto"] = False
                h["rooms"] = int(rooms)
            with hc_nt:
                calc_h_nights = max(1, (cout - cin).days) if cout > cin else int(h.get("nights", 1) or 1)
                nts = st.number_input("Nights", min_value=1, max_value=60, value=calc_h_nights, key=f"h_nts_{idx}_{htl_rev}")
                h["nights"] = int(nts)
            with hc_rt:
                rate = st.number_input("Rate/Nt", min_value=0.0, value=float(h.get("rate", 2500.0)), step=100.0, key=f"h_rate_{idx}_{htl_rev}")
                h["rate"] = float(rate)
                if rate <= 0:
                    st.markdown("<div class='field-err'>⚠ Rate > 0</div>", unsafe_allow_html=True)
            with hc_tot:
                line_cost = rooms * nts * rate
                st.markdown(f"<div style='padding-top:26px; font-weight:700; color:#0b3c5d;'>{currency} {line_cost:,.0f}</div>", unsafe_allow_html=True)
            with hc_del:
                st.write("")
                st.write("")
                if st.button("✕", key=f"h_del_{idx}", help="Remove hotel"):
                    h_to_delete.append(idx)

            # Secondary Hotel Row: Room Category, Meal Plan + Save to Master Option (Module 2)
            hr2_1, hr2_2, hr2_3, hr2_4 = st.columns([1.4, 1.3, 2.3, 1.2])
            room_opts = ["Standard", "Superior", "Deluxe", "Executive", "Suite", "Family Room", "Pool Villa"]
            cur_rt = h.get("room_type") or "Standard"
            if cur_rt not in room_opts:
                room_opts.append(cur_rt)
            with hr2_1:
                h["room_type"] = st.selectbox("Room Category", room_opts, index=room_opts.index(cur_rt), key=f"h_rtype_{idx}_{htl_rev}")
            meal_opts = ["Room Only", "Breakfast", "Half Board", "Full Board", "All Inclusive"]
            cur_mp = h.get("meal_plan") or "Breakfast"
            if cur_mp not in meal_opts:
                meal_opts.append(cur_mp)
            with hr2_2:
                h["meal_plan"] = st.selectbox("Meal Plan", meal_opts, index=meal_opts.index(cur_mp), key=f"h_meal_{idx}_{htl_rev}")
            if sel_master == "-- Custom Hotel Entry --":
                with hr2_3:
                    h["save_to_master"] = st.checkbox(
                        "Save this hotel/room to Master Data for future use",
                        value=bool(h.get("save_to_master", False)),
                        key=f"h_savem_{idx}_{htl_rev}"
                    )
                with hr2_4:
                    if h.get("save_to_master") and st.button("💾 Save to Master Now", key=f"h_savem_btn_{idx}_{htl_rev}", use_container_width=True):
                        res = database.save_item_to_master("hotel", {
                            "destination": h.get("destination", ""),
                            "hotel_name": h.get("hotel_name", ""),
                            "room_type": h.get("room_type", "Standard"),
                            "meal_plan": h.get("meal_plan", "Breakfast"),
                            "room_rate": float(h.get("rate") or 0.0),
                            "currency": currency
                        }, created_by=_current_user_name())
                        if res["ok"]:
                            h["_saved_master_id"] = res["id"]
                            h["save_to_master"] = False
                            st.success(f"✅ {res['message']}")
                            st.rerun()
                        else:
                            st.warning(res["message"])

    for idx in sorted(h_to_delete, reverse=True):
        st.session_state["qb_hotels"].pop(idx)
    if h_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["htl_rev"] = htl_rev + 1
        st.rerun()

    hb1, hb2 = st.columns([1.5, 2.5])
    with hb1:
        if st.button("➕ Add Hotel", key="btn_add_hotel"):
            next_dest = active_city_list[len(st.session_state["qb_hotels"]) % len(active_city_list)]
            st.session_state["qb_hotels"].append({
                "hotel_name": "",
                "destination": next_dest,
                "room_type": "Deluxe",
                "meal_plan": "Breakfast",
                "check_in": start_date,
                "check_out": end_date,
                "rooms": room_alloc["required_rooms"],
                "nights": nights or 1,
                "rate": 2400.0,
                "currency": currency,
                "is_auto": True,
                "save_to_master": False
            })
            st.session_state["htl_rev"] = htl_rev + 1
            st.rerun()
    with hb2:
        if st.button("⚡ Auto-Allocate Rooms", key="btn_auto_rooms"):
            for h in st.session_state["qb_hotels"]:
                h["rooms"] = room_alloc["required_rooms"]
                h["is_auto"] = True
            st.session_state["htl_rev"] = htl_rev + 1
            st.rerun()

    # =========================================================================
    # SECTION 3: GROUND TRANSPORTATION & TRANSFERS (Vehicle Master + Filtering)
    # =========================================================================
    st.markdown('<div id="sec-transfers"></div>', unsafe_allow_html=True)
    t_hdr1, t_hdr2, t_hdr3 = st.columns([2.6, 1.3, 1.1])
    with t_hdr1:
        st.markdown("### 🚐 3. Ground Transportation & Transfers")
        st.caption("All vehicle capacities fetched directly from **Vehicle Master** (Recommended vs Maximum capacity). Supports Auto & Manual vehicle selection.")
    with t_hdr2:
        show_all_transfers = st.checkbox("Show all routes", value=False, key="chk_show_all_trf")
    with t_hdr3:
        if st.button("➕ Add Vehicle Master", key="btn_add_veh_trf", use_container_width=True):
            dialog_add_vehicle()

    t_to_delete = []
    trf_rev = st.session_state.get("trf_rev", 0)
    filtered_transfers_master = transfers_catalog if show_all_transfers else database.filter_master_by_destination(
        transfers_catalog, active_city_list, include_global=True, is_transfer=True
    )
    filtered_fleet_master = fleet_all if show_all_transfers else (
        models.get_vehicles_from_master(vehicles_catalog, destination=active_city_list) or fleet_all
    )
    veh_cats_avail = list(dict.fromkeys([v["vehicle_category"] for v in filtered_fleet_master] or models.VEHICLE_CATEGORIES))

    for idx, t in enumerate(st.session_state["qb_transfers"]):
        with st.container(border=True):
            tc1, tc2, tc3, tc4, tc5, tc6, tc7, tc8 = st.columns([1.05, 2.1, 0.9, 1.5, 0.65, 0.7, 0.95, 0.95])
            with tc1:
                t_date = st.date_input("Date", value=models.parse_date_safe(t.get("date"), start_date), key=f"t_date_{idx}_{trf_rev}")
                t["date"] = t_date
            with tc2:
                trf_options = ["-- Custom Route Entry --"] + [
                    f"{item['pickup_location']} to {item['drop_location']} – {item.get('vehicle_name') or 'Vehicle'} – {item.get('currency','THB')} {float(item['rate_per_vehicle']):,.0f} ({item['transfer_type']})"
                    for item in filtered_transfers_master
                ]
                cur_route = str(t.get("route", "") or "")
                cur_opt_idx = 0
                for opt_idx, opt in enumerate(trf_options):
                    if opt_idx > 0 and cur_route and cur_route.lower() in opt.lower():
                        cur_opt_idx = opt_idx
                        break
                sel_trf = st.selectbox("Route Master", trf_options, index=cur_opt_idx, key=f"t_master_{idx}_{trf_rev}")
                last_trf_key = f"t_last_sel_{idx}_{trf_rev}"
                if st.session_state.get(last_trf_key) != sel_trf:
                    st.session_state[last_trf_key] = sel_trf
                    if sel_trf != "-- Custom Route Entry --":
                        matched_trf = next((
                            item for item in filtered_transfers_master
                            if f"{item['pickup_location']} to {item['drop_location']} – {item.get('vehicle_name') or 'Vehicle'}" in sel_trf
                        ), None)
                        if matched_trf:
                            new_route = f"{matched_trf['pickup_location']} to {matched_trf['drop_location']}"
                            t["route"] = new_route
                            t["destination"] = matched_trf.get("destination", active_city_list[0])
                            t["rate"] = float(matched_trf["rate_per_vehicle"])
                            t["service_type"] = matched_trf.get("transfer_type", "Private")
                            if matched_trf.get("vehicle_name"):
                                t["vehicle_type"] = matched_trf["vehicle_name"]
                                mv = next((v for v in fleet_all if v["vehicle_name"].lower() == matched_trf["vehicle_name"].lower()), None)
                                if mv:
                                    t["vehicle_id"] = mv["vehicle_id"]
                                    t["vehicle_category"] = mv["vehicle_category"]
                                    t["vehicle_capacity"] = mv["recommended_passenger_capacity"]
                                    t["vehicle_max_capacity"] = mv["max_passenger_capacity"]
                            st.session_state[f"t_route_{idx}_{trf_rev}"] = new_route
                            st.session_state[f"t_rate_{idx}_{trf_rev}"] = float(matched_trf["rate_per_vehicle"])

                route_text = st.text_input("Route *", value=t.get("route", ""), key=f"t_route_{idx}_{trf_rev}", placeholder="Pickup to Drop")
                t["route"] = route_text
                if not route_text.strip():
                    st.markdown("<div class='field-err'>⚠ Route required</div>", unsafe_allow_html=True)

            with tc3:
                stype_opts = ["Private", "SIC"]
                cur_st = "SIC" if str(t.get("service_type", "Private")).upper().startswith("SIC") else "Private"
                t["service_type"] = st.selectbox("Type", stype_opts, index=stype_opts.index(cur_st), key=f"t_stype_{idx}_{trf_rev}")

            with tc4:
                if t["service_type"] == "SIC":
                    st.markdown("<div style='padding-top:26px; font-size:11.5px; color:#0369a1; font-weight:600;'>Seat-in-Coach</div>", unsafe_allow_html=True)
                    rec_cap, max_cap = 40, 40
                else:
                    # Specific vehicle from Vehicle Master (showing rec/max capacity)
                    veh_labels = [
                        f"{v['vehicle_name']} ({v['vehicle_category']} | Rec:{v['recommended_passenger_capacity']} / Max:{v['max_passenger_capacity']})"
                        for v in filtered_fleet_master
                    ]
                    cur_vname = str(t.get("vehicle_type") or "")
                    v_idx = 0
                    for vi, v in enumerate(filtered_fleet_master):
                        if cur_vname and v["vehicle_name"].lower() == cur_vname.lower():
                            v_idx = vi
                            break
                    sel_v_lbl = st.selectbox("Vehicle (Master) *", veh_labels, index=v_idx, key=f"t_veh_sel_{idx}_{trf_rev}")
                    chosen_v = filtered_fleet_master[veh_labels.index(sel_v_lbl)]
                    if chosen_v["vehicle_name"] != cur_vname:
                        t["is_auto"] = False
                        # Lookup matching transfer rate for route + vehicle if available
                        r_low = str(t.get("route", "")).lower()
                        rate_m = next((
                            tc for tc in transfers_catalog
                            if str(tc.get("pickup_location", "")).lower() in r_low
                            and str(tc.get("drop_location", "")).lower() in r_low
                            and str(tc.get("vehicle_name", "")).lower() == chosen_v["vehicle_name"].lower()
                        ), None)
                        if rate_m:
                            t["rate"] = float(rate_m["rate_per_vehicle"])
                    t["vehicle_id"] = chosen_v["vehicle_id"]
                    t["vehicle_type"] = chosen_v["vehicle_name"]
                    t["vehicle_category"] = chosen_v["vehicle_category"]
                    t["vehicle_capacity"] = chosen_v["recommended_passenger_capacity"]
                    t["vehicle_max_capacity"] = chosen_v["max_passenger_capacity"]
                    rec_cap = chosen_v["recommended_passenger_capacity"]
                    max_cap = chosen_v["max_passenger_capacity"]

            with tc5:
                pax_val = st.number_input("Pax", min_value=1, max_value=200, value=int(t.get("pax", total_pax)), key=f"t_pax_{idx}_{trf_rev}")
                t["pax"] = int(pax_val)
            with tc6:
                auto_vehs = 1 if t["service_type"] == "SIC" else math.ceil(pax_val / max(1, rec_cap))
                def_vehs = int(t.get("vehicles_required") or auto_vehs)
                vehs = st.number_input("Vehs", min_value=1, max_value=50, value=def_vehs, key=f"t_veh_{idx}_{trf_rev}")
                if vehs != auto_vehs:
                    t["is_auto"] = False
                t["vehicles_required"] = int(vehs)
            with tc7:
                t_rate = st.number_input("Rate", min_value=0.0, value=float(t.get("rate", 2500.0)), step=100.0, key=f"t_rate_{idx}_{trf_rev}")
                t["rate"] = float(t_rate)
            with tc8:
                t_calc = models.calculate_transfer_cost(pax_val, rec_cap, t_rate, t["service_type"], vehs)
                c_tot, c_del = st.columns([0.75, 0.25])
                with c_tot:
                    st.markdown(f"<div style='padding-top:26px; font-weight:700; color:#0b3c5d;'>{currency} {t_calc['cost']:,.0f}</div>", unsafe_allow_html=True)
                with c_del:
                    st.write("")
                    st.write("")
                    if st.button("✕", key=f"t_del_{idx}", help="Remove transfer"):
                        t_to_delete.append(idx)

            # Capacity Warning / Suggestion (Module 3 Req 5) + Pickup Time + Save to Master
            tr2_1, tr2_2, tr2_3, tr2_4 = st.columns([1.2, 2.8, 1.8, 1.1])
            with tr2_1:
                p_time = st.time_input("Pickup Time", value=_parse_time_obj(t.get("pickup_time"), 10, 0), key=f"t_ptime_{idx}_{trf_rev}")
                t["pickup_time"] = p_time.strftime("%H:%M")
            with tr2_2:
                if t["service_type"] != "SIC":
                    cap_chk = models.check_vehicle_capacity(pax_val, vehs, rec_cap, max_cap)
                    if cap_chk["status"] == "exceeded":
                        st.markdown(f"<div class='field-err' style='padding-top:24px;'>🚨 {cap_chk['message']}</div>", unsafe_allow_html=True)
                    elif cap_chk["status"] == "warning":
                        st.markdown(f"<div class='field-warn' style='padding-top:24px;'>⚠️ {cap_chk['message']}</div>", unsafe_allow_html=True)
                    else:
                        st.caption(f"✅ {cap_chk['message']}")
            if sel_trf == "-- Custom Route Entry --":
                with tr2_3:
                    t["save_to_master"] = st.checkbox("Save route to Master Data", value=bool(t.get("save_to_master", False)), key=f"t_savem_{idx}_{trf_rev}")
                with tr2_4:
                    if t.get("save_to_master") and st.button("💾 Save Route", key=f"t_savem_btn_{idx}_{trf_rev}", use_container_width=True):
                        parts = route_text.split(" to ", 1) if " to " in route_text else [route_text, "Drop"]
                        res = database.save_item_to_master("transfer", {
                            "destination": t.get("destination") or active_city_list[0],
                            "pickup_location": parts[0].strip(),
                            "drop_location": parts[1].strip() if len(parts) > 1 else "Drop",
                            "transfer_type": t["service_type"],
                            "vehicle_id": t.get("vehicle_id", ""),
                            "vehicle_name": t.get("vehicle_type", ""),
                            "vehicle_capacity": rec_cap,
                            "rate_per_vehicle": float(t_rate),
                            "currency": currency
                        }, created_by=_current_user_name())
                        if res["ok"]:
                            t["_saved_master_id"] = res["id"]
                            t["save_to_master"] = False
                            st.success(f"✅ {res['message']}")
                            st.rerun()
                        else:
                            st.warning(res["message"])

    for idx in sorted(t_to_delete, reverse=True):
        st.session_state["qb_transfers"].pop(idx)
    if t_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["trf_rev"] = trf_rev + 1
        st.rerun()

    tb1, tb2 = st.columns([1.5, 2.5])
    with tb1:
        if st.button("➕ Add Transfer", key="btn_add_transfer"):
            st.session_state["qb_transfers"].append({
                "date": end_date,
                "destination": active_city_list[-1],
                "route": f"{active_city_list[-1]} Hotel to BKK Airport",
                "service_type": "Private",
                "vehicle_id": veh_alloc.get("vehicle_id", ""),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "pax": total_pax,
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": 2500.0,
                "currency": currency,
                "pickup_time": "12:00",
                "is_auto": True,
                "save_to_master": False
            })
            st.session_state["trf_rev"] = trf_rev + 1
            st.rerun()
    with tb2:
        if st.button("⚡ Auto-Select Optimal Vehicles from Master", key="btn_opt_fleet"):
            for t in st.session_state["qb_transfers"]:
                if t.get("service_type") != "SIC":
                    best_v = models.calculate_vehicle_allocation(
                        t.get("pax", total_pax), vehicles_catalog=vehicles_catalog, destination=t.get("destination") or active_city_list[0]
                    )
                    t["vehicle_id"] = best_v.get("vehicle_id", "")
                    t["vehicle_category"] = best_v["category"]
                    t["vehicle_type"] = best_v["vehicle_name"]
                    t["vehicle_capacity"] = best_v["recommended_capacity"]
                    t["vehicle_max_capacity"] = best_v["max_capacity"]
                    t["vehicles_required"] = best_v["required_vehicles"]
                    t["is_auto"] = True
            st.session_state["trf_rev"] = trf_rev + 1
            st.success("✅ Optimal vehicles allocated from Vehicle Master!")
            st.rerun()

    # =========================================================================
    # SECTION 4: SIGHTSEEING (Modules 1, 2, 3, 4, 5)
    # =========================================================================
    st.markdown('<div id="sec-sightseeing"></div>', unsafe_allow_html=True)
    s_hdr1, s_hdr2 = st.columns([3.2, 1.3])
    with s_hdr1:
        st.markdown("### 🏛️ 4. Sightseeing Attractions, Timings & Vehicle Pricing")
        st.caption("Manual date & start/end time per activity &bull; 5 Pricing Modes (SIC, Private Vehicle, Combined Pricing, Ticket Only, Vehicle Only) &bull; Dynamic descriptions.")
    with s_hdr2:
        show_all_sgt = st.checkbox("Show all destinations (Sightseeing)", value=False, key="chk_show_all_sgt")

    s_to_delete = []
    sgt_rev = st.session_state.get("sgt_rev", 0)

    if not st.session_state.get("qb_sightseeing"):
        st.info("ℹ️ No sightseeing attractions added yet. Click **➕ Add Sightseeing Attraction** below to schedule tours.")
    else:
        for idx, s in enumerate(st.session_state["qb_sightseeing"]):
            with st.container(border=True):
                # Row 1: Destination, Date, Start Time, End Time, Duration, Pricing Mode, Delete
                sr1_1, sr1_2, sr1_3, sr1_4, sr1_5, sr1_6, sr1_7 = st.columns([1.15, 1.15, 0.9, 0.9, 0.75, 1.55, 0.4])

                with sr1_1:
                    cur_s_dest = s.get("destination") or active_city_list[0]
                    if cur_s_dest not in all_city_choices:
                        all_city_choices.append(cur_s_dest)
                    s["destination"] = st.selectbox(
                        "Destination *", all_city_choices,
                        index=all_city_choices.index(cur_s_dest),
                        key=f"s_dest_{idx}_{sgt_rev}"
                    )

                with sr1_2:
                    cur_act_d = models.parse_date_safe(s.get("activity_date") or s.get("date"), start_date + timedelta(days=1))
                    s_date = st.date_input("Activity Date *", value=cur_act_d, key=f"s_date_{idx}_{sgt_rev}")
                    s["date"] = s_date
                    s["activity_date"] = s_date
                    if s_date < start_date or s_date > end_date:
                        st.markdown("<div class='field-warn'>⚠ Outside travel dates</div>", unsafe_allow_html=True)

                with sr1_3:
                    st_t_obj = st.time_input("Start Time *", value=_parse_time_obj(s.get("start_time"), 9, 0), key=f"s_start_{idx}_{sgt_rev}")
                    s["start_time"] = st_t_obj.strftime("%H:%M")

                with sr1_4:
                    en_t_obj = st.time_input("End Time *", value=_parse_time_obj(s.get("end_time"), 14, 0), key=f"s_end_{idx}_{sgt_rev}")
                    s["end_time"] = en_t_obj.strftime("%H:%M")

                with sr1_5:
                    dur_mins = models.calculate_duration_minutes(s["start_time"], s["end_time"])
                    s["duration_minutes"] = max(0, dur_mins)
                    if dur_mins <= 0:
                        st.markdown("<div class='field-err' style='padding-top:24px;'>⚠ Invalid</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='padding-top:26px; font-weight:700; color:#0b3c5d; font-size:12px;'>⏱ {models.format_duration(dur_mins)}</div>", unsafe_allow_html=True)

                with sr1_6:
                    cur_mode = models.normalize_pricing_basis(
                        s.get("pricing_basis") or s.get("rate_basis"),
                        vehicle_rate=s.get("vehicle_rate", 0),
                        adult_rate=s.get("adult_rate", 0)
                    )
                    mode_idx = models.SIGHTSEEING_PRICING_MODES.index(cur_mode) if cur_mode in models.SIGHTSEEING_PRICING_MODES else 0
                    chosen_mode = st.selectbox("Pricing Mode *", models.SIGHTSEEING_PRICING_MODES, index=mode_idx, key=f"s_mode_{idx}_{sgt_rev}")
                    s["pricing_basis"] = chosen_mode
                    s["rate_basis"] = chosen_mode

                with sr1_7:
                    st.write("")
                    st.write("")
                    if st.button("✕", key=f"s_del_{idx}", help="Remove sightseeing"):
                        s_to_delete.append(idx)

                # Row 2: Attraction Master Selector (Destination-Filtered) + Custom Name + Ticket Quantities & Rates
                sr2_1, sr2_2, sr2_3 = st.columns([2.5, 2.3, 1.8])
                with sr2_1:
                    row_sgt_master = sightseeing_catalog if show_all_sgt else database.filter_master_by_destination(
                        sightseeing_catalog, [s["destination"]], include_global=True
                    )
                    sgt_options = ["-- Custom Attraction Entry --"] + [
                        f"{item['attraction_name']} ({item['destination']}) – [{item.get('pricing_mode') or item['rate_basis']}]"
                        for item in row_sgt_master
                    ]
                    cur_tour = str(s.get("attraction_name", "") or "")
                    cur_opt_idx = 0
                    for opt_idx, opt in enumerate(sgt_options):
                        if opt_idx > 0 and cur_tour and cur_tour.lower() in opt.lower():
                            cur_opt_idx = opt_idx
                            break
                    sel_sgt = st.selectbox("Attraction Master (Filtered by Destination)", sgt_options, index=cur_opt_idx, key=f"s_master_{idx}_{sgt_rev}")
                    last_sgt_key = f"s_last_sel_{idx}_{sgt_rev}"
                    if st.session_state.get(last_sgt_key) != sel_sgt:
                        st.session_state[last_sgt_key] = sel_sgt
                        if sel_sgt != "-- Custom Attraction Entry --":
                            matched_sgt = next((item for item in row_sgt_master if item["attraction_name"] in sel_sgt), None)
                            if matched_sgt:
                                m_mode = models.normalize_pricing_basis(
                                    matched_sgt.get("pricing_mode") or matched_sgt.get("rate_basis"),
                                    vehicle_rate=matched_sgt.get("vehicle_rate", 0),
                                    adult_rate=matched_sgt.get("adult_rate", 0)
                                )
                                s["attraction_name"] = matched_sgt["attraction_name"]
                                s["master_record_id"] = matched_sgt.get("sightseeing_id", "")
                                s["category"] = matched_sgt.get("ticket_category", "Standard")
                                s["pricing_basis"] = m_mode
                                s["rate_basis"] = m_mode
                                s["adult_rate"] = float(matched_sgt.get("adult_rate", 0.0))
                                s["child_rate"] = float(matched_sgt.get("child_rate", 0.0))
                                s["infant_rate"] = float(matched_sgt.get("infant_rate", 0.0))
                                s["vehicle_rate"] = float(matched_sgt.get("vehicle_rate", 0.0))
                                if matched_sgt.get("vehicle_name"):
                                    s["vehicle_type"] = matched_sgt["vehicle_name"]
                                    s["vehicle_id"] = matched_sgt.get("vehicle_id", "")
                                if matched_sgt.get("default_start_time"):
                                    s["start_time"] = matched_sgt["default_start_time"]
                                if matched_sgt.get("default_end_time"):
                                    s["end_time"] = matched_sgt["default_end_time"]
                                st.session_state[f"s_name_{idx}_{sgt_rev}"] = matched_sgt["attraction_name"]
                                st.session_state[f"s_ar_{idx}_{sgt_rev}"] = float(matched_sgt.get("adult_rate", 0.0))
                                st.session_state[f"s_cr_{idx}_{sgt_rev}"] = float(matched_sgt.get("child_rate", 0.0))
                                st.session_state[f"s_ir_{idx}_{sgt_rev}"] = float(matched_sgt.get("infant_rate", 0.0))
                                st.session_state[f"s_vr_{idx}_{sgt_rev}"] = float(matched_sgt.get("vehicle_rate", 0.0))

                    tour_name = st.text_input("Attraction Name *", value=s.get("attraction_name", ""), key=f"s_name_{idx}_{sgt_rev}", placeholder="Enter Attraction / Tour Name")
                    s["attraction_name"] = tour_name
                    if not tour_name.strip():
                        st.markdown("<div class='field-err'>⚠ Attraction name required</div>", unsafe_allow_html=True)

                needs_tickets = chosen_mode in ("Per Person – SIC", "Combined Pricing", "Ticket Only")
                needs_vehicle = chosen_mode in ("Private Vehicle", "Combined Pricing", "Vehicle Only")

                with sr2_2:
                    if needs_tickets:
                        tq1, tq2, tq3 = st.columns(3)
                        a_q = tq1.number_input("Adults", min_value=0, max_value=200, value=int(s.get("adult_qty", adults)), key=f"s_aq_{idx}_{sgt_rev}")
                        c_q = tq2.number_input("Children", min_value=0, max_value=50, value=int(s.get("child_qty", children)), key=f"s_cq_{idx}_{sgt_rev}")
                        i_q = tq3.number_input("Infants", min_value=0, max_value=30, value=int(s.get("infant_qty", infants)), key=f"s_iq_{idx}_{sgt_rev}")
                        s["adult_qty"], s["child_qty"], s["infant_qty"] = int(a_q), int(c_q), int(i_q)

                        tr1, tr2, tr3 = st.columns(3)
                        a_r = tr1.number_input("Adult Rate", min_value=0.0, value=float(s.get("adult_rate", 800.0)), step=50.0, key=f"s_ar_{idx}_{sgt_rev}")
                        c_r = tr2.number_input("Child Rate", min_value=0.0, value=float(s.get("child_rate", 400.0)), step=50.0, key=f"s_cr_{idx}_{sgt_rev}")
                        i_r = tr3.number_input("Infant Rate", min_value=0.0, value=float(s.get("infant_rate", 0.0)), step=50.0, key=f"s_ir_{idx}_{sgt_rev}")
                        s["adult_rate"], s["child_rate"], s["infant_rate"] = float(a_r), float(c_r), float(i_r)
                    else:
                        s["adult_qty"], s["child_qty"], s["infant_qty"] = 0, 0, 0
                        st.info(f"Mode: **{chosen_mode}** — Charged per vehicle (no per-person ticket rates).")

                with sr2_3:
                    if needs_vehicle:
                        v_mode_opts = ["Auto", "Manual"]
                        cur_vm = s.get("vehicle_mode", "Auto")
                        v_mode = st.radio("Vehicle Mode", v_mode_opts, index=v_mode_opts.index(cur_vm) if cur_vm in v_mode_opts else 0, horizontal=True, key=f"s_vmode_{idx}_{sgt_rev}")
                        s["vehicle_mode"] = v_mode

                        s_fleet = models.get_vehicles_from_master(vehicles_catalog, destination=s["destination"]) or fleet_all
                        if v_mode == "Auto":
                            s_pax_eff = max(1, (s.get("adult_qty", 0) + s.get("child_qty", 0) + s.get("infant_qty", 0)) or total_pax)
                            s_valloc = models.calculate_vehicle_allocation(s_pax_eff, vehicles_catalog=vehicles_catalog, destination=s["destination"])
                            s["vehicle_id"] = s_valloc.get("vehicle_id", "")
                            s["vehicle_category"] = s_valloc["category"]
                            s["vehicle_type"] = s_valloc["vehicle_name"]
                            s["vehicle_capacity"] = s_valloc["recommended_capacity"]
                            s["vehicle_max_capacity"] = s_valloc["max_capacity"]
                            s["vehicles_required"] = s_valloc["required_vehicles"]
                            s["vehicle_quantity"] = s_valloc["required_vehicles"]
                            st.caption(f"Auto: **{s['vehicle_type']}** ({s['vehicle_category']}, Cap {s['vehicle_capacity']}/{s['vehicle_max_capacity']})")
                        else:
                            # Category filter + specific vehicle from Vehicle Master
                            cat_list = list(dict.fromkeys([v["vehicle_category"] for v in s_fleet] + ["Sedan", "SUV", "Van", "Commuter", "Minibus", "Coach"]))
                            cur_vc = s.get("vehicle_category") or (s_fleet[0]["vehicle_category"] if s_fleet else "Van")
                            if cur_vc not in cat_list:
                                cat_list.insert(0, cur_vc)
                            sel_vc = st.selectbox("Vehicle Category", cat_list, index=cat_list.index(cur_vc), key=f"s_vcat_{idx}_{sgt_rev}")
                            cat_vehs = [
                                v for v in s_fleet
                                if sel_vc.lower() in v["vehicle_category"].lower()
                                or v["vehicle_category"].lower() in sel_vc.lower()
                                or (sel_vc.lower() == "commuter" and "commuter" in v["vehicle_name"].lower())
                            ] or s_fleet
                            v_labels = [f"{v['vehicle_name']} (Rec:{v['recommended_passenger_capacity']}/Max:{v['max_passenger_capacity']})" for v in cat_vehs]
                            cur_vt = str(s.get("vehicle_type") or "")
                            vt_idx = next((i for i, v in enumerate(cat_vehs) if v["vehicle_name"].lower() == cur_vt.lower()), 0)
                            sel_vl = st.selectbox("Specific Vehicle *", v_labels, index=vt_idx, key=f"s_vspec_{idx}_{sgt_rev}")
                            chosen_sv = cat_vehs[v_labels.index(sel_vl)]
                            s["vehicle_id"] = chosen_sv["vehicle_id"]
                            s["vehicle_category"] = chosen_sv["vehicle_category"]
                            s["vehicle_type"] = chosen_sv["vehicle_name"]
                            s["vehicle_capacity"] = chosen_sv["recommended_passenger_capacity"]
                            s["vehicle_max_capacity"] = chosen_sv["max_passenger_capacity"]

                        vq_c, vr_c = st.columns(2)
                        v_qty = vq_c.number_input("Veh Qty", min_value=1, max_value=30, value=max(1, int(s.get("vehicle_quantity") or s.get("vehicles_required") or 1)), key=f"s_vqty_{idx}_{sgt_rev}")
                        v_rate = vr_c.number_input("Veh Rate", min_value=0.0, value=float(s.get("vehicle_rate", 2500.0) or 2500.0), step=100.0, key=f"s_vr_{idx}_{sgt_rev}")
                        s["vehicle_quantity"] = int(v_qty)
                        s["vehicles_required"] = int(v_qty)
                        s["vehicle_rate"] = float(v_rate)
                        if v_rate <= 0:
                            st.markdown("<div class='field-err'>⚠ Vehicle rate required</div>", unsafe_allow_html=True)
                    else:
                        # SIC or Ticket Only -> ZERO private vehicle charge!
                        s["vehicle_id"] = ""
                        s["vehicle_category"] = ""
                        s["vehicle_type"] = ""
                        s["vehicle_quantity"] = 0
                        s["vehicles_required"] = 0
                        s["vehicle_rate"] = 0.0
                        if chosen_mode == "Per Person – SIC":
                            st.success("🚌 **SIC (Seat-in-Coach)** — Per-person rate only. No private vehicle charge.")
                        else:
                            st.info("🎟️ **Ticket Only** — Admission tickets only. No vehicle charge.")

                # Calculate Sightseeing Line & Dynamic Description
                s_calc = models.calculate_sightseeing_cost(
                    chosen_mode,
                    s.get("adult_qty", 0), s.get("child_qty", 0), s.get("infant_qty", 0),
                    s.get("adult_rate", 0.0), s.get("child_rate", 0.0), s.get("infant_rate", 0.0),
                    s.get("vehicle_rate", 0.0),
                    vehicle_capacity=s.get("vehicle_capacity", 8),
                    manual_veh=s.get("vehicle_quantity") if needs_vehicle else 0,
                    pricing_basis=chosen_mode,
                    vehicle_category=s.get("vehicle_category", ""),
                    vehicle_name=s.get("vehicle_type", "")
                )
                s["service_description"] = s_calc["service_description"]
                s["ticket_cost"] = s_calc["ticket_cost"]
                s["transport_cost"] = s_calc["transport_cost"]
                s["total_amount"] = s_calc["cost"]

                # Row 3: Combined Pricing Breakdown Card OR Dynamic Service Description Bar + Save to Master
                if chosen_mode == "Combined Pricing":
                    st.markdown(f"""
                        <div class="combined-card">
                            <b>{s['attraction_name'] or 'Tour'} – Combined Pricing</b> &bull;
                            <span>Service: <b>{s['service_description']}</b></span><br>
                            Adult Ticket: <b>{currency} {s.get('adult_rate',0):,.0f}</b> &times; {s.get('adult_qty',0)} |
                            Child Ticket: <b>{currency} {s.get('child_rate',0):,.0f}</b> &times; {s.get('child_qty',0)} |
                            Ticket Subtotal: <b>{currency} {s_calc['ticket_cost']:,.2f}</b> &nbsp;&bull;&nbsp;
                            Vehicle: <b>{s.get('vehicle_type') or 'Not Selected'}</b> &times; <b>{s.get('vehicle_quantity',1)}</b> @ {currency} {s.get('vehicle_rate',0):,.0f} = <b>{currency} {s_calc['transport_cost']:,.2f}</b> &nbsp;&bull;&nbsp;
                            <span style="color:#0b3c5d; font-size:12.5px;"><b>Combined Total: {currency} {s_calc['cost']:,.2f}</b></span>
                        </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                        <div style="background:#f8fafc; border-left:3px solid #0b3c5d; padding:6px 12px; border-radius:4px; font-size:11.5px; display:flex; justify-content:space-between;">
                            <span><b>Display Description:</b> {s['service_description']}</span>
                            <span style="color:#0b3c5d; font-weight:700;">Line Total: {currency} {s_calc['cost']:,.2f}</span>
                        </div>
                    """, unsafe_allow_html=True)

                # Capacity warning for sightseeing vehicle
                if needs_vehicle and s.get("vehicle_type"):
                    s_pax_chk = max(1, (s.get("adult_qty", 0) + s.get("child_qty", 0) + s.get("infant_qty", 0)) or total_pax)
                    scap = models.check_vehicle_capacity(
                        s_pax_chk, s.get("vehicle_quantity", 1),
                        s.get("vehicle_capacity", 8), s.get("vehicle_max_capacity", 10)
                    )
                    if scap["status"] == "exceeded":
                        st.markdown(f"<div class='field-err'>🚨 {scap['message']}</div>", unsafe_allow_html=True)
                    elif scap["status"] == "warning":
                        st.markdown(f"<div class='field-warn'>⚠️ {scap['message']}</div>", unsafe_allow_html=True)

                # Save Custom Sightseeing to Master Data (Module 2 Req 3)
                if sel_sgt == "-- Custom Attraction Entry --":
                    sm1, sm2 = st.columns([2.8, 1.4])
                    with sm1:
                        s["save_to_master"] = st.checkbox(
                            "Save this sightseeing attraction to Master Data for future use",
                            value=bool(s.get("save_to_master", False)),
                            key=f"s_savem_{idx}_{sgt_rev}"
                        )
                    with sm2:
                        if s.get("save_to_master") and st.button("💾 Save Attraction to Master", key=f"s_savem_btn_{idx}_{sgt_rev}", use_container_width=True):
                            res = database.save_item_to_master("sightseeing", {
                                "destination": s.get("destination", ""),
                                "attraction_name": s.get("attraction_name", ""),
                                "ticket_category": s.get("category", "Standard"),
                                "rate_basis": chosen_mode,
                                "pricing_mode": chosen_mode,
                                "vehicle_id": s.get("vehicle_id", ""),
                                "vehicle_category": s.get("vehicle_category", ""),
                                "vehicle_name": s.get("vehicle_type", ""),
                                "adult_rate": float(s.get("adult_rate", 0.0)),
                                "child_rate": float(s.get("child_rate", 0.0)),
                                "infant_rate": float(s.get("infant_rate", 0.0)),
                                "vehicle_rate": float(s.get("vehicle_rate", 0.0)),
                                "default_start_time": s.get("start_time", "09:00"),
                                "default_end_time": s.get("end_time", "14:00"),
                                "service_description": s.get("service_description", ""),
                                "currency": currency
                            }, created_by=_current_user_name())
                            if res["ok"]:
                                s["master_record_id"] = res["id"]
                                s["save_to_master"] = False
                                st.success(f"✅ {res['message']}")
                                st.rerun()
                            else:
                                st.warning(res["message"])

    for idx in sorted(s_to_delete, reverse=True):
        st.session_state["qb_sightseeing"].pop(idx)
    if s_to_delete:
        regenerate_current_itinerary(force=True)
        st.session_state["sgt_rev"] = sgt_rev + 1
        st.rerun()

    # Live Schedule Conflict Detection & Override Confirmation (Module 1 Req 2)
    sched_conflicts = models.detect_schedule_conflicts(
        st.session_state.get("qb_sightseeing", []),
        st.session_state.get("qb_transfers", []),
        start_date=start_date,
        return_date=end_date,
        destinations_list=st.session_state.get("qb_destinations", [])
    )
    if sched_conflicts:
        st.markdown("<div class='val-box-warn'><b>⚠️ Sightseeing Schedule Warnings & Conflicts Detected:</b></div>", unsafe_allow_html=True)
        for cf in sched_conflicts:
            if cf["severity"] == "error":
                st.error(f"❌ {cf['message']}")
            else:
                st.warning(f"⚠️ {cf['message']}")
        st.session_state["qb_conflict_override"] = st.checkbox(
            "✓ I confirm operational approval to override scheduling conflict warnings",
            value=bool(st.session_state.get("qb_conflict_override", False)),
            key="chk_override_conflicts"
        )
    else:
        st.session_state["qb_conflict_override"] = False

    sb1, sb2 = st.columns([1.8, 2.2])
    with sb1:
        if st.button("➕ Add Sightseeing Attraction", key="btn_add_tour"):
            default_s_date = min(end_date, start_date + timedelta(days=1))
            st.session_state["qb_sightseeing"].append({
                "date": default_s_date,
                "activity_date": default_s_date,
                "start_time": "09:00",
                "end_time": "14:00",
                "duration_minutes": 300,
                "attraction_name": "",
                "destination": active_city_list[0],
                "category": "Standard",
                "rate_basis": "Per Person – SIC",
                "pricing_basis": "Per Person – SIC",
                "service_description": "Seat-in-Coach Transfer",
                "adult_qty": adults,
                "adult_rate": 800.0,
                "child_qty": children,
                "child_rate": 400.0,
                "infant_qty": infants,
                "infant_rate": 0.0,
                "vehicle_id": "",
                "vehicle_category": "",
                "vehicle_type": "",
                "vehicle_capacity": veh_alloc["recommended_capacity"],
                "vehicle_max_capacity": veh_alloc["max_capacity"],
                "vehicles_required": 0,
                "vehicle_quantity": 0,
                "vehicle_rate": 0.0,
                "vehicle_mode": "Auto",
                "currency": currency,
                "is_auto": True,
                "save_to_master": False
            })
            st.session_state["sgt_rev"] = sgt_rev + 1
            st.rerun()
    with sb2:
        if st.session_state.get("qb_sightseeing"):
            if st.button("🗑️ Clear All Tours (Hotel & Transfer Only)", key="btn_clear_all_tours"):
                st.session_state["qb_sightseeing"] = []
                regenerate_current_itinerary(force=True)
                st.session_state["sgt_rev"] = sgt_rev + 1
                st.rerun()

    # =========================================================================
    # SECTION 5: DESTINATION-WISE STAY DETAILS & DAY-WISE ITINERARY (Module 6)
    # =========================================================================
    st.markdown('<div id="sec-itinerary"></div>', unsafe_allow_html=True)
    st.markdown("### 🗺️ 5. Destination-Wise Stay Details & Day-Wise Itinerary")

    # Always show complete destination-wise stay summary covering ALL destinations
    stay_details = models.build_destination_stay_details(
        st.session_state.get("qb_destinations", []),
        hotels=st.session_state.get("qb_hotels", []),
        start_date=start_date,
        return_date=end_date,
        fallback_destination=st.session_state["qb_destination"]
    )
    if stay_details:
        stay_cols = st.columns(min(4, max(1, len(stay_details))))
        for s_i, sd in enumerate(stay_details):
            with stay_cols[s_i % len(stay_cols)]:
                c_in_s = sd["check_in"].strftime("%d %b %Y") if hasattr(sd["check_in"], "strftime") else str(sd["check_in"])
                c_out_s = sd["check_out"].strftime("%d %b %Y") if hasattr(sd["check_out"], "strftime") else str(sd["check_out"])
                st.markdown(f"""
                    <div style="background:#ffffff; border:1px solid #cbd5e1; border-top:3px solid #0b3c5d; border-radius:8px; padding:10px 12px; margin-bottom:10px; font-size:12px;">
                        <div style="font-weight:700; color:#0b3c5d;">{sd['destination_sequence']}. {sd['destination']} – {sd['nights']} {'Night' if sd['nights']==1 else 'Nights'}</div>
                        <div style="color:#1e293b; font-weight:600; margin-top:3px;">🏨 {sd['hotel_name']}</div>
                        <div style="color:#475569; font-size:11px;">Room: {sd['room_category']} ({sd['rooms']} {'Rm' if sd['rooms']==1 else 'Rms'}) &bull; {sd['meal_plan']}</div>
                        <div style="color:#64748b; font-size:11px; margin-top:2px;">📅 {c_in_s} &rarr; {c_out_s}</div>
                    </div>
                """, unsafe_allow_html=True)

    # Always keep itinerary fresh unless user explicitly edited it
    if not st.session_state.get("qb_itinerary_edited", False) or len(st.session_state.get("qb_itinerary_days", [])) != days:
        regenerate_current_itinerary(force=False)

    ic1, ic2 = st.columns(2)
    with ic1:
        if st.button("⚡ Refresh Itinerary from Current Services", use_container_width=True):
            regenerate_current_itinerary(force=True)
            st.success("✅ Itinerary regenerated strictly following destination sequence!")
            st.rerun()
    with ic2:
        if st.button("↩️ Reset Manual Itinerary Edits", use_container_width=True):
            regenerate_current_itinerary(force=True)
            st.rerun()

    itin_rev = st.session_state.get("itin_rev", 0)
    with st.expander("Preview & Edit Day-by-Day Program Schedule", expanded=True):
        for d_idx, day_item in enumerate(st.session_state["qb_itinerary_days"]):
            st.markdown(f"""
                <div style="background:#f1f5f9; border-left:3px solid #0b3c5d; padding:6px 12px; border-radius:4px; margin-bottom:6px;">
                    <b>📅 {day_item.get('display_date', f'Day {d_idx+1}')}</b> &bull; <span style="color:#0b3c5d; font-weight:600;">{day_item.get('title', '')}</span>
                </div>
            """, unsafe_allow_html=True)
            dc1, dc2 = st.columns([1.5, 2.5])
            with dc1:
                new_title = st.text_input(
                    f"Day {day_item.get('day_number', d_idx+1)} Title",
                    value=day_item.get("title", ""),
                    key=f"itin_title_{d_idx}_{itin_rev}"
                )
                if new_title != day_item.get("title"):
                    day_item["title"] = new_title
                    day_item["is_custom"] = True
                    st.session_state["qb_itinerary_edited"] = True
                if day_item.get("overnight"):
                    st.caption(f"🏨 **Stay:** {day_item['overnight']}")
            with dc2:
                new_desc = st.text_area(
                    f"Day {day_item.get('day_number', d_idx+1)} Description",
                    value=day_item.get("description", ""),
                    height=68,
                    key=f"itin_desc_{d_idx}_{itin_rev}"
                )
                if new_desc != day_item.get("description"):
                    day_item["description"] = new_desc
                    day_item["is_custom"] = True
                    st.session_state["qb_itinerary_edited"] = True

    # =========================================================================
    # SECTION 6: MARKUP, PRICING & VALIDATION SUMMARY (Module 7)
    # =========================================================================
    st.markdown('<div id="sec-pricing"></div>', unsafe_allow_html=True)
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
        "destination": st.session_state["qb_destination"],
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
        "itinerary_days": st.session_state["qb_itinerary_days"],
        "conflict_override_confirmed": bool(st.session_state.get("qb_conflict_override", False))
    }

    calc = models.calculate_quotation_totals(payload)

    # Service-Wise Financial Summary Card
    st.markdown(f"""
        <div style="background: #0b3c5d; color: white; border-radius: 10px; padding: 18px 24px; margin-top: 12px; box-shadow: 0 4px 12px rgba(11,60,93,0.15);">
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 14px; margin-bottom: 12px;">
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">1. Hotel Total</div><div style="font-size:17px;font-weight:700;">{currency} {calc['total_hotel_cost']:,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">2. Transfer Total</div><div style="font-size:17px;font-weight:700;">{currency} {calc['total_transfer_cost']:,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">3. Tour Tickets</div><div style="font-size:17px;font-weight:700;">{currency} {calc.get('total_sightseeing_tickets', 0.0):,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">4. Tour Transport</div><div style="font-size:17px;font-weight:700;">{currency} {calc.get('total_sightseeing_transport', 0.0):,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">Total Net Cost</div><div style="font-size:17px;font-weight:700;color:#6ee7b7;">{currency} {calc['total_net_cost']:,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">Markup Amount</div><div style="font-size:17px;font-weight:700;">{currency} {calc['markup_amount']:,.2f}</div></div>
                <div><div style="color:#93c5fd;font-size:11px;text-transform:uppercase;">Selling / Pax</div><div style="font-size:17px;font-weight:700;color:#fde047;">{currency} {calc['selling_per_pax']:,.2f}</div></div>
            </div>
            <div style="border-top:1px solid rgba(255,255,255,0.2); padding-top:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                <div>
                    <div style="font-size:15px;font-weight:700;">GRAND SELLING PRICE ({currency})</div>
                    <div style="font-size:11px;color:#cbd5e1;">Issued by: <b>{office_snapshot.get('legal_name')}</b> ({issuing_office})</div>
                </div>
                <div style="font-size:28px;font-weight:800;color:#fde047;">{currency} {calc['final_selling_price']:,.2f}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # --- VALIDATION ENGINE PANEL (Module 7 Req 13) ---
    val_res = models.validate_quotation(payload, calc, vehicles_catalog=vehicles_catalog)
    val_errors = val_res["errors"]
    val_warnings = val_res["warnings"]

    section_anchor_map = {
        "info": ("Section 1: Quotation Info", "#sec-info"),
        "destinations": ("Section 1: Destinations", "#sec-info"),
        "hotels": ("Section 2: Hotels", "#sec-hotels"),
        "transfers": ("Section 3: Transfers", "#sec-transfers"),
        "sightseeing": ("Section 4: Sightseeing", "#sec-sightseeing"),
        "pricing": ("Section 6: Pricing", "#sec-pricing")
    }

    if val_errors or val_warnings:
        st.markdown("### 🛡️ Quotation Validation Summary")
        if val_errors:
            err_items_html = ""
            for e in val_errors:
                sec_lbl, sec_href = section_anchor_map.get(e["section"], ("Quotation", "#sec-info"))
                err_items_html += (
                    f"<li style='margin-bottom:4px;'>"
                    f"<a href='{sec_href}' style='color:#991b1b;font-weight:700;text-decoration:underline;'>[{sec_lbl}]</a> "
                    f"<b>{e['message']}</b>"
                    f"{(' — <span style=\"color:#7f1d1d;\">' + e['guidance'] + '</span>') if e.get('guidance') else ''}"
                    f"</li>"
                )
            st.markdown(f"""
                <div class="val-box-err">
                    <div style="color:#b91c1c; font-weight:800; font-size:13px; margin-bottom:6px;">
                        ❌ {len(val_errors)} Blocking Validation Error(s) — Fix before Finalizing / Issuing (Draft save still permitted)
                    </div>
                    <ul style="margin:0; padding-left:18px; font-size:12px;">{err_items_html}</ul>
                </div>
            """, unsafe_allow_html=True)

        if val_warnings:
            warn_items_html = ""
            for w in val_warnings:
                sec_lbl, sec_href = section_anchor_map.get(w["section"], ("Quotation", "#sec-info"))
                warn_items_html += (
                    f"<li style='margin-bottom:4px;'>"
                    f"<a href='{sec_href}' style='color:#92400e;font-weight:700;text-decoration:underline;'>[{sec_lbl}]</a> "
                    f"<b>{w['message']}</b>"
                    f"{(' — <span style=\"color:#78350f;\">' + w['guidance'] + '</span>') if w.get('guidance') else ''}"
                    f"</li>"
                )
            st.markdown(f"""
                <div class="val-box-warn">
                    <div style="color:#b45309; font-weight:800; font-size:13px; margin-bottom:6px;">
                        ⚠️ {len(val_warnings)} Operational Warning(s)
                    </div>
                    <ul style="margin:0; padding-left:18px; font-size:12px;">{warn_items_html}</ul>
                </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✅ All mandatory fields validated. Quotation is ready for Final Issuance!")

    # =========================================================================
    # SECTION 7: SAVE DRAFT, FINALIZE/ISSUE, PDF & WHATSAPP PREVIEW
    # =========================================================================
    st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)
    act1, act2, act3, act4, act5 = st.columns([1.4, 1.5, 1.4, 1.4, 0.9])
    safe_payload = make_json_safe(payload)
    cur_user = _current_user_name()

    def _save_with_status(target_status):
        saved_masters = _persist_checked_master_items(
            st.session_state["qb_hotels"], st.session_state["qb_transfers"], st.session_state["qb_sightseeing"], cur_user
        )
        safe_p = make_json_safe(payload)
        if is_edit_mode:
            if is_issued_quote:
                # Module 11 Req 17: Protect issued quotation -> create new revision automatically
                new_rev_id = database.create_new_quotation_version(
                    source_quote_id=edit_qid,
                    quote_payload=safe_p,
                    calc_result=calc,
                    created_by=cur_user
                )
                if target_status != "Draft" and new_rev_id:
                    database.update_quotation_status(new_rev_id, target_status)
                st.session_state["last_saved_quote_id"] = new_rev_id
                st.session_state["qb_edit_quote_id"] = new_rev_id
                st.session_state["qb_edit_revision"] = edit_rev + 1
                st.session_state["qb_edit_status"] = target_status
                msg = f"✅ Preserved issued {edit_qid} and created new revision **{new_rev_id}** ({target_status})!"
            else:
                database.update_existing_quotation(edit_qid, safe_p, calc, status=target_status, modified_by=cur_user)
                st.session_state["last_saved_quote_id"] = edit_qid
                st.session_state["qb_edit_status"] = target_status
                msg = f"✅ Quotation **{edit_qid}** saved as **{target_status}**!"
        else:
            saved_id = database.save_quotation(safe_p, calc, status=target_status, created_by=cur_user)
            st.session_state["last_saved_quote_id"] = saved_id
            msg = f"✅ Quotation saved as **{target_status}**! ID: **{saved_id}**"

        if saved_masters:
            msg += " | Master Data saved: " + ", ".join(saved_masters)
        return msg

    with act1:
        if st.button("💾 Save as Draft", use_container_width=True, help="Save incomplete or work-in-progress quotation as Draft"):
            msg = _save_with_status("Draft")
            st.success(msg)

    with act2:
        has_unapproved_conflicts = bool(sched_conflicts) and not bool(st.session_state.get("qb_conflict_override", False))
        can_issue = (len(val_errors) == 0) and (not has_unapproved_conflicts)
        if st.button(
            "🚀 Finalize & Issue Quotation",
            type="primary",
            use_container_width=True,
            disabled=not can_issue,
            help="Blocked until all mandatory fields are complete and schedule conflicts resolved/approved"
        ):
            msg = _save_with_status("Sent")
            st.success(msg)

    current_qid = edit_qid if is_edit_mode else (st.session_state.get("last_saved_quote_id") or "QTN-2026-DRAFT")
    with act3:
        try:
            pdf_bytes = pdf_generator.generate_quotation_pdf(payload, calc, current_qid, settings, office_snapshot)
            st.download_button(
                label="⬇️ Download PDF",
                data=pdf_bytes,
                file_name=f"Quotation_{current_qid}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"PDF Error: {str(e)}")

    wa_text = whatsapp_builder.build_whatsapp_message(payload, calc, current_qid, settings, office_snapshot)
    wa_url = whatsapp_builder.get_whatsapp_web_url(wa_text)
    with act4:
        st.markdown(
            f'<a href="{wa_url}" target="_blank" style="text-decoration:none;">'
            f'<div style="background-color:#25d366; color:white; padding:9px 14px; border-radius:8px; text-align:center; font-weight:600; font-size:13.5px;">💬 Open in WhatsApp</div></a>',
            unsafe_allow_html=True
        )

    with act5:
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state["qb_edit_mode"] = False
            st.session_state["qb_edit_quote_id"] = None
            st.session_state["qb_edit_status"] = "Draft"
            st.session_state.pop("last_saved_quote_id", None)
            for k in ["qb_hotels", "qb_transfers", "qb_sightseeing", "qb_itinerary_days", "qb_destinations"]:
                st.session_state.pop(k, None)
            for k in list(st.session_state.keys()):
                if k.startswith(("h_", "t_", "s_", "itin_", "mc_", "wa_preview_")):
                    del st.session_state[k]
            init_builder_state()
            st.rerun()

    # Dedicated WhatsApp Message Preview (Module 8 Req 14) - dynamic content-hashed key guarantees instant live refresh
    wa_hash = hashlib.md5(wa_text.encode("utf-8")).hexdigest()[:12]
    with st.expander("👁️ Preview WhatsApp Message (Destination-Wise Nights & Vehicle Details)", expanded=True):
        st.text_area(
            "WhatsApp Quotation Preview (Live-Synced — Copy or Verify Before Sending)",
            value=wa_text,
            height=260,
            key=f"wa_preview_{wa_hash}"
        )
        st.caption("All destinations, nights, hotels, room categories, vehicles, sightseeing modes, and selling price update live on every change.")
