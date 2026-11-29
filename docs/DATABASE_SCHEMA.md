# TRIPTOASIA DMC - DATABASE SCHEMA & DICTIONARY
**Version:** 1.0 (Phase 1 & Phase 2)  
**Platform:** Google Sheets & Google Apps Script  
**Target Operations:** Thailand Destination Management Company (B2B Only)

---

## 1. Overview & Architecture

The TriptoAsia DMC database is constructed in a single central Google Spreadsheet with strict relational modeling principles:
- **No row number references:** Every business entity is identified by an immutable unique ID.
- **Concurrency Protection:** ID generation and state transitions are guarded by `LockService` to prevent duplicates across multiple staff users.
- **Relational Integrity:** Child line items (`QUOTATION_ITEMS`) link back to parent header records (`QUOTATION_HISTORY`) via `Quotation ID`.
- **Append-only & Audit:** Historical revisions (`-R1`, `-R2`) are retained; previous quotes are never overwritten. Every mutation is logged in `AUDIT_LOG`.

---

## 2. Sheet Specifications

### A. `SETTINGS`
System configuration parameters, company profile, exchange rates, and business rules.

| Col # | Field Name | Type | Sample / Value | Description |
|---|---|---|---|---|
| A | Setting Category | String | `Financial` | Grouping category |
| B | Parameter Key | String | `EXCHANGE_RATE_THB_INR` | Unique key |
| C | Parameter Value | Any | `2.45` | Value used by script engine |
| D | Description / Notes | String | `1 THB in INR` | Operational description |

---

### B. `AGENT_MASTER`
Master database of B2B travel agents, tour operators, credit limits, and negotiated markups.

| Col # | Field Name | Type | Format / Validation | Description |
|---|---|---|---|---|
| A | Agent ID | String | `AGT00001` (Unique) | Primary Key |
| B | Company Name | String | Text | Travel agency corporate name |
| C | Contact Person | String | Text | Lead travel consultant or director |
| D | Country | String | Text (e.g. `India`) | Operating country |
| E | City | String | Text (e.g. `New Delhi`) | Base city |
| F | Address | String | Text | Full office address |
| G | Mobile | String | `+91 98111...` | Primary telephone |
| H | WhatsApp | String | `+91 98111...` | Operations WhatsApp |
| I | Email | String | Email | Booking communications email |
| J | Tax / GST No | String | Tax ID | GST or VAT identification number |
| K | Default Currency | String | `THB` / `INR` | Preferred quotation currency |
| L | Default Markup % | Number | `20.00` | Auto-populates in Quotation Builder |
| M | Fixed Markup | Number | `0.00` | Optional fixed profit markup |
| N | Credit Limit | Currency | `500,000.00` | Approved credit limit |
| O | Payment Terms | String | `Advance` / `Credit 7D` | Payment agreement terms |
| P | Active Status | Dropdown | `Active` / `Inactive` | Operational status |
| Q | Remarks | String | Text | Strategic agent notes |

---

### C. `HOTEL_MASTER`
Thailand contracted hotel rates, room categories, meal plans, and supplier linkages.

| Col # | Field Name | Type | Formula / Logic | Description |
|---|---|---|---|---|
| A | Hotel ID | String | `HTL00001` | Unique Hotel Identifier |
| B | Hotel Name | String | Text | E.g. `Holiday Inn Pattaya` |
| C | Destination | String | Text | E.g. `Bangkok`, `Pattaya`, `Phuket` |
| D | Area | String | Text | E.g. `Beach Road`, `Pratunam` |
| E | Star Category | String | `3-Star` / `4-Star` / `5-Star` | Quality rating |
| F | Room Category | String | Text | E.g. `Deluxe Ocean View` |
| G | Meal Plan | String | `RO`, `BB`, `HB`, `FB` | Bed & Breakfast, Room Only, etc. |
| H | Check-In Time | String | `14:00` | Official check-in |
| I | Check-Out Time | String | `12:00` | Official check-out |
| J | Contract Rate | Currency | Number (THB) | Net contracted rate per room/night |
| K | Currency | String | `THB` | Contract currency |
| L | Supplier | String | Text | Supplier / Bedbank provider |
| M | Valid From | Date | `YYYY-MM-DD` | Season start |
| N | Valid To | Date | `YYYY-MM-DD` | Season end |
| O | Status | Dropdown | `Active` / `Inactive` | Contract status |
| P | Remarks | String | Text | Extra notes / Peak surcharges |

> **Cost Formula:**  
> $\text{Hotel Cost} = \text{Rooms} \times \text{Nights} \times \text{Contract Rate}$

---

### D. `TRANSFER_MASTER`
Ground transportation rates for airports, intercity routes, and pier transfers.

