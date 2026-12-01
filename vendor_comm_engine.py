"""
TRIPTOASIA DMC - QUOTATION-BASED WHATSAPP VENDOR COMMUNICATION ENGINE
File: vendor_comm_engine.py
Implements:
  - Vendor-wise service grouping (never mixing unrelated vendors)
  - Four dynamic WhatsApp templates generated directly from saved quotation records:
      1. Availability Enquiry
      2. Booking Confirmation
      3. Rate Negotiation
      4. Reconfirmation Reminder
  - Consolidated vendor messages & individual service messages
  - International WhatsApp click-to-chat URL generation with number validation
"""

import urllib.parse
from datetime import datetime
import database
import models


def _fmt_date(d_val, fmt="%d %B %Y"):
    if not d_val:
        return "TBA"
    if isinstance(d_val, str):
        clean = d_val.split("T")[0].split()[0].strip()
        for pfmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(clean, pfmt).strftime(fmt)
            except Exception:
                pass
        return d_val
    if hasattr(d_val, "strftime"):
        return d_val.strftime(fmt)
    return str(d_val)


def build_quotation_context(quotation_id):
    """Loads full normalized context directly from a saved quotation record."""
    q_rec = database.get_quotation_by_id(quotation_id)
    if not q_rec:
        return None
    details = q_rec.get("details") or {}
    payload = details.get("payload") or {}
    totals = details.get("totals") or {}

    stay_details = models.build_destination_stay_details(
        payload.get("destinations") or [],
        hotels=payload.get("hotels") or [],
        start_date=payload.get("travel_start_date") or q_rec.get("travel_start_date"),
        return_date=payload.get("return_date") or q_rec.get("return_date"),
        fallback_destination=payload.get("destination") or q_rec.get("destination")
    )
    dest_summary = ", ".join(
        f"{sd['destination']} – {sd['nights']} {'Night' if sd['nights']==1 else 'Nights'}"
        for sd in stay_details
    ) or (q_rec.get("destination") or "Thailand")

    # Check linked booking_id from duty sheets
    duty_rows = database.get_duty_sheets({"booking_id": quotation_id})
    booking_id = duty_rows[0]["booking_id"] if duty_rows else ""

    return {
        "quotation_id": q_rec["quotation_id"],
        "base_id": q_rec.get("base_id") or q_rec["quotation_id"].split("-R")[0],
        "revision": int(q_rec.get("revision") or 0),
        "quotation_date": q_rec.get("date", ""),
        "status": q_rec.get("status", "Draft"),
        "booking_id": booking_id,
        "client_name": q_rec.get("client_name") or payload.get("client_name") or "Guest",
        "agent_name": q_rec.get("agent_name") or payload.get("agent_name") or "Direct Partner",
        "travel_start_date": q_rec.get("travel_start_date") or payload.get("travel_start_date") or "",
        "return_date": q_rec.get("return_date") or payload.get("return_date") or "",
        "travel_period_display": f"{_fmt_date(q_rec.get('travel_start_date'))} – {_fmt_date(q_rec.get('return_date'))}",
        "total_days": int(q_rec.get("total_days") or totals.get("total_days") or 1),
        "total_nights": int(q_rec.get("total_nights") or totals.get("total_nights") or 0),
        "destination": q_rec.get("destination") or payload.get("destination") or "",
        "destination_summary": dest_summary,
        "stay_details": stay_details,
        "adults": int(q_rec.get("adults") or payload.get("adults") or 0),
        "children": int(q_rec.get("children") or payload.get("children") or 0),
        "infants": int(q_rec.get("infants") or payload.get("infants") or 0),
        "currency": q_rec.get("currency") or payload.get("currency") or "THB",
        "final_selling_price": float(q_rec.get("final_selling_price") or 0.0),
        "total_net_cost": float(q_rec.get("total_net_cost") or 0.0)
    }


