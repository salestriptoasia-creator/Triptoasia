"""
TRIPTOASIA DMC - BRANDED PDF QUOTATION GENERATOR
File: pdf_generator.py
Generates professional, print-ready B2B quotation documents as PDF bytes and HTML preview.
"""

import io
import os
import base64
import re
from datetime import datetime
from xhtml2pdf import pisa
import models

LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "logo.png")

def get_logo_base64():
    if os.path.exists(LOGO_PATH):
        try:
            with open(LOGO_PATH, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            return ""
    return ""

def format_date_str(d_val):
    if not d_val:
        return ""
    if isinstance(d_val, str):
        # Handle ISO dates, standard YYYY-MM-DD, DD-MM-YYYY
        clean_str = d_val.split("T")[0].strip()
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(clean_str, fmt).strftime("%d %b %Y")
            except Exception:
                pass
        # Handle JavaScript format: "Thu Dec 03 2026 00:00:00 GMT+0530 (India Standard Time)"
        try:
            import re
            m = re.search(r'([A-Za-z]{3})\s+(\d{1,2})\s+(\d{4})', d_val)
            if m:
                month, day, year = m.groups()
                d = datetime.strptime(f"{day} {month} {year}", "%d %b %Y")
                return d.strftime("%d %b %Y")
        except Exception:
            pass
        return clean_str
    elif hasattr(d_val, "strftime"):
        return d_val.strftime("%d %b %Y")
    return str(d_val)

def generate_quotation_html(quote_payload, calc_result, quote_id=None, settings=None, company_snapshot=None):
    """
    Renders clean, branded HTML quotation report supporting dynamic issuing offices
    (India Office vs Thailand Office) with statutory registration and banking snapshots.
    """
    settings = settings or {}
    snapshot = company_snapshot or quote_payload.get("company_snapshot") or {}
    
    # Resolve issuing office details
    country = snapshot.get("country") or ("India" if "India" in str(quote_payload.get("issuing_office", "")) else "Thailand")
    
    if country == "India":
        office_title = snapshot.get("office_name", "TRIPTOASIA – INDIA OFFICE")
        legal_name = snapshot.get("legal_name", "TriptoAsia Holidays Private Limited")
        brand_sub = "B2B Travel Partner & India Regional Office"
        addr = snapshot.get("address", "626, RK Empire, Near Mavdi Circle, 150 Feet Ring Road, Rajkot, Gujarat 360004, India")
        phone = snapshot.get("phone", "+91 8090004676")
        email = snapshot.get("email", "sales.triptoasia@gmail.com")
        
        # Statutory
        pan = snapshot.get("statutory", {}).get("PAN", "AAACT1234P")
        gstin = snapshot.get("statutory", {}).get("GSTIN", "24AAACT1234P1Z5")
        stat_line = f"PAN: {pan} &bull; GSTIN: {gstin} (Gujarat)"
        
        # Bank
        bank_info = snapshot.get("bank", {})
        bank_name = bank_info.get("bank_name", settings.get("BANK_NAME", ""))
        acc_name = bank_info.get("account_holder", legal_name)
        acc_no = bank_info.get("account_number", "")
        ifsc = bank_info.get("ifsc_code", "")
        swift = bank_info.get("swift_code", "")
        upi = bank_info.get("upi_id", "")
        bank_currency = bank_info.get("currency", "INR")
        wire_parts = []
        if ifsc: wire_parts.append(f"IFSC: <b>{ifsc}</b>")
        if upi: wire_parts.append(f"UPI ID: <b>{upi}</b>")
        wire_note = (" &bull; ".join(wire_parts) + " &bull; NEFT/RTGS Settlement") if wire_parts else "NEFT / RTGS Settlement"
    else:
        office_title = snapshot.get("office_name", "TRIPTOASIA CO., LTD. (PATTAYA)")
        legal_name = snapshot.get("legal_name", "TriptoAsia Co., Ltd.")
        brand_sub = "B2B Destination Management Company &bull; Thailand Inbound Specialist"
        addr = snapshot.get("address", "98, Pattaya Sai Song Soi 17, Bang Lamung, Chonburi, Thailand-20150")
        phone = snapshot.get("phone", "+66 66 113 6121")
        email = snapshot.get("email", "sales.triptoasia@gmail.com")
        
        # Statutory
        tax_id = snapshot.get("statutory", {}).get("Tax Identification Number", "0105566012345")
        tat_lic = snapshot.get("statutory", {}).get("TAT Tourism Licence", "11/12345")
        stat_line = f"Revenue Dept Tax ID: {tax_id} &bull; TAT Licence: {tat_lic} (Active)"
        
        # Bank
        bank_info = snapshot.get("bank", {})
        bank_name = bank_info.get("bank_name", settings.get("BANK_NAME", ""))
        acc_name = bank_info.get("account_holder", settings.get("ACCOUNT_NAME", legal_name))
        acc_no = bank_info.get("account_number", settings.get("ACCOUNT_NO_THB", ""))
        swift = bank_info.get("swift_code", settings.get("SWIFT_CODE", ""))
        bank_currency = bank_info.get("currency", "THB")
        wire_note = bank_info.get("international_transfer_details", f"SWIFT: {swift}" if swift else "")

    q_id = quote_id or quote_payload.get("quotation_id") or "QTN-2026-DRAFT"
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
    
    today_str = datetime.now().strftime("%d %b %Y")
    logo_b64 = get_logo_base64()
    
    # Build Destination-Wise Stay Details in exact destination_sequence order
    hotels_list = calc_result.get("hotels") or quote_payload.get("hotels") or []
    stay_details = models.build_destination_stay_details(
        quote_payload.get("destinations") or [],
        hotels=hotels_list,
        start_date=quote_payload.get("travel_start_date"),
        return_date=quote_payload.get("return_date"),
        fallback_destination=quote_payload.get("destination")
    )

    # Refresh header destination summary from ordered destinations
    if stay_details:
        dest = " → ".join(
            f"{sd['destination']} ({sd['nights']}N)" for sd in stay_details if sd.get("destination")
        )

    # 1. Destination-Wise Hotels & Stay Details HTML (ALL destinations in sequence)
    hotels_rows = ""
    for sd in stay_details:
        d_seq = sd.get("destination_sequence", "")
        d_city = sd.get("destination", "")
        h_name = sd.get("hotel_name", "Hotel")
        h_in = format_date_str(sd.get("check_in") or quote_payload.get("travel_start_date"))
        h_out = format_date_str(sd.get("check_out") or quote_payload.get("return_date"))
        rooms = sd.get("rooms", 1)
        h_nts = sd.get("nights", nights)
        meal = sd.get("meal_plan", "Breakfast")
        cat = sd.get("room_category", "Standard")
        hotels_rows += f"""
        <tr>
            <td style="font-weight: bold; color: #0b3c5d;">{d_seq}. {d_city} ({h_nts} Nts)</td>
            <td style="font-weight: bold;">{h_name}</td>
            <td>{h_in}</td>
            <td>{h_out}</td>
            <td>{rooms} {'Rm' if rooms == 1 else 'Rms'}</td>
            <td>{cat}</td>
            <td>{meal}</td>
        </tr>
        """

    # 2. Transfers HTML
    transfers_rows = ""
    for t in (calc_result.get("transfers") or quote_payload.get("transfers") or []):
        t_date = format_date_str(t.get("date") or quote_payload.get("travel_start_date"))
        route = t.get("route", "Transfer")
        stype = t.get("service_type", "Private")
        veh_name = "Seat-in-Coach" if str(stype).strip().upper() == "SIC" else (t.get("vehicle_type") or t.get("vehicle_category") or "Assigned Vehicle")
        veh_cnt = t.get("vehicles_required", 1)
        transfers_rows += f"""
        <tr>
            <td>{t_date}</td>
            <td style="font-weight: bold;">{route}</td>
            <td>{stype}</td>
            <td>{veh_name}</td>
            <td>{veh_cnt} Veh</td>
        </tr>
        """

    # 3. Sightseeing HTML (Dynamic Service Description + Vehicle Details, never hardcoded Private Charter)
    sightseeing_rows = ""
    for s in (calc_result.get("sightseeing") or quote_payload.get("sightseeing") or []):
        s_date = format_date_str(s.get("activity_date") or s.get("date") or quote_payload.get("travel_start_date"))
        st_t = str(s.get("start_time") or "").strip()
        en_t = str(s.get("end_time") or "").strip()
        time_html = f"<br><span style='color:#64748b;font-size:8.5px;'>{st_t}–{en_t}</span>" if st_t and en_t else ""
        s_city = s.get("destination") or ""
        tour = s.get("attraction_name", "Tour")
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
        v_type = s.get("vehicle_type") or s.get("vehicle_category") or ""
        v_qty = int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0)
        a_q = int(s.get("adult_qty", adults) or 0)
        c_q = int(s.get("child_qty", children) or 0)
        i_q = int(s.get("infant_qty", infants) or 0)

        if mode == "Per Person – SIC":
            detail_note = f"SIC • {a_q}A" + (f", {c_q}C" if c_q else "") + (f", {i_q}I" if i_q else "")
        elif mode == "Ticket Only":
            detail_note = f"Tickets Only • {a_q}A" + (f", {c_q}C" if c_q else "") + (f", {i_q}I" if i_q else "")
        elif mode == "Combined Pricing":
            pax_part = f"{a_q}A" + (f"+{c_q}C" if c_q else "")
            veh_part = f"{v_qty} × {v_type}" if v_type and v_qty > 0 else (v_type or "Vehicle")
            detail_note = f"{pax_part} Tickets + {veh_part}"
        else:
            detail_note = f"{v_qty} × {v_type}" if v_type and v_qty > 0 else (v_type or "Private Vehicle")

        sightseeing_rows += f"""
        <tr>
            <td>{s_date}{time_html}</td>
            <td>{s_city}</td>
            <td style="font-weight: bold;">{tour}</td>
            <td>{mode}<br><span style="color:#475569;font-size:8.5px;">{svc_desc}</span></td>
            <td>{detail_note}</td>
        </tr>
        """

    # 4. Extra Services HTML
    extras_rows = ""
    for ex in calc_result.get("extra_services", []):
        e_name = ex.get("service_name", "Service")
        e_cat = ex.get("category", "General")
        e_qty = ex.get("qty", 1)
        extras_rows += f"""
        <tr>
            <td style="font-weight: bold;">{e_name}</td>
            <td>{e_cat}</td>
            <td>{e_qty}</td>
        </tr>
        """

    # 5. Day-Wise Itinerary HTML (follows destination_sequence)
    itin_days = quote_payload.get("itinerary_days") or models.generate_day_wise_itinerary(
        destination=quote_payload.get("destination", ""),
        start_date=quote_payload.get("travel_start_date"),
        return_date=quote_payload.get("return_date"),
        hotels=hotels_list,
        transfers=calc_result.get("transfers") or quote_payload.get("transfers") or [],
        sightseeing=calc_result.get("sightseeing") or quote_payload.get("sightseeing") or [],
        destinations_list=quote_payload.get("destinations") or []
    )
    itinerary_rows = ""
    for day in itin_days:
        d_num = day.get("day_number", "")
        d_date = format_date_str(day.get("date", ""))
        d_title = day.get("title", "")
        d_desc = day.get("description", "")
        d_over = day.get("overnight", "")
        over_html = f"<div style='color:#0b3c5d;font-size:8.5px;margin-top:2px;'><i>{d_over}</i></div>" if d_over else ""
        itinerary_rows += f"""
        <tr>
            <td style="font-weight: bold; width: 22%;">Day {d_num} ({d_date})</td>
            <td style="width: 78%;">
                <div style="font-weight: bold; color: #0b3c5d;">{d_title}</div>
                <div style="color: #475569; font-size: 9.5px; margin-top: 2px;">{d_desc}</div>
                {over_html}
            </td>
        </tr>
        """

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>TriptoAsia DMC Quotation - {q_id}</title>
        <style>
            @page {{
                size: A4 portrait;
                margin: 1.2cm;
            }}
            body {{
                font-family: Helvetica, Arial, sans-serif;
                color: #1e293b;
                font-size: 11px;
                line-height: 1.4;
                margin: 0;
                padding: 0;
            }}
            .header-table {{
                width: 100%;
                border-bottom: 3px solid #0b3c5d;
                padding-bottom: 12px;
                margin-bottom: 15px;
            }}
            .brand-title {{
                color: #0b3c5d;
                font-size: 24px;
                font-weight: bold;
                letter-spacing: 0.5px;
            }}
            .brand-sub {{
                color: #d9b310;
                font-size: 11px;
                font-weight: bold;
                text-transform: uppercase;
                margin-top: 2px;
            }}
            .meta-box {{
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 10px;
                margin-bottom: 15px;
                width: 100%;
            }}
            .meta-table {{
                width: 100%;
                font-size: 10.5px;
            }}
            .meta-table td {{
                padding: 3px 6px;
            }}
            .meta-label {{
                color: #64748b;
                font-weight: bold;
                width: 15%;
            }}
            .meta-val {{
                color: #0b3c5d;
                font-weight: bold;
                width: 35%;
            }}
            .sec-title {{
                color: #0b3c5d;
                font-size: 12px;
                font-weight: bold;
                border-bottom: 1.5px solid #0b3c5d;
                padding-bottom: 4px;
                margin-top: 14px;
                margin-bottom: 6px;
                text-transform: uppercase;
            }}
            table.data-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 10px;
                font-size: 10px;
            }}
            table.data-table th {{
                background-color: #f1f5f9;
                color: #334155;
                font-weight: bold;
                text-align: left;
                padding: 6px 8px;
                border-bottom: 1px solid #cbd5e1;
            }}
            table.data-table td {{
                padding: 5px 8px;
                border-bottom: 1px solid #f1f5f9;
                vertical-align: middle;
            }}
            .investment-table {{
                width: 100%;
                margin-top: 15px;
                border-collapse: collapse;
            }}
            .bank-box {{
                background-color: #f0fdf4;
                border: 1px solid #bbf7d0;
                border-radius: 6px;
                padding: 10px;
                font-size: 9.5px;
                color: #166534;
            }}
            .price-box {{
                background-color: #0b3c5d;
                color: #ffffff;
                border-radius: 6px;
                padding: 12px;
                text-align: right;
            }}
            .price-total {{
                font-size: 20px;
                font-weight: bold;
                color: #fde047;
                margin-top: 4px;
            }}
            .terms-box {{
                font-size: 8.5px;
                color: #64748b;
                margin-top: 15px;
                border-top: 1px solid #e2e8f0;
                padding-top: 8px;
                line-height: 1.3;
            }}
        </style>
    </head>
    <body>

        <!-- Header -->
        <table class="header-table">
            <tr>
                <td width="60%" style="vertical-align: middle;">
                    {f'<img src="data:image/png;base64,{logo_b64}" style="max-height: 44px; max-width: 220px; margin-bottom: 4px;" /><br>' if logo_b64 else f'<div class="brand-title">{office_title}</div>'}
                    <div class="brand-sub">{brand_sub}</div>
                    <div style="font-size: 9px; color: #475569; margin-top: 3px; line-height: 1.3;">
                        {addr}<br>
                        Tel: {phone} &bull; Email: {email}<br>
                        <b>{stat_line}</b>
                    </div>
                </td>
                <td width="40%" style="text-align: right; vertical-align: middle;">
                    <div style="font-size: 16px; font-weight: bold; color: #0b3c5d;">B2B QUOTATION</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Date: {today_str}</div>
                    <div style="font-size: 12px; font-weight: bold; color: #16a34a; margin-top: 3px;">{q_id}</div>
                    <div style="font-size: 9px; color: #d97706; font-weight: bold; margin-top: 2px;">Issuing Entity: {legal_name}</div>
                </td>
            </tr>
        </table>

        <!-- Meta Info -->
        <div class="meta-box">
            <table class="meta-table">
                <tr>
                    <td class="meta-label">Client / Lead:</td>
                    <td class="meta-val">{client}</td>
                    <td class="meta-label">B2B Partner:</td>
                    <td class="meta-val">{partner}</td>
                </tr>
                <tr>
                    <td class="meta-label">Destination:</td>
                    <td class="meta-val">{dest}</td>
                    <td class="meta-label">Travel Period:</td>
                    <td class="meta-val">{s_date} to {e_date} ({days}D / {nights}N)</td>
                </tr>
                <tr>
                    <td class="meta-label">Guest Count:</td>
                    <td class="meta-val">{adults} Adults, {children} Children, {infants} Infants ({total_pax} Total)</td>
                    <td class="meta-label">Base Currency:</td>
                    <td class="meta-val">{cur}</td>
                </tr>
            </table>
        </div>

        <!-- 1. Destination-Wise Stay & Accommodations -->
        <div class="sec-title">1. Destination-Wise Stay & Hotel Accommodations</div>
        <table class="data-table">
            <thead>
                <tr>
                    <th style="width: 19%;">Destination / Nights</th>
                    <th style="width: 25%;">Hotel Name</th>
                    <th style="width: 12%;">Check-In</th>
                    <th style="width: 12%;">Check-Out</th>
                    <th style="width: 8%;">Rooms</th>
                    <th style="width: 12%;">Category</th>
                    <th style="width: 12%;">Meal Plan</th>
                </tr>
            </thead>
            <tbody>
                {hotels_rows if hotels_rows else "<tr><td colspan='7' style='text-align:center;color:#94a3b8;'>No hotel accommodations added.</td></tr>"}
            </tbody>
        </table>

        <!-- 2. Transfers -->
        <div class="sec-title">2. Ground Transportation & Transfers</div>
        <table class="data-table">
            <thead>
                <tr>
                    <th style="width: 15%;">Date</th>
                    <th style="width: 40%;">Route / Transfer Service</th>
                    <th style="width: 15%;">Service Type</th>
                    <th style="width: 20%;">Vehicle Type</th>
                    <th style="width: 10%;">Count</th>
                </tr>
            </thead>
            <tbody>
                {transfers_rows if transfers_rows else "<tr><td colspan='5' style='text-align:center;color:#94a3b8;'>No transfers added.</td></tr>"}
            </tbody>
        </table>

        <!-- 3. Sightseeing -->
        <div class="sec-title">3. Sightseeing Attractions & Tours</div>
        <table class="data-table">
            <thead>
                <tr>
                    <th style="width: 16%;">Date & Time</th>
                    <th style="width: 12%;">Destination</th>
                    <th style="width: 26%;">Attraction / Tour Name</th>
                    <th style="width: 24%;">Pricing Mode & Service</th>
                    <th style="width: 22%;">Vehicle / Pax Details</th>
                </tr>
            </thead>
            <tbody>
                {sightseeing_rows if sightseeing_rows else "<tr><td colspan='5' style='text-align:center;color:#94a3b8;'>No sightseeing tours added.</td></tr>"}
            </tbody>
        </table>

        <!-- 4. Day-Wise Program Schedule -->
        {f'''
        <div class="sec-title">4. Day-Wise Tour Itinerary & Program</div>
        <table class="data-table">
            <tbody>
                {itinerary_rows}
            </tbody>
        </table>
        ''' if itinerary_rows else ''}

        <!-- Investment & Bank -->
        <table class="investment-table">
            <tr>
                <td style="width: 52%; vertical-align: top; padding-right: 12px;">
                    <div class="bank-box">
                        {f'''
                        <div style="font-weight: bold; margin-bottom: 4px; font-size: 10.5px;">Official Remittance Bank Details ({bank_currency}):</div>
                        <div>Bank Name: <b>{bank_name}</b></div>
                        <div>Account Name: <b>{acc_name}</b></div>
                        <div>Account No ({bank_currency}): <b>{acc_no}</b></div>
                        <div>{wire_note}</div>
                        <div style="margin-top: 4px; font-size: 8.5px; color: #15803d;">Issuing Jurisdiction: <b>{country} Office</b> &bull; Authorized B2B Settlement</div>
                        ''' if bank_name and acc_no else f'''
                        <div style="font-weight: bold; margin-bottom: 4px; font-size: 10.5px;">Official Remittance Bank Details:</div>
                        <div style="color: #64748b; font-style: italic; margin-top: 4px;">Bank coordinates and settlement details will be provided on the official proforma invoice upon booking confirmation.</div>
                        <div style="margin-top: 6px; font-size: 8.5px; color: #15803d;">Issuing Jurisdiction: <b>{country} Office</b> &bull; Authorized B2B Settlement</div>
                        '''}
                    </div>
                </td>
                <td style="width: 48%; vertical-align: top;">
                    <div class="price-box">
                        <div style="font-size: 10px; color: #93c5fd; text-transform: uppercase;">Quotation Investment Summary</div>
                        <div style="font-size: 12px; margin-top: 4px;">Per Passenger Investment: <b>{cur} {per_pax:,.2f}</b></div>
                        <div class="price-total">{cur} {total_price:,.2f}</div>
                        <div style="font-size: 9px; color: #cbd5e1; margin-top: 2px;">Total Selling Price (Inclusive of all services & taxes)</div>
                    </div>
                </td>
            </tr>
        </table>

        <!-- Terms -->
        <div class="terms-box">
            <b>Terms & Conditions:</b><br>
            &bull; Rates are net, confidential B2B trade prices, valid for 7 days from quotation date.<br>
            &bull; Standard hotel check-in time: 14:00 hrs | Check-out time: 12:00 hrs noon.<br>
            &bull; Private transfers include air-conditioned vehicle, fuel, highway tolls, and professional driver.<br>
            &bull; Cancellation Policy: 100% cancellation charge applies within 7 days prior to arrival. 50% charge applies within 14 days.<br>
            &bull; Strictly confidential B2B trade document issued by {legal_name}
        </div>

    </body>
    </html>
    """
    return html

def generate_quotation_pdf(quote_payload, calc_result, quote_id=None, settings=None, company_snapshot=None):
    """
    Generates PDF bytes from quote data.
    """
    html_content = generate_quotation_html(quote_payload, calc_result, quote_id, settings, company_snapshot)
    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_content, dest=pdf_buffer)
    if pisa_status.err:
        raise RuntimeError("PDF generation encountered an error.")
    return pdf_buffer.getvalue()


def generate_duty_sheet_html(duty_rows, title="OPERATIONS DUTY SHEET & VENDOR SCHEDULE", filter_summary=""):
    """Generates a clean, print-ready HTML duty sheet for operations staff."""
    today_str = datetime.now().strftime("%d %b %Y %H:%M")
    rows_html = ""
    for r in (duty_rows or []):
        pax_txt = f"{r.get('adults', 0)}A"
        if r.get("children"):
            pax_txt += f"+{r.get('children')}C"
        if r.get("infants"):
            pax_txt += f"+{r.get('infants')}I"
        veh_txt = f"{r.get('vehicle_quantity', 0)}x {r.get('vehicle_type', '')}" if r.get("vehicle_type") else "-"
        time_txt = f"{r.get('pickup_time', '')}" + (f"–{r.get('end_time')}" if r.get("end_time") else "")
        rows_html += f"""
        <tr>
            <td><b>{r.get('duty_sheet_id', '')}</b><br><span style="color:#64748b;font-size:8px;">{r.get('booking_id', '')}</span></td>
            <td>{format_date_str(r.get('travel_date'))}<br><span style="color:#0b3c5d;font-size:8px;">{time_txt}</span></td>
            <td>{r.get('destination', '')}</td>
            <td><b>{r.get('passenger_name', '')}</b><br><span style="color:#64748b;font-size:8px;">{pax_txt}</span></td>
            <td><b>{r.get('service_category', '')}</b><br>{r.get('activity_attraction', '') or r.get('hotel_name', '')}</td>
            <td>{r.get('pickup_location', '')} &rarr; {r.get('drop_location', '')}</td>
            <td>{veh_txt}</td>
            <td><b>{r.get('vendor_name', '')}</b><br><span style="color:#64748b;font-size:8px;">{r.get('vendor_contact', '')}</span></td>
            <td>{r.get('booking_status', '')}<br><span style="color:#0b3c5d;font-size:8px;">{r.get('vendor_confirmation_status', '')}</span></td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title}</title>
        <style>
            @page {{ size: A4 landscape; margin: 1cm; }}
            body {{ font-family: Helvetica, Arial, sans-serif; color: #1e293b; font-size: 9px; }}
            h1 {{ color: #0b3c5d; font-size: 16px; margin-bottom: 2px; }}
            .sub {{ color: #64748b; font-size: 9px; margin-bottom: 10px; }}
            table {{ width: 100%; border-collapse: collapse; }}
            th {{ background-color: #0b3c5d; color: #ffffff; text-align: left; padding: 5px; font-size: 8.5px; }}
            td {{ padding: 5px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }}
        </style>
    </head>
    <body>
        <h1>TRIPTOASIA DMC &bull; {title}</h1>
        <div class="sub">Generated: {today_str} {('| ' + filter_summary) if filter_summary else ''} &bull; Total Services: {len(duty_rows or [])}</div>
        <table>
            <thead>
                <tr>
                    <th style="width:10%;">Duty / Booking</th>
                    <th style="width:10%;">Date & Time</th>
                    <th style="width:8%;">Destination</th>
                    <th style="width:12%;">Guest & Pax</th>
                    <th style="width:18%;">Service & Activity</th>
                    <th style="width:14%;">Pickup / Drop</th>
                    <th style="width:9%;">Vehicle</th>
                    <th style="width:10%;">Vendor</th>
                    <th style="width:9%;">Status</th>
                </tr>
            </thead>
            <tbody>
                {rows_html if rows_html else "<tr><td colspan='9' style='text-align:center;color:#94a3b8;'>No duty sheet records matching filters.</td></tr>"}
            </tbody>
        </table>
    </body>
    </html>
    """


def generate_duty_sheet_pdf(duty_rows, title="OPERATIONS DUTY SHEET & VENDOR SCHEDULE", filter_summary=""):
    html_content = generate_duty_sheet_html(duty_rows, title=title, filter_summary=filter_summary)
    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_content, dest=pdf_buffer)
    if pisa_status.err:
        raise RuntimeError("Duty Sheet PDF generation encountered an error.")
    return pdf_buffer.getvalue()
