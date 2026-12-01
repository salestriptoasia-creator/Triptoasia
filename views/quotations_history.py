"""
TRIPTOASIA DMC - QUOTATION RECORDS MANAGEMENT, EDIT, VIEW, DELETE & VERSION CONTROL
File: views/quotations_history.py
Features:
  1. Quotation Records Action Hub (View, Edit, Create New Version, Version History, Download PDF, Duplicate, Delete)
  2. Complete Read-Only View Quotation Modal & Inspector with Terms & WhatsApp
  3. In-Place Editing Integration with Create Quotation Module
  4. Soft Delete with Confirmation Dialog & Authorised Restore Mechanism
  5. Multi-Level Revision Version Control (R0 -> R1 -> R2) with Family Tracking
  6. Dedicated Version History Table (Current vs Superseded)
  7. Side-by-Side Version Comparison Matrix
"""

import hashlib
import streamlit as st
import pandas as pd
import json
from datetime import datetime
import database
import models
import pdf_generator
import whatsapp_builder
from views.quotation_builder import load_quotation_into_builder

# =========================================================================
# CONFIRMATION & ACTION DIALOGS
# =========================================================================

@st.dialog("⚠️ Confirm Quotation Deletion")
def dialog_confirm_delete(quote_record):
    st.markdown(f"Are you sure you want to delete this quotation?")
    st.markdown(f"""
        <div style="background:#fee2e2; border-left:4px solid #ef4444; padding:10px 14px; border-radius:6px; margin:10px 0; font-size:12px; color:#991b1b;">
            <b>Quote ID:</b> {quote_record['quotation_id']}<br>
            <b>Client:</b> {quote_record.get('client_name', 'Guest')}<br>
            <b>Agent:</b> {quote_record.get('agent_name', 'Direct Partner')}<br>
            <b>Grand Total:</b> {quote_record.get('currency', 'THB')} {quote_record.get('final_selling_price', 0.0):,.2f}<br>
            <b>Status:</b> {quote_record.get('status', 'Draft')}
        </div>
    """, unsafe_allow_html=True)
    
    st.caption("ℹ️ This performs a safe soft-deletion. Historical audit records and past documents are preserved.")
    
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("🗑️ Yes, Delete", type="primary", use_container_width=True):
            database.soft_delete_quotation(quote_record["quotation_id"], deleted_by="Admin")
            st.success(f"Quotation {quote_record['quotation_id']} has been moved to Deleted Records.")
            st.rerun()
    with c2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()

