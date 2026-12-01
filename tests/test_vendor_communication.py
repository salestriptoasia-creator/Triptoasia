"""
TRIPTOASIA DMC - VENDOR COMMUNICATION & RECONFIRMATION ACCEPTANCE TEST SUITE
File: tests/test_vendor_communication.py
Tests all 12 acceptance criteria in Section 15 against the actual saved multi-city
quotation QTN-2026-00015-R0 in an isolated database copy.
"""

import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

_TMP_DIR = tempfile.mkdtemp(prefix="triptoasia_vcomm_test_")
_PROD_DB = os.path.join(PROJECT_ROOT, "triptoasia.db")
_TEST_DB = os.path.join(_TMP_DIR, "triptoasia_vcomm_test.db")
if os.path.exists(_PROD_DB):
    shutil.copy2(_PROD_DB, _TEST_DB)
os.environ["TRIPTOASIA_DB_PATH"] = _TEST_DB

import database
import models
import vendor_comm_engine
import reminder_scheduler


class TestVendorCommunicationSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.init_db()
        # Ensure a Hotel Vendor exists in isolated test DB for hotel assignment test
        database.save_item_to_master("supplier", {
            "supplier_name": "Siam Hotel Beds Test",
            "service_type": "Hotels",
            "contact_person": "Khun Chai",
            "phone": "+66 89 111 2233",
            "whatsapp_number": "+66 89 111 2233",
            "email": "chai@siamhotelbeds.com",
            "destination": "Bangkok & Pattaya",
            "preferred_language": "English",
            "status": "Active"
        }, created_by="TestSuite")

    @classmethod
    def tearDownClass(cls):
        try:
            shutil.rmtree(_TMP_DIR, ignore_errors=True)
        except Exception:
            pass

    def test_01_load_real_multicity_quotation_and_vendor_grouping(self):
        # 1. Load actual saved QTN-2026-00015-R0
        q_ctx = vendor_comm_engine.build_quotation_context("QTN-2026-00015-R0")
        self.assertIsNotNone(q_ctx)
        self.assertEqual(q_ctx["quotation_id"], "QTN-2026-00015-R0")
        self.assertIn("Pattaya", q_ctx["destination_summary"])
        self.assertIn("Bangkok", q_ctx["destination_summary"])

        # 2. Extract all services (Hotels + Transfers + Sightseeing)
        svcs = database.extract_quotation_vendor_services("QTN-2026-00015-R0")
        self.assertGreaterEqual(len(svcs), 7)
        cats = {s["service_category"] for s in svcs}
        self.assertEqual(cats, {"Hotel", "Transfer", "Sightseeing"})

        # 3. Group strictly by vendor; verify mixing unrelated vendors is blocked
        groups = vendor_comm_engine.group_services_by_vendor(svcs)
        assigned_vids = [vid for vid, g in groups.items() if not g["is_unassigned"]]
        self.assertGreaterEqual(len(assigned_vids), 2)
        mixed = [groups[assigned_vids[0]]["services"][0], groups[assigned_vids[1]]["services"][0]]
        ok_mix, err_mix = vendor_comm_engine.validate_single_vendor_selection(mixed)
        self.assertFalse(ok_mix)
        self.assertIn("multiple unrelated vendors", err_mix.lower())

        # 4. Manual vendor assignment + mapping persistence
        hotel_svcs = [s for s in svcs if s["service_category"] == "Hotel"]
        sups = database.get_master_data("supplier_master")
        hotel_sup = next(s for s in sups if s["supplier_name"] == "Siam Hotel Beds Test")
        ok_asg, _ = database.assign_vendor_to_service(
            "QTN-2026-00015-R0", hotel_svcs[0]["service_id"], hotel_sup["supplier_id"],
            save_mapping=True, user_name="Director"
        )
        self.assertTrue(ok_asg)
        mappings = database.get_vendor_service_mappings()
        self.assertTrue(any(m["vendor_id"] == hotel_sup["supplier_id"] for m in mappings))

    def test_02_all_four_templates_whatsapp_and_immutable_history(self):
        q_ctx = vendor_comm_engine.build_quotation_context("QTN-2026-00015-R0")
        svcs = database.extract_quotation_vendor_services("QTN-2026-00015-R0")
        trf_svcs = [s for s in svcs if s["service_category"] == "Transfer"]
        sgt_svcs = [s for s in svcs if s["service_category"] == "Sightseeing"]

        v_info_trf = {"vendor_id": trf_svcs[0]["vendor_id"], "vendor_name": trf_svcs[0]["vendor_name"]}

        # Template 1: Availability Enquiry (must NOT expose Quotation Reference, Passenger Name, or Supplier Name in greeting)
        ok1, msg1 = vendor_comm_engine.generate_vendor_message("Availability Enquiry", q_ctx, v_info_trf, trf_svcs)
        self.assertTrue(ok1)
        self.assertIn("Hello Valued Suppliers,", msg1)
        self.assertNotIn("Hello ABC Transport,", msg1)
        self.assertNotIn("*QUOTATION REFERENCE:*", msg1)
        self.assertNotIn("*PASSENGER:*", msg1)
        self.assertIn("Best B2B net rate", msg1)
        self.assertIn("BKK Airport to Pattaya Hotel", msg1)

        # WhatsApp link uses validated international vendor number
        wa_ok, wa_url = vendor_comm_engine.build_vendor_whatsapp_link(trf_svcs[0]["vendor_whatsapp"], msg1)
        self.assertTrue(wa_ok)
        self.assertIn("phone=66819998877", wa_url)

        # Invalid WhatsApp number rejected cleanly
        bad_ok, bad_err = vendor_comm_engine.build_vendor_whatsapp_link("", msg1)
        self.assertFalse(bad_ok)
        self.assertIn("missing", bad_err.lower())

        # Save communication -> starts as 'Generated', NOT 'Sent'
        comm_id = database.create_vendor_communication({
            "quotation_id": "QTN-2026-00015-R0",
            "quotation_revision": 0,
            "booking_id": "",
            "vendor_id": trf_svcs[0]["vendor_id"],
            "vendor_name": trf_svcs[0]["vendor_name"],
            "service_ids": [t["service_id"] for t in trf_svcs],
            "message_type": "Availability Enquiry",
            "message_content": msg1,
            "whatsapp_number": trf_svcs[0]["vendor_whatsapp"],
            "generated_by": "Director"
        })
        comms = database.get_vendor_communications(quotation_id="QTN-2026-00015-R0")
        rec = next(c for c in comms if c["comm_id"] == comm_id)
        self.assertEqual(rec["sent_status"], "Generated")

        # Mark as Sent & Record Vendor Reply -> immutable audit log grows, never overwrites
        database.mark_vendor_communication_sent(comm_id, user_name="Director")
        database.record_vendor_communication_reply(
            comm_id, "Available, best net THB 6,500", new_service_status="Availability Confirmed", user_name="Director"
        )
        hist = database.get_vendor_communication_history(quotation_id="QTN-2026-00015-R0")
        actions = {h["action_type"] for h in hist if h["comm_id"] == comm_id}
        self.assertEqual(actions, {"Generated", "Marked Sent", "Vendor Reply Recorded"})

        # Template 3: Rate Negotiation protects customer selling price!
        orig_quote = database.get_quotation_by_id("QTN-2026-00015-R0")
        orig_sell = orig_quote["final_selling_price"]
        ok3, msg3 = vendor_comm_engine.generate_vendor_message(
            "Rate Negotiation", q_ctx, v_info_trf, [trf_svcs[0]],
            extra_params={"current_rate": 3000.0, "target_rate": 2500.0}
        )
        self.assertTrue(ok3)
        self.assertIn("Current Quoted Vendor Rate", msg3)
        self.assertIn("2,500.00", msg3)

        # Sales Executive cannot approve vendor cost update; Admin can, and customer selling price stays untouched
        ok_unauth, _ = database.update_vendor_service_negotiation(
            "QTN-2026-00015-R0", trf_svcs[0]["service_id"], 3000, 2500, 2600, 2600,
            approve_cost_update=True, user_role="Sales Executive", user_name="Sales"
        )
        self.assertFalse(ok_unauth)
        ok_auth, _ = database.update_vendor_service_negotiation(
            "QTN-2026-00015-R0", trf_svcs[0]["service_id"], 3000, 2500, 2600, 2600,
            approve_cost_update=True, user_role="Super Admin", user_name="Director"
        )
        self.assertTrue(ok_auth)
        after_quote = database.get_quotation_by_id("QTN-2026-00015-R0")
        self.assertEqual(after_quote["final_selling_price"], orig_sell)

        # Template 2: Booking Confirmation + Duty Sheet generation
        ds_res = database.generate_duty_sheets_from_quotation("QTN-2026-00015-R0", assigned_staff="Director")
        self.assertTrue(ds_res["ok"])
        bkg_id = ds_res["booking_id"]
        self.assertTrue(bkg_id.startswith("BKG-"))
        q_ctx_upd = vendor_comm_engine.build_quotation_context("QTN-2026-00015-R0")
        ok2, msg2 = vendor_comm_engine.generate_vendor_message(
            "Booking Confirmation", q_ctx_upd, v_info_trf, trf_svcs,
            extra_params={"booking_id": bkg_id, "agreed_vendor_cost": 6500.0, "remarks": "VIP signage required"}
        )
        self.assertTrue(ok2)
        self.assertIn(bkg_id, msg2)
        self.assertIn("6,500.00", msg2)
        self.assertIn("VIP signage required", msg2)

        # Template 4: Reconfirmation Reminder uses individual sightseeing service date
        sgt_one = sgt_svcs[0]
        v_info_sgt = {"vendor_id": sgt_one["vendor_id"], "vendor_name": sgt_one["vendor_name"]}
        ok4, msg4 = vendor_comm_engine.generate_vendor_message(
            "Reconfirmation Reminder", q_ctx_upd, v_info_sgt, [sgt_one], extra_params={"booking_id": bkg_id}
        )
        self.assertTrue(ok4)
        self.assertIn("SERVICE DATE:", msg4)
        self.assertIn("7. Special requirements.", msg4)

    def test_03_dual_5day_4day_reminders_and_cancelled_exclusion(self):
        # Create confirmed service 5 days in the future + cancelled service 5 days in the future
        svc_date = date.today() + timedelta(days=5)
        ds_active = database.create_duty_sheet({
            "booking_id": "BKG-2026-9901",
            "quotation_id": "QTN-2026-00015-R0",
            "service_id": "SGT-REM-1",
            "travel_date": svc_date,
            "destination": "Pattaya",
            "passenger_name": "Guest Reminder",
            "adults": 2, "service_category": "Sightseeing Tours",
            "activity_attraction": "Coral Island Dual Reminder Test",
            "vendor_name": "Coral Marine Tours",
            "booking_status": "Confirmed"
        })
        ds_cancel = database.create_duty_sheet({
            "booking_id": "BKG-2026-9902",
            "quotation_id": "QTN-2026-00015-R0",
            "service_id": "SGT-REM-2",
            "travel_date": svc_date,
            "destination": "Pattaya",
            "passenger_name": "Guest Cancelled",
            "adults": 2, "service_category": "Sightseeing Tours",
            "activity_attraction": "Cancelled Tour",
            "vendor_name": "Coral Marine Tours",
            "booking_status": "Cancelled"
        })

        # Day T-5: First reminder fires for active, NEVER for cancelled
        r_day5 = reminder_scheduler.run_reminder_cycle(reference_date=date.today())
        self.assertGreaterEqual(r_day5["first_reminders_sent"], 1)
        hist_cancel = database.get_reminder_history(duty_sheet_id=ds_cancel)
        self.assertEqual(len(hist_cancel), 0)

        # Day T-4 (still pending): Second reminder fires!
        r_day4 = reminder_scheduler.run_reminder_cycle(reference_date=date.today() + timedelta(days=1))
        self.assertGreaterEqual(r_day4["second_reminders_sent"], 1)

        # Verify vendor_reconfirmation_reminders reflects Second Sent for active & Cancelled for cancelled
        scheds = {r["duty_sheet_id"]: r for r in database.get_vendor_reconfirmation_reminders()}
        self.assertEqual(scheds[ds_active]["status"], "Second Sent")
        self.assertEqual(scheds[ds_cancel]["status"], "Cancelled")

    def test_04_revision_control_protects_confirmed_vendor_bookings(self):
        # Ensure R0 has confirmed duty sheets
        database.generate_duty_sheets_from_quotation("QTN-2026-00015-R0", assigned_staff="Director")
        q0 = database.get_quotation_by_id("QTN-2026-00015-R0")
        p_mod = dict(q0["details"]["payload"])
        p_mod["adults"] = int(p_mod.get("adults", 2)) + 2  # Change passenger count
        calc_mod = models.calculate_quotation_totals(p_mod)

        r1_id = database.create_new_quotation_version(
            "QTN-2026-00015-R0", quote_payload=p_mod, calc_result=calc_mod, created_by="Director"
        )
        self.assertEqual(r1_id, "QTN-2026-00015-R1")

        # Revision impact detects passenger quantity change & flags confirmed bookings for reconfirmation
        impact = database.compare_quotation_revisions_for_vendor_impact("QTN-2026-00015-R0", r1_id)
        self.assertTrue(impact["has_changes"])
        self.assertTrue(any(c["category"] == "Passenger Quantities" for c in impact["changes"]))
        self.assertTrue(impact["requires_reconfirmation"])
        self.assertGreater(len(impact["affected_confirmed_bookings"]), 0)

        # Confirmed duty sheets on R0 were NOT silently modified
        r0_ds = database.get_duty_sheets({"booking_id": "QTN-2026-00015-R0"})
        self.assertGreater(len(r0_ds), 0)
        self.assertEqual(r0_ds[0]["adults"], q0["adults"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