def group_services_by_vendor(services):
    """
    Groups extracted quotation services cleanly by vendor_id (or '__UNASSIGNED__').
    Guarantees unrelated vendors are never combined in one group.
    """
    groups = {}
    for svc in (services or []):
        v_id = svc.get("vendor_id") or "__UNASSIGNED__"
        v_name = svc.get("vendor_name") or "Vendor Not Assigned"
        if v_id not in groups:
            groups[v_id] = {
                "vendor_id": "" if v_id == "__UNASSIGNED__" else v_id,
                "vendor_name": v_name,
                "vendor_whatsapp": svc.get("vendor_whatsapp", ""),
                "vendor_email": svc.get("vendor_email", ""),
                "vendor_contact_person": svc.get("vendor_contact_person", ""),
                "is_unassigned": v_id == "__UNASSIGNED__",
                "services": []
            }
        groups[v_id]["services"].append(svc)
    return groups


def format_service_block(svc, index=None):
    """Formats an individual Hotel, Transfer, Sightseeing, or Extra service cleanly for WhatsApp."""
    cat = svc.get("service_category", "Service")
    det = svc.get("details") or {}
    prefix = f"{index}. " if index is not None else "• "

    if cat == "Hotel":
        h_name = det.get("hotel_name") or svc.get("service_name")
        dest = det.get("destination") or svc.get("destination")
        c_in = _fmt_date(det.get("check_in") or svc.get("service_date"), "%d %b %Y")
        c_out = _fmt_date(det.get("check_out") or svc.get("end_date"), "%d %b %Y")
        nts = det.get("nights", 1)
        rcat = det.get("room_category", "Standard")
        rms = det.get("rooms", 1)
        meal = det.get("meal_plan", "Breakfast")
        return (
            f"{prefix}*Hotel Accommodation – {h_name}* ({dest})\n"
            f"   Check-in: {c_in} | Check-out: {c_out} ({nts} {'Night' if nts == 1 else 'Nights'})\n"
            f"   Room Category: {rcat} | Rooms: {rms} | Meal Plan: {meal}"
        )

    if cat == "Transfer":
        route = det.get("route") or svc.get("service_name")
        s_date = _fmt_date(det.get("service_date") or svc.get("service_date"), "%d %b %Y")
        pu = det.get("pickup_location", "")
        dr = det.get("drop_location", "")
        v_type = det.get("vehicle_type", "Vehicle")
        v_qty = det.get("vehicles_required", 1)
        pax = det.get("pax", 0)
        p_time = det.get("pickup_time") or svc.get("start_time") or "TBA"
        s_type = det.get("service_type", "Private")
        veh_line = "Seat-in-Coach (SIC)" if str(s_type).upper() == "SIC" else f"{v_qty} × {v_type} ({s_type})"
        route_detail = f"Pickup: {pu} → Drop: {dr}" if pu and dr else f"Route: {route}"
        return (
            f"{prefix}*Ground Transfer – {route}*\n"
            f"   Date: {s_date} | Pickup Time: {p_time}\n"
            f"   {route_detail}\n"
            f"   Vehicle: {veh_line} | Passengers: {pax}"
        )

    if cat == "Sightseeing":
        a_name = det.get("attraction_name") or svc.get("service_name")
        dest = det.get("destination") or svc.get("destination")
        act_d = _fmt_date(det.get("activity_date") or svc.get("service_date"), "%d %b %Y")
        st_t = det.get("start_time") or svc.get("start_time") or "09:00"
        en_t = det.get("end_time") or svc.get("end_time") or "14:00"
        mode = det.get("pricing_basis", "Per Person – SIC")
        a_q = det.get("adults", 0)
        c_q = det.get("children", 0)
        i_q = det.get("infants", 0)
        v_type = det.get("vehicle_type", "")
        v_qty = int(det.get("vehicle_quantity") or 0)
        veh_info = f" | Vehicle: {v_qty} × {v_type}" if (v_type and v_qty > 0 and "SIC" not in str(mode).upper() and "TICKET ONLY" not in str(mode).upper()) else ""
        return (
            f"{prefix}*Sightseeing – {a_name}* ({dest})\n"
            f"   Date: {act_d} | Timing: {st_t} – {en_t}\n"
            f"   Mode: {mode}{veh_info}\n"
            f"   Pax: {a_q} Adults, {c_q} Children, {i_q} Infants"
        )

    # Extra / Other service
    s_date = _fmt_date(svc.get("service_date"), "%d %b %Y")
    return f"{prefix}*{svc.get('service_name', 'Service')}* ({svc.get('destination', '')}) | Date: {s_date}"


