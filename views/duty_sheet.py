"""
TRIPTOASIA DMC - OPERATIONS: DUTY SHEET & VENDOR MANAGEMENT MODULE
File: views/duty_sheet.py
Implements Module 9 (A-I):
  - Duty Sheet generation from confirmed bookings/quotations + manual service entry
  - Complete Duty Sheet dashboard with filters & KPIs
  - Printable HTML & downloadable PDF / CSV / Excel duty sheets
  - Daily operational editor for vendor confirmation, booking & payment status
  - 8-Item Reconfirmation Checklist enforcement (with authorised Admin exception)
  - Automated Vendor Reconfirmation Reminders (4-5 days prior) & Reminder History Audit
"""

import importlib
import io
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st

import database
import models
import pdf_generator
import reminder_scheduler

if not hasattr(database, "get_duty_sheets"):
    database = importlib.reload(database)


def _current_user():
    return st.session_state.get("user") or {"employee_name": "Operations Desk", "role": "Reservation Staff"}


def render_duty_sheet():
    user = _current_user()
    user_role = user.get("role", "Reservation Staff")
    user_name = user.get("employee_name", "Operations Desk")
    is_admin_or_mgr = user_role in ("Super Admin", "Admin", "Sales Manager")

    st.markdown("""
        <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 16px 20px; border-radius: 8px; color: white; margin-bottom: 16px;">
            <div style="font-size: 20px; font-weight: 700;">📋 Operations &rarr; Duty Sheet & Vendor Management</div>
            <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Confirmed Service Schedules &bull; Vendor Reconfirmation Checklist &bull; Automated 4–5 Day Reminders</div>
        </div>
    """, unsafe_allow_html=True)

    # Idempotently evaluate due in-app reminders on dashboard load (deduplicated)
    if not st.session_state.get("_duty_rem_checked_today") == date.today().isoformat():
        try:
            reminder_scheduler.run_reminder_cycle(retry_failed=False)
            st.session_state["_duty_rem_checked_today"] = date.today().isoformat()
        except Exception as e:
            print(f"[duty_sheet] reminder check notice: {e}")

    all_duties = database.get_duty_sheets()
    due_items = database.get_due_reconfirmation_duty_sheets()
    settings = database.get_settings()
    rem_days = int(settings.get("REMINDER_DAYS_BEFORE", 5) or 5)
    users_list = database.get_users()
    staff_names = list(dict.fromkeys(["Operations Desk"] + [u["employee_name"] for u in users_list if u.get("employee_name")]))
    suppliers = database.get_master_data("supplier_master")
    dests = database.get_master_data("destination_master")

    # =========================================================================
    # KPI SUMMARY STRIP (Module 9E)
    # =========================================================================
    total_confirmed = sum(1 for d in all_duties if d.get("booking_status") in ("Confirmed", "Reconfirmed"))
    pending_vendor = sum(1 for d in all_duties if d.get("booking_status") not in ("Cancelled", "Completed") and d.get("vendor_confirmation_status") in ("Not Contacted", "Contacted", "Awaiting Reply", "Issue / Discrepancy"))
    reconf_due = len(due_items)
    completed_cnt = sum(1 for d in all_duties if d.get("booking_status") == "Completed")
    cancelled_cnt = sum(1 for d in all_duties if d.get("booking_status") == "Cancelled")

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Confirmed Services", total_confirmed)
    k2.metric("Pending Vendor Confirm", pending_vendor)
    k3.metric("Reconfirmation Due", reconf_due, delta=f"{rem_days}d window", delta_color="inverse" if reconf_due > 0 else "off")
    k4.metric("Completed Services", completed_cnt)
    k5.metric("Cancelled Services", cancelled_cnt)

    # =========================================================================
    # IN-APP RECONFIRMATION REMINDERS BANNER (Module 9F & 9G)
    # =========================================================================
    if due_items:
        with st.expander(f"🔔 Active Vendor Reconfirmation Reminders Due ({len(due_items)})", expanded=True):
            for di in due_items:
                msg = reminder_scheduler.build_reconfirmation_message(di)
                st.warning(f"**[{di['booking_id']} | {di['duty_sheet_id']}]** (Assigned: **{di.get('assigned_staff', 'Operations Desk')}** | Service: `{di['travel_date']}` | Reminder Date: `{di.get('reminder_date')}`)\n\n{msg}")

    tab_dash, tab_edit, tab_gen, tab_rem = st.tabs([
        "📊 Duty Sheet Dashboard & Export",
        "✅ Update Service & Reconfirmation Checklist",
        "⚡ Generate from Confirmed Bookings / Add Service",
        "🔔 Automated Reminders & Delivery History"
    ])

    # =========================================================================
    # TAB 1: DUTY SHEET DASHBOARD, FILTERS & PRINTABLE EXPORTS (Module 9E)
    # =========================================================================
    with tab_dash:
        st.markdown("#### 🔍 Filter Operational Duty Sheets")
        fc1, fc2, fc3, fc4 = st.columns(4)
        with fc1:
            use_date_filter = st.checkbox("Filter by Travel Date Range", value=False, key="ds_use_dfilt")
            if use_date_filter:
                d_from = st.date_input("From Date", value=date.today(), key="ds_dfrom")
                d_to = st.date_input("To Date", value=date.today() + timedelta(days=30), key="ds_dto")
            else:
                d_from, d_to = None, None
        with fc2:
            dest_opts = ["All"] + list(dict.fromkeys([d["destination_name"] for d in dests] + [x.get("destination", "") for x in all_duties if x.get("destination")]))
            f_dest = st.selectbox("Destination", dest_opts, key="ds_fdest")
            f_bkg = st.text_input("Booking ID / Quote / Guest", placeholder="e.g. BKG-2026, Rajesh", key="ds_fbkg")
        with fc3:
            vendor_opts = ["All"] + list(dict.fromkeys([x.get("vendor_name", "") for x in all_duties if x.get("vendor_name")]))
            f_vendor = st.selectbox("Vendor", vendor_opts, key="ds_fvend")
            f_svc = st.selectbox("Service Category", ["All"] + database.DUTY_SERVICE_CATEGORIES, key="ds_fsvc")
        with fc4:
            f_vstat = st.selectbox("Vendor Confirmation Status", ["All"] + database.VENDOR_CONFIRMATION_STATUSES, key="ds_fvstat")
            f_staff = st.selectbox("Assigned Staff", ["All"] + staff_names, key="ds_fstaff")

        filtered = database.get_duty_sheets({
            "date_from": d_from,
            "date_to": d_to,
            "destination": f_dest,
            "booking_id": f_bkg,
            "vendor": f_vendor,
            "service_category": f_svc,
            "vendor_confirmation_status": f_vstat,
            "assigned_staff": f_staff
        })

        if not filtered:
            st.info("No duty sheet entries found matching your filters. Confirm a quotation or generate a duty sheet in Tab 3.")
        else:
            rows_disp = []
            for r in filtered:
                chk = r.get("checklist", [])
                chk_done = sum(1 for it in chk if it.get("checked"))
                rows_disp.append({
                    "Duty ID": r["duty_sheet_id"],
                    "Booking ID": r["booking_id"],
                    "Quote ID": r["quotation_id"],
                    "Travel Date": r["travel_date"],
                    "Time": f"{r.get('pickup_time','')}-{r.get('end_time','')}".strip("-"),
                    "Destination": r.get("destination", ""),
                    "Passenger": r.get("passenger_name", ""),
                    "Pax": f"{r.get('adults',0)}A/{r.get('children',0)}C/{r.get('infants',0)}I",
                    "Category": r.get("service_category", ""),
                    "Activity / Service": r.get("activity_attraction") or r.get("hotel_name", ""),
                    "Vehicle": f"{r.get('vehicle_quantity',0)}x {r.get('vehicle_type','')}" if r.get("vehicle_type") else "-",
                    "Vendor": r.get("vendor_name", ""),
                    "Booking Status": r.get("booking_status", ""),
                    "Vendor Status": r.get("vendor_confirmation_status", ""),
                    "Checklist": f"{chk_done}/{len(chk)}",
                    "Reminder Date": r.get("reminder_date", ""),
                    "Staff": r.get("assigned_staff", ""),
                    "Payment": r.get("payment_status", "")
                })
            df_ds = pd.DataFrame(rows_disp)
            st.dataframe(df_ds, use_container_width=True, height=380)

            # Printable & Downloadable Duty Sheets
            st.markdown("##### 🖨️ Export & Print Duty Sheet")
            ex1, ex2, ex3, ex4 = st.columns(4)
            filter_desc = f"Dest: {f_dest} | Vendor: {f_vendor} | Status: {f_vstat}"
            with ex1:
                try:
                    ds_pdf = pdf_generator.generate_duty_sheet_pdf(filtered, filter_summary=filter_desc)
                    st.download_button("⬇️ Download PDF Duty Sheet", data=ds_pdf, file_name=f"DutySheet_{date.today().isoformat()}.pdf", mime="application/pdf", use_container_width=True)
                except Exception as pe:
                    st.error(f"PDF error: {pe}")
            with ex2:
                ds_html = pdf_generator.generate_duty_sheet_html(filtered, filter_summary=filter_desc)
                st.download_button("🖨️ Download Printable HTML", data=ds_html.encode("utf-8"), file_name=f"DutySheet_{date.today().isoformat()}.html", mime="text/html", use_container_width=True)
            with ex3:
                st.download_button("📄 Download CSV", data=df_ds.to_csv(index=False).encode("utf-8"), file_name=f"DutySheet_{date.today().isoformat()}.csv", mime="text/csv", use_container_width=True)
            with ex4:
                xbuf = io.BytesIO()
                with pd.ExcelWriter(xbuf, engine="openpyxl") as writer:
                    df_ds.to_excel(writer, sheet_name="Duty_Sheet", index=False)
                st.download_button("📊 Download Excel (.xlsx)", data=xbuf.getvalue(), file_name=f"DutySheet_{date.today().isoformat()}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

    # =========================================================================
    # TAB 2: UPDATE SERVICE & 8-ITEM RECONFIRMATION CHECKLIST (Module 9A,C,D,I)
    # =========================================================================
    with tab_edit:
        st.markdown("#### ✅ Daily Operations Update & Vendor Reconfirmation Checklist")
        if not all_duties:
            st.info("No duty sheet records available to update yet.")
        else:
            ds_opts = [
                f"{r['duty_sheet_id']} | {r['booking_id']} | {r['travel_date']} | {r.get('activity_attraction') or r.get('hotel_name', '')} ({r.get('vendor_confirmation_status')})"
                for r in all_duties
            ]
            sel_ds_str = st.selectbox("Select Duty Sheet Service to Manage", ds_opts, key="ds_sel_edit")
            sel_ds_id = sel_ds_str.split(" | ")[0]
            rec = database.get_duty_sheet_by_id(sel_ds_id)

            if rec:
                st.markdown(f"""
                    <div style="background:#f8fafc; border-left:4px solid #0b3c5d; padding:10px 14px; border-radius:6px; margin-bottom:12px; font-size:12.5px;">
                        <b>{rec['duty_sheet_id']}</b> &bull; Booking: <b>{rec['booking_id']}</b> &bull; Quote: <code>{rec['quotation_id']}</code> &bull;
                        Passenger: <b>{rec.get('passenger_name')}</b> ({rec.get('adults',0)}A, {rec.get('children',0)}C, {rec.get('infants',0)}I) &bull;
                        Reminder Date: <b>{rec.get('reminder_date') or 'N/A'}</b>
                    </div>
                """, unsafe_allow_html=True)

                e1, e2, e3 = st.columns(3)
                with e1:
                    u_travel_date = st.date_input("Travel Date", value=models.parse_date_safe(rec.get("travel_date"), date.today()), key=f"ed_dt_{sel_ds_id}")
                    u_dest = st.text_input("Destination", value=rec.get("destination", ""), key=f"ed_dest_{sel_ds_id}")
                    u_cat = st.selectbox("Service Category", database.DUTY_SERVICE_CATEGORIES, index=database.DUTY_SERVICE_CATEGORIES.index(rec.get("service_category")) if rec.get("service_category") in database.DUTY_SERVICE_CATEGORIES else 0, key=f"ed_cat_{sel_ds_id}")
                    u_activity = st.text_input("Activity / Attraction", value=rec.get("activity_attraction", ""), key=f"ed_act_{sel_ds_id}")
                    u_hotel = st.text_input("Hotel", value=rec.get("hotel_name", ""), key=f"ed_htl_{sel_ds_id}")
                    u_pickup = st.text_input("Pickup Location", value=rec.get("pickup_location", ""), key=f"ed_pu_{sel_ds_id}")
                    u_drop = st.text_input("Drop Location", value=rec.get("drop_location", ""), key=f"ed_dr_{sel_ds_id}")
                with e2:
                    u_ptime = st.text_input("Pickup Time (HH:MM)", value=rec.get("pickup_time", ""), key=f"ed_pt_{sel_ds_id}")
                    u_etime = st.text_input("End Time (HH:MM)", value=rec.get("end_time", ""), key=f"ed_et_{sel_ds_id}")
                    u_vtype = st.text_input("Vehicle Type", value=rec.get("vehicle_type", ""), key=f"ed_vt_{sel_ds_id}")
                    u_vqty = st.number_input("Number of Vehicles", min_value=0, max_value=50, value=int(rec.get("vehicle_quantity") or 0), key=f"ed_vq_{sel_ds_id}")
                    u_vname = st.text_input("Vendor Name", value=rec.get("vendor_name", ""), key=f"ed_vn_{sel_ds_id}")
                    u_vcontact = st.text_input("Vendor Contact", value=rec.get("vendor_contact", ""), key=f"ed_vc_{sel_ds_id}")
                    u_vcost = st.number_input(f"Vendor Cost ({rec.get('currency','THB')})", min_value=0.0, value=float(rec.get("vendor_cost") or 0.0), key=f"ed_cost_{sel_ds_id}")
                with e3:
                    u_sell = st.number_input(f"Customer Selling Price ({rec.get('currency','THB')})", min_value=0.0, value=float(rec.get("customer_selling_price") or 0.0), key=f"ed_sell_{sel_ds_id}")
                    u_bstat = st.selectbox("Booking Status", database.BOOKING_STATUSES, index=database.BOOKING_STATUSES.index(rec.get("booking_status")) if rec.get("booking_status") in database.BOOKING_STATUSES else 3, key=f"ed_bs_{sel_ds_id}")
                    u_vstat = st.selectbox("Vendor Confirmation Status", database.VENDOR_CONFIRMATION_STATUSES, index=database.VENDOR_CONFIRMATION_STATUSES.index(rec.get("vendor_confirmation_status")) if rec.get("vendor_confirmation_status") in database.VENDOR_CONFIRMATION_STATUSES else 0, key=f"ed_vs_{sel_ds_id}")
                    u_pstat = st.selectbox("Payment Status", database.PAYMENT_STATUSES, index=database.PAYMENT_STATUSES.index(rec.get("payment_status")) if rec.get("payment_status") in database.PAYMENT_STATUSES else 0, key=f"ed_ps_{sel_ds_id}")
                    cur_stf = rec.get("assigned_staff") or "Operations Desk"
                    if cur_stf not in staff_names:
                        staff_names.append(cur_stf)
                    u_staff = st.selectbox("Assigned Staff Member", staff_names, index=staff_names.index(cur_stf), key=f"ed_stf_{sel_ds_id}")
                    u_rem = st.text_area("Operational Remarks", value=rec.get("remarks", ""), height=95, key=f"ed_rem_{sel_ds_id}")

                # 8-Item Reconfirmation Checklist (Module 9I)
                st.markdown("##### 📋 Vendor Reconfirmation Checklist (Required before marking 'Reconfirmed')")
                chk_list = rec.get("checklist") or database.get_default_checklist()
                updated_chk = []
                cc1, cc2 = st.columns(2)
                for idx_c, item in enumerate(chk_list):
                    target_col = cc1 if idx_c < 4 else cc2
                    with target_col:
                        is_chk = st.checkbox(item["label"], value=bool(item.get("checked")), key=f"chk_{sel_ds_id}_{item['key']}")
                        updated_chk.append({"key": item["key"], "label": item["label"], "checked": is_chk})

                all_checked = all(x["checked"] for x in updated_chk)
                if all_checked:
                    st.success("✅ All 8 reconfirmation checklist items completed. Eligible to mark as **Reconfirmed**.")
                else:
                    rem_cnt = sum(1 for x in updated_chk if not x["checked"])
                    st.info(f"ℹ️ {rem_cnt} checklist item(s) remaining before this service can be marked **Reconfirmed**.")

                # Authorised Exception Override (Admin / Manager only)
                exc_approved = bool(rec.get("exception_approved"))
                exc_reason = rec.get("exception_reason") or ""
                if not all_checked and is_admin_or_mgr:
                    with st.expander("🔓 Authorised Exception Override (Admin / Manager Only)", expanded=False):
                        exc_approved = st.checkbox("Approve Reconfirmation Exception", value=exc_approved, key=f"exc_chk_{sel_ds_id}")
                        exc_reason = st.text_input("Exception Reason (Required if approved)", value=exc_reason, key=f"exc_rsn_{sel_ds_id}")

                btn_u1, btn_u2 = st.columns([2.5, 1.0])
                with btn_u1:
                    if st.button("💾 Save Duty Sheet & Checklist Updates", type="primary", use_container_width=True, key=f"btn_save_ds_{sel_ds_id}"):
                        ok, msg = database.update_duty_sheet(
                            sel_ds_id,
                            {
                                "travel_date": u_travel_date,
                                "destination": u_dest,
                                "service_category": u_cat,
                                "activity_attraction": u_activity,
                                "hotel_name": u_hotel,
                                "pickup_location": u_pickup,
                                "drop_location": u_drop,
                                "pickup_time": u_ptime,
                                "end_time": u_etime,
                                "vehicle_type": u_vtype,
                                "vehicle_quantity": int(u_vqty),
                                "vendor_name": u_vname,
                                "vendor_contact": u_vcontact,
                                "vendor_cost": float(u_vcost),
                                "customer_selling_price": float(u_sell),
                                "booking_status": u_bstat,
                                "vendor_confirmation_status": u_vstat,
                                "payment_status": u_pstat,
                                "assigned_staff": u_staff,
                                "remarks": u_rem,
                                "checklist": updated_chk,
                                "exception_approved": 1 if exc_approved else 0,
                                "exception_reason": exc_reason
                            },
                            user_role=user_role,
                            user_name=user_name
                        )
                        if ok:
                            st.success(f"✅ {msg}")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")
                with btn_u2:
                    if rec.get("quotation_id") and rec.get("quotation_id") != "MANUAL":
                        if st.button("💬 Vendor WhatsApp", use_container_width=True, key=f"btn_vc_ds_{sel_ds_id}"):
                            st.session_state["vc_preselect_qid"] = rec["quotation_id"]
                            st.session_state["nav_redirect"] = "💬 Operations: Vendor Communication"
                            st.rerun()
                    if is_admin_or_mgr and st.button("🗑️ Delete Service", use_container_width=True, key=f"btn_del_ds_{sel_ds_id}"):
                        database.delete_duty_sheet(sel_ds_id)
                        st.success(f"Deleted {sel_ds_id}.")
                        st.rerun()

    # =========================================================================
    # TAB 3: GENERATE FROM CONFIRMED QUOTATION OR ADD MANUAL SERVICE
    # =========================================================================
    with tab_gen:
        st.markdown("#### ⚡ Generate Duty Sheet from Confirmed Quotation")
        all_quotes = database.get_quotations(limit=200)
        confirmed_quotes = [q for q in all_quotes if q.get("status") in ("Accepted", "Confirmed")]
        other_quotes = [q for q in all_quotes if q.get("status") not in ("Accepted", "Confirmed", "Cancelled", "Superseded")]
        selectable_quotes = confirmed_quotes + other_quotes

        if selectable_quotes:
            q_labels = [
                f"{q['quotation_id']} — {q.get('client_name')} | {q.get('destination')} | {q.get('travel_start_date')} [{q.get('status')}]"
                for q in selectable_quotes
            ]
            gq1, gq2, gq3 = st.columns([2.5, 1.3, 1.2])
            with gq1:
                sel_q_lbl = st.selectbox("Select Quotation / Confirmed Booking", q_labels, key="ds_gen_qsel")
            with gq2:
                gen_staff = st.selectbox("Assign Staff", staff_names, key="ds_gen_staff")
            with gq3:
                force_regen = st.checkbox("Regenerate if exists", value=False, key="ds_gen_force")

            if st.button("⚡ Generate Duty Sheet for Selected Quotation", type="primary", key="btn_gen_ds_now"):
                target_qid = sel_q_lbl.split(" — ")[0]
                res = database.generate_duty_sheets_from_quotation(target_qid, assigned_staff=gen_staff, force_regenerate=force_regen)
                if res["ok"]:
                    st.success(f"✅ {res['message']}")
                    st.rerun()
                else:
                    st.error(res["message"])
        else:
            st.info("No quotations available yet.")

        st.markdown("---")
        st.markdown("#### ➕ Add Manual Vendor Service to Duty Sheet")
        with st.form("form_manual_duty_sheet"):
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                m_bkg = st.text_input("Booking ID (leave blank for auto)", placeholder="e.g. BKG-2026-0015")
                m_date = st.date_input("Service / Travel Date *", value=date.today() + timedelta(days=5))
                m_dest = st.text_input("Destination *", value="Pattaya")
                m_pax_name = st.text_input("Passenger Name *", placeholder="e.g. Mr. Rajesh Sharma")
                m_adults = st.number_input("Adults", min_value=1, max_value=200, value=2)
                m_children = st.number_input("Children", min_value=0, max_value=50, value=0)
                m_infants = st.number_input("Infants", min_value=0, max_value=30, value=0)
            with mc2:
                m_cat = st.selectbox("Service Category *", database.DUTY_SERVICE_CATEGORIES, index=4)
                m_act = st.text_input("Activity / Attraction *", placeholder="e.g. Coral Island Tour")
                m_htl = st.text_input("Hotel Name", placeholder="e.g. Holiday Inn Pattaya")
                m_pu = st.text_input("Pickup Location", placeholder="Hotel Lobby")
                m_dr = st.text_input("Drop Location", placeholder="Coral Island Pier")
                m_pt = st.text_input("Pickup Time", value="09:00")
                m_et = st.text_input("End Time", value="14:00")
            with mc3:
                m_vt = st.text_input("Vehicle Type", value="Toyota Commuter")
                m_vq = st.number_input("Number of Vehicles", min_value=0, max_value=30, value=1)
                sup_names = ["-- Custom Vendor --"] + [s["supplier_name"] for s in suppliers]
                m_sup_pick = st.selectbox("Vendor from Supplier Master", sup_names)
                m_vname = st.text_input("Vendor Name", value="" if m_sup_pick == "-- Custom Vendor --" else m_sup_pick)
                m_vcontact = st.text_input("Vendor Contact", placeholder="+66 ...")
                m_vcost = st.number_input("Vendor Cost (THB)", min_value=0.0, value=2500.0)
                m_sell = st.number_input("Selling Price (THB)", min_value=0.0, value=3200.0)
                m_staff = st.selectbox("Assigned Staff", staff_names)
                m_rem = st.text_input("Remarks")

            if st.form_submit_button("💾 Create Duty Sheet Service", type="primary", use_container_width=True):
                if not m_pax_name.strip() or not m_act.strip():
                    st.error("Passenger Name and Activity / Service are required.")
                else:
                    ds_id = database.create_duty_sheet({
                        "booking_id": m_bkg.strip() or None,
                        "travel_date": m_date,
                        "destination": m_dest.strip(),
                        "passenger_name": m_pax_name.strip(),
                        "adults": int(m_adults),
                        "children": int(m_children),
                        "infants": int(m_infants),
                        "service_category": m_cat,
                        "service_type": m_cat,
                        "activity_attraction": m_act.strip(),
                        "hotel_name": m_htl.strip(),
                        "pickup_location": m_pu.strip(),
                        "drop_location": m_dr.strip(),
                        "pickup_time": m_pt.strip(),
                        "end_time": m_et.strip(),
                        "vehicle_type": m_vt.strip(),
                        "vehicle_quantity": int(m_vq),
                        "vendor_name": m_vname.strip() or "Assigned Vendor",
                        "vendor_contact": m_vcontact.strip(),
                        "vendor_cost": float(m_vcost),
                        "customer_selling_price": float(m_sell),
                        "assigned_staff": m_staff,
                        "remarks": m_rem.strip(),
                        "booking_status": "Confirmed",
                        "vendor_confirmation_status": "Not Contacted"
                    })
                    st.success(f"✅ Created Duty Sheet **{ds_id}**! Reconfirmation reminder scheduled for `{database.calculate_reminder_date(m_date)}`.")
                    st.rerun()

    # =========================================================================
    # TAB 4: AUTOMATED REMINDERS & DELIVERY HISTORY (Module 9F, 9G, 9H)
    # =========================================================================
    with tab_rem:
        st.markdown("#### 🔔 Automated Vendor Reconfirmation Reminder Engine")
        ch_status = reminder_scheduler.get_delivery_channel_status(settings)

        c_ch1, c_ch2, c_ch3 = st.columns(3)
        with c_ch1:
            st.success(f"**1. In-App Alerts:**\n{ch_status['in_app']['label']}")
        with c_ch2:
            if ch_status["email"]["configured"]:
                st.success(f"**2. Email (SMTP):**\n{ch_status['email']['label']}")
            else:
                st.warning(f"**2. Email (SMTP):**\n{ch_status['email']['label']}")
        with c_ch3:
            if ch_status["whatsapp_api"]["configured"]:
                st.success(f"**3. WhatsApp Business API:**\n{ch_status['whatsapp_api']['label']}")
            else:
                st.info(f"**3. WhatsApp Business API:**\n{ch_status['whatsapp_api']['label']}")

        st.caption(
            f"Lead Time: **{rem_days} days before service date** | Scheduled Daily Run: **{settings.get('REMINDER_RUN_TIME', '09:00')}**. "
            "Configure lead time (4 or 5 days), SMTP Email, and optional WhatsApp API in **Settings → Operating Defaults**. "
            "External background execution is supported via `python reminder_scheduler.py --run-once` (Windows Task Scheduler / GitHub Actions)."
        )

        rc1, rc2 = st.columns([1.8, 2.2])
        with rc1:
            if st.button("▶️ Run Reminder Dispatch & Retry Now", type="primary", use_container_width=True, key="btn_run_rem_now"):
                res = reminder_scheduler.run_reminder_cycle(retry_failed=True)
                st.success(
                    f"✅ Cycle complete! Due services: **{res['due_services_found']}** | "
                    f"In-App: **{res['in_app_created']}** | Email Sent: **{res['email_sent']}** | "
                    f"WhatsApp API Sent: **{res['whatsapp_sent']}** | Duplicates Skipped: **{res['skipped_duplicates']}** | "
                    f"Failed: **{res['failed']}**"
                )
                st.rerun()

        st.markdown("##### 📜 Reminder Delivery Audit History")
        hist = database.get_reminder_history(limit=200)
        if hist:
            df_h = pd.DataFrame(hist)[[
                "reminder_id", "duty_sheet_id", "booking_id", "reminder_type",
                "recipient", "scheduled_at", "sent_at", "delivery_status", "retry_count", "error_message"
            ]]
            st.dataframe(df_h, use_container_width=True, height=320)
        else:
            st.info("No reminders have been logged yet. Reminders trigger automatically 4–5 days before confirmed service dates.")