@st.dialog("📄 Quotation Inspector • Complete Read-Only View", width="large")
def dialog_view_quotation(quote_record):
    qid = quote_record["quotation_id"]
    details = quote_record.get("details", {})
    payload = details.get("payload", {})
    calc = details.get("totals", {})
    cur = quote_record.get("currency", "THB")
    settings = database.get_settings()
    office_snapshot = payload.get("company_snapshot") or database.get_document_company_snapshot(payload.get("issuing_office"))
    
    st.markdown(f"""
        <div style="background:#0b3c5d; color:white; padding:12px 18px; border-radius:8px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center;">
            <div>
                <span style="font-size:16px; font-weight:700;">{qid}</span>
                <span style="background:rgba(255,255,255,0.2); padding:2px 8px; border-radius:4px; font-size:11px; margin-left:8px;">{quote_record.get('status', 'Draft')}</span>
            </div>
            <div style="font-size:12px; color:#fde047; font-weight:600;">
                Grand Total: {cur} {quote_record.get('final_selling_price', 0.0):,.2f}
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Meta Info
    m1, m2, m3 = st.columns(3)
    with m1:
        st.write(f"**Lead Passenger:** {quote_record.get('client_name')}")
        st.write(f"**Partner Agency:** {quote_record.get('agent_name')}")
    with m2:
        st.write(f"**Destination:** {quote_record.get('destination')}")
        st.write(f"**Travel Period:** {quote_record.get('travel_start_date')} to {quote_record.get('return_date')}")
    with m3:
        st.write(f"**Duration:** {quote_record.get('total_days')} Days / {quote_record.get('total_nights')} Nights")
        st.write(f"**Passengers:** {quote_record.get('adults')}A, {quote_record.get('children')}C, {quote_record.get('infants')}I")

    # Destination-Wise Stay & Accommodations (Module 6 - All destinations in sequence)
    stay_details = models.build_destination_stay_details(
        payload.get("destinations") or [],
        hotels=payload.get("hotels", []),
        start_date=payload.get("travel_start_date") or quote_record.get("travel_start_date"),
        return_date=payload.get("return_date") or quote_record.get("return_date"),
        fallback_destination=payload.get("destination") or quote_record.get("destination")
    )
    if stay_details:
        st.markdown("##### 🏨 Destination-Wise Stay & Hotel Accommodations")
        h_rows = []
        for sd in stay_details:
            h_rows.append({
                "Seq": sd.get("destination_sequence"),
                "Destination": sd.get("destination"),
                "Nights": sd.get("nights", 1),
                "Hotel": sd.get("hotel_name"),
                "Room Category": sd.get("room_category", "Standard"),
                "Rooms": sd.get("rooms", 1),
                "Meal": sd.get("meal_plan", "Breakfast"),
                "Check-in": str(sd.get("check_in")),
                "Check-out": str(sd.get("check_out")),
                "Rate/Nt": f"{cur} {float(sd.get('rate', 0)):,.2f}"
            })
        st.dataframe(pd.DataFrame(h_rows), use_container_width=True)

    # Transfers
    transfers = payload.get("transfers", [])
    if transfers:
        st.markdown("##### 🚐 Ground Transportation & Transfers")
        t_rows = []
        for t in transfers:
            t_rows.append({
                "Date": str(t.get("date")),
                "Route": t.get("route"),
                "Type": t.get("service_type", "Private"),
                "Vehicle": t.get("vehicle_type") or t.get("vehicle_category") or "Assigned Vehicle",
                "Vehicles": t.get("vehicles_required", 1),
                "Rate": f"{cur} {float(t.get('rate', 0)):,.2f}"
            })
        st.dataframe(pd.DataFrame(t_rows), use_container_width=True)

    # Sightseeing
    sightseeing = payload.get("sightseeing", [])
    if sightseeing:
        st.markdown("##### 🏛️ Sightseeing Attractions & Tours")
        s_rows = []
        for s in sightseeing:
            mode = models.normalize_pricing_basis(s.get("pricing_basis") or s.get("rate_basis"), s.get("vehicle_rate", 0), s.get("adult_rate", 0))
            sdesc = s.get("service_description") or models.generate_service_description(mode, s.get("vehicle_category", ""), s.get("vehicle_type", ""))
            time_win = f"{s.get('start_time','')}-{s.get('end_time','')}".strip("-")
            s_rows.append({
                "Date": str(s.get("activity_date") or s.get("date")),
                "Time": time_win or "-",
                "Destination": s.get("destination", ""),
                "Tour Name": s.get("attraction_name"),
                "Pricing Mode": mode,
                "Service Description": sdesc,
                "Vehicle": f"{s.get('vehicle_quantity', s.get('vehicles_required', 0))}x {s.get('vehicle_type','')}" if s.get("vehicle_type") else "-",
                "Adult / Child": f"{s.get('adult_qty',0)}A @ {float(s.get('adult_rate',0)):,.0f} | {s.get('child_qty',0)}C @ {float(s.get('child_rate',0)):,.0f}",
                "Veh Rate": f"{cur} {float(s.get('vehicle_rate', 0)):,.2f}"
            })
        st.dataframe(pd.DataFrame(s_rows), use_container_width=True)

    # Day-Wise Itinerary
    itin_days = payload.get("itinerary_days", [])
    if itin_days:
        st.markdown("##### 🗺️ Day-Wise Itinerary Program")
        for d in itin_days:
            st.markdown(f"**Day {d.get('day_number')}: {d.get('display_date', '')} &bull; {d.get('title', '')}**")
            st.caption(d.get("description", ""))

    # Financial Summary
    st.markdown("##### 💰 Commercial & Financial Breakdown")
    f1, f2, f3, f4 = st.columns(4)
    with f1: st.metric("Net Cost", f"{cur} {quote_record.get('total_net_cost', 0.0):,.2f}")
    with f2: st.metric("Markup", f"{cur} {quote_record.get('markup_amount', 0.0):,.2f}")
    with f3: st.metric("Grand Total", f"{cur} {quote_record.get('final_selling_price', 0.0):,.2f}")
    with f4: st.metric("Selling / Pax", f"{cur} {quote_record.get('selling_per_pax', 0.0):,.2f}")

    # Terms & Conditions
    st.markdown("<hr style='margin:10px 0;'>", unsafe_allow_html=True)
    st.markdown("""
        <div style="font-size:10px; color:#64748b; line-height:1.4;">
            <b>Terms & Conditions:</b><br>
            &bull; Rates are net, confidential B2B trade prices valid for 7 days.<br>
            &bull; Standard hotel check-in time: 14:00 hrs | Check-out: 12:00 hrs noon.<br>
            &bull; Strictly confidential trade document issued by TriptoAsia DMC.
        </div>
    """, unsafe_allow_html=True)

    # Action buttons inside view + WhatsApp Preview
    wa_text = whatsapp_builder.build_whatsapp_message(payload, calc, qid, settings, office_snapshot)
    wa_url = whatsapp_builder.get_whatsapp_web_url(wa_text)
    dlg_wa_hash = hashlib.md5(wa_text.encode("utf-8")).hexdigest()[:10]
    with st.expander("👁️ Preview WhatsApp Message", expanded=False):
        st.text_area("WhatsApp Preview", value=wa_text, height=200, key=f"dlg_wa_prev_{qid}_{dlg_wa_hash}")

    st.markdown("<div style='margin-top:10px;'></div>", unsafe_allow_html=True)
    act1, act2, act3 = st.columns(3)
    with act1:
        pdf_bytes = pdf_generator.generate_quotation_pdf(payload, calc, qid, settings, office_snapshot)
        st.download_button("⬇️ Download PDF Document", data=pdf_bytes, file_name=f"Quotation_{qid}.pdf", mime="application/pdf", use_container_width=True)
    with act2:
        st.markdown(f'<a href="{wa_url}" target="_blank" style="text-decoration:none;"><div style="background-color:#25d366; color:white; padding:9px 16px; border-radius:6px; text-align:center; font-weight:600; font-size:13px;">💬 Open in WhatsApp</div></a>', unsafe_allow_html=True)
    with act3:
        if st.button("Close View", use_container_width=True):
            st.rerun()

# =========================================================================
# MAIN VIEW
# =========================================================================

def render_quotations_history():
    st.markdown("""
        <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 16px 20px; border-radius: 8px; color: white; margin-bottom: 16px;">
            <div style="font-size: 20px; font-weight: 700;">Quotation Records, Actions & Version Control</div>
            <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">View, edit, soft delete, create revisions (R0 &rarr; R1 &rarr; R2), and compare quotation versions</div>
        </div>
    """, unsafe_allow_html=True)
    
    settings = database.get_settings()
    
    # Filter Controls
    fcol1, fcol2, fcol3, fcol4 = st.columns([2.2, 1.3, 1.2, 1.0])
    with fcol1:
        search_query = st.text_input("🔍 Search Quotations (ID, Client, Agent, Destination)", placeholder="e.g. QTN-2026, Sharma, Pattaya...")
    with fcol2:
        status_filter = st.selectbox("Status Filter", ["All", "Draft", "Sent", "Pending", "Accepted", "Confirmed", "Superseded", "Rejected", "Cancelled"])
    with fcol3:
        view_deleted = st.checkbox("🗑️ Show Deleted Records", value=False)
    with fcol4:
        st.write("")
        st.write("")
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()
            
    quotes = database.get_quotations(
        limit=200,
        search_term=search_query if search_query else None,
        status_filter=status_filter,
        show_deleted=view_deleted
    )
    
    if not quotes:
        if view_deleted:
            st.info("No deleted quotations found.")
        else:
            st.info("No active quotations matching your search criteria.")
        return
        
    df = pd.DataFrame(quotes)
    
    # =========================================================================
    # 1. QUOTATION RECORDS TABLE WITH ACTIONS (Requirement 2)
    # =========================================================================
    st.markdown(f"#### 📋 Quotation Records ({len(quotes)} Found)")
    
    display_df = df[[
        "quotation_id", "date", "client_name", "agent_name",
        "destination", "total_days", "total_nights", "currency",
        "final_selling_price", "status"
    ]].copy()
    display_df.columns = [
        "Quote ID", "Date", "Client Name", "Agent / Partner",
        "Destination", "Days", "Nights", "Cur",
        "Grand Total", "Status"
    ]

    quote_ids = [q["quotation_id"] for q in quotes]
    
    # Ensure current inspection target is tracked in session state
    if "current_inspected_qid" not in st.session_state or st.session_state["current_inspected_qid"] not in quote_ids:
        st.session_state["current_inspected_qid"] = quote_ids[0]

    st.caption("💡 *Click any row in the table below to select and inspect it in the Action Hub.*")
    table_event = st.dataframe(
        display_df,
        use_container_width=True,
        on_select="rerun",
        selection_mode="single-row",
        key="quotations_master_dataframe"
    )
    
    # Handle interactive row click selection
    clicked_rows = []
    if hasattr(table_event, "selection") and hasattr(table_event.selection, "rows"):
        clicked_rows = table_event.selection.rows
    elif isinstance(table_event, dict) and "selection" in table_event and "rows" in table_event["selection"]:
        clicked_rows = table_event["selection"]["rows"]
        
    if clicked_rows:
        clicked_idx = clicked_rows[0]
        if 0 <= clicked_idx < len(quotes):
            row_qid = quotes[clicked_idx]["quotation_id"]
            if st.session_state.get("last_clicked_quote_id") != row_qid:
                st.session_state["last_clicked_quote_id"] = row_qid
                st.session_state["current_inspected_qid"] = row_qid
                st.session_state["inspect_sel_qid_dropdown"] = row_qid
                st.rerun()
    
    # =========================================================================
    # 2. ACTION HUB & INSPECTOR (Requirements 2, 3, 4, 5)
    # =========================================================================
    st.markdown("---")
    st.markdown("### 🛠️ Quotation Actions & Inspector Hub")
    
    cur_idx = quote_ids.index(st.session_state["current_inspected_qid"]) if st.session_state["current_inspected_qid"] in quote_ids else 0
    sel_qid = st.selectbox(
        "Select Quotation to Inspect / Perform Actions",
        quote_ids,
        index=cur_idx,
        key="inspect_sel_qid_dropdown",
        help="Select a quotation here or click directly on any row in the table above"
    )
    if sel_qid != st.session_state["current_inspected_qid"]:
        st.session_state["current_inspected_qid"] = sel_qid
        st.session_state["last_clicked_quote_id"] = sel_qid
        st.rerun()
        
    sel_qid = st.session_state["current_inspected_qid"]
    
    selected_quote = database.get_quotation_by_id(sel_qid)
    if not selected_quote:
        st.warning("Could not load quotation details.")
        return
        
    details = selected_quote.get("details", {})
    payload = details.get("payload", {})
    totals = details.get("totals", {})
    cur = selected_quote.get("currency", "THB")
    base_id = selected_quote.get("base_id") or sel_qid.split("-R")[0]
    rev_num = selected_quote.get("revision", 0)
    
    # Action toolbar
    st.markdown("##### ⚡ Quick Actions on Selected Quotation:")
    act_col1, act_col2, act_col3, act_col4, act_col5 = st.columns([1.2, 1.4, 2.0, 1.4, 1.2])
    
    with act_col1:
        if st.button("👁️ View Full", use_container_width=True, help="Open read-only quotation document with all details"):
            dialog_view_quotation(selected_quote)
            
    with act_col2:
        if st.button("✏️ Edit Quotation", use_container_width=True, help="Load this quotation into Create Quotation editor in-place"):
            load_quotation_into_builder(selected_quote)
            st.session_state["nav_redirect"] = "📝 Create Quotation"
            st.rerun()
            
    with act_col3:
        if st.button("📋 Create New Version (Revision)", type="primary", use_container_width=True, help="Create revised version (e.g. R0 -> R1) preserving the original"):
            new_rev_id = database.create_new_quotation_version(
                source_quote_id=sel_qid,
                created_by="Admin"
            )
            if new_rev_id:
                new_record = database.get_quotation_by_id(new_rev_id)
                load_quotation_into_builder(new_record)
                st.session_state["nav_redirect"] = "📝 Create Quotation"
                st.success(f"✅ Created new revision: **{new_rev_id}**! Opening in editor...")
                st.rerun()
                
    with act_col4:
        try:
            pdf_bytes = pdf_generator.generate_quotation_pdf(payload, totals, sel_qid, settings)
            st.download_button(
                label="⬇️ Download PDF",
                data=pdf_bytes,
                file_name=f"Quotation_{sel_qid}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"PDF error: {str(e)}")
            
    with act_col5:
        if view_deleted:
            if st.button("♻️ Restore", use_container_width=True, help="Restore soft-deleted quotation"):
                database.restore_quotation(sel_qid)
                st.success(f"Quotation {sel_qid} restored successfully!")
                st.rerun()
        else:
            if st.button("🗑️ Delete", use_container_width=True, help="Soft-delete quotation with confirmation"):
                dialog_confirm_delete(selected_quote)

    # Detailed Summary Split
    st.markdown("<div style='margin-top:10px;'></div>", unsafe_allow_html=True)
    det_c1, det_c2 = st.columns([1.8, 1.2])
    
    with det_c1:
        st.markdown(f"#### 📄 Details: `{sel_qid}`")
        info_c1, info_c2 = st.columns(2)
        with info_c1:
            st.write(f"**Client:** {selected_quote.get('client_name')}")
            st.write(f"**Agent:** {selected_quote.get('agent_name')}")
            st.write(f"**Destination:** {selected_quote.get('destination')}")
        with info_c2:
            st.write(f"**Dates:** {selected_quote.get('travel_start_date')} to {selected_quote.get('return_date')}")
            st.write(f"**Duration:** {selected_quote.get('total_days')} Days / {selected_quote.get('total_nights')} Nights")
            st.write(f"**Guests:** {selected_quote.get('adults')}A, {selected_quote.get('children')}C, {selected_quote.get('infants')}I")
            
        sell_price = selected_quote.get('final_selling_price', 0.0)
        pax_inv = selected_quote.get('selling_per_pax', 0.0)
        net_cost = selected_quote.get('total_net_cost', 0.0)
        markup_amt = selected_quote.get('markup_amount', 0.0)
        
        st.markdown(f"""
            <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:12px; margin-top:10px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span style="color:#64748b;">Total Net Cost:</span>
                    <b>{cur} {net_cost:,.2f}</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span style="color:#64748b;">Markup Amount:</span>
                    <b>{cur} {markup_amt:,.2f}</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span style="color:#64748b;">Selling / Pax:</span>
                    <b style="color:#2563eb;">{cur} {pax_inv:,.2f}</b>
                </div>
                <div style="display:flex; justify-content:space-between; border-top:1px solid #cbd5e1; padding-top:6px; font-size:15px;">
                    <span><b>GRAND SELLING PRICE:</b></span>
                    <b style="color:#0b3c5d;">{cur} {sell_price:,.2f}</b>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
    with det_c2:
        st.markdown("#### Status & Workflows")
        status_choices = ["Draft", "Sent", "Pending", "Accepted", "Confirmed", "Superseded", "Rejected", "Cancelled"]
        current_status = selected_quote.get("status", "Draft")
        new_status = st.selectbox(
            "Booking Workflow Status",
            status_choices,
            index=status_choices.index(current_status) if current_status in status_choices else 0
        )
        if new_status != current_status:
            if st.button("Update Status", key="btn_update_status", type="primary"):
                database.update_quotation_status(sel_qid, new_status)
                if new_status in ("Confirmed", "Accepted"):
                    cur_u = (st.session_state.get("user") or {}).get("employee_name", "Operations Desk")
                    ds_res = database.generate_duty_sheets_from_quotation(sel_qid, assigned_staff=cur_u)
                    st.success(f"Status updated to {new_status}! {ds_res['message']}")
                else:
                    st.success(f"Status updated to {new_status}!")
                st.rerun()

        if st.button("🗓️ Generate / Open Duty Sheet", key="btn_hist_duty_sheet", use_container_width=True):
            cur_u = (st.session_state.get("user") or {}).get("employee_name", "Operations Desk")
            ds_res = database.generate_duty_sheets_from_quotation(sel_qid, assigned_staff=cur_u)
            st.session_state["nav_redirect"] = "🗓️ Operations: Duty Sheet & Vendors"
            st.success(ds_res["message"])
            st.rerun()

        if st.button("💬 Vendor Communication (WhatsApp)", key="btn_hist_vendor_comm", use_container_width=True):
            st.session_state["vc_preselect_qid"] = sel_qid
            st.session_state["nav_redirect"] = "💬 Operations: Vendor Communication"
            st.rerun()

        # WhatsApp Preview + Launcher
        office_snap = payload.get("company_snapshot") or database.get_document_company_snapshot(payload.get("issuing_office"))
        wa_text = whatsapp_builder.build_whatsapp_message(payload, totals, sel_qid, settings, office_snap)
        wa_url = whatsapp_builder.get_whatsapp_web_url(wa_text)
        hist_wa_hash = hashlib.md5(wa_text.encode("utf-8")).hexdigest()[:10]
        st.markdown(f'<a href="{wa_url}" target="_blank" style="text-decoration:none;"><div style="background-color:#25d366; color:white; padding:9px 16px; border-radius:6px; text-align:center; font-weight:600; font-size:13px; margin-top:8px;">💬 Open in WhatsApp</div></a>', unsafe_allow_html=True)
        with st.expander("👁️ Preview WhatsApp Message", expanded=False):
            st.text_area("WhatsApp Text", value=wa_text, height=200, key=f"hist_wa_prev_{sel_qid}_{hist_wa_hash}")

    # =========================================================================
    # 3. VERSION HISTORY (Requirement 4)
    # =========================================================================
    st.markdown("---")
    st.markdown(f"### 🗃️ Version History • Family `{base_id}`")
    family_versions = database.get_quotation_versions(base_id)
    
    if family_versions:
        # Determine latest version
        max_rev = max(v.get("revision", 0) for v in family_versions)
        
        v_rows = []
        for v in family_versions:
            r_num = v.get("revision", 0)
            is_latest = (r_num == max_rev)
            label = "Original" if r_num == 0 else f"Revision {r_num}"
            tag = "🌟 Current / Latest" if is_latest else "Superseded"
            v_rows.append({
                "Version": label,
                "Quotation ID": v["quotation_id"],
                "Date": v.get("date", ""),
                "Grand Total": f"{v.get('currency', 'THB')} {v.get('final_selling_price', 0.0):,.2f}",
                "Status": v.get("status", "Draft"),
                "Lifecycle": tag,
                "Modified": v.get("modified_at") or v.get("created_at") or ""
            })
            
        v_df = pd.DataFrame(v_rows)
        st.dataframe(v_df, use_container_width=True)
    else:
        st.info("No prior revisions found for this quotation.")

    # =========================================================================
    # 4. COMPARE QUOTATION VERSIONS (Requirement 5)
    # =========================================================================
    if len(family_versions) >= 2:
        st.markdown("---")
        st.markdown("### ⚖️ Compare Quotation Versions")
        st.caption("Perform an automated side-by-side comparative inspection between two versions of this quotation family.")
        
        cv_col1, cv_col2 = st.columns(2)
        v_ids = [v["quotation_id"] for v in family_versions]
        
        with cv_col1:
            comp_v1 = st.selectbox("Select Version 1 (Base)", v_ids, index=0)
        with cv_col2:
            comp_v2 = st.selectbox("Select Version 2 (Revised)", v_ids, index=len(v_ids)-1)
            
        rec1 = next((v for v in family_versions if v["quotation_id"] == comp_v1), None)
        rec2 = next((v for v in family_versions if v["quotation_id"] == comp_v2), None)
        
        if rec1 and rec2:
            p1 = rec1.get("details", {}).get("payload", {})
            p2 = rec2.get("details", {}).get("payload", {})
            t1 = rec1.get("details", {}).get("totals", {})
            t2 = rec2.get("details", {}).get("totals", {})
            
            # Hotel summary
            h1_names = ", ".join(h.get("hotel_name", "") for h in p1.get("hotels", [])) or "None"
            h2_names = ", ".join(h.get("hotel_name", "") for h in p2.get("hotels", [])) or "None"
            
            # Transfer count
            trf1_cnt = len(p1.get("transfers", []))
            trf2_cnt = len(p2.get("transfers", []))
            
            # Sightseeing count
            sgt1_cnt = len(p1.get("sightseeing", []))
            sgt2_cnt = len(p2.get("sightseeing", []))
            
            comp_matrix = [
                {"Parameter": "Quotation ID", "Version 1": comp_v1, "Version 2": comp_v2, "Variance": "Revision"},
                {"Parameter": "Travel Dates", "Version 1": f"{rec1.get('travel_start_date')} to {rec1.get('return_date')}", "Version 2": f"{rec2.get('travel_start_date')} to {rec2.get('return_date')}", "Variance": f"{rec2.get('total_days', 0) - rec1.get('total_days', 0):+d} Days"},
                {"Parameter": "Guests", "Version 1": f"{rec1.get('adults')}A, {rec1.get('children')}C, {rec1.get('infants')}I", "Version 2": f"{rec2.get('adults')}A, {rec2.get('children')}C, {rec2.get('infants')}I", "Variance": f"{(rec2.get('adults',0)+rec2.get('children',0)) - (rec1.get('adults',0)+rec1.get('children',0)):+d} Pax"},
                {"Parameter": "Hotels Added", "Version 1": h1_names, "Version 2": h2_names, "Variance": "Updated" if h1_names != h2_names else "Identical"},
                {"Parameter": "Transfers Count", "Version 1": f"{trf1_cnt} Transfers", "Version 2": f"{trf2_cnt} Transfers", "Variance": f"{trf2_cnt - trf1_cnt:+d} Services"},
                {"Parameter": "Sightseeing Count", "Version 1": f"{sgt1_cnt} Tours", "Version 2": f"{sgt2_cnt} Tours", "Variance": f"{sgt2_cnt - sgt1_cnt:+d} Tours"},
                {"Parameter": "Total Net Cost", "Version 1": f"{cur} {rec1.get('total_net_cost', 0):,.2f}", "Version 2": f"{cur} {rec2.get('total_net_cost', 0):,.2f}", "Variance": f"{cur} {rec2.get('total_net_cost', 0) - rec1.get('total_net_cost', 0):+,.2f}"},
                {"Parameter": "Agent Markup Amount", "Version 1": f"{cur} {rec1.get('markup_amount', 0):,.2f}", "Version 2": f"{cur} {rec2.get('markup_amount', 0):,.2f}", "Variance": f"{cur} {rec2.get('markup_amount', 0) - rec1.get('markup_amount', 0):+,.2f}"},
                {"Parameter": "GRAND SELLING PRICE", "Version 1": f"{cur} {rec1.get('final_selling_price', 0):,.2f}", "Version 2": f"{cur} {rec2.get('final_selling_price', 0):,.2f}", "Variance": f"{cur} {rec2.get('final_selling_price', 0) - rec1.get('final_selling_price', 0):+,.2f}"},
                {"Parameter": "Selling / Pax", "Version 1": f"{cur} {rec1.get('selling_per_pax', 0):,.2f}", "Version 2": f"{cur} {rec2.get('selling_per_pax', 0):,.2f}", "Variance": f"{cur} {rec2.get('selling_per_pax', 0) - rec1.get('selling_per_pax', 0):+,.2f}"}
            ]
            
            comp_df = pd.DataFrame(comp_matrix)
            st.dataframe(comp_df, use_container_width=True)
