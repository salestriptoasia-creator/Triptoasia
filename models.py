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
from datetime import datetime, date

DEFAULT_EXCHANGE_RATES = {
    "THB_THB": 1.0,
    "THB_INR": 2.45,
    "INR_THB": 0.408,
    "USD_THB": 36.50,
    "THB_USD": 0.0274,
    "EUR_THB": 39.50,
    "THB_EUR": 0.0253
}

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
                               pricing_basis="Per Person"):
    """
    Supports ALL sightseeing pricing models:
      1. Per Person (Adult/Child/Infant tickets)
      2. Per Vehicle (Charter Speedboat / Van)
      3. Combined (Per Person Tickets + Per Vehicle Transportation)
    """
    basis_str = str(rate_basis or pricing_basis or "Per Person").upper()
    is_per_veh = "VEHICLE" in basis_str and "COMBINED" not in basis_str and "PERSON" not in basis_str
    is_combined = "COMBINED" in basis_str or (float(adult_rate or 0) > 0 and float(vehicle_rate or 0) > 0)
    
    a_qty = max(0, int(adult_qty or 0))
    c_qty = max(0, int(child_qty or 0))
    i_qty = max(0, int(infant_qty or 0))
    total_pax = max(1, a_qty + c_qty + i_qty)
    
    cap = max(1, int(vehicle_capacity or 10))
    veh = int(manual_veh) if manual_veh else calculate_vehicles_required(total_pax, cap)
    
    a_r = max(0.0, float(adult_rate or 0.0))
    c_r = max(0.0, float(child_rate or 0.0))
    i_r = max(0.0, float(infant_rate or 0.0))
    v_r = max(0.0, float(vehicle_rate or 0.0))
    
    a_cost = a_qty * a_r
    c_cost = c_qty * c_r
    i_cost = i_qty * i_r
    ticket_cost = a_cost + c_cost + i_cost
    transport_cost = veh * v_r if (is_per_veh or is_combined or v_r > 0) else 0.0
    
    if is_per_veh:
        total_cost = transport_cost
        effective_basis = "Per Vehicle"
    elif is_combined or v_r > 0:
        total_cost = ticket_cost + transport_cost
        effective_basis = "Combined (Tickets + Vehicle)" if ticket_cost > 0 else "Per Vehicle"
    else:
        total_cost = ticket_cost
        effective_basis = "Per Person"
        
    return {
        "rate_basis": effective_basis,
        "vehicles_required": veh if (is_per_veh or is_combined or v_r > 0) else 0,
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
        basis = s.get("rate_basis", "Per Person")
        a_q = int(s.get("adult_qty", adults) or adults)
        c_q = int(s.get("child_qty", children) or children)
        i_q = int(s.get("infant_qty", infants) or infants)
        a_r = float(s.get("adult_rate", 0.0) or 0.0)
        c_r = float(s.get("child_rate", 0.0) or 0.0)
        i_r = float(s.get("infant_rate", 0.0) or 0.0)
        v_r = float(s.get("vehicle_rate", 0.0) or 0.0)
        v_cap = int(s.get("vehicle_capacity", 10) or 10)
        s_curr = (s.get("currency") or base_curr).upper()
        
        s_res = calculate_sightseeing_cost(basis, a_q, c_q, i_q, a_r, c_r, i_r, v_r, v_cap, s.get("vehicles_required"))
        cost_in_base = convert_currency(s_res["cost"], s_curr, base_curr, rates)
        tickets_in_base = convert_currency(s_res.get("ticket_cost", 0.0), s_curr, base_curr, rates)
        transport_in_base = convert_currency(s_res.get("transport_cost", 0.0), s_curr, base_curr, rates)
        
        total_sightseeing_cost += cost_in_base
        total_sightseeing_tickets += tickets_in_base
        total_sightseeing_transport += transport_in_base
        
        item = dict(s)
        item["rate_basis"] = s_res["rate_basis"]
        item["vehicles_required"] = s_res["vehicles_required"]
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

def calculate_vehicle_allocation(total_pax, mode="lowest_cost", preferred_category=None):
    """
    Calculates required vehicles based on passenger count and capacity.
    Formula: Required Vehicles = ceil(Total Passengers / Vehicle Capacity)
    Standard Fleet Capacities:
      - Sedan: 3
      - SUV: 4
      - Innova: 6
      - Van: 9
      - Mini Bus: 18
      - Coach: 35
      - Large Coach: 45
    """
    pax = max(1, int(total_pax or 1))
    
    fleet = [
        {"category": "Sedan", "name": "Toyota Camry / Altis", "capacity": 3, "avg_rate": 1500.0},
        {"category": "SUV", "name": "Toyota Fortuner", "capacity": 4, "avg_rate": 1800.0},
        {"category": "Innova", "name": "Toyota Innova", "capacity": 6, "avg_rate": 2200.0},
        {"category": "Van", "name": "Toyota Commuter VIP", "capacity": 9, "avg_rate": 2500.0},
        {"category": "Mini Bus", "name": "Higer / Coaster Mini Bus", "capacity": 18, "avg_rate": 5000.0},
        {"category": "Coach", "name": "Scania Tourist Coach", "capacity": 35, "avg_rate": 8000.0},
        {"category": "Large Coach", "name": "Mercedes VIP Double-Decker", "capacity": 45, "avg_rate": 10500.0}
    ]
    
    if mode == "preferred" and preferred_category:
        clean_pref = preferred_category.strip().lower()
        matched = next((c for c in fleet if clean_pref in c["category"].lower() or c["category"].lower() in clean_pref), None)
        if not matched:
            matched = fleet[3]  # Default Van
        cap = matched["capacity"]
        veh_cnt = math.ceil(pax / cap)
        return {
            "category": matched["category"],
            "vehicle_name": matched["name"],
            "capacity": cap,
            "required_vehicles": veh_cnt,
            "est_rate": matched["avg_rate"],
            "total_est_cost": veh_cnt * matched["avg_rate"],
            "mode": "preferred"
        }
        
    # Lowest Cost Strategy: Finds single or multi-vehicle combination
    candidates = []
    for c in fleet:
        cnt = math.ceil(pax / c["capacity"])
        total_c = cnt * c["avg_rate"]
        candidates.append({
            "category": c["category"],
            "vehicle_name": c["name"],
            "capacity": c["capacity"],
            "required_vehicles": cnt,
            "est_rate": c["avg_rate"],
            "total_est_cost": total_c,
            "mode": "lowest_cost"
        })
    candidates.sort(key=lambda x: (x["total_est_cost"], x["required_vehicles"]))
    return candidates[0]

def generate_day_wise_itinerary(destination, start_date, return_date, hotels=None, transfers=None, sightseeing=None):
    """
    Dynamically generates the complete day-wise itinerary (Day 1 through Day N)
    based on actual services entered into the quotation:
      - Departure date checkout (no overnight stay on departure day!)
      - Actual hotel names, destination, meal plan
      - Actual transfers on their respective dates
      - Actual sightseeing attractions on their respective dates
    """
    from datetime import timedelta
    
    days, nights = calculate_days_and_nights(start_date, return_date)
    s_date = start_date if isinstance(start_date, (date, datetime)) else datetime.strptime(str(start_date).split()[0], "%Y-%m-%d").date()
    
    hotels = hotels or []
    transfers = transfers or []
    sightseeing = sightseeing or []
    
    itinerary_days = []
    
    for day_idx in range(days):
        day_num = day_idx + 1
        cur_date = s_date + timedelta(days=day_idx)
        cur_date_str = cur_date.strftime("%Y-%m-%d")
        display_date = cur_date.strftime("%d %B %Y (%A)")
        
        # Check active hotel for this night (nights = days - 1)
        active_hotel = None
        if day_num <= nights:
            for h in hotels:
                cin = h.get("check_in")
                cout = h.get("check_out")
                if cin and cout:
                    cin_d = cin if isinstance(cin, (date, datetime)) else datetime.strptime(str(cin).split()[0], "%Y-%m-%d").date()
                    cout_d = cout if isinstance(cout, (date, datetime)) else datetime.strptime(str(cout).split()[0], "%Y-%m-%d").date()
                    if cin_d <= cur_date < cout_d:
                        active_hotel = h
                        break
            if not active_hotel and hotels:
                active_hotel = hotels[0]
                
        # Find transfers on this date
        day_transfers = []
        for t in transfers:
            t_d = t.get("date")
            if t_d:
                t_date_obj = t_d if isinstance(t_d, (date, datetime)) else datetime.strptime(str(t_d).split()[0], "%Y-%m-%d").date()
                if t_date_obj == cur_date:
                    day_transfers.append(t)
                    
        # Find sightseeing on this date
        day_tours = []
        for s in sightseeing:
            s_d = s.get("date")
            if s_d:
                s_date_obj = s_d if isinstance(s_d, (date, datetime)) else datetime.strptime(str(s_d).split()[0], "%Y-%m-%d").date()
                if s_date_obj == cur_date:
                    day_tours.append(s)
                    
        activities = []
        meals = []
        overnight = ""
        
        dest_main = destination.split("&")[0].strip() if destination else "Thailand"
        dest_secondary = destination.split("&")[-1].strip() if destination else "Thailand"
        
        # Determine current day city based on active hotel or destination
        cur_city = active_hotel.get("destination") if active_hotel and active_hotel.get("destination") else (dest_main if day_num <= max(1, days // 2) else dest_secondary)
        h_name = active_hotel.get("hotel_name", f"{cur_city} Hotel") if active_hotel else f"{cur_city} Hotel"

        if day_num == 1:
            # Arrival Day
            trf_route = day_transfers[0].get("route", f"Airport to {cur_city} Hotel") if day_transfers else f"Airport to {cur_city} Hotel"
            meal_p = active_hotel.get("meal_plan", "Dinner at leisure") if active_hotel else "Dinner at leisure"
            
            title = f"Day 1: Arrival in Thailand & Transfer to {cur_city}"
            desc = f"Arrival at airport. Meet and greet with TriptoAsia concierge representative. Private transfer ({trf_route}). Hotel check-in at {h_name}. Evening at leisure."
            activities = ["Airport Meet & Greet", f"Private Transfer: {trf_route}", f"Hotel Check-in: {h_name}", "Evening at Leisure"]
            meals = ["Independent / Leisure"]
            if active_hotel:
                overnight = f"Overnight stay at {h_name} ({cur_city})."
        elif day_num == days:
            # Departure Day
            trf_route = day_transfers[0].get("route", f"Hotel to Airport") if day_transfers else f"Hotel to Airport Transfer"
            title = f"Day {day_num}: Hotel Checkout & Airport Departure"
            desc = f"Breakfast at the hotel. Complete check-out formalities. Private transfer ({trf_route}) to airport. Board scheduled flight with unforgettable memories."
            activities = ["Breakfast at Hotel", "Hotel Check-out Formalities", f"Private Transfer: {trf_route}", "Departure Flight Check-in"]
            meals = ["Breakfast"]
            overnight = "Departure Flight (No overnight stay)"
        else:
            # Intermediate Days (Sightseeing / Inter-hotel Transfers / Leisure)
            meal_p = active_hotel.get("meal_plan", "Breakfast") if active_hotel else "Breakfast"
            meals.append(meal_p)
            
            if day_tours:
                tour_titles = [t.get("attraction_name", "Tour") for t in day_tours]
                title = f"Day {day_num}: {' & '.join(tour_titles)}"
                tour_lines = []
                for t in day_tours:
                    v_info = " with private vehicle" if t.get("vehicle_rate", 0) > 0 or "VEHICLE" in str(t.get("rate_basis", "")).upper() else ""
                    tour_lines.append(f"{t.get('attraction_name')}{v_info}")
                desc = f"Breakfast at hotel. Proceed for {', '.join(tour_lines)}. Experience top highlights, scenic landscapes, and admissions. Return to hotel in evening."
                activities = ["Breakfast at Hotel"] + tour_lines + ["Return to Hotel", "Evening Free for Leisure"]
            elif day_transfers:
                trf_route = day_transfers[0].get("route", "Inter-city transfer")
                title = f"Day {day_num}: Inter-City Transfer ({trf_route})"
                desc = f"Breakfast at hotel. Check-out and proceed with private transfer ({trf_route}). Arrive in {cur_city} and check-in to {h_name}. Evening at leisure."
                activities = ["Breakfast at Hotel", f"Private Transfer: {trf_route}", f"Hotel Check-in: {h_name}", "Evening Leisure"]
            else:
                title = f"Day {day_num}: Leisure & Exploration in {cur_city}"
                desc = f"Breakfast at hotel. Day free at leisure for shopping, beach activities, or personal sightseeing in {cur_city}. Relax and enjoy the resort amenities."
                activities = ["Breakfast at Hotel", f"Free Day for Shopping / Beach / Leisure in {cur_city}", "Evening at Leisure"]
                
            if active_hotel:
                overnight = f"Overnight stay at {h_name} ({cur_city})."
                
        itinerary_days.append({
            "day_number": day_num,
            "date": cur_date_str,
            "display_date": display_date,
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
                               destinations_list=None):
    """
    Generates a complete, day-wise auto-allocated itinerary.
    Supports both single-destination and Multi-City Tour packages:
    Day 1: Arrival & First City Check-in
    Inter-city travel days: Check-out, Inter-city transfer, Next City Check-in
    Sightseeing days: Matched to each city's attractions
    Final day: Check-out & Airport Departure
    """
    from datetime import timedelta
    
    days, nights = calculate_days_and_nights(start_date, return_date)
    s_date = datetime.strptime(start_date, "%Y-%m-%d").date() if isinstance(start_date, str) else start_date
    e_date = datetime.strptime(return_date, "%Y-%m-%d").date() if isinstance(return_date, str) else return_date
    
    total_pax = adults + children + infants
    room_alloc = calculate_hotel_room_allocation(adults, children, infants)
    veh_alloc = calculate_vehicle_allocation(total_pax, mode="lowest_cost")
    
    hotels_cat = hotels_catalog or []
    transfers_cat = transfers_catalog or []
    sightseeing_cat = sightseeing_catalog or []
    
    auto_hotels = []
    auto_transfers = []
    auto_sightseeing = []

    # MULTI-CITY ALLOCATION LOGIC
    if destinations_list and len(destinations_list) > 1:
        # 1. Multi-City Hotels
        for d in destinations_list:
            city_name = d.get("destination", "Bangkok")
            city_cin = d.get("check_in", s_date)
            city_cout = d.get("check_out", e_date)
            city_nts = d.get("nights", max(1, (city_cout - city_cin).days))
            
            # Find matching hotel for this city
            matched_h = next((h for h in hotels_cat if city_name.lower() in h.get("destination", "").lower()), None)
            if not matched_h:
                matched_h = hotels_cat[0] if hotels_cat else {
                    "hotel_name": f"{city_name} Central Hotel",
                    "destination": city_name,
                    "room_type": "Deluxe",
                    "room_rate": 2500.0,
                    "currency": "THB",
                    "meal_plan": "Breakfast"
                }
            auto_hotels.append({
                "hotel_name": f"{matched_h['hotel_name']} ({matched_h.get('room_type', 'Deluxe')})",
                "destination": matched_h.get("destination", city_name),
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

        # 2. Multi-City Ground Transfers
        # Arrival Transfer: Airport -> First City Hotel
        first_city = destinations_list[0].get("destination", "Bangkok")
        arr_trf = next((t for t in transfers_cat if "airport" in t.get("pickup_location", "").lower() and first_city.lower() in t.get("drop_location", "").lower()), None)
        if not arr_trf:
            arr_trf = next((t for t in transfers_cat if "airport" in t.get("pickup_location", "").lower()), transfers_cat[0] if transfers_cat else None)
            
        auto_transfers.append({
            "date": s_date,
            "route": f"BKK Airport to {first_city} Hotel",
            "service_type": "Private",
            "vehicle_category": veh_alloc["category"],
            "vehicle_type": veh_alloc["vehicle_name"],
            "vehicle_capacity": veh_alloc["capacity"],
            "pax": total_pax,
            "vehicles_required": veh_alloc["required_vehicles"],
            "rate": float(arr_trf.get("rate_per_vehicle", 3000.0)) if arr_trf else 3000.0,
            "currency": "THB",
            "is_auto": True
        })

        # Inter-city Transfers between consecutive cities
        for idx in range(len(destinations_list) - 1):
            c_from = destinations_list[idx].get("destination", "Bangkok")
            c_to = destinations_list[idx + 1].get("destination", "Pattaya")
            trf_date = destinations_list[idx].get("check_out", s_date + timedelta(days=2))
            
            # Lookup transfer rate in catalog
            inter_trf = next((t for t in transfers_cat if c_from.lower() in t.get("pickup_location", "").lower() and c_to.lower() in t.get("drop_location", "").lower()), None)
            rate_val = float(inter_trf.get("rate_per_vehicle", 2500.0)) if inter_trf else 2500.0
            
            auto_transfers.append({
                "date": trf_date,
                "route": f"{c_from} Hotel to {c_to} Hotel",
                "service_type": "Private",
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "vehicle_capacity": veh_alloc["capacity"],
                "pax": total_pax,
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": rate_val,
                "currency": "THB",
                "is_auto": True
            })

        # Departure Transfer: Last City Hotel -> Airport
        last_city = destinations_list[-1].get("destination", "Bangkok")
        dep_trf = next((t for t in transfers_cat if last_city.lower() in t.get("pickup_location", "").lower() and "airport" in t.get("drop_location", "").lower()), None)
        auto_transfers.append({
            "date": e_date,
            "route": f"{last_city} Hotel to BKK Airport",
            "service_type": "Private",
            "vehicle_category": veh_alloc["category"],
            "vehicle_type": veh_alloc["vehicle_name"],
            "vehicle_capacity": veh_alloc["capacity"],
            "pax": total_pax,
            "vehicles_required": veh_alloc["required_vehicles"],
            "rate": float(dep_trf.get("rate_per_vehicle", 3000.0)) if dep_trf else 3000.0,
            "currency": "THB",
            "is_auto": True
        })

        # 3. Sightseeing matched by city stay dates
        for day_num in range(2, days):
            tour_date = s_date + timedelta(days=day_num - 1)
            # Find active city for this date
            active_city = next((d.get("destination") for d in destinations_list if d.get("check_in") <= tour_date < d.get("check_out")), destinations_list[0].get("destination"))
            
            city_tours = [s for s in sightseeing_cat if active_city.lower() in s.get("destination", "").lower()]
            if not city_tours:
                city_tours = sightseeing_cat
                
            if city_tours:
                # Pick tour rotating by day_num
                t_item = city_tours[(day_num - 2) % len(city_tours)]
                basis = t_item.get("rate_basis", "Per Person")
                is_veh = "VEHICLE" in basis.upper()
                auto_sightseeing.append({
                    "date": tour_date,
                    "attraction_name": t_item.get("attraction_name", "City Excursion"),
                    "destination": active_city,
                    "category": t_item.get("ticket_category", "Standard"),
                    "rate_basis": basis,
                    "adult_qty": 0 if is_veh else adults,
                    "child_qty": 0 if is_veh else children,
                    "infant_qty": 0 if is_veh else infants,
                    "adult_rate": float(t_item.get("adult_rate", 800.0)),
                    "child_rate": float(t_item.get("child_rate", 400.0)),
                    "infant_rate": float(t_item.get("infant_rate", 0.0)),
                    "vehicle_rate": float(t_item.get("vehicle_rate", 2500.0)),
                    "vehicle_category": veh_alloc["category"],
                    "vehicle_type": veh_alloc["vehicle_name"],
                    "vehicle_capacity": veh_alloc["capacity"],
                    "vehicles_required": veh_alloc["required_vehicles"] if is_veh else 0,
                    "currency": t_item.get("currency", "THB"),
                    "is_auto": True
                })

    else:
        # SINGLE CITY ALLOCATION
        dest_lower = (destination or "").lower()
        matched_hotel = next((h for h in hotels_cat if any(word in h.get("destination", "").lower() for word in dest_lower.split())), hotels_cat[0] if hotels_cat else None)
        
        if matched_hotel:
            auto_hotels.append({
                "hotel_name": f"{matched_hotel['hotel_name']} ({matched_hotel.get('room_type', 'Deluxe')})",
                "destination": matched_hotel.get("destination", destination),
                "check_in": s_date,
                "check_out": e_date,
                "rooms": room_alloc["required_rooms"],
                "nights": nights or 1,
                "rate": float(matched_hotel.get("room_rate", 2400.0)),
                "currency": matched_hotel.get("currency", "THB"),
                "room_type": matched_hotel.get("room_type", "Deluxe"),
                "meal_plan": matched_hotel.get("meal_plan", "Breakfast"),
                "is_auto": True
            })
            
        arr_trf = next((t for t in transfers_cat if "airport" in t.get("pickup_location", "").lower()), transfers_cat[0] if transfers_cat else None)
        if arr_trf:
            auto_transfers.append({
                "date": s_date,
                "route": f"{arr_trf.get('pickup_location', 'Airport')} to {arr_trf.get('drop_location', 'Hotel')}",
                "service_type": arr_trf.get("transfer_type", "Private"),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "vehicle_capacity": veh_alloc["capacity"],
                "pax": total_pax,
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": float(arr_trf.get("rate_per_vehicle", veh_alloc["est_rate"])),
                "currency": arr_trf.get("currency", "THB"),
                "is_auto": True
            })
            
        dep_trf = next((t for t in transfers_cat if "airport" in t.get("drop_location", "").lower()), arr_trf)
        if dep_trf:
            auto_transfers.append({
                "date": e_date,
                "route": f"{dep_trf.get('drop_location', 'Hotel')} to {dep_trf.get('pickup_location', 'Airport')}",
                "service_type": dep_trf.get("transfer_type", "Private"),
                "vehicle_category": veh_alloc["category"],
                "vehicle_type": veh_alloc["vehicle_name"],
                "vehicle_capacity": veh_alloc["capacity"],
                "pax": total_pax,
                "vehicles_required": veh_alloc["required_vehicles"],
                "rate": float(dep_trf.get("rate_per_vehicle", veh_alloc["est_rate"])),
                "currency": dep_trf.get("currency", "THB"),
                "is_auto": True
            })
            
        dest_tours = [s for s in sightseeing_cat if any(word in s.get("destination", "").lower() for word in dest_lower.split())]
        if not dest_tours:
            dest_tours = sightseeing_cat
            
        tour_idx = 0
        for day_num in range(2, days):
            tour_date = s_date + timedelta(days=day_num - 1)
            if tour_idx < len(dest_tours):
                t_item = dest_tours[tour_idx]
                basis = t_item.get("rate_basis", "Per Person")
                is_veh = "VEHICLE" in basis.upper()
                
                auto_sightseeing.append({
                    "date": tour_date,
                    "attraction_name": t_item.get("attraction_name", "City Tour"),
                    "destination": destination,
                    "category": t_item.get("ticket_category", "Standard"),
                    "rate_basis": basis,
                    "adult_qty": 0 if is_veh else adults,
                    "child_qty": 0 if is_veh else children,
                    "infant_qty": 0 if is_veh else infants,
                    "adult_rate": float(t_item.get("adult_rate", 800.0)),
                    "child_rate": float(t_item.get("child_rate", 400.0)),
                    "infant_rate": float(t_item.get("infant_rate", 0.0)),
                    "vehicle_rate": float(t_item.get("vehicle_rate", 2500.0)),
                    "vehicle_category": veh_alloc["category"],
                    "vehicle_type": veh_alloc["vehicle_name"],
                    "vehicle_capacity": veh_alloc["capacity"],
                    "vehicles_required": veh_alloc["required_vehicles"] if is_veh else 0,
                    "currency": t_item.get("currency", "THB"),
                    "is_auto": True
                })
                tour_idx += 1
            
    # 4. Generate Day-Wise Itinerary Plan
    day_wise_plan = []
    for d_i in range(days):
        cur_d = s_date + timedelta(days=d_i)
        day_no = d_i + 1
        if day_no == 1:
            title = "Arrival in Thailand & Hotel Check-in"
            desc = "Meet and greet at airport. Private transfer to hotel. Rest of the day at leisure."
        elif day_no == days:
            title = "Hotel Check-out & Airport Departure"
            desc = "Breakfast at hotel. Private transfer to airport for departure flight."
        else:
            day_tours = [s["attraction_name"] for s in auto_sightseeing if s["date"] == cur_d]
            title = f"{', '.join(day_tours)}" if day_tours else "Sightseeing & Leisure Excursions"
            desc = f"Enjoy full day guided tour and attraction tickets ({title}). Evening at leisure."
            
        day_wise_plan.append({
            "day_number": day_no,
            "date": cur_d,
            "title": title,
            "description": desc
        })
        
    return {
        "days": days,
        "nights": nights,
        "total_pax": total_pax,
        "room_allocation": room_alloc,
        "vehicle_allocation": veh_alloc,
        "hotels": auto_hotels,
        "transfers": auto_transfers,
        "sightseeing": auto_sightseeing,
        "itinerary_days": day_wise_plan
    }

