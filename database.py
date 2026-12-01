"""
TRIPTOASIA DMC - DATABASE & MASTER DATA PERSISTENCE
File: database.py
Stores all 10 Masters, Quotations, and System Settings in SQLite.
Also provides Excel Export/Import (.xlsx) for full interoperability.
"""

import sqlite3
import json
import os
import time
import hashlib
import re
import secrets
from datetime import datetime, date, timedelta

import tempfile
import shutil

def json_serial(obj):
    """JSON serializer for objects not serializable by default json code (date, datetime, etc.)"""
    if isinstance(obj, (datetime, date)):
        return obj.strftime("%Y-%m-%d") if isinstance(obj, date) and not isinstance(obj, datetime) else obj.isoformat()
    return str(obj)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "triptoasia.db")
_RESOLVED_DB_PATH = None

def get_db_path():
    """Resolves the best writable database path, handling Streamlit Cloud read-only mounts gracefully."""
    global _RESOLVED_DB_PATH
    if _RESOLVED_DB_PATH:
        return _RESOLVED_DB_PATH

    env_path = os.environ.get("TRIPTOASIA_DB_PATH")
    if env_path:
        _RESOLVED_DB_PATH = env_path
        return _RESOLVED_DB_PATH

    # Test if repository directory can create/write SQLite files
    try:
        if os.path.exists(DEFAULT_DB_PATH):
            if os.access(DEFAULT_DB_PATH, os.R_OK | os.W_OK):
                # Verify we can actually open it for writing
                test_conn = sqlite3.connect(DEFAULT_DB_PATH, timeout=5.0)
                test_conn.execute("CREATE TABLE IF NOT EXISTS _write_test (id INTEGER PRIMARY KEY)")
                test_conn.commit()
                test_conn.close()
                _RESOLVED_DB_PATH = DEFAULT_DB_PATH
                return _RESOLVED_DB_PATH
        else:
            # Check if directory allows file creation
            test_file = os.path.join(BASE_DIR, ".write_test_tmp")
            with open(test_file, "w") as f:
                f.write("test")
            os.remove(test_file)
            _RESOLVED_DB_PATH = DEFAULT_DB_PATH
            return _RESOLVED_DB_PATH
    except Exception as e:
        print(f"[database.py] Primary DB path {DEFAULT_DB_PATH} not writable: {e}. Switching to temp directory fallback.")

    # Fallback to user-writable temp directory (Streamlit Cloud sandbox)
    fallback_dir = os.path.join(tempfile.gettempdir(), "triptoasia_db")
    os.makedirs(fallback_dir, exist_ok=True)
    fallback_path = os.path.join(fallback_dir, "triptoasia.db")
    if not os.path.exists(fallback_path) and os.path.exists(DEFAULT_DB_PATH):
        try:
            shutil.copy2(DEFAULT_DB_PATH, fallback_path)
            print(f"[database.py] Seeded database copied to fallback: {fallback_path}")
        except Exception as ce:
            print(f"[database.py] Could not copy existing DB to fallback: {ce}")

    _RESOLVED_DB_PATH = fallback_path
    return _RESOLVED_DB_PATH

DB_PATH = get_db_path()

