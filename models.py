"""
TRIPTOASIA DMC - CORE CALCULATION ENGINE & DATA MODELS
File: models.py
Implements the 4 core pricing methods:
  1. Hotel: Rooms * Nights * Rate
  2. Transfer: Vehicles Required * Rate, Vehicles = ceil(Pax / Capacity)
  3. Sightseeing (Per Person): (Adults * Rate) + (Children * Rate) + (Infants * Rate)
  4. Sightseeing (Per Vehicle): Vehicles Required * Rate, Vehicles = ceil(Pax / Capacity)
"""

import math
from datetime import datetime, date, time as dt_time, timedelta

SIGHTSEEING_PRICING_MODES = [
    "Per Person – SIC",
    "Private Vehicle",
    "Combined Pricing",
    "Ticket Only",
    "Vehicle Only"
]

VEHICLE_CATEGORIES = [
    "Sedan",
    "SUV",
    "MPV",
    "Van",
    "Commuter",
    "Minibus",
    "Coach",
    "Luxury Coach"
]

DEFAULT_EXCHANGE_RATES = {
    "THB_THB": 1.0,
    "THB_INR": 2.45,
    "INR_THB": 0.408,
    "USD_THB": 36.50,
    "THB_USD": 0.0274,
    "EUR_THB": 39.50,
    "THB_EUR": 0.0253
}


def parse_date_safe(val, fallback=None):
    if val is None or val == "":
        return fallback
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).split("T")[0].split()[0].strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except Exception:
            pass
    return fallback


def parse_time_to_minutes(t_val):
    """Converts 'HH:MM', 'HH:MM:SS', or datetime.time to minutes since midnight."""
    if t_val is None or t_val == "":
        return None
    if isinstance(t_val, datetime):
        return t_val.hour * 60 + t_val.minute
    if isinstance(t_val, dt_time):
        return t_val.hour * 60 + t_val.minute
    s = str(t_val).strip()
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
        try:
            parsed = datetime.strptime(s, fmt)
            return parsed.hour * 60 + parsed.minute
        except Exception:
            pass
    return None


def calculate_duration_minutes(start_time, end_time):
    s_min = parse_time_to_minutes(start_time)
    e_min = parse_time_to_minutes(end_time)
    if s_min is None or e_min is None:
        return 0
    return e_min - s_min


def format_duration(minutes):
    if not minutes or minutes <= 0:
        return "0m"
    hrs = int(minutes) // 60
    mins = int(minutes) % 60
    if hrs > 0 and mins > 0:
        return f"{hrs}h {mins:02d}m"
    if hrs > 0:
        return f"{hrs}h"
    return f"{mins}m"


def normalize_pricing_basis(raw_basis, vehicle_rate=0.0, adult_rate=0.0):
    """
    Normalizes legacy and modern sightseeing pricing modes into one of:
      - 'Per Person – SIC'
      - 'Private Vehicle'
      - 'Combined Pricing'
      - 'Ticket Only'
      - 'Vehicle Only'
    Preserves backward compatibility with legacy 'Per Person', 'Per Vehicle', 'Combined (Tickets + Vehicle)'.
    """
    b = str(raw_basis or "").strip()
    bu = b.upper()
    v_r = float(vehicle_rate or 0.0)
    a_r = float(adult_rate or 0.0)

    if "SIC" in bu or "SEAT-IN-COACH" in bu or "SEAT IN COACH" in bu:
        return "Per Person – SIC"
    if "COMBINED" in bu:
        return "Combined Pricing"
    if "TICKET ONLY" in bu or "ADMISSION" in bu:
        return "Ticket Only"
    if "VEHICLE ONLY" in bu:
        return "Vehicle Only"
    if "PRIVATE VEHICLE" in bu:
        return "Private Vehicle"
    if "PER VEHICLE" in bu or ("VEHICLE" in bu and "PERSON" not in bu):
        return "Private Vehicle"
    # Legacy "Per Person"
    if a_r > 0 and v_r > 0:
        return "Combined Pricing"
    if v_r > 0 and a_r == 0:
        return "Private Vehicle"
    if bu == "PER PERSON":
        return "Ticket Only"
    return "Per Person – SIC"


def generate_service_description(pricing_basis, vehicle_category="", vehicle_name="", custom_description=""):
    """
    Dynamically generates accurate service description based on pricing mode and selected vehicle.
    Never displays 'Private Charter' for SIC or Ticket Only services.
    """
    if custom_description and str(custom_description).strip():
        return str(custom_description).strip()

    mode = normalize_pricing_basis(pricing_basis)
    v_name = str(vehicle_name or "").strip()
    v_cat = str(vehicle_category or "").strip()
    v_cat_u = v_cat.upper()
    v_name_u = v_name.upper()

    if mode == "Per Person – SIC":
        return "Seat-in-Coach Transfer"
    if mode == "Ticket Only":
        return "Attraction Admission Ticket"

    # Build clean vehicle descriptor
    if "COMMUTER" in v_name_u or "COMMUTER" in v_cat_u:
        veh_desc = v_name if v_name else "Commuter"
        private_label = "Private Commuter Transfer"
    elif "SEDAN" in v_cat_u:
        veh_desc = v_name if v_name else "Sedan"
        private_label = "Private Sedan Transfer"
    elif "SUV" in v_cat_u:
        veh_desc = v_name if v_name else "SUV"
        private_label = "Private SUV Transfer"
    elif "MPV" in v_cat_u or "INNOVA" in v_name_u or "INNOVA" in v_cat_u:
        veh_desc = v_name if v_name else "MPV"
        private_label = "Private MPV Transfer"
    elif "MINIBUS" in v_cat_u or "MINI BUS" in v_cat_u:
        veh_desc = v_name if v_name else "Minibus"
        private_label = "Private Minibus Transfer"
    elif "COACH" in v_cat_u:
        veh_desc = v_name if v_name else "Coach"
        private_label = "Private Coach Transfer"
    elif "VAN" in v_cat_u:
        veh_desc = v_name if v_name else "Van"
        private_label = "Private Van Charter"
    else:
        veh_desc = v_name or v_cat or "Vehicle"
        private_label = f"Private {veh_desc} Transfer"

    if mode == "Combined Pricing":
        return f"Attraction Ticket + {veh_desc} Transfer"

    # Private Vehicle or Vehicle Only
    return private_label

def calculate_days_and_nights(start_val, end_val):
    """Calculate total days and nights between two dates."""
    if not start_val or not end_val:
        return 1, 0
    if isinstance(start_val, str):
        start_val = datetime.strptime(start_val, "%Y-%m-%d").date()
    if isinstance(end_val, str):
        end_val = datetime.strptime(end_val, "%Y-%m-%d").date()
    
    diff = (end_val - start_val).days
    nights = max(0, diff)
    days = nights + 1 if diff >= 0 else 1
    return days, nights

def calculate_vehicles_required(total_pax, capacity):
    """
    Vehicle Calculation Formula:
    Vehicles Required = ceil(Total Pax / Vehicle Capacity)
    Example: 23 passengers with a 10-seat vehicle require 3 vehicles.
    """
    pax = max(1, int(total_pax or 1))
    cap = max(1, int(capacity or 10))
    return math.ceil(pax / cap)

def calculate_hotel_cost(rooms, nights, rate, extra_bed=0, child_rate=0):
    """Pricing Method 1: Hotel (Per Room / Per Night)"""
    r = max(1, int(rooms or 1))
    n = max(1, int(nights or 1))
    base_rate = max(0.0, float(rate or 0.0))
    return r * n * base_rate + float(extra_bed or 0.0) + float(child_rate or 0.0)

def calculate_transfer_cost(pax, capacity, rate, service_type="Private", manual_veh=None):
    """
    Pricing Method 2: Transfer (Per Vehicle or SIC)
    Private: Vehicles Required * Rate per Vehicle
    SIC: Pax * Rate per Pax
    """
    pax_cnt = max(1, int(pax or 1))
    cap = max(1, int(capacity or 10))
    rate_val = max(0.0, float(rate or 0.0))
    
    if service_type and service_type.strip().upper() == "SIC":
        return {
            "vehicles_required": 1,
            "vehicle_capacity": cap,
            "cost": pax_cnt * rate_val,
            "rate_basis": "Per Person (SIC)"
        }
    else:
        veh = int(manual_veh) if manual_veh else calculate_vehicles_required(pax_cnt, cap)
        return {
            "vehicles_required": veh,
            "vehicle_capacity": cap,
            "cost": veh * rate_val,
            "rate_basis": "Per Vehicle"
        }

