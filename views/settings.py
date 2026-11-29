"""
TRIPTOASIA DMC - SYSTEM SETTINGS, DUAL-OFFICE PROFILES, BANKING & STATUTORY
File: views/settings.py
Provides full management of India Office (Rajkot, Gujarat) and Thailand Office (Bangkok/Pattaya),
multi-currency bank accounts, and statutory registrations (GSTIN, PAN, DBD, TAT Licence).
"""

import streamlit as st
import os
import database

def render_settings():
    st.markdown("""
        <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1e293b 100%); padding: 16px 20px; border-radius: 8px; color: white; margin-bottom: 16px;">
            <div style="font-size: 20px; font-weight: 700;">⚙️ System Settings & Company Profiles</div>
            <div style="font-size: 12px; color: #d9b310; margin-top: 2px;">Dual-Office Profiles (🇮🇳 India & 🇹🇭 Thailand), Multi-Currency Banking & Statutory Registrations</div>
        </div>
    """, unsafe_allow_html=True)

    # 8 Organized Tabs
    tab_overview, tab_india_prof, tab_thai_prof, tab_india_bnk, tab_thai_bnk, tab_india_stat, tab_thai_stat, tab_defaults = st.tabs([
        "🏢 Company Overview",
        "🇮🇳 India Office Profile",
        "🇹🇭 Thailand Office Profile",
        "🏦 India Bank Accounts",
        "🏦 Thailand Bank Accounts",
        "📜 India Statutory & Tax",
        "📜 Thailand Statutory & TAT",
        "⚙️ Operating Defaults"
    ])

    # =========================================================================
    # TAB 1: COMPANY OVERVIEW
    # =========================================================================
    with tab_overview:
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
        if os.path.exists(logo_path):
            st.markdown("""
                <div style="background: white; border-radius: 8px; padding: 14px 20px; display: inline-block; margin-bottom: 16px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
            """, unsafe_allow_html=True)
            st.image(logo_path, width=280)
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("### 🏢 Global DMC Office Network")
        st.caption("TriptoAsia operates with two separate country-level legal entities and office hubs.")
        
        ind_prof = database.get_office_profile("India")
        tha_prof = database.get_office_profile("Thailand")
        ind_banks = database.get_bank_accounts("India")
        tha_banks = database.get_bank_accounts("Thailand")
        ind_stat = database.get_statutory_registrations("India")
        tha_stat = database.get_statutory_registrations("Thailand")
        
        col_in, col_th = st.columns(2)
        
        with col_in:
            st.markdown(f"""
                <div style="background: #ffffff; border: 1px solid #cbd5e1; border-top: 4px solid #f97316; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 800; color: #0b3c5d;">🇮🇳 INDIA REGIONAL OFFICE</div>
                        <span style="background: #dcfce7; color: #166534; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 12px;">Active Hub</span>
                    </div>
                    <div style="font-size: 13px; font-weight: 700; color: #1e293b;">{ind_prof.get('office_name', 'TriptoAsia – India Office')}</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">{ind_prof.get('legal_entity_name', 'TriptoAsia Holidays Private Limited')}</div>
                    <hr style="margin: 10px 0; border: none; border-top: 1px solid #f1f5f9;">
                    <div style="font-size: 12px; color: #334155; line-height: 1.5;">
                        <b>📍 Address:</b> {ind_prof.get('address_line1', '626, RK Empire')}, {ind_prof.get('address_line2', 'Near Mavdi Circle')}, {ind_prof.get('city', 'Rajkot')}, {ind_prof.get('state', 'Gujarat')} {ind_prof.get('pincode', '360004')}, India<br>
                        <b>📞 Phone:</b> {ind_prof.get('phone1', '+91 98765 43210')}<br>
                        <b>✉️ Email:</b> {ind_prof.get('email', 'sales.triptoasia@gmail.com')}<br>
                        <b>👤 Operations Manager:</b> {ind_prof.get('office_manager_name', 'Operations Team')}<br>
                        <b>🏦 Bank Accounts Configured:</b> {len(ind_banks)} (Default: {next((b['bank_name'] for b in ind_banks if b['is_default']), 'None')})<br>
                        <b>📜 Statutory IDs:</b> PAN: {next((s['reg_number'] for s in ind_stat if s['reg_type'] == 'PAN'), 'Configured')}, GSTIN: {next((s['reg_number'] for s in ind_stat if s['reg_type'] == 'GSTIN'), 'Configured')}
                    </div>
                </div>
            """, unsafe_allow_html=True)
            
        with col_th:
            st.markdown(f"""
                <div style="background: #ffffff; border: 1px solid #cbd5e1; border-top: 4px solid #3b82f6; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <div style="font-size: 16px; font-weight: 800; color: #0b3c5d;">🇹🇭 THAILAND HEAD OFFICE</div>
                        <span style="background: #dcfce7; color: #166534; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 12px;">Active Hub</span>
                    </div>
                    <div style="font-size: 13px; font-weight: 700; color: #1e293b;">{tha_prof.get('office_name', 'TriptoAsia DMC Co., Ltd.')}</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">{tha_prof.get('legal_entity_name', 'TriptoAsia DMC Co., Ltd.')}</div>
                    <hr style="margin: 10px 0; border: none; border-top: 1px solid #f1f5f9;">
                    <div style="font-size: 12px; color: #334155; line-height: 1.5;">
                        <b>📍 Bangkok HQ:</b> {tha_prof.get('registered_address', '88/12 Sukhumvit Soi 55, Thonglor, Bangkok 10110, Thailand')}<br>
                        <b>📍 Pattaya Branch:</b> {tha_prof.get('branch_address', 'Beach Road, Pattaya City, Chonburi, Thailand')}<br>
                        <b>📞 Phone:</b> {tha_prof.get('phone1', '+66 2 712 9900 / +66 81 234 5678')}<br>
                        <b>✉️ Reservations:</b> {tha_prof.get('reservations_email', 'reservations@triptoasia.com')}<br>
                        <b>🏦 Bank Accounts Configured:</b> {len(tha_banks)} (Default: {next((b['bank_name'] for b in tha_banks if b['is_default']), 'Kasikornbank')})<br>
                        <b>📜 Tourism Licence:</b> TAT: {next((s['reg_number'] for s in tha_stat if 'TAT' in s['reg_type']), '11/12345')} (Active), Tax ID: {next((s['reg_number'] for s in tha_stat if 'Tax' in s['reg_type']), '0105566012345')}
                    </div>
                </div>
            """, unsafe_allow_html=True)

    # =========================================================================
    # TAB 2: INDIA OFFICE PROFILE
    # =========================================================================
    with tab_india_prof:
        st.markdown("### 🇮🇳 India Office – Company & Contact Details")
        st.caption("Manage Indian legal entity, Rajkot operational headquarters, correspondence addresses, and key contacts.")
        
        cur_in = database.get_office_profile("India")
        
        ic1, ic2 = st.columns(2)
        with ic1:
            st.markdown("#### Entity Identification")
            in_off_name = st.text_input("Office Name", value=cur_in.get("office_name", "TriptoAsia – India Office"))
            in_legal_name = st.text_input("Legal Entity Name", value=cur_in.get("legal_entity_name", "TriptoAsia Holidays Private Limited"))
            in_trade_name = st.text_input("Trade Name", value=cur_in.get("trade_name", "TriptoAsia India"))
            in_mgr_name = st.text_input("Office / Operations Manager Name", value=cur_in.get("office_manager_name", "Harshil Patel"))
            in_mgr_email = st.text_input("Office Manager Email", value=cur_in.get("office_manager_email", "sales.triptoasia@gmail.com"))
            
            st.markdown("#### Primary Address (Rajkot, Gujarat)")
            in_addr1 = st.text_input("Address Line 1", value=cur_in.get("address_line1", "626, RK Empire"))
            in_addr2 = st.text_input("Address Line 2", value=cur_in.get("address_line2", "Near Mavdi Circle, 150 Feet Ring Road"))
            in_city = st.text_input("City", value=cur_in.get("city", "Rajkot"))
            in_state = st.text_input("State", value=cur_in.get("state", "Gujarat"))
            in_pincode = st.text_input("PIN Code", value=cur_in.get("pincode", "360004"))
            in_country = st.text_input("Country", value=cur_in.get("country_name", "India"))
            
        with ic2:
            st.markdown("#### Communications & Channels")
            in_email = st.text_input("Primary Email", value=cur_in.get("email", "sales.triptoasia@gmail.com"))
            in_acc_email = st.text_input("Accounts / Billing Email", value=cur_in.get("accounts_email", "accounts.in@triptoasia.com"))
            in_phone1 = st.text_input("Office Contact Number 1", value=cur_in.get("phone1", "+91 98765 43210"))
            in_phone2 = st.text_input("Office Contact Number 2", value=cur_in.get("phone2", "+91 281 2345678"))
            in_whatsapp = st.text_input("WhatsApp Support Number", value=cur_in.get("whatsapp", "+91 98765 43210"))
            in_website = st.text_input("Official Website", value=cur_in.get("website", "https://www.triptoasia.com"))
            
            st.markdown("#### Separate Operating & Registered Addresses")
            in_reg_addr = st.text_area("Registered Office Address", value=cur_in.get("registered_address", "626, RK Empire, Near Mavdi Circle, 150 Feet Ring Road, Rajkot, Gujarat 360004, India"), height=65)
            in_op_addr = st.text_area("Operational / Correspondence Address", value=cur_in.get("operating_address", "626, RK Empire, Near Mavdi Circle, 150 Feet Ring Road, Rajkot, Gujarat 360004, India"), height=65)
            in_br_addr = st.text_area("Branch Office (Ahmedabad / Other)", value=cur_in.get("branch_address", "Ahmedabad Branch: 304, Silicon Valley, Shivranjani Cross Roads, Ahmedabad, Gujarat 380015"), height=65)

        st.markdown("---")
        if st.button("💾 Save India Office Profile", type="primary"):
            updated_in = {
                "office_name": in_off_name,
                "legal_entity_name": in_legal_name,
                "trade_name": in_trade_name,
                "office_manager_name": in_mgr_name,
                "office_manager_email": in_mgr_email,
                "address_line1": in_addr1,
                "address_line2": in_addr2,
                "city": in_city,
                "state": in_state,
                "pincode": in_pincode,
                "country_name": in_country,
                "email": in_email,
                "accounts_email": in_acc_email,
                "phone1": in_phone1,
                "phone2": in_phone2,
                "whatsapp": in_whatsapp,
                "website": in_website,
                "registered_address": in_reg_addr,
                "operating_address": in_op_addr,
                "branch_address": in_br_addr,
                "status": "Active"
            }
            database.save_office_profile("India", updated_in)
            st.success("✅ India Office profile saved successfully!")
            st.rerun()

    # =========================================================================
    # TAB 3: THAILAND OFFICE PROFILE
    # =========================================================================
    with tab_thai_prof:
        st.markdown("### 🇹🇭 Thailand Office – Company & Contact Details")
        st.caption("Retain existing Bangkok head office and configure Pattaya branch operations and TAT licensing.")
        
        cur_th = database.get_office_profile("Thailand")
        
        tc1, tc2 = st.columns(2)
        with tc1:
            st.markdown("#### Legal & Trade Details")
            th_c_name = st.text_input("Registered Company Name", value=cur_th.get("legal_entity_name", "TriptoAsia DMC Co., Ltd."))
            th_off_name = st.text_input("Office Display Name", value=cur_th.get("office_name", "TriptoAsia DMC Co., Ltd."))
            th_trade_name = st.text_input("Trade Name", value=cur_th.get("trade_name", "TriptoAsia Thailand"))
            th_director = st.text_input("Company Director / Authorised Person", value=cur_th.get("director_name", "Khun Somchai"))
            
            st.markdown("#### Bangkok Registered Head Office")
            th_reg_addr = st.text_area("Registered Office Address (Bangkok)", value=cur_th.get("registered_address", "88/12 Sukhumvit Soi 55, Thonglor, Bangkok 10110, Thailand"), height=70)
            th_op_addr = st.text_area("Operating Office Address", value=cur_th.get("operating_address", "88/12 Sukhumvit Soi 55, Thonglor, Bangkok 10110, Thailand"), height=70)
            th_br_addr = st.text_area("Pattaya Branch Office Address", value=cur_th.get("branch_address", "Pattaya Branch: 245/18 Beach Road, Pattaya City, Chonburi 20150, Thailand"), height=70)
            
        with tc2:
            st.markdown("#### Communications & Hotlines")
            th_phone1 = st.text_input("Telephone Hotline", value=cur_th.get("phone1", "+66 2 712 9900 / +66 81 234 5678"))
            th_phone2 = st.text_input("Mobile / Emergency Contact", value=cur_th.get("phone2", "+66 81 234 5678"))
            th_whatsapp = st.text_input("WhatsApp Inbound Concierge", value=cur_th.get("whatsapp", "+66 81 234 5678"))
            th_res_email = st.text_input("Reservations Email", value=cur_th.get("reservations_email", "reservations@triptoasia.com"))
            th_acc_email = st.text_input("Accounts Email", value=cur_th.get("accounts_email", "accounts@triptoasia.com"))
            th_website = st.text_input("Website URL", value=cur_th.get("website", "https://www.triptoasia.com"))

        st.markdown("---")
        if st.button("💾 Save Thailand Office Profile", type="primary"):
            updated_th = {
                "office_name": th_off_name,
                "legal_entity_name": th_c_name,
                "trade_name": th_trade_name,
                "director_name": th_director,
                "registered_address": th_reg_addr,
                "operating_address": th_op_addr,
                "branch_address": th_br_addr,
                "city": "Bangkok",
                "state": "Bangkok",
                "pincode": "10110",
                "country_name": "Thailand",
                "phone1": th_phone1,
                "phone2": th_phone2,
                "whatsapp": th_whatsapp,
                "email": th_res_email,
                "reservations_email": th_res_email,
                "accounts_email": th_acc_email,
                "website": th_website,
                "status": "Active"
            }
            database.save_office_profile("Thailand", updated_th)
            # Synchronize backwards compatibility system_settings
            database.update_setting("COMPANY_NAME", th_c_name)
            database.update_setting("COMPANY_ADDRESS", th_reg_addr)
            database.update_setting("COMPANY_PHONE", th_phone1)
            database.update_setting("COMPANY_EMAIL", th_res_email)
            st.success("✅ Thailand Office profile saved successfully!")
            st.rerun()

    # =========================================================================
    # TAB 4: INDIA BANK ACCOUNTS
    # =========================================================================
    with tab_india_bnk:
        st.markdown("### 🏦 Indian Bank Account Management")
        st.caption("Manage INR bank accounts, NEFT/RTGS settlement coordinates, and UPI handles for Indian B2B partners.")
        
        in_banks = database.get_bank_accounts("India")
        for b in in_banks:
            with st.container():
                bcol1, bcol2, bcol3 = st.columns([3, 1.5, 1])
                with bcol1:
                    def_badge = "⭐ [DEFAULT FOR INR]" if b.get("is_default") else ""
                    st.markdown(f"**{b['bank_name']}** — `{b['account_number']}` {def_badge}")
                    st.caption(f"Account Holder: {b['account_holder']} | Type: {b['account_type']} | IFSC: `{b['ifsc_code']}` | Branch: {b['branch_name']}")
                    if b.get("upi_id"):
                        st.caption(f"UPI ID: `{b['upi_id']}`")
                with bcol2:
                    st.write(f"Currency: **{b['currency']}**")
                    st.write(f"Status: **{b.get('status', 'Active')}**")
                with bcol3:
                    if not b.get("is_default"):
                        if st.button("Set Default", key=f"set_def_in_{b['bank_id']}"):
                            database.set_default_bank_account(b['bank_id'], "India")
                            st.rerun()
                    if st.button("🗑️ Delete", key=f"del_in_{b['bank_id']}"):
                        database.delete_bank_account(b['bank_id'])
                        st.success("Bank account removed.")
                        st.rerun()
            st.markdown("<hr style='margin: 8px 0; border: none; border-top: 1px solid #f1f5f9;'>", unsafe_allow_html=True)

        with st.expander("➕ Add New Indian Bank Account"):
            nb_col1, nb_col2 = st.columns(2)
            with nb_col1:
                nb_name = st.text_input("Bank Name", value="Kotak Mahindra Bank", key="new_in_bname")
                nb_holder = st.text_input("Account Holder Name", value="TriptoAsia Holidays Private Limited", key="new_in_bholder")
                nb_no = st.text_input("Account Number", value="", key="new_in_bno")
                nb_type = st.selectbox("Account Type", ["Current", "Savings", "OD", "CC"], key="new_in_btype")
            with nb_col2:
                nb_ifsc = st.text_input("IFSC Code", value="KKBK0000123", key="new_in_bifsc")
                nb_swift = st.text_input("SWIFT Code (Optional)", value="KKBKINBB", key="new_in_bswift")
                nb_branch = st.text_input("Branch Name & City", value="Rajkot Main Branch", key="new_in_bbranch")
                nb_upi = st.text_input("UPI ID (Optional)", value="triptoasia@kotak", key="new_in_bupi")
                nb_def = st.checkbox("Set as Default Account for India", value=False, key="new_in_bdef")
                
            if st.button("Save Indian Bank Account"):
                if nb_name and nb_no:
                    database.save_bank_account({
                        "country": "India",
                        "bank_name": nb_name,
                        "account_holder": nb_holder,
                        "account_number": nb_no,
                        "account_type": nb_type,
                        "ifsc_code": nb_ifsc,
                        "swift_code": nb_swift,
                        "branch_name": nb_branch,
                        "currency": "INR",
                        "upi_id": nb_upi,
                        "is_default": 1 if nb_def else 0,
                        "status": "Active"
                    })
                    st.success("Bank account added!")
                    st.rerun()
                else:
                    st.error("Bank name and account number are required.")

    # =========================================================================
    # TAB 5: THAILAND BANK ACCOUNTS
    # =========================================================================
    with tab_thai_bnk:
        st.markdown("### 🏦 Thailand Bank Account Management")
        st.caption("Retain Kasikornbank account and maintain THB, USD, and International Wire Remittance coordinates.")
        
        th_banks = database.get_bank_accounts("Thailand")
        for b in th_banks:
            with st.container():
                bcol1, bcol2, bcol3 = st.columns([3, 1.5, 1])
                with bcol1:
                    def_badge = "⭐ [DEFAULT FOR THB]" if b.get("is_default") else ""
                    st.markdown(f"**{b['bank_name']}** — `{b['account_number']}` ({b['currency']}) {def_badge}")
                    st.caption(f"Account Holder: {b['account_holder']} | SWIFT: `{b['swift_code']}` | Branch: {b['branch_name']}")
                    if b.get("international_transfer_details"):
                        st.caption(f"Wire Instructions: {b['international_transfer_details']}")
                with bcol2:
                    st.write(f"Currency: **{b['currency']}**")
                    st.write(f"Status: **{b.get('status', 'Active')}**")
                with bcol3:
                    if not b.get("is_default"):
                        if st.button("Set Default", key=f"set_def_th_{b['bank_id']}"):
                            database.set_default_bank_account(b['bank_id'], "Thailand")
                            # Sync backwards compatibility
                            database.update_setting("BANK_NAME", b['bank_name'])
                            database.update_setting("ACCOUNT_NAME", b['account_holder'])
                            database.update_setting("ACCOUNT_NO_THB", b['account_number'])
                            database.update_setting("SWIFT_CODE", b.get('swift_code', ''))
                            st.rerun()
                    if st.button("🗑️ Delete", key=f"del_th_{b['bank_id']}"):
                        database.delete_bank_account(b['bank_id'])
                        st.success("Bank account removed.")
                        st.rerun()
            st.markdown("<hr style='margin: 8px 0; border: none; border-top: 1px solid #f1f5f9;'>", unsafe_allow_html=True)

        with st.expander("➕ Add New Thailand Bank Account"):
            tb_col1, tb_col2 = st.columns(2)
            with tb_col1:
                tb_name = st.text_input("Bank Name", value="Siam Commercial Bank (SCB)", key="new_th_bname")
                tb_holder = st.text_input("Account Holder Name", value="TriptoAsia DMC Co., Ltd.", key="new_th_bholder")
                tb_no = st.text_input("Account Number", value="", key="new_th_bno")
                tb_cur = st.selectbox("Currency", ["THB", "USD", "EUR", "SGD"], key="new_th_bcur")
            with tb_col2:
                tb_swift = st.text_input("SWIFT / BIC Code", value="SICOTHBK", key="new_th_bswift")
                tb_branch = st.text_input("Branch Name", value="Pattaya Beach Road Branch", key="new_th_bbranch")
                tb_intl = st.text_input("International Wire Instructions", value="Direct Telegraphic Transfer (TT)", key="new_th_bintl")
                tb_def = st.checkbox("Set as Default Account for Thailand", value=False, key="new_th_bdef")
                
            if st.button("Save Thailand Bank Account"):
                if tb_name and tb_no:
                    database.save_bank_account({
                        "country": "Thailand",
                        "bank_name": tb_name,
                        "account_holder": tb_holder,
                        "account_number": tb_no,
                        "swift_code": tb_swift,
                        "branch_name": tb_branch,
                        "currency": tb_cur,
                        "international_transfer_details": tb_intl,
                        "is_default": 1 if tb_def else 0,
                        "status": "Active"
                    })
                    st.success("Thailand bank account added!")
                    st.rerun()
                else:
                    st.error("Bank name and account number are required.")

    # =========================================================================
    # TAB 6: INDIA STATUTORY & TAX
    # =========================================================================
    with tab_india_stat:
        st.markdown("### 📜 India – Statutory & Tax Information")
        st.caption("Maintain Indian PAN, GSTINs (multi-state support), CIN, and MSME/Udyam registrations.")
        
        in_stats = database.get_statutory_registrations("India")
        for s in in_stats:
            sc1, sc2, sc3 = st.columns([3, 2, 1])
            with sc1:
                st.markdown(f"**{s['reg_type']}**: `{s['reg_number']}`")
                st.caption(f"Entity: {s.get('trade_name', '-')} | State: {s.get('state', 'Gujarat')}")
            with sc2:
                st.write(f"Status: **{s.get('status', 'Active')}**")
                st.caption(f"Remarks: {s.get('remarks', '-')}")
            with sc3:
                if st.button("🗑️ Delete", key=f"del_stat_in_{s['reg_id']}"):
                    database.delete_statutory_registration(s['reg_id'])
                    st.success("Statutory record removed.")
                    st.rerun()
            st.markdown("<hr style='margin: 6px 0; border: none; border-top: 1px solid #f1f5f9;'>", unsafe_allow_html=True)
            
        with st.expander("➕ Add Indian Statutory / Tax Registration"):
            is_col1, is_col2 = st.columns(2)
            with is_col1:
                is_type = st.selectbox("Registration Type", ["GSTIN", "PAN", "CIN", "TAN", "Udyam", "IEC Code", "Other Registration"], key="new_in_stype")
                is_num = st.text_input("Registration / Certificate Number", key="new_in_snum")
                is_trade = st.text_input("Registered Trade Name", value="TriptoAsia Holidays Private Limited", key="new_in_strade")
            with is_col2:
                is_state = st.selectbox("State of Registration", ["Gujarat", "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Rajasthan", "All India"], key="new_in_sstate")
                is_date = st.text_input("Date of Issue (DD-MM-YYYY)", value="01-01-2026", key="new_in_sdate")
                is_rem = st.text_input("Remarks / Notes", value="Active for B2B Operations", key="new_in_srem")
                
            if st.button("Save Indian Statutory Record"):
                if is_num:
                    database.save_statutory_registration({
                        "country": "India",
                        "reg_type": is_type,
                        "reg_number": is_num,
                        "trade_name": is_trade,
                        "state": is_state,
                        "reg_date": is_date,
                        "status": "Active",
                        "remarks": is_rem
                    })
                    st.success("Statutory record saved!")
                    st.rerun()

    # =========================================================================
    # TAB 7: THAILAND STATUTORY & TAT
    # =========================================================================
    with tab_thai_stat:
        st.markdown("### 📜 Thailand – Statutory, Revenue & TAT Licensing")
        st.caption("Maintain Thailand Revenue Dept Tax ID, DBD registration, VAT (Por.Por. 20), and TAT Inbound Tourism Licences.")
        
        th_stats = database.get_statutory_registrations("Thailand")
        for s in th_stats:
            sc1, sc2, sc3 = st.columns([3, 2, 1])
            with sc1:
                st.markdown(f"**{s['reg_type']}**: `{s['reg_number']}`")
                st.caption(f"Entity: {s.get('trade_name', 'TriptoAsia DMC Co., Ltd.')} | Province: {s.get('state', 'Bangkok')}")
            with sc2:
                st.write(f"Status: **{s.get('status', 'Active')}**")
                exp = f" | Expiry: {s['expiry_date']}" if s.get('expiry_date') else ""
                st.caption(f"Remarks: {s.get('remarks', '-')}{exp}")
            with sc3:
                if st.button("🗑️ Delete", key=f"del_stat_th_{s['reg_id']}"):
                    database.delete_statutory_registration(s['reg_id'])
                    st.success("Statutory record removed.")
                    st.rerun()
            st.markdown("<hr style='margin: 6px 0; border: none; border-top: 1px solid #f1f5f9;'>", unsafe_allow_html=True)

        with st.expander("➕ Add Thailand Statutory / Licence Record"):
            ts_col1, ts_col2 = st.columns(2)
            with ts_col1:
                ts_type = st.selectbox("Registration Type", ["TAT Tourism Licence", "Tax Identification Number", "DBD Registration", "VAT Registration", "Other Statutory"], key="new_th_stype")
                ts_num = st.text_input("Licence / Registration Number", value="11/12345", key="new_th_snum")
                ts_trade = st.text_input("Company Name", value="TriptoAsia DMC Co., Ltd.", key="new_th_strade")
            with ts_col2:
                ts_status = st.selectbox("Licence Status", ["Active", "Applied", "Approved", "Renewal Pending", "Expired"], key="new_th_sstatus")
                ts_exp = st.text_input("Expiry Date (DD-MM-YYYY)", value="28-02-2027", key="new_th_sexp")
                ts_rem = st.text_input("Department / Authority", value="Tourism Authority of Thailand", key="new_th_srem")
                
            if st.button("Save Thailand Statutory Record"):
                if ts_num:
                    database.save_statutory_registration({
                        "country": "Thailand",
                        "reg_type": ts_type,
                        "reg_number": ts_num,
                        "trade_name": ts_trade,
                        "state": "Bangkok",
                        "expiry_date": ts_exp,
                        "status": ts_status,
                        "remarks": ts_rem
                    })
                    st.success("Thailand statutory record saved!")
                    st.rerun()

    # =========================================================================
    # TAB 8: OPERATING DEFAULTS & DOCUMENT ISSUANCE
    # =========================================================================
    with tab_defaults:
        st.markdown("### ⚙️ Operating Defaults & Document Issuance")
        st.caption("Configure global system currency, default quotation markup, and document issuing office.")
        
        settings = database.get_settings()
        
        dcol1, dcol2 = st.columns(2)
        with dcol1:
            st.markdown("#### Financial & Commercial Defaults")
            d_cur = st.selectbox(
                "Operating Base Currency",
                ["THB", "INR", "USD", "EUR"],
                index=["THB", "INR", "USD", "EUR"].index(settings.get("DEFAULT_CURRENCY", "THB"))
            )
            d_markup = st.number_input(
                "Default Selling Markup (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(settings.get("DEFAULT_MARKUP", 20.0)),
                step=1.0
            )
            d_round = st.selectbox(
                "Default Commercial Rounding",
                ["Nearest 10", "Nearest 1", "Nearest 100", "None"],
                index=0
            )
            
        with dcol2:
            st.markdown("#### Document Issuance Rules")
            d_office = st.selectbox(
                "Default Document Issuing Office",
                ["Thailand Office (Bangkok)", "India Office (Rajkot, Gujarat)"],
                index=0 if "Thailand" in settings.get("DEFAULT_ISSUING_OFFICE", "Thailand") else 1
            )
            st.info("""
                📌 **Document Issuing Engine:**
                Selecting the Issuing Office dynamically adapts document branding, letterheads,
                statutory IDs (GSTIN vs Thai Tax ID), and bank accounts (INR vs THB/USD) on all
                PDFs, Proforma Invoices, and Quotations.
            """)
            
        st.markdown("---")
        if st.button("💾 Save Operating Defaults", type="primary"):
            database.update_setting("DEFAULT_CURRENCY", d_cur)
            database.update_setting("DEFAULT_MARKUP", d_markup)
            database.update_setting("DEFAULT_ROUNDING", d_round)
            database.update_setting("DEFAULT_ISSUING_OFFICE", d_office)
            st.success("Operating defaults updated successfully!")
            st.rerun()