def get_connection():
    target_path = get_db_path()
    try:
        conn = sqlite3.connect(target_path, timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
        except Exception:
            pass
        return conn
    except sqlite3.OperationalError as e:
        # If locked or read-only error persists, attempt tempdir fallback
        fallback_path = os.path.join(tempfile.gettempdir(), "triptoasia_db", "triptoasia.db")
        os.makedirs(os.path.dirname(fallback_path), exist_ok=True)
        if target_path != fallback_path and os.path.exists(target_path) and not os.path.exists(fallback_path):
            try:
                shutil.copy2(target_path, fallback_path)
            except Exception:
                pass
        conn = sqlite3.connect(fallback_path, timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # 01 DESTINATION_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS destination_master (
        destination_id TEXT PRIMARY KEY,
        destination_name TEXT NOT NULL,
        country TEXT NOT NULL,
        airport_code TEXT,
        status TEXT DEFAULT 'Active',
        remarks TEXT
    )
    ''')
    
    # 02 SUPPLIER_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS supplier_master (
        supplier_id TEXT PRIMARY KEY,
        supplier_name TEXT NOT NULL,
        service_type TEXT NOT NULL,
        contact_person TEXT,
        phone TEXT,
        email TEXT,
        destination TEXT,
        payment_terms TEXT,
        bank_details TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 03 VEHICLE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS vehicle_master (
        vehicle_id TEXT PRIMARY KEY,
        vehicle_name TEXT NOT NULL,
        vehicle_category TEXT NOT NULL,
        seating_capacity INTEGER NOT NULL,
        luggage_capacity INTEGER,
        destination TEXT,
        air_conditioning TEXT DEFAULT 'Yes',
        supplier TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 04 HOTEL_RATE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS hotel_rate_master (
        hotel_id TEXT PRIMARY KEY,
        destination TEXT NOT NULL,
        hotel_name TEXT NOT NULL,
        star_category TEXT,
        room_type TEXT NOT NULL,
        meal_plan TEXT NOT NULL,
        occupancy TEXT DEFAULT '2 Adults',
        extra_bed_rate REAL DEFAULT 0,
        child_rate REAL DEFAULT 0,
        room_rate REAL NOT NULL,
        currency TEXT DEFAULT 'THB',
        supplier TEXT,
        valid_from TEXT,
        valid_to TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 05 TRANSFER_RATE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS transfer_rate_master (
        transfer_id TEXT PRIMARY KEY,
        destination TEXT NOT NULL,
        pickup_location TEXT NOT NULL,
        drop_location TEXT NOT NULL,
        transfer_type TEXT DEFAULT 'Private',
        vehicle_id TEXT,
        vehicle_name TEXT,
        vehicle_capacity INTEGER DEFAULT 10,
        rate_per_vehicle REAL NOT NULL,
        currency TEXT DEFAULT 'THB',
        supplier TEXT,
        valid_from TEXT,
        valid_to TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 06 SIGHTSEEING_RATE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS sightseeing_rate_master (
        sightseeing_id TEXT PRIMARY KEY,
        destination TEXT NOT NULL,
        attraction_name TEXT NOT NULL,
        ticket_category TEXT DEFAULT 'Standard',
        rate_basis TEXT NOT NULL,
        vehicle_id TEXT,
        vehicle_name TEXT,
        adult_rate REAL DEFAULT 0,
        child_rate REAL DEFAULT 0,
        infant_rate REAL DEFAULT 0,
        vehicle_rate REAL DEFAULT 0,
        supplier TEXT,
        currency TEXT DEFAULT 'THB',
        valid_from TEXT,
        valid_to TEXT,
        inclusions TEXT,
        exclusions TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 07 GUIDE_RATE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS guide_rate_master (
        guide_id TEXT PRIMARY KEY,
        destination TEXT NOT NULL,
        language TEXT NOT NULL,
        service_type TEXT NOT NULL,
        full_day_rate REAL NOT NULL,
        half_day_rate REAL NOT NULL,
        currency TEXT DEFAULT 'THB',
        supplier TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 08 EXTRA_SERVICE_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS extra_service_master (
        service_id TEXT PRIMARY KEY,
        destination TEXT NOT NULL,
        service_name TEXT NOT NULL,
        category TEXT NOT NULL,
        rate_basis TEXT NOT NULL,
        net_rate REAL NOT NULL,
        currency TEXT DEFAULT 'THB',
        supplier TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')
    
    # 10 AGENT_MARKUP_MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS agent_markup_master (
        agent_id TEXT PRIMARY KEY,
        company_name TEXT NOT NULL,
        contact_person TEXT,
        city TEXT,
        country TEXT DEFAULT 'India',
        phone TEXT,
        email TEXT,
        default_currency TEXT DEFAULT 'THB',
        default_markup_percent REAL DEFAULT 20.0,
        fixed_markup REAL DEFAULT 0.0,
        credit_limit REAL DEFAULT 0.0,
        payment_terms TEXT DEFAULT 'Advance',
        status TEXT DEFAULT 'Active'
    )
    ''')

    # DUAL-OFFICE PROFILES (India & Thailand)
    c.execute('''
    CREATE TABLE IF NOT EXISTS office_profiles (
        office_id TEXT PRIMARY KEY,
        country TEXT NOT NULL,
        office_name TEXT NOT NULL,
        legal_entity_name TEXT,
        trade_name TEXT,
        address_line1 TEXT,
        address_line2 TEXT,
        city TEXT,
        state TEXT,
        pincode TEXT,
        country_name TEXT,
        registered_address TEXT,
        operating_address TEXT,
        branch_address TEXT,
        phone1 TEXT,
        phone2 TEXT,
        whatsapp TEXT,
        email TEXT,
        reservations_email TEXT,
        accounts_email TEXT,
        website TEXT,
        office_manager_name TEXT,
        office_manager_email TEXT,
        director_name TEXT,
        status TEXT DEFAULT 'Active'
    )
    ''')

    # BANK ACCOUNTS (India & Thailand)
    c.execute('''
    CREATE TABLE IF NOT EXISTS bank_accounts (
        bank_id TEXT PRIMARY KEY,
        country TEXT NOT NULL,
        bank_name TEXT NOT NULL,
        account_holder TEXT NOT NULL,
        account_number TEXT NOT NULL,
        account_type TEXT DEFAULT 'Current',
        ifsc_code TEXT,
        swift_code TEXT,
        branch_name TEXT,
        branch_address TEXT,
        currency TEXT DEFAULT 'THB',
        upi_id TEXT,
        contact_details TEXT,
        international_transfer_details TEXT,
        is_default INTEGER DEFAULT 0,
        status TEXT DEFAULT 'Active'
    )
    ''')

    # STATUTORY REGISTRATIONS & LICENCES (India & Thailand)
    c.execute('''
    CREATE TABLE IF NOT EXISTS statutory_registrations (
        reg_id TEXT PRIMARY KEY,
        country TEXT NOT NULL,
        reg_type TEXT NOT NULL,
        reg_number TEXT NOT NULL,
        trade_name TEXT,
        state TEXT,
        reg_date TEXT,
        expiry_date TEXT,
        status TEXT DEFAULT 'Active',
        remarks TEXT
    )
    ''')

    # LEAD PASSENGER MASTER
    c.execute('''
    CREATE TABLE IF NOT EXISTS lead_passenger_master (
        passenger_id TEXT PRIMARY KEY,
        passenger_name TEXT NOT NULL,
        mobile_number TEXT,
        whatsapp_number TEXT,
        email TEXT,
        nationality TEXT DEFAULT 'Indian',
        country TEXT DEFAULT 'India',
        city TEXT,
        passport_number TEXT,
        remarks TEXT,
        status TEXT DEFAULT 'Active',
        created_at TEXT
    )
    ''')
    
    # QUOTATIONS TABLE
    c.execute('''
    CREATE TABLE IF NOT EXISTS quotations (
        quotation_id TEXT PRIMARY KEY,
        base_id TEXT NOT NULL,
        revision INTEGER DEFAULT 0,
        date TEXT NOT NULL,
        client_name TEXT NOT NULL,
        agent_id TEXT,
        agent_name TEXT,
        destination TEXT,
        travel_start_date TEXT,
        return_date TEXT,
        total_days INTEGER,
        total_nights INTEGER,
        adults INTEGER,
        children INTEGER,
        infants INTEGER,
        currency TEXT,
        total_net_cost REAL,
        markup_type TEXT,
        markup_value REAL,
        markup_amount REAL,
        final_selling_price REAL,
        cost_per_pax REAL,
        selling_per_pax REAL,
        status TEXT DEFAULT 'Draft',
        payload_json TEXT,
        created_at TEXT,
        is_deleted INTEGER DEFAULT 0,
        deleted_at TEXT,
        deleted_by TEXT,
        modified_at TEXT,
        modified_by TEXT,
        parent_quote_id TEXT,
        version_notes TEXT
    )
    ''')

    # Ensure schema migrations on existing database (safe additive ALTER TABLE only)
    def _ensure_columns(table_name, cols_spec):
        existing_cols = [r[1] for r in c.execute(f"PRAGMA table_info({table_name})").fetchall()]
        for col, ctype in cols_spec:
            if col not in existing_cols:
                try:
                    c.execute(f"ALTER TABLE {table_name} ADD COLUMN {col} {ctype}")
                except Exception:
                    pass

    _ensure_columns("quotations", [
        ("is_deleted", "INTEGER DEFAULT 0"),
        ("deleted_at", "TEXT"),
        ("deleted_by", "TEXT"),
        ("modified_at", "TEXT"),
        ("modified_by", "TEXT"),
        ("parent_quote_id", "TEXT"),
        ("version_notes", "TEXT")
    ])

    _ensure_columns("destination_master", [
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("supplier_master", [
        ("whatsapp_number", "TEXT"),
        ("preferred_language", "TEXT DEFAULT 'English'"),
        ("remarks", "TEXT"),
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])
    try:
        c.execute("""
            UPDATE supplier_master
            SET whatsapp_number = phone
            WHERE (whatsapp_number IS NULL OR TRIM(whatsapp_number) = '')
              AND phone IS NOT NULL AND TRIM(phone) != ''
        """)
        c.execute("""
            UPDATE supplier_master
            SET preferred_language = 'English'
            WHERE preferred_language IS NULL OR TRIM(preferred_language) = ''
        """)
    except Exception:
        pass

    _ensure_columns("vehicle_master", [
        ("recommended_passenger_capacity", "INTEGER"),
        ("max_passenger_capacity", "INTEGER"),
        ("country", "TEXT DEFAULT 'Thailand'"),
        ("remarks", "TEXT"),
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("hotel_rate_master", [
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("transfer_rate_master", [
        ("vehicle_name", "TEXT"),
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("sightseeing_rate_master", [
        ("vehicle_name", "TEXT"),
        ("pricing_mode", "TEXT"),
        ("vehicle_category", "TEXT"),
        ("default_start_time", "TEXT DEFAULT '09:00'"),
        ("default_end_time", "TEXT DEFAULT '13:00'"),
        ("service_description", "TEXT"),
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("guide_rate_master", [
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("extra_service_master", [
        ("is_global", "INTEGER DEFAULT 0"),
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    _ensure_columns("agent_markup_master", [
        ("created_by", "TEXT"),
        ("created_at", "TEXT")
    ])

    # Backfill vehicle_master recommended & max passenger capacities safely
    try:
        c.execute("""
            UPDATE vehicle_master
            SET max_passenger_capacity = seating_capacity
            WHERE max_passenger_capacity IS NULL OR max_passenger_capacity <= 0
        """)
        c.execute("""
            UPDATE vehicle_master
            SET recommended_passenger_capacity = CASE
                WHEN seating_capacity >= 30 THEN seating_capacity - 5
                WHEN seating_capacity >= 15 THEN seating_capacity - 2
                WHEN seating_capacity >= 9 THEN seating_capacity - 2
                WHEN seating_capacity >= 5 THEN seating_capacity - 1
                ELSE seating_capacity
            END
            WHERE recommended_passenger_capacity IS NULL OR recommended_passenger_capacity <= 0
        """)
        c.execute("""
            UPDATE vehicle_master
            SET country = 'Thailand'
            WHERE country IS NULL OR TRIM(country) = ''
        """)
    except Exception:
        pass

    # Backfill global flags for services applicable across all destinations
    for tbl in ("vehicle_master", "hotel_rate_master", "transfer_rate_master",
                "sightseeing_rate_master", "guide_rate_master", "extra_service_master", "supplier_master"):
        try:
            c.execute(f"""
                UPDATE {tbl}
                SET is_global = 1
                WHERE is_global IS NULL OR (
                    is_global = 0 AND (
                        LOWER(COALESCE(destination, '')) LIKE '%all%'
                        OR LOWER(COALESCE(destination, '')) LIKE '%global%'
                    )
                )
            """)
        except Exception:
            pass

    try:
        c.execute("""
            UPDATE transfer_rate_master 
            SET vehicle_name = (SELECT vehicle_name FROM vehicle_master WHERE vehicle_master.vehicle_id = transfer_rate_master.vehicle_id)
            WHERE (vehicle_name IS NULL OR vehicle_name = '') AND vehicle_id IS NOT NULL AND vehicle_id != ''
        """)
    except Exception:
        pass

    try:
        c.execute("""
            UPDATE sightseeing_rate_master 
            SET vehicle_name = (SELECT vehicle_name FROM vehicle_master WHERE vehicle_master.vehicle_id = sightseeing_rate_master.vehicle_id)
            WHERE (vehicle_name IS NULL OR vehicle_name = '') AND vehicle_id IS NOT NULL AND vehicle_id != ''
        """)
    except Exception:
        pass

    # NORMALIZED QUOTATION DESTINATIONS TABLE (Module 6 & 10)
    c.execute('''
    CREATE TABLE IF NOT EXISTS quotation_destinations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id TEXT NOT NULL,
        destination_sequence INTEGER NOT NULL DEFAULT 1,
        destination_id TEXT,
        destination_name TEXT NOT NULL,
        nights INTEGER NOT NULL DEFAULT 1,
        check_in_date TEXT,
        check_out_date TEXT
    )
    ''')

    # NORMALIZED QUOTATION SIGHTSEEING TABLE (Module 1, 4 & 10)
    c.execute('''
    CREATE TABLE IF NOT EXISTS quotation_sightseeing (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id TEXT NOT NULL,
        destination_id TEXT,
        destination_name TEXT,
        attraction_name TEXT NOT NULL,
        activity_date TEXT,
        start_time TEXT,
        end_time TEXT,
        duration_minutes INTEGER DEFAULT 0,
        pricing_basis TEXT,
        vehicle_id TEXT,
        vehicle_type TEXT,
        vehicle_quantity INTEGER DEFAULT 0,
        service_description TEXT,
        master_record_id TEXT
    )
    ''')

    # VENDOR DUTY SHEET TABLE (Module 9 & 10)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_duty_sheets (
        duty_sheet_id TEXT PRIMARY KEY,
        booking_id TEXT NOT NULL,
        quotation_id TEXT NOT NULL,
        service_id TEXT,
        service_category TEXT NOT NULL,
        service_type TEXT,
        travel_date TEXT NOT NULL,
        destination TEXT,
        passenger_name TEXT,
        adults INTEGER DEFAULT 0,
        children INTEGER DEFAULT 0,
        infants INTEGER DEFAULT 0,
        activity_attraction TEXT,
        hotel_name TEXT,
        pickup_location TEXT,
        drop_location TEXT,
        pickup_time TEXT,
        end_time TEXT,
        vehicle_type TEXT,
        vehicle_quantity INTEGER DEFAULT 0,
        vendor_id TEXT,
        vendor_name TEXT,
        vendor_contact TEXT,
        vendor_cost REAL DEFAULT 0.0,
        customer_selling_price REAL DEFAULT 0.0,
        currency TEXT DEFAULT 'THB',
        booking_status TEXT DEFAULT 'Confirmed',
        vendor_confirmation_status TEXT DEFAULT 'Not Contacted',
        payment_status TEXT DEFAULT 'Pending',
        assigned_staff TEXT DEFAULT 'Operations Desk',
        reminder_date TEXT,
        last_reminder_sent_at TEXT,
        checklist_json TEXT,
        exception_approved INTEGER DEFAULT 0,
        exception_reason TEXT,
        exception_by TEXT,
        remarks TEXT,
        created_at TEXT,
        updated_at TEXT
    )
    ''')

    # REMINDER HISTORY TABLE (Module 9 & 10)
    c.execute('''
    CREATE TABLE IF NOT EXISTS reminder_history (
        reminder_id TEXT PRIMARY KEY,
        duty_sheet_id TEXT NOT NULL,
        booking_id TEXT,
        reminder_type TEXT NOT NULL,
        recipient TEXT,
        message TEXT,
        scheduled_at TEXT,
        sent_at TEXT,
        delivery_status TEXT DEFAULT 'Pending',
        retry_count INTEGER DEFAULT 0,
        error_message TEXT,
        created_at TEXT
    )
    ''')

    # CONFIRMED VENDOR-SERVICE MAPPINGS (Section 8)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_service_mappings (
        mapping_id TEXT PRIMARY KEY,
        service_category TEXT NOT NULL,
        service_key TEXT NOT NULL,
        destination TEXT,
        vendor_id TEXT NOT NULL,
        vendor_name TEXT NOT NULL,
        approved_by TEXT,
        created_at TEXT
    )
    ''')

    # QUOTATION VENDOR SERVICES (Section 3, 4, 5, 13)
    c.execute('''
    CREATE TABLE IF NOT EXISTS quotation_vendor_services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id TEXT NOT NULL,
        quotation_revision INTEGER DEFAULT 0,
        booking_id TEXT,
        service_id TEXT NOT NULL,
        service_category TEXT NOT NULL,
        service_name TEXT NOT NULL,
        destination_id TEXT,
        destination TEXT,
        service_date TEXT,
        end_date TEXT,
        start_time TEXT,
        end_time TEXT,
        vendor_id TEXT,
        vendor_name TEXT,
        vendor_whatsapp TEXT,
        current_vendor_cost REAL DEFAULT 0.0,
        target_rate REAL DEFAULT 0.0,
        revised_vendor_rate REAL DEFAULT 0.0,
        final_agreed_rate REAL DEFAULT 0.0,
        currency TEXT DEFAULT 'THB',
        negotiation_remarks TEXT,
        comm_status TEXT DEFAULT 'Not Contacted',
        is_booking_confirmed INTEGER DEFAULT 0,
        details_json TEXT,
        created_at TEXT,
        updated_at TEXT,
        UNIQUE(quotation_id, service_id)
    )
    ''')

    # VENDOR COMMUNICATIONS (Section 7, 12, 13)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_communications (
        comm_id TEXT PRIMARY KEY,
        quotation_id TEXT NOT NULL,
        quotation_revision INTEGER DEFAULT 0,
        booking_id TEXT,
        vendor_id TEXT,
        vendor_name TEXT,
        service_ids_json TEXT,
        message_type TEXT NOT NULL,
        message_content TEXT NOT NULL,
        whatsapp_number TEXT,
        generated_date TEXT NOT NULL,
        generated_by TEXT,
        sent_status TEXT DEFAULT 'Generated',
        sent_at TEXT,
        vendor_reply TEXT,
        reply_date TEXT,
        remarks TEXT,
        updated_at TEXT
    )
    ''')

    # IMMUTABLE VENDOR COMMUNICATION HISTORY AUDIT LOG (Section 12 & 13)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_communication_history (
        history_id TEXT PRIMARY KEY,
        comm_id TEXT NOT NULL,
        quotation_id TEXT NOT NULL,
        quotation_revision INTEGER DEFAULT 0,
        booking_id TEXT,
        vendor_id TEXT,
        vendor_name TEXT,
        service_id TEXT,
        message_type TEXT NOT NULL,
        message_content TEXT NOT NULL,
        whatsapp_number TEXT,
        generated_date TEXT NOT NULL,
        generated_by TEXT,
        sent_status TEXT DEFAULT 'Generated',
        vendor_reply TEXT,
        reply_date TEXT,
        remarks TEXT,
        action_by TEXT,
        action_type TEXT DEFAULT 'Generated',
        created_at TEXT
    )
    ''')

    # VENDOR SERVICE STATUS TRACKING (Section 9 & 13)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_service_status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id TEXT NOT NULL,
        booking_id TEXT,
        service_id TEXT NOT NULL,
        vendor_id TEXT,
        status TEXT NOT NULL DEFAULT 'Not Contacted',
        updated_by TEXT,
        updated_at TEXT,
        notes TEXT,
        UNIQUE(quotation_id, service_id)
    )
    ''')

    # VENDOR RECONFIRMATION REMINDERS (5-day First + 4-day Second, Section 10 & 13)
    c.execute('''
    CREATE TABLE IF NOT EXISTS vendor_reconfirmation_reminders (
        reminder_schedule_id TEXT PRIMARY KEY,
        duty_sheet_id TEXT NOT NULL UNIQUE,
        booking_id TEXT,
        quotation_id TEXT,
        service_id TEXT,
        vendor_id TEXT,
        vendor_name TEXT,
        service_date TEXT NOT NULL,
        first_reminder_date TEXT NOT NULL,
        second_reminder_date TEXT NOT NULL,
        first_sent_at TEXT,
        second_sent_at TEXT,
        status TEXT DEFAULT 'Pending',
        updated_at TEXT
    )
    ''')
    
    # SETTINGS TABLE
    c.execute('''
    CREATE TABLE IF NOT EXISTS system_settings (
        setting_key TEXT PRIMARY KEY,
        setting_val TEXT
    )
    ''')

    # GITHUB SYNC HISTORY TABLE (Module 5)
    c.execute('''
    CREATE TABLE IF NOT EXISTS github_sync_history (
        sync_id TEXT PRIMARY KEY,
        sync_date TEXT NOT NULL,
        commit_id TEXT,
        commit_message TEXT,
        files_uploaded INTEGER DEFAULT 0,
        files_modified INTEGER DEFAULT 0,
        sync_status TEXT DEFAULT 'Success',
        user TEXT DEFAULT 'Super Admin',
        commit_url TEXT,
        details_json TEXT,
        error_message TEXT
    )
    ''')

    # USERS TABLE (Module 2 - RBAC & Authentication)
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        employee_name TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        role TEXT NOT NULL,
        status TEXT DEFAULT 'Active',
        created_at TEXT,
        last_login TEXT
    )
    ''')
    
    conn.commit()
    try:
        seed_initial_data(conn)
    except Exception as e:
        print(f"Warning: seed_initial_data error: {e}")
    try:
        seed_initial_users(conn)
    except Exception as e:
        print(f"Warning: seed_initial_users error: {e}")
    finally:
        conn.close()

def seed_initial_data(conn):
    try:
        c = conn.cursor()
        
        # 1. Check destinations
        c.execute("SELECT COUNT(*) FROM destination_master")
        if c.fetchone()[0] == 0:
            dests = [
                ("DST0001", "Bangkok", "Thailand", "BKK / DMK", "Active", "Capital City & Gateway"),
                ("DST0002", "Pattaya", "Thailand", "UTP / BKK", "Active", "Beach Resort & Entertainment"),
                ("DST0003", "Phuket", "Thailand", "HKT", "Active", "Island & Marine Attractions"),
                ("DST0004", "Krabi", "Thailand", "KBV", "Active", "Beaches, Limestone Cliffs & Islands"),
                ("DST0005", "Chiang Mai", "Thailand", "CNX", "Active", "Northern Culture & Nature"),
                ("DST0006", "Koh Samui", "Thailand", "USM", "Active", "Gulf of Thailand Luxury Island")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO destination_master
                (destination_id, destination_name, country, airport_code, status, remarks)
                VALUES (?, ?, ?, ?, ?, ?)
            """, dests)
        
        # 2. Check suppliers
        c.execute("SELECT COUNT(*) FROM supplier_master")
        if c.fetchone()[0] == 0:
            sups = [
                ("SUP0001", "Siam Hotel Beds", "Hotels", "Khun Chai", "+66 89 111 2233", "chai@siamhotelbeds.com", "Bangkok & Pattaya", "Credit 15 Days", "Kasikornbank 012-3-45678-9", "Active"),
                ("SUP0002", "ABC Transport", "Transfers & Vehicles", "Khun Prasert", "+66 81 999 8877", "transport@abctransport.co.th", "Bangkok & Pattaya", "Weekly Settlement", "Bangkok Bank 101-4-56789-0", "Active"),
                ("SUP0003", "Coral Marine Tours", "Sightseeing & Boats", "Khun Somchai", "+66 84 333 4455", "somchai@coralmarine.com", "Pattaya", "Advance Deposit", "Siam Commercial Bank 405-2-34567-8", "Active"),
                ("SUP0004", "Safari World PCL", "Sightseeing", "Khun Nattaya", "+66 2 914 4100", "sales@safariworld.com", "Bangkok", "Advance Voucher", "Bangkok Bank 056-1-98765-4", "Active"),
                ("SUP0005", "Andaman Transit", "Transfers & Boats", "Khun Wichai", "+66 82 444 5566", "wichai@andamantransit.com", "Phuket & Krabi", "Credit 7 Days", "Krungthai Bank 302-8-12345-6", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO supplier_master
                (supplier_id, supplier_name, service_type, contact_person, phone, email, destination, payment_terms, bank_details, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sups)

        # 3. Check vehicles
        c.execute("SELECT COUNT(*) FROM vehicle_master")
        if c.fetchone()[0] == 0:
            vehs = [
                ("VEH0001", "Toyota Commuter", "Van", 10, 8, "Bangkok", "Yes", "ABC Transport", "Active"),
                ("VEH0002", "Toyota Commuter VIP", "Van", 9, 7, "Pattaya", "Yes", "ABC Transport", "Active"),
                ("VEH0003", "Toyota Fortuner", "SUV", 4, 3, "Bangkok", "Yes", "ABC Transport", "Active"),
                ("VEH0004", "Toyota Camry / Altis", "Sedan", 3, 2, "Bangkok", "Yes", "ABC Transport", "Active"),
                ("VEH0005", "Toyota Innova", "MPV", 5, 4, "Bangkok", "Yes", "ABC Transport", "Active"),
                ("VEH0006", "Higer Mini Bus", "Mini Bus", 20, 16, "Bangkok & Pattaya", "Yes", "ABC Transport", "Active"),
                ("VEH0007", "Scania Coach", "Coach", 40, 35, "Bangkok & Pattaya", "Yes", "ABC Transport", "Active"),
                ("VEH0008", "Mercedes VIP Coach", "Luxury Coach", 35, 30, "Bangkok", "Yes", "ABC Transport", "Active"),
                ("VEH0009", "Toyota Commuter", "Van", 10, 8, "Phuket", "Yes", "Andaman Transit", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO vehicle_master
                (vehicle_id, vehicle_name, vehicle_category, seating_capacity, luggage_capacity, destination, air_conditioning, supplier, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, vehs)

        # 4. Check hotels
        c.execute("SELECT COUNT(*) FROM hotel_rate_master")
        if c.fetchone()[0] == 0:
            htls = [
                ("HTL0001", "Pattaya", "XYZ Hotel", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1000, 500, 2500, "THB", "Hotel Direct", "01-01-2026", "31-12-2026", "Active"),
                ("HTL0002", "Pattaya", "Holiday Inn Pattaya", "4 Star", "Standard", "Breakfast", "2 Adults", 900, 450, 2000, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"),
                ("HTL0003", "Bangkok", "Berkeley Hotel Pratunam", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1100, 550, 2400, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"),
                ("HTL0004", "Bangkok", "Amari Watergate Bangkok", "5 Star", "Executive", "Breakfast", "2 Adults", 1500, 750, 3500, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"),
                ("HTL0005", "Phuket", "The Kee Resort Patong", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1200, 600, 2800, "THB", "Andaman Beds", "01-01-2026", "31-12-2026", "Active"),
                ("HTL0006", "Phuket", "Centara Grand Beach Resort", "5 Star", "Suite", "Breakfast", "2 Adults", 2000, 1000, 4800, "THB", "Andaman Beds", "01-01-2026", "31-12-2026", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO hotel_rate_master
                (hotel_id, destination, hotel_name, star_category, room_type, meal_plan, occupancy, extra_bed_rate, child_rate, room_rate, currency, supplier, valid_from, valid_to, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, htls)

        # 5. Check transfers
        c.execute("SELECT COUNT(*) FROM transfer_rate_master")
        if c.fetchone()[0] == 0:
            trfs = [
                ("TRF0001", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0001", "Toyota Commuter", 10, 3000, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0002", "Bangkok", "BKK Airport", "Bangkok Hotel", "Private", "VEH0001", "Toyota Commuter", 10, 1500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0003", "Bangkok", "DMK Airport", "Bangkok Hotel", "Private", "VEH0001", "Toyota Commuter", 10, 1500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0004", "Bangkok", "Bangkok Hotel", "Pattaya Hotel", "Private", "VEH0001", "Toyota Commuter", 10, 2500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0005", "Phuket", "HKT Airport", "Patong Hotel", "Private", "VEH0009", "Toyota Commuter", 10, 1200, "THB", "Andaman Transit", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0006", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0006", "Higer Mini Bus", 20, 5500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"),
                ("TRF0007", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0007", "Scania Coach", 40, 9000, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO transfer_rate_master
                (transfer_id, destination, pickup_location, drop_location, transfer_type, vehicle_id, vehicle_name, vehicle_capacity, rate_per_vehicle, currency, supplier, valid_from, valid_to, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, trfs)

        # 6. Check sightseeing
        c.execute("SELECT COUNT(*) FROM sightseeing_rate_master")
        if c.fetchone()[0] == 0:
            sgts = [
                ("SGT0001", "Pattaya", "Coral Island Speedboat Tour", "Standard", "Per Person", "", "", 800, 400, 0, 0, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Speedboat transfer, Indian Buffet Lunch", "Water Sports", "Active"),
                ("SGT0002", "Pattaya", "Coral Island Charter Speedboat", "Standard", "Per Vehicle", "VEH0001", "Toyota Commuter", 0, 0, 0, 2500, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Charter Private Speedboat", "Water Sports", "Active"),
                ("SGT0003", "Bangkok", "Safari World & Marine Park", "Standard", "Per Person", "", "", 1100, 800, 0, 0, "Safari World", "THB", "01-01-2026", "31-12-2026", "Safari Park + Marine Park + Lunch", "Transfers", "Active"),
                ("SGT0004", "Bangkok", "Safari World Private Van", "Standard", "Per Vehicle", "VEH0001", "Toyota Commuter", 0, 0, 0, 4000, "ABC Transport", "THB", "01-01-2026", "31-12-2026", "Private 10-Seater Van Roundtrip", "Park Admission", "Active"),
                ("SGT0005", "Pattaya", "Alcazar Cabaret Show", "Standard", "Per Person", "", "", 600, 350, 0, 0, "Alcazar Theatre", "THB", "01-01-2026", "31-12-2026", "Standard Theatre Seat", "Transfers", "Active"),
                ("SGT0006", "Phuket", "Phi Phi Island by Speedboat", "Standard", "Per Person", "", "", 1500, 1100, 0, 0, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Speedboat, Snorkeling, Lunch", "National Park Fee", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO sightseeing_rate_master
                (sightseeing_id, destination, attraction_name, ticket_category, rate_basis, vehicle_id, vehicle_name, adult_rate, child_rate, infant_rate, vehicle_rate, supplier, currency, valid_from, valid_to, inclusions, exclusions, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sgts)

        # 7. Check guides
        c.execute("SELECT COUNT(*) FROM guide_rate_master")
        if c.fetchone()[0] == 0:
            guds = [
                ("GUD0001", "Bangkok", "English", "Full Day", 2500, 1600, "THB", "Thai Tour Guide Association", "Active"),
                ("GUD0002", "Bangkok", "Hindi", "Full Day", 3000, 2000, "THB", "Thai Tour Guide Association", "Active"),
                ("GUD0003", "Pattaya", "English", "Full Day", 2200, 1400, "THB", "Pattaya Guide Club", "Active"),
                ("GUD0004", "Phuket", "English", "Full Day", 2800, 1800, "THB", "Andaman Guides", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO guide_rate_master
                (guide_id, destination, language, service_type, full_day_rate, half_day_rate, currency, supplier, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, guds)

        # 8. Check extra services
        c.execute("SELECT COUNT(*) FROM extra_service_master")
        if c.fetchone()[0] == 0:
            exts = [
                ("EXT0001", "Bangkok", "Suvarnabhumi VIP Fast Track Immigration", "Airport Service", "Per Person", 1200, "THB", "Siam Airport VIP", "Active"),
                ("EXT0002", "Bangkok", "Airport Porterage & Greeting Service", "Airport Service", "Per Person", 300, "THB", "ABC Transport", "Active"),
                ("EXT0003", "All Thailand", "Tourist 5G Unlimited SIM Card (8 Days)", "Telecom", "Per Unit", 299, "THB", "AIS Thailand", "Active"),
                ("EXT0004", "Pattaya", "Pattaya Indian Dinner Voucher at Local Restaurant", "Meal", "Per Person", 350, "THB", "Taste of India", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO extra_service_master
                (service_id, destination, service_name, category, rate_basis, net_rate, currency, supplier, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, exts)

        # 9. Check agents
        c.execute("SELECT COUNT(*) FROM agent_markup_master")
        if c.fetchone()[0] == 0:
            agts = [
                ("AGT0001", "Royal Holidays India", "Rajesh Khanna", "New Delhi", "India", "+91 98111 22334", "rajesh@royalholidays.in", "THB", 20.0, 0.0, 500000, "Advance", "Active"),
                ("AGT0002", "Zenith Vacations Mumbai", "Pooja Mehta", "Mumbai", "India", "+91 98222 33445", "pooja@zenithvacations.com", "INR", 18.0, 0.0, 300000, "Credit 7 Days", "Active"),
                ("AGT0003", "Bangkok Gateway Tours", "Sompong Tan", "Bangkok", "Thailand", "+66 81 555 6677", "sompong@bkgateway.co.th", "THB", 15.0, 0.0, 100000, "Advance", "Active"),
                ("AGT0004", "Southern Star Travel", "Venkatesh Iyer", "Chennai", "India", "+91 98444 55667", "venkat@southernstar.in", "THB", 22.0, 0.0, 200000, "Advance", "Active")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO agent_markup_master
                (agent_id, company_name, contact_person, city, country, phone, email, default_currency, default_markup_percent, fixed_markup, credit_limit, payment_terms, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, agts)

        # 10. Check settings
        c.execute("SELECT COUNT(*) FROM system_settings")
        if c.fetchone()[0] == 0:
            settings = [
                ("COMPANY_NAME", "TriptoAsia Co., Ltd."),
                ("COMPANY_ADDRESS", "98, Pattaya Sai Song Soi 17, Bang Lamung, Chonburi, Thailand-20150"),
                ("COMPANY_PHONE", "+66 66 113 6121"),
                ("COMPANY_EMAIL", "sales.triptoasia@gmail.com"),
                ("COMPANY_TAX_ID", "0105566012345"),
                ("DEFAULT_CURRENCY", "THB"),
                ("DEFAULT_MARKUP", "20.0"),
                ("DEFAULT_ISSUING_OFFICE", "Thailand Office (Pattaya)"),
                ("BANK_NAME", ""),
                ("ACCOUNT_NAME", ""),
                ("ACCOUNT_NO_THB", ""),
                ("SWIFT_CODE", "")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO system_settings
                (setting_key, setting_val)
                VALUES (?, ?)
            """, settings)

        # 11. Check office_profiles
        c.execute("SELECT COUNT(*) FROM office_profiles")
        if c.fetchone()[0] == 0:
            offices = [
                (
                    "OFF_IND_01", "India", "TriptoAsia – India Office", "TriptoAsia Holidays Private Limited", "TriptoAsia India",
                    "626, RK Empire", "Near Mavdi Circle, 150 Feet Ring Road", "Rajkot", "Gujarat", "360004", "India",
                    "626, RK Empire, Near Mavdi Circle, 150 Feet Ring Road, Rajkot, Gujarat 360004, India",
                    "626, RK Empire, Near Mavdi Circle, 150 Feet Ring Road, Rajkot, Gujarat 360004, India",
                    "Ahmedabad Branch: 304, Silicon Valley, Shivranjani Cross Roads, Ahmedabad, Gujarat 380015",
                    "+91 8090004676", "", "+91 8090004676",
                    "sales.triptoasia@gmail.com", "sales.triptoasia@gmail.com", "sales.triptoasia@gmail.com",
                    "https://www.triptoasiadmc.com", "Alvira", "sales.triptoasia@gmail.com", "Director - India Operations", "Active"
                ),
                (
                    "OFF_THA_01", "Thailand", "TriptoAsia Co., Ltd. (Pattaya)", "TriptoAsia Co., Ltd.", "TriptoAsia Thailand",
                    "98, Pattaya Sai Song Soi 17", "Bang Lamung", "Pattaya", "Chonburi", "20150", "Thailand",
                    "98, Pattaya Sai Song Soi 17, Bang Lamung, Chonburi, Thailand-20150",
                    "98, Pattaya Sai Song Soi 17, Bang Lamung, Chonburi, Thailand-20150",
                    "98, Pattaya Sai Song Soi 17, Bang Lamung, Chonburi, Thailand-20150",
                    "+66 66 113 6121", "+66 66 113 6121", "+66 66 113 6121",
                    "sales.triptoasia@gmail.com", "sales.triptoasia@gmail.com", "sales.triptoasia@gmail.com",
                    "https://www.triptoasiadmc.com", "Managing Director", "sales.triptoasia@gmail.com", "Managing Director", "Active"
                )
            ]
            c.executemany("""
                INSERT OR IGNORE INTO office_profiles
                (office_id, country, office_name, legal_entity_name, trade_name, address_line1, address_line2, city, state, pincode, country_name, registered_address, operating_address, branch_address, phone1, phone2, whatsapp, email, reservations_email, accounts_email, website, office_manager_name, office_manager_email, director_name, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, offices)

        # 12. Check bank_accounts (Blank by default - user adds later)
        # 13. Check statutory_registrations
        c.execute("SELECT COUNT(*) FROM statutory_registrations")
        if c.fetchone()[0] == 0:
            regs = [
                ("REG_IND_01", "India", "PAN", "AAACT1234P", "TriptoAsia Holidays Private Limited", "Gujarat", "15-05-2018", "", "Active", "Permanent Account Number"),
                ("REG_IND_02", "India", "GSTIN", "24AAACT1234P1Z5", "TriptoAsia Holidays Private Limited", "Gujarat", "01-07-2017", "", "Active", "Principal Place: Rajkot, Gujarat"),
                ("REG_IND_03", "India", "CIN", "U63040GJ2018PTC102345", "TriptoAsia Holidays Private Limited", "Gujarat", "15-05-2018", "", "Active", "ROC Ahmedabad, Ministry of Corporate Affairs"),
                ("REG_IND_04", "India", "Udyam", "UDYAM-GJ-20-0012345", "TriptoAsia Holidays Private Limited", "Gujarat", "10-08-2020", "", "Active", "MSME Travel Services Registration"),
                ("REG_THA_01", "Thailand", "DBD Registration", "0105566012345", "TriptoAsia Co., Ltd.", "Chonburi", "12-01-2019", "", "Active", "Department of Business Development, Ministry of Commerce"),
                ("REG_THA_02", "Thailand", "Tax Identification Number", "0105566012345", "TriptoAsia Co., Ltd.", "Chonburi", "12-01-2019", "", "Active", "Revenue Department Tax ID"),
                ("REG_THA_03", "Thailand", "TAT Tourism Licence", "11/12345", "TriptoAsia Co., Ltd.", "Chonburi", "01-03-2019", "28-02-2027", "Active", "Tourism Authority of Thailand Inbound Travel Licence"),
                ("REG_THA_04", "Thailand", "VAT Registration", "0105566012345", "TriptoAsia Co., Ltd.", "Chonburi", "01-02-2019", "", "Active", "Por.Por. 20 Value Added Tax Certificate")
            ]
            c.executemany("""
                INSERT OR IGNORE INTO statutory_registrations
                (reg_id, country, reg_type, reg_number, trade_name, state, reg_date, expiry_date, status, remarks)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, regs)

        # Ensure operational reminder defaults exist even on existing databases
        reminder_defaults = [
            ("REMINDER_DAYS_BEFORE", "5"),
            ("REMINDER_SECOND_DAYS_BEFORE", "4"),
            ("REMINDER_RUN_TIME", "09:00"),
            ("REMINDER_EMAIL_ENABLED", "false"),
            ("SMTP_HOST", ""),
            ("SMTP_PORT", "587"),
            ("SMTP_USER", ""),
            ("SMTP_PASSWORD", ""),
            ("SMTP_FROM_EMAIL", ""),
            ("REMINDER_NOTIFY_EMAIL", ""),
            ("WHATSAPP_API_ENABLED", "false"),
            ("WHATSAPP_API_URL", ""),
            ("WHATSAPP_API_TOKEN", ""),
            ("WHATSAPP_PHONE_NUMBER_ID", ""),
            ("WHATSAPP_NOTIFY_PHONE", "")
        ]
        c.executemany("""
            INSERT OR IGNORE INTO system_settings (setting_key, setting_val)
            VALUES (?, ?)
        """, reminder_defaults)

        # 14. Check lead_passenger_master (Blank by default - user creates via Quotation Builder or Master Sheet)
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error seeding initial data: {str(e)}")
        raise e

def hash_password(password, salt=None):
    """Secure SHA-256 salted password hashing."""
    if not salt:
        salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return hashed, salt

def verify_password(password, salt, hashed):
    """Verify password against salt and hash."""
    check = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return check == hashed

def seed_initial_users(conn):
    """Seed initial default users if table is empty."""
    try:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM users")
        if c.fetchone()[0] == 0:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            initial_users = [
                ("USR0001", "Director / Administrator", "admin", "Admin@2026!", "Super Admin"),
                ("USR0002", "Rajesh Sharma", "sales", "Sales@2026!", "Sales Executive"),
                ("USR0003", "Pooja Patel", "accounts", "Accounts@2026!", "Accounts"),
                ("USR0004", "Operations Desk", "reservation", "Reserv@2026!", "Reservation Staff"),
            ]
            for uid, name, uname, pwd, role in initial_users:
                h, s = hash_password(pwd)
                c.execute("""
                    INSERT OR IGNORE INTO users
                    (user_id, employee_name, username, password_hash, salt, role, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'Active', ?)
                """, (uid, name, uname, h, s, role, now_str))
            conn.commit()
    except Exception as e:
        print(f"Error seeding initial users: {e}")

def authenticate_user(username, password):
    """Authenticates a user. Returns user dictionary if valid and active, else None."""
    try:
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ? AND status = 'Active'", (username.strip(),))
        row = c.fetchone()
        if not row:
            # If user not found, check if users table is empty and seed if needed
            c.execute("SELECT COUNT(*) FROM users")
            if c.fetchone()[0] == 0:
                seed_initial_users(conn)
                c.execute("SELECT * FROM users WHERE username = ? AND status = 'Active'", (username.strip(),))
                row = c.fetchone()
                
        if not row:
            conn.close()
            return None
            
        user_dict = dict(row)
        if verify_password(password, user_dict["salt"], user_dict["password_hash"]):
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("UPDATE users SET last_login = ? WHERE user_id = ?", (now_str, user_dict["user_id"]))
            conn.commit()
            conn.close()
            user_dict.pop("password_hash", None)
            user_dict.pop("salt", None)
            user_dict["last_login"] = now_str
            return user_dict
        conn.close()
        return None
    except sqlite3.OperationalError as oe:
        # If table doesn't exist, re-init and retry
        print(f"[database.py] authenticate_user operational error: {oe}. Re-initializing database.")
        init_db()
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ? AND status = 'Active'", (username.strip(),))
        row = c.fetchone()
        if row:
            user_dict = dict(row)
            if verify_password(password, user_dict["salt"], user_dict["password_hash"]):
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                c.execute("UPDATE users SET last_login = ? WHERE user_id = ?", (now_str, user_dict["user_id"]))
                conn.commit()
                conn.close()
                user_dict.pop("password_hash", None)
                user_dict.pop("salt", None)
                user_dict["last_login"] = now_str
                return user_dict
        conn.close()
        return None

def get_users():
    """Retrieve all users without password hashes."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT user_id, employee_name, username, role, status, created_at, last_login FROM users ORDER BY role ASC, employee_name ASC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_user_by_id(user_id):
    """Retrieve single user details."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT user_id, employee_name, username, role, status, created_at, last_login FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def create_user(employee_name, username, password, role="Sales Executive", status="Active"):
    """Create a new user account."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users WHERE username = ?", (username.strip(),))
    if c.fetchone()[0] > 0:
        conn.close()
        return False, "Username already exists."
    
    c.execute("SELECT MAX(CAST(SUBSTR(user_id, 4) AS INTEGER)) FROM users")
    max_id = c.fetchone()[0] or 0
    new_uid = f"USR{max_id + 1:04d}"
    h, s = hash_password(password)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        INSERT INTO users (user_id, employee_name, username, password_hash, salt, role, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (new_uid, employee_name.strip(), username.strip(), h, s, role, status, now_str))
    conn.commit()
    conn.close()
    return True, new_uid

def update_user(user_id, employee_name=None, role=None, status=None, new_password=None):
    """Update user details and optionally reset password."""
    conn = get_connection()
    c = conn.cursor()
    updates = []
    params = []
    if employee_name is not None:
        updates.append("employee_name = ?")
        params.append(employee_name.strip())
    if role is not None:
        updates.append("role = ?")
        params.append(role)
    if status is not None:
        updates.append("status = ?")
        params.append(status)
    if new_password:
        h, s = hash_password(new_password)
        updates.append("password_hash = ?")
        params.append(h)
        updates.append("salt = ?")
        params.append(s)
    if not updates:
        conn.close()
        return True
    params.append(user_id)
    sql = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
    c.execute(sql, params)
    conn.commit()
    conn.close()
    return True

def delete_user(user_id):
    """Delete a user account (cannot delete the last Super Admin)."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT role FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row and row["role"] == "Super Admin":
        c.execute("SELECT COUNT(*) FROM users WHERE role = 'Super Admin' AND status = 'Active'")
        if c.fetchone()[0] <= 1:
            conn.close()
            return False, "Cannot delete the sole active Super Admin."
    c.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    return True, "User deleted successfully."

# --- QUOTATION DATA METHODS ---

def generate_quotation_id(conn):
    year = datetime.now().strftime("%Y")
    c = conn.cursor()
    c.execute("SELECT quotation_id FROM quotations WHERE quotation_id LIKE ? ORDER BY quotation_id DESC LIMIT 1", (f"QTN-{year}-%",))
    row = c.fetchone()
    if row and row[0]:
        try:
            # Format: QTN-YYYY-XXXXX-R0
            parts = row[0].split("-")
            last_num = int(parts[2])
            next_num = last_num + 1
        except Exception:
            next_num = 1
    else:
        next_num = 1
    
    base_id = f"QTN-{year}-{next_num:05d}"
    full_id = f"{base_id}-R0"
    return full_id, base_id

def save_quotation(quote_payload, calc_result, status="Draft", custom_quote_id=None, base_id=None, revision=0, parent_quote_id=None, created_by="User"):
    conn = get_connection()
    c = conn.cursor()
    
    if custom_quote_id and base_id:
        new_quote_id = custom_quote_id
        final_base_id = base_id
        rev_num = revision
    else:
        new_quote_id, final_base_id = generate_quotation_id(conn)
        rev_num = 0
    
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    c.execute('''
    INSERT OR REPLACE INTO quotations (
        quotation_id, base_id, revision, date, client_name, agent_id, agent_name,
        destination, travel_start_date, return_date, total_days, total_nights,
        adults, children, infants, currency, total_net_cost, markup_type,
        markup_value, markup_amount, final_selling_price, cost_per_pax,
        selling_per_pax, status, payload_json, created_at, is_deleted,
        parent_quote_id, modified_at, modified_by
    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        new_quote_id,
        final_base_id,
        rev_num,
        today_str,
        quote_payload.get("client_name", "Valued Guest"),
        quote_payload.get("agent_id", ""),
        quote_payload.get("agent_name", "Direct Partner"),
        quote_payload.get("destination", "Bangkok & Pattaya"),
        quote_payload.get("travel_start_date", ""),
        quote_payload.get("return_date", ""),
        calc_result.get("total_days", 1),
        calc_result.get("total_nights", 0),
        quote_payload.get("adults", 2),
        quote_payload.get("children", 0),
        quote_payload.get("infants", 0),
        calc_result.get("base_currency", "THB"),
        calc_result.get("total_net_cost", 0.0),
        calc_result.get("markup_type", "PERCENTAGE"),
        calc_result.get("markup_value", 20.0),
        calc_result.get("markup_amount", 0.0),
        calc_result.get("final_selling_price", 0.0),
        calc_result.get("cost_per_pax", 0.0),
        calc_result.get("selling_per_pax", 0.0),
        status,
        json.dumps({ "payload": quote_payload, "totals": calc_result }, default=json_serial),
        now_str,
        0,
        parent_quote_id,
        None,
        None
    ))
    
    conn.commit()
    try:
        sync_quotation_normalized_rows(new_quote_id, quote_payload, calc_result, conn=conn)
    except Exception as se:
        print(f"[database.py] sync_quotation_normalized_rows notice: {se}")
    conn.close()
    return new_quote_id

def update_existing_quotation(quote_id, quote_payload, calc_result, status=None, modified_by="User"):
    """
    Updates an existing quotation in place, retaining its original Quote ID and revision,
    while recording the modified date, modifier, and recalculating all fields.
    """
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    query = '''
    UPDATE quotations SET
        client_name = ?,
        agent_id = ?,
        agent_name = ?,
        destination = ?,
        travel_start_date = ?,
        return_date = ?,
        total_days = ?,
        total_nights = ?,
        adults = ?,
        children = ?,
        infants = ?,
        currency = ?,
        total_net_cost = ?,
        markup_type = ?,
        markup_value = ?,
        markup_amount = ?,
        final_selling_price = ?,
        cost_per_pax = ?,
        selling_per_pax = ?,
        payload_json = ?,
        modified_at = ?,
        modified_by = ?
    '''
    params = [
        quote_payload.get("client_name", "Valued Guest"),
        quote_payload.get("agent_id", ""),
        quote_payload.get("agent_name", "Direct Partner"),
        quote_payload.get("destination", "Bangkok & Pattaya"),
        quote_payload.get("travel_start_date", ""),
        quote_payload.get("return_date", ""),
        calc_result.get("total_days", 1),
        calc_result.get("total_nights", 0),
        quote_payload.get("adults", 2),
        quote_payload.get("children", 0),
        quote_payload.get("infants", 0),
        calc_result.get("base_currency", "THB"),
        calc_result.get("total_net_cost", 0.0),
        calc_result.get("markup_type", "PERCENTAGE"),
        calc_result.get("markup_value", 20.0),
        calc_result.get("markup_amount", 0.0),
        calc_result.get("final_selling_price", 0.0),
        calc_result.get("cost_per_pax", 0.0),
        calc_result.get("selling_per_pax", 0.0),
        json.dumps({ "payload": quote_payload, "totals": calc_result }, default=json_serial),
        now_str,
        modified_by
    ]
    
    if status:
        query += ", status = ?"
        params.append(status)
        
    query += " WHERE quotation_id = ?"
    params.append(quote_id)
    
    c.execute(query, params)
    conn.commit()
    try:
        sync_quotation_normalized_rows(quote_id, quote_payload, calc_result, conn=conn)
    except Exception as se:
        print(f"[database.py] sync_quotation_normalized_rows notice: {se}")
    conn.close()
    return quote_id

def create_new_quotation_version(source_quote_id, quote_payload=None, calc_result=None, created_by="User"):
    """
    Creates a new revision (e.g. QTN-2026-00003-R0 -> QTN-2026-00003-R1),
    links it through base_id, sets the parent as Superseded, and preserves the original.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM quotations WHERE quotation_id = ?", (source_quote_id,))
    source_row = c.fetchone()
    if not source_row:
        conn.close()
        return None
        
    src_dict = dict(source_row)
    base_id = src_dict.get("base_id") or source_quote_id.split("-R")[0]
    
    # Get highest revision for this family
    c.execute("SELECT MAX(revision) FROM quotations WHERE base_id = ?", (base_id,))
    max_rev = c.fetchone()[0]
    next_rev = (max_rev if max_rev is not None else 0) + 1
    new_quote_id = f"{base_id}-R{next_rev}"
    
    # Mark the source quote and previous family quotes as Superseded if active
    c.execute("UPDATE quotations SET status = 'Superseded' WHERE base_id = ? AND status IN ('Draft', 'Sent', 'Current')", (base_id,))
    conn.commit()
    conn.close()
    
    # If new payload and totals passed, use them; otherwise copy from source
    if not quote_payload:
        details = json.loads(src_dict.get("payload_json", "{}"))
        quote_payload = details.get("payload", {})
        calc_result = details.get("totals", {})
        
    # Set current quote id into payload
    quote_payload["quotation_id"] = new_quote_id
    quote_payload["base_id"] = base_id
    quote_payload["revision"] = next_rev
    
    saved_id = save_quotation(
        quote_payload=quote_payload,
        calc_result=calc_result,
        status="Draft",
        custom_quote_id=new_quote_id,
        base_id=base_id,
        revision=next_rev,
        parent_quote_id=source_quote_id,
        created_by=created_by
    )
    return saved_id

def soft_delete_quotation(quote_id, deleted_by="User"):
    """Performs soft deletion of a quotation."""
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("UPDATE quotations SET is_deleted = 1, deleted_at = ?, deleted_by = ? WHERE quotation_id = ?", (now_str, deleted_by, quote_id))
    conn.commit()
    conn.close()
    return True

def restore_quotation(quote_id):
    """Restores a soft-deleted quotation."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE quotations SET is_deleted = 0, deleted_at = NULL, deleted_by = NULL WHERE quotation_id = ?", (quote_id,))
    conn.commit()
    conn.close()
    return True

def get_quotations(limit=200, search_term=None, status_filter=None, show_deleted=False):
    conn = get_connection()
    c = conn.cursor()
    query = "SELECT * FROM quotations WHERE is_deleted = ?"
    params = [1 if show_deleted else 0]
    
    if search_term:
        query += " AND (quotation_id LIKE ? OR client_name LIKE ? OR agent_name LIKE ? OR destination LIKE ?)"
        wild = f"%{search_term}%"
        params.extend([wild, wild, wild, wild])
    
    if status_filter and status_filter != "All":
        query += " AND status = ?"
        params.append(status_filter)
        
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    
    c.execute(query, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_quotation_versions(base_id):
    """Retrieves all versions belonging to a quotation family."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM quotations WHERE base_id = ? AND is_deleted = 0 ORDER BY revision ASC", (base_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    for r in rows:
        if r.get("payload_json"):
            try:
                r["details"] = json.loads(r["payload_json"])
            except Exception:
                r["details"] = {}
    return rows

def get_quotation_by_id(quote_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM quotations WHERE quotation_id = ?", (quote_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    res = dict(row)
    if res.get("payload_json"):
        res["details"] = json.loads(res["payload_json"])
    return res

def update_quotation_status(quote_id, new_status):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE quotations SET status = ? WHERE quotation_id = ?", (new_status, quote_id))
    conn.commit()
    conn.close()
    return True

# --- MASTER CATALOG METHODS ---

def get_master_data(table_name):
    conn = get_connection()
    c = conn.cursor()
    c.execute(f"SELECT * FROM {table_name}")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def insert_master_record(table_name, record_dict):
    conn = get_connection()
    c = conn.cursor()
    cols = list(record_dict.keys())
    placeholders = ["?"] * len(cols)
    sql = f"INSERT OR REPLACE INTO {table_name} ({', '.join(cols)}) VALUES ({', '.join(placeholders)})"
    c.execute(sql, list(record_dict.values()))
    conn.commit()
    conn.close()
    return True

def update_master_record(table_name, pk_col, pk_val, record_dict):
    conn = get_connection()
    c = conn.cursor()
    cols_to_update = [k for k in record_dict.keys() if k != pk_col]
    set_clauses = [f"{col} = ?" for col in cols_to_update]
    vals = [record_dict[col] for col in cols_to_update]
    vals.append(pk_val)
    sql = f"UPDATE {table_name} SET {', '.join(set_clauses)} WHERE {pk_col} = ?"
    c.execute(sql, vals)
    conn.commit()
    conn.close()
    return True

def delete_master_record(table_name, pk_col, pk_val):
    conn = get_connection()
    c = conn.cursor()
    c.execute(f"DELETE FROM {table_name} WHERE {pk_col} = ?", (pk_val,))
    conn.commit()
    conn.close()
    return True

def get_settings():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT setting_key, setting_val FROM system_settings")
    res = {r["setting_key"]: r["setting_val"] for r in c.fetchall()}
    conn.close()
    return res

def update_setting(key, val):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO system_settings (setting_key, setting_val) VALUES (?,?)", (key, str(val)))
    conn.commit()
    conn.close()

# --- DUAL-OFFICE, BANKING & STATUTORY METHODS ---

def get_office_profile(country):
    """Retrieve office profile by country ('India' or 'Thailand')."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM office_profiles WHERE country = ?", (country,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else {}

def save_office_profile(country, profile_data):
    """Save or update an office profile."""
    conn = get_connection()
    c = conn.cursor()
    # Check if exists
    c.execute("SELECT office_id FROM office_profiles WHERE country = ?", (country,))
    existing = c.fetchone()
    if existing:
        off_id = existing["office_id"]
        profile_data["country"] = country
        cols = [k for k in profile_data.keys() if k != "office_id"]
        set_str = ", ".join([f"{col} = ?" for col in cols])
        vals = [profile_data[col] for col in cols]
        vals.append(off_id)
        c.execute(f"UPDATE office_profiles SET {set_str} WHERE office_id = ?", vals)
    else:
        off_id = f"OFF_{country[:3].upper()}_{int(time.time())}"
        profile_data["office_id"] = off_id
        profile_data["country"] = country
        cols = list(profile_data.keys())
        placeholders = ["?"] * len(cols)
        c.execute(f"INSERT INTO office_profiles ({', '.join(cols)}) VALUES ({', '.join(placeholders)})", list(profile_data.values()))
    conn.commit()
    conn.close()
    return True

def get_bank_accounts(country=None):
    """Retrieve list of bank accounts, optionally filtered by country."""
    conn = get_connection()
    c = conn.cursor()
    if country:
        c.execute("SELECT * FROM bank_accounts WHERE country = ? ORDER BY is_default DESC, bank_name ASC", (country,))
    else:
        c.execute("SELECT * FROM bank_accounts ORDER BY country ASC, is_default DESC, bank_name ASC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def save_bank_account(account_dict):
    """Insert or update a bank account record."""
    conn = get_connection()
    c = conn.cursor()
    if not account_dict.get("bank_id"):
        cntry_code = account_dict.get("country", "IND")[:3].upper()
        account_dict["bank_id"] = f"BNK_{cntry_code}_{int(time.time())}"
    
    # If set as default, remove default from other accounts of the same country and currency
    if account_dict.get("is_default"):
        cur = account_dict.get("currency")
        if cur:
            c.execute("UPDATE bank_accounts SET is_default = 0 WHERE country = ? AND currency = ?", (account_dict.get("country"), cur))
        else:
            c.execute("UPDATE bank_accounts SET is_default = 0 WHERE country = ?", (account_dict.get("country"),))
        
    cols = list(account_dict.keys())
    placeholders = ["?"] * len(cols)
    sql = f"INSERT OR REPLACE INTO bank_accounts ({', '.join(cols)}) VALUES ({', '.join(placeholders)})"
    c.execute(sql, list(account_dict.values()))
    conn.commit()
    conn.close()
    return account_dict["bank_id"]

def set_default_bank_account(bank_id, country, currency=None):
    """Sets a bank account as default for its country and currency."""
    conn = get_connection()
    c = conn.cursor()
    if not currency:
        c.execute("SELECT currency FROM bank_accounts WHERE bank_id = ?", (bank_id,))
        row = c.fetchone()
        currency = row[0] if row else None
        
    if currency:
        c.execute("UPDATE bank_accounts SET is_default = 0 WHERE country = ? AND currency = ?", (country, currency))
    else:
        c.execute("UPDATE bank_accounts SET is_default = 0 WHERE country = ?", (country,))
    c.execute("UPDATE bank_accounts SET is_default = 1 WHERE bank_id = ?", (bank_id,))
    conn.commit()
    conn.close()
    return True

def delete_bank_account(bank_id):
    """Deletes a bank account record."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM bank_accounts WHERE bank_id = ?", (bank_id,))
    conn.commit()
    conn.close()
    return True

def get_statutory_registrations(country=None):
    """Retrieve list of statutory registrations."""
    conn = get_connection()
    c = conn.cursor()
    if country:
        c.execute("SELECT * FROM statutory_registrations WHERE country = ? ORDER BY reg_type ASC", (country,))
    else:
        c.execute("SELECT * FROM statutory_registrations ORDER BY country ASC, reg_type ASC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def save_statutory_registration(reg_dict):
    """Insert or update a statutory registration record."""
    conn = get_connection()
    c = conn.cursor()
    if not reg_dict.get("reg_id"):
        cntry_code = reg_dict.get("country", "IND")[:3].upper()
        reg_dict["reg_id"] = f"REG_{cntry_code}_{int(time.time())}"
    cols = list(reg_dict.keys())
    placeholders = ["?"] * len(cols)
    sql = f"INSERT OR REPLACE INTO statutory_registrations ({', '.join(cols)}) VALUES ({', '.join(placeholders)})"
    c.execute(sql, list(reg_dict.values()))
    conn.commit()
    conn.close()
    return reg_dict["reg_id"]

def delete_statutory_registration(reg_id):
    """Deletes a statutory registration record."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM statutory_registrations WHERE reg_id = ?", (reg_id,))
    conn.commit()
    conn.close()
    return True

def get_document_company_snapshot(issuing_office="Thailand Office"):
    """
    Generates a full snapshot of the company profile, primary bank account,
    and applicable statutory registrations for embedding into quotations/invoices.
    Ensures historical document preservation.
    """
    country = "India" if "India" in str(issuing_office) else "Thailand"
    profile = get_office_profile(country)
    banks = get_bank_accounts(country)
    default_bank = next((b for b in banks if b.get("is_default") == 1), banks[0] if banks else {})
    stats = get_statutory_registrations(country)
    
    return {
        "issuing_office": issuing_office,
        "country": country,
        "office_name": profile.get("office_name", "TriptoAsia DMC"),
        "legal_name": profile.get("legal_entity_name", profile.get("office_name")),
        "trade_name": profile.get("trade_name", "TriptoAsia"),
        "address": profile.get("registered_address") or profile.get("operating_address") or profile.get("address_line1", ""),
        "operating_address": profile.get("operating_address", ""),
        "branch_address": profile.get("branch_address", ""),
        "city": profile.get("city", ""),
        "state": profile.get("state", ""),
        "pincode": profile.get("pincode", ""),
        "country_name": profile.get("country_name", country),
        "phone": profile.get("phone1", ""),
        "phone2": profile.get("phone2", ""),
        "whatsapp": profile.get("whatsapp", ""),
        "email": profile.get("email", ""),
        "website": profile.get("website", "https://www.triptoasia.com"),
        "manager_name": profile.get("office_manager_name", profile.get("director_name", "")),
        "bank": default_bank,
        "all_banks": banks,
        "statutory": {s.get("reg_type"): s.get("reg_number") for s in stats},
        "statutory_list": stats
    }

# --- GITHUB SYNC HISTORY METHODS (Module 5) ---

def save_sync_history(sync_data):
    """Saves a GitHub synchronization record without storing tokens."""
    conn = get_connection()
    c = conn.cursor()
    sync_id = sync_data.get("sync_id") or f"SYNC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    sql = """
    INSERT INTO github_sync_history (
        sync_id, sync_date, commit_id, commit_message,
        files_uploaded, files_modified, sync_status, user,
        commit_url, details_json, error_message
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    c.execute(sql, (
        sync_id,
        sync_data.get("sync_date", datetime.now().strftime("%d-%m-%Y %H:%M:%S")),
        sync_data.get("commit_id", ""),
        sync_data.get("commit_message", ""),
        int(sync_data.get("files_uploaded", 0)),
        int(sync_data.get("files_modified", 0)),
        sync_data.get("sync_status", "Success"),
        sync_data.get("user", "Super Admin"),
        sync_data.get("commit_url", ""),
        json.dumps(sync_data.get("details", {}), default=json_serial),
        sync_data.get("error_message", "")
    ))
    conn.commit()
    conn.close()
    return sync_id

def get_sync_history(limit=50):
    """Retrieves list of past GitHub sync operations."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM github_sync_history ORDER BY rowid DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# =========================================================================
# MASTER DATA SAVE, DUPLICATE PREVENTION & DESTINATION FILTERING (Modules 2 & 5)
# =========================================================================

MASTER_SAVE_CONFIG = {
    "destination": {
        "table": "destination_master",
        "pk_col": "destination_id",
        "prefix": "DST",
        "required": ["destination_name"],
        "dup_keys": ["destination_name"]
    },
    "hotel": {
        "table": "hotel_rate_master",
        "pk_col": "hotel_id",
        "prefix": "HTL",
        "required": ["hotel_name", "destination", "room_type"],
        "dup_keys": ["hotel_name", "destination", "room_type"]
    },
    "transfer": {
        "table": "transfer_rate_master",
        "pk_col": "transfer_id",
        "prefix": "TRF",
        "required": ["destination", "pickup_location", "drop_location"],
        "dup_keys": ["pickup_location", "drop_location", "vehicle_name", "transfer_type"]
    },
    "sightseeing": {
        "table": "sightseeing_rate_master",
        "pk_col": "sightseeing_id",
        "prefix": "SGT",
        "required": ["attraction_name", "destination"],
        "dup_keys": ["attraction_name", "destination", "rate_basis"]
    },
    "vehicle": {
        "table": "vehicle_master",
        "pk_col": "vehicle_id",
        "prefix": "VEH",
        "required": ["vehicle_name", "vehicle_category", "seating_capacity"],
        "dup_keys": ["vehicle_name", "vehicle_category", "destination"]
    },
    "supplier": {
        "table": "supplier_master",
        "pk_col": "supplier_id",
        "prefix": "SUP",
        "required": ["supplier_name", "service_type"],
        "dup_keys": ["supplier_name", "destination"]
    },
    "guide": {
        "table": "guide_rate_master",
        "pk_col": "guide_id",
        "prefix": "GUD",
        "required": ["destination", "language", "service_type"],
        "dup_keys": ["destination", "language", "service_type"]
    },
    "extra_service": {
        "table": "extra_service_master",
        "pk_col": "service_id",
        "prefix": "EXT",
        "required": ["destination", "service_name", "category"],
        "dup_keys": ["destination", "service_name"]
    }
}


def get_next_master_id(table_name, pk_col, prefix, conn=None):
    """Generates next unique sequential Master ID (e.g. HTL0007, SGT0007)."""
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    c = conn.cursor()
    c.execute(f"SELECT {pk_col} FROM {table_name}")
    max_num = 0
    for r in c.fetchall():
        val = str(r[0] or "")
        m = re.search(r"(\d+)$", val)
        if m:
            n = int(m.group(1))
            if n > max_num:
                max_num = n
    if own_conn:
        conn.close()
    return f"{prefix}{max_num + 1:04d}"


def save_item_to_master(master_type, data, created_by="User"):
    """
    Validates mandatory fields, prevents duplicate records, generates a unique master ID,
    records created_by & created_at, and saves immediately into the appropriate master table.
    Returns dict: {"ok": bool, "id": str|None, "duplicate": bool, "message": str}
    """
    mtype = str(master_type or "").strip().lower()
    cfg = MASTER_SAVE_CONFIG.get(mtype)
    if not cfg:
        return {"ok": False, "id": None, "duplicate": False, "message": f"Unsupported master type: {master_type}"}

    table = cfg["table"]
    pk_col = cfg["pk_col"]
    prefix = cfg["prefix"]

    # Validate mandatory fields
    missing = []
    for req_field in cfg["required"]:
        v = data.get(req_field)
        if v is None or (isinstance(v, str) and not v.strip()):
            missing.append(req_field.replace("_", " ").title())
    if missing:
        return {
            "ok": False,
            "id": None,
            "duplicate": False,
            "message": f"Missing mandatory field(s): {', '.join(missing)}"
        }

    conn = get_connection()
    c = conn.cursor()

    # Fetch table columns so we only write valid columns
    table_cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()]

    # Check for duplicates (case-insensitive trimmed comparison across dup_keys)
    existing_rows = [dict(r) for r in c.execute(f"SELECT * FROM {table}").fetchall()]
    dup_keys = [k for k in cfg["dup_keys"] if k in table_cols]
    for ex in existing_rows:
        matched = True
        for dk in dup_keys:
            v_new = str(data.get(dk, "") or "").strip().lower()
            v_ex = str(ex.get(dk, "") or "").strip().lower()
            if v_new != v_ex:
                matched = False
                break
        if matched and dup_keys:
            conn.close()
            return {
                "ok": False,
                "id": ex.get(pk_col),
                "duplicate": True,
                "message": f"Record already exists in {table} (ID: {ex.get(pk_col)})."
            }

    # Build sanitized record
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_id = data.get(pk_col) or get_next_master_id(table, pk_col, prefix, conn=conn)
    rec = dict(data)
    rec[pk_col] = new_id
    if "status" in table_cols and not rec.get("status"):
        rec["status"] = "Active"
    if "created_by" in table_cols:
        rec["created_by"] = created_by or "User"
    if "created_at" in table_cols:
        rec["created_at"] = now_str

    # Table-specific sane defaults so NOT NULL constraints are satisfied
    if mtype == "destination":
        rec.setdefault("country", "Thailand")
    elif mtype == "hotel":
        rec.setdefault("meal_plan", "Breakfast")
        rec.setdefault("room_rate", float(rec.get("room_rate") or 0.0))
        rec.setdefault("currency", "THB")
        rec.setdefault("occupancy", "2 Adults")
        rec.setdefault("valid_from", "01-01-2026")
        rec.setdefault("valid_to", "31-12-2026")
    elif mtype == "transfer":
        rec.setdefault("transfer_type", "Private")
        rec.setdefault("rate_per_vehicle", float(rec.get("rate_per_vehicle") or 0.0))
        rec.setdefault("vehicle_capacity", int(rec.get("vehicle_capacity") or 10))
        rec.setdefault("currency", "THB")
        rec.setdefault("valid_from", "01-01-2026")
        rec.setdefault("valid_to", "31-12-2026")
    elif mtype == "sightseeing":
        rec.setdefault("ticket_category", "Standard")
        rec.setdefault("rate_basis", rec.get("pricing_mode") or "Per Person – SIC")
        rec.setdefault("pricing_mode", rec.get("rate_basis") or "Per Person – SIC")
        rec.setdefault("adult_rate", float(rec.get("adult_rate") or 0.0))
        rec.setdefault("child_rate", float(rec.get("child_rate") or 0.0))
        rec.setdefault("infant_rate", float(rec.get("infant_rate") or 0.0))
        rec.setdefault("vehicle_rate", float(rec.get("vehicle_rate") or 0.0))
        rec.setdefault("currency", "THB")
        rec.setdefault("valid_from", "01-01-2026")
        rec.setdefault("valid_to", "31-12-2026")
    elif mtype == "vehicle":
        cap = int(rec.get("seating_capacity") or 4)
        rec["seating_capacity"] = cap
        rec.setdefault("max_passenger_capacity", cap)
        rec.setdefault("recommended_passenger_capacity", max(1, cap - 1) if cap >= 5 else cap)
        rec.setdefault("luggage_capacity", max(1, cap - 2) if cap >= 4 else 2)
        rec.setdefault("country", "Thailand")
        rec.setdefault("air_conditioning", "Yes")
    elif mtype == "guide":
        rec.setdefault("full_day_rate", float(rec.get("full_day_rate") or 2500.0))
        rec.setdefault("half_day_rate", float(rec.get("half_day_rate") or 1500.0))
        rec.setdefault("currency", "THB")
    elif mtype == "extra_service":
        rec.setdefault("rate_basis", "Per Person")
        rec.setdefault("net_rate", float(rec.get("net_rate") or 0.0))
        rec.setdefault("currency", "THB")

    # Keep only valid columns for INSERT
    filtered = {k: v for k, v in rec.items() if k in table_cols}
    cols = list(filtered.keys())
    placeholders = ["?"] * len(cols)
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(placeholders)})"
    try:
        c.execute(sql, list(filtered.values()))
        conn.commit()
        conn.close()
        return {"ok": True, "id": new_id, "duplicate": False, "message": f"Saved to Master Data (ID: {new_id})."}
    except Exception as e:
        conn.rollback()
        conn.close()
        return {"ok": False, "id": None, "duplicate": False, "message": f"Database error: {str(e)}"}


def filter_master_by_destination(records, selected_destinations, include_global=True, is_transfer=False):
    """
    Filters master records by one or more selected destinations.
    - Supports single city string, combined string ('Pattaya & Bangkok'), or list of cities.
    - Preserves global services (is_global=1 or destination containing 'All'/'Global').
    - For transfers (is_transfer=True), also includes inter-city routes whose pickup OR drop mentions a selected city.
    """
    if not records:
        return []
    if not selected_destinations:
        return list(records)

    cities = []
    if isinstance(selected_destinations, str):
        for part in re.split(r"[&,/+]+", selected_destinations):
            p = part.strip().lower()
            if p and p not in ("all", "thailand", "all thailand", "global"):
                cities.append(p)
    elif isinstance(selected_destinations, (list, tuple, set)):
        for item in selected_destinations:
            if isinstance(item, dict):
                val = item.get("destination") or item.get("destination_name") or ""
            else:
                val = str(item or "")
            for part in re.split(r"[&,/+]+", val):
                p = part.strip().lower()
                if p and p not in ("all", "thailand", "all thailand", "global"):
                    cities.append(p)

    cities = list(dict.fromkeys(cities))
    if not cities:
        return list(records)

    filtered = []
    for rec in records:
        status_val = str(rec.get("status", "Active") or "Active").strip().lower()
        if status_val == "inactive":
            continue

        dest_val = str(rec.get("destination", "") or "").strip().lower()
        is_glob = bool(rec.get("is_global")) or dest_val in ("", "all", "all thailand", "global", "thailand") or "all " in dest_val or "global" in dest_val
        if include_global and is_glob:
            filtered.append(rec)
            continue

        matched = any(c in dest_val or dest_val in c for c in cities)
        if not matched and is_transfer:
            pickup_v = str(rec.get("pickup_location", "") or "").lower()
            drop_v = str(rec.get("drop_location", "") or "").lower()
            matched = any(c in pickup_v or c in drop_v for c in cities)

        if matched:
            filtered.append(rec)

    return filtered


# =========================================================================
# NORMALIZED QUOTATION DESTINATIONS & SIGHTSEEING SYNC (Module 10)
# =========================================================================

def sync_quotation_normalized_rows(quotation_id, quote_payload, calc_result=None, conn=None):
    """Persists ordered destinations and timed sightseeing rows into normalized tables."""
    if not quotation_id or not isinstance(quote_payload, dict):
        return
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    c = conn.cursor()

    # Build destination_name -> destination_id lookup
    dest_id_map = {}
    try:
        for r in c.execute("SELECT destination_id, destination_name FROM destination_master").fetchall():
            dest_id_map[str(r[1] or "").strip().lower()] = r[0]
    except Exception:
        pass

    # 1. Replace quotation_destinations
    c.execute("DELETE FROM quotation_destinations WHERE quotation_id = ?", (quotation_id,))
    dests = quote_payload.get("destinations") or []
    if not dests and quote_payload.get("destination"):
        s_d = str(quote_payload.get("travel_start_date", "") or "")
        e_d = str(quote_payload.get("return_date", "") or "")
        nts = (calc_result or {}).get("total_nights", 1) or 1
        dests = [{"destination": quote_payload.get("destination"), "nights": nts, "check_in": s_d, "check_out": e_d, "destination_sequence": 1}]

    for idx, d in enumerate(dests):
        seq = int(d.get("destination_sequence") or (idx + 1))
        d_name = str(d.get("destination") or d.get("destination_name") or "").strip()
        d_id = d.get("destination_id") or dest_id_map.get(d_name.lower(), "")
        c_in = json_serial(d.get("check_in")) if d.get("check_in") else ""
        c_out = json_serial(d.get("check_out")) if d.get("check_out") else ""
        c.execute("""
            INSERT INTO quotation_destinations (
                quotation_id, destination_sequence, destination_id, destination_name,
                nights, check_in_date, check_out_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (quotation_id, seq, d_id, d_name, int(d.get("nights") or 1), c_in, c_out))

    # 2. Replace quotation_sightseeing
    c.execute("DELETE FROM quotation_sightseeing WHERE quotation_id = ?", (quotation_id,))
    sgt_list = quote_payload.get("sightseeing") or []
    for s in sgt_list:
        d_name = str(s.get("destination") or quote_payload.get("destination") or "").strip()
        d_id = s.get("destination_id") or dest_id_map.get(d_name.lower(), "")
        act_date = json_serial(s.get("activity_date") or s.get("date")) if (s.get("activity_date") or s.get("date")) else ""
        c.execute("""
            INSERT INTO quotation_sightseeing (
                quotation_id, destination_id, destination_name, attraction_name,
                activity_date, start_time, end_time, duration_minutes,
                pricing_basis, vehicle_id, vehicle_type, vehicle_quantity,
                service_description, master_record_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            quotation_id,
            d_id,
            d_name,
            str(s.get("attraction_name") or ""),
            act_date,
            str(s.get("start_time") or ""),
            str(s.get("end_time") or ""),
            int(s.get("duration_minutes") or 0),
            str(s.get("pricing_basis") or s.get("rate_basis") or "Per Person – SIC"),
            str(s.get("vehicle_id") or ""),
            str(s.get("vehicle_type") or ""),
            int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0),
            str(s.get("service_description") or ""),
            str(s.get("master_record_id") or "")
        ))

    conn.commit()
    if own_conn:
        conn.close()


def get_quotation_destinations(quotation_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM quotation_destinations WHERE quotation_id = ? ORDER BY destination_sequence ASC", (quotation_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_quotation_sightseeing(quotation_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM quotation_sightseeing WHERE quotation_id = ? ORDER BY activity_date ASC, start_time ASC", (quotation_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# =========================================================================
# DUTY SHEET, VENDOR BOOKING & REMINDER MANAGEMENT (Modules 9 & 10)
# =========================================================================

DUTY_SERVICE_CATEGORIES = [
    "Airport Transfers",
    "Hotel Transfers",
    "Inter-city Transfers",
    "Local Transfers",
    "Sightseeing Tours",
    "SIC Activities",
    "Private Tours",
    "Attraction Tickets",
    "Shows",
    "Hotel Bookings",
    "Other Services"
]

BOOKING_STATUSES = [
    "Pending",
    "Vendor Enquiry",
    "Awaiting Confirmation",
    "Confirmed",
    "Reconfirmed",
    "Cancelled",
    "Completed"
]

VENDOR_CONFIRMATION_STATUSES = [
    "Not Contacted",
    "Contacted",
    "Awaiting Reply",
    "Confirmed by Vendor",
    "Reconfirmation Required",
    "Reconfirmed",
    "Issue / Discrepancy"
]

PAYMENT_STATUSES = [
    "Pending",
    "Advance Paid",
    "Partially Paid",
    "Paid",
    "Credit / Invoice",
    "Refunded"
]

DEFAULT_RECONFIRMATION_CHECKLIST = [
    {"key": "availability", "label": "Vendor reconfirmed availability", "checked": False},
    {"key": "passenger_count", "label": "Passenger count confirmed", "checked": False},
    {"key": "pickup_time", "label": "Pickup time confirmed", "checked": False},
    {"key": "pickup_location", "label": "Pickup location confirmed", "checked": False},
    {"key": "vehicle_type", "label": "Vehicle type confirmed", "checked": False},
    {"key": "ticket_availability", "label": "Ticket / activity availability confirmed", "checked": False},
    {"key": "vendor_cost", "label": "Vendor cost confirmed", "checked": False},
    {"key": "special_requirements", "label": "Special requirements confirmed", "checked": False}
]


def get_default_checklist():
    return [dict(item) for item in DEFAULT_RECONFIRMATION_CHECKLIST]


def parse_checklist(checklist_json):
    if not checklist_json:
        return get_default_checklist()
    if isinstance(checklist_json, list):
        return checklist_json
    try:
        parsed = json.loads(checklist_json)
        if isinstance(parsed, list) and parsed:
            return parsed
    except Exception:
        pass
    return get_default_checklist()


def is_checklist_complete(checklist):
    items = parse_checklist(checklist)
    return bool(items) and all(bool(it.get("checked")) for it in items)


def calculate_reminder_date(travel_date_val, days_before=None):
    """Calculates vendor reconfirmation reminder date (default 5 days before service date, configurable 4 or 5)."""
    if not travel_date_val:
        return ""
    if days_before is None:
        try:
            settings = get_settings()
            days_before = int(settings.get("REMINDER_DAYS_BEFORE", 5))
        except Exception:
            days_before = 5
    try:
        if isinstance(travel_date_val, datetime):
            d_obj = travel_date_val.date()
        elif isinstance(travel_date_val, date):
            d_obj = travel_date_val
        else:
            d_obj = datetime.strptime(str(travel_date_val).split()[0], "%Y-%m-%d").date()
        rem_d = d_obj - timedelta(days=int(days_before))
        return rem_d.strftime("%Y-%m-%d")
    except Exception:
        return ""


def generate_booking_id(conn=None):
    year = datetime.now().strftime("%Y")
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT booking_id FROM vendor_duty_sheets WHERE booking_id LIKE ? ORDER BY booking_id DESC LIMIT 1", (f"BKG-{year}-%",))
    row = c.fetchone()
    next_num = 1
    if row and row[0]:
        m = re.search(r"(\d+)$", str(row[0]))
        if m:
            next_num = int(m.group(1)) + 1
    if own_conn:
        conn.close()
    return f"BKG-{year}-{next_num:04d}"


def generate_duty_sheet_id(conn=None):
    year = datetime.now().strftime("%Y")
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT duty_sheet_id FROM vendor_duty_sheets WHERE duty_sheet_id LIKE ? ORDER BY duty_sheet_id DESC LIMIT 1", (f"DS-{year}-%",))
    row = c.fetchone()
    next_num = 1
    if row and row[0]:
        m = re.search(r"(\d+)$", str(row[0]))
        if m:
            next_num = int(m.group(1)) + 1
    if own_conn:
        conn.close()
    return f"DS-{year}-{next_num:05d}"


def _classify_transfer_category(route_text):
    rt = str(route_text or "").lower()
    if "airport" in rt or "bkk" in rt or "dmk" in rt or "hkt" in rt or "utp" in rt:
        return "Airport Transfers"
    if " to " in rt:
        parts = rt.split(" to ", 1)
        if any(c in parts[0] for c in ("bangkok", "pattaya", "phuket", "krabi", "chiang mai", "samui")) and any(c in parts[1] for c in ("bangkok", "pattaya", "phuket", "krabi", "chiang mai", "samui")):
            if parts[0].split()[0] != parts[1].split()[0]:
                return "Inter-city Transfers"
    if "hotel" in rt:
        return "Hotel Transfers"
    return "Local Transfers"


def _classify_sightseeing_category(s_item):
    basis = str(s_item.get("pricing_basis") or s_item.get("rate_basis") or "").upper()
    name = str(s_item.get("attraction_name") or "").lower()
    if "show" in name or "cabaret" in name:
        return "Shows"
    if "SIC" in basis:
        return "SIC Activities"
    if "TICKET" in basis and "COMBINED" not in basis:
        return "Attraction Tickets"
    if "PRIVATE" in basis or "VEHICLE" in basis or "COMBINED" in basis:
        return "Private Tours"
    return "Sightseeing Tours"


def _find_vendor_info(suppliers, service_hint, destination_hint=""):
    if not suppliers:
        return "", "", ""
    dest_l = str(destination_hint or "").lower()
    hint_l = str(service_hint or "").lower()
    for sup in suppliers:
        st_l = str(sup.get("service_type", "") or "").lower()
        sd_l = str(sup.get("destination", "") or "").lower()
        if hint_l in st_l and (not dest_l or dest_l in sd_l or "all" in sd_l):
            return sup.get("supplier_id", ""), sup.get("supplier_name", ""), sup.get("phone", "") or sup.get("email", "")
    for sup in suppliers:
        st_l = str(sup.get("service_type", "") or "").lower()
        if hint_l in st_l:
            return sup.get("supplier_id", ""), sup.get("supplier_name", ""), sup.get("phone", "") or sup.get("email", "")
    return "", "", ""


def generate_duty_sheets_from_quotation(quotation_id, assigned_staff="Operations Desk", force_regenerate=False):
    """
    Generates Vendor Duty Sheet entries for every confirmed service in a quotation
    (Hotels, Transfers, Sightseeing, Extra Services) and persists them in vendor_duty_sheets.
    Idempotent unless force_regenerate=True.
    Returns dict: {"ok": bool, "booking_id": str, "created_count": int, "message": str}
    """
    q_rec = get_quotation_by_id(quotation_id)
    if not q_rec:
        return {"ok": False, "booking_id": "", "created_count": 0, "message": f"Quotation {quotation_id} not found."}

    conn = get_connection()
    c = conn.cursor()

    existing = c.execute("SELECT duty_sheet_id, booking_id FROM vendor_duty_sheets WHERE quotation_id = ?", (quotation_id,)).fetchall()
    if existing and not force_regenerate:
        bkg_id = existing[0]["booking_id"]
        conn.close()
        return {"ok": True, "booking_id": bkg_id, "created_count": 0, "message": f"Duty sheets already exist for {quotation_id} (Booking {bkg_id}, {len(existing)} services)."}

    if existing and force_regenerate:
        bkg_id = existing[0]["booking_id"]
        c.execute("DELETE FROM vendor_duty_sheets WHERE quotation_id = ?", (quotation_id,))
    else:
        bkg_id = generate_booking_id(conn)

    details = q_rec.get("details", {})
    payload = details.get("payload", {})
    totals = details.get("totals", {})
    suppliers = get_master_data("supplier_master")
    settings = get_settings()
    try:
        rem_days = int(settings.get("REMINDER_DAYS_BEFORE", 5))
    except Exception:
        rem_days = 5

    cur = q_rec.get("currency") or payload.get("currency") or "THB"
    pax_name = q_rec.get("client_name") or payload.get("client_name") or "Valued Guest"
    adults = int(q_rec.get("adults") or payload.get("adults") or 0)
    children = int(q_rec.get("children") or payload.get("children") or 0)
    infants = int(q_rec.get("infants") or payload.get("infants") or 0)
    markup_ratio = 1.0
    if float(totals.get("total_net_cost") or 0) > 0 and float(totals.get("final_selling_price") or 0) > 0:
        markup_ratio = float(totals["final_selling_price"]) / float(totals["total_net_cost"])

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    default_chk = json.dumps(get_default_checklist())
    created = 0

    def _insert_ds(row_dict):
        nonlocal created
        ds_id = generate_duty_sheet_id(conn)
        row_dict["duty_sheet_id"] = ds_id
        row_dict["booking_id"] = bkg_id
        row_dict["quotation_id"] = quotation_id
        row_dict["passenger_name"] = pax_name
        row_dict["adults"] = adults
        row_dict["children"] = children
        row_dict["infants"] = infants
        row_dict["currency"] = cur
        row_dict.setdefault("booking_status", "Confirmed")
        row_dict.setdefault("vendor_confirmation_status", "Not Contacted")
        row_dict.setdefault("payment_status", "Pending")
        row_dict.setdefault("assigned_staff", assigned_staff or "Operations Desk")
        row_dict["reminder_date"] = calculate_reminder_date(row_dict.get("travel_date"), rem_days)
        row_dict["checklist_json"] = default_chk
        row_dict["exception_approved"] = 0
        row_dict["created_at"] = now_str
        row_dict["updated_at"] = now_str

        cols = list(row_dict.keys())
        ph = ["?"] * len(cols)
        c.execute(f"INSERT INTO vendor_duty_sheets ({', '.join(cols)}) VALUES ({', '.join(ph)})", list(row_dict.values()))
        created += 1

    # 1. Hotels
    for idx, h in enumerate(totals.get("hotels") or payload.get("hotels") or []):
        h_dest = h.get("destination") or q_rec.get("destination") or ""
        t_date = json_serial(h.get("check_in") or q_rec.get("travel_start_date"))
        v_id, v_name, v_contact = _find_vendor_info(suppliers, "hotel", h_dest)
        net_c = float(h.get("cost_in_base") or h.get("cost") or (float(h.get("rate") or 0) * int(h.get("rooms") or 1) * int(h.get("nights") or 1)))
        _insert_ds({
            "service_id": f"HTL-{idx+1}",
            "service_category": "Hotel Bookings",
            "service_type": f"{h.get('room_type', 'Standard')} / {h.get('meal_plan', 'Breakfast')}",
            "travel_date": t_date,
            "destination": h_dest,
            "activity_attraction": f"Hotel Check-in ({h.get('nights', 1)} Nights, {h.get('rooms', 1)} Rooms)",
            "hotel_name": h.get("hotel_name", ""),
            "pickup_location": h.get("hotel_name", ""),
            "drop_location": f"Check-out: {json_serial(h.get('check_out') or '')}",
            "pickup_time": "14:00",
            "end_time": "12:00",
            "vehicle_type": "",
            "vehicle_quantity": 0,
            "vendor_id": v_id,
            "vendor_name": v_name or h.get("supplier") or h.get("hotel_name", ""),
            "vendor_contact": v_contact,
            "vendor_cost": round(net_c, 2),
            "customer_selling_price": round(net_c * markup_ratio, 2),
            "remarks": f"Rooms: {h.get('rooms', 1)}, Nights: {h.get('nights', 1)}, Meal: {h.get('meal_plan', 'Breakfast')}"
        })

    # 2. Transfers
    for idx, t in enumerate(totals.get("transfers") or payload.get("transfers") or []):
        route = str(t.get("route") or "Transfer")
        parts = route.split(" to ", 1) if " to " in route else [route, ""]
        t_dest = t.get("destination") or q_rec.get("destination") or ""
        t_date = json_serial(t.get("date") or q_rec.get("travel_start_date"))
        v_id, v_name, v_contact = _find_vendor_info(suppliers, "transfer", t_dest)
        net_c = float(t.get("cost_in_base") or t.get("cost") or (float(t.get("rate") or 0) * int(t.get("vehicles_required") or 1)))
        _insert_ds({
            "service_id": f"TRF-{idx+1}",
            "service_category": _classify_transfer_category(route),
            "service_type": t.get("service_type", "Private"),
            "travel_date": t_date,
            "destination": t_dest,
            "activity_attraction": route,
            "hotel_name": "",
            "pickup_location": parts[0].strip(),
            "drop_location": parts[1].strip() if len(parts) > 1 else "",
            "pickup_time": str(t.get("pickup_time") or "09:00"),
            "end_time": str(t.get("end_time") or ""),
            "vehicle_type": t.get("vehicle_type") or t.get("vehicle_category") or "",
            "vehicle_quantity": int(t.get("vehicles_required") or 1),
            "vendor_id": v_id,
            "vendor_name": v_name or t.get("supplier") or "Transport Vendor",
            "vendor_contact": v_contact,
            "vendor_cost": round(net_c, 2),
            "customer_selling_price": round(net_c * markup_ratio, 2),
            "remarks": f"Pax: {t.get('pax', adults + children)}, Service: {t.get('service_type', 'Private')}"
        })

    # 3. Sightseeing
    for idx, s in enumerate(totals.get("sightseeing") or payload.get("sightseeing") or []):
        s_dest = s.get("destination") or q_rec.get("destination") or ""
        s_date = json_serial(s.get("activity_date") or s.get("date") or q_rec.get("travel_start_date"))
        v_id, v_name, v_contact = _find_vendor_info(suppliers, "sightseeing", s_dest)
        net_c = float(s.get("cost_in_base") or s.get("cost") or s.get("total_amount") or 0.0)
        basis = str(s.get("pricing_basis") or s.get("rate_basis") or "Per Person – SIC")
        is_sic = "SIC" in basis.upper()
        is_ticket_only = "TICKET ONLY" in basis.upper()
        veh_type = "" if (is_sic or is_ticket_only) else (s.get("vehicle_type") or s.get("vehicle_category") or "")
        veh_qty = 0 if (is_sic or is_ticket_only) else int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0)
        _insert_ds({
            "service_id": f"SGT-{idx+1}",
            "service_category": _classify_sightseeing_category(s),
            "service_type": s.get("service_description") or basis,
            "travel_date": s_date,
            "destination": s_dest,
            "activity_attraction": s.get("attraction_name", "Sightseeing Tour"),
            "hotel_name": "",
            "pickup_location": f"{s_dest} Hotel Lobby",
            "drop_location": s.get("attraction_name", ""),
            "pickup_time": str(s.get("start_time") or "09:00"),
            "end_time": str(s.get("end_time") or "14:00"),
            "vehicle_type": veh_type,
            "vehicle_quantity": veh_qty,
            "vendor_id": v_id,
            "vendor_name": v_name or s.get("supplier") or "Tour Operator",
            "vendor_contact": v_contact,
            "vendor_cost": round(net_c, 2),
            "customer_selling_price": round(net_c * markup_ratio, 2),
            "remarks": f"Mode: {basis} | {s.get('service_description', '')}".strip(" |")
        })

    # 4. Extra Services
    for idx, ex in enumerate(totals.get("extra_services") or payload.get("extra_services") or []):
        e_dest = ex.get("destination") or q_rec.get("destination") or ""
        e_date = json_serial(ex.get("date") or q_rec.get("travel_start_date"))
        v_id, v_name, v_contact = _find_vendor_info(suppliers, "extra", e_dest)
        net_c = float(ex.get("cost_in_base") or ex.get("cost") or 0.0)
        _insert_ds({
            "service_id": f"EXT-{idx+1}",
            "service_category": "Other Services",
            "service_type": ex.get("category", "Extra Service"),
            "travel_date": e_date,
            "destination": e_dest,
            "activity_attraction": ex.get("service_name", "Extra Service"),
            "hotel_name": "",
            "pickup_location": e_dest,
            "drop_location": "",
            "pickup_time": "",
            "end_time": "",
            "vehicle_type": "",
            "vehicle_quantity": 0,
            "vendor_id": v_id,
            "vendor_name": v_name or ex.get("supplier") or "Service Vendor",
            "vendor_contact": v_contact,
            "vendor_cost": round(net_c, 2),
            "customer_selling_price": round(net_c * markup_ratio, 2),
            "remarks": f"Qty: {ex.get('qty', 1)}"
        })

    conn.commit()
    conn.close()
    try:
        sync_vendor_reconfirmation_reminders()
    except Exception as sre:
        print(f"[database.py] sync_vendor_reconfirmation_reminders notice: {sre}")
    return {"ok": True, "booking_id": bkg_id, "created_count": created, "message": f"Generated {created} duty sheet item(s) under Booking {bkg_id}."}


def get_duty_sheets(filters=None):
    filters = filters or {}
    conn = get_connection()
    c = conn.cursor()
    query = "SELECT * FROM vendor_duty_sheets WHERE 1=1"
    params = []

    if filters.get("date_from"):
        query += " AND travel_date >= ?"
        params.append(json_serial(filters["date_from"]))
    if filters.get("date_to"):
        query += " AND travel_date <= ?"
        params.append(json_serial(filters["date_to"]))
    if filters.get("destination") and filters["destination"] != "All":
        query += " AND LOWER(destination) LIKE ?"
        params.append(f"%{filters['destination'].strip().lower()}%")
    if filters.get("booking_id"):
        query += " AND (LOWER(booking_id) LIKE ? OR LOWER(quotation_id) LIKE ? OR LOWER(passenger_name) LIKE ?)"
        w = f"%{filters['booking_id'].strip().lower()}%"
        params.extend([w, w, w])
    if filters.get("vendor") and filters["vendor"] != "All":
        query += " AND LOWER(vendor_name) LIKE ?"
        params.append(f"%{filters['vendor'].strip().lower()}%")
    if filters.get("service_category") and filters["service_category"] != "All":
        query += " AND service_category = ?"
        params.append(filters["service_category"])
    if filters.get("vendor_confirmation_status") and filters["vendor_confirmation_status"] != "All":
        query += " AND vendor_confirmation_status = ?"
        params.append(filters["vendor_confirmation_status"])
    if filters.get("booking_status") and filters["booking_status"] != "All":
        query += " AND booking_status = ?"
        params.append(filters["booking_status"])
    if filters.get("assigned_staff") and filters["assigned_staff"] != "All":
        query += " AND assigned_staff = ?"
        params.append(filters["assigned_staff"])

    query += " ORDER BY travel_date ASC, pickup_time ASC, duty_sheet_id ASC"
    c.execute(query, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    for r in rows:
        r["checklist"] = parse_checklist(r.get("checklist_json"))
    return rows


def get_duty_sheet_by_id(duty_sheet_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM vendor_duty_sheets WHERE duty_sheet_id = ?", (duty_sheet_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["checklist"] = parse_checklist(d.get("checklist_json"))
    return d


def create_duty_sheet(data):
    conn = get_connection()
    c = conn.cursor()
    table_cols = [r[1] for r in c.execute("PRAGMA table_info(vendor_duty_sheets)").fetchall()]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rec = dict(data)
    rec["duty_sheet_id"] = rec.get("duty_sheet_id") or generate_duty_sheet_id(conn)
    rec["booking_id"] = rec.get("booking_id") or generate_booking_id(conn)
    rec.setdefault("quotation_id", "MANUAL")
    rec.setdefault("service_category", "Other Services")
    rec["travel_date"] = json_serial(rec.get("travel_date") or date.today())
    rec["reminder_date"] = rec.get("reminder_date") or calculate_reminder_date(rec["travel_date"])
    if "checklist" in rec and not rec.get("checklist_json"):
        rec["checklist_json"] = json.dumps(rec.pop("checklist"))
    rec.setdefault("checklist_json", json.dumps(get_default_checklist()))
    rec.setdefault("booking_status", "Confirmed")
    rec.setdefault("vendor_confirmation_status", "Not Contacted")
    rec.setdefault("payment_status", "Pending")
    rec.setdefault("assigned_staff", "Operations Desk")
    rec.setdefault("created_at", now_str)
    rec["updated_at"] = now_str

    filtered = {k: v for k, v in rec.items() if k in table_cols}
    cols = list(filtered.keys())
    ph = ["?"] * len(cols)
    c.execute(f"INSERT INTO vendor_duty_sheets ({', '.join(cols)}) VALUES ({', '.join(ph)})", list(filtered.values()))
    conn.commit()
    conn.close()
    try:
        sync_vendor_reconfirmation_reminders(rec["duty_sheet_id"])
    except Exception:
        pass
    return rec["duty_sheet_id"]


def update_duty_sheet(duty_sheet_id, updates, user_role="Reservation Staff", user_name="Staff"):
    """
    Updates a duty sheet record with strict checklist validation before allowing 'Reconfirmed' status.
    Returns (ok: bool, message: str)
    """
    existing = get_duty_sheet_by_id(duty_sheet_id)
    if not existing:
        return False, f"Duty sheet {duty_sheet_id} not found."

    upd = dict(updates)
    if "checklist" in upd:
        upd["checklist_json"] = json.dumps(upd.pop("checklist"))

    new_vcs = upd.get("vendor_confirmation_status", existing.get("vendor_confirmation_status"))
    new_bs = upd.get("booking_status", existing.get("booking_status"))
    eff_checklist = parse_checklist(upd.get("checklist_json", existing.get("checklist_json")))
    exc_approved = int(upd.get("exception_approved", existing.get("exception_approved") or 0))
    exc_reason = str(upd.get("exception_reason", existing.get("exception_reason") or "")).strip()

    # Enforce Module 9I Reconfirmation Checklist Rule
    if new_vcs == "Reconfirmed" or new_bs == "Reconfirmed":
        if not is_checklist_complete(eff_checklist):
            is_authorized = user_role in ("Super Admin", "Admin", "Sales Manager")
            if not (exc_approved == 1 and exc_reason and is_authorized):
                return False, (
                    "Cannot mark as Reconfirmed until all 8 Reconfirmation Checklist items are completed "
                    "(or an authorised Admin/Manager records an approved exception with reason)."
                )
            upd["exception_by"] = user_name

    if "travel_date" in upd and upd["travel_date"]:
        upd["travel_date"] = json_serial(upd["travel_date"])
        if "reminder_date" not in upd:
            upd["reminder_date"] = calculate_reminder_date(upd["travel_date"])

    upd["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    c = conn.cursor()
    table_cols = [r[1] for r in c.execute("PRAGMA table_info(vendor_duty_sheets)").fetchall()]
    filtered = {k: v for k, v in upd.items() if k in table_cols and k != "duty_sheet_id"}
    if not filtered:
        conn.close()
        return True, "No changes applied."

    set_clause = ", ".join(f"{k} = ?" for k in filtered.keys())
    vals = list(filtered.values()) + [duty_sheet_id]
    c.execute(f"UPDATE vendor_duty_sheets SET {set_clause} WHERE duty_sheet_id = ?", vals)
    conn.commit()
    conn.close()
    try:
        sync_vendor_reconfirmation_reminders(duty_sheet_id)
    except Exception:
        pass
    return True, f"Duty sheet {duty_sheet_id} updated successfully."


def delete_duty_sheet(duty_sheet_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM vendor_duty_sheets WHERE duty_sheet_id = ?", (duty_sheet_id,))
    conn.commit()
    conn.close()
    return True


def get_due_reconfirmation_duty_sheets(reference_date=None):
    """
    Returns confirmed/pending duty sheets whose reminder_date <= reference_date <= travel_date
    and that have not yet been Reconfirmed or Cancelled/Completed.
    """
    ref_d = reference_date or date.today()
    ref_str = json_serial(ref_d)
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT * FROM vendor_duty_sheets
        WHERE booking_status NOT IN ('Cancelled', 'Completed', 'Reconfirmed')
          AND vendor_confirmation_status NOT IN ('Reconfirmed')
          AND reminder_date IS NOT NULL AND reminder_date != ''
          AND reminder_date <= ?
          AND travel_date >= ?
        ORDER BY travel_date ASC, pickup_time ASC
    """, (ref_str, ref_str))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    for r in rows:
        r["checklist"] = parse_checklist(r.get("checklist_json"))
    return rows


def has_reminder_been_sent(duty_sheet_id, reminder_type, scheduled_date_str):
    """Prevents duplicate notifications for the same duty sheet, channel, and scheduled date."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT COUNT(*) FROM reminder_history
        WHERE duty_sheet_id = ?
          AND reminder_type = ?
          AND scheduled_at LIKE ?
          AND delivery_status IN ('Sent', 'Delivered', 'Queued')
    """, (duty_sheet_id, reminder_type, f"{scheduled_date_str}%"))
    cnt = c.fetchone()[0]
    conn.close()
    return cnt > 0


def log_reminder_history(record):
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rem_id = record.get("reminder_id") or f"REM-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
    c.execute("""
        INSERT OR REPLACE INTO reminder_history (
            reminder_id, duty_sheet_id, booking_id, reminder_type, recipient,
            message, scheduled_at, sent_at, delivery_status, retry_count,
            error_message, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        rem_id,
        record.get("duty_sheet_id", ""),
        record.get("booking_id", ""),
        record.get("reminder_type", "In-App"),
        record.get("recipient", ""),
        record.get("message", ""),
        record.get("scheduled_at", now_str),
        record.get("sent_at"),
        record.get("delivery_status", "Pending"),
        int(record.get("retry_count", 0)),
        record.get("error_message", ""),
        record.get("created_at", now_str)
    ))
    if record.get("delivery_status") in ("Sent", "Delivered") and record.get("duty_sheet_id"):
        c.execute("""
            UPDATE vendor_duty_sheets
            SET last_reminder_sent_at = ?,
                vendor_confirmation_status = CASE
                    WHEN vendor_confirmation_status = 'Confirmed by Vendor' THEN 'Reconfirmation Required'
                    ELSE vendor_confirmation_status
                END
            WHERE duty_sheet_id = ?
        """, (record.get("sent_at") or now_str, record["duty_sheet_id"]))
    conn.commit()
    conn.close()
    return rem_id


def get_reminder_history(duty_sheet_id=None, limit=200):
    conn = get_connection()
    c = conn.cursor()
    if duty_sheet_id:
        c.execute("SELECT * FROM reminder_history WHERE duty_sheet_id = ? ORDER BY created_at DESC LIMIT ?", (duty_sheet_id, limit))
    else:
        c.execute("SELECT * FROM reminder_history ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# =========================================================================
# QUOTATION-BASED WHATSAPP VENDOR COMMUNICATION & RECONFIRMATION APIs
# =========================================================================

VENDOR_COMM_STATUSES = [
    "Not Contacted",
    "Availability Requested",
    "Availability Confirmed",
    "Negotiation Pending",
    "Rate Agreed",
    "Booking Confirmation Sent",
    "Vendor Confirmed",
    "Reconfirmation Due",
    "Reconfirmed",
    "Cancelled"
]

VENDOR_MESSAGE_TYPES = [
    "Availability Enquiry",
    "Booking Confirmation",
    "Rate Negotiation",
    "Reconfirmation Reminder"
]


def validate_whatsapp_number(phone_str):
    """
    Validates an international WhatsApp phone number.
    Returns (is_valid: bool, clean_digits: str, error_message: str)
    """
    raw = str(phone_str or "").strip()
    if not raw:
        return False, "", "WhatsApp number is missing for this vendor."
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) < 8 or len(digits) > 15:
        return False, digits, f"Invalid international WhatsApp number '{raw}' (expected 8-15 digits including country code)."
    return True, digits, ""


def get_vendor_service_mappings():
    conn = get_connection()
    c = conn.cursor()
    rows = [dict(r) for r in c.execute("SELECT * FROM vendor_service_mappings ORDER BY created_at DESC").fetchall()]
    conn.close()
    return rows


def save_vendor_service_mapping(service_category, service_key, destination, vendor_id, vendor_name, approved_by="Admin"):
    """Persists an authorised vendor-to-service mapping for automatic resolution in future quotations."""
    if not (service_category and service_key and vendor_id and vendor_name):
        return False, "Service category, service key, and vendor are required."
    conn = get_connection()
    c = conn.cursor()
    s_key_norm = str(service_key).strip().lower()
    dest_norm = str(destination or "").strip().lower()
    c.execute("""
        SELECT mapping_id FROM vendor_service_mappings
        WHERE LOWER(service_category) = ? AND LOWER(service_key) = ? AND LOWER(COALESCE(destination, '')) = ?
    """, (service_category.strip().lower(), s_key_norm, dest_norm))
    existing = c.fetchone()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if existing:
        c.execute("""
            UPDATE vendor_service_mappings
            SET vendor_id = ?, vendor_name = ?, approved_by = ?, created_at = ?
            WHERE mapping_id = ?
        """, (vendor_id, vendor_name, approved_by, now_str, existing["mapping_id"]))
        m_id = existing["mapping_id"]
    else:
        m_id = get_next_master_id("vendor_service_mappings", "mapping_id", "VMP", conn=conn)
        c.execute("""
            INSERT INTO vendor_service_mappings (
                mapping_id, service_category, service_key, destination, vendor_id, vendor_name, approved_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (m_id, service_category.strip(), service_key.strip(), str(destination or "").strip(), vendor_id, vendor_name, approved_by, now_str))
    conn.commit()
    conn.close()
    return True, m_id


def resolve_service_vendor(service_category, service_name, destination, master_supplier_name, suppliers, mappings):
    """
    Strictly resolves a vendor from Vendor Master (supplier_master) without loose/similar-name guessing:
      1. Exact confirmed mapping in vendor_service_mappings (service_category + service_key + destination)
      2. Exact case-insensitive supplier_name match from rate master's supplier field
      3. Unambiguous single active vendor match for (service_category + destination)
    Returns supplier dict or None ('Vendor Not Assigned').
    """
    active_sups = [s for s in (suppliers or []) if str(s.get("status", "Active")).strip().lower() != "inactive"]
    sup_by_id = {s["supplier_id"]: s for s in active_sups}
    sup_by_name = {str(s.get("supplier_name", "")).strip().lower(): s for s in active_sups}

    cat_l = str(service_category or "").strip().lower()
    name_l = str(service_name or "").strip().lower()
    dest_l = str(destination or "").strip().lower()

    # 1. Exact saved vendor-service mapping
    for m in (mappings or []):
        if (str(m.get("service_category", "")).strip().lower() == cat_l
                and str(m.get("service_key", "")).strip().lower() == name_l
                and (not m.get("destination") or str(m.get("destination", "")).strip().lower() == dest_l)):
            v = sup_by_id.get(m.get("vendor_id"))
            if v:
                return v

    # 2. Exact supplier_name from master data record
    ms_l = str(master_supplier_name or "").strip().lower()
    if ms_l and ms_l in sup_by_name:
        return sup_by_name[ms_l]

    # 3. Unambiguous single vendor matching service category AND destination
    cat_keywords = {
        "hotel": ("hotel",),
        "transfer": ("transfer", "vehicle", "transport"),
        "sightseeing": ("sightseeing", "tour", "boat", "attraction"),
        "extra": ("extra", "general", "guide")
    }
    kws = cat_keywords.get(cat_l, (cat_l,))
    candidates = []
    for s in active_sups:
        st_l = str(s.get("service_type", "") or "").lower()
        sd_l = str(s.get("destination", "") or "").lower()
        cat_ok = any(kw in st_l for kw in kws)
        dest_ok = bool(s.get("is_global")) or (not dest_l) or (dest_l in sd_l) or any(
            part.strip() in sd_l for part in re.split(r"[&,/+]+", dest_l) if part.strip()
        )
        if cat_ok and dest_ok:
            candidates.append(s)

    if len(candidates) == 1:
        return candidates[0]

    # Multiple or zero candidates -> do NOT guess; return None so user assigns manually
    return None


def extract_quotation_vendor_services(quotation_id, force_refresh=False):
    """
    Automatically extracts ALL saved services (Hotels, Ground Transfers, Sightseeing, Extra Services)
    from a saved quotation record, resolves vendors strictly via Master Data & confirmed mappings,
    and synchronizes into quotation_vendor_services WITHOUT overwriting already confirmed or negotiated records.
    Returns list of service dicts enriched with vendor details and details dict.
    """
    q_rec = get_quotation_by_id(quotation_id)
    if not q_rec:
        return []

    details = q_rec.get("details") or {}
    payload = details.get("payload") or {}
    totals = details.get("totals") or {}
    rev_num = int(q_rec.get("revision") or 0)
    cur = q_rec.get("currency") or payload.get("currency") or "THB"

    suppliers = get_master_data("supplier_master")
    mappings = get_vendor_service_mappings()
    hotels_master = get_master_data("hotel_rate_master")
    trf_master = get_master_data("transfer_rate_master")
    sgt_master = get_master_data("sightseeing_rate_master")
    dest_master = get_master_data("destination_master")
    dest_id_map = {str(d.get("destination_name", "")).strip().lower(): d.get("destination_id", "") for d in dest_master}

    # Check linked duty sheets for Booking ID & vendor overrides
    conn = get_connection()
    c = conn.cursor()
    ds_rows = [dict(r) for r in c.execute("SELECT * FROM vendor_duty_sheets WHERE quotation_id = ?", (quotation_id,)).fetchall()]
    linked_booking_id = ds_rows[0]["booking_id"] if ds_rows else ""
    ds_by_sid = {r.get("service_id"): r for r in ds_rows if r.get("service_id")}

    existing_rows = {
        r["service_id"]: dict(r)
        for r in c.execute("SELECT * FROM quotation_vendor_services WHERE quotation_id = ?", (quotation_id,)).fetchall()
    }
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    extracted = []

    # 1. Hotels
    for idx, h in enumerate(totals.get("hotels") or payload.get("hotels") or []):
        sid = f"HTL-{idx+1}"
        h_name = str(h.get("hotel_name") or f"Hotel #{idx+1}").strip()
        h_dest = str(h.get("destination") or q_rec.get("destination") or "").strip()
        h_master = next((hm for hm in hotels_master if str(hm.get("hotel_name", "")).strip().lower() in h_name.lower() or h_name.lower() in str(hm.get("hotel_name", "")).strip().lower()), None)
        master_sup = h.get("supplier") or (h_master.get("supplier") if h_master else "")
        net_cost = float(h.get("cost_in_base") or h.get("cost") or (float(h.get("rate") or 0) * int(h.get("rooms") or 1) * int(h.get("nights") or 1)))
        extracted.append({
            "service_id": sid,
            "service_category": "Hotel",
            "service_name": h_name,
            "destination": h_dest,
            "destination_id": dest_id_map.get(h_dest.lower(), ""),
            "service_date": json_serial(h.get("check_in") or q_rec.get("travel_start_date")),
            "end_date": json_serial(h.get("check_out") or q_rec.get("return_date")),
            "start_time": "14:00",
            "end_time": "12:00",
            "master_supplier": master_sup,
            "cost": round(net_cost, 2),
            "details": {
                "hotel_name": h_name,
                "destination": h_dest,
                "check_in": json_serial(h.get("check_in") or q_rec.get("travel_start_date")),
                "check_out": json_serial(h.get("check_out") or q_rec.get("return_date")),
                "nights": int(h.get("nights") or 1),
                "room_category": h.get("room_type") or h.get("room_category") or "Standard",
                "rooms": int(h.get("rooms") or 1),
                "meal_plan": h.get("meal_plan") or "Breakfast",
                "rate_per_night": float(h.get("rate") or 0.0),
                "adults": int(q_rec.get("adults") or 0),
                "children": int(q_rec.get("children") or 0),
                "infants": int(q_rec.get("infants") or 0)
            }
        })

    # 2. Ground Transfers
    for idx, t in enumerate(totals.get("transfers") or payload.get("transfers") or []):
        sid = f"TRF-{idx+1}"
        route = str(t.get("route") or f"Transfer #{idx+1}").strip()
        parts = route.split(" to ", 1) if " to " in route else [route, ""]
        t_dest = str(t.get("destination") or q_rec.get("destination") or "").strip()
        t_master = next((tm for tm in trf_master if str(tm.get("pickup_location", "")).lower() in route.lower() and str(tm.get("drop_location", "")).lower() in route.lower()), None)
        master_sup = t.get("supplier") or (t_master.get("supplier") if t_master else "")
        net_cost = float(t.get("cost_in_base") or t.get("cost") or (float(t.get("rate") or 0) * int(t.get("vehicles_required") or 1)))
        extracted.append({
            "service_id": sid,
            "service_category": "Transfer",
            "service_name": route,
            "destination": t_dest,
            "destination_id": dest_id_map.get(t_dest.lower(), ""),
            "service_date": json_serial(t.get("date") or q_rec.get("travel_start_date")),
            "end_date": json_serial(t.get("date") or q_rec.get("travel_start_date")),
            "start_time": str(t.get("pickup_time") or "10:00"),
            "end_time": str(t.get("end_time") or ""),
            "master_supplier": master_sup,
            "cost": round(net_cost, 2),
            "details": {
                "service_date": json_serial(t.get("date") or q_rec.get("travel_start_date")),
                "pickup_location": parts[0].strip(),
                "drop_location": parts[1].strip() if len(parts) > 1 else "",
                "route": route,
                "service_type": t.get("service_type") or "Private",
                "vehicle_type": t.get("vehicle_type") or t.get("vehicle_category") or "Assigned Vehicle",
                "vehicles_required": int(t.get("vehicles_required") or 1),
                "pax": int(t.get("pax") or (int(q_rec.get("adults") or 0) + int(q_rec.get("children") or 0))),
                "pickup_time": str(t.get("pickup_time") or "10:00"),
                "rate_per_vehicle": float(t.get("rate") or 0.0)
            }
        })

    # 3. Sightseeing
    for idx, s in enumerate(totals.get("sightseeing") or payload.get("sightseeing") or []):
        sid = f"SGT-{idx+1}"
        a_name = str(s.get("attraction_name") or f"Sightseeing #{idx+1}").strip()
        s_dest = str(s.get("destination") or q_rec.get("destination") or "").strip()
        s_master = next((sm for sm in sgt_master if str(sm.get("attraction_name", "")).strip().lower() == a_name.lower()), None)
        master_sup = s.get("supplier") or (s_master.get("supplier") if s_master else "")
        net_cost = float(s.get("cost_in_base") or s.get("cost") or s.get("total_amount") or 0.0)
        act_d = json_serial(s.get("activity_date") or s.get("date") or q_rec.get("travel_start_date"))
        extracted.append({
            "service_id": sid,
            "service_category": "Sightseeing",
            "service_name": a_name,
            "destination": s_dest,
            "destination_id": dest_id_map.get(s_dest.lower(), ""),
            "service_date": act_d,
            "end_date": act_d,
            "start_time": str(s.get("start_time") or "09:00"),
            "end_time": str(s.get("end_time") or "14:00"),
            "master_supplier": master_sup,
            "cost": round(net_cost, 2),
            "details": {
                "attraction_name": a_name,
                "destination": s_dest,
                "activity_date": act_d,
                "start_time": str(s.get("start_time") or "09:00"),
                "end_time": str(s.get("end_time") or "14:00"),
                "adults": int(s.get("adult_qty") if s.get("adult_qty") is not None else (q_rec.get("adults") or 0)),
                "children": int(s.get("child_qty") if s.get("child_qty") is not None else (q_rec.get("children") or 0)),
                "infants": int(s.get("infant_qty") if s.get("infant_qty") is not None else (q_rec.get("infants") or 0)),
                "pricing_basis": s.get("pricing_basis") or s.get("rate_basis") or "Per Person – SIC",
                "service_description": s.get("service_description") or "",
                "vehicle_type": s.get("vehicle_type") or "",
                "vehicle_quantity": int(s.get("vehicle_quantity") or s.get("vehicles_required") or 0),
                "adult_rate": float(s.get("adult_rate") or 0.0),
                "child_rate": float(s.get("child_rate") or 0.0),
                "vehicle_rate": float(s.get("vehicle_rate") or 0.0)
            }
        })

    # 4. Extra Services
    for idx, ex in enumerate(totals.get("extra_services") or payload.get("extra_services") or []):
        sid = f"EXT-{idx+1}"
        e_name = str(ex.get("service_name") or f"Extra Service #{idx+1}").strip()
        e_dest = str(ex.get("destination") or q_rec.get("destination") or "").strip()
        net_cost = float(ex.get("cost_in_base") or ex.get("cost") or 0.0)
        e_date = json_serial(ex.get("date") or q_rec.get("travel_start_date"))
        extracted.append({
            "service_id": sid,
            "service_category": "Extra",
            "service_name": e_name,
            "destination": e_dest,
            "destination_id": dest_id_map.get(e_dest.lower(), ""),
            "service_date": e_date,
            "end_date": e_date,
            "start_time": "",
            "end_time": "",
            "master_supplier": ex.get("supplier") or "",
            "cost": round(net_cost, 2),
            "details": dict(ex)
        })

    for item in extracted:
        sid = item["service_id"]
        ex_row = existing_rows.get(sid)
        ds_row = ds_by_sid.get(sid)

        if ex_row and not force_refresh:
            # Update metadata & booking_id without overwriting confirmed vendor assignment, negotiated cost, or status
            upd_bkg = linked_booking_id or ex_row.get("booking_id") or ""
            c.execute("""
                UPDATE quotation_vendor_services
                SET booking_id = ?, details_json = ?, updated_at = ?
                WHERE quotation_id = ? AND service_id = ?
            """, (upd_bkg, json.dumps(item["details"], default=json_serial), now_str, quotation_id, sid))
            continue

        # Never silently overwrite an already confirmed vendor booking even on force_refresh
        if ex_row and int(ex_row.get("is_booking_confirmed") or 0) == 1:
            continue

        resolved = resolve_service_vendor(
            item["service_category"], item["service_name"], item["destination"],
            item["master_supplier"], suppliers, mappings
        )
        v_id = resolved["supplier_id"] if resolved else (ds_row.get("vendor_id", "") if ds_row else "")
        v_name = resolved["supplier_name"] if resolved else (ds_row.get("vendor_name", "") if (ds_row and ds_row.get("vendor_id")) else "")
        v_wa = (resolved.get("whatsapp_number") or resolved.get("phone") or "") if resolved else (ds_row.get("vendor_contact", "") if (ds_row and ds_row.get("vendor_id")) else "")

        c.execute("""
            INSERT OR REPLACE INTO quotation_vendor_services (
                quotation_id, quotation_revision, booking_id, service_id, service_category,
                service_name, destination_id, destination, service_date, end_date,
                start_time, end_time, vendor_id, vendor_name, vendor_whatsapp,
                current_vendor_cost, target_rate, revised_vendor_rate, final_agreed_rate,
                currency, negotiation_remarks, comm_status, is_booking_confirmed,
                details_json, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            quotation_id, rev_num, linked_booking_id, sid, item["service_category"],
            item["service_name"], item["destination_id"], item["destination"],
            item["service_date"], item["end_date"], item["start_time"], item["end_time"],
            v_id, v_name, v_wa,
            item["cost"], round(item["cost"] * 0.9, 2), 0.0, item["cost"],
            cur, "", "Not Contacted", 0,
            json.dumps(item["details"], default=json_serial), now_str, now_str
        ))
        c.execute("""
            INSERT OR IGNORE INTO vendor_service_status (
                quotation_id, booking_id, service_id, vendor_id, status, updated_by, updated_at, notes
            ) VALUES (?, ?, ?, ?, 'Not Contacted', 'System', ?, 'Initial extraction')
        """, (quotation_id, linked_booking_id, sid, v_id, now_str))

    conn.commit()
    rows = [dict(r) for r in c.execute("""
        SELECT * FROM quotation_vendor_services
        WHERE quotation_id = ?
        ORDER BY service_date ASC, service_id ASC
    """, (quotation_id,)).fetchall()]
    conn.close()

    sup_map = {s["supplier_id"]: s for s in suppliers}
    for r in rows:
        try:
            r["details"] = json.loads(r.get("details_json") or "{}")
        except Exception:
            r["details"] = {}
        # Always keep WhatsApp number synced from Vendor Master when vendor_id is set
        if r.get("vendor_id") and r["vendor_id"] in sup_map:
            s_obj = sup_map[r["vendor_id"]]
            r["vendor_name"] = s_obj.get("supplier_name") or r.get("vendor_name")
            r["vendor_whatsapp"] = s_obj.get("whatsapp_number") or s_obj.get("phone") or r.get("vendor_whatsapp") or ""
            r["vendor_email"] = s_obj.get("email") or ""
            r["vendor_contact_person"] = s_obj.get("contact_person") or ""
            r["vendor_language"] = s_obj.get("preferred_language") or "English"
    return rows


def assign_vendor_to_service(quotation_id, service_id, vendor_id, save_mapping=False, user_name="Staff"):
    """Assigns a Vendor Master record to a quotation service and optionally saves the vendor-service mapping."""
    suppliers = get_master_data("supplier_master")
    vendor = next((s for s in suppliers if s["supplier_id"] == vendor_id), None)
    if not vendor:
        return False, "Selected vendor not found in Vendor Master."

    v_name = vendor["supplier_name"]
    v_wa = vendor.get("whatsapp_number") or vendor.get("phone") or ""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    c = conn.cursor()
    row = c.execute("SELECT service_category, service_name, destination FROM quotation_vendor_services WHERE quotation_id = ? AND service_id = ?", (quotation_id, service_id)).fetchone()
    if not row:
        conn.close()
        return False, "Quotation service record not found."

    c.execute("""
        UPDATE quotation_vendor_services
        SET vendor_id = ?, vendor_name = ?, vendor_whatsapp = ?, updated_at = ?
        WHERE quotation_id = ? AND service_id = ?
    """, (vendor_id, v_name, v_wa, now_str, quotation_id, service_id))
    c.execute("""
        UPDATE vendor_service_status
        SET vendor_id = ?, updated_by = ?, updated_at = ?
        WHERE quotation_id = ? AND service_id = ?
    """, (vendor_id, user_name, now_str, quotation_id, service_id))
    # Also update linked duty sheet vendor if present
    c.execute("""
        UPDATE vendor_duty_sheets
        SET vendor_id = ?, vendor_name = ?, vendor_contact = ?, updated_at = ?
        WHERE quotation_id = ? AND service_id = ?
    """, (vendor_id, v_name, v_wa, now_str, quotation_id, service_id))
    conn.commit()
    conn.close()

    if save_mapping:
        save_vendor_service_mapping(row["service_category"], row["service_name"], row["destination"], vendor_id, v_name, approved_by=user_name)
    return True, f"Assigned '{v_name}' to {service_id}."


def update_vendor_service_status(quotation_id, service_id, new_status, user_name="Staff", notes=""):
    if new_status not in VENDOR_COMM_STATUSES:
        return False, f"Invalid status: {new_status}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    c = conn.cursor()
    is_conf = 1 if new_status in ("Booking Confirmation Sent", "Vendor Confirmed", "Reconfirmation Due", "Reconfirmed") else 0
    c.execute("""
        UPDATE quotation_vendor_services
        SET comm_status = ?,
            is_booking_confirmed = CASE WHEN ? = 1 THEN 1 ELSE is_booking_confirmed END,
            updated_at = ?
        WHERE quotation_id = ? AND service_id = ?
    """, (new_status, is_conf, now_str, quotation_id, service_id))
    c.execute("""
        INSERT INTO vendor_service_status (quotation_id, service_id, status, updated_by, updated_at, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(quotation_id, service_id) DO UPDATE SET
            status = excluded.status,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at,
            notes = excluded.notes
    """, (quotation_id, service_id, new_status, user_name, now_str, notes))

    # Sync cancellation / reconfirmation to duty sheet & reminders cleanly
    if new_status == "Cancelled":
        c.execute("UPDATE vendor_duty_sheets SET booking_status = 'Cancelled', updated_at = ? WHERE quotation_id = ? AND service_id = ?", (now_str, quotation_id, service_id))
        c.execute("UPDATE vendor_reconfirmation_reminders SET status = 'Cancelled', updated_at = ? WHERE quotation_id = ? AND service_id = ?", (now_str, quotation_id, service_id))
    elif new_status == "Vendor Confirmed":
        c.execute("UPDATE vendor_duty_sheets SET vendor_confirmation_status = 'Confirmed by Vendor', updated_at = ? WHERE quotation_id = ? AND service_id = ?", (now_str, quotation_id, service_id))
    conn.commit()
    conn.close()
    return True, f"Service {service_id} status updated to '{new_status}'."


def update_vendor_service_negotiation(quotation_id, service_id, current_cost, target_rate, revised_rate,
                                      final_agreed_rate, remarks="", approve_cost_update=False,
                                      user_role="Sales Executive", user_name="Staff"):
    """
    Updates negotiation fields for a vendor service.
    IMPORTANT:
      - NEVER modifies the customer selling price or existing quotation totals.
      - Updates vendor_cost on linked duty sheet ONLY when approve_cost_update=True by an authorised role.
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    c = conn.cursor()

    if approve_cost_update:
        if user_role not in ("Super Admin", "Admin", "Sales Manager"):
            conn.close()
            return False, "Only authorised Admins or Sales Managers can approve vendor cost updates."
        if float(final_agreed_rate or 0) <= 0:
            conn.close()
            return False, "Final Agreed Rate must be greater than 0 to approve."

    c.execute("""
        UPDATE quotation_vendor_services
        SET current_vendor_cost = ?,
            target_rate = ?,
            revised_vendor_rate = ?,
            final_agreed_rate = ?,
            negotiation_remarks = ?,
            comm_status = CASE WHEN ? = 1 THEN 'Rate Agreed' ELSE comm_status END,
            updated_at = ?
        WHERE quotation_id = ? AND service_id = ?
    """, (
        float(current_cost or 0), float(target_rate or 0), float(revised_rate or 0),
        float(final_agreed_rate or 0), str(remarks or ""),
        1 if approve_cost_update else 0, now_str, quotation_id, service_id
    ))

    if approve_cost_update:
        # Update ONLY vendor_cost on duty sheet — NEVER touch customer_selling_price or quotations table!
        c.execute("""
            UPDATE vendor_duty_sheets
            SET vendor_cost = ?, updated_at = ?
            WHERE quotation_id = ? AND service_id = ?
        """, (float(final_agreed_rate), now_str, quotation_id, service_id))
        c.execute("""
            INSERT INTO vendor_service_status (quotation_id, service_id, status, updated_by, updated_at, notes)
            VALUES (?, ?, 'Rate Agreed', ?, ?, ?)
            ON CONFLICT(quotation_id, service_id) DO UPDATE SET
                status = 'Rate Agreed', updated_by = excluded.updated_by, updated_at = excluded.updated_at, notes = excluded.notes
        """, (quotation_id, service_id, user_name, now_str, f"Approved vendor cost: {final_agreed_rate}"))

    conn.commit()
    conn.close()
    return True, ("Vendor cost approved and updated (customer selling price preserved)." if approve_cost_update else "Negotiation details saved.")


def create_vendor_communication(data):
    """
    Saves a generated vendor WhatsApp communication in vendor_communications and appends an
    immutable audit row into vendor_communication_history (never overwrites past records).
    Does NOT automatically mark as Sent/Delivered.
    """
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    comm_id = f"VCM-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    service_ids = data.get("service_ids") or []
    if isinstance(service_ids, str):
        service_ids = [service_ids]

    c.execute("""
        INSERT INTO vendor_communications (
            comm_id, quotation_id, quotation_revision, booking_id, vendor_id, vendor_name,
            service_ids_json, message_type, message_content, whatsapp_number,
            generated_date, generated_by, sent_status, sent_at, vendor_reply, reply_date, remarks, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        comm_id,
        data.get("quotation_id", ""),
        int(data.get("quotation_revision") or 0),
        data.get("booking_id", ""),
        data.get("vendor_id", ""),
        data.get("vendor_name", ""),
        json.dumps(service_ids),
        data.get("message_type", "Availability Enquiry"),
        data.get("message_content", ""),
        data.get("whatsapp_number", ""),
        now_str,
        data.get("generated_by", "Staff"),
        "Generated",
        None,
        "",
        None,
        data.get("remarks", ""),
        now_str
    ))

    # Append immutable audit rows per service in vendor_communication_history
    for sid in (service_ids or ["ALL"]):
        hist_id = f"VCH-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
        c.execute("""
            INSERT INTO vendor_communication_history (
                history_id, comm_id, quotation_id, quotation_revision, booking_id,
                vendor_id, vendor_name, service_id, message_type, message_content,
                whatsapp_number, generated_date, generated_by, sent_status,
                vendor_reply, reply_date, remarks, action_by, action_type, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            hist_id, comm_id, data.get("quotation_id", ""), int(data.get("quotation_revision") or 0),
            data.get("booking_id", ""), data.get("vendor_id", ""), data.get("vendor_name", ""),
            sid, data.get("message_type", "Availability Enquiry"), data.get("message_content", ""),
            data.get("whatsapp_number", ""), now_str, data.get("generated_by", "Staff"),
            "Generated", "", None, data.get("remarks", ""),
            data.get("generated_by", "Staff"), "Generated", now_str
        ))

    conn.commit()
    conn.close()
    return comm_id


def mark_vendor_communication_sent(comm_id, user_name="Staff", channel_note="Marked Sent via WhatsApp"):
    """Explicitly marks a communication as Sent (never triggered automatically just by opening link)."""
    conn = get_connection()
    c = conn.cursor()
    row = c.execute("SELECT * FROM vendor_communications WHERE comm_id = ?", (comm_id,)).fetchone()
    if not row:
        conn.close()
        return False, "Communication record not found."
    rec = dict(row)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        UPDATE vendor_communications
        SET sent_status = 'Sent', sent_at = ?, updated_at = ?
        WHERE comm_id = ?
    """, (now_str, now_str, comm_id))

    sids = []
    try:
        sids = json.loads(rec.get("service_ids_json") or "[]")
    except Exception:
        sids = []

    msg_type = rec.get("message_type", "")
    auto_status_map = {
        "Availability Enquiry": "Availability Requested",
        "Booking Confirmation": "Booking Confirmation Sent",
        "Rate Negotiation": "Negotiation Pending",
        "Reconfirmation Reminder": "Reconfirmation Due"
    }
    target_svc_status = auto_status_map.get(msg_type)

    for sid in (sids or ["ALL"]):
        hist_id = f"VCH-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
        c.execute("""
            INSERT INTO vendor_communication_history (
                history_id, comm_id, quotation_id, quotation_revision, booking_id,
                vendor_id, vendor_name, service_id, message_type, message_content,
                whatsapp_number, generated_date, generated_by, sent_status,
                vendor_reply, reply_date, remarks, action_by, action_type, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            hist_id, comm_id, rec["quotation_id"], rec["quotation_revision"], rec.get("booking_id", ""),
            rec.get("vendor_id", ""), rec.get("vendor_name", ""), sid, msg_type, rec["message_content"],
            rec.get("whatsapp_number", ""), rec["generated_date"], rec.get("generated_by", ""),
            "Sent", rec.get("vendor_reply", ""), rec.get("reply_date"), channel_note,
            user_name, "Marked Sent", now_str
        ))

    conn.commit()
    conn.close()

    if target_svc_status:
        for sid in sids:
            update_vendor_service_status(rec["quotation_id"], sid, target_svc_status, user_name=user_name, notes=f"Comm {comm_id} marked Sent")

    return True, f"Communication {comm_id} marked as Sent."


def record_vendor_communication_reply(comm_id, reply_text, new_service_status=None, user_name="Staff", remarks=""):
    """Records a vendor's reply, appends immutable history entry, and optionally updates service status."""
    conn = get_connection()
    c = conn.cursor()
    row = c.execute("SELECT * FROM vendor_communications WHERE comm_id = ?", (comm_id,)).fetchone()
    if not row:
        conn.close()
        return False, "Communication record not found."
    rec = dict(row)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        UPDATE vendor_communications
        SET vendor_reply = ?, reply_date = ?, remarks = ?, sent_status = 'Replied', updated_at = ?
        WHERE comm_id = ?
    """, (reply_text.strip(), now_str, remarks.strip() or rec.get("remarks", ""), now_str, comm_id))

    sids = []
    try:
        sids = json.loads(rec.get("service_ids_json") or "[]")
    except Exception:
        sids = []

    for sid in (sids or ["ALL"]):
        hist_id = f"VCH-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(2).upper()}"
        c.execute("""
            INSERT INTO vendor_communication_history (
                history_id, comm_id, quotation_id, quotation_revision, booking_id,
                vendor_id, vendor_name, service_id, message_type, message_content,
                whatsapp_number, generated_date, generated_by, sent_status,
                vendor_reply, reply_date, remarks, action_by, action_type, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            hist_id, comm_id, rec["quotation_id"], rec["quotation_revision"], rec.get("booking_id", ""),
            rec.get("vendor_id", ""), rec.get("vendor_name", ""), sid, rec["message_type"], rec["message_content"],
            rec.get("whatsapp_number", ""), rec["generated_date"], rec.get("generated_by", ""),
            "Replied", reply_text.strip(), now_str, remarks.strip(),
            user_name, "Vendor Reply Recorded", now_str
        ))

    conn.commit()
    conn.close()

    if new_service_status and new_service_status in VENDOR_COMM_STATUSES:
        for sid in sids:
            update_vendor_service_status(rec["quotation_id"], sid, new_service_status, user_name=user_name, notes=f"Vendor reply recorded on {comm_id}")

    return True, f"Vendor reply recorded for {comm_id}."


def get_vendor_communications(quotation_id=None, booking_id=None, vendor_id=None, limit=200):
    conn = get_connection()
    c = conn.cursor()
    q = "SELECT * FROM vendor_communications WHERE 1=1"
    params = []
    if quotation_id:
        q += " AND quotation_id = ?"
        params.append(quotation_id)
    if booking_id:
        q += " AND booking_id = ?"
        params.append(booking_id)
    if vendor_id:
        q += " AND vendor_id = ?"
        params.append(vendor_id)
    q += " ORDER BY generated_date DESC LIMIT ?"
    params.append(limit)
    rows = [dict(r) for r in c.execute(q, params).fetchall()]
    conn.close()
    for r in rows:
        try:
            r["service_ids"] = json.loads(r.get("service_ids_json") or "[]")
        except Exception:
            r["service_ids"] = []
    return rows


def get_vendor_communication_history(quotation_id=None, booking_id=None, vendor_id=None, limit=300):
    conn = get_connection()
    c = conn.cursor()
    q = "SELECT * FROM vendor_communication_history WHERE 1=1"
    params = []
    if quotation_id:
        q += " AND quotation_id = ?"
        params.append(quotation_id)
    if booking_id:
        q += " AND booking_id = ?"
        params.append(booking_id)
    if vendor_id:
        q += " AND vendor_id = ?"
        params.append(vendor_id)
    q += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    rows = [dict(r) for r in c.execute(q, params).fetchall()]
    conn.close()
    return rows


def sync_vendor_reconfirmation_reminders(duty_sheet_id=None):
    """
    Synchronizes dual reconfirmation reminder schedules (1st reminder = 5 days before,
    2nd reminder = 4 days before if still pending) in vendor_reconfirmation_reminders.
    Cancelled services are marked Cancelled and never generate reminders.
    """
    settings = get_settings()
    try:
        first_days = int(settings.get("REMINDER_DAYS_BEFORE", 5) or 5)
    except Exception:
        first_days = 5
    try:
        second_days = int(settings.get("REMINDER_SECOND_DAYS_BEFORE", 4) or 4)
    except Exception:
        second_days = 4
    if second_days >= first_days:
        second_days = max(1, first_days - 1)

    conn = get_connection()
    c = conn.cursor()
    if duty_sheet_id:
        ds_list = [dict(r) for r in c.execute("SELECT * FROM vendor_duty_sheets WHERE duty_sheet_id = ?", (duty_sheet_id,)).fetchall()]
    else:
        ds_list = [dict(r) for r in c.execute("SELECT * FROM vendor_duty_sheets").fetchall()]

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for ds in ds_list:
        ds_id = ds["duty_sheet_id"]
        s_date = ds.get("travel_date")
        if not s_date:
            continue
        r1 = calculate_reminder_date(s_date, first_days)
        r2 = calculate_reminder_date(s_date, second_days)
        b_stat = ds.get("booking_status", "Confirmed")
        v_stat = ds.get("vendor_confirmation_status", "Not Contacted")

        if b_stat == "Cancelled":
            sched_status = "Cancelled"
        elif b_stat in ("Completed", "Reconfirmed") or v_stat == "Reconfirmed":
            sched_status = "Reconfirmed"
        else:
            sched_status = "Pending"

        existing = c.execute("SELECT * FROM vendor_reconfirmation_reminders WHERE duty_sheet_id = ?", (ds_id,)).fetchone()
        if existing:
            keep_status = sched_status if sched_status in ("Cancelled", "Reconfirmed") else existing["status"]
            if keep_status in ("Cancelled", "Reconfirmed") and sched_status == "Pending":
                keep_status = "Pending"
            c.execute("""
                UPDATE vendor_reconfirmation_reminders
                SET service_date = ?, first_reminder_date = ?, second_reminder_date = ?,
                    vendor_id = ?, vendor_name = ?, status = ?, updated_at = ?
                WHERE duty_sheet_id = ?
            """, (s_date, r1, r2, ds.get("vendor_id", ""), ds.get("vendor_name", ""), keep_status, now_str, ds_id))
        else:
            sched_id = f"VRS-{ds_id}"
            c.execute("""
                INSERT INTO vendor_reconfirmation_reminders (
                    reminder_schedule_id, duty_sheet_id, booking_id, quotation_id, service_id,
                    vendor_id, vendor_name, service_date, first_reminder_date, second_reminder_date,
                    first_sent_at, second_sent_at, status, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                sched_id, ds_id, ds.get("booking_id", ""), ds.get("quotation_id", ""),
                ds.get("service_id", ""), ds.get("vendor_id", ""), ds.get("vendor_name", ""),
                s_date, r1, r2, None, None, sched_status, now_str
            ))

    conn.commit()
    conn.close()
    return True


def get_vendor_reconfirmation_reminders(quotation_id=None, booking_id=None):
    sync_vendor_reconfirmation_reminders()
    conn = get_connection()
    c = conn.cursor()
    q = "SELECT * FROM vendor_reconfirmation_reminders WHERE 1=1"
    params = []
    if quotation_id:
        q += " AND quotation_id = ?"
        params.append(quotation_id)
    if booking_id:
        q += " AND booking_id = ?"
        params.append(booking_id)
    q += " ORDER BY service_date ASC"
    rows = [dict(r) for r in c.execute(q, params).fetchall()]
    conn.close()
    return rows


def compare_quotation_revisions_for_vendor_impact(old_qid, new_qid):
    """
    Compares two quotation revisions (e.g., R0 vs R1) to identify all vendor-impacting changes:
      - Travel / service dates
      - Passenger quantities (Adults / Children / Infants)
      - Hotels, Transfers, Sightseeing, Vehicle Types, Vendor Costs
    Flags any already-confirmed vendor bookings that require revised communication & reconfirmation
    without silently overwriting confirmed bookings.
    """
    q_old = get_quotation_by_id(old_qid)
    q_new = get_quotation_by_id(new_qid)
    if not q_old or not q_new:
        return {"has_changes": False, "changes": [], "affected_confirmed_bookings": []}

    p_old = (q_old.get("details") or {}).get("payload") or {}
    p_new = (q_new.get("details") or {}).get("payload") or {}
    changes = []

    if q_old.get("travel_start_date") != q_new.get("travel_start_date") or q_old.get("return_date") != q_new.get("return_date"):
        changes.append({
            "category": "Travel Dates",
            "old": f"{q_old.get('travel_start_date')} to {q_old.get('return_date')}",
            "new": f"{q_new.get('travel_start_date')} to {q_new.get('return_date')}"
        })

    old_pax = f"{q_old.get('adults',0)}A/{q_old.get('children',0)}C/{q_old.get('infants',0)}I"
    new_pax = f"{q_new.get('adults',0)}A/{q_new.get('children',0)}C/{q_new.get('infants',0)}I"
    if old_pax != new_pax:
        changes.append({"category": "Passenger Quantities", "old": old_pax, "new": new_pax})

    # Hotels comparison
    old_h = [(h.get("hotel_name"), str(h.get("check_in")), str(h.get("check_out")), h.get("rooms"), h.get("rate")) for h in p_old.get("hotels", [])]
    new_h = [(h.get("hotel_name"), str(h.get("check_in")), str(h.get("check_out")), h.get("rooms"), h.get("rate")) for h in p_new.get("hotels", [])]
    if old_h != new_h:
        changes.append({"category": "Hotels / Room / Cost", "old": f"{len(old_h)} hotel(s)", "new": f"{len(new_h)} hotel(s) (modified)"})

    # Transfers & Vehicle Types comparison
    old_t = [(t.get("route"), str(t.get("date")), t.get("vehicle_type"), t.get("vehicles_required"), t.get("rate")) for t in p_old.get("transfers", [])]
    new_t = [(t.get("route"), str(t.get("date")), t.get("vehicle_type"), t.get("vehicles_required"), t.get("rate")) for t in p_new.get("transfers", [])]
    if old_t != new_t:
        changes.append({"category": "Transfers / Vehicle Type / Cost", "old": f"{len(old_t)} transfer(s)", "new": f"{len(new_t)} transfer(s) (modified)"})

    # Sightseeing comparison
    old_s = [(s.get("attraction_name"), str(s.get("activity_date") or s.get("date")), s.get("start_time"), s.get("pricing_basis") or s.get("rate_basis"), s.get("vehicle_type")) for s in p_old.get("sightseeing", [])]
    new_s = [(s.get("attraction_name"), str(s.get("activity_date") or s.get("date")), s.get("start_time"), s.get("pricing_basis") or s.get("rate_basis"), s.get("vehicle_type")) for s in p_new.get("sightseeing", [])]
    if old_s != new_s:
        changes.append({"category": "Sightseeing / Dates / Vehicle", "old": f"{len(old_s)} tour(s)", "new": f"{len(new_s)} tour(s) (modified)"})

    # Check if old revision already has confirmed vendor bookings / duty sheets
    conn = get_connection()
    c = conn.cursor()
    confirmed_ds = [dict(r) for r in c.execute("""
        SELECT duty_sheet_id, booking_id, service_id, service_category, activity_attraction, vendor_name, travel_date, vendor_confirmation_status
        FROM vendor_duty_sheets
        WHERE quotation_id = ? AND booking_status NOT IN ('Cancelled')
    """, (old_qid,)).fetchall()]
    confirmed_qvs = [dict(r) for r in c.execute("""
        SELECT service_id, service_name, vendor_name, comm_status
        FROM quotation_vendor_services
        WHERE quotation_id = ? AND (is_booking_confirmed = 1 OR comm_status IN ('Booking Confirmation Sent', 'Vendor Confirmed', 'Reconfirmed'))
    """, (old_qid,)).fetchall()]
    conn.close()

    return {
        "has_changes": len(changes) > 0,
        "old_quotation_id": old_qid,
        "new_quotation_id": new_qid,
        "changes": changes,
        "affected_confirmed_bookings": confirmed_ds,
        "affected_confirmed_services": confirmed_qvs,
        "requires_reconfirmation": bool(changes) and (bool(confirmed_ds) or bool(confirmed_qvs))
    }


# Auto-initialize database on import
init_db()