def calculate_sightseeing_cost(rate_basis, adult_qty, child_qty, infant_qty,
                               adult_rate, child_rate, infant_rate,
                               vehicle_rate, vehicle_capacity=10, manual_veh=None,
                               pricing_basis=None, vehicle_category="", vehicle_name="",
                               custom_description=""):
    """
    Supports ALL 5 sightseeing pricing modes (+ legacy compatibility):
      1. Per Person – SIC (Adult/Child/Infant per person, ZERO private vehicle charge)
      2. Private Vehicle (Vehicles Required * Vehicle Rate)
      3. Combined Pricing (Adult/Child/Infant Tickets + Vehicles Required * Vehicle Rate)
      4. Ticket Only (Adult/Child/Infant Tickets, ZERO vehicle charge)
      5. Vehicle Only (Vehicles Required * Vehicle Rate)
    """
    raw_basis = pricing_basis or rate_basis or "Per Person – SIC"
    mode = normalize_pricing_basis(raw_basis, vehicle_rate=vehicle_rate, adult_rate=adult_rate)

    a_qty = max(0, int(adult_qty or 0))
    c_qty = max(0, int(child_qty or 0))
    i_qty = max(0, int(infant_qty or 0))
    total_pax = max(1, a_qty + c_qty + i_qty)

    cap = max(1, int(vehicle_capacity or 10))
    needs_vehicle = mode in ("Private Vehicle", "Combined Pricing", "Vehicle Only")
    if needs_vehicle:
        veh = int(manual_veh) if (manual_veh is not None and int(manual_veh) > 0) else calculate_vehicles_required(total_pax, cap)
    else:
        veh = 0

    a_r = max(0.0, float(adult_rate or 0.0))
    c_r = max(0.0, float(child_rate or 0.0))
    i_r = max(0.0, float(infant_rate or 0.0))
    v_r = max(0.0, float(vehicle_rate or 0.0)) if needs_vehicle else 0.0

    a_cost = a_qty * a_r
    c_cost = c_qty * c_r
    i_cost = i_qty * i_r

    if mode in ("Per Person – SIC", "Ticket Only"):
        ticket_cost = a_cost + c_cost + i_cost
        transport_cost = 0.0
        total_cost = ticket_cost
    elif mode in ("Private Vehicle", "Vehicle Only"):
        ticket_cost = 0.0
        transport_cost = veh * v_r
        total_cost = transport_cost
    else:  # Combined Pricing
        ticket_cost = a_cost + c_cost + i_cost
        transport_cost = veh * v_r
        total_cost = ticket_cost + transport_cost

    svc_desc = generate_service_description(
        mode,
        vehicle_category=vehicle_category,
        vehicle_name=vehicle_name,
        custom_description=custom_description
    )

    return {
        "rate_basis": mode,
        "pricing_basis": mode,
        "service_description": svc_desc,
        "vehicles_required": veh,
        "vehicle_quantity": veh,
        "vehicle_capacity": cap,
        "adult_cost": a_cost,
        "child_cost": c_cost,
        "infant_cost": i_cost,
        "ticket_cost": ticket_cost,
        "transport_cost": transport_cost,
        "cost": total_cost
    }

def convert_currency(amount, from_curr, to_curr, rates=None):
    """Convert amount between currencies using exchange rates map."""
    if not amount or math.isnan(amount):
        return 0.0
    from_c = (from_curr or "THB").upper()
    to_c = (to_curr or "THB").upper()
    if from_c == to_c:
        return float(amount)
    
    r_map = rates or DEFAULT_EXCHANGE_RATES
    pair = f"{from_c}_{to_c}"
    if pair in r_map:
        return float(amount) * r_map[pair]
    
    # Via THB base
    to_thb = f"{from_c}_THB"
    thb_to_target = f"THB_{to_c}"
    if to_thb in r_map and thb_to_target in r_map:
        thb_amt = float(amount) * r_map[to_thb]
        return thb_amt * r_map[thb_to_target]
    
    # Inverse
    inv_pair = f"{to_c}_{from_c}"
    if inv_pair in r_map and r_map[inv_pair] != 0:
        return float(amount) / r_map[inv_pair]
    
    return float(amount)

def apply_rounding(amount, policy="NEAREST_10"):
    """Apply commercial rounding policy."""
    if not amount or math.isnan(amount):
        return 0.0
    amt = float(amount)
    policy = (policy or "NEAREST_10").upper()
    
    if policy == "NEAREST_100":
        return round(amt / 100.0) * 100.0
    elif policy == "NEAREST_10":
        return round(amt / 10.0) * 10.0
    elif policy == "NEAREST_1":
        return round(amt)
    else:  # NONE
        return round(amt, 2)

def calculate_quotation_totals(quote_data, exchange_rates=None):
    """
    Computes complete quotation costing, supplier net, agent markup,
    selling price, and per-pax investment.
    """
    base_curr = (quote_data.get("currency") or "THB").upper()
    rates = exchange_rates or DEFAULT_EXCHANGE_RATES
    
    adults = max(0, int(quote_data.get("adults", 2) or 0))
    children = max(0, int(quote_data.get("children", 0) or 0))
    infants = max(0, int(quote_data.get("infants", 0) or 0))
    total_pax = max(1, adults + children)
    
    days, nights = calculate_days_and_nights(
        quote_data.get("travel_start_date"),
        quote_data.get("return_date")
    )
    
    # 1. Hotels
    total_hotel_cost = 0.0
    processed_hotels = []
    for h in quote_data.get("hotels", []):
        rooms = max(1, int(h.get("rooms", 1) or 1))
        h_nights = max(1, int(h.get("nights", nights) or nights or 1))
        rate = float(h.get("rate", 0.0) or 0.0)
        h_curr = (h.get("currency") or base_curr).upper()
        
        raw_cost = calculate_hotel_cost(rooms, h_nights, rate, h.get("extra_bed", 0), h.get("child_rate", 0))
        cost_in_base = convert_currency(raw_cost, h_curr, base_curr, rates)
        total_hotel_cost += cost_in_base
        
        item = dict(h)
        item["rooms"] = rooms
        item["nights"] = h_nights
        item["rate"] = rate
        item["cost"] = raw_cost
        item["cost_in_base"] = cost_in_base
        processed_hotels.append(item)
    
    # 2. Transfers
    total_transfer_cost = 0.0
    processed_transfers = []
    for t in quote_data.get("transfers", []):
        pax = max(1, int(t.get("pax", total_pax) or total_pax))
        cap = max(1, int(t.get("vehicle_capacity", 10) or 10))
        rate = float(t.get("rate", 0.0) or 0.0)
        stype = t.get("service_type", "Private")
        t_curr = (t.get("currency") or base_curr).upper()
        
        t_res = calculate_transfer_cost(pax, cap, rate, stype, t.get("vehicles_required"))
        cost_in_base = convert_currency(t_res["cost"], t_curr, base_curr, rates)
        total_transfer_cost += cost_in_base
        
        item = dict(t)
        item["vehicles_required"] = t_res["vehicles_required"]
        item["vehicle_capacity"] = t_res["vehicle_capacity"]
        item["cost"] = t_res["cost"]
        item["cost_in_base"] = cost_in_base
        processed_transfers.append(item)
    
    # 3. Sightseeing
    total_sightseeing_cost = 0.0
    total_sightseeing_tickets = 0.0
    total_sightseeing_transport = 0.0
    processed_sightseeing = []
    for s in quote_data.get("sightseeing", []):
        basis = s.get("pricing_basis") or s.get("rate_basis") or "Per Person – SIC"
        a_q = int(s.get("adult_qty") if s.get("adult_qty") is not None else adults)
        c_q = int(s.get("child_qty") if s.get("child_qty") is not None else children)
        i_q = int(s.get("infant_qty") if s.get("infant_qty") is not None else infants)
        a_r = float(s.get("adult_rate", 0.0) or 0.0)
        c_r = float(s.get("child_rate", 0.0) or 0.0)
        i_r = float(s.get("infant_rate", 0.0) or 0.0)
        v_r = float(s.get("vehicle_rate", 0.0) or 0.0)
        v_cap = int(s.get("vehicle_capacity", 10) or 10)
        s_curr = (s.get("currency") or base_curr).upper()
        manual_v = s.get("vehicle_quantity") if s.get("vehicle_quantity") is not None else s.get("vehicles_required")

        s_res = calculate_sightseeing_cost(
            basis, a_q, c_q, i_q, a_r, c_r, i_r, v_r, v_cap, manual_v,
            pricing_basis=s.get("pricing_basis"),
            vehicle_category=s.get("vehicle_category", ""),
            vehicle_name=s.get("vehicle_type", ""),
            custom_description=s.get("custom_service_description", "")
        )
        cost_in_base = convert_currency(s_res["cost"], s_curr, base_curr, rates)
        tickets_in_base = convert_currency(s_res.get("ticket_cost", 0.0), s_curr, base_curr, rates)
        transport_in_base = convert_currency(s_res.get("transport_cost", 0.0), s_curr, base_curr, rates)

        total_sightseeing_cost += cost_in_base
        total_sightseeing_tickets += tickets_in_base
        total_sightseeing_transport += transport_in_base

        item = dict(s)
        item["rate_basis"] = s_res["rate_basis"]
        item["pricing_basis"] = s_res["pricing_basis"]
        item["service_description"] = s_res["service_description"]
        item["vehicles_required"] = s_res["vehicles_required"]
        item["vehicle_quantity"] = s_res["vehicle_quantity"]
        item["duration_minutes"] = calculate_duration_minutes(s.get("start_time"), s.get("end_time"))
        item["ticket_cost"] = s_res.get("ticket_cost", 0.0)
        item["transport_cost"] = s_res.get("transport_cost", 0.0)
        item["cost"] = s_res["cost"]
        item["cost_in_base"] = cost_in_base
        processed_sightseeing.append(item)
    
    # 4. Extra Services / Guides
    total_extra_cost = 0.0
    processed_extras = []
    for ex in quote_data.get("extra_services", []):
        e_rate = float(ex.get("rate", 0.0) or 0.0)
        e_qty = max(1, int(ex.get("qty", 1) or 1))
        e_curr = (ex.get("currency") or base_curr).upper()
        e_cost = e_qty * e_rate
        e_cost_in_base = convert_currency(e_cost, e_curr, base_curr, rates)
        total_extra_cost += e_cost_in_base
        
        item = dict(ex)
        item["cost"] = e_cost
        item["cost_in_base"] = e_cost_in_base
        processed_extras.append(item)
    
    # Aggregates
    total_net = total_hotel_cost + total_transfer_cost + total_sightseeing_cost + total_extra_cost
    
    markup_type = (quote_data.get("markup_type") or "PERCENTAGE").upper()
    markup_val = float(quote_data.get("markup_value", 20.0) or 0.0)
    
    if markup_type == "FIXED":
        markup_amount = markup_val
    else:
        markup_amount = total_net * (markup_val / 100.0)
    
    raw_selling = total_net + markup_amount
    rounding_policy = quote_data.get("rounding_policy", "NEAREST_10")
    final_selling = apply_rounding(raw_selling, rounding_policy)
    
    cost_per_pax = total_net / total_pax if total_pax > 0 else total_net
    selling_per_pax = final_selling / total_pax if total_pax > 0 else final_selling
    
    return {
        "base_currency": base_curr,
        "total_days": days,
        "total_nights": nights,
        "total_hotel_cost": round(total_hotel_cost, 2),
        "total_transfer_cost": round(total_transfer_cost, 2),
        "total_sightseeing_tickets": round(total_sightseeing_tickets, 2),
        "total_sightseeing_transport": round(total_sightseeing_transport, 2),
        "total_sightseeing_cost": round(total_sightseeing_cost, 2),
        "total_extra_cost": round(total_extra_cost, 2),
        "total_net_cost": round(total_net, 2),
        "markup_type": markup_type,
        "markup_value": markup_val,
        "markup_amount": round(markup_amount, 2),
        "raw_selling_price": round(raw_selling, 2),
        "final_selling_price": round(final_selling, 2),
        "cost_per_pax": round(cost_per_pax, 2),
        "selling_per_pax": round(selling_per_pax, 2),
        "hotels": processed_hotels,
        "transfers": processed_transfers,
        "sightseeing": processed_sightseeing,
        "extra_services": processed_extras
    }

