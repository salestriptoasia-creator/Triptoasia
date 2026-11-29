# TRIPTOASIA DMC - INSTALLATION & SETUP GUIDE
**Target System:** Google Sheets & Google Apps Script (100% Serverless & Free)  
**Modules Delivered:** Phase 1 (Foundation & Masters) & Phase 2 (Quotation Engine & PDF Builder)

---

## 1. Quick Start Installation (Under 5 Minutes)

### Step 1: Create a New Google Spreadsheet
1. Open Google Chrome and log in to your Google Workspace / Gmail account.
2. Go to [https://sheets.new](https://sheets.new) or Google Drive and create a new blank Google Sheet.
3. Rename the sheet at the top left to:
   ```
   TriptoAsia DMC Management System
   ```

### Step 2: Open Google Apps Script Editor
1. In your newly created Google Sheet, click the top menu: **Extensions** > **Apps Script**.
2. A new browser tab will open with the Apps Script code editor.
3. Rename the Apps Script project (top left) to:
   ```
   TriptoAsia_DMC_Engine
   ```

### Step 3: Copy Code Files into the Apps Script Project
In the left sidebar under **Files (+)**, create the following script and HTML files by copying the source code from the `src/` directory in this repository:

1. **`Config.gs`** (Script) &larr; Paste contents of `src/Config.gs`
2. **`Utils.gs`** (Script) &larr; Paste contents of `src/Utils.gs`
3. **`Audit.gs`** (Script) &larr; Paste contents of `src/Audit.gs`
4. **`Agents.gs`** (Script) &larr; Paste contents of `src/Agents.gs`
5. **`Hotels.gs`** (Script) &larr; Paste contents of `src/Hotels.gs`
6. **`Transfers.gs`** (Script) &larr; Paste contents of `src/Transfers.gs`
7. **`Sightseeing.gs`** (Script) &larr; Paste contents of `src/Sightseeing.gs`
8. **`Quotations.gs`** (Script) &larr; Paste contents of `src/Quotations.gs`
9. **`Menu.gs`** (Script) &larr; Paste contents of `src/Menu.gs`
10. **`Setup.gs`** (Script) &larr; Paste contents of `src/Setup.gs`
11. **`Tests.gs`** (Script) &larr; Paste contents of `src/Tests.gs`
12. **`QuotationUI.html`** (HTML) &larr; Click **(+)** > **HTML**, name it `QuotationUI`, paste contents of `src/QuotationUI.html`
13. **`QuotationPdfTemplate.html`** (HTML) &larr; Click **(+)** > **HTML**, name it `QuotationPdfTemplate`, paste contents of `src/QuotationPdfTemplate.html`

Click the **Save project** (disk icon) or press `Ctrl + S`.

---

## 2. Initialize the System

### Step 4: Run the One-Click Initializer
1. In the Apps Script toolbar, locate the **Select function** dropdown.
2. Select: **`initializeDMCSystem`**.
3. Click **Run**.
4. **Authorization Flow:**
   - A pop-up will request: *"Authorization Required"*.
   - Click **Review permissions**.
   - Choose your Google account.
   - Click **Advanced** > **Go to TriptoAsia_DMC_Engine (unsafe)** (standard for internal Apps Scripts).
   - Click **Allow**.
5. Switch back to your Google Sheet tab. A confirmation dialog will appear:
   > *"This will setup all master sheets, formatting, schemas, and seed initial Thailand master data. Proceed?"*
   - Click **Yes**.
6. The script will automatically:
   - Create all 8 master sheets with frozen headers, corporate navy styling, and data validation rules.
   - Seed realistic Thailand DMC contracted rates for Bangkok, Pattaya, Phuket, and Krabi.
   - Create the Google Drive folder structure: `TriptoAsia DMC / 01 Quotations / ...`
   - Refresh the Google Sheets custom menu: **`TRIPTOASIA DMC`**.

---

## 3. Daily Operations: Creating Quotations

1. Refresh the spreadsheet.
2. Click the new custom menu: **`TRIPTOASIA DMC`** > **`2. Create New Quotation`**.
3. A modal window appears:
   - **Select Agent:** Auto-populates the partner's agreed markup percentage and preferred currency (THB or INR).
   - **Enter Travel Dates:** Days and nights calculate automatically.
   - **Add Accommodations:** Select or type hotel, rooms, nights, and rate per night.
   - **Add Transfers:** Select SIC (per person) or Private (per vehicle). Quantity and rate basis auto-adjust.
   - **Add Sightseeing:** Enter adult/child ticket counts and rates (ticket-only tariffs).
   - **Financial Policy:** Choose Percentage or Fixed markup, and select rounding policy.
4. **Actions:**
   - **Save Quotation:** Generates a unique concurrency-safe quotation ID (e.g. `QTN-2026-00001-R1`) and records headers and itemized lines in `QUOTATION_HISTORY` and `QUOTATION_ITEMS`.
   - **Save & Generate PDF:** Automatically compiles the branded A4 PDF with company headers, inclusions, exclusions, and remittance bank details, saves it into Google Drive `01 Quotations`, and writes the direct link back into the sheet.