| Col # | Field Name | Type | Rule / Logic | Description |
|---|---|---|---|---|
| A | Transfer ID | String | `TRF00001` | Unique Transfer Identifier |
| B | Destination | String | Text | Operating zone |
| C | Pickup Location | String | Text | E.g. `BKK Airport` |
| D | Drop Location | String | Text | E.g. `Pattaya Hotel` |
| E | Transfer Type | String | `Airport`, `Intercity`, `Local` | Route category |
| F | Service Type | Dropdown | `SIC` or `Private` | Service tier |
| G | Vehicle Type | String | `Coach`, `Toyota Commuter Van`, `Sedan` | Vehicle classification |
| H | Capacity | Number | E.g. `10` | Maximum passengers per vehicle |
| I | Rate Basis | Dropdown | `Per Person` or `Per Vehicle` | Dynamic pricing basis |
| J | Rate (THB) | Currency | Number (THB) | Tariff rate |
| K | Currency | String | `THB` | Currency |
| L | Supplier | String | Text | Transport fleet partner |
| M | Valid From | Date | `YYYY-MM-DD` | Contract start |
| N | Valid To | Date | `YYYY-MM-DD` | Contract end |
| O | Status | Dropdown | `Active` / `Inactive` | Operational status |

> **Critical Business Logic:**
> - **SIC:** Rate Basis = `Per Person`. Cost = $\text{Passengers} \times \text{Per-Person Rate}$
> - **Private:** Rate Basis = `Per Vehicle`. Cost = $\text{Vehicles} \times \text{Per-Vehicle Rate}$  
> *(Passengers never multiply private vehicle tariffs).*

---

### E. `SIGHTSEEING_MASTER`
Ticket-only admission rates for major Thailand attractions and excursions.

| Col # | Field Name | Type | Logic / Validation | Description |
|---|---|---|---|---|
| A | Sightseeing ID | String | `SGT00001` | Unique Attraction Identifier |
| B | Destination | String | Text | E.g. `Bangkok`, `Pattaya` |
| C | Attraction Name | String | Text | E.g. `Coral Island Speedboat Tour` |
| D | Ticket Category | String | `Standard`, `Premium`, `VIP` | Seat / Ticket tier |
| E | Adult Rate | Currency | Number (THB) | Net adult ticket tariff |
| F | Child Rate | Currency | Number (THB) | Net child ticket tariff |
| G | Infant Rate | Currency | Number (THB) | Net infant ticket tariff (typically 0) |
| H | Supplier | String | Text | Attraction concessionaire |
| I | Currency | String | `THB` | Currency |
| J | Valid From | Date | `YYYY-MM-DD` | Contract validity |
| K | Inclusions | String | Text | What is included in the ticket |
| L | Exclusions | String | Text | Excluded activities / personal costs |
| M | Status | Dropdown | `Active` / `Inactive` | Status |

> **Critical Business Logic:**  
> Master rates represent **ticket-only admission**. Ground transfers must always be selected separately via Transfer Master to avoid double counting or hidden costs.  
> $\text{Sightseeing Cost} = (\text{Adults} \times \text{Adult Rate}) + (\text{Children} \times \text{Child Rate}) + (\text{Infants} \times \text{Infant Rate})$

---

### F. `SUPPLIER_MASTER`
DMC suppliers, transport fleets, bed banks, and tour operators.

| Col # | Field Name | Type | Description |
|---|---|---|---|
| A | Supplier ID | String | Primary Key (`SUP00001`) |
| B | Supplier Name | String | E.g. `Siam Hotel Beds` |
| C | Destination | String | Operational region |
| D | Service Type | String | `Hotels`, `Transfers`, `Attractions` |
| E | Contact Person | String | Representative name |
| F | Mobile | String | Contact phone |
| G | Email | String | Operations email |
| H | Address | String | Head office address |
| I | Currency | String | Contract settlement currency (`THB`) |
| J | Payment Terms | String | Settlement terms (e.g. `Credit 15 Days`) |
| K | Bank Details | String | Remittance bank, account number, SWIFT |
| L | Opening Payable | Currency | Opening payable balance |
| M | Status | Dropdown | `Active` / `Inactive` |

---

### G. `CUSTOMER_MASTER`
Passenger and group lead contact profiles.

| Col # | Field Name | Type | Description |
|---|---|---|---|
| A | Customer ID | String | `CST00001` |
| B | Lead Name | String | Lead traveler full name |
| C | Nationality | String | Country of citizenship |
| D | Mobile | String | International mobile / WhatsApp |
| E | Email | String | Guest email |
| F | Passport No | String | Passport identification number |
| G | Adult Count | Number | Adults in party |
| H | Child Count | Number | Children in party |
| I | Infant Count | Number | Infants in party |
| J | Special Requirements | String | Dietary (Jain/Veg), wheelchair, cot, etc. |
| K | Remarks | String | Additional notes |

