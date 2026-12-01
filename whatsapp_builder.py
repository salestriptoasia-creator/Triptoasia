"""
TRIPTOASIA DMC - WHATSAPP QUOTATION MESSAGE BUILDER
File: whatsapp_builder.py
Generates clean, dynamic WhatsApp quotation summaries with destination-wise night
distribution, accurate destination sequence, vehicle details, dynamic sightseeing
descriptions (SIC / Private / Combined / Ticket Only), and remittance details.
"""

import urllib.parse
from datetime import datetime
import database
import models


def format_date_str(d_val, fmt="%d %b %Y"):
    if not d_val:
        return ""
    if isinstance(d_val, str):
        clean_str = d_val.split("T")[0].split()[0].strip()
        for parse_fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(clean_str, parse_fmt).strftime(fmt)
            except Exception:
                pass
        return d_val
    elif hasattr(d_val, "strftime"):
        return d_val.strftime(fmt)
    return str(d_val)


def build_whatsapp_message(quote_payload, calc_result, quote_id=None, settings=None, office_snapshot=None):
    """
    Constructs a dynamic, professional WhatsApp quotation message from saved/live quotation data.
    - Follows exact destination_sequence (no hardcoded destinations).
    - Displays destination-wise nights, hotels, room categories, check-in/out dates.
    - Displays accurate vehicle details for transfers and combined/private sightseeing.
    - Uses dynamic service descriptions (never hardcodes 'Private Charter').
    """
    settings = settings or {}
    quote_payload = quote_payload or {}
    calc_result = calc_result or {}

    q_id = quote_id or quote_payload.get("quotation_id") or "DRAFT-QUOTE"
    client = quote_payload.get("client_name") or "Valued Guest"
    partner = quote_payload.get("agent_name") or "Direct B2B Partner"

    s_date = format_date_str(quote_payload.get("travel_start_date"), "%d %B %Y")
    e_date = format_date_str(quote_payload.get("return_date"), "%d %B %Y")
    days = calc_result.get("total_days", 1)
    nights = calc_result.get("total_nights", 0)

    adults = int(quote_payload.get("adults", 2) or 0)
    children = int(quote_payload.get("children", 0) or 0)
    infants = int(quote_payload.get("infants", 0) or 0)
    total_pax = adults + children + infants

    cur = calc_result.get("base_currency") or quote_payload.get("currency") or "THB"
    total_price = float(calc_result.get("final_selling_price", 0.0) or 0.0)
    per_pax = float(calc_result.get("selling_per_pax", 0.0) or 0.0)

    # Build ordered destination-wise stay details
    hotels_list = calc_result.get("hotels") or quote_payload.get("hotels") or []
    dests_list = quote_payload.get("destinations") or []
    stay_details = models.build_destination_stay_details(
        dests_list,
        hotels=hotels_list,
        start_date=quote_payload.get("travel_start_date"),
        return_date=quote_payload.get("return_date"),
        fallback_destination=quote_payload.get("destination")
    )

    dest_names = [sd["destination"] for sd in stay_details if sd.get("destination")]
    dest_header = " & ".join(dict.fromkeys(dest_names)) if dest_names else (quote_payload.get("destination") or "Tour Package")

    text = f"🌴 *TRIPTOASIA DMC – {dest_header.upper()} TOUR* 🌴\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    text += f"📋 *Quote ID:* {q_id}\n"
    text += f"👤 *Passenger:* {client}\n"
    if partner and "Direct" not in partner:
        text += f"🏢 *Partner:* {partner}\n"
    text += f"📅 *Travel:* {s_date} – {e_date}\n"
    text += f"🌙 *Duration:* {nights} Nights / {days} Days\n"

    pax_str = f"{adults} Adults"
    if children > 0:
        pax_str += f", {children} Children"
    if infants > 0:
        pax_str += f", {infants} Infants"
    text += f"👥 *Guests:* {pax_str} (Total: {total_pax})\n\n"

    # 1. Destination-Wise Stay & Hotel Details (in exact destination_sequence order)
    if stay_details:
        text += "🏨 *DESTINATION & HOTEL DETAILS*\n"
        for idx, sd in enumerate(stay_details, start=1):
            d_city = sd.get("destination") or "Destination"
            d_nts = int(sd.get("nights") or 1)
            nt_lbl = "Night" if d_nts == 1 else "Nights"
            h_name = sd.get("hotel_name") or "Hotel TBA"
            r_cat = sd.get("room_category") or "Standard"
            rooms = int(sd.get("rooms") or 1)
            meal = sd.get("meal_plan") or "Breakfast"
            c_in = format_date_str(sd.get("check_in"), "%d %b %Y")
            c_out = format_date_str(sd.get("check_out"), "%d %b %Y")
            text += f"{idx}. *{d_city} – {d_nts} {nt_lbl}*\n"
            text += f"   Hotel: {h_name}\n"
            text += f"   Room Category: {r_cat} ({rooms} {'Room' if rooms == 1 else 'Rooms'}, {meal})\n"
            if c_in and c_out:
                text += f"   Check-in: {c_in} | Check-out: {c_out}\n"
        text += "\n"

    # 2. Ground Transportation
    transfers = calc_result.get("transfers") or quote_payload.get("transfers") or []
    if transfers:
        text += "🚐 *TRANSPORTATION*\n"
        for t in transfers:
            t_date = format_date_str(t.get("date") or quote_payload.get("travel_start_date"), "%d %b")
            route = t.get("route") or "Transfer"
            stype = str(t.get("service_type") or "Private").strip()
            veh_type = t.get("vehicle_type") or t.get("vehicle_category") or ""
            veh_cnt = int(t.get("vehicles_required") or 1)
            if stype.upper() == "SIC":
                veh_display = "Seat-in-Coach Transfer"
            elif veh_type:
                veh_display = f"{veh_cnt} × {veh_type}" if veh_cnt > 1 else veh_type
            else:
                veh_display = f"{stype} Vehicle"
            date_prefix = f"{t_date}: " if t_date else ""
            text += f"- {date_prefix}{route} – {veh_display}\n"
        text += "\n"

    # 3. Sightseeing Attractions & Tours
    sightseeing = calc_result.get("sightseeing") or quote_payload.get("sightseeing") or []
    if sightseeing:
        text += "🎡 *SIGHTSEEING*\n"
        for s in sightseeing:
            s_date = format_date_str(s.get("activity_date") or s.get("date") or quote_payload.get("travel_start_date"), "%d %b")
            tour = s.get("attraction_name") or "Tour"
            s_city = s.get("destination") or ""
            st_t = str(s.get("start_time") or "").strip()
            en_t = str(s.get("end_time") or "").strip()
            time_str = f" ({st_t}–{en_t})" if st_t and en_t else ""

            mode = models.normalize_pricing_basis(
                s.get("pricing_basis") or s.get("rate_basis"),
                vehicle_rate=s.get("vehicle_rate", 0),
                adult_rate=s.get("adult_rate", 0)
            )
            svc_desc = s.get("service_description") or models.generate_service_description(
                mode,
                vehicle_category=s.get("vehicle_category", ""),
                vehicle_name=s.get("vehicle_type", "")
            )
            v_qty = int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0)
            v_name = s.get("vehicle_type") or s.get("vehicle_category") or ""

            if mode == "Per Person – SIC":
                mode_tag = "SIC (Seat-in-Coach Transfer)"
            elif mode == "Ticket Only":
                mode_tag = svc_desc
            elif mode == "Combined Pricing":
                qty_txt = f", {v_qty} {'Vehicle' if v_qty == 1 else 'Vehicles'}" if v_qty > 0 else ""
                veh_txt = v_name if v_name else "Vehicle"
                mode_tag = f"{svc_desc} ({veh_txt}{qty_txt})" if veh_txt.lower() not in svc_desc.lower() else f"{svc_desc}{qty_txt}"
            else:
                qty_txt = f" ({v_qty} × {v_name})" if v_qty > 1 and v_name else (f" ({v_name})" if v_name and v_name.lower() not in svc_desc.lower() else "")
                mode_tag = f"{svc_desc}{qty_txt}"

            city_prefix = f"[{s_city}] " if s_city else ""
            date_prefix = f"{s_date}: " if s_date else ""
            text += f"- {date_prefix}{city_prefix}{tour}{time_str} – {mode_tag}\n"
        text += "\n"

    # 4. Extra Services (if any)
    extras = calc_result.get("extra_services") or quote_payload.get("extra_services") or []
    if extras:
        text += "✨ *ADDITIONAL SERVICES*\n"
        for ex in extras:
            text += f"- {ex.get('service_name', 'Service')} (Qty: {ex.get('qty', 1)})\n"
        text += "\n"

    # 5. Package Price
    text += "💰 *PACKAGE PRICE*\n"
    text += f"• Per Passenger: {cur} {per_pax:,.2f}\n"
    text += f"• *Total: {cur} {total_price:,.2f}*\n\n"

    # 6. Dynamic Issuing Office & Bank Details
    if not office_snapshot:
        issuing_off = quote_payload.get("issuing_office", settings.get("DEFAULT_ISSUING_OFFICE", "Thailand Office (Pattaya)"))
        office_snapshot = database.get_document_company_snapshot(issuing_off)

    bank = office_snapshot.get("bank", {}) if isinstance(office_snapshot, dict) else {}
    if bank and bank.get("bank_name") and bank.get("account_number"):
        cntry = bank.get("country", office_snapshot.get("country", "Thailand"))
        text += f"🏦 *Remittance Bank ({cntry}):*\n"
        swift_str = f" | SWIFT: {bank.get('swift_code')}" if bank.get("swift_code") else ""
        ifsc_str = f" | IFSC: {bank.get('ifsc_code')}" if bank.get("ifsc_code") else ""
        text += f"Bank: {bank.get('bank_name')} | A/C: {bank.get('account_number')}{swift_str}{ifsc_str}\n\n"
    elif settings.get("BANK_NAME") and settings.get("ACCOUNT_NO_THB"):
        text += "🏦 *Remittance Bank:*\n"
        text += f"Bank: {settings.get('BANK_NAME')} | A/C: {settings.get('ACCOUNT_NO_THB')}\n\n"

    text += "⚠️ *Terms:* Rates net & confidential, valid for 7 days.\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"

    legal_name = (office_snapshot or {}).get("legal_name") or (office_snapshot or {}).get("office_name") or "TriptoAsia Co., Ltd."
    city = (office_snapshot or {}).get("city") or "Pattaya"
    country_name = (office_snapshot or {}).get("country_name") or "Thailand"
    phone = (office_snapshot or {}).get("whatsapp") or (office_snapshot or {}).get("phone") or "+66 66 113 6121"
    email = (office_snapshot or {}).get("email") or "sales.triptoasia@gmail.com"

    text += f"*{legal_name} • {city}, {country_name}*\n"
    text += f"📞 Hotline / WhatsApp: {phone} | ✉️ {email}"

    return text


def get_whatsapp_web_url(message_text, phone_number=""):
    """Returns live web URL to open WhatsApp with pre-filled message."""
    encoded = urllib.parse.quote(message_text)
    if phone_number:
        clean_phone = "".join(ch for ch in str(phone_number) if ch.isdigit())
        return f"https://api.whatsapp.com/send?phone={clean_phone}&text={encoded}"
    return f"https://api.whatsapp.com/send?text={encoded}"
