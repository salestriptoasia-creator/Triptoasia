"""
TRIPTOASIA DMC - OPERATIONS: QUOTATION-BASED WHATSAPP VENDOR COMMUNICATION
File: views/vendor_communication.py
Subsections:
  1. Quotation Selection (auto-loads all saved quotation & service data + revision impact alerts)
  2. Vendor-Wise Service Summary (grouping, manual vendor assignment & mapping persistence, statuses)
  3. Availability Enquiry (Template 1)
  4. Booking Confirmation (Template 2 - RBAC & booking authorisation gated + Duty Sheet sync)
  5. Rate Negotiation (Template 3 - RBAC gated, preserves customer selling price)
  6. Reconfirmation Reminder (Template 4 - individual service dates + 5-day/4-day schedule)
  7. Communication History (immutable audit log, vendor reply recording & status updates)
"""

import hashlib
import importlib
import pandas as pd
import streamlit as st

import database
import reminder_scheduler
import vendor_comm_engine

if not hasattr(database, "extract_quotation_vendor_services"):
    database = importlib.reload(database)


def _current_user():
    return st.session_state.get("user") or {"employee_name": "Staff", "role": "Sales Executive"}


def _can_view_vendor_costs(role):
    return role in ("Super Admin", "Admin", "Sales Manager", "Accounts", "Reservation Staff")


def _can_confirm_booking(role):
    return role in ("Super Admin", "Admin", "Sales Manager", "Reservation Staff")


def _can_approve_vendor_cost(role):
    return role in ("Super Admin", "Admin", "Sales Manager")