---

### H. `QUOTATION_HISTORY`
Permanent audit and operational header record of every quotation and revision.

| Col # | Field Name | Type | Description |
|---|---|---|---|
| A | Quotation ID | String | E.g. `QTN-2026-00001-R1` (Primary Key) |
| B | Base Quotation No | String | E.g. `QTN-2026-00001` (Groups revisions) |
| C | Revision | String | `R1`, `R2`, `R3` |
| D | Quotation Date | Date | Date generated (`YYYY-MM-DD`) |
| E | Agent ID | String | Foreign key to `AGENT_MASTER` |
| F | Agent Name | String | Agent company name |
| G | Client Name | String | Guest / Group leader name |
| H | Destination | String | Tour destination |
| I | Start Date | Date | Travel commencement date |
| J | Return Date | Date | Travel conclusion date |
| K | Days | Formula/Number | $\text{Return Date} - \text{Start Date} + 1$ |
| L | Nights | Formula/Number | $\text{Return Date} - \text{Start Date}$ |
| M | Adults | Number | Number of adult travelers |
| N | Children | Number | Number of child travelers |
| O | Infants | Number | Number of infant travelers |
| P | Currency | String | Selected quotation currency (`THB` / `INR`) |
| Q | Total Hotel | Currency | Total net hotel cost |
| R | Total Transfer | Currency | Total net transfer cost |
| S | Total Sightseeing | Currency | Total net sightseeing ticket cost |
| T | Total Other | Currency | Total miscellaneous cost |
| U | Total Net Cost | Currency | Sum of all net costs |
| V | Markup Type | String | `PERCENTAGE` or `FIXED` |
| W | Markup Value | Number | Markup rate (e.g. `20` or fixed `5,000`) |
| X | Markup Amount | Currency | Calculated markup in quotation currency |
| Y | Selling Price | Currency | Net Cost + Markup (rounded) |
| Z | Cost / Pax | Currency | Net Cost / Paying Guests |
| AA | Selling / Pax | Currency | Selling Price / Paying Guests |
| AB | Status | Dropdown | `Draft`, `Sent`, `Pending`, `Accepted`, `Rejected`, `Expired` |
| AC | PDF URL | URL | Google Drive permanent PDF link |
| AD | Created By | String | User email |
| AE | Created At | Timestamp | Creation timestamp |
| AF | Last Modified By | String | Updating user email |
| AG | Last Modified At | Timestamp | Last update timestamp |
| AH | Remarks | String | Internal / operational remarks |

---

### I. `QUOTATION_ITEMS`
Normalized child line items for hotels, transfers, sightseeing, and miscellaneous services.

| Col # | Field Name | Type | Description |
|---|---|---|---|
| A | Item ID | String | E.g. `QTN-2026-00001-R1-ITM1` |
| B | Quotation ID | String | Foreign key linking to `QUOTATION_HISTORY` |
| C | Item Type | Dropdown | `HOTEL`, `TRANSFER`, `SIGHTSEEING`, `OTHER` |
| D | Start Date | Date | Check-in / Service date |
| E | End Date | Date | Check-out / Service end date |
| F | Service Name | String | Hotel name, transfer route, or attraction |
| G | Category / Class | String | Room category, vehicle type, ticket class |
| H | Meal Plan / Basis | String | Meal plan (`BB`) or rate basis (`Per Pax`, `Per Veh`) |
| I | Units / Qty | String | E.g. `3 Nights, 2 Rooms` or `4 Pax` or `2 Veh` |
| J | Unit Rate | Currency | Unit tariff |
| K | Line Currency | String | Original currency of the service |
| L | Exchange Rate | Number | Conversion rate to base quotation currency |
| M | Net Cost | Currency | Converted net cost in quotation currency |
| N | Destination | String | Location |
| O | Remarks | String | Line remarks |

---

### J. `AUDIT_LOG`
Comprehensive compliance and security journal.

| Col # | Field Name | Type | Description |
|---|---|---|---|
| A | Log ID | String | `AUD-1732770000000` |
| B | Timestamp | Timestamp | Exact date and time |
| C | User Email | String | Active user Google account email |
| D | Action | String | `CREATE_QUOTATION`, `REVISE_QUOTATION`, `GENERATE_PDF` |
| E | Entity Type | String | `QUOTATION`, `AGENT`, `MASTER` |
| F | Entity ID | String | ID of affected record |
| G | Details | String | JSON or string summary of modifications |
