"""
TRIPTOASIA DMC - COMPREHENSIVE ACCEPTANCE & REGRESSION TEST SUITE
File: tests/test_enhancements.py
Covers all 6 Acceptance Test Scenarios (A-F) + Vehicle Master, Destination Filtering,
Mandatory Validation, Issued Quotation Protection, and Backward Compatibility Regression.
Runs against an isolated copy of triptoasia.db so production records are never modified.
"""

import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Create isolated test database BEFORE importing database.py
_TMP_DIR = tempfile.mkdtemp(prefix="triptoasia_test_")
_PROD_DB = os.path.join(PROJECT_ROOT, "triptoasia.db")
_TEST_DB = os.path.join(_TMP_DIR, "triptoasia_test.db")
if os.path.exists(_PROD_DB):
    shutil.copy2(_PROD_DB, _TEST_DB)
os.environ["TRIPTOASIA_DB_PATH"] = _TEST_DB

import database
import models
import whatsapp_builder
import pdf_generator
import reminder_scheduler


class TestTriptoAsiaEnhancements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.init_db()

    @classmethod
    def tearDownClass(cls):
        try:
            shutil.rmtree(_TMP_DIR, ignore_errors=True)
        except Exception:
            pass

    # =========================================================================
    # TEST SCENARIO A: Pattaya First (3N Pattaya -> 2N Bangkok)
    # =========================================================================
    def test_scenario_a_pattaya_first_sequence_and_stays(self):
        s_date = date(2026, 11, 29)
        e_date = date(2026, 12, 4)
        dests = [
            {"destination_sequence": 1, "destination": "Pattaya", "nights": 3, "check_in": date(2026, 11, 29), "check_out": date(2026, 12, 2)},
            {"destination_sequence": 2, "destination": "Bangkok", "nights": 2, "check_in": date(2026, 12, 2), "check_out": date(2026, 12, 4)},
        ]
        hotels = [
            {"hotel_name": "Holiday Inn Pattaya", "destination": "Pattaya", "room_type": "Standard", "meal_plan": "Breakfast", "check_in": date(2026, 11, 29), "check_out": date(2026, 12, 2), "rooms": 1, "nights": 3, "rate": 2000.0},
            {"hotel_name": "Berkeley Hotel Pratunam", "destination": "Bangkok", "room_type": "Deluxe", "meal_plan": "Breakfast", "check_in": date(2026, 12, 2), "check_out": date(2026, 12, 4), "rooms": 1, "nights": 2, "rate": 2400.0},
        ]
        transfers = [
            {"date": date(2026, 11, 29), "route": "BKK Airport to Pattaya Hotel", "service_type": "Private", "vehicle_type": "Toyota Commuter", "vehicle_category": "Van", "vehicle_capacity": 8, "pax": 2, "vehicles_required": 1, "rate": 3000.0},
            {"date": date(2026, 12, 2), "route": "Pattaya Hotel to Bangkok Hotel", "service_type": "Private", "vehicle_type": "Toyota Fortuner", "vehicle_category": "SUV", "vehicle_capacity": 4, "pax": 2, "vehicles_required": 1, "rate": 2500.0},
            {"date": date(2026, 12, 4), "route": "Bangkok Hotel to BKK Airport", "service_type": "Private", "vehicle_type": "Toyota Fortuner", "vehicle_category": "SUV", "vehicle_capacity": 4, "pax": 2, "vehicles_required": 1, "rate": 1500.0},
        ]
        sightseeing = [
            {"date": date(2026, 11, 30), "activity_date": date(2026, 11, 30), "start_time": "09:00", "end_time": "14:00", "destination": "Pattaya", "attraction_name": "Coral Island Tour", "pricing_basis": "Per Person – SIC", "adult_qty": 2, "adult_rate": 800.0, "child_qty": 0, "child_rate": 600.0},
            {"date": date(2026, 12, 3), "activity_date": date(2026, 12, 3), "start_time": "09:00", "end_time": "16:00", "destination": "Bangkok", "attraction_name": "Safari World & Marine Park", "pricing_basis": "Combined Pricing", "adult_qty": 2, "adult_rate": 1100.0, "child_qty": 0, "child_rate": 800.0, "vehicle_category": "Van", "vehicle_type": "Toyota Commuter", "vehicle_quantity": 1, "vehicle_rate": 3000.0},
        ]

        # 1. Stay details cover BOTH cities in exact order
        stays = models.build_destination_stay_details(dests, hotels, s_date, e_date)
        self.assertEqual(len(stays), 2)
        self.assertEqual(stays[0]["destination"], "Pattaya")
        self.assertEqual(stays[0]["nights"], 3)
        self.assertEqual(stays[0]["hotel_name"], "Holiday Inn Pattaya")
        self.assertEqual(stays[1]["destination"], "Bangkok")
        self.assertEqual(stays[1]["nights"], 2)
        self.assertEqual(stays[1]["hotel_name"], "Berkeley Hotel Pratunam")

        # 2. Itinerary starts from Pattaya, NOT Bangkok
        itin = models.generate_day_wise_itinerary("Pattaya & Bangkok", s_date, e_date, hotels, transfers, sightseeing, destinations_list=dests)
        self.assertEqual(len(itin), 6)  # 5N / 6D
        self.assertEqual(itin[0]["destination"], "Pattaya")
        self.assertIn("Pattaya", itin[0]["title"])
        self.assertIn("Holiday Inn Pattaya", itin[0]["overnight"])
        self.assertEqual(itin[3]["destination"], "Bangkok")
        self.assertIn("Berkeley Hotel Pratunam", itin[3]["overnight"])
        self.assertIn("No overnight stay", itin[5]["overnight"])

        # 3. WhatsApp displays Pattaya – 3 Nights THEN Bangkok – 2 Nights + vehicle details
        payload = {
            "quotation_id": "QTN-2026-00015-R0",
            "client_name": "Mr. Rajesh Sharma",
            "agent_name": "Royal Holidays India",
            "destination": "Pattaya & Bangkok",
            "destinations": dests,
            "travel_start_date": "2026-11-29",
            "return_date": "2026-12-04",
            "adults": 2, "children": 0, "infants": 0,
            "currency": "THB", "markup_type": "PERCENTAGE", "markup_value": 20.0,
            "hotels": hotels, "transfers": transfers, "sightseeing": sightseeing,
            "itinerary_days": itin
        }
        calc = models.calculate_quotation_totals(payload)
        wa = whatsapp_builder.build_whatsapp_message(payload, calc, "QTN-2026-00015-R0")
        self.assertIn("1. *Pattaya – 3 Nights*", wa)
        self.assertIn("2. *Bangkok – 2 Nights*", wa)
        self.assertLess(wa.index("Pattaya – 3 Nights"), wa.index("Bangkok – 2 Nights"))
        self.assertIn("Holiday Inn Pattaya", wa)
        self.assertIn("Berkeley Hotel Pratunam", wa)
        self.assertIn("Toyota Commuter", wa)

        # 4. PDF generates cleanly and contains both destinations in sequence
        html = pdf_generator.generate_quotation_html(payload, calc, "QTN-2026-00015-R0")
        self.assertIn("1. Pattaya (3 Nts)", html)
        self.assertIn("2. Bangkok (2 Nts)", html)
        pdf_bytes = pdf_generator.generate_quotation_pdf(payload, calc, "QTN-2026-00015-R0")
        self.assertTrue(len(pdf_bytes) > 1000)

    # =========================================================================
    # TEST SCENARIO B: Combined Sightseeing with Vehicle Details
    # =========================================================================
    def test_scenario_b_combined_sightseeing_pricing_and_vehicle(self):
        res = models.calculate_sightseeing_cost(
            rate_basis="Combined Pricing",
            adult_qty=2, child_qty=1, infant_qty=0,
            adult_rate=800.0, child_rate=600.0, infant_rate=0.0,
            vehicle_rate=3000.0, vehicle_capacity=8, manual_veh=1,
            pricing_basis="Combined Pricing",
            vehicle_category="Van", vehicle_name="Toyota Commuter"
        )
        self.assertEqual(res["ticket_cost"], 2200.0)
        self.assertEqual(res["transport_cost"], 3000.0)
        self.assertEqual(res["cost"], 5200.0)
        self.assertEqual(res["vehicles_required"], 1)
        self.assertIn("Toyota Commuter", res["service_description"])
        self.assertEqual(res["service_description"], "Attraction Ticket + Toyota Commuter Transfer")

    # =========================================================================
    # TEST SCENARIO C: SIC – Seat-in-Coach (No Private Vehicle / No Private Charter)
    # =========================================================================
    def test_scenario_c_sic_option_and_no_private_charter(self):
        res = models.calculate_sightseeing_cost(
            rate_basis="Per Person – SIC",
            adult_qty=3, child_qty=2, infant_qty=1,
            adult_rate=800.0, child_rate=500.0, infant_rate=100.0,
            vehicle_rate=3500.0,  # Should be ignored for SIC!
            vehicle_capacity=8, manual_veh=1,
            pricing_basis="Per Person – SIC",
            vehicle_category="Van", vehicle_name="Toyota Commuter"
        )
        self.assertEqual(res["transport_cost"], 0.0)
        self.assertEqual(res["vehicles_required"], 0)
        self.assertEqual(res["cost"], 3 * 800.0 + 2 * 500.0 + 1 * 100.0)
        self.assertEqual(res["service_description"], "Seat-in-Coach Transfer")
        self.assertNotIn("Private Charter", res["service_description"])

        # Verify WhatsApp & PDF never show 'Private Charter' for SIC
        payload = {
            "client_name": "Guest SIC",
            "destination": "Pattaya",
            "destinations": [{"destination_sequence": 1, "destination": "Pattaya", "nights": 2, "check_in": "2026-12-01", "check_out": "2026-12-03"}],
            "travel_start_date": "2026-12-01", "return_date": "2026-12-03",
            "adults": 3, "children": 2, "infants": 1, "currency": "THB",
            "hotels": [], "transfers": [],
            "sightseeing": [{
                "date": "2026-12-02", "start_time": "09:00", "end_time": "14:00",
                "destination": "Pattaya", "attraction_name": "Coral Island SIC",
                "pricing_basis": "Per Person – SIC",
                "adult_qty": 3, "child_qty": 2, "infant_qty": 1,
                "adult_rate": 800.0, "child_rate": 500.0, "infant_rate": 100.0
            }]
        }
        calc = models.calculate_quotation_totals(payload)
        wa = whatsapp_builder.build_whatsapp_message(payload, calc, "QTN-SIC-TEST")
        html = pdf_generator.generate_quotation_html(payload, calc, "QTN-SIC-TEST")
        self.assertIn("SIC", wa)
        self.assertNotIn("Private Charter", wa)
        self.assertNotIn("Private Charter", html)

    # =========================================================================
    # TEST SCENARIO D: Save Manually Added Item to Master Data + Duplicate Check
    # =========================================================================
    def test_scenario_d_save_to_master_and_duplicate_prevention(self):
        item = {
            "destination": "Pattaya",
            "attraction_name": "Sanctuary of Truth Wooden Castle",
            "ticket_category": "Standard",
            "rate_basis": "Combined Pricing",
            "pricing_mode": "Combined Pricing",
            "adult_rate": 500.0,
            "child_rate": 250.0,
            "vehicle_rate": 1200.0,
            "vehicle_name": "Toyota Commuter",
            "currency": "THB"
        }
        r1 = database.save_item_to_master("sightseeing", item, created_by="Rajesh Sharma")
        self.assertTrue(r1["ok"], r1["message"])
        self.assertTrue(r1["id"].startswith("SGT"))

        # Duplicate check must block second insert
        r2 = database.save_item_to_master("sightseeing", item, created_by="Rajesh Sharma")
        self.assertFalse(r2["ok"])
        self.assertTrue(r2["duplicate"])

        # Immediately selectable in master & destination-filtered dropdown
        all_sgt = database.get_master_data("sightseeing_rate_master")
        pattaya_sgt = database.filter_master_by_destination(all_sgt, ["Pattaya"])
        saved_rec = next((x for x in pattaya_sgt if x["sightseeing_id"] == r1["id"]), None)
        self.assertIsNotNone(saved_rec)
        self.assertEqual(saved_rec["created_by"], "Rajesh Sharma")
        self.assertTrue(bool(saved_rec["created_at"]))

        # Not returned when filtering strictly for Phuket
        phuket_sgt = database.filter_master_by_destination(all_sgt, ["Phuket"])
        self.assertFalse(any(x["sightseeing_id"] == r1["id"] for x in phuket_sgt))

    # =========================================================================
    # TEST SCENARIO E: Scheduling Conflicts & Out-of-Range Warnings
    # =========================================================================
    def test_scenario_e_scheduling_conflicts(self):
        sightseeing = [
            {"date": date(2026, 12, 2), "start_time": "09:00", "end_time": "14:00", "destination": "Pattaya", "attraction_name": "Coral Island"},
            {"date": date(2026, 12, 2), "start_time": "13:00", "end_time": "16:00", "destination": "Pattaya", "attraction_name": "Nong Nooch Village"},
            {"date": date(2026, 12, 10), "start_time": "10:00", "end_time": "12:00", "destination": "Pattaya", "attraction_name": "Late Activity"},
        ]
        transfers = [
            {"date": date(2026, 12, 2), "route": "Pattaya Hotel to Bangkok Hotel", "pickup_time": "11:00"}
        ]
        conflicts = models.detect_schedule_conflicts(
            sightseeing, transfers,
            start_date=date(2026, 11, 29), return_date=date(2026, 12, 4)
        )
        types = {c["type"] for c in conflicts}
        self.assertIn("sightseeing_overlap", types)
        self.assertIn("transfer_conflict", types)
        self.assertIn("out_of_range", types)

        # Non-overlapping example from prompt: 09:00-14:00 and 18:00-19:30
        clean_sgt = [
            {"date": date(2026, 12, 2), "start_time": "09:00", "end_time": "14:00", "destination": "Pattaya", "attraction_name": "Coral Island"},
            {"date": date(2026, 12, 2), "start_time": "18:00", "end_time": "19:30", "destination": "Pattaya", "attraction_name": "Alcazar Show"},
        ]
        clean_conflicts = models.detect_schedule_conflicts(
            clean_sgt, [], start_date=date(2026, 11, 29), return_date=date(2026, 12, 4)
        )
        self.assertEqual(len(clean_conflicts), 0)

    # =========================================================================
    # TEST SCENARIO F: Duty Sheet, Checklist & Vendor Reconfirmation Reminders
    # =========================================================================
    def test_scenario_f_vendor_reconfirmation_and_checklist(self):
        svc_date = date.today() + timedelta(days=5)
        ds_id = database.create_duty_sheet({
            "booking_id": "BKG-2026-0015",
            "quotation_id": "QTN-2026-00015-R0",
            "travel_date": svc_date,
            "destination": "Pattaya",
            "passenger_name": "Mr. Rajesh Sharma",
            "adults": 4, "children": 1, "infants": 0,
            "service_category": "Sightseeing Tours",
            "activity_attraction": "Coral Island Tour",
            "pickup_location": "Holiday Inn Pattaya",
            "drop_location": "Bali Hai Pier",
            "pickup_time": "09:00", "end_time": "14:00",
            "vehicle_type": "Toyota Commuter", "vehicle_quantity": 1,
            "vendor_name": "Coral Marine Tours", "vendor_contact": "+66 84 333 4455",
            "vendor_cost": 4500.0, "customer_selling_price": 5400.0,
            "assigned_staff": "Operations Desk"
        })
        rec = database.get_duty_sheet_by_id(ds_id)
        self.assertEqual(rec["reminder_date"], date.today().strftime("%Y-%m-%d"))

        # 1. Run reminder cycle -> creates In-App reminder
        run1 = reminder_scheduler.run_reminder_cycle(reference_date=date.today())
        self.assertGreaterEqual(run1["due_services_found"], 1)
        self.assertGreaterEqual(run1["in_app_created"], 1)

        # 2. Running again on same day must prevent duplicates
        run2 = reminder_scheduler.run_reminder_cycle(reference_date=date.today())
        self.assertEqual(run2["in_app_created"], 0)
        self.assertGreaterEqual(run2["skipped_duplicates"], 1)

        # 3. Checklist enforcement: marking Reconfirmed with incomplete checklist MUST FAIL
        ok_premature, msg_premature = database.update_duty_sheet(
            ds_id, {"vendor_confirmation_status": "Reconfirmed"}, user_role="Reservation Staff"
        )
        self.assertFalse(ok_premature)
        self.assertIn("checklist", msg_premature.lower())

        # 4. Completing all 8 checklist items allows marking Reconfirmed
        full_chk = database.get_default_checklist()
        for item in full_chk:
            item["checked"] = True
        ok_done, _ = database.update_duty_sheet(
            ds_id,
            {"vendor_confirmation_status": "Reconfirmed", "booking_status": "Reconfirmed", "checklist": full_chk},
            user_role="Reservation Staff"
        )
        self.assertTrue(ok_done)
        updated = database.get_duty_sheet_by_id(ds_id)
        self.assertEqual(updated["vendor_confirmation_status"], "Reconfirmed")

    # =========================================================================
    # MODULE 3 & 7 & 11: Vehicle Capacity, Validation & Regression on Existing Quotes
    # =========================================================================
    def test_vehicle_master_capacity_and_validation(self):
        fleet = models.get_vehicles_from_master()
        self.assertTrue(len(fleet) > 0)
        for v in fleet:
            self.assertGreater(v["recommended_passenger_capacity"], 0)
            self.assertGreaterEqual(v["max_passenger_capacity"], v["recommended_passenger_capacity"])

        # Capacity check detects exceeded passengers
        chk = models.check_vehicle_capacity(total_pax=12, vehicle_qty=1, recommended_cap=8, max_cap=10)
        self.assertEqual(chk["status"], "exceeded")
        self.assertEqual(chk["recommended_vehicles"], 2)

        # Validation catches missing lead passenger & mismatched destination nights
        bad_payload = {
            "client_name": "",
            "agent_name": "Direct Partner",
            "destination": "Pattaya",
            "destinations": [{"destination_sequence": 1, "destination": "Pattaya", "nights": 2}],
            "travel_start_date": "2026-12-01",
            "return_date": "2026-12-05",  # 4 nights vs 2 dest nights
            "adults": 2, "children": 0, "infants": 0, "currency": "THB",
            "hotels": [{"hotel_name": "", "check_in": "2026-12-01", "check_out": "2026-12-01", "rooms": 1, "rate": 0}],
            "transfers": [],
            "sightseeing": [{
                "attraction_name": "Coral Island", "destination": "Pattaya", "date": "2026-12-02",
                "pricing_basis": "Combined Pricing", "adult_qty": 2, "adult_rate": 800,
                "vehicle_type": "", "vehicle_quantity": 0, "vehicle_rate": 0,
                "start_time": "09:00", "end_time": "14:00"
            }]
        }
        val = models.validate_quotation(bad_payload, {"total_net_cost": 0, "final_selling_price": 0})
        self.assertFalse(val["is_valid_for_issue"])
        err_msgs = " | ".join(e["message"] for e in val["errors"])
        self.assertIn("Lead Passenger", err_msgs)
        self.assertIn("do not match total travel nights", err_msgs)
        self.assertIn("Sightseeing vehicle has not been selected", err_msgs)

    def test_existing_quotations_regression_and_version_protection(self):
        # Verify existing quotation in triptoasia.db loads and renders cleanly without loss
        q14 = database.get_quotation_by_id("QTN-2026-00014-R0")
        if q14:
            payload = q14["details"]["payload"]
            orig_total = q14["final_selling_price"]
            recalc = models.calculate_quotation_totals(payload)
            self.assertAlmostEqual(recalc["final_selling_price"], orig_total, places=2)
            wa = whatsapp_builder.build_whatsapp_message(payload, recalc, "QTN-2026-00014-R0")
            self.assertIn("Pattaya", wa)
            pdf_bytes = pdf_generator.generate_quotation_pdf(payload, recalc, "QTN-2026-00014-R0")
            self.assertTrue(len(pdf_bytes) > 1000)

            # Revision protection creates R1 while preserving R0
            rev_id = database.create_new_quotation_version("QTN-2026-00014-R0", created_by="Tester")
            self.assertEqual(rev_id, "QTN-2026-00014-R1")
            orig_still = database.get_quotation_by_id("QTN-2026-00014-R0")
            self.assertIsNotNone(orig_still)
            self.assertEqual(orig_still["final_selling_price"], orig_total)


if __name__ == "__main__":
    unittest.main(verbosity=2)
