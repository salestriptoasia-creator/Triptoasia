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
    
    # 1. Hotels HTML
    hotels_rows = ""
    for h in calc_result.get("hotels", []):
        h_name = h.get("hotel_name", "Hotel")
        h_in = format_date_str(h.get("check_in") or quote_payload.get("travel_start_date"))
        h_out = format_date_str(h.get("check_out") or quote_payload.get("return_date"))
        rooms = h.get("rooms", 1)
        h_nts = h.get("nights", nights)
        meal = h.get("meal_plan", "Breakfast")
        cat = h.get("room_type") or h.get("room_category") or "Deluxe"
        hotels_rows += f"""
        <tr>
            <td style="font-weight: bold;">{h_name}</td>
            <td>{h_in}</td>
            <td>{h_out}</td>
            <td>{h_nts} Nts, {rooms} Rms</td>
            <td>{cat}</td>
            <td>{meal}</td>
        </tr>
        """
        
    # 2. Transfers HTML
    transfers_rows = ""
    for t in calc_result.get("transfers", []):
        t_date = format_date_str(t.get("date") or quote_payload.get("travel_start_date"))
        route = t.get("route", "Transfer")
        stype = t.get("service_type", "Private")
        veh_name = t.get("vehicle_type", "Toyota Commuter Van")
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
        
    # 3. Sightseeing HTML
    sightseeing_rows = ""
    for s in calc_result.get("sightseeing", []):
        s_date = format_date_str(s.get("date") or quote_payload.get("travel_start_date"))
        tour = s.get("attraction_name", "Tour")
        cat = s.get("category", "Standard")
        basis = s.get("rate_basis", "Per Person")
        note = "Private Charter" if "VEHICLE" in str(basis).upper() else f"{adults} Adults"
        sightseeing_rows += f"""
        <tr>
            <td>{s_date}</td>
            <td style="font-weight: bold;">{tour}</td>
            <td>{cat}</td>
            <td>{basis}</td>
            <td>{note}</td>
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

    # 5. Day-Wise Itinerary HTML
    itinerary_rows = ""
    for day in quote_payload.get("itinerary_days", []):
        d_num = day.get("day_number", "")
        d_date = format_date_str(day.get("date", ""))
        d_title = day.get("title", "")
        d_desc = day.get("description", "")
        itinerary_rows += f"""
        <tr>
            <td style="font-weight: bold; width: 22%;">Day {d_num} ({d_date})</td>
            <td style="width: 78%;">
                <div style="font-weight: bold; color: #0b3c5d;">{d_title}</div>
                <div style="color: #475569; font-size: 9.5px; margin-top: 2px;">{d_desc}</div>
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

        <!-- 1. Accommodations -->
        <div class="sec-title">1. Hotel Accommodations</div>
        <table class="data-table">
            <thead>
                <tr>
                    <th style="width: 32%;">Hotel Name</th>
                    <th style="width: 14%;">Check-In</th>
                    <th style="width: 14%;">Check-Out</th>
                    <th style="width: 16%;">Duration / Rms</th>
                    <th style="width: 12%;">Category</th>
                    <th style="width: 12%;">Meal Plan</th>
                </tr>
            </thead>
            <tbody>
                {hotels_rows if hotels_rows else "<tr><td colspan='6' style='text-align:center;color:#94a3b8;'>No hotel accommodations added.</td></tr>"}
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
                    <th style="width: 15%;">Date</th>
                    <th style="width: 40%;">Attraction / Tour Name</th>
                    <th style="width: 15%;">Category</th>
                    <th style="width: 15%;">Rate Basis</th>
                    <th style="width: 15%;">Inclusion Note</th>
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