# =========================================================================
# INTELLIGENT AUTOMATIC QUANTITY & SERVICE ALLOCATION SYSTEM
# =========================================================================

def calculate_hotel_room_allocation(adults, children=0, infants=0, max_adults=2, max_children=1, max_total_occ=3):
    """
    Intelligent room allocation based on passenger occupancy rules:
    - Standard max adults per room = 2
    - Standard max children sharing = 1
    - Max total occupancy per room = 3
    - Infants stay free / sharing with parents
    
    Formula:
      Adult rooms needed = ceil(Adults / Max Adults)
      Total occupancy rooms needed = ceil((Adults + Children) / Max Total Occ)
      Rooms Required = max(Adult rooms, Total occupancy rooms)
    """
    a = max(1, int(adults or 1))
    c = max(0, int(children or 0))
    i = max(0, int(infants or 0))
    
    rooms_for_adults = math.ceil(a / max_adults)
    rooms_for_total = math.ceil((a + c) / max_total_occ)
    req_rooms = max(rooms_for_adults, rooms_for_total)
    
    plan = []
    rem_a = a
    rem_c = c
    for r_idx in range(req_rooms):
        assigned_a = min(rem_a, max_adults)
        unallocated_subsequent_rooms = req_rooms - (r_idx + 1)
        if rem_a - assigned_a < unallocated_subsequent_rooms:
            assigned_a = max(1, rem_a - unallocated_subsequent_rooms)
            
        rem_a -= assigned_a
        avail_space = max_total_occ - assigned_a
        assigned_c = min(rem_c, min(max_children, avail_space))
        rem_c -= assigned_c
        
        detail_str = f"Room {r_idx + 1}: {assigned_a} Adult{'s' if assigned_a > 1 else ''}"
        if assigned_c > 0:
            detail_str += f" + {assigned_c} Child{'ren' if assigned_c > 1 else ''}"
        plan.append(detail_str)
        
    return {
        "required_rooms": req_rooms,
        "adults": a,
        "children": c,
        "infants": i,
        "allocation_plan": plan,
        "summary": f"{req_rooms} Room{'s' if req_rooms > 1 else ''} ({', '.join(plan)})"
    }

def is_date_within_validity(target_date, valid_from_str, valid_to_str):
    """Checks if target_date falls within valid_from and valid_to dates (supports DD-MM-YYYY, YYYY-MM-DD)."""
    if not target_date or not valid_from_str or not valid_to_str:
        return True
    try:
        t_d = target_date if isinstance(target_date, (date, datetime)) else datetime.strptime(str(target_date).split()[0], "%Y-%m-%d").date()
        
        def parse_d(s):
            s = str(s).strip()
            for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
                try:
                    return datetime.strptime(s, fmt).date()
                except Exception:
                    pass
            return None
            
        vf = parse_d(valid_from_str)
        vt = parse_d(valid_to_str)
        if vf and t_d < vf:
            return False
        if vt and t_d > vt:
            return False
        return True
    except Exception:
        return True

def fetch_applicable_hotel_rate(hotels_catalog, hotel_name, room_type=None, travel_date=None, meal_plan=None, destination=None):
    """
    Intelligently matches hotel rate from hotel_rate_master based on:
    - hotel_name
    - room_type (Standard, Deluxe, Executive, etc.)
    - travel_date validity window
    - meal_plan
    - destination
    Returns matched catalog dict, or None if no rate available.
    """
    if not hotels_catalog or not hotel_name:
        return None
        
    candidates = []
    clean_hname = hotel_name.strip().lower()
    
    for h in hotels_catalog:
        db_hname = h.get("hotel_name", "").strip().lower()
        if db_hname == clean_hname or db_hname in clean_hname or clean_hname in db_hname:
            candidates.append(h)
            
    if not candidates:
        return None
        
    # 1. Filter by room_type if specified
    if room_type:
        rt_matches = [c for c in candidates if c.get("room_type", "").strip().lower() == room_type.strip().lower()]
        if rt_matches:
            candidates = rt_matches
            
    # 2. Filter by destination if specified
    if destination:
        dest_matches = [c for c in candidates if any(d.strip().lower() in c.get("destination", "").lower() for d in destination.split("&"))]
        if dest_matches:
            candidates = dest_matches
            
    # 3. Filter by date validity if travel_date specified
    if travel_date:
        valid_matches = [c for c in candidates if is_date_within_validity(travel_date, c.get("valid_from"), c.get("valid_to"))]
        if valid_matches:
            candidates = valid_matches
            
    # 4. Filter by meal plan if specified
    if meal_plan:
        meal_matches = [c for c in candidates if c.get("meal_plan", "").strip().lower() == meal_plan.strip().lower()]
        if meal_matches:
            candidates = meal_matches
            
    return candidates[0] if candidates else None

# =========================================================================
# VEHICLE MASTER CAPACITY & ALLOCATION ENGINE (Module 3)
# =========================================================================

DEFAULT_VEHICLE_RATE_ESTIMATES = {
    "SEDAN": 1500.0,
    "SUV": 1800.0,
    "MPV": 2200.0,
    "VAN": 2500.0,
    "COMMUTER": 2800.0,
    "MINIBUS": 5000.0,
    "MINI BUS": 5000.0,
    "COACH": 8000.0,
    "LUXURY COACH": 10000.0
}


def get_vehicles_from_master(vehicles_catalog=None, destination=None):
    """
    Fetches active vehicles from Vehicle Master (never hardcoding seating capacities).
    Optionally filters by destination while always preserving global vehicles.
    """
    if vehicles_catalog is None:
        try:
            import database as _db
            vehicles_catalog = _db.get_master_data("vehicle_master")
        except Exception:
            vehicles_catalog = []

    active = [v for v in (vehicles_catalog or []) if str(v.get("status", "Active")).strip().lower() != "inactive"]
    if destination and active:
        try:
            import database as _db
            dest_filtered = _db.filter_master_by_destination(active, destination, include_global=True, is_transfer=False)
            if dest_filtered:
                active = dest_filtered
        except Exception:
            pass

    normalized = []
    for v in active:
        seat_cap = max(1, int(v.get("seating_capacity") or 4))
        max_cap = max(1, int(v.get("max_passenger_capacity") or seat_cap))
        rec_cap = int(v.get("recommended_passenger_capacity") or 0)
        if rec_cap <= 0:
            rec_cap = max(1, seat_cap - 2) if seat_cap >= 9 else (max(1, seat_cap - 1) if seat_cap >= 5 else seat_cap)
        lug_cap = int(v.get("luggage_capacity") or max(1, rec_cap))
        cat = str(v.get("vehicle_category") or "Van").strip()
        est_rate = float(v.get("avg_rate") or DEFAULT_VEHICLE_RATE_ESTIMATES.get(cat.upper(), 2500.0))
        normalized.append({
            "vehicle_id": v.get("vehicle_id", ""),
            "vehicle_name": v.get("vehicle_name", cat),
            "vehicle_category": cat,
            "seating_capacity": seat_cap,
            "recommended_passenger_capacity": rec_cap,
            "max_passenger_capacity": max_cap,
            "luggage_capacity": lug_cap,
            "destination": v.get("destination", ""),
            "country": v.get("country", "Thailand"),
            "supplier": v.get("supplier", ""),
            "status": v.get("status", "Active"),
            "remarks": v.get("remarks", ""),
            "is_global": v.get("is_global", 0),
            "est_rate": est_rate
        })
    return normalized


def check_vehicle_capacity(total_pax, vehicle_qty, recommended_cap, max_cap, luggage_count=0, luggage_cap=None):
    """
    Validates passenger count (and optional luggage) against vehicle recommended and maximum capacities.
    Returns status ('ok', 'warning', 'exceeded'), suggested vehicle counts, and clear message.
    """
    pax = max(1, int(total_pax or 1))
    qty = max(1, int(vehicle_qty or 1))
    rec_c = max(1, int(recommended_cap or 1))
    max_c = max(rec_c, int(max_cap or rec_c))
    lug = max(0, int(luggage_count or 0))
    lug_c = int(luggage_cap) if luggage_cap else None

    min_veh_max = math.ceil(pax / max_c)
    rec_veh = math.ceil(pax / rec_c)
    if lug > 0 and lug_c and lug_c > 0:
        rec_veh = max(rec_veh, math.ceil(lug / lug_c))

    if pax > qty * max_c:
        return {
            "status": "exceeded",
            "recommended_vehicles": rec_veh,
            "min_vehicles": min_veh_max,
            "message": f"{pax} passengers exceed maximum capacity ({qty} × {max_c} = {qty * max_c}). Suggest {rec_veh} vehicle(s) (minimum {min_veh_max})."
        }
    if pax > qty * rec_c:
        return {
            "status": "warning",
            "recommended_vehicles": rec_veh,
            "min_vehicles": min_veh_max,
            "message": f"{pax} passengers exceed recommended comfort/luggage capacity ({qty} × {rec_c} = {qty * rec_c}; max {qty * max_c}). Suggest {rec_veh} vehicle(s) or a larger category."
        }
    if lug > 0 and lug_c and lug > qty * lug_c:
        return {
            "status": "warning",
            "recommended_vehicles": rec_veh,
            "min_vehicles": min_veh_max,
            "message": f"{lug} luggage bags exceed vehicle luggage capacity ({qty} × {lug_c} = {qty * lug_c}). Suggest {rec_veh} vehicle(s)."
        }
    return {
        "status": "ok",
        "recommended_vehicles": rec_veh,
        "min_vehicles": min_veh_max,
        "message": f"Capacity OK ({pax} pax within {qty} × {rec_c} recommended / {qty * max_c} max)."
    }


