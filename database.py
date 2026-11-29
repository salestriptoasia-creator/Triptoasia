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
import secrets
from datetime import datetime, date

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

    # Ensure schema migrations on existing database
    existing_quote_cols = [r[1] for r in c.execute("PRAGMA table_info(quotations)").fetchall()]
    for col, ctype in [
        ("is_deleted", "INTEGER DEFAULT 0"),
        ("deleted_at", "TEXT"),
        ("deleted_by", "TEXT"),
        ("modified_at", "TEXT"),
        ("modified_by", "TEXT"),
        ("parent_quote_id", "TEXT"),
        ("version_notes", "TEXT")
    ]:
        if col not in existing_quote_cols:
            try:
                c.execute(f"ALTER TABLE quotations ADD COLUMN {col} {ctype}")
            except Exception:
                pass
                
    # Ensure vehicle_name in transfer_rate_master & sightseeing_rate_master
    existing_trf_cols = [r[1] for r in c.execute("PRAGMA table_info(transfer_rate_master)").fetchall()]
    if "vehicle_name" not in existing_trf_cols:
        try:
            c.execute("ALTER TABLE transfer_rate_master ADD COLUMN vehicle_name TEXT")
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

    existing_sgt_cols = [r[1] for r in c.execute("PRAGMA table_info(sightseeing_rate_master)").fetchall()]
    if "vehicle_name" not in existing_sgt_cols:
        try:
            c.execute("ALTER TABLE sightseeing_rate_master ADD COLUMN vehicle_name TEXT")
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
    params.append(limit)
    
    c.execute(query, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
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

# Auto-initialize database on import
init_db()
