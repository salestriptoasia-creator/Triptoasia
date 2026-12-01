"""
TRIPTOASIA DMC - EXECUTIVE MANAGEMENT DASHBOARD
File: views/dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import os
import database

def render_dashboard():
    logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
    
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.markdown("""
            <div style="background: linear-gradient(135deg, #0b3c5d 0%, #1d2731 100%); padding: 18px 24px; border-radius: 10px; color: white; margin-bottom: 20px;">
                <div style="font-size: 22px; font-weight: 700;">TRIPTOASIA DMC &bull; EXECUTIVE DASHBOARD</div>
                <div style="font-size: 13px; color: #d9b310; margin-top: 4px;">B2B Inbound Operations & Real-Time Performance Analytics</div>
            </div>
        """, unsafe_allow_html=True)
    with top_col2:
        if os.path.exists(logo_path):
            st.markdown("""
                <div style="background: white; border-radius: 10px; padding: 10px; text-align: center; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
            """, unsafe_allow_html=True)
            st.image(logo_path, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
    
    quotes = database.get_quotations(limit=500)
    
    # Calculate KPIs
    total_quotes = len(quotes)
    pipeline_val = sum(float(q.get("final_selling_price") or 0.0) for q in quotes if q.get("status") in ["Draft", "Sent", "Pending"])
    confirmed_quotes = [q for q in quotes if q.get("status") in ["Accepted", "Confirmed"]]
    confirmed_count = len(confirmed_quotes)
    confirmed_val = sum(float(q.get("final_selling_price") or 0.0) for q in confirmed_quotes)
    confirmed_profit = sum(float(q.get("markup_amount") or 0.0) for q in confirmed_quotes)
    
    # 4 Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Quotations", f"{total_quotes:,}", help="All quotations created in system")
    with c2:
        st.metric("Active Pipeline (THB)", f"฿ {pipeline_val:,.2f}", help="Value of Draft & Sent quotations")
    with c3:
        st.metric("Confirmed Bookings", f"{confirmed_count:,}", help="Quotations accepted by agents")
    with c4:
        st.metric("Confirmed Profit (THB)", f"฿ {confirmed_profit:,.2f}", help="Total margin on confirmed bookings")

    # Vendor Reconfirmation Operations Alert (Module 9F)
    try:
        due_reconf = database.get_due_reconfirmation_duty_sheets()
        if due_reconf:
            al_c1, al_c2 = st.columns([3.2, 1.0])
            with al_c1:
                st.warning(f"🔔 **Operations Alert:** {len(due_reconf)} confirmed service(s) require vendor reconfirmation within the 4–5 day window.")
            with al_c2:
                if st.button("🗓️ Open Duty Sheet", use_container_width=True, key="dash_open_duty"):
                    st.session_state["nav_redirect"] = "🗓️ Operations: Duty Sheet & Vendors"
                    st.rerun()
    except Exception:
        pass
        
    st.markdown("---")
    
    # Charts Row
    if quotes:
        df = pd.DataFrame(quotes)
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.subheader("Quotations by Status")
            status_counts = df["status"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            color_map = {
                "Draft": "#64748b",
                "Sent": "#3b82f6",
                "Pending": "#f59e0b",
                "Accepted": "#10b981",
                "Confirmed": "#10b981",
                "Rejected": "#ef4444",
                "Cancelled": "#94a3b8"
            }
            fig_status = px.pie(
                status_counts,
                names="Status",
                values="Count",
                hole=0.45,
                color="Status",
                color_discrete_map=color_map
            )
            fig_status.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=260)
            st.plotly_chart(fig_status, use_container_width=True)
            
        with col_right:
            st.subheader("Top Destinations")
            dest_counts = df["destination"].value_counts().reset_index()
            dest_counts.columns = ["Destination", "Count"]
            fig_dest = px.bar(
                dest_counts.head(5),
                x="Destination",
                y="Count",
                color="Destination",
                color_discrete_sequence=["#0b3c5d", "#328cc1", "#10b981", "#d9b310", "#8b5cf6"]
            )
            fig_dest.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=260, showlegend=False)
            st.plotly_chart(fig_dest, use_container_width=True)
            
        # Recent Quotations Table
        st.subheader("Recent Quotations")
        display_df = df[[
            "quotation_id", "date", "client_name", "agent_name",
            "destination", "total_days", "total_nights", "currency",
            "final_selling_price", "status"
        ]].copy()
        display_df.columns = [
            "Quote ID", "Date", "Client", "Agent",
            "Destination", "Days", "Nights", "Cur",
            "Selling Price", "Status"
        ]
        st.dataframe(display_df.head(10), use_container_width=True)
    else:
        st.info("No quotations created yet. Click 'Create Quotation' in the sidebar to build your first B2B quotation!")
