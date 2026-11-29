# 🌴 TriptoAsia DMC • Management & Quotation System

Enterprise Inbound Destination Management Company (DMC) operating platform for Thailand tourism, B2B partner agent quotations, intelligent room & vehicle allocation, master rate sheets, PDF proposal generation, and multi-version revision control.

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](http://localhost:6501)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: Proprietary](https://img.shields.io/badge/license-Proprietary-red.svg)]()

---

## 🚀 Key Modules & Capabilities

1. **Intelligent Quotation Builder**:
   - Travel dates & Pax composition synchronization (Adults, Children, Infants).
   - Dynamic hotel room allocation based on occupancy restrictions.
   - Ground transportation fleet optimization based on seating capacity (Sedan, SUV, Innova, Van, Mini Bus, Coach).
   - Sightseeing attractions ticket pricing (Per Person vs Per Vehicle).
   - Automated day-wise itinerary generation with manual customization.
   - Dual-office entity snapshot (Bangkok, Thailand & Rajkot, India).

2. **Quotation Records & Version Control**:
   - Multi-level revision numbering (`QTN-2026-00003-R0` -> `R1` -> `R2`).
   - In-place editing and quotation preservation.
   - Safe soft-delete with administrator restore capabilities.
   - Side-by-side revision comparison matrix.
   - High-resolution PDF generation with company snapshot and terms.

3. **Master Sheets & Catalogs (CRUD)**:
   - `01_DESTINATION_MASTER`: City gateways & airport codes.
   - `02_SUPPLIER_MASTER`: Supplier contacts & payment terms.
   - `03_VEHICLE_MASTER`: Fleet models, seating & luggage capacities.
   - `04_HOTEL_RATE_MASTER`: Contract rates, room categories & meal plans.
   - `05_TRANSFER_RATE_MASTER`: Vehicle routes with linked vehicle models.
   - `06_SIGHTSEEING_RATE_MASTER`: Attraction admissions & private charters.
   - `07_GUIDE_RATE_MASTER`: Language-specific tour guide rates.
   - `08_EXTRA_SERVICE_MASTER`: Add-on services.
   - `09_INTERNAL_AUDIT_LOG`: Immutable audit trail.
   - `10_AGENT_MARKUP_MASTER`: B2B partner commission tiers.
   - `11_LEAD_PASSENGER_MASTER`: Direct client profiles.
   - 1-Click Excel export (`.xlsx`) and bulk CSV import.

4. **Developer Tools & GitHub Sync**:
   - One-Click Project ZIP Export with file structure preview and sensitive file exclusion.
   - Git Data API integration for atomic multi-file commits directly to GitHub (`salestriptoasia-creator/Triptoasia`).
   - Visual change detection (New, Modified, Unchanged, Deleted files).
   - Sync history & audit trail.

---

## 🛠️ Installation & Quick Start

### Windows (1-Click Run)
Double-click `run_app.bat` or `streamlite.bat`.

### Manual Setup
```bash
# 1. Clone repository
git clone https://github.com/salestriptoasia-creator/Triptoasia.git
cd Triptoasia

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run Streamlit Application
streamlit run app.py --server.port 6501
```

Access application at: `http://localhost:6501`

---

## 📁 Project Architecture

```
Triptoasia/
├── app.py                      # Main entrypoint & sidebar navigation
├── database.py                 # SQLite database schema, migrations & CRUD
├── models.py                   # Quotation calculations, fleet allocation & itinerary
├── pdf_generator.py            # PDF document generator
├── whatsapp_builder.py         # WhatsApp proposal formatter
├── github_sync_engine.py       # GitHub REST/Git Data API sync & ZIP generator
├── requirements.txt            # Python dependencies
├── run_app.bat                 # Windows quick launcher
├── .gitignore                  # Git ignore rules
├── .streamlit/
│   ├── config.toml             # Streamlit theme & server configuration
│   └── secrets.toml.example    # Configuration template
├── assets/
│   └── logo.png                # Official brand logo
├── docs/
│   ├── DATABASE_SCHEMA.md      # Full database schema specification
│   ├── INSTALLATION_GUIDE.md   # Deployment instructions
│   └── DEPLOYMENT_GUIDE.md     # Multi-platform production deployment guide
└── views/
    ├── dashboard.py            # Executive KPI & revenue dashboard
    ├── quotation_builder.py    # Quotation builder & master creation
    ├── quotations_history.py   # Quotation records & version control
    ├── master_manager.py       # 10 Master Sheets CRUD & Excel export
    ├── settings.py             # Dual-office entity profiles & banking
    └── github_sync.py          # Project export & GitHub synchronization
```

---

## 🔒 Security & Privacy

- All sensitive files (`.env`, `secrets.toml`, `*.db`, session files) are excluded from Git commits and ZIP archives.
- GitHub access tokens are held in session memory or Streamlit secrets and are never stored in the database or logs.

---

© 2026 TriptoAsia DMC Co., Ltd. • Bangkok, Thailand & Rajkot, India.