def validate_single_vendor_selection(selected_services):
    """Ensures unrelated vendors are NEVER combined in a single communication."""
    if not selected_services:
        return False, "Please select at least one service."
    vendor_ids = {s.get("vendor_id") or "__UNASSIGNED__" for s in selected_services}
    if "__UNASSIGNED__" in vendor_ids:
        return False, "One or more selected services have 'Vendor Not Assigned'. Please assign a vendor first."
    if len(vendor_ids) > 1:
        return False, "Cannot combine services from multiple unrelated vendors in a single message."
    return True, ""


def generate_vendor_message(template_type, q_ctx, vendor_info, selected_services, extra_params=None):
    """
    Generates one of the 4 official TriptoAsia DMC WhatsApp vendor communication templates:
      1. Availability Enquiry
      2. Booking Confirmation
      3. Rate Negotiation
      4. Reconfirmation Reminder
    Returns (ok: bool, message_text_or_error: str)
    """
    ok, err = validate_single_vendor_selection(selected_services)
    if not ok:
        return False, err

    extra = extra_params or {}
    salutation = "Valued Suppliers"
    q_id = q_ctx["quotation_id"]
    bkg_id = extra.get("booking_id") or q_ctx.get("booking_id") or selected_services[0].get("booking_id") or "PENDING-BKG"
    pax_name = q_ctx["client_name"]
    travel_period = q_ctx["travel_period_display"]
    dest_str = q_ctx["destination_summary"]
    adults = q_ctx["adults"]
    children = q_ctx["children"]
    infants = q_ctx["infants"]
    cur = q_ctx.get("currency", "THB")

    svc_blocks = "\n\n".join(
        format_service_block(s, index=(i + 1 if len(selected_services) > 1 else None))
        for i, s in enumerate(selected_services)
    )

    # TEMPLATE 1 – AVAILABILITY ENQUIRY
    if template_type == "Availability Enquiry":
        msg = (
            f"Hello {salutation},\n\n"
            f"Greetings from TriptoAsia DMC!\n\n"
            f"Please check availability for the following requirements.\n\n"
            f"*TRAVEL PERIOD:* {travel_period}\n"
            f"*DESTINATION:* {dest_str}\n\n"
            f"*SERVICE DETAILS:*\n\n"
            f"{svc_blocks}\n\n"
            f"Passenger Details:\n"
            f"- Adults: {adults}\n"
            f"- Children: {children}\n"
            f"- Infants: {infants}\n\n"
            f"Kindly confirm:\n"
            f"1. Availability.\n"
            f"2. Best B2B net rate.\n"
            f"3. Inclusions and exclusions.\n"
            f"4. Booking conditions.\n"
            f"5. Cancellation policy.\n"
            f"6. Payment terms.\n\n"
            f"Please share your confirmation at the earliest.\n\n"
            f"Regards,\n"
            f"TriptoAsia DMC"
        )
        return True, msg

    # TEMPLATE 2 – BOOKING CONFIRMATION
    if template_type == "Booking Confirmation":
        agreed_cost = extra.get("agreed_vendor_cost")
        if agreed_cost is None:
            agreed_cost = sum(float(s.get("final_agreed_rate") or s.get("current_vendor_cost") or 0.0) for s in selected_services)
        remarks = str(extra.get("remarks") or "Standard DMC B2B service arrangements.").strip()
        msg = (
            f"Hello {salutation},\n\n"
            f"Greetings from TriptoAsia DMC!\n\n"
            f"We would like to confirm the following services.\n\n"
            f"*BOOKING REFERENCE:* {bkg_id}\n"
            f"*TRAVEL PERIOD:* {travel_period}\n\n"
            f"*CONFIRMED SERVICES:*\n\n"
            f"{svc_blocks}\n\n"
            f"Passenger Details:\n"
            f"- Adults: {adults}\n"
            f"- Children: {children}\n"
            f"- Infants: {infants}\n\n"
            f"*Agreed Vendor Cost:* {cur} {float(agreed_cost):,.2f}\n\n"
            f"Special Instructions:\n"
            f"{remarks}\n\n"
            f"Kindly acknowledge and confirm all arrangements.\n\n"
            f"Please share the booking confirmation or voucher.\n\n"
            f"Regards,\n"
            f"TriptoAsia DMC"
        )
        return True, msg

    # TEMPLATE 3 – RATE NEGOTIATION
    if template_type == "Rate Negotiation":
        cur_rate = extra.get("current_rate")
        if cur_rate is None:
            cur_rate = sum(float(s.get("current_vendor_cost") or 0.0) for s in selected_services)
        target_rate = extra.get("target_rate")
        if target_rate is None:
            target_rate = sum(float(s.get("target_rate") or (float(s.get("current_vendor_cost") or 0.0) * 0.9)) for s in selected_services)
        neg_note = str(extra.get("negotiation_remarks") or "").strip()
        note_block = f"\nRemarks: {neg_note}\n" if neg_note else ""
        msg = (
            f"Hello {salutation},\n\n"
            f"Greetings from TriptoAsia DMC!\n\n"
            f"With reference to our requirement, please review the following services.\n\n"
            f"*SERVICE DETAILS:*\n\n"
            f"{svc_blocks}\n\n"
            f"*Current Quoted Vendor Rate:* {cur} {float(cur_rate):,.2f}\n"
            f"*Our Target Rate:* {cur} {float(target_rate):,.2f}\n"
            f"{note_block}\n"
            f"We request you to offer your best possible B2B net pricing considering our expected regular business and long-term association.\n\n"
            f"Kindly review and share your revised offer.\n\n"
            f"Looking forward to your support.\n\n"
            f"Regards,\n"
            f"TriptoAsia DMC"
        )
        return True, msg

    # TEMPLATE 4 – RECONFIRMATION REMINDER
    if template_type == "Reconfirmation Reminder":
        # Individual service date(s)
        svc_dates = list(dict.fromkeys(_fmt_date(s.get("service_date")) for s in selected_services if s.get("service_date")))
        svc_date_display = ", ".join(svc_dates) if svc_dates else travel_period
        msg = (
            f"Hello {salutation},\n\n"
            f"Greetings from TriptoAsia DMC!\n\n"
            f"This is a gentle reminder to reconfirm our upcoming booking.\n\n"
            f"*BOOKING REFERENCE:* {bkg_id}\n"
            f"*SERVICE DATE:* {svc_date_display}\n\n"
            f"*CONFIRMED SERVICES:*\n\n"
            f"{svc_blocks}\n\n"
            f"Please reconfirm:\n"
            f"1. Service availability.\n"
            f"2. Passenger count.\n"
            f"3. Pickup / reporting time.\n"
            f"4. Pickup location.\n"
            f"5. Vehicle / room / activity arrangement.\n"
            f"6. Agreed rate.\n"
            f"7. Special requirements.\n\n"
            f"Kindly confirm that all arrangements are in order.\n\n"
            f"Thank you for your cooperation.\n\n"
            f"Regards,\n"
            f"TriptoAsia DMC"
        )
        return True, msg

    return False, f"Unknown template type: {template_type}"


def build_vendor_whatsapp_link(whatsapp_number, message_text):
    """
    Validates the vendor's international WhatsApp number and builds a click-to-chat URL.
    Returns (ok: bool, url_or_error: str)
    """
    valid, clean_digits, err = database.validate_whatsapp_number(whatsapp_number)
    if not valid:
        return False, err
    encoded = urllib.parse.quote(message_text or "")
    return True, f"https://api.whatsapp.com/send?phone={clean_digits}&text={encoded}"