def calculate_vehicle_allocation(total_pax, mode="lowest_cost", preferred_category=None,
                                 vehicles_catalog=None, destination=None, luggage_count=None,
                                 preferred_vehicle_name=None, use_recommended=True):
    """
    Calculates required vehicles dynamically from Vehicle Master (never hardcoded capacities).
    Uses recommended_passenger_capacity (considering luggage) for comfortable allocation,
    and tracks max_passenger_capacity for hard capacity checks.
    """
    pax = max(1, int(total_pax or 1))
    lug = int(luggage_count) if luggage_count is not None else pax
    fleet = get_vehicles_from_master(vehicles_catalog=vehicles_catalog, destination=destination)

    # Fallback only if Vehicle Master table is completely empty
    if not fleet:
        fleet = [{
            "vehicle_id": "",
            "vehicle_name": "Toyota Commuter",
            "vehicle_category": "Van",
            "seating_capacity": 10,
            "recommended_passenger_capacity": 8,
            "max_passenger_capacity": 10,
            "luggage_capacity": 8,
            "est_rate": 2500.0
        }]

    def _build_alloc(v, alloc_mode):
        eff_cap = v["recommended_passenger_capacity"] if use_recommended else v["max_passenger_capacity"]
        eff_cap = max(1, int(eff_cap or 1))
        cnt = math.ceil(pax / eff_cap)
        if luggage_count is not None and v.get("luggage_capacity", 0) > 0:
            cnt = max(cnt, math.ceil(lug / v["luggage_capacity"]))
        cap_chk = check_vehicle_capacity(
            pax, cnt, v["recommended_passenger_capacity"], v["max_passenger_capacity"],
            luggage_count=lug if luggage_count is not None else 0,
            luggage_cap=v.get("luggage_capacity")
        )
        return {
            "vehicle_id": v.get("vehicle_id", ""),
            "category": v["vehicle_category"],
            "vehicle_name": v["vehicle_name"],
            "capacity": eff_cap,
            "seating_capacity": v["seating_capacity"],
            "recommended_capacity": v["recommended_passenger_capacity"],
            "max_capacity": v["max_passenger_capacity"],
            "luggage_capacity": v["luggage_capacity"],
            "required_vehicles": cnt,
            "est_rate": v["est_rate"],
            "total_est_cost": cnt * v["est_rate"],
            "capacity_check": cap_chk,
            "mode": alloc_mode
        }

    # Explicit vehicle name match
    if preferred_vehicle_name:
        clean_vname = preferred_vehicle_name.strip().lower()
        matched_v = next((v for v in fleet if v["vehicle_name"].strip().lower() == clean_vname), None)
        if not matched_v:
            matched_v = next((v for v in fleet if clean_vname in v["vehicle_name"].strip().lower()), None)
        if matched_v:
            return _build_alloc(matched_v, "manual")

    # Preferred category match
    if mode == "preferred" and preferred_category:
        clean_pref = preferred_category.strip().lower()
        cat_matches = [
            v for v in fleet
            if clean_pref == v["vehicle_category"].lower()
            or clean_pref in v["vehicle_category"].lower()
            or v["vehicle_category"].lower() in clean_pref
            or (clean_pref == "commuter" and "commuter" in v["vehicle_name"].lower())
        ]
        if cat_matches:
            # Prefer vehicle that fits pax in fewest vehicles
            allocs = [_build_alloc(v, "preferred") for v in cat_matches]
            allocs.sort(key=lambda x: (x["required_vehicles"], x["total_est_cost"], -x["recommended_capacity"]))
            return allocs[0]

    # Automatic best-fit / lowest-cost strategy from Vehicle Master
    candidates = [_build_alloc(v, "lowest_cost") for v in fleet]
    # Prefer single vehicle that comfortably fits pax at lowest estimated cost, then fewest vehicles
    candidates.sort(key=lambda x: (x["total_est_cost"], x["required_vehicles"], x["recommended_capacity"]))
    return candidates[0]


# =========================================================================
# DESTINATION SEQUENCE & STAY ALLOCATION (Module 6)
# =========================================================================