def _render_template_workspace(template_type, q_ctx, vendor_groups, user, can_view_cost, can_confirm, can_approve_cost):
    """
    Reusable, full-featured workspace for all 4 WhatsApp Vendor Communication templates:
      - Single-vendor selection (never mixes unrelated vendors)
      - Select All / Select Individual services + Consolidated vs Separate mode
      - Template-specific controls (Negotiation rates, Booking authorisation, Reconfirmation dates)
      - Generate, Preview, Edit, Copy, Open WhatsApp, Mark as Sent, Record Vendor Reply, Update Status
    """
    qid = q_ctx["quotation_id"]
    user_name = user.get("employee_name", "Staff")
    user_role = user.get("role", "Sales Executive")
    cur = q_ctx.get("currency", "THB")

    assigned_groups = {k: v for k, v in vendor_groups.items() if not v["is_unassigned"]}
    unassigned_group = vendor_groups.get("__UNASSIGNED__")

    if not assigned_groups:
        st.warning("⚠️ No vendors are currently assigned to services in this quotation. Go to **2. Vendor-Wise Service Summary** to assign vendors from Vendor Master first.")
        return
    if unassigned_group and unassigned_group["services"]:
        st.info(f"ℹ️ {len(unassigned_group['services'])} service(s) still show **Vendor Not Assigned** and are hidden here until assigned in Vendor-Wise Service Summary.")

    # RBAC gating for Booking Confirmation & Rate Negotiation
    if template_type == "Booking Confirmation" and not can_confirm:
        st.error("🔒 Booking Confirmation is restricted to authorised roles (Super Admin, Admin, Sales Manager, Reservation Staff).")
        return
    if template_type == "Rate Negotiation" and not can_view_cost:
        st.error("🔒 Vendor cost and rate negotiation details are restricted to authorised staff.")
        return

    # Booking Confirmation authorisation & Duty Sheet check
    booking_id = q_ctx.get("booking_id", "")
    is_quote_confirmed = q_ctx.get("status") in ("Confirmed", "Accepted")
    booking_authorized = is_quote_confirmed
    if template_type == "Booking Confirmation":
        if not is_quote_confirmed:
            st.warning(f"⚠️ Quotation `{qid}` currently has status **{q_ctx.get('status')}**. Booking confirmations should only be sent after booking authorisation.")
            booking_authorized = st.checkbox(
                "✓ I have booking authorisation to confirm these services with the vendor and generate/link Duty Sheet",
                value=False,
                key=f"vc_auth_bkg_{qid}"
            )
            if not booking_authorized:
                st.info("Confirm authorisation above (or mark the quotation Confirmed/Accepted in Quotations & Bookings) to enable Booking Confirmation.")
                return
        if not booking_id:
            if st.button("⚡ Generate Booking ID & Duty Sheet Now", type="primary", key=f"vc_gen_ds_{qid}"):
                database.update_quotation_status(qid, "Confirmed")
                ds_res = database.generate_duty_sheets_from_quotation(qid, assigned_staff=user_name)
                st.success(f"✅ {ds_res['message']}")
                st.rerun()
            st.caption("ℹ️ Generating Booking Confirmation below will also automatically link/create the Booking ID & Duty Sheet.")

    # Vendor Selector (strictly one vendor per message)
    v_ids = list(assigned_groups.keys())
    pre_v = st.session_state.get("vc_focus_vendor_id")
    default_v_idx = v_ids.index(pre_v) if pre_v in v_ids else 0
    sel_vid = st.selectbox(
        "Select Vendor (One Vendor per Communication)",
        v_ids,
        index=default_v_idx,
        format_func=lambda vid: f"{assigned_groups[vid]['vendor_name']} ({len(assigned_groups[vid]['services'])} service(s)) — WA: {assigned_groups[vid].get('vendor_whatsapp') or 'Missing'}",
        key=f"vc_sel_v_{template_type}_{qid}"
    )
    v_grp = assigned_groups[sel_vid]
    v_svcs = list(v_grp["services"])

    # For Reconfirmation Reminder, filter out Cancelled services automatically
    if template_type == "Reconfirmation Reminder":
        active_v_svcs = [s for s in v_svcs if s.get("comm_status") != "Cancelled"]
        if len(active_v_svcs) < len(v_svcs):
            st.info("ℹ️ Cancelled services are automatically excluded from Reconfirmation Reminders.")
        v_svcs = active_v_svcs
        if not v_svcs:
            st.warning("All services for this vendor are Cancelled. No reconfirmation reminder required.")
            return

    # Validate vendor WhatsApp number upfront
    wa_num = v_grp.get("vendor_whatsapp", "")
    wa_ok, wa_digits, wa_err = database.validate_whatsapp_number(wa_num)
    if wa_ok:
        st.caption(f"📱 **Vendor WhatsApp:** `{wa_num}` (Validated: `+{wa_digits}`) | Contact: {v_grp.get('vendor_contact_person') or '-'} | Email: {v_grp.get('vendor_email') or '-'}")
    else:
        st.error(f"⚠️ {wa_err} Please update this vendor's WhatsApp Number in **Master Sheets → 02_SUPPLIER_MASTER**.")

    # Service selection: Select All / Individual + Consolidated vs Separate
    sc1, sc2 = st.columns([1.6, 1.6])
    with sc1:
        msg_mode = st.radio(
            "Message Mode",
            ["Consolidated Vendor Message", "Separate Service Message"],
            horizontal=True,
            key=f"vc_mode_{template_type}_{qid}_{sel_vid}"
        )
    with sc2:
        sel_all = st.checkbox("Select All Services for this Vendor", value=True, key=f"vc_selall_{template_type}_{qid}_{sel_vid}")

    selected_services = []
    if msg_mode == "Separate Service Message":
        svc_opts = [f"{s['service_id']} — {s['service_name']} ({s.get('destination','')}, {s.get('service_date','')}) [{s.get('comm_status')}]" for s in v_svcs]
        chosen_lbl = st.selectbox("Choose Single Service", svc_opts, key=f"vc_single_{template_type}_{qid}_{sel_vid}")
        selected_services = [v_svcs[svc_opts.index(chosen_lbl)]]
    else:
        chk_cols = st.columns(min(3, max(1, len(v_svcs))))
        for si, s in enumerate(v_svcs):
            with chk_cols[si % len(chk_cols)]:
                checked = st.checkbox(
                    f"{s['service_id']}: {s['service_name']} ({s.get('service_date','')})",
                    value=sel_all,
                    key=f"vc_chk_{template_type}_{qid}_{sel_vid}_{s['service_id']}"
                )
                if checked:
                    selected_services.append(s)

    if not selected_services:
        st.warning("Select at least one service to generate a vendor message.")
        return

    # Template-Specific Editable Controls
    extra_params = {"booking_id": booking_id}

    if template_type == "Booking Confirmation":
        def_agreed = sum(float(s.get("final_agreed_rate") or s.get("current_vendor_cost") or 0.0) for s in selected_services)
        bc1, bc2 = st.columns([1.2, 2.2])
        with bc1:
            agreed_cost = st.number_input(
                f"Agreed Vendor Cost ({cur})",
                min_value=0.0,
                value=float(def_agreed),
                step=100.0,
                key=f"vc_bc_cost_{qid}_{sel_vid}"
            )
        with bc2:
            special_instr = st.text_input(
                "Special Instructions / Remarks",
                value="Please ensure punctual pickup and share booking confirmation / voucher.",
                key=f"vc_bc_rem_{qid}_{sel_vid}"
            )
        extra_params["agreed_vendor_cost"] = agreed_cost
        extra_params["remarks"] = special_instr

    elif template_type == "Rate Negotiation":
        st.markdown("##### 💼 Vendor Rate Negotiation Controls (Customer Selling Price is Protected)")
        st.caption("Editing target/revised rates NEVER alters the customer selling price or original quotation totals.")
        tot_cur = sum(float(s.get("current_vendor_cost") or 0.0) for s in selected_services)
        tot_tgt = sum(float(s.get("target_rate") or (float(s.get("current_vendor_cost") or 0.0) * 0.9)) for s in selected_services)
        tot_rev = sum(float(s.get("revised_vendor_rate") or 0.0) for s in selected_services)
        tot_fin = sum(float(s.get("final_agreed_rate") or s.get("current_vendor_cost") or 0.0) for s in selected_services)

        nc1, nc2, nc3, nc4 = st.columns(4)
        cur_rate_in = nc1.number_input(f"Current Vendor Rate ({cur})", min_value=0.0, value=float(tot_cur), step=100.0, key=f"vc_neg_cur_{qid}_{sel_vid}")
        tgt_rate_in = nc2.number_input(f"Target Rate ({cur})", min_value=0.0, value=float(tot_tgt), step=100.0, key=f"vc_neg_tgt_{qid}_{sel_vid}")
        rev_rate_in = nc3.number_input(f"Revised Vendor Rate ({cur})", min_value=0.0, value=float(tot_rev), step=100.0, key=f"vc_neg_rev_{qid}_{sel_vid}")
        fin_rate_in = nc4.number_input(f"Final Agreed Rate ({cur})", min_value=0.0, value=float(tot_fin), step=100.0, key=f"vc_neg_fin_{qid}_{sel_vid}")
        neg_rem_in = st.text_input("Negotiation Remarks", value=selected_services[0].get("negotiation_remarks") or "", placeholder="e.g. Regular monthly volume commitment...", key=f"vc_neg_rem_{qid}_{sel_vid}")

        nb1, nb2 = st.columns(2)
        with nb1:
            if st.button("💾 Save Negotiation Draft (No Cost Change)", use_container_width=True, key=f"vc_neg_save_{qid}_{sel_vid}"):
                # Distribute proportionally if multiple services selected
                ratio = (tgt_rate_in / cur_rate_in) if cur_rate_in > 0 else 0.9
                for s in selected_services:
                    sc = float(s.get("current_vendor_cost") or 0.0)
                    database.update_vendor_service_negotiation(
                        qid, s["service_id"],
                        sc if len(selected_services) > 1 else cur_rate_in,
                        round(sc * ratio, 2) if len(selected_services) > 1 else tgt_rate_in,
                        rev_rate_in if len(selected_services) == 1 else float(s.get("revised_vendor_rate") or 0.0),
                        fin_rate_in if len(selected_services) == 1 else float(s.get("final_agreed_rate") or sc),
                        remarks=neg_rem_in,
                        approve_cost_update=False,
                        user_role=user_role,
                        user_name=user_name
                    )
                st.success("✅ Negotiation rates saved (customer selling price untouched).")
                st.rerun()
        with nb2:
            if can_approve_cost:
                if st.button("✅ Approve Final Agreed Vendor Cost", type="primary", use_container_width=True, key=f"vc_neg_appr_{qid}_{sel_vid}"):
                    scale = (fin_rate_in / tot_cur) if tot_cur > 0 else 1.0
                    all_ok = True
                    last_msg = ""
                    for s in selected_services:
                        sc = float(s.get("current_vendor_cost") or 0.0)
                        s_fin = round(sc * scale, 2) if len(selected_services) > 1 else fin_rate_in
                        ok_n, msg_n = database.update_vendor_service_negotiation(
                            qid, s["service_id"], sc, tgt_rate_in if len(selected_services) == 1 else round(sc * 0.9, 2),
                            rev_rate_in if len(selected_services) == 1 else s_fin, s_fin,
                            remarks=neg_rem_in,
                            approve_cost_update=True,
                            user_role=user_role,
                            user_name=user_name
                        )
                        all_ok = all_ok and ok_n
                        last_msg = msg_n
                    if all_ok:
                        st.success(f"✅ {last_msg}")
                        st.rerun()
                    else:
                        st.error(last_msg)
            else:
                st.caption("🔒 Final vendor cost approval requires Admin or Sales Manager role.")

        extra_params["current_rate"] = cur_rate_in
        extra_params["target_rate"] = tgt_rate_in
        extra_params["negotiation_remarks"] = neg_rem_in

    elif template_type == "Reconfirmation Reminder":
        rem_scheds = database.get_vendor_reconfirmation_reminders(quotation_id=qid)
        if rem_scheds:
            with st.expander("📅 5-Day (1st) & 4-Day (2nd) Reconfirmation Schedule for this Quotation", expanded=False):
                st.dataframe(pd.DataFrame(rem_scheds)[[
                    "duty_sheet_id", "service_id", "vendor_name", "service_date",
                    "first_reminder_date", "second_reminder_date", "first_sent_at", "second_sent_at", "status"
                ]], use_container_width=True)

    # Generate Dynamic Message
    ok_gen, generated_msg = vendor_comm_engine.generate_vendor_message(
        template_type, q_ctx, v_grp, selected_services, extra_params=extra_params
    )
    if not ok_gen:
        st.error(generated_msg)
        return

    # Hash-based live-sync editable preview so changing services/rates ALWAYS updates the editor
    sig_hash = hashlib.md5(generated_msg.encode("utf-8")).hexdigest()[:12]
    edit_key = f"vc_msg_edit_{template_type}_{qid}_{sel_vid}_{sig_hash}"
    edited_msg = st.text_area(
        f"📝 Preview & Edit {template_type} Message",
        value=generated_msg,
        height=320,
        key=edit_key
    )

    with st.expander("📋 Copy-Ready Plain Text (1-Click Copy)", expanded=False):
        st.code(edited_msg, language=None)

    # Action Bar: Generate/Save Log, Open WhatsApp, Mark as Sent, Optional API Send
    wa_link_ok, wa_link_or_err = vendor_comm_engine.build_vendor_whatsapp_link(wa_num, edited_msg)
    active_comm_state_key = f"vc_last_comm_{template_type}_{qid}_{sel_vid}"

    a1, a2, a3, a4 = st.columns([1.3, 1.4, 1.3, 1.4])
    with a1:
        if st.button("💾 Generate & Log Draft", type="primary", use_container_width=True, key=f"vc_btn_gen_{template_type}_{qid}_{sel_vid}"):
            if template_type == "Booking Confirmation" and not booking_id:
                database.update_quotation_status(qid, "Confirmed")
                ds_r = database.generate_duty_sheets_from_quotation(qid, assigned_staff=user_name)
                booking_id = ds_r.get("booking_id", "")
            comm_id = database.create_vendor_communication({
                "quotation_id": qid,
                "quotation_revision": q_ctx["revision"],
                "booking_id": booking_id,
                "vendor_id": v_grp["vendor_id"],
                "vendor_name": v_grp["vendor_name"],
                "service_ids": [s["service_id"] for s in selected_services],
                "message_type": template_type,
                "message_content": edited_msg,
                "whatsapp_number": wa_num,
                "generated_by": user_name,
                "remarks": extra_params.get("remarks") or extra_params.get("negotiation_remarks") or ""
            })
            st.session_state[active_comm_state_key] = comm_id
            st.success(f"✅ Saved communication **{comm_id}** to Communication History (Status: Generated — not auto-marked Sent).")

    with a2:
        if wa_link_ok:
            st.markdown(
                f'<a href="{wa_link_or_err}" target="_blank" style="text-decoration:none;">'
                f'<div style="background-color:#25d366; color:white; padding:9px 14px; border-radius:6px; text-align:center; font-weight:600; font-size:13px;">💬 Open WhatsApp ({wa_num})</div></a>',
                unsafe_allow_html=True
            )
            st.caption("Opening WhatsApp does NOT auto-mark as sent.")
        else:
            st.button("💬 WhatsApp Number Missing", disabled=True, use_container_width=True, key=f"vc_wa_dis_{template_type}_{qid}_{sel_vid}")

    last_comm_id = st.session_state.get(active_comm_state_key)
    with a3:
        if st.button("✅ Mark as Sent", use_container_width=True, key=f"vc_btn_sent_{template_type}_{qid}_{sel_vid}"):
            if not last_comm_id:
                if template_type == "Booking Confirmation" and not booking_id:
                    database.update_quotation_status(qid, "Confirmed")
                    ds_r = database.generate_duty_sheets_from_quotation(qid, assigned_staff=user_name)
                    booking_id = ds_r.get("booking_id", "")
                last_comm_id = database.create_vendor_communication({
                    "quotation_id": qid,
                    "quotation_revision": q_ctx["revision"],
                    "booking_id": booking_id,
                    "vendor_id": v_grp["vendor_id"],
                    "vendor_name": v_grp["vendor_name"],
                    "service_ids": [s["service_id"] for s in selected_services],
                    "message_type": template_type,
                    "message_content": edited_msg,
                    "whatsapp_number": wa_num,
                    "generated_by": user_name,
                    "remarks": extra_params.get("remarks") or ""
                })
                st.session_state[active_comm_state_key] = last_comm_id
            ok_s, msg_s = database.mark_vendor_communication_sent(last_comm_id, user_name=user_name)
            if ok_s:
                st.success(f"✅ {msg_s}")
                st.rerun()
            else:
                st.error(msg_s)

    with a4:
        ch_status = reminder_scheduler.get_delivery_channel_status()
        api_ready = ch_status["whatsapp_api"]["configured"] and wa_link_ok
        if st.button(
            "📡 Send via WhatsApp API",
            disabled=not api_ready,
            use_container_width=True,
            help="Requires authorised WhatsApp Business API credentials in Settings" if not api_ready else "Dispatch directly via configured WhatsApp Business API",
            key=f"vc_btn_api_{template_type}_{qid}_{sel_vid}"
        ):
            ok_api, err_api = reminder_scheduler._send_whatsapp_business_api(edited_msg, wa_num, database.get_settings())
            if ok_api:
                cid = last_comm_id or database.create_vendor_communication({
                    "quotation_id": qid,
                    "quotation_revision": q_ctx["revision"],
                    "booking_id": booking_id,
                    "vendor_id": v_grp["vendor_id"],
                    "vendor_name": v_grp["vendor_name"],
                    "service_ids": [s["service_id"] for s in selected_services],
                    "message_type": template_type,
                    "message_content": edited_msg,
                    "whatsapp_number": wa_num,
                    "generated_by": user_name
                })
                database.mark_vendor_communication_sent(cid, user_name=user_name, channel_note="Delivered via WhatsApp Business API")
                st.success(f"✅ Dispatched via WhatsApp Business API & logged ({cid})!")
                st.rerun()
            else:
                st.error(f"❌ WhatsApp API delivery failed: {err_api}")

    # Inline Quick Record Vendor Reply & Status Update
    if last_comm_id:
        with st.expander(f"📩 Record Vendor Reply / Update Status for {last_comm_id}", expanded=False):
            r_c1, r_c2 = st.columns([2.2, 1.2])
            with r_c1:
                reply_txt = st.text_area("Vendor Reply Summary", placeholder="e.g. Confirmed available at net THB 2,200 / Voucher #9981", key=f"vc_rep_txt_{last_comm_id}")
            with r_c2:
                next_stat = st.selectbox("Update Service Status", database.VENDOR_COMM_STATUSES, index=2, key=f"vc_rep_st_{last_comm_id}")
                rep_rem = st.text_input("Internal Remarks", key=f"vc_rep_rm_{last_comm_id}")
            if st.button("💾 Save Vendor Reply & Update Status", type="primary", key=f"vc_rep_btn_{last_comm_id}"):
                if not reply_txt.strip():
                    st.error("Please enter the vendor's reply details.")
                else:
                    ok_r, msg_r = database.record_vendor_communication_reply(
                        last_comm_id, reply_txt, new_service_status=next_stat, user_name=user_name, remarks=rep_rem
                    )
                    if ok_r:
                        st.success(f"✅ {msg_r}")
                        st.rerun()
                    else:
                        st.error(msg_r)


