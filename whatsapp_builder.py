"""
TRIPTOASIA DMC - WHATSAPP QUOTATION MESSAGE BUILDER
File: whatsapp_builder.py
Generates clean, beautifully formatted WhatsApp text summaries with emojis,
bolding, line items, bank remittance details, and direct WhatsApp click links.
"""

import urllib.parse
from datetime import datetime
import database

def format_date_str(d_val):
    if not d_val:
        return ""
    if isinstance(d_val, str):
        try:
            d = datetime.strptime(d_val, "%Y-%m-%d")
            return d.strftime("%d %b %Y")
        except Exception:
            return d_val
    elif hasattr(d_val, "strftime"):
        return d_val.strftime("%d %b %Y")
    return str(d_val)

def build_whatsapp_message(quote_payload, calc_result, quote_id=None, settings=None, office_snapshot=None):
    """
    Constructs a professional WhatsApp text message for the client/agent.
    Dynamically loads issuing office details and bank coordinates from Master/Settings.
    """
    settings = settings or {}
    q_id = quote_id or quote_payload.get("quotation_id") or "DRAFT-QUOTE"
    client = quote_payload.get("client_name") or "Valued Guest"
    partner = quote_payload.get("agent_name") or "Direct B2B Partner"
    dest = quote_payload.get("destination") or "Thailand"
    
    s_date = format_date_str(quote_payload.get("travel_start_date"))
    e_date = format_date_str(quote_payload.get("return_date"))
    days = calc_result.get("total_days", 1)
    nights = calc_result.get("total_nights", 0)
    
    adults = quote_payload.get("adults", 2)
    children = quote_payload.get("children", 0)
    infants = quote_payload.get("infants", 0)
    total_pax = adults + children + infants
    
    cur = calc_result.get("base_currency", "THB")
    total_price = calc_result.get("final_selling_price", 0.0)
    per_pax = calc_result.get("selling_per_pax", 0.0)
    
    text = "🌴 *TRIPTOASIA DMC • B2B QUOTATION* 🌴\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    text += f"📋 *Quote ID:* {q_id}\n"
    text += f"👤 *Lead Guest:* {client}\n"
    if partner and "Direct" not in partner:
        text += f"🏢 *Partner:* {partner}\n"
    text += f"📍 *Destination:* {dest}\n"
    text += f"📅 *Travel Period:* {s_date} to {e_date} ({days}D / {nights}N)\n"
    
    pax_str = f"{adults} Adults"
    if children > 0:
        pax_str += f", {children} Children"
    if infants > 0:
        pax_str += f", {infants} Infants"
    text += f"👥 *Guests:* {pax_str} (Total: {total_pax})\n\n"
    
    # 1. Hotels
    hotels = calc_result.get("hotels", [])
    if hotels:
        text += "🏨 *HOTEL ACCOMMODATION:*\n"
        for h in hotels:
            h_name = h.get("hotel_name") or "Hotel"
            h_in = format_date_str(h.get("check_in") or quote_payload.get("travel_start_date"))
            h_out = format_date_str(h.get("check_out") or quote_payload.get("return_date"))
            h_rooms = h.get("rooms", 1)
            h_nts = h.get("nights", nights)
            h_meal = h.get("meal_plan", "Breakfast")
            text += f"• *{h_name}*\n"
            text += f"  Dates: {h_in} to {h_out} ({h_nts} Nights, {h_rooms} Rooms, {h_meal})\n"
        text += "\n"
        
    # 2. Transfers
    transfers = calc_result.get("transfers", [])
    if transfers:
        text += "🚗 *TRANSFERS & GROUND TRANSPORT:*\n"
        for t in transfers:
            t_date = format_date_str(t.get("date") or quote_payload.get("travel_start_date"))
            route = t.get("route") or "Airport Transfer"
            stype = t.get("service_type") or "Private"
            veh_cnt = t.get("vehicles_required") or 1
            text += f"• {t_date}: *{route}* ({stype} - {veh_cnt} Veh)\n"
        text += "\n"
        
    # 3. Sightseeing
    sightseeing = calc_result.get("sightseeing", [])
    if sightseeing:
        text += "🎡 *SIGHTSEEING & ATTRACTION TOURS:*\n"
        for s in sightseeing:
            s_date = format_date_str(s.get("date") or quote_payload.get("travel_start_date"))
            tour = s.get("attraction_name") or "Tour"
            basis = s.get("rate_basis") or "Per Person"
            basis_str = "Private Charter" if "VEHICLE" in str(basis).upper() else f"{adults} Adults"
            text += f"• {s_date}: *{tour}* ({basis_str} - Admission/Tour)\n"
        text += "\n"
        
    # 4. Investment Summary
    text += "💰 *QUOTATION INVESTMENT:*\n"
    text += f"• *Per Passenger (Adult/Child):* {cur} {per_pax:,.2f}\n"
    text += f"• *TOTAL PACKAGE PRICE:* *{cur} {total_price:,.2f}*\n\n"
    
    # 5. Dynamic Issuing Office & Bank Details
    if not office_snapshot:
        issuing_off = quote_payload.get("issuing_office", settings.get("DEFAULT_ISSUING_OFFICE", "Thailand Office (Pattaya)"))
        office_snapshot = database.get_document_company_snapshot(issuing_off)
        
    bank = office_snapshot.get("bank", {})
    if bank and bank.get("bank_name") and bank.get("account_number"):
        cntry = bank.get("country", office_snapshot.get("country", "Thailand"))
        text += f"🏦 *Remittance Bank ({cntry}):*\n"
        swift_str = f" | SWIFT: {bank.get('swift_code')}" if bank.get("swift_code") else ""
        ifsc_str = f" | IFSC: {bank.get('ifsc_code')}" if bank.get("ifsc_code") else ""
        text += f"Bank: {bank.get('bank_name')} | A/C: {bank.get('account_number')}{swift_str}{ifsc_str}\n\n"
    elif settings.get("BANK_NAME") and settings.get("ACCOUNT_NO_THB"):
        text += f"🏦 *Remittance Bank:*\n"
        text += f"Bank: {settings.get('BANK_NAME')} | A/C: {settings.get('ACCOUNT_NO_THB')}\n\n"
    
    text += "⚠️ *Terms:* Rates net & confidential, valid for 7 days.\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    
    # Company Footer dynamically from Office Snapshot
    legal_name = office_snapshot.get("legal_name") or office_snapshot.get("office_name") or "TriptoAsia Co., Ltd."
    city = office_snapshot.get("city") or "Pattaya"
    country_name = office_snapshot.get("country_name") or "Thailand"
    phone = office_snapshot.get("whatsapp") or office_snapshot.get("phone") or "+66 66 113 6121"
    email = office_snapshot.get("email") or "sales.triptoasia@gmail.com"
    
    text += f"*{legal_name} • {city}, {country_name}*\n"
    text += f"📞 Hotline / WhatsApp: {phone} | ✉️ {email}"
    
    return text
    
    return text

def get_whatsapp_web_url(message_text, phone_number=""):
    """
    Returns live web URL to open WhatsApp with pre-filled message.
    """
    encoded = urllib.parse.quote(message_text)
    if phone_number:
        clean_phone = "".join(ch for ch in str(phone_number) if ch.isdigit())
        return f"https://api.whatsapp.com/send?phone={clean_phone}&text={encoded}"
    return f"https://api.whatsapp.com/send?text={encoded}"