def normalize_destinations_sequence(destinations_list, start_date=None, return_date=None, fallback_destination=None):
    """
    Returns an ordered list of destination stay dicts strictly honoring destination_sequence
    (never alphabetical, never hardcoded Bangkok-first).
    """
    s_date = parse_date_safe(start_date, date.today() + timedelta(days=1))
    e_date = parse_date_safe(return_date)

    raw_list = []
    if destinations_list and isinstance(destinations_list, list):
        # Preserve explicit destination_sequence order if present, else preserve list order
        has_seq = any(d.get("destination_sequence") is not None for d in destinations_list if isinstance(d, dict))
        indexed = list(enumerate(destinations_list))
        if has_seq:
            indexed.sort(key=lambda pair: (int(pair[1].get("destination_sequence") or (pair[0] + 1)), pair[0]))
        raw_list = [dict(pair[1]) for pair in indexed if isinstance(pair[1], dict)]
    elif fallback_destination:
        parts = [p.strip() for p in str(fallback_destination).split("&") if p.strip()]
        if not parts:
            parts = ["Thailand"]
        total_n = max(1, (e_date - s_date).days) if e_date and s_date else len(parts) * 2
        base_n = max(1, total_n // len(parts))
        rem = max(0, total_n - base_n * len(parts))
        for i, p in enumerate(parts):
            raw_list.append({
                "destination_sequence": i + 1,
                "destination": p,
                "nights": base_n + (1 if i < rem else 0)
            })

    cur_in = s_date
    ordered = []
    for idx, item in enumerate(raw_list):
        d_name = str(item.get("destination") or item.get("destination_name") or "").strip() or "Thailand"
        nts = max(1, int(item.get("nights") or 1))
        c_in = parse_date_safe(item.get("check_in") or item.get("check_in_date"), cur_in)
        c_out = parse_date_safe(item.get("check_out") or item.get("check_out_date"), c_in + timedelta(days=nts))
        # Keep sequential chaining consistent
        if idx == 0 and start_date:
            c_in = s_date
            c_out = c_in + timedelta(days=nts)
        else:
            c_in = cur_in
            c_out = c_in + timedelta(days=nts)
        cur_in = c_out
        ordered.append({
            "destination_sequence": idx + 1,
            "destination_id": item.get("destination_id", ""),
            "destination": d_name,
            "nights": nts,
            "check_in": c_in,
            "check_out": c_out
        })
    return ordered


def build_destination_stay_details(destinations_list, hotels=None, start_date=None, return_date=None, fallback_destination=None):
    """
    Constructs complete destination-wise stay details in exact destination_sequence order,
    displaying ALL destinations (never omitting cities or showing only the first/last hotel).
    """
    ordered_dests = normalize_destinations_sequence(
        destinations_list, start_date=start_date, return_date=return_date, fallback_destination=fallback_destination
    )
    hotels = hotels or []
    used_hotel_indices = set()
    stay_details = []

    for idx, d in enumerate(ordered_dests):
        d_name = d["destination"]
        d_lower = d_name.lower()
        d_cin = d["check_in"]
        d_cout = d["check_out"]
        d_nts = d["nights"]

        matched_h = None
        matched_i = None

        # Priority 1: Match by destination AND overlapping dates
        for hi, h in enumerate(hotels):
            if hi in used_hotel_indices:
                continue
            h_dest = str(h.get("destination", "") or "").lower()
            h_cin = parse_date_safe(h.get("check_in"))
            h_cout = parse_date_safe(h.get("check_out"))
            dest_ok = (d_lower in h_dest or h_dest in d_lower) if h_dest else False
            date_ok = (h_cin == d_cin) if h_cin else False
            if dest_ok and date_ok:
                matched_h, matched_i = h, hi
                break

        # Priority 2: Match by destination name
        if matched_h is None:
            for hi, h in enumerate(hotels):
                if hi in used_hotel_indices:
                    continue
                h_dest = str(h.get("destination", "") or "").lower()
                if h_dest and (d_lower in h_dest or h_dest in d_lower):
                    matched_h, matched_i = h, hi
                    break

        # Priority 3: Match by check-in date overlap
        if matched_h is None:
            for hi, h in enumerate(hotels):
                if hi in used_hotel_indices:
                    continue
                h_cin = parse_date_safe(h.get("check_in"))
                h_cout = parse_date_safe(h.get("check_out"))
                if h_cin and h_cout and h_cin <= d_cin < h_cout:
                    matched_h, matched_i = h, hi
                    break

        # Priority 4: Positional match when hotel count matches destination count
        if matched_h is None and idx < len(hotels) and idx not in used_hotel_indices:
            matched_h, matched_i = hotels[idx], idx

        if matched_i is not None:
            used_hotel_indices.add(matched_i)

        stay_details.append({
            "destination_sequence": d["destination_sequence"],
            "destination": d_name,
            "nights": int(matched_h.get("nights") or d_nts) if matched_h and len(ordered_dests) == 1 else d_nts,
            "check_in": parse_date_safe(matched_h.get("check_in"), d_cin) if matched_h else d_cin,
            "check_out": parse_date_safe(matched_h.get("check_out"), d_cout) if matched_h else d_cout,
            "hotel_name": matched_h.get("hotel_name", "Hotel TBA") if matched_h else "Hotel Not Selected",
            "room_category": (matched_h.get("room_type") or matched_h.get("room_category") or "Standard") if matched_h else "Standard",
            "rooms": int(matched_h.get("rooms", 1)) if matched_h else 1,
            "meal_plan": matched_h.get("meal_plan", "Breakfast") if matched_h else "Breakfast",
            "rate": float(matched_h.get("rate", 0.0)) if matched_h else 0.0
        })

    # Include any extra hotels that weren't matched to a destination entry
    for hi, h in enumerate(hotels):
        if hi not in used_hotel_indices:
            stay_details.append({
                "destination_sequence": len(stay_details) + 1,
                "destination": h.get("destination") or (ordered_dests[-1]["destination"] if ordered_dests else "Thailand"),
                "nights": int(h.get("nights", 1) or 1),
                "check_in": parse_date_safe(h.get("check_in"), parse_date_safe(start_date)),
                "check_out": parse_date_safe(h.get("check_out"), parse_date_safe(return_date)),
                "hotel_name": h.get("hotel_name", "Hotel"),
                "room_category": h.get("room_type") or h.get("room_category") or "Standard",
                "rooms": int(h.get("rooms", 1) or 1),
                "meal_plan": h.get("meal_plan", "Breakfast"),
                "rate": float(h.get("rate", 0.0) or 0.0)
            })

    return stay_details


# =========================================================================
# SCHEDULE CONFLICT DETECTION (Module 1 - Reqs 1 & 2)
# =========================================================================

def detect_schedule_conflicts(sightseeing_list, transfers_list=None, start_date=None, return_date=None, destinations_list=None):
    """
    Checks all sightseeing activities for:
      1. Activity date outside travel start_date..return_date.
      2. Invalid time range (end_time <= start_time).
      3. Overlapping sightseeing start/end time windows on the same date.
      4. Conflicts between sightseeing activities and inter-city transfers on the same date.
      5. Activity destination mismatch against the active destination stay on that date.
    Returns list of conflict dicts: {type, severity, date, indices, message}
    """
    conflicts = []
    s_bound = parse_date_safe(start_date)
    e_bound = parse_date_safe(return_date)
    sgt_list = sightseeing_list or []
    trf_list = transfers_list or []
    ordered_dests = normalize_destinations_sequence(destinations_list, start_date, return_date) if destinations_list else []

    parsed_items = []
    for idx, s in enumerate(sgt_list):
        act_d = parse_date_safe(s.get("activity_date") or s.get("date"))
        act_name = s.get("attraction_name") or f"Activity #{idx+1}"
        st_min = parse_time_to_minutes(s.get("start_time"))
        en_min = parse_time_to_minutes(s.get("end_time"))

        # 1. Travel period validation
        if act_d and s_bound and e_bound:
            if act_d < s_bound or act_d > e_bound:
                conflicts.append({
                    "type": "out_of_range",
                    "severity": "warning",
                    "date": act_d.strftime("%Y-%m-%d"),
                    "indices": [idx],
                    "message": f"'{act_name}' date ({act_d.strftime('%d %b %Y')}) falls outside the travel period ({s_bound.strftime('%d %b')} – {e_bound.strftime('%d %b %Y')})."
                })

        # 2. Invalid time range
        if st_min is not None and en_min is not None and en_min <= st_min:
            conflicts.append({
                "type": "invalid_time",
                "severity": "error",
                "date": act_d.strftime("%Y-%m-%d") if act_d else "",
                "indices": [idx],
                "message": f"'{act_name}' end time ({s.get('end_time')}) must be after start time ({s.get('start_time')})."
            })

        # 5. Destination vs active city check (advisory)
        if act_d and ordered_dests and s.get("destination"):
            active_cities = [
                d["destination"] for d in ordered_dests
                if d["check_in"] <= act_d <= d["check_out"]
            ]
            s_dest_l = str(s.get("destination", "")).strip().lower()
            if active_cities and not any(s_dest_l in c.lower() or c.lower() in s_dest_l for c in active_cities):
                conflicts.append({
                    "type": "city_mismatch",
                    "severity": "warning",
                    "date": act_d.strftime("%Y-%m-%d"),
                    "indices": [idx],
                    "message": f"'{act_name}' is assigned to {s.get('destination')}, but on {act_d.strftime('%d %b %Y')} the itinerary stay is in {', '.join(active_cities)}."
                })

        parsed_items.append((idx, act_d, st_min, en_min, act_name, s))

    # 3. Pairwise sightseeing overlap on same date
    for i in range(len(parsed_items)):
        idx_a, d_a, st_a, en_a, name_a, s_a = parsed_items[i]
        if not d_a or st_a is None or en_a is None or en_a <= st_a:
            continue
        for j in range(i + 1, len(parsed_items)):
            idx_b, d_b, st_b, en_b, name_b, s_b = parsed_items[j]
            if d_a != d_b or st_b is None or en_b is None or en_b <= st_b:
                continue
            if st_a < en_b and st_b < en_a:
                conflicts.append({
                    "type": "sightseeing_overlap",
                    "severity": "warning",
                    "date": d_a.strftime("%Y-%m-%d"),
                    "indices": [idx_a, idx_b],
                    "message": (
                        f"Schedule Overlap on {d_a.strftime('%d %b %Y')}: "
                        f"'{name_a}' ({s_a.get('start_time')}–{s_a.get('end_time')}) overlaps with "
                        f"'{name_b}' ({s_b.get('start_time')}–{s_b.get('end_time')})."
                    )
                })

    # 4. Conflicts with inter-city transfers on the same date
    for tidx, t in enumerate(trf_list):
        t_d = parse_date_safe(t.get("date"))
        route = str(t.get("route") or "")
        if not t_d or not route:
            continue
        # Identify inter-city or airport transfers
        r_low = route.lower()
        is_intercity = (" to " in r_low) and ("local" not in r_low)
        if not is_intercity:
            continue
        t_start = parse_time_to_minutes(t.get("pickup_time"))
        if t_start is None:
            # Default operational window: inter-city transfers typically run 10:00–13:00
            t_start = 10 * 60
        t_end = parse_time_to_minutes(t.get("end_time"))
        if t_end is None or t_end <= t_start:
            t_end = t_start + 180  # 3-hour transfer buffer

        for idx_a, d_a, st_a, en_a, name_a, s_a in parsed_items:
            if d_a != t_d or st_a is None or en_a is None:
                continue
            if st_a < t_end and t_start < en_a:
                t_start_str = f"{t_start // 60:02d}:{t_start % 60:02d}"
                t_end_str = f"{t_end // 60:02d}:{t_end % 60:02d}"
                conflicts.append({
                    "type": "transfer_conflict",
                    "severity": "warning",
                    "date": t_d.strftime("%Y-%m-%d"),
                    "indices": [idx_a],
                    "message": (
                        f"Transfer Conflict on {t_d.strftime('%d %b %Y')}: "
                        f"'{name_a}' ({s_a.get('start_time')}–{s_a.get('end_time')}) may conflict with "
                        f"transfer '{route}' ({t_start_str}–{t_end_str})."
                    )
                })

    return conflicts


# =========================================================================
# DAY-WISE ITINERARY GENERATOR (Module 6 - Sequence & Stay Accurate)
# =========================================================================

def generate_day_wise_itinerary(destination, start_date, return_date, hotels=None, transfers=None,
                                sightseeing=None, destinations_list=None):
    """
    Dynamically generates the complete day-wise itinerary (Day 1 through Day N)
    strictly following destination_sequence and actual entered services:
      - Uses destination_sequence as controlling order (never alphabetical, never Bangkok-first)
      - Departure date checkout (no overnight stay on departure day)
      - Accurate destination-wise stay details for all cities
      - Sightseeing with manual dates, start/end times, and dynamic service/vehicle descriptions
    """
    days, nights = calculate_days_and_nights(start_date, return_date)
    s_date = parse_date_safe(start_date, date.today() + timedelta(days=1))
    e_date = parse_date_safe(return_date, s_date + timedelta(days=max(1, nights)))

    hotels = hotels or []
    transfers = transfers or []
    sightseeing = sightseeing or []
    stay_details = build_destination_stay_details(
        destinations_list, hotels=hotels, start_date=s_date, return_date=e_date, fallback_destination=destination
    )

    itinerary_days = []

    for day_idx in range(days):
        day_num = day_idx + 1
        cur_date = s_date + timedelta(days=day_idx)
        cur_date_str = cur_date.strftime("%Y-%m-%d")
        display_date = cur_date.strftime("%d %B %Y (%A)")

        # Resolve active stay from ordered destination stay_details first
        active_stay = None
        prev_stay = None
        if day_num <= nights:
            for st_idx, st_item in enumerate(stay_details):
                cin_d = parse_date_safe(st_item.get("check_in"))
                cout_d = parse_date_safe(st_item.get("check_out"))
                if cin_d and cout_d and cin_d <= cur_date < cout_d:
                    active_stay = st_item
                    if st_idx > 0:
                        prev_stay = stay_details[st_idx - 1]
                    break
            if not active_stay and stay_details:
                active_stay = stay_details[-1]
        else:
            # Departure day belongs to the last destination's checkout
            active_stay = stay_details[-1] if stay_details else None

        cur_city = active_stay["destination"] if active_stay else (destination.split("&")[0].strip() if destination else "Thailand")
        h_name = active_stay["hotel_name"] if active_stay else f"{cur_city} Hotel"
        meal_p = active_stay.get("meal_plan", "Breakfast") if active_stay else "Breakfast"

        # Transfers on this date
        day_transfers = []
        for t in transfers:
            t_date_obj = parse_date_safe(t.get("date"))
            if t_date_obj == cur_date:
                day_transfers.append(t)

        # Sightseeing on this date (sorted by start_time)
        day_tours = []
        for s in sightseeing:
            s_date_obj = parse_date_safe(s.get("activity_date") or s.get("date"))
            if s_date_obj == cur_date:
                day_tours.append(s)
        day_tours.sort(key=lambda x: parse_time_to_minutes(x.get("start_time")) or 0)

        activities = []
        meals = []
        overnight = ""

        def _format_transfer_label(trf):
            route = trf.get("route", f"Transfer in {cur_city}")
            v_type = trf.get("vehicle_type") or trf.get("vehicle_category") or ""
            v_qty = int(trf.get("vehicles_required") or 1)
            s_type = trf.get("service_type", "Private")
            if str(s_type).strip().upper() == "SIC":
                return f"{route} (Seat-in-Coach Transfer)"
            veh_part = f" – {v_qty} × {v_type}" if v_type and v_qty > 1 else (f" – {v_type}" if v_type else "")
            return f"{route}{veh_part}"

        def _format_tour_label(tour):
            t_name = tour.get("attraction_name", "Tour")
            st_t = str(tour.get("start_time") or "").strip()
            en_t = str(tour.get("end_time") or "").strip()
            time_part = f" ({st_t}–{en_t})" if st_t and en_t else (f" ({st_t})" if st_t else "")
            svc_desc = tour.get("service_description") or generate_service_description(
                tour.get("pricing_basis") or tour.get("rate_basis"),
                vehicle_category=tour.get("vehicle_category", ""),
                vehicle_name=tour.get("vehicle_type", "")
            )
            mode = normalize_pricing_basis(tour.get("pricing_basis") or tour.get("rate_basis"),
                                           vehicle_rate=tour.get("vehicle_rate", 0),
                                           adult_rate=tour.get("adult_rate", 0))
            v_qty = int(tour.get("vehicle_quantity") or tour.get("vehicles_required") or 0)
            veh_suffix = ""
            if mode in ("Combined Pricing", "Private Vehicle", "Vehicle Only") and v_qty > 1:
                veh_suffix = f" ({v_qty} vehicles)"
            return f"{t_name}{time_part} – {svc_desc}{veh_suffix}"

        if day_num == 1:
            trf_label = _format_transfer_label(day_transfers[0]) if day_transfers else f"Airport to {cur_city} Hotel"
            title = f"Day 1: Arrival & Transfer to {cur_city}"
            desc_parts = [
                f"Arrival and meet & greet with TriptoAsia representative.",
                f"Transfer: {trf_label}.",
                f"Check-in at {h_name} ({cur_city})."
            ]
            activities = ["Airport Meet & Greet", f"Transfer: {trf_label}", f"Hotel Check-in: {h_name} ({cur_city})"]
            if day_tours:
                tour_lines = [_format_tour_label(t) for t in day_tours]
                desc_parts.append("Scheduled sightseeing: " + "; ".join(tour_lines) + ".")
                activities.extend(tour_lines)
            else:
                desc_parts.append("Evening at leisure.")
                activities.append("Evening at Leisure")
            desc = " ".join(desc_parts)
            meals = ["Independent / Leisure"]
            if day_num <= nights:
                overnight = f"Overnight stay at {h_name} ({cur_city})."

        elif day_num == days:
            trf_label = _format_transfer_label(day_transfers[0]) if day_transfers else f"{cur_city} Hotel to Airport"
            title = f"Day {day_num}: Checkout from {cur_city} & Airport Departure"
            desc_parts = [f"Breakfast at {h_name} ({cur_city}). Complete check-out formalities."]
            activities = [f"Breakfast at {h_name}", "Hotel Check-out Formalities"]
            if day_tours:
                tour_lines = [_format_tour_label(t) for t in day_tours]
                desc_parts.append("Activities: " + "; ".join(tour_lines) + ".")
                activities.extend(tour_lines)
            desc_parts.append(f"Departure transfer: {trf_label}. Board onward flight.")
            activities.extend([f"Transfer: {trf_label}", "Departure Flight Check-in"])
            desc = " ".join(desc_parts)
            meals = ["Breakfast"]
            overnight = "Departure Flight (No overnight stay)"

        else:
            meals.append(meal_p)
            is_city_change_day = prev_stay is not None and parse_date_safe(active_stay.get("check_in")) == cur_date
            if is_city_change_day or day_transfers:
                trf_label = _format_transfer_label(day_transfers[0]) if day_transfers else f"{prev_stay['destination'] if prev_stay else ''} to {cur_city} Transfer"
                if day_tours:
                    tour_names = [t.get("attraction_name", "Tour") for t in day_tours]
                    tour_lines = [_format_tour_label(t) for t in day_tours]
                    title = f"Day {day_num}: Transfer to {cur_city} & {', '.join(tour_names)}"
                    desc = (
                        f"Breakfast at hotel. Check-out and proceed via {trf_label}. "
                        f"Check-in at {h_name} ({cur_city}). "
                        f"Proceed for {'; '.join(tour_lines)}."
                    )
                    activities = ["Breakfast at Hotel", f"Transfer: {trf_label}", f"Hotel Check-in: {h_name} ({cur_city})"] + tour_lines
                else:
                    title = f"Day {day_num}: Inter-City Transfer to {cur_city}"
                    desc = f"Breakfast at hotel. Check-out and transfer via {trf_label}. Arrive in {cur_city} and check-in to {h_name}. Evening at leisure."
                    activities = ["Breakfast at Hotel", f"Transfer: {trf_label}", f"Hotel Check-in: {h_name} ({cur_city})", "Evening at Leisure"]
            elif day_tours:
                tour_titles = [t.get("attraction_name", "Tour") for t in day_tours]
                tour_lines = [_format_tour_label(t) for t in day_tours]
                title = f"Day {day_num} ({cur_city}): {' & '.join(tour_titles)}"
                desc = f"Breakfast at hotel in {cur_city}. Scheduled sightseeing: {'; '.join(tour_lines)}. Return to {h_name} in the evening."
                activities = ["Breakfast at Hotel"] + tour_lines + [f"Return to {h_name}"]
            else:
                title = f"Day {day_num}: Leisure & Exploration in {cur_city}"
                desc = f"Breakfast at {h_name}. Day free at leisure in {cur_city} for shopping, relaxation, or optional activities."
                activities = ["Breakfast at Hotel", f"Free Day for Leisure in {cur_city}", "Evening at Leisure"]

            if day_num <= nights:
                overnight = f"Overnight stay at {h_name} ({cur_city})."

        itinerary_days.append({
            "day_number": day_num,
            "date": cur_date_str,
            "display_date": display_date,
            "destination": cur_city,
            "title": title,
            "description": desc,
            "activities": activities,
            "meals": ", ".join(meals),
            "overnight": overnight,
            "is_custom": False
        })

    return itinerary_days


def suggest_itinerary_services(destination, start_date, return_date, adults, children=0, infants=0,
                               hotels_catalog=None, transfers_catalog=None, sightseeing_catalog=None,
                               destinations_list=None, vehicles_catalog=None):
    """
    Generates a complete, destination-sequence-accurate auto-allocated itinerary
    using Vehicle Master capacities and destination-matched catalogs.
    """
    days, nights = calculate_days_and_nights(start_date, return_date)
    s_date = parse_date_safe(start_date, date.today() + timedelta(days=1))
    e_date = parse_date_safe(return_date, s_date + timedelta(days=max(1, nights)))

    total_pax = max(1, int(adults or 0) + int(children or 0) + int(infants or 0))
    room_alloc = calculate_hotel_room_allocation(adults, children, infants)
    ordered_dests = normalize_destinations_sequence(
        destinations_list, start_date=s_date, return_date=e_date, fallback_destination=destination
    )
    first_city = ordered_dests[0]["destination"] if ordered_dests else (destination or "Thailand")
    veh_alloc = calculate_vehicle_allocation(
        total_pax, mode="lowest_cost", vehicles_catalog=vehicles_catalog, destination=first_city
    )

    hotels_cat = hotels_catalog or []
    transfers_cat = transfers_catalog or []
    sightseeing_cat = sightseeing_catalog or []

    auto_hotels = []
    auto_transfers = []
    auto_sightseeing = []

    # 1. Hotels strictly following destination_sequence
    for d in ordered_dests:
        city_name = d["destination"]
        city_cin = d["check_in"]
        city_cout = d["check_out"]
        city_nts = d["nights"]

        matched_h = next((h for h in hotels_cat if city_name.lower() in str(h.get("destination", "")).lower()), None)
        if not matched_h:
            matched_h = {
                "hotel_name": f"{city_name} Central Hotel",
                "destination": city_name,
                "room_type": "Deluxe",
                "room_rate": 2500.0,
                "currency": "THB",
                "meal_plan": "Breakfast"
            }
        auto_hotels.append({
            "hotel_name": matched_h["hotel_name"],
            "destination": city_name,
            "check_in": city_cin,
            "check_out": city_cout,
            "rooms": room_alloc["required_rooms"],
            "nights": city_nts,
            "rate": float(matched_h.get("room_rate", 2400.0)),
            "currency": matched_h.get("currency", "THB"),
            "room_type": matched_h.get("room_type", "Deluxe"),
            "meal_plan": matched_h.get("meal_plan", "Breakfast"),
            "is_auto": True
        })

    # 2. Ground Transfers strictly following destination_sequence
    def _lookup_trf_rate(pickup_kw, drop_kw, default_rate=2500.0):
        m = next((
            t for t in transfers_cat
            if pickup_kw.lower() in str(t.get("pickup_location", "")).lower()
            and drop_kw.lower() in str(t.get("drop_location", "")).lower()
        ), None)
        if not m:
            # Also try reverse route rate if exact direction not in master
            m = next((
                t for t in transfers_cat
                if drop_kw.lower() in str(t.get("pickup_location", "")).lower()
                and pickup_kw.lower() in str(t.get("drop_location", "")).lower()
            ), None)
        return float(m.get("rate_per_vehicle", default_rate)) if m else default_rate

    # Arrival transfer -> first_city
    arr_rate = _lookup_trf_rate("airport", first_city, 3000.0 if first_city.lower() != "bangkok" else 1500.0)
    auto_transfers.append({
        "date": s_date,
        "destination": first_city,
        "route": f"BKK Airport to {first_city} Hotel",
        "service_type": "Private",
        "vehicle_id": veh_alloc.get("vehicle_id", ""),
        "vehicle_category": veh_alloc["category"],
        "vehicle_type": veh_alloc["vehicle_name"],
        "vehicle_capacity": veh_alloc["recommended_capacity"],
        "vehicle_max_capacity": veh_alloc["max_capacity"],
        "pax": total_pax,
        "vehicles_required": veh_alloc["required_vehicles"],
        "rate": arr_rate,
        "currency": "THB",
        "pickup_time": "14:00",
        "is_auto": True
    })

    # Inter-city transfers between consecutive cities in destination_sequence
    for idx in range(len(ordered_dests) - 1):
        c_from = ordered_dests[idx]["destination"]
        c_to = ordered_dests[idx + 1]["destination"]
        trf_date = ordered_dests[idx]["check_out"]
        inter_rate = _lookup_trf_rate(c_from, c_to, 2500.0)
        auto_transfers.append({
            "date": trf_date,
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
            "rate": inter_rate,
            "currency": "THB",
            "pickup_time": "11:00",
            "is_auto": True
        })

    # Departure transfer from last_city -> Airport
    last_city = ordered_dests[-1]["destination"] if ordered_dests else first_city
    dep_rate = _lookup_trf_rate(last_city, "airport", 3000.0 if last_city.lower() != "bangkok" else 1500.0)
    auto_transfers.append({
        "date": e_date,
        "destination": last_city,
        "route": f"{last_city} Hotel to BKK Airport",
        "service_type": "Private",
        "vehicle_id": veh_alloc.get("vehicle_id", ""),
        "vehicle_category": veh_alloc["category"],
        "vehicle_type": veh_alloc["vehicle_name"],
        "vehicle_capacity": veh_alloc["recommended_capacity"],
        "vehicle_max_capacity": veh_alloc["max_capacity"],
        "pax": total_pax,
        "vehicles_required": veh_alloc["required_vehicles"],
        "rate": dep_rate,
        "currency": "THB",
        "pickup_time": "12:00",
        "is_auto": True
    })

    # 3. Sightseeing matched by city stay dates (skip inter-city transfer mornings)
    intercity_dates = {ordered_dests[i]["check_out"] for i in range(len(ordered_dests) - 1)}
    used_tours_per_city = {}
    for day_num in range(2, days):
        tour_date = s_date + timedelta(days=day_num - 1)
        if tour_date in intercity_dates:
            continue
        active_city = next(
            (d["destination"] for d in ordered_dests if d["check_in"] <= tour_date < d["check_out"]),
            first_city
        )
        city_tours = [s for s in sightseeing_cat if active_city.lower() in str(s.get("destination", "")).lower()]
        if not city_tours:
            continue
        c_idx = used_tours_per_city.get(active_city, 0)
        if c_idx >= len(city_tours):
            continue
        t_item = city_tours[c_idx]
        used_tours_per_city[active_city] = c_idx + 1

        mode = normalize_pricing_basis(
            t_item.get("pricing_mode") or t_item.get("rate_basis", "Per Person – SIC"),
            vehicle_rate=t_item.get("vehicle_rate", 0.0),
            adult_rate=t_item.get("adult_rate", 0.0)
        )
        needs_veh = mode in ("Private Vehicle", "Combined Pricing", "Vehicle Only")
        v_name = t_item.get("vehicle_name") or veh_alloc["vehicle_name"]
        v_cat = t_item.get("vehicle_category") or veh_alloc["category"]
        s_start = t_item.get("default_start_time") or "09:00"
        s_end = t_item.get("default_end_time") or "14:00"
        svc_desc = generate_service_description(mode, vehicle_category=v_cat, vehicle_name=v_name)

        auto_sightseeing.append({
            "date": tour_date,
            "activity_date": tour_date,
            "start_time": s_start,
            "end_time": s_end,
            "duration_minutes": calculate_duration_minutes(s_start, s_end),
            "attraction_name": t_item.get("attraction_name", "City Excursion"),
            "destination": active_city,
            "category": t_item.get("ticket_category", "Standard"),
            "rate_basis": mode,
            "pricing_basis": mode,
            "service_description": svc_desc,
            "master_record_id": t_item.get("sightseeing_id", ""),
            "adult_qty": 0 if mode in ("Private Vehicle", "Vehicle Only") else adults,
            "child_qty": 0 if mode in ("Private Vehicle", "Vehicle Only") else children,
            "infant_qty": 0 if mode in ("Private Vehicle", "Vehicle Only") else infants,
            "adult_rate": float(t_item.get("adult_rate", 800.0)),
            "child_rate": float(t_item.get("child_rate", 400.0)),
            "infant_rate": float(t_item.get("infant_rate", 0.0)),
            "vehicle_id": t_item.get("vehicle_id") or (veh_alloc.get("vehicle_id", "") if needs_veh else ""),
            "vehicle_category": v_cat if needs_veh else "",
            "vehicle_type": v_name if needs_veh else "",
            "vehicle_capacity": veh_alloc["recommended_capacity"],
            "vehicle_max_capacity": veh_alloc["max_capacity"],
            "vehicles_required": veh_alloc["required_vehicles"] if needs_veh else 0,
            "vehicle_quantity": veh_alloc["required_vehicles"] if needs_veh else 0,
            "vehicle_rate": float(t_item.get("vehicle_rate", 0.0)) if needs_veh else 0.0,
            "currency": t_item.get("currency", "THB"),
            "is_auto": True
        })

    # 4. Generate Day-Wise Itinerary Plan using the unified generator
    day_wise_plan = generate_day_wise_itinerary(
        destination=" & ".join(d["destination"] for d in ordered_dests),
        start_date=s_date,
        return_date=e_date,
        hotels=auto_hotels,
        transfers=auto_transfers,
        sightseeing=auto_sightseeing,
        destinations_list=ordered_dests
    )

    return {
        "days": days,
        "nights": nights,
        "total_pax": total_pax,
        "destinations": ordered_dests,
        "room_allocation": room_alloc,
        "vehicle_allocation": veh_alloc,
        "hotels": auto_hotels,
        "transfers": auto_transfers,
        "sightseeing": auto_sightseeing,
        "itinerary_days": day_wise_plan
    }


# =========================================================================
# COMPREHENSIVE QUOTATION VALIDATOR (Module 7 - Req 13)
# =========================================================================

def validate_quotation(payload, calc_result=None, vehicles_catalog=None):
    """
    Validates every mandatory field across Quotation Info, Destinations, Hotels, Transfers,
    Sightseeing, and Pricing.
    Returns {"errors": [...], "warnings": [...], "is_valid_for_issue": bool}
    Each item: {"section": str, "field": str, "message": str, "guidance": str}
    """
    errors = []
    warnings = []

    def add_err(section, field, message, guidance=""):
        errors.append({"section": section, "field": field, "message": message, "guidance": guidance})

    def add_warn(section, field, message, guidance=""):
        warnings.append({"section": section, "field": field, "message": message, "guidance": guidance})

    # --- 1. Quotation Information ---
    agent_name = str(payload.get("agent_name") or "").strip()
    if not agent_name:
        add_err("info", "agent", "Agent / Partner is required.", "Select a B2B Partner or Direct Partner in Section 1.")

    client_name = str(payload.get("client_name") or "").strip()
    if not client_name or client_name in ("-- New Guest / Enter Name --", "Valued Guest"):
        add_err("info", "client_name", "Lead Passenger name is required.", "Enter or select the Lead Passenger in Section 1.")

    s_date = parse_date_safe(payload.get("travel_start_date"))
    e_date = parse_date_safe(payload.get("return_date"))
    if not s_date:
        add_err("info", "travel_start_date", "Travel Start Date is required.", "Choose a valid Travel Start Date in Section 1.")
    if not e_date:
        add_err("info", "return_date", "Return Date is required.", "Choose a valid Return Date in Section 1.")
    if s_date and e_date and e_date <= s_date:
        add_err("info", "return_date", "Return Date must be after Travel Start Date.", "Adjust Return Date so travel duration is at least 1 night.")

    dest_str = str(payload.get("destination") or "").strip()
    dests = payload.get("destinations") or []
    if not dest_str and not dests:
        add_err("info", "destination", "At least one Destination is required.", "Select a Primary Destination or add a city in Multi-City Planner.")

    adults = int(payload.get("adults") or 0)
    children = int(payload.get("children") or 0)
    infants = int(payload.get("infants") or 0)
    total_pax = adults + children + infants
    if adults < 1:
        add_err("info", "adults", "At least 1 Adult passenger is required.", "Set Adults to 1 or more in Section 1.")

    currency = str(payload.get("currency") or "").strip()
    if not currency:
        add_err("info", "currency", "Quotation Currency is required.", "Select THB, INR, USD, or EUR in Section 1.")

    # Check destination nights match total travel nights
    if s_date and e_date and e_date > s_date and dests:
        travel_nights = (e_date - s_date).days
        dest_nights = sum(int(d.get("nights") or 0) for d in dests)
        if dest_nights != travel_nights:
            add_err(
                "info", "destinations",
                f"Destination nights ({dest_nights}) do not match total travel nights ({travel_nights}).",
                "Update city nights in the Multi-City Planner or adjust the Return Date."
            )

    # --- 2. Hotels ---
    hotels = payload.get("hotels") or []
    room_alloc = calculate_hotel_room_allocation(max(1, adults), children, infants)
    for idx, h in enumerate(hotels):
        label = f"Hotel #{idx+1}"
        if not str(h.get("hotel_name") or "").strip():
            add_err("hotels", f"hotel_name_{idx}", f"{label}: Hotel name is required.", "Select a hotel from Master or enter a custom hotel name.")
        h_in = parse_date_safe(h.get("check_in"))
        h_out = parse_date_safe(h.get("check_out"))
        if not h_in:
            add_err("hotels", f"hotel_in_{idx}", f"{label}: Check-in date is missing.", "Select a Check-in date.")
        if not h_out:
            add_err("hotels", f"hotel_out_{idx}", f"{label}: Check-out date is missing.", "Select a Check-out date.")
        if h_in and h_out and h_out <= h_in:
            add_err("hotels", f"hotel_out_{idx}", f"{label}: Check-out date must be after Check-in date.", "Fix hotel check-in/check-out dates.")
        if int(h.get("rooms") or 0) < 1:
            add_err("hotels", f"hotel_rooms_{idx}", f"{label}: Room quantity must be at least 1.", "Enter valid room count.")
        elif int(h.get("rooms") or 0) < room_alloc["required_rooms"]:
            add_warn("hotels", f"hotel_rooms_{idx}", f"{label}: {h.get('rooms')} room(s) may be insufficient for {adults}A+{children}C (recommended: {room_alloc['required_rooms']}).", "Increase rooms or confirm occupancy exception.")
        if float(h.get("rate") or 0.0) <= 0:
            add_err("hotels", f"hotel_rate_{idx}", f"{label}: Room rate must be greater than 0.", "Enter a valid room rate per night.")

    # --- 3. Transfers ---
    transfers = payload.get("transfers") or []
    fleet = get_vehicles_from_master(vehicles_catalog=vehicles_catalog)
    for idx, t in enumerate(transfers):
        label = f"Transfer #{idx+1}"
        if not str(t.get("route") or "").strip():
            add_err("transfers", f"trf_route_{idx}", f"{label}: Transfer route is required.", "Select a transfer route or enter pickup/drop locations.")
        t_d = parse_date_safe(t.get("date"))
        if not t_d:
            add_err("transfers", f"trf_date_{idx}", f"{label}: Transfer date is required.", "Select a valid transfer date.")
        elif s_date and e_date and (t_d < s_date or t_d > e_date):
            add_warn("transfers", f"trf_date_{idx}", f"{label}: Date ({t_d.strftime('%d %b %Y')}) is outside the travel period.", "Confirm transfer date matches travel period.")
        is_sic_t = str(t.get("service_type") or "").strip().upper() == "SIC"
        if not is_sic_t and not (str(t.get("vehicle_type") or "").strip() or str(t.get("vehicle_category") or "").strip()):
            add_err("transfers", f"trf_veh_{idx}", f"{label}: Vehicle selection is required.", "Select a vehicle from Vehicle Master.")
        t_pax = int(t.get("pax") or 0)
        if t_pax < 1:
            add_err("transfers", f"trf_pax_{idx}", f"{label}: Passenger count must be at least 1.", "Set transfer pax count.")
        t_qty = int(t.get("vehicles_required") or 0)
        if t_qty < 1:
            add_err("transfers", f"trf_qty_{idx}", f"{label}: Vehicle quantity must be at least 1.", "Enter at least 1 vehicle.")
        if float(t.get("rate") or 0.0) <= 0:
            add_err("transfers", f"trf_rate_{idx}", f"{label}: Transfer rate must be greater than 0.", "Enter a valid rate per vehicle.")
        # Capacity check against Vehicle Master
        if not is_sic_t and t_pax > 0 and t_qty > 0:
            matched_v = next((v for v in fleet if v["vehicle_name"].lower() == str(t.get("vehicle_type", "")).lower()), None)
            rec_cap = matched_v["recommended_passenger_capacity"] if matched_v else int(t.get("vehicle_capacity") or 8)
            max_cap = matched_v["max_passenger_capacity"] if matched_v else int(t.get("vehicle_max_capacity") or rec_cap)
            cap_res = check_vehicle_capacity(t_pax, t_qty, rec_cap, max_cap)
            if cap_res["status"] == "exceeded":
                add_err("transfers", f"trf_cap_{idx}", f"{label}: {cap_res['message']}", "Increase vehicle count or select a larger vehicle.")
            elif cap_res["status"] == "warning":
                add_warn("transfers", f"trf_cap_{idx}", f"{label}: {cap_res['message']}", "Consider adding a vehicle or upgrading category for luggage comfort.")

    # --- 4. Sightseeing ---
    sightseeing = payload.get("sightseeing") or []
    for idx, s in enumerate(sightseeing):
        label = f"Sightseeing #{idx+1} ({s.get('attraction_name') or 'Unnamed'})"
        if not str(s.get("attraction_name") or "").strip():
            add_err("sightseeing", f"sgt_name_{idx}", f"Sightseeing #{idx+1}: Attraction name is required.", "Select an attraction or enter a tour name.")
        if not str(s.get("destination") or "").strip():
            add_err("sightseeing", f"sgt_dest_{idx}", f"{label}: Destination is required.", "Assign a destination city to this activity.")
        act_d = parse_date_safe(s.get("activity_date") or s.get("date"))
        if not act_d:
            add_err("sightseeing", f"sgt_date_{idx}", f"{label}: Activity date is required.", "Choose a sightseeing date.")
        raw_basis = s.get("pricing_basis") or s.get("rate_basis") or ""
        if not str(raw_basis).strip():
            add_err("sightseeing", f"sgt_basis_{idx}", f"{label}: Pricing basis is required.", "Choose SIC, Private Vehicle, Combined Pricing, Ticket Only, or Vehicle Only.")
        mode = normalize_pricing_basis(raw_basis, vehicle_rate=s.get("vehicle_rate", 0), adult_rate=s.get("adult_rate", 0))
        a_q = int(s.get("adult_qty") or 0)
        c_q = int(s.get("child_qty") or 0)
        i_q = int(s.get("infant_qty") or 0)
        if mode in ("Per Person – SIC", "Combined Pricing", "Ticket Only") and (a_q + c_q + i_q) < 1:
            add_err("sightseeing", f"sgt_pax_{idx}", f"{label}: Passenger quantity must be at least 1 for {mode}.", "Set Adult/Child quantities.")
        if mode in ("Private Vehicle", "Combined Pricing", "Vehicle Only"):
            v_type = str(s.get("vehicle_type") or "").strip()
            v_qty = int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0)
            if not v_type:
                add_err("sightseeing", f"sgt_veh_{idx}", f"{label}: Sightseeing vehicle has not been selected.", "Select a vehicle from Vehicle Master for this tour.")
            if v_qty < 1:
                add_err("sightseeing", f"sgt_vqty_{idx}", f"{label}: Vehicle quantity must be at least 1.", "Set number of vehicles to 1 or more.")
            if float(s.get("vehicle_rate") or 0.0) <= 0:
                add_err("sightseeing", f"sgt_vrate_{idx}", f"{label}: Vehicle rate must be greater than 0 for {mode}.", "Enter vehicle rate.")
            # Capacity check
            if v_type and v_qty > 0:
                matched_v = next((v for v in fleet if v["vehicle_name"].lower() == v_type.lower()), None)
                rec_cap = matched_v["recommended_passenger_capacity"] if matched_v else int(s.get("vehicle_capacity") or 8)
                max_cap = matched_v["max_passenger_capacity"] if matched_v else int(s.get("vehicle_max_capacity") or rec_cap)
                s_pax = max(1, a_q + c_q + i_q) if (a_q + c_q + i_q) > 0 else max(1, total_pax)
                cap_res = check_vehicle_capacity(s_pax, v_qty, rec_cap, max_cap)
                if cap_res["status"] == "exceeded":
                    add_err("sightseeing", f"sgt_cap_{idx}", f"{label}: {cap_res['message']}", "Increase sightseeing vehicle quantity or pick a larger vehicle.")
                elif cap_res["status"] == "warning":
                    add_warn("sightseeing", f"sgt_cap_{idx}", f"{label}: {cap_res['message']}", "Consider adjusting vehicle quantity or type.")

        st_t = str(s.get("start_time") or "").strip()
        en_t = str(s.get("end_time") or "").strip()
        if not st_t:
            add_err("sightseeing", f"sgt_start_{idx}", f"{label}: Start Time is required.", "Set an activity start time.")
        if not en_t:
            add_err("sightseeing", f"sgt_end_{idx}", f"{label}: End Time is required.", "Set an activity end time.")

    # Schedule conflicts (overlaps, transfer clashes, out-of-range dates)
    sched_conflicts = detect_schedule_conflicts(
        sightseeing, transfers, start_date=s_date, return_date=e_date, destinations_list=dests
    )
    for cf in sched_conflicts:
        if cf["severity"] == "error":
            add_err("sightseeing", "schedule_time", cf["message"], "Adjust sightseeing start and end times.")
        else:
            add_warn("sightseeing", cf["type"], cf["message"], "Adjust timing/date or confirm operational override.")

    # --- 5. Pricing ---
    if calc_result:
        if float(calc_result.get("total_net_cost") or 0.0) <= 0:
            add_err("pricing", "cost", "Total Net Cost must be greater than 0.", "Ensure at least one priced service (Hotel, Transfer, or Sightseeing) is entered.")
        if float(payload.get("markup_value") if payload.get("markup_value") is not None else -1) < 0:
            add_err("pricing", "markup", "Markup value cannot be negative.", "Enter 0 or a positive markup.")
        if float(calc_result.get("final_selling_price") or 0.0) <= 0:
            add_err("pricing", "selling_price", "Final Selling Price must be greater than 0.", "Verify service rates and markup.")

    return {
        "errors": errors,
        "warnings": warnings,
        "schedule_conflicts": sched_conflicts,
        "is_valid_for_issue": len(errors) == 0
    }