def render_vendor_communication():
    user = _current_user()
    user_role = user.get("role", "Sales Executive")
    user_name = user.get("employee_name", "Staff")
    can_view_cost = _can_view_vendor_costs(user_role)
    can_confirm = _can_confirm_booking(user_role)
    can_approve_cost = _can_approve_vendor_cost(user_role)

    st.markdown("""
        <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 16px 20px; border-radius: 8px; color: white; margin-bottom: 16px;">
            <div style="font-size: 20px; font-weight: 700;">💬 Operations &rarr; Vendor Communication & Reconfirmation</div>
            <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Quotation-Driven WhatsApp Messaging &bull; Vendor-Wise Grouping &bull; Availability, Confirmation, Negotiation & 5/4-Day Reminders</div>
        </div>
    """, unsafe_allow_html=True)

    # =========================================================================
    # SUBSECTION 1: SELECT SAVED QUOTATION (Section 3)
    # =========================================================================
    all_quotes = database.get_quotations(limit=300)
    if not all_quotes:
        st.info("No saved quotations found. Create and save a quotation first in **Create Quotation**.")
        return

    q_search_col, q_sel_col, q_ref_col = st.columns([1.4, 2.8, 0.8])
    with q_search_col:
        q_search = st.text_input("🔍 Filter Quotations", placeholder="Quote ID, Guest, Dest...", key="vc_q_search")
    filtered_quotes = [
        q for q in all_quotes
        if not q_search or any(
            q_search.strip().lower() in str(q.get(k, "")).lower()
            for k in ("quotation_id", "client_name", "agent_name", "destination", "status")
        )
    ]
    if not filtered_quotes:
        st.warning("No quotations match your filter.")
        return

    q_ids = [q["quotation_id"] for q in filtered_quotes]
    pre_qid = st.session_state.pop("vc_preselect_qid", None)
    if pre_qid and pre_qid in q_ids:
        st.session_state["vc_active_qid"] = pre_qid
    cur_qid = st.session_state.get("vc_active_qid")
    if cur_qid not in q_ids:
        cur_qid = q_ids[0]
        st.session_state["vc_active_qid"] = cur_qid

    q_label_map = {
        q["quotation_id"]: f"{q['quotation_id']} — {q.get('client_name')} | {q.get('destination')} | {q.get('travel_start_date')} [{q.get('status')}]"
        for q in filtered_quotes
    }
    with q_sel_col:
        sel_qid = st.selectbox(
            "1. Select Saved Quotation ID *",
            q_ids,
            index=q_ids.index(cur_qid),
            format_func=lambda x: q_label_map[x],
            key="vc_qid_dropdown"
        )
        st.session_state["vc_active_qid"] = sel_qid
    with q_ref_col:
        st.write("")
        st.write("")
        force_sync = st.button("🔄 Re-Sync", use_container_width=True, help="Re-extract unconfirmed services from saved quotation")

    q_ctx = vendor_comm_engine.build_quotation_context(sel_qid)
    if not q_ctx:
        st.error("Unable to load saved quotation details.")
        return

    if not hasattr(database, "extract_quotation_vendor_services"):
        importlib.reload(database)
    if not hasattr(database, "extract_quotation_vendor_services"):
        st.error(
            "⚠️ **Deployment Out of Sync:** Your server is running an older `database.py` that is missing the Vendor Communication backend functions. "
            "Please upload the latest `database.py` to GitHub and click **Manage app → Reboot app** on Streamlit Cloud."
        )
        return

    services = database.extract_quotation_vendor_services(sel_qid, force_refresh=force_sync)
    vendor_groups = vendor_comm_engine.group_services_by_vendor(services)
    suppliers = database.get_master_data("supplier_master")
    active_suppliers = [s for s in suppliers if str(s.get("status", "Active")).lower() != "inactive"]

    # Automatic Quotation Summary Banner (flat HTML without blank indented lines so Markdown never treats it as a code block)
    bkg_badge = (
        f'<span style="background:#dcfce7; color:#166534; padding:2px 8px; border-radius:10px; font-size:11px; font-weight:700; margin-left:4px;">Booking: {q_ctx["booking_id"]}</span>'
        if q_ctx.get("booking_id") else ""
    )
    summary_html = (
        '<div style="background:#ffffff; border:1px solid #cbd5e1; border-left:5px solid #0b3c5d; border-radius:8px; padding:12px 16px; margin-bottom:12px; font-size:12.5px;">'
        '<div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">'
        '<div>'
        f'<b style="color:#0b3c5d; font-size:14px;">{q_ctx["quotation_id"]}</b>'
        f'<span style="background:#e0f2fe; color:#0369a1; padding:2px 8px; border-radius:10px; font-size:11px; font-weight:700; margin-left:6px;">Rev R{q_ctx["revision"]}</span>'
        f'<span style="background:#fef3c7; color:#92400e; padding:2px 8px; border-radius:10px; font-size:11px; font-weight:700; margin-left:4px;">{q_ctx["status"]}</span>'
        f'{bkg_badge}'
        '</div>'
        f'<div style="color:#475569;">Date: <b>{q_ctx["quotation_date"]}</b> &bull; Currency: <b>{q_ctx["currency"]}</b></div>'
        '</div>'
        '<div style="margin-top:8px; display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:8px; color:#334155;">'
        f'<div>👤 <b>Lead Passenger:</b> {q_ctx["client_name"]}</div>'
        f'<div>🏢 <b>Agent / Partner:</b> {q_ctx["agent_name"]}</div>'
        f'<div>📅 <b>Travel:</b> {q_ctx["travel_period_display"]} ({q_ctx["total_days"]}D/{q_ctx["total_nights"]}N)</div>'
        f'<div>👥 <b>Guests:</b> {q_ctx["adults"]}A, {q_ctx["children"]}C, {q_ctx["infants"]}I</div>'
        f'<div>🗺️ <b>Destinations:</b> {q_ctx["destination_summary"]}</div>'
        '</div>'
        '</div>'
    )
    st.markdown(summary_html, unsafe_allow_html=True)

    # =========================================================================
    # QUOTATION REVISION IMPACT CONTROL (Section 11)
    # =========================================================================
    family_versions = database.get_quotation_versions(q_ctx["base_id"])
    if len(family_versions) >= 2 and q_ctx["revision"] > 0:
        prev_v = next((v for v in reversed(family_versions) if int(v.get("revision", 0)) < q_ctx["revision"]), None)
        if prev_v:
            impact = database.compare_quotation_revisions_for_vendor_impact(prev_v["quotation_id"], sel_qid)
            if impact["has_changes"]:
                with st.expander(f"🔀 Revision Impact Alert: {prev_v['quotation_id']} → {sel_qid} ({len(impact['changes'])} change(s) detected)", expanded=impact["requires_reconfirmation"]):
                    for ch in impact["changes"]:
                        st.markdown(f"- **{ch['category']}:** `{ch['old']}` → `{ch['new']}`")
                    if impact["requires_reconfirmation"]:
                        st.error(
                            f"⚠️ **Confirmed Vendor Bookings Affected!** Previous revision `{prev_v['quotation_id']}` has "
                            f"**{len(impact['affected_confirmed_bookings'])}** confirmed duty sheet(s) / **{len(impact['affected_confirmed_services'])}** confirmed service(s). "
                            "Confirmed vendor bookings are NEVER silently modified — send a revised Booking Confirmation / Reconfirmation Reminder to affected vendors."
                        )
                    else:
                        st.info("ℹ️ No confirmed vendor bookings exist on the prior revision. Pending draft communications can be safely generated for this revision.")

    # =========================================================================
    # 6 OPERATIONAL TABS (Subsections 2 through 7)
    # =========================================================================
    t_sum, t_avail, t_conf, t_neg, t_reconf, t_hist = st.tabs([
        "2. Vendor-Wise Summary",
        "3. Availability Enquiry",
        "4. Booking Confirmation",
        "5. Rate Negotiation",
        "6. Reconfirmation Reminder",
        "7. Communication History"
    ])

    # =========================================================================
    # TAB 1: VENDOR-WISE SERVICE SUMMARY & ASSIGNMENT (Section 4, 6, 8, 9)
    # =========================================================================
    with t_sum:
        st.markdown("#### 📊 Vendor-Wise Service Dashboard")
        if not services:
            st.info("No services found inside this quotation.")
        else:
            tbl_rows = []
            for s in services:
                row_d = {
                    "Service ID": s["service_id"],
                    "Vendor": s.get("vendor_name") or "⚠️ Vendor Not Assigned",
                    "WhatsApp": s.get("vendor_whatsapp") or "Missing",
                    "Category": s["service_category"],
                    "Service": s["service_name"],
                    "Destination": s.get("destination", ""),
                    "Service Date": s.get("service_date", ""),
                    "Status": s.get("comm_status", "Not Contacted")
                }
                if can_view_cost:
                    row_d[f"Vendor Cost ({q_ctx['currency']})"] = f"{float(s.get('final_agreed_rate') or s.get('current_vendor_cost') or 0.0):,.2f}"
                tbl_rows.append(row_d)
            st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True)

            # Vendor Assignment & Mapping Panel (for Unassigned or Re-assignment)
            st.markdown("##### 🏢 Vendor Assignment & Per-Service Status Management")
            for s in services:
                is_unassigned = not bool(s.get("vendor_id"))
                border_color = "#f59e0b" if is_unassigned else "#cbd5e1"
                with st.container(border=True):
                    vc1, vc2, vc3, vc4 = st.columns([2.2, 2.0, 1.5, 1.1])
                    with vc1:
                        st.markdown(f"**{s['service_id']} • {s['service_category']}:** {s['service_name']}")
                        st.caption(f"📍 {s.get('destination','')} | 📅 {s.get('service_date','')} | Current Vendor: **{s.get('vendor_name') or 'Vendor Not Assigned'}**")
                    with vc2:
                        sup_opts = ["-- Select Vendor from Master --"] + [
                            f"{sup['supplier_id']} — {sup['supplier_name']} ({sup.get('service_type','')}, {sup.get('destination','')})"
                            for sup in active_suppliers
                        ]
                        cur_s_idx = 0
                        for idx_sp, opt_sp in enumerate(sup_opts):
                            if s.get("vendor_id") and opt_sp.startswith(s["vendor_id"]):
                                cur_s_idx = idx_sp
                                break
                        picked_sup = st.selectbox("Assign Vendor", sup_opts, index=cur_s_idx, key=f"vc_asg_sup_{sel_qid}_{s['service_id']}", label_visibility="collapsed")
                        save_map_chk = st.checkbox("Save mapping for future quotes", value=False, key=f"vc_asg_map_{sel_qid}_{s['service_id']}")
                    with vc3:
                        cur_st = s.get("comm_status", "Not Contacted")
                        st_idx = database.VENDOR_COMM_STATUSES.index(cur_st) if cur_st in database.VENDOR_COMM_STATUSES else 0
                        picked_stat = st.selectbox("Status", database.VENDOR_COMM_STATUSES, index=st_idx, key=f"vc_asg_stat_{sel_qid}_{s['service_id']}", label_visibility="collapsed")
                    with vc4:
                        if st.button("💾 Apply", use_container_width=True, key=f"vc_asg_btn_{sel_qid}_{s['service_id']}"):
                            if picked_sup != "-- Select Vendor from Master --":
                                new_vid = picked_sup.split(" — ")[0]
                                database.assign_vendor_to_service(sel_qid, s["service_id"], new_vid, save_mapping=save_map_chk, user_name=user_name)
                            if picked_stat != cur_st:
                                database.update_vendor_service_status(sel_qid, s["service_id"], picked_stat, user_name=user_name)
                            st.success(f"Updated {s['service_id']}!")
                            st.rerun()

            # Grouped Vendor Cards Preview
            st.markdown("##### 📦 Grouped by Vendor (Strictly Isolated per Vendor)")
            for vid, grp in vendor_groups.items():
                badge = "⚠️ Unassigned" if grp["is_unassigned"] else f"✅ {grp.get('vendor_whatsapp') or 'No WhatsApp'}"
                st.markdown(f"**{grp['vendor_name']}** ({badge}) — {len(grp['services'])} service(s): " + ", ".join(x["service_name"] for x in grp["services"]))

    # =========================================================================
    # TABS 2-5: THE FOUR WHATSAPP TEMPLATES
    # =========================================================================
    with t_avail:
        st.markdown("#### 📨 Template 1 – Availability Enquiry")
        _render_template_workspace("Availability Enquiry", q_ctx, vendor_groups, user, can_view_cost, can_confirm, can_approve_cost)

    with t_conf:
        st.markdown("#### ✅ Template 2 – Booking Confirmation")
        _render_template_workspace("Booking Confirmation", q_ctx, vendor_groups, user, can_view_cost, can_confirm, can_approve_cost)

    with t_neg:
        st.markdown("#### 💰 Template 3 – Rate Negotiation")
        _render_template_workspace("Rate Negotiation", q_ctx, vendor_groups, user, can_view_cost, can_confirm, can_approve_cost)

    with t_reconf:
        st.markdown("#### 🔔 Template 4 – Reconfirmation Reminder (5-Day & 4-Day Schedule)")
        _render_template_workspace("Reconfirmation Reminder", q_ctx, vendor_groups, user, can_view_cost, can_confirm, can_approve_cost)

    # =========================================================================
    # TAB 6: IMMUTABLE COMMUNICATION HISTORY & REPLY TRACKER (Section 12)
    # =========================================================================
    with t_hist:
        st.markdown("#### 📜 Vendor Communication History (Immutable Audit Log)")
        hc1, hc2 = st.columns([1.8, 2.2])
        with hc1:
            scope = st.radio("History Scope", ["Selected Quotation Only", "All Quotations"], horizontal=True, key="vc_hist_scope")
        with hc2:
            mtype_filter = st.selectbox("Filter by Message Type", ["All"] + database.VENDOR_MESSAGE_TYPES, key="vc_hist_mtype")

        comm_records = database.get_vendor_communications(
            quotation_id=sel_qid if scope == "Selected Quotation Only" else None,
            limit=200
        )
        if mtype_filter != "All":
            comm_records = [c for c in comm_records if c.get("message_type") == mtype_filter]

        if not comm_records:
            st.info("No vendor communications logged yet for this scope.")
        else:
            df_comm = pd.DataFrame([{
                "Comm ID": c["comm_id"],
                "Quotation ID": c["quotation_id"],
                "Rev": f"R{c.get('quotation_revision', 0)}",
                "Booking ID": c.get("booking_id") or "-",
                "Vendor": c.get("vendor_name") or "-",
                "Services": ", ".join(c.get("service_ids") or []),
                "Message Type": c["message_type"],
                "WhatsApp": c.get("whatsapp_number") or "-",
                "Generated Date": c["generated_date"],
                "Generated By": c.get("generated_by") or "-",
                "Sent Status": c.get("sent_status") or "Generated",
                "Vendor Reply": c.get("vendor_reply") or "-",
                "Reply Date": c.get("reply_date") or "-"
            } for c in comm_records])
            st.dataframe(df_comm, use_container_width=True, height=300)

            st.markdown("##### 🔍 Inspect Message / Mark Sent / Record Vendor Reply")
            comm_opts = [f"{c['comm_id']} | {c['vendor_name']} | {c['message_type']} | {c['sent_status']}" for c in comm_records]
            sel_c_str = st.selectbox("Select Communication Record", comm_opts, key="vc_hist_sel_comm")
            sel_comm = comm_records[comm_opts.index(sel_c_str)]

            st.text_area("Saved Message Content (Read-Only Immutable Snapshot)", value=sel_comm["message_content"], height=180, disabled=True, key=f"vc_hist_ro_{sel_comm['comm_id']}")
            hc_a1, hc_a2 = st.columns([1.2, 2.8])
            with hc_a1:
                if sel_comm.get("sent_status") == "Generated":
                    if st.button("✅ Mark Selected as Sent", type="primary", use_container_width=True, key=f"vc_hist_ms_{sel_comm['comm_id']}"):
                        database.mark_vendor_communication_sent(sel_comm["comm_id"], user_name=user_name)
                        st.success("Marked as Sent!")
                        st.rerun()
            with hc_a2:
                with st.form(f"form_hist_reply_{sel_comm['comm_id']}"):
                    rep_body = st.text_input("Record Vendor Reply", value=sel_comm.get("vendor_reply") or "", placeholder="Enter vendor response / voucher ref / revised quote...")
                    rc_sub1, rc_sub2 = st.columns(2)
                    rep_status = rc_sub1.selectbox("Update Service Status", database.VENDOR_COMM_STATUSES, index=2)
                    rep_notes = rc_sub2.text_input("Remarks", value=sel_comm.get("remarks") or "")
                    if st.form_submit_button("💾 Save Vendor Reply", use_container_width=True):
                        if rep_body.strip():
                            database.record_vendor_communication_reply(sel_comm["comm_id"], rep_body, new_service_status=rep_status, user_name=user_name, remarks=rep_notes)
                            st.success("Vendor reply logged in immutable history!")
                            st.rerun()
                        else:
                            st.error("Vendor reply cannot be empty.")

        # Full Append-Only Audit Log
        audit_rows = database.get_vendor_communication_history(
            quotation_id=sel_qid if scope == "Selected Quotation Only" else None,
            limit=300
        )
        if audit_rows:
            with st.expander(f"🧾 Complete Append-Only Audit Trail ({len(audit_rows)} event(s))", expanded=False):
                st.dataframe(pd.DataFrame(audit_rows)[[
                    "history_id", "comm_id", "quotation_id", "service_id", "vendor_name",
                    "message_type", "action_type", "action_by", "sent_status", "vendor_reply", "created_at"
                ]], use_container_width=True)
