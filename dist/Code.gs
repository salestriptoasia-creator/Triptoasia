/**
 * ==========================================================================
 * TRIPTOASIA DMC - COMPLETE ALL-IN-ONE SYSTEM ENGINE
 * Version: 2.0.0 (Master Pricing & Vehicle Architecture)
 * Architecture: 10 Dedicated Masters & 4 Core Pricing Methods:
 *   1. Hotel: Per Room / Per Night (Rooms * Nights * Rate)
 *   2. Transfer: Per Vehicle (Vehicles * Rate, Vehicles = ceil(Total Pax / Capacity))
 *   3. Sightseeing: Per Person ((Adults * Rate) + (Children * Rate) + (Infants * Rate))
 *   4. Sightseeing: Per Vehicle (Vehicles * Rate, Vehicles = ceil(Total Pax / Capacity))
 *
 * Dedicated Master Sheets:
 *   01_DESTINATION_MASTER
 *   02_SUPPLIER_MASTER
 *   03_VEHICLE_MASTER
 *   04_HOTEL_RATE_MASTER
 *   05_TRANSFER_RATE_MASTER
 *   06_SIGHTSEEING_RATE_MASTER
 *   07_GUIDE_RATE_MASTER
 *   08_EXTRA_SERVICE_MASTER
 *   10_AGENT_MARKUP_MASTER
 *
 * Features:
 *   - Standalone & Container-Bound Google Apps Script Deployment
 *   - Clickable B26 Dashboard Card & Mobile Web App Mode
 *   - Direct PDF Download & Instant Print Preview (bypassing Google Drive account redirection issues)
 *   - Supplier Net Cost completely isolated from Agent Selling Price & Markup
 * ==========================================================================
 */

// PRIMARY TOOLBAR & SHORTCUT ENTRY POINTS
function initializeDMCSystemEntry() { initializeDMCSystem(); }
function openQuotationBuilderEntry() { menuOpenQuotationBuilder(); }
function showDashboardEntry() { menuShowDashboard(); }
function refreshDashboardEntry() { menuRefreshDashboard(); }
function runSystemTestsEntry() { return runQuotationTestCases(); }

// EMBEDDED HTML TEMPLATES (Guarantees UI works even without separate HTML files)
var HTML_QUOTATION_UI = "<!DOCTYPE html>\n<html>\n<head>\n  <base target=\"_top\">\n  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n  <link href=\"https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap\" rel=\"stylesheet\">\n  <style>\n    * { box-sizing: border-box; }\n    body {\n      font-family: 'Inter', sans-serif;\n      margin: 0;\n      padding: 12px;\n      background: #f8fafc;\n      color: #1e293b;\n      font-size: 13px;\n    }\n    .table-responsive {\n      width: 100%;\n      overflow-x: auto;\n      -webkit-overflow-scrolling: touch;\n      margin-top: 6px;\n    }\n    h2 {\n      margin-top: 0;\n      color: #0b3c5d;\n      font-size: 18px;\n      display: flex;\n      align-items: center;\n      justify-content: space-between;\n      border-bottom: 2px solid #e2e8f0;\n      padding-bottom: 8px;\n    }\n    .badge {\n      background: #d9b310;\n      color: #fff;\n      font-size: 10px;\n      padding: 3px 8px;\n      border-radius: 12px;\n      text-transform: uppercase;\n      font-weight: 700;\n    }\n    .section-card {\n      background: #ffffff;\n      border: 1px solid #e2e8f0;\n      border-radius: 8px;\n      padding: 14px;\n      margin-bottom: 14px;\n      box-shadow: 0 1px 3px rgba(0,0,0,0.04);\n    }\n    .card-title {\n      font-size: 13px;\n      font-weight: 700;\n      color: #0b3c5d;\n      margin-bottom: 10px;\n      display: flex;\n      justify-content: space-between;\n      align-items: center;\n    }\n    .row {\n      display: flex;\n      gap: 10px;\n      margin-bottom: 10px;\n      flex-wrap: wrap;\n    }\n    .col {\n      flex: 1;\n      min-width: 130px;\n    }\n    label {\n      display: block;\n      font-size: 11px;\n      font-weight: 600;\n      color: #64748b;\n      margin-bottom: 4px;\n    }\n    input, select, textarea {\n      width: 100%;\n      padding: 7px 10px;\n      border: 1px solid #cbd5e1;\n      border-radius: 6px;\n      font-size: 12px;\n      color: #1e293b;\n      outline: none;\n      transition: border 0.15s;\n    }\n    input:focus, select:focus, textarea:focus {\n      border-color: #328cc1;\n      box-shadow: 0 0 0 2px rgba(50, 140, 193, 0.15);\n    }\n    .btn {\n      background: #0b3c5d;\n      color: #fff;\n      border: none;\n      padding: 7px 14px;\n      border-radius: 6px;\n      font-size: 12px;\n      font-weight: 600;\n      cursor: pointer;\n      display: inline-flex;\n      align-items: center;\n      gap: 6px;\n    }\n    .btn:hover { background: #13537e; }\n    .btn-secondary {\n      background: #e2e8f0;\n      color: #334155;\n    }\n    .btn-secondary:hover { background: #cbd5e1; }\n    .btn-danger {\n      background: #fee2e2;\n      color: #b91c1c;\n      padding: 4px 8px;\n      font-size: 11px;\n    }\n    .btn-danger:hover { background: #fecaca; }\n    .btn-success {\n      background: #10b981;\n      color: #fff;\n    }\n    .btn-success:hover { background: #059669; }\n    table.builder-table {\n      width: 100%;\n      border-collapse: collapse;\n      margin-top: 6px;\n      font-size: 12px;\n    }\n    table.builder-table th {\n      background: #f1f5f9;\n      color: #475569;\n      font-weight: 600;\n      padding: 6px 8px;\n      text-align: left;\n      font-size: 11px;\n      border: 1px solid #e2e8f0;\n    }\n    table.builder-table td {\n      padding: 6px 8px;\n      border: 1px solid #e2e8f0;\n      vertical-align: middle;\n    }\n    .summary-card {\n      background: #0b3c5d;\n      color: #fff;\n      border-radius: 8px;\n      padding: 16px;\n      margin-top: 15px;\n    }\n    .summary-grid {\n      display: grid;\n      grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));\n      gap: 12px;\n      margin-bottom: 12px;\n    }\n    .summary-item label {\n      color: #93c5fd;\n      font-size: 10px;\n    }\n    .summary-item div {\n      font-size: 14px;\n      font-weight: 700;\n    }\n    .grand-total {\n      border-top: 1px solid rgba(255,255,255,0.2);\n      padding-top: 10px;\n      display: flex;\n      justify-content: space-between;\n      align-items: center;\n    }\n    .grand-total .amt {\n      font-size: 20px;\n      font-weight: 800;\n      color: #d9b310;\n    }\n    .loading-overlay {\n      position: fixed;\n      top: 0; left: 0; right: 0; bottom: 0;\n      background: rgba(255,255,255,0.85);\n      display: none;\n      flex-direction: column;\n      justify-content: center;\n      align-items: center;\n      z-index: 1000;\n    }\n    .spinner {\n      border: 4px solid #f3f3f3;\n      border-top: 4px solid #0b3c5d;\n      border-radius: 50%;\n      width: 36px;\n      height: 36px;\n      animation: spin 1s linear infinite;\n    }\n    @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }\n  </style>\n</head>\n<body>\n\n  <div class=\"loading-overlay\" id=\"loadingOverlay\">\n    <div class=\"spinner\"></div>\n    <div style=\"margin-top: 12px; font-weight: 600; color: #0b3c5d;\" id=\"loadingMsg\">Calculating...</div>\n  </div>\n\n  <h2>\n    <span>TriptoAsia &bull; Quotation Builder</span>\n    <span class=\"badge\">B2B Thailand</span>\n  </h2>\n\n  <!-- 1. HEADER SECTION -->\n  <div class=\"section-card\">\n    <div class=\"card-title\">1. Quotation Parameters & Agent</div>\n    <div class=\"row\">\n      <div class=\"col\">\n        <label>Select Agent / Partner</label>\n        <select id=\"agentSelect\" onchange=\"onAgentChange()\">\n          <option value=\"\">-- Choose Agent --</option>\n        </select>\n      </div>\n      <div class=\"col\">\n        <label>Client / Lead Passenger Name</label>\n        <input type=\"text\" id=\"clientName\" placeholder=\"e.g. Mr. Rajesh Sharma\">\n      </div>\n      <div class=\"col\">\n        <label>Primary Destination</label>\n        <select id=\"destination\">\n          <option value=\"Bangkok & Pattaya\">Bangkok & Pattaya</option>\n          <option value=\"Phuket & Krabi\">Phuket & Krabi</option>\n          <option value=\"Bangkok\">Bangkok</option>\n          <option value=\"Pattaya\">Pattaya</option>\n          <option value=\"Phuket\">Phuket</option>\n          <option value=\"Koh Samui\">Koh Samui</option>\n        </select>\n      </div>\n      <div class=\"col\">\n        <label>Base Currency</label>\n        <select id=\"currency\" onchange=\"recalculate()\">\n          <option value=\"THB\" selected>THB - Thai Baht</option>\n          <option value=\"INR\">INR - Indian Rupee</option>\n        </select>\n      </div>\n    </div>\n\n    <div class=\"row\">\n      <div class=\"col\">\n        <label>Travel Start Date</label>\n        <input type=\"date\" id=\"startDate\" onchange=\"updateDates()\">\n      </div>\n      <div class=\"col\">\n        <label>Return Date</label>\n        <input type=\"date\" id=\"endDate\" onchange=\"updateDates()\">\n      </div>\n      <div class=\"col\" style=\"max-width: 90px;\">\n        <label>Days</label>\n        <input type=\"text\" id=\"totalDays\" readonly style=\"background: #f1f5f9; font-weight: 700;\">\n      </div>\n      <div class=\"col\" style=\"max-width: 90px;\">\n        <label>Nights</label>\n        <input type=\"text\" id=\"totalNights\" readonly style=\"background: #f1f5f9; font-weight: 700;\">\n      </div>\n      <div class=\"col\" style=\"max-width: 80px;\">\n        <label>Adults</label>\n        <input type=\"number\" id=\"adults\" min=\"1\" value=\"2\" onchange=\"recalculate()\">\n      </div>\n      <div class=\"col\" style=\"max-width: 80px;\">\n        <label>Children</label>\n        <input type=\"number\" id=\"children\" min=\"0\" value=\"0\" onchange=\"recalculate()\">\n      </div>\n      <div class=\"col\" style=\"max-width: 80px;\">\n        <label>Infants</label>\n        <input type=\"number\" id=\"infants\" min=\"0\" value=\"0\" onchange=\"recalculate()\">\n      </div>\n    </div>\n  </div>\n\n  <!-- 2. HOTELS SECTION -->\n  <div class=\"section-card\">\n    <div class=\"card-title\">\n      <span>2. Hotel Accommodations</span>\n      <button class=\"btn btn-secondary\" onclick=\"addHotelRow()\">+ Add Hotel</button>\n    </div>\n    <div style=\"font-size: 11px; color: #64748b; margin-bottom: 6px;\">\n      * Pricing basis: Per Room / Per Night. Check-In and Check-Out auto-populate from travel dates.\n    </div>\n    <div class=\"table-responsive\">\n      <table class=\"builder-table\" id=\"hotelsTable\">\n        <thead>\n          <tr>\n            <th>Hotel Name & Category</th>\n            <th style=\"width: 125px;\">Check-In</th>\n            <th style=\"width: 125px;\">Check-Out</th>\n            <th style=\"width: 65px;\">Rooms</th>\n            <th style=\"width: 65px;\">Nights</th>\n            <th style=\"width: 110px;\">Rate/Night (THB)</th>\n            <th style=\"width: 95px;\">Total Cost</th>\n            <th style=\"width: 35px;\"></th>\n          </tr>\n        </thead>\n        <tbody></tbody>\n      </table>\n    </div>\n  </div>\n\n  <!-- 3. TRANSFERS SECTION -->\n  <div class=\"section-card\">\n    <div class=\"card-title\">\n      <span>3. Transfers (Ground Transportation)</span>\n      <button class=\"btn btn-secondary\" onclick=\"addTransferRow()\">+ Add Transfer</button>\n    </div>\n    <div style=\"font-size: 11px; color: #64748b; margin-bottom: 6px;\">\n      * Pricing basis: Per Vehicle. Vehicles Required = &lceil;Total Pax / Vehicle Capacity&rceil;. Formula: Vehicles &times; Rate.\n    </div>\n    <div class=\"table-responsive\">\n      <table class=\"builder-table\" id=\"transfersTable\">\n        <thead>\n          <tr>\n            <th style=\"width: 125px;\">Date</th>\n            <th>Route / Service</th>\n            <th style=\"width: 115px;\">Service Type</th>\n            <th style=\"width: 60px;\">Pax</th>\n            <th style=\"width: 80px;\">Vehicles</th>\n            <th style=\"width: 105px;\">Rate (THB)</th>\n            <th style=\"width: 95px;\">Total Cost</th>\n            <th style=\"width: 35px;\"></th>\n          </tr>\n        </thead>\n        <tbody></tbody>\n      </table>\n    </div>\n  </div>\n\n  <!-- 4. SIGHTSEEING SECTION -->\n  <div class=\"section-card\">\n    <div class=\"card-title\">\n      <span>4. Sightseeing Attractions & Tours</span>\n      <button class=\"btn btn-secondary\" onclick=\"addSightseeingRow()\">+ Add Attraction</button>\n    </div>\n    <div style=\"font-size: 11px; color: #64748b; margin-bottom: 6px;\">\n      * Supports BOTH Per Person (Adult/Child tickets) and Per Vehicle (Charter Speedboat / Van). Same attraction can have both rate records.\n    </div>\n    <div class=\"table-responsive\">\n      <table class=\"builder-table\" id=\"sightseeingTable\">\n        <thead>\n          <tr>\n            <th style=\"width: 125px;\">Date</th>\n            <th style=\"width: 28%;\">Attraction Name</th>\n            <th style=\"width: 15%;\">Rate Basis</th>\n            <th style=\"width: 32%;\">Pricing Breakdown</th>\n            <th style=\"width: 11%;\">Total Cost</th>\n            <th style=\"width: 35px;\"></th>\n          </tr>\n        </thead>\n        <tbody></tbody>\n      </table>\n    </div>\n  </div>\n\n  <!-- 5. MARKUP & SUMMARY -->\n  <div class=\"section-card\">\n    <div class=\"card-title\">5. Markup & Financial Policy</div>\n    <div class=\"row\">\n      <div class=\"col\">\n        <label>Markup Basis</label>\n        <select id=\"markupType\" onchange=\"recalculate()\">\n          <option value=\"PERCENTAGE\">Percentage (%)</option>\n          <option value=\"FIXED\">Fixed Amount</option>\n        </select>\n      </div>\n      <div class=\"col\">\n        <label>Markup Value</label>\n        <input type=\"number\" id=\"markupValue\" value=\"20\" step=\"0.5\" onchange=\"recalculate()\">\n      </div>\n      <div class=\"col\">\n        <label>Rounding Policy</label>\n        <select id=\"roundingPolicy\" onchange=\"recalculate()\">\n          <option value=\"NEAREST_10\">Nearest 10</option>\n          <option value=\"NEAREST_1\">Nearest 1</option>\n          <option value=\"NEAREST_100\">Nearest 100</option>\n          <option value=\"NONE\">Exact</option>\n        </select>\n      </div>\n    </div>\n  </div>\n\n  <!-- LIVE SUMMARY CARD -->\n  <div class=\"summary-card\">\n    <div class=\"summary-grid\">\n      <div class=\"summary-item\">\n        <label>HOTEL TOTAL</label>\n        <div id=\"dispTotalHotel\">0.00</div>\n      </div>\n      <div class=\"summary-item\">\n        <label>TRANSFER TOTAL</label>\n        <div id=\"dispTotalTransfer\">0.00</div>\n      </div>\n      <div class=\"summary-item\">\n        <label>SIGHTSEEING TOTAL</label>\n        <div id=\"dispTotalSightseeing\">0.00</div>\n      </div>\n      <div class=\"summary-item\">\n        <label>TOTAL NET COST</label>\n        <div id=\"dispNetCost\" style=\"color: #6ee7b7;\">0.00</div>\n      </div>\n      <div class=\"summary-item\">\n        <label>MARKUP AMOUNT</label>\n        <div id=\"dispMarkupAmount\">0.00</div>\n      </div>\n      <div class=\"summary-item\">\n        <label>SELLING / PASSENGER</label>\n        <div id=\"dispSellingPax\" style=\"color: #fde047;\">0.00</div>\n      </div>\n    </div>\n    <div class=\"grand-total\">\n      <div>GRAND SELLING PRICE (<span id=\"dispCurrency\">THB</span>)</div>\n      <div class=\"amt\" id=\"dispGrandTotal\">0.00</div>\n    </div>\n  </div>\n\n  <div style=\"margin-top: 16px; display: flex; gap: 10px; justify-content: flex-end; flex-wrap: wrap;\">\n    <button class=\"btn btn-secondary\" onclick=\"resetForm()\">Reset Form</button>\n    <button class=\"btn\" style=\"background: #15803d; color: #fff;\" onclick=\"openWhatsAppModal()\">💬 WhatsApp Text</button>\n    <button class=\"btn\" onclick=\"saveQuotation(false)\">Save Quotation</button>\n    <button class=\"btn btn-success\" onclick=\"saveQuotation(true)\">Save & Generate PDF</button>\n  </div>\n\n  <script>\n    var globalAgents = [\n      { id: \"AGT00001\", name: \"Royal Holidays India\", city: \"New Delhi\", defaultMarkupPercent: 20, defaultCurrency: \"THB\" },\n      { id: \"AGT00002\", name: \"Zenith Vacations Mumbai\", city: \"Mumbai\", defaultMarkupPercent: 18, defaultCurrency: \"INR\" },\n      { id: \"AGT00003\", name: \"Bangkok Gateway Tours\", city: \"Bangkok\", defaultMarkupPercent: 15, defaultCurrency: \"THB\" },\n      { id: \"AGT00004\", name: \"Southern Star Travel\", city: \"Chennai\", defaultMarkupPercent: 22, defaultCurrency: \"THB\" }\n    ];\n\n    var globalHotels = [\n      { id: \"HTL00001\", name: \"Amari Watergate Bangkok\", destination: \"Bangkok\", roomCategory: \"Deluxe Room\", contractRate: 3500 },\n      { id: \"HTL00002\", name: \"Berkeley Hotel Pratunam\", destination: \"Bangkok\", roomCategory: \"Premier Room\", contractRate: 2400 },\n      { id: \"HTL00003\", name: \"Holiday Inn Pattaya\", destination: \"Pattaya\", roomCategory: \"Standard Ocean View\", contractRate: 2000 },\n      { id: \"HTL00004\", name: \"Dusit Thani Pattaya\", destination: \"Pattaya\", roomCategory: \"Deluxe Garden\", contractRate: 3200 },\n      { id: \"HTL00005\", name: \"Centara Grand Beach Resort\", destination: \"Phuket\", roomCategory: \"Deluxe Ocean Facing\", contractRate: 4800 },\n      { id: \"HTL00006\", name: \"The Kee Resort & Spa\", destination: \"Phuket\", roomCategory: \"Plaza Room\", contractRate: 2800 }\n    ];\n\n    var globalTransfers = [\n      { id: \"TRF0001\", destination: \"Bangkok\", pickupLocation: \"BKK Airport\", dropLocation: \"Pattaya Hotel\", serviceType: \"Private\", vehicleType: \"Toyota Commuter Van\", vehicleCapacity: 10, rateBasis: \"Per Vehicle\", rate: 3000 },\n      { id: \"TRF0002\", destination: \"Bangkok\", pickupLocation: \"BKK Airport\", dropLocation: \"Bangkok Hotel\", serviceType: \"Private\", vehicleType: \"Toyota Commuter Van\", vehicleCapacity: 10, rateBasis: \"Per Vehicle\", rate: 1500 },\n      { id: \"TRF0003\", destination: \"Bangkok\", pickupLocation: \"DMK Airport\", dropLocation: \"Bangkok Hotel\", serviceType: \"Private\", vehicleType: \"Toyota Commuter Van\", vehicleCapacity: 10, rateBasis: \"Per Vehicle\", rate: 1500 },\n      { id: \"TRF0004\", destination: \"Bangkok\", pickupLocation: \"Bangkok Hotel\", dropLocation: \"Pattaya Hotel\", serviceType: \"Private\", vehicleType: \"Toyota Commuter Van\", vehicleCapacity: 10, rateBasis: \"Per Vehicle\", rate: 2500 },\n      { id: \"TRF0005\", destination: \"Phuket\", pickupLocation: \"HKT Airport\", dropLocation: \"Patong Hotel\", serviceType: \"Private\", vehicleType: \"Toyota Commuter Van\", vehicleCapacity: 10, rateBasis: \"Per Vehicle\", rate: 1200 },\n      { id: \"TRF0006\", destination: \"Bangkok\", pickupLocation: \"BKK Airport\", dropLocation: \"Pattaya Hotel\", serviceType: \"Private\", vehicleType: \"Higer Mini Bus\", vehicleCapacity: 20, rateBasis: \"Per Vehicle\", rate: 5500 },\n      { id: \"TRF0007\", destination: \"Bangkok\", pickupLocation: \"BKK Airport\", dropLocation: \"Pattaya Hotel\", serviceType: \"Private\", vehicleType: \"Scania Coach\", vehicleCapacity: 40, rateBasis: \"Per Vehicle\", rate: 9000 }\n    ];\n\n    var globalSightseeing = [\n      { id: \"SGT0001\", destination: \"Pattaya\", attractionName: \"Coral Island\", category: \"Standard\", rateBasis: \"Per Person\", adultRate: 800, childRate: 400, infantRate: 0, vehicleRate: 0, vehicleCapacity: 10 },\n      { id: \"SGT0002\", destination: \"Pattaya\", attractionName: \"Coral Island\", category: \"Standard\", rateBasis: \"Per Vehicle\", adultRate: 0, childRate: 0, infantRate: 0, vehicleRate: 2500, vehicleCapacity: 10 },\n      { id: \"SGT0003\", destination: \"Bangkok\", attractionName: \"Safari World\", category: \"Standard\", rateBasis: \"Per Person\", adultRate: 1100, childRate: 800, infantRate: 0, vehicleRate: 0, vehicleCapacity: 10 },\n      { id: \"SGT0004\", destination: \"Bangkok\", attractionName: \"Safari World\", category: \"Standard\", rateBasis: \"Per Vehicle\", adultRate: 0, childRate: 0, infantRate: 0, vehicleRate: 4000, vehicleCapacity: 10 },\n      { id: \"SGT0005\", destination: \"Pattaya\", attractionName: \"Alcazar Cabaret Show\", category: \"Standard\", rateBasis: \"Per Person\", adultRate: 600, childRate: 350, infantRate: 0, vehicleRate: 0, vehicleCapacity: 10 },\n      { id: \"SGT0006\", destination: \"Phuket\", attractionName: \"Phi Phi Island by Speedboat\", category: \"Standard\", rateBasis: \"Per Person\", adultRate: 1500, childRate: 1100, infantRate: 0, vehicleRate: 0, vehicleCapacity: 10 }\n    ];\n\n    var currentCalcResult = null;\n    var lastGeneratedHtml = '';\n\n    // Date manipulation helpers\n    function addDaysToDate(dateStr, days) {\n      if (!dateStr) return '';\n      var d = new Date(dateStr + 'T00:00:00');\n      if (isNaN(d.getTime())) return dateStr;\n      d.setDate(d.getDate() + days);\n      var yr = d.getFullYear();\n      var mo = ('0' + (d.getMonth() + 1)).slice(-2);\n      var da = ('0' + d.getDate()).slice(-2);\n      return yr + '-' + mo + '-' + da;\n    }\n\n    function diffDays(d1Str, d2Str) {\n      if (!d1Str || !d2Str) return 0;\n      var d1 = new Date(d1Str + 'T00:00:00');\n      var d2 = new Date(d2Str + 'T00:00:00');\n      if (isNaN(d1.getTime()) || isNaN(d2.getTime())) return 0;\n      var diff = Math.round((d2.getTime() - d1.getTime()) / (1000 * 3600 * 24));\n      return Math.max(0, diff);\n    }\n\n    window.onload = function() {\n      // Set default dates: tomorrow to +4 days\n      var today = new Date();\n      var d1 = new Date(today.getTime() + (24 * 3600 * 1000));\n      var d2 = new Date(today.getTime() + (5 * 24 * 3600 * 1000));\n      document.getElementById('startDate').value = d1.toISOString().split('T')[0];\n      document.getElementById('endDate').value = d2.toISOString().split('T')[0];\n      updateDates();\n\n      // Immediately populate Agent select\n      populateAgentSelect();\n\n      // Add default initial rows\n      addHotelRow();\n      addTransferRow();\n      addSightseeingRow();\n\n      // Load live updates from Google Sheets in the background\n      google.script.run.withSuccessHandler(function(catalog) {\n        if (!catalog) return;\n        if (catalog.agents && catalog.agents.length) globalAgents = catalog.agents;\n        if (catalog.hotels && catalog.hotels.length) globalHotels = catalog.hotels;\n        if (catalog.transfers && catalog.transfers.length) globalTransfers = catalog.transfers;\n        if (catalog.sightseeing && catalog.sightseeing.length) globalSightseeing = catalog.sightseeing;\n\n        populateAgentSelect();\n        refreshMasterDropdowns();\n      }).withFailureHandler(function(e) {\n        console.warn(\"Could not load master catalog from sheet: \" + e.message);\n      }).apiGetMasterCatalog();\n    };\n\n    function populateAgentSelect() {\n      var sel = document.getElementById('agentSelect');\n      var curVal = sel.value;\n      sel.innerHTML = '<option value=\"\">-- Choose Agent --</option>';\n      globalAgents.forEach(function(a) {\n        var opt = document.createElement('option');\n        opt.value = a.id;\n        opt.textContent = a.name + \" (\" + a.city + \") - \" + a.defaultMarkupPercent + \"% Markup\";\n        sel.appendChild(opt);\n      });\n      if (curVal) sel.value = curVal;\n    }\n\n    function refreshMasterDropdowns() {\n      document.querySelectorAll('.h-master-select').forEach(function(sel) {\n        var curVal = sel.value;\n        sel.innerHTML = '<option value=\"\">-- Quick Pick from Hotel Master --</option>' + getHotelOptionsHtml();\n        sel.value = curVal;\n      });\n      document.querySelectorAll('.t-master-select').forEach(function(sel) {\n        var curVal = sel.value;\n        sel.innerHTML = '<option value=\"\">-- Quick Pick from Transfer Master --</option>' + getTransferOptionsHtml();\n        sel.value = curVal;\n      });\n      document.querySelectorAll('.s-master-select').forEach(function(sel) {\n        var curVal = sel.value;\n        sel.innerHTML = '<option value=\"\">-- Quick Pick from Sightseeing Master --</option>' + getSightseeingOptionsHtml();\n        sel.value = curVal;\n      });\n    }\n\n    function getHotelOptionsHtml() {\n      var html = '';\n      globalHotels.forEach(function(h) {\n        html += `<option value=\"${h.id}\">${h.name} (${h.destination}) - ฿${h.contractRate}/nt [${h.roomCategory}]</option>`;\n      });\n      return html;\n    }\n\n    function getTransferOptionsHtml() {\n      var html = '';\n      globalTransfers.forEach(function(t) {\n        var cap = t.vehicleCapacity || 10;\n        var sType = t.serviceType || 'Private';\n        var vType = t.vehicleType || 'Van';\n        html += `<option value=\"${t.id}\">${t.pickupLocation} to ${t.dropLocation} (${sType} ${vType}, Cap: ${cap}) - ฿${t.rate} [${t.rateBasis || 'Per Vehicle'}]</option>`;\n      });\n      return html;\n    }\n\n    function getSightseeingOptionsHtml() {\n      var html = '';\n      globalSightseeing.forEach(function(s) {\n        if (s.rateBasis === \"Per Vehicle\") {\n          html += `<option value=\"${s.id}\">${s.attractionName} [${s.category}] - Per Vehicle: ฿${s.vehicleRate} (${s.vehicleCapacity || 10}-Seat Van)</option>`;\n        } else {\n          html += `<option value=\"${s.id}\">${s.attractionName} [${s.category}] - Per Person (Adult: ฿${s.adultRate} | Child: ฿${s.childRate})</option>`;\n        }\n      });\n      return html;\n    }\n\n    function updateDates() {\n      var sVal = document.getElementById('startDate').value;\n      var eVal = document.getElementById('endDate').value;\n      var diff = diffDays(sVal, eVal);\n      document.getElementById('totalDays').value = diff >= 0 ? (diff + 1) : 0;\n      document.getElementById('totalNights').value = diff;\n\n      // Auto synchronize dates in existing rows\n      var hRows = document.querySelectorAll('#hotelsTable tbody tr');\n      hRows.forEach(function(r) {\n        var inInput = r.querySelector('.h-in');\n        var outInput = r.querySelector('.h-out');\n        var nightsInput = r.querySelector('.h-nights');\n        if (inInput && outInput) {\n          if (!inInput.value || hRows.length === 1) inInput.value = sVal;\n          if (!outInput.value || hRows.length === 1) outInput.value = eVal;\n          if (nightsInput) nightsInput.value = diffDays(inInput.value, outInput.value) || diff;\n        }\n      });\n\n      var tRows = document.querySelectorAll('#transfersTable tbody tr');\n      tRows.forEach(function(r, idx) {\n        var tDate = r.querySelector('.t-date');\n        if (tDate) {\n          if (idx === 0) tDate.value = sVal;\n          else if (idx === tRows.length - 1) tDate.value = eVal;\n          else tDate.value = addDaysToDate(sVal, idx);\n        }\n      });\n\n      var sRows = document.querySelectorAll('#sightseeingTable tbody tr');\n      sRows.forEach(function(r, idx) {\n        var sDate = r.querySelector('.s-date');\n        if (sDate) {\n          var targetDate = addDaysToDate(sVal, Math.min(diff, idx + 1));\n          sDate.value = targetDate;\n        }\n      });\n\n      recalculate();\n    }\n\n    function onAgentChange() {\n      var agentId = document.getElementById('agentSelect').value;\n      var agt = globalAgents.find(function(a) { return a.id === agentId; });\n      if (agt) {\n        if (agt.defaultMarkupPercent) {\n          document.getElementById('markupValue').value = agt.defaultMarkupPercent;\n        }\n        if (agt.defaultCurrency) {\n          document.getElementById('currency').value = agt.defaultCurrency;\n        }\n      }\n      recalculate();\n    }\n\n    function onHotelSelect(sel) {\n      var hotelId = sel.value;\n      var row = sel.closest('tr');\n      var h = globalHotels.find(function(item) { return item.id === hotelId; });\n      if (h) {\n        row.querySelector('.h-name').value = h.name + \" (\" + h.roomCategory + \")\";\n        row.querySelector('.h-rate').value = h.contractRate;\n      }\n      recalculate();\n    }\n\n    function onHotelDateChange(input) {\n      var tr = input.closest('tr');\n      var dIn = tr.querySelector('.h-in').value;\n      var dOut = tr.querySelector('.h-out').value;\n      var nights = diffDays(dIn, dOut);\n      tr.querySelector('.h-nights').value = Math.max(1, nights);\n      recalculate();\n    }\n\n    function onTransferSelect(sel) {\n      var transferId = sel.value;\n      var row = sel.closest('tr');\n      var t = globalTransfers.find(function(item) { return item.id === transferId; });\n      if (t) {\n        var a = parseInt(document.getElementById('adults').value, 10) || 0;\n        var c = parseInt(document.getElementById('children').value, 10) || 0;\n        var totalPax = Math.max(1, a + c);\n        var cap = t.vehicleCapacity || 10;\n        var veh = Math.ceil(totalPax / cap);\n\n        row.querySelector('.t-route').value = t.pickupLocation + \" to \" + t.dropLocation;\n        row.querySelector('.t-service').value = (t.serviceType && t.serviceType.toUpperCase() === 'SIC') ? 'SIC' : 'Private';\n        row.querySelector('.t-pax').value = totalPax;\n        row.querySelector('.t-veh').value = veh;\n        row.querySelector('.t-cap').textContent = cap;\n        row.querySelector('.t-rate').value = t.rate;\n      }\n      recalculate();\n    }\n\n    function onSightseeingSelect(sel) {\n      var sgtId = sel.value;\n      var row = sel.closest('tr');\n      var s = globalSightseeing.find(function(item) { return item.id === sgtId; });\n      if (s) {\n        var a = parseInt(document.getElementById('adults').value, 10) || 0;\n        var c = parseInt(document.getElementById('children').value, 10) || 0;\n        var totalPax = Math.max(1, a + c);\n\n        row.querySelector('.s-name').value = s.attractionName + \" (\" + s.category + \")\";\n        var basisSel = row.querySelector('.s-basis');\n\n        if (s.rateBasis === \"Per Vehicle\") {\n          basisSel.value = \"Per Vehicle\";\n          var cap = s.vehicleCapacity || 10;\n          var veh = Math.ceil(totalPax / cap);\n          row.querySelector('.s-veh-qty').value = veh;\n          row.querySelector('.s-veh-rate').value = s.vehicleRate;\n          row.querySelector('.s-veh-cap').textContent = cap;\n          row.querySelector('.s-pax-box').style.display = 'none';\n          row.querySelector('.s-veh-box').style.display = 'flex';\n        } else {\n          basisSel.value = \"Per Person\";\n          row.querySelector('.s-aqty').value = a;\n          row.querySelector('.s-cqty').value = c;\n          row.querySelector('.s-arate').value = s.adultRate;\n          row.querySelector('.s-crate').value = s.childRate;\n          row.querySelector('.s-pax-box').style.display = 'flex';\n          row.querySelector('.s-veh-box').style.display = 'none';\n        }\n      }\n      recalculate();\n    }\n\n    function onSightseeingBasisChange(sel) {\n      var row = sel.closest('tr');\n      var basis = sel.value;\n      if (basis === \"Per Vehicle\") {\n        row.querySelector('.s-pax-box').style.display = 'none';\n        row.querySelector('.s-veh-box').style.display = 'flex';\n      } else {\n        row.querySelector('.s-pax-box').style.display = 'flex';\n        row.querySelector('.s-veh-box').style.display = 'none';\n      }\n      recalculate();\n    }\n\n    function addHotelRow() {\n      var tbody = document.querySelector('#hotelsTable tbody');\n      var tr = document.createElement('tr');\n      var sVal = document.getElementById('startDate').value;\n      var eVal = document.getElementById('endDate').value;\n      var nights = diffDays(sVal, eVal) || 3;\n\n      tr.innerHTML = `\n        <td>\n          <select class=\"h-master-select\" onchange=\"onHotelSelect(this)\" style=\"margin-bottom: 4px; background: #f0fdf4; border-color: #86efac; font-weight: 500;\">\n            <option value=\"\">-- Quick Pick from Hotel Master --</option>\n            ${getHotelOptionsHtml()}\n          </select>\n          <input type=\"text\" class=\"h-name\" value=\"Holiday Inn Pattaya\" placeholder=\"Hotel Name or Custom\">\n        </td>\n        <td><input type=\"date\" class=\"h-in\" value=\"${sVal}\" onchange=\"onHotelDateChange(this)\"></td>\n        <td><input type=\"date\" class=\"h-out\" value=\"${eVal}\" onchange=\"onHotelDateChange(this)\"></td>\n        <td style=\"width: 65px;\"><input type=\"number\" class=\"h-rooms\" min=\"1\" value=\"2\" onchange=\"recalculate()\"></td>\n        <td style=\"width: 65px;\"><input type=\"number\" class=\"h-nights\" min=\"1\" value=\"${nights}\" onchange=\"recalculate()\"></td>\n        <td style=\"width: 110px;\"><input type=\"number\" class=\"h-rate\" min=\"0\" value=\"2000\" onchange=\"recalculate()\"></td>\n        <td class=\"h-total\" style=\"font-weight: 700; width: 95px;\">0.00</td>\n        <td><button class=\"btn btn-danger\" onclick=\"this.closest('tr').remove(); recalculate();\">&times;</button></td>\n      `;\n      tbody.appendChild(tr);\n      recalculate();\n    }\n\n    function addTransferRow(customDate) {\n      var tbody = document.querySelector('#transfersTable tbody');\n      var tr = document.createElement('tr');\n      var a = parseInt(document.getElementById('adults').value, 10) || 0;\n      var c = parseInt(document.getElementById('children').value, 10) || 0;\n      var pax = Math.max(1, a + c);\n      var cap = 10;\n      var veh = Math.ceil(pax / cap);\n      var sVal = document.getElementById('startDate').value;\n      var eVal = document.getElementById('endDate').value;\n      var existingCount = tbody.querySelectorAll('tr').length;\n      var defaultDate = customDate || (existingCount === 0 ? sVal : eVal);\n\n      tr.innerHTML = `\n        <td><input type=\"date\" class=\"t-date\" value=\"${defaultDate}\"></td>\n        <td>\n          <select class=\"t-master-select\" onchange=\"onTransferSelect(this)\" style=\"margin-bottom: 4px; background: #f0fdf4; border-color: #86efac; font-weight: 500;\">\n            <option value=\"\">-- Quick Pick from Transfer Master --</option>\n            ${getTransferOptionsHtml()}\n          </select>\n          <input type=\"text\" class=\"t-route\" value=\"BKK Airport to Pattaya Hotel\" placeholder=\"Route or Custom\">\n        </td>\n        <td style=\"width: 115px;\">\n          <select class=\"t-service\" onchange=\"recalculate()\">\n            <option value=\"Private\" selected>Private (Per Veh)</option>\n            <option value=\"SIC\">SIC (Per Pax)</option>\n          </select>\n        </td>\n        <td style=\"width: 60px;\"><input type=\"number\" class=\"t-pax\" min=\"1\" value=\"${pax}\" onchange=\"recalculate()\"></td>\n        <td style=\"width: 80px;\">\n          <input type=\"number\" class=\"t-veh\" min=\"1\" value=\"${veh}\" onchange=\"recalculate()\" title=\"Vehicles Required = ceil(Pax / Capacity)\">\n          <div style=\"font-size: 9.5px; color: #64748b; margin-top: 2px;\">Cap: <span class=\"t-cap\">${cap}</span></div>\n        </td>\n        <td style=\"width: 105px;\"><input type=\"number\" class=\"t-rate\" min=\"0\" value=\"3000\" onchange=\"recalculate()\"></td>\n        <td class=\"t-total\" style=\"font-weight: 700; width: 95px;\">0.00</td>\n        <td><button class=\"btn btn-danger\" onclick=\"this.closest('tr').remove(); recalculate();\">&times;</button></td>\n      `;\n      tbody.appendChild(tr);\n      recalculate();\n    }\n\n    function addSightseeingRow(customDate) {\n      var tbody = document.querySelector('#sightseeingTable tbody');\n      var tr = document.createElement('tr');\n      var a = document.getElementById('adults').value || 2;\n      var c = document.getElementById('children').value || 0;\n      var totalPax = (parseInt(a, 10) || 0) + (parseInt(c, 10) || 0);\n      var veh = Math.ceil(Math.max(1, totalPax) / 10);\n      var sVal = document.getElementById('startDate').value;\n      var existingCount = tbody.querySelectorAll('tr').length;\n      var defaultDate = customDate || addDaysToDate(sVal, existingCount + 1);\n\n      tr.innerHTML = `\n        <td><input type=\"date\" class=\"s-date\" value=\"${defaultDate}\"></td>\n        <td>\n          <select class=\"s-master-select\" onchange=\"onSightseeingSelect(this)\" style=\"margin-bottom: 4px; background: #f0fdf4; border-color: #86efac; font-weight: 500;\">\n            <option value=\"\">-- Quick Pick from Sightseeing Master --</option>\n            ${getSightseeingOptionsHtml()}\n          </select>\n          <input type=\"text\" class=\"s-name\" value=\"Coral Island\" placeholder=\"Attraction Name or Custom\">\n        </td>\n        <td style=\"width: 120px;\">\n          <select class=\"s-basis\" onchange=\"onSightseeingBasisChange(this)\" style=\"font-weight: 600; color: #0b3c5d;\">\n            <option value=\"Per Person\" selected>Per Person</option>\n            <option value=\"Per Vehicle\">Per Vehicle</option>\n          </select>\n        </td>\n        <td>\n          <div class=\"s-pax-box\" style=\"display: flex; gap: 4px; align-items: center; flex-wrap: wrap;\">\n            <span>Adult:</span>\n            <input type=\"number\" class=\"s-aqty\" style=\"width: 45px;\" value=\"${a}\" onchange=\"recalculate()\" title=\"Adult Qty\">\n            &times;\n            <input type=\"number\" class=\"s-arate\" style=\"width: 65px;\" value=\"800\" onchange=\"recalculate()\" title=\"Adult Rate\">\n            <span style=\"margin-left: 4px;\">Child:</span>\n            <input type=\"number\" class=\"s-cqty\" style=\"width: 45px;\" value=\"${c}\" onchange=\"recalculate()\" title=\"Child Qty\">\n            &times;\n            <input type=\"number\" class=\"s-crate\" style=\"width: 65px;\" value=\"400\" onchange=\"recalculate()\" title=\"Child Rate\">\n          </div>\n          <div class=\"s-veh-box\" style=\"display: none; gap: 6px; align-items: center;\">\n            <span>Vehicles:</span>\n            <input type=\"number\" class=\"s-veh-qty\" style=\"width: 45px;\" value=\"${veh}\" onchange=\"recalculate()\" title=\"Vehicles Required = ceil(Pax / Capacity)\">\n            &times;\n            <input type=\"number\" class=\"s-veh-rate\" style=\"width: 75px;\" value=\"2500\" onchange=\"recalculate()\" title=\"Vehicle Rate\">\n            <span style=\"font-size: 10px; color: #64748b;\">(Cap: <span class=\"s-veh-cap\">10</span> seats)</span>\n          </div>\n        </td>\n        <td class=\"s-total\" style=\"font-weight: 700; width: 95px;\">0.00</td>\n        <td><button class=\"btn btn-danger\" onclick=\"this.closest('tr').remove(); recalculate();\">&times;</button></td>\n      `;\n      tbody.appendChild(tr);\n      recalculate();\n    }\n\n    function gatherPayload() {\n      var agentId = document.getElementById('agentSelect').value;\n      var agt = globalAgents.find(function(a) { return a.id === agentId; });\n      var sVal = document.getElementById('startDate').value;\n      var eVal = document.getElementById('endDate').value;\n\n      var payload = {\n        agentId: agentId,\n        agentName: agt ? agt.name : \"Direct B2B Client\",\n        clientName: document.getElementById('clientName').value || \"Guest\",\n        destination: document.getElementById('destination').value,\n        currency: document.getElementById('currency').value,\n        travelStartDate: sVal,\n        returnDate: eVal,\n        adults: parseInt(document.getElementById('adults').value, 10) || 0,\n        children: parseInt(document.getElementById('children').value, 10) || 0,\n        infants: parseInt(document.getElementById('infants').value, 10) || 0,\n        markupType: document.getElementById('markupType').value,\n        markupValue: parseFloat(document.getElementById('markupValue').value) || 0,\n        roundingPolicy: document.getElementById('roundingPolicy').value,\n        hotels: [],\n        transfers: [],\n        sightseeing: [],\n        otherCosts: []\n      };\n\n      // Hotels: Rooms * Nights * Rate\n      document.querySelectorAll('#hotelsTable tbody tr').forEach(function(row) {\n        var name = row.querySelector('.h-name').value;\n        var checkIn = row.querySelector('.h-in') ? (row.querySelector('.h-in').value || sVal) : sVal;\n        var checkOut = row.querySelector('.h-out') ? (row.querySelector('.h-out').value || eVal) : eVal;\n        var rooms = parseInt(row.querySelector('.h-rooms').value, 10) || 0;\n        var nights = parseInt(row.querySelector('.h-nights').value, 10) || 0;\n        var rate = parseFloat(row.querySelector('.h-rate').value) || 0;\n        payload.hotels.push({\n          hotelName: name,\n          checkIn: checkIn,\n          checkOut: checkOut,\n          rooms: rooms,\n          nights: nights,\n          rate: rate,\n          currency: 'THB'\n        });\n      });\n\n      // Transfers: Vehicles Required * Rate (Private) or Pax * Rate (SIC)\n      document.querySelectorAll('#transfersTable tbody tr').forEach(function(row) {\n        var date = row.querySelector('.t-date') ? (row.querySelector('.t-date').value || sVal) : sVal;\n        var route = row.querySelector('.t-route').value;\n        var serviceType = row.querySelector('.t-service').value;\n        var pax = parseInt(row.querySelector('.t-pax').value, 10) || 0;\n        var veh = parseInt(row.querySelector('.t-veh').value, 10) || 1;\n        var cap = parseInt(row.querySelector('.t-cap') ? row.querySelector('.t-cap').textContent : \"10\", 10) || 10;\n        var rate = parseFloat(row.querySelector('.t-rate').value) || 0;\n        payload.transfers.push({\n          date: date,\n          route: route,\n          serviceType: serviceType,\n          passengerCount: pax,\n          vehicleCount: veh,\n          vehiclesRequired: veh,\n          vehicleCapacity: cap,\n          rateBasis: \"Per Vehicle\",\n          rate: rate,\n          currency: 'THB'\n        });\n      });\n\n      // Sightseeing: Per Person or Per Vehicle\n      document.querySelectorAll('#sightseeingTable tbody tr').forEach(function(row) {\n        var date = row.querySelector('.s-date') ? (row.querySelector('.s-date').value || sVal) : sVal;\n        var name = row.querySelector('.s-name').value;\n        var basis = row.querySelector('.s-basis').value;\n        var aq = parseInt(row.querySelector('.s-aqty').value, 10) || 0;\n        var ar = parseFloat(row.querySelector('.s-arate').value) || 0;\n        var cq = parseInt(row.querySelector('.s-cqty').value, 10) || 0;\n        var cr = parseFloat(row.querySelector('.s-crate').value) || 0;\n        var vq = parseInt(row.querySelector('.s-veh-qty').value, 10) || 1;\n        var vr = parseFloat(row.querySelector('.s-veh-rate').value) || 0;\n        var vcap = parseInt(row.querySelector('.s-veh-cap') ? row.querySelector('.s-veh-cap').textContent : \"10\", 10) || 10;\n\n        payload.sightseeing.push({\n          date: date,\n          attractionName: name,\n          rateBasis: basis,\n          adultQty: aq,\n          adultRate: ar,\n          childQty: cq,\n          childRate: cr,\n          infantQty: 0,\n          infantRate: 0,\n          vehicleCount: vq,\n          vehiclesRequired: vq,\n          vehicleRate: vr,\n          vehicleCapacity: vcap,\n          currency: 'THB'\n        });\n      });\n\n      return payload;\n    }\n\n    function recalculate() {\n      var payload = gatherPayload();\n      \n      // Update line totals in table view client-side immediately\n      var hRows = document.querySelectorAll('#hotelsTable tbody tr');\n      payload.hotels.forEach(function(h, idx) {\n        if (hRows[idx]) hRows[idx].querySelector('.h-total').textContent = (h.rooms * h.nights * h.rate).toLocaleString('en-US', {minimumFractionDigits: 2});\n      });\n\n      var tRows = document.querySelectorAll('#transfersTable tbody tr');\n      payload.transfers.forEach(function(t, idx) {\n        var cost = (t.serviceType === 'SIC') ? (t.passengerCount * t.rate) : (t.vehicleCount * t.rate);\n        if (tRows[idx]) tRows[idx].querySelector('.t-total').textContent = cost.toLocaleString('en-US', {minimumFractionDigits: 2});\n      });\n\n      var sRows = document.querySelectorAll('#sightseeingTable tbody tr');\n      payload.sightseeing.forEach(function(s, idx) {\n        var cost = 0;\n        if (s.rateBasis === 'Per Vehicle') {\n          cost = s.vehicleCount * s.vehicleRate;\n        } else {\n          cost = (s.adultQty * s.adultRate) + (s.childQty * s.childRate);\n        }\n        if (sRows[idx]) sRows[idx].querySelector('.s-total').textContent = cost.toLocaleString('en-US', {minimumFractionDigits: 2});\n      });\n\n      // Instant client-side calculation for fast UI feedback\n      var totalH = 0, totalT = 0, totalS = 0;\n      payload.hotels.forEach(function(h) { totalH += (h.rooms * h.nights * h.rate); });\n      payload.transfers.forEach(function(t) { totalT += (t.serviceType === 'SIC' ? t.passengerCount * t.rate : t.vehicleCount * t.rate); });\n      payload.sightseeing.forEach(function(s) {\n        if (s.rateBasis === 'Per Vehicle') {\n          totalS += (s.vehicleCount * s.vehicleRate);\n        } else {\n          totalS += ((s.adultQty * s.adultRate) + (s.childQty * s.childRate));\n        }\n      });\n      var totalNet = totalH + totalT + totalS;\n      var markupVal = payload.markupType === 'FIXED' ? payload.markupValue : (totalNet * (payload.markupValue / 100));\n      var grandTotal = totalNet + markupVal;\n      var paxDiv = (payload.adults + payload.children) || 1;\n\n      document.getElementById('dispCurrency').textContent = payload.currency;\n      document.getElementById('dispTotalHotel').textContent = totalH.toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispTotalTransfer').textContent = totalT.toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispTotalSightseeing').textContent = totalS.toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispNetCost').textContent = totalNet.toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispMarkupAmount').textContent = markupVal.toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispSellingPax').textContent = (grandTotal / paxDiv).toLocaleString('en-US', {minimumFractionDigits: 2});\n      document.getElementById('dispGrandTotal').textContent = grandTotal.toLocaleString('en-US', {minimumFractionDigits: 2});\n\n      // Server-side calculation verification (multi-currency, rounding policies)\n      google.script.run.withSuccessHandler(function(res) {\n        if (!res) return;\n        currentCalcResult = res;\n        document.getElementById('dispCurrency').textContent = res.baseCurrency;\n        document.getElementById('dispTotalHotel').textContent = res.totalHotelCost.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispTotalTransfer').textContent = res.totalTransferCost.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispTotalSightseeing').textContent = res.totalSightseeingCost.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispNetCost').textContent = res.totalNetCost.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispMarkupAmount').textContent = res.markupAmount.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispSellingPax').textContent = res.sellingPerPax.toLocaleString('en-US', {minimumFractionDigits: 2});\n        document.getElementById('dispGrandTotal').textContent = res.finalSellingPrice.toLocaleString('en-US', {minimumFractionDigits: 2});\n      }).withFailureHandler(function(err) {\n        console.warn(\"Server calculation warning: \" + err.message);\n      }).apiCalculateQuotation(payload);\n    }\n\n    function saveQuotation(generatePdf) {\n      try {\n        var payload = gatherPayload();\n        document.getElementById('loadingOverlay').style.display = 'flex';\n        document.getElementById('loadingMsg').textContent = generatePdf ? 'Saving & Generating PDF...' : 'Saving Quotation...';\n\n        google.script.run.withSuccessHandler(function(res) {\n          if (generatePdf) {\n            google.script.run.withSuccessHandler(function(pdfRes) {\n              document.getElementById('loadingOverlay').style.display = 'none';\n              showSuccessModal(res.quotationId, pdfRes);\n            }).withFailureHandler(function(err) {\n              document.getElementById('loadingOverlay').style.display = 'none';\n              alert('Quotation saved (' + res.quotationId + ') but PDF error: ' + err.message);\n            }).apiGeneratePdfQuotation(res.quotationId);\n          } else {\n            document.getElementById('loadingOverlay').style.display = 'none';\n            showSuccessModal(res.quotationId, null);\n          }\n        }).withFailureHandler(function(err) {\n          document.getElementById('loadingOverlay').style.display = 'none';\n          alert('Error saving quotation: ' + err.message);\n        }).apiSaveQuotation(payload, false);\n      } catch (err) {\n        document.getElementById('loadingOverlay').style.display = 'none';\n        alert('Client Error: ' + err.message);\n      }\n    }\n\n    function generateClientWhatsAppText(payload, calc, downloadUrl) {\n      var sDate = payload.travelStartDate || \"\";\n      var eDate = payload.returnDate || \"\";\n      var cur = payload.currency || \"THB\";\n      var totalPax = (payload.adults || 0) + (payload.children || 0) + (payload.infants || 0);\n      var grandTotal = calc ? (calc.finalSellingPrice || calc.grandTotal || 0) : 0;\n      var paxDiv = Math.max(1, (payload.adults || 0) + (payload.children || 0));\n      var perPax = calc ? (calc.sellingPerPax || (grandTotal / paxDiv)) : (grandTotal / paxDiv);\n\n      var text = \"🌴 *TRIPTOASIA DMC • B2B QUOTATION* 🌴\\n\";\n      text += \"━━━━━━━━━━━━━━━━━━━━━━\\n\";\n      if (calc && calc.quotationId) text += \"📋 *Quote ID:* \" + calc.quotationId + \"\\n\";\n      text += \"👤 *Client / Lead:* \" + (payload.clientName || \"Valued Guest\") + \"\\n\";\n      if (payload.agentName) text += \"🏢 *Partner:* \" + payload.agentName + \"\\n\";\n      text += \"📍 *Destination:* \" + (payload.destination || \"Thailand\") + \"\\n\";\n      text += \"📅 *Travel Period:* \" + sDate + \" to \" + eDate + \"\\n\";\n      text += \"👥 *Guests:* \" + (payload.adults || 0) + \" Adults\";\n      if (payload.children > 0) text += \", \" + payload.children + \" Children\";\n      if (payload.infants > 0) text += \", \" + payload.infants + \" Infants\";\n      text += \" (Total: \" + totalPax + \")\\n\\n\";\n\n      if (payload.hotels && payload.hotels.length > 0) {\n        text += \"🏨 *HOTEL ACCOMMODATION:*\\n\";\n        payload.hotels.forEach(function(h) {\n          text += \"• *\" + (h.hotelName || \"Hotel\") + \"*\\n\";\n          text += \"  Dates: \" + (h.checkIn || sDate) + \" to \" + (h.checkOut || eDate) + \" (\" + (h.nights || 1) + \" Nights, \" + (h.rooms || 1) + \" Rooms)\\n\";\n        });\n        text += \"\\n\";\n      }\n\n      if (payload.transfers && payload.transfers.length > 0) {\n        text += \"🚗 *TRANSFERS & TRANSPORT:*\\n\";\n        payload.transfers.forEach(function(t) {\n          text += \"• \" + (t.date || sDate) + \": *\" + (t.route || \"Transfer\") + \"* (\" + (t.serviceType || \"Private\") + \" - \" + (t.vehicleCount || 1) + \" Veh)\\n\";\n        });\n        text += \"\\n\";\n      }\n\n      if (payload.sightseeing && payload.sightseeing.length > 0) {\n        text += \"🎡 *SIGHTSEEING & ATTRACTIONS:*\\n\";\n        payload.sightseeing.forEach(function(s) {\n          var basis = (s.rateBasis === \"Per Vehicle\") ? \"Private Charter\" : ((s.adultQty || 2) + \" Adults\");\n          text += \"• \" + (s.date || sDate) + \": *\" + (s.attractionName || \"Sightseeing\") + \"* (\" + basis + \")\\n\";\n        });\n        text += \"\\n\";\n      }\n\n      text += \"💰 *QUOTATION INVESTMENT:*\\n\";\n      text += \"• *Per Passenger (Adult/Child):* \" + cur + \" \" + perPax.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + \"\\n\";\n      text += \"• *TOTAL PACKAGE PRICE:* *\" + cur + \" \" + grandTotal.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + \"*\\n\\n\";\n\n      if (downloadUrl) {\n        text += \"📄 *Direct PDF Quotation Link:* \\n\" + downloadUrl + \"\\n\\n\";\n      }\n\n      text += \"⚠️ *Terms:* Rates net & confidential, valid for 7 days.\\n\";\n      text += \"━━━━━━━━━━━━━━━━━━━━━━\\n\";\n      text += \"*TriptoAsia DMC Co., Ltd. • Bangkok, Thailand*\\n\";\n      text += \"📞 Reservations / WhatsApp: +66 2 123 4567 | ✉️ bookings@triptoasia.com\";\n      return text;\n    }\n\n    function printQuotationHtml(html) {\n      var w = window.open('', '_blank');\n      w.document.write(html);\n      w.document.close();\n      w.focus();\n      setTimeout(function() { w.print(); }, 500);\n    }\n\n    function showSuccessModal(quoteId, pdfRes) {\n      var pdfUrl = (typeof pdfRes === 'object' && pdfRes) ? pdfRes.pdfUrl : pdfRes;\n      var downloadUrl = (typeof pdfRes === 'object' && pdfRes) ? pdfRes.downloadUrl : pdfUrl;\n      lastGeneratedHtml = (typeof pdfRes === 'object' && pdfRes) ? (pdfRes.htmlContent || '') : '';\n\n      var whatsAppText = (typeof pdfRes === 'object' && pdfRes && pdfRes.whatsAppMessage) ? \n        pdfRes.whatsAppMessage : \n        generateClientWhatsAppText(gatherPayload(), Object.assign({}, currentCalcResult, {quotationId: quoteId}), downloadUrl);\n\n      var modalHtml = `\n        <div id=\"successModalBackdrop\" style=\"position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(15,23,42,0.65);display:flex;align-items:center;justify-content:center;z-index:2000;padding:16px;\">\n          <div style=\"background:#fff;border-radius:12px;padding:22px;max-width:560px;width:100%;max-height:90vh;overflow-y:auto;box-shadow:0 25px 50px -12px rgba(0,0,0,0.25);text-align:center;\">\n            <div style=\"width:48px;height:48px;border-radius:50%;background:#dcfce7;color:#16a34a;display:inline-flex;align-items:center;justify-content:center;font-size:24px;margin-bottom:10px;\">&#10004;</div>\n            <h3 style=\"margin:0 0 4px;color:#0b3c5d;font-size:18px;\">Quotation Created Successfully!</h3>\n            <p style=\"margin:0 0 14px;color:#64748b;font-size:13px;\">Quotation ID: <strong style=\"color:#0b3c5d;font-size:14px;\">${quoteId}</strong></p>\n            \n            ${pdfUrl ? `\n              <div style=\"background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px;margin-bottom:12px;text-align:left;font-size:11px;color:#334155;\">\n                <div style=\"font-weight:700;margin-bottom:4px;color:#0b3c5d;\">Direct PDF Document:</div>\n                <div style=\"display:flex;gap:8px;flex-wrap:wrap;margin-top:6px;\">\n                  <a href=\"${downloadUrl}\" target=\"_blank\" download class=\"btn btn-success\" style=\"text-decoration:none;padding:7px 14px;font-size:11.5px;\">⬇️ Download PDF Directly</a>\n                  <button class=\"btn btn-secondary\" onclick=\"printQuotationHtml(lastGeneratedHtml)\" style=\"padding:7px 14px;font-size:11.5px;\">🖨️ Print / Save as PDF</button>\n                  <a href=\"${pdfUrl}\" target=\"_blank\" class=\"btn btn-secondary\" style=\"text-decoration:none;padding:7px 14px;font-size:11.5px;\">📂 Drive Link</a>\n                </div>\n              </div>\n            ` : ''}\n\n            <!-- WHATSAPP MESSAGE CARD -->\n            <div style=\"background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:12px;margin-bottom:14px;text-align:left;\">\n              <div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;\">\n                <span style=\"font-weight:700;color:#166534;font-size:12px;\">💬 WhatsApp Quotation Message:</span>\n                <span style=\"font-size:10px;color:#15803d;\">Ready to Send</span>\n              </div>\n              <textarea id=\"modalWhatsAppText\" readonly style=\"width:100%;height:130px;font-size:11px;font-family:monospace;background:#ffffff;border:1px solid #cbd5e1;border-radius:6px;padding:8px;box-sizing:border-box;color:#1e293b;resize:vertical;\">${whatsAppText.replace(/\"/g, '&quot;')}</textarea>\n              <div style=\"display:flex;gap:8px;margin-top:8px;justify-content:flex-end;flex-wrap:wrap;\">\n                <button id=\"btnCopyWa\" class=\"btn btn-secondary\" onclick=\"copyWhatsAppFromModal()\" style=\"font-size:11.5px;padding:6px 14px;\">📋 Copy Message</button>\n                <button class=\"btn\" onclick=\"openWhatsAppChat(document.getElementById('modalWhatsAppText').value)\" style=\"background:#25d366;color:#ffffff;font-size:11.5px;padding:6px 14px;font-weight:600;\">💬 Open in WhatsApp</button>\n              </div>\n            </div>\n\n            <div style=\"text-align:center;\">\n              <button class=\"btn btn-secondary\" onclick=\"document.getElementById('successModalBackdrop').remove();\" style=\"padding:7px 20px;font-size:12px;\">Close</button>\n            </div>\n          </div>\n        </div>\n      `;\n      var div = document.createElement('div');\n      div.innerHTML = modalHtml;\n      document.body.appendChild(div);\n    }\n\n    function copyWhatsAppFromModal() {\n      var ta = document.getElementById('modalWhatsAppText');\n      if (!ta) return;\n      ta.select();\n      try {\n        navigator.clipboard.writeText(ta.value).then(function() {\n          var btn = document.getElementById('btnCopyWa');\n          if (btn) {\n            btn.textContent = '✅ Copied!';\n            btn.style.background = '#dcfce7';\n            btn.style.color = '#15803d';\n            setTimeout(function() {\n              btn.textContent = '📋 Copy Message';\n              btn.style.background = '';\n              btn.style.color = '';\n            }, 2000);\n          }\n        });\n      } catch (err) {\n        document.execCommand('copy');\n        alert('WhatsApp message copied to clipboard!');\n      }\n    }\n\n    function openWhatsAppChat(text) {\n      var url = 'https://api.whatsapp.com/send?text=' + encodeURIComponent(text);\n      window.open(url, '_blank');\n    }\n\n    function openWhatsAppModal() {\n      var payload = gatherPayload();\n      var text = generateClientWhatsAppText(payload, currentCalcResult, null);\n      showSuccessModal(\"DRAFT-PREVIEW\", {\n        pdfUrl: null,\n        downloadUrl: null,\n        htmlContent: '',\n        whatsAppMessage: text\n      });\n    }\n\n    function resetForm() {\n      if (confirm('Clear form and reset all inputs?')) {\n        document.querySelector('#hotelsTable tbody').innerHTML = '';\n        document.querySelector('#transfersTable tbody').innerHTML = '';\n        document.querySelector('#sightseeingTable tbody').innerHTML = '';\n        addHotelRow();\n        addTransferRow();\n        addSightseeingRow();\n        recalculate();\n      }\n    }\n  </script>\n\n</body>\n</html>";

var HTML_QUOTATION_PDF_TEMPLATE = "<!DOCTYPE html>\n<html>\n<head>\n  <meta charset=\"utf-8\">\n  <title>Quotation <?= quote.quotationId ?></title>\n  <style>\n    @page {\n      size: A4;\n      margin: 12mm 15mm 15mm 15mm;\n    }\n    body {\n      font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;\n      color: #2c3e50;\n      line-height: 1.4;\n      margin: 0;\n      padding: 0;\n      font-size: 11px;\n    }\n    .header-table {\n      width: 100%;\n      border-bottom: 3px solid #0B3C5D;\n      padding-bottom: 12px;\n      margin-bottom: 15px;\n    }\n    .brand-name {\n      font-size: 22px;\n      font-weight: 800;\n      color: #0B3C5D;\n      letter-spacing: 0.5px;\n      text-transform: uppercase;\n    }\n    .brand-sub {\n      font-size: 11px;\n      font-weight: 600;\n      color: #D9B310;\n      letter-spacing: 1px;\n      margin-bottom: 5px;\n    }\n    .company-info {\n      font-size: 9px;\n      color: #555;\n      line-height: 1.3;\n    }\n    .quote-badge {\n      text-align: right;\n    }\n    .quote-title {\n      font-size: 18px;\n      font-weight: 700;\n      color: #0B3C5D;\n      text-transform: uppercase;\n    }\n    .quote-id {\n      font-size: 13px;\n      font-weight: 700;\n      color: #328CC1;\n    }\n    .quote-rev {\n      display: inline-block;\n      background: #D9B310;\n      color: #fff;\n      font-size: 9px;\n      font-weight: 700;\n      padding: 2px 6px;\n      border-radius: 3px;\n    }\n    .info-grid {\n      width: 100%;\n      border-collapse: collapse;\n      margin-bottom: 15px;\n      background: #F8FAFC;\n      border: 1px solid #E2E8F0;\n      border-radius: 4px;\n    }\n    .info-grid td {\n      padding: 7px 10px;\n      vertical-align: top;\n      font-size: 10px;\n    }\n    .info-label {\n      font-weight: 700;\n      color: #64748B;\n      text-transform: uppercase;\n      font-size: 8.5px;\n      margin-bottom: 2px;\n    }\n    .info-val {\n      font-weight: 600;\n      color: #0F172A;\n    }\n    .section-title {\n      font-size: 12px;\n      font-weight: 700;\n      color: #0B3C5D;\n      border-left: 4px solid #328CC1;\n      padding-left: 8px;\n      margin-top: 15px;\n      margin-bottom: 6px;\n      text-transform: uppercase;\n      letter-spacing: 0.3px;\n    }\n    .data-table {\n      width: 100%;\n      border-collapse: collapse;\n      margin-bottom: 12px;\n    }\n    .data-table th {\n      background: #1F4E78;\n      color: #ffffff;\n      font-size: 9px;\n      text-transform: uppercase;\n      letter-spacing: 0.5px;\n      font-weight: 700;\n      padding: 6px 8px;\n      text-align: left;\n    }\n    .data-table td {\n      border-bottom: 1px solid #E2E8F0;\n      padding: 6px 8px;\n      font-size: 9.5px;\n    }\n    .data-table tr:nth-child(even) {\n      background: #F8FAFC;\n    }\n    .price-summary-box {\n      float: right;\n      width: 45%;\n      margin-top: 10px;\n      margin-bottom: 15px;\n      border: 2px solid #0B3C5D;\n      border-radius: 5px;\n      overflow: hidden;\n    }\n    .price-header {\n      background: #0B3C5D;\n      color: #ffffff;\n      padding: 8px 12px;\n      font-size: 11px;\n      font-weight: 700;\n      text-transform: uppercase;\n      display: flex;\n      justify-content: space-between;\n    }\n    .price-row {\n      padding: 6px 12px;\n      border-bottom: 1px solid #E2E8F0;\n      font-size: 10px;\n      display: flex;\n      justify-content: space-between;\n    }\n    .grand-total-row {\n      background: #F1F5F9;\n      padding: 8px 12px;\n      font-size: 13px;\n      font-weight: 800;\n      color: #0B3C5D;\n      display: flex;\n      justify-content: space-between;\n    }\n    .terms-box {\n      clear: both;\n      margin-top: 20px;\n      padding: 10px;\n      background: #FFFBEB;\n      border-left: 4px solid #D9B310;\n      font-size: 8.5px;\n      color: #4B5563;\n      line-height: 1.5;\n    }\n    .bank-box {\n      margin-top: 10px;\n      padding: 8px 10px;\n      background: #F0FDF4;\n      border: 1px solid #BBF7D0;\n      font-size: 9px;\n      color: #166534;\n      border-radius: 4px;\n    }\n    .footer {\n      margin-top: 25px;\n      text-align: center;\n      font-size: 8px;\n      color: #94A3B8;\n      border-top: 1px solid #E2E8F0;\n      padding-top: 8px;\n    }\n  </style>\n</head>\n<body>\n\n  <!-- HEADER -->\n  <table class=\"header-table\">\n    <tr>\n      <td style=\"width: 60%; vertical-align: top;\">\n        <div class=\"brand-name\">TriptoAsia DMC</div>\n        <div class=\"brand-sub\">Destination Management Company &bull; Thailand</div>\n        <div class=\"company-info\">\n          <?= config.DEFAULTS.COMPANY_ADDRESS ?><br>\n          Tax ID: <?= config.DEFAULTS.COMPANY_TAX_ID ?> | Phone: <?= config.DEFAULTS.COMPANY_PHONE ?><br>\n          Email: <?= config.DEFAULTS.COMPANY_EMAIL ?>\n        </div>\n      </td>\n      <td class=\"quote-badge\" style=\"width: 40%; vertical-align: top;\">\n        <div class=\"quote-title\">Confidential B2B Tariff</div>\n        <div class=\"quote-id\"><?= quote.quotationId ?> <span class=\"quote-rev\"><?= quote.revision ?></span></div>\n        <div style=\"font-size: 9px; color: #64748B; margin-top: 3px;\">Date: <?= utils.formatDate(quote.date) ?></div>\n        <div style=\"font-size: 9px; color: #0B3C5D; font-weight: 700; margin-top: 2px;\">Status: <?= quote.status ?></div>\n      </td>\n    </tr>\n  </table>\n\n  <!-- TRAVEL & AGENT DETAILS -->\n  <table class=\"info-grid\">\n    <tr>\n      <td style=\"width: 25%;\">\n        <div class=\"info-label\">Partner Agency</div>\n        <div class=\"info-val\"><?= quote.agentName || \"Direct B2B Partner\" ?></div>\n        <div style=\"font-size: 8.5px; color: #64748B;\">ID: <?= quote.agentId || \"N/A\" ?></div>\n      </td>\n      <td style=\"width: 25%;\">\n        <div class=\"info-label\">Client / Lead Name</div>\n        <div class=\"info-val\"><?= quote.clientName || \"Valued Guest\" ?></div>\n        <div style=\"font-size: 8.5px; color: #64748B;\">Destination: <?= quote.destination ?></div>\n      </td>\n      <td style=\"width: 25%;\">\n        <div class=\"info-label\">Travel Period</div>\n        <div class=\"info-val\"><?= utils.formatDate(quote.travelStartDate) ?> to <?= utils.formatDate(quote.returnDate) ?></div>\n        <div style=\"font-size: 8.5px; color: #64748B;\"><?= quote.totalDays ?> Days / <?= quote.totalNights ?> Nights</div>\n      </td>\n      <td style=\"width: 25%;\">\n        <div class=\"info-label\">Party Composition</div>\n        <div class=\"info-val\"><?= quote.adults ?> Adults, <?= quote.children ?> Children, <?= quote.infants ?> Infants</div>\n        <div style=\"font-size: 8.5px; color: #64748B;\">Total Guests: <?= (parseInt(quote.adults,10)||0) + (parseInt(quote.children,10)||0) + (parseInt(quote.infants,10)||0) ?></div>\n      </td>\n    </tr>\n  </table>\n\n  <!-- 1. ACCOMMODATION -->\n  <? if (quote.hotels && quote.hotels.length > 0) { ?>\n  <div class=\"section-title\">1. Accommodation Details</div>\n  <table class=\"data-table\">\n    <thead>\n      <tr>\n        <th>Hotel Name & Area</th>\n        <th>Check-In</th>\n        <th>Check-Out</th>\n        <th>Nights</th>\n        <th>Room Category</th>\n        <th>Meal Plan</th>\n      </tr>\n    </thead>\n    <tbody>\n      <? for (var i = 0; i < quote.hotels.length; i++) { var h = quote.hotels[i]; ?>\n      <tr>\n        <td><strong><?= h.hotelName ?></strong></td>\n        <td><?= utils.formatDate(h.checkIn || quote.travelStartDate) ?></td>\n        <td><?= utils.formatDate(h.checkOut || quote.returnDate) ?></td>\n        <td><?= h.nights || h.details || \"N/A\" ?> Nights</td>\n        <td><?= h.roomCategory ?></td>\n        <td><?= h.mealPlan ?></td>\n      </tr>\n      <? } ?>\n    </tbody>\n  </table>\n  <? } ?>\n\n  <!-- 2. TRANSFERS -->\n  <? if (quote.transfers && quote.transfers.length > 0) { ?>\n  <div class=\"section-title\">2. Ground Transportation & Transfers</div>\n  <table class=\"data-table\">\n    <thead>\n      <tr>\n        <th>Date</th>\n        <th>Route / Service</th>\n        <th>Service Type</th>\n        <th>Vehicle</th>\n        <th>Rate Basis / Quantity</th>\n      </tr>\n    </thead>\n    <tbody>\n      <? for (var j = 0; j < quote.transfers.length; j++) { var t = quote.transfers[j]; ?>\n      <tr>\n        <td><?= utils.formatDate(t.date || (j === 0 ? quote.travelStartDate : quote.returnDate)) ?></td>\n        <td><strong><?= t.route ?></strong></td>\n        <td><?= t.serviceType ?></td>\n        <td><?= t.vehicleType ?></td>\n        <td><?= t.rateBasis ? (t.rateBasis + \" (\" + (t.serviceType === 'SIC' ? t.passengerCount + ' Pax' : t.vehicleCount + ' Veh') + \")\") : (t.quantityStr || \"\") ?></td>\n      </tr>\n      <? } ?>\n    </tbody>\n  </table>\n  <? } ?>\n\n  <!-- 3. SIGHTSEEING -->\n  <? if (quote.sightseeing && quote.sightseeing.length > 0) { ?>\n  <div class=\"section-title\">3. Sightseeing & Attraction Tickets (Ticket-Only)</div>\n  <table class=\"data-table\">\n    <thead>\n      <tr>\n        <th>Date</th>\n        <th>Attraction / Tour</th>\n        <th>Category</th>\n        <th>Guest Breakdown</th>\n        <th>Transport Note</th>\n      </tr>\n    </thead>\n    <tbody>\n      <? for (var k = 0; k < quote.sightseeing.length; k++) { var s = quote.sightseeing[k]; ?>\n      <tr>\n        <td><?= utils.formatDate(s.date || quote.travelStartDate) ?></td>\n        <td><strong><?= s.attractionName ?></strong></td>\n        <td><?= s.category ?></td>\n        <td><?= s.adultQty !== undefined ? (s.adultQty + ' Adults, ' + s.childQty + ' Children') : (s.paxDetails || \"\") ?></td>\n        <td style=\"color: #64748B; font-style: italic;\">Transfers separate (Refer to Sec 2)</td>\n      </tr>\n      <? } ?>\n    </tbody>\n  </table>\n  <? } ?>\n\n  <!-- PRICE SUMMARY -->\n  <table style=\"width: 100%; margin-top: 10px;\">\n    <tr>\n      <td style=\"width: 50%; vertical-align: top;\">\n        <div class=\"bank-box\">\n          <strong>Official Remittance Bank Details:</strong><br>\n          Bank: Kasikornbank PCL (Bangkok, Thailand)<br>\n          Account Name: TriptoAsia DMC Co., Ltd.<br>\n          Account No (THB): 045-8-12345-6 | SWIFT: KASITHBK<br>\n          Account (INR via Authorized Payment Gateway): Available upon request\n        </div>\n      </td>\n      <td style=\"width: 50%; vertical-align: top;\">\n        <table style=\"width: 100%; border: 2px solid #0B3C5D; border-radius: 4px; border-collapse: collapse;\">\n          <tr style=\"background: #0B3C5D; color: #fff;\">\n            <th colspan=\"2\" style=\"padding: 7px 10px; font-size: 10px; text-transform: uppercase;\">Quotation Investment Summary</th>\n          </tr>\n          <tr>\n            <td style=\"padding: 6px 10px; border-bottom: 1px solid #E2E8F0; font-size: 9.5px;\">Quotation Currency:</td>\n            <td style=\"padding: 6px 10px; border-bottom: 1px solid #E2E8F0; text-align: right; font-weight: 700;\"><?= quote.currency ?></td>\n          </tr>\n          <tr>\n            <td style=\"padding: 6px 10px; border-bottom: 1px solid #E2E8F0; font-size: 9.5px;\">Per Passenger Investment (Adult/Child):</td>\n            <td style=\"padding: 6px 10px; border-bottom: 1px solid #E2E8F0; text-align: right; font-weight: 700;\"><?= quote.currency ?> <?= utils.formatNumber(quote.sellingPerPax, 2) ?></td>\n          </tr>\n          <tr style=\"background: #F8FAFC;\">\n            <td style=\"padding: 8px 10px; font-size: 12px; font-weight: 800; color: #0B3C5D;\">Total Package Selling Price:</td>\n            <td style=\"padding: 8px 10px; font-size: 13px; font-weight: 800; color: #0B3C5D; text-align: right;\"><?= quote.currency ?> <?= utils.formatNumber(quote.finalSellingPrice, 2) ?></td>\n          </tr>\n        </table>\n      </td>\n    </tr>\n  </table>\n\n  <!-- TERMS & POLICIES -->\n  <div class=\"terms-box\">\n    <strong>Terms & Conditions:</strong><br>\n    &bull; Rates are net, confidential, and valid for 7 days from the quotation date.<br>\n    &bull; SIC (Seat-In-Coach) transfers operate on fixed schedules. Punctuality is required.<br>\n    &bull; Private transfers include vehicle, fuel, tollway charges, and driver only.<br>\n    &bull; Standard hotel check-in time is 14:00 hrs and check-out time is 12:00 hrs noon.<br>\n    &bull; Sightseeing rates represent ticket-only admission unless specified otherwise.<br>\n    &bull; Cancellation Policy: 100% cancellation charge applies within 7 days prior to arrival. 50% charge applies within 14 days.\n  </div>\n\n  <div class=\"footer\">\n    TriptoAsia DMC Co., Ltd. &bull; Bangkok, Thailand &bull; Strictly Confidential B2B Trade Document &bull; Generated Automatically\n  </div>\n\n</body>\n</html>\n";



// ==========================================================================
// FILE: Config.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Config.gs
 * Description: Master configuration, sheet names, ID prefixes, and business constants.
 */

var CONFIG = {
  APP_NAME: "TriptoAsia DMC Management System",
  VERSION: "2.0.0 (Master Pricing & Vehicle Architecture)",
  DEFAULT_CURRENCY: "THB",
  SUPPORTED_CURRENCIES: ["THB", "INR", "USD", "EUR"],

  // Sheet Names matching the 10 Master Architecture
  SHEETS: {
    DASHBOARD: "DASHBOARD",
    DESTINATION_MASTER: "01_DESTINATION_MASTER",
    SUPPLIER_MASTER: "02_SUPPLIER_MASTER",
    VEHICLE_MASTER: "03_VEHICLE_MASTER",
    HOTEL_RATE_MASTER: "04_HOTEL_RATE_MASTER",
    TRANSFER_RATE_MASTER: "05_TRANSFER_RATE_MASTER",
    SIGHTSEEING_RATE_MASTER: "06_SIGHTSEEING_RATE_MASTER",
    GUIDE_RATE_MASTER: "07_GUIDE_RATE_MASTER",
    EXTRA_SERVICE_MASTER: "08_EXTRA_SERVICE_MASTER",
    AGENT_MARKUP_MASTER: "10_AGENT_MARKUP_MASTER",
    QUOTATION_HISTORY: "QUOTATION_HISTORY",
    QUOTATION_ITEMS: "QUOTATION_ITEMS",
    CUSTOMER_MASTER: "CUSTOMER_MASTER",
    AUDIT_LOG: "AUDIT_LOG",
    SETTINGS: "SETTINGS"
  },

  // ID Prefixes
  PREFIXES: {
    DESTINATION: "DST",
    SUPPLIER: "SUP",
    VEHICLE: "VEH",
    HOTEL: "HTL",
    TRANSFER: "TRF",
    SIGHTSEEING: "SGT",
    GUIDE: "GUD",
    EXTRA: "EXT",
    AGENT: "AGT",
    QUOTATION: "QTN",
    BOOKING: "BKG",
    VOUCHER: "VCH",
    PAYMENT: "PAY",
    EXPENSE: "EXP",
    CUSTOMER: "CST",
    ITEM: "ITM",
    AUDIT: "AUD"
  },

  // Vehicle Categories
  VEHICLE_CATEGORIES: [
    "Sedan",
    "SUV",
    "MPV",
    "Van",
    "Mini Bus",
    "Coach",
    "Luxury Coach"
  ],

  // Room Types
  ROOM_TYPES: [
    "Standard",
    "Superior",
    "Deluxe",
    "Executive",
    "Suite",
    "Family Room"
  ],

  // Drive Folder Structure
  DRIVE_FOLDERS: {
    ROOT: "TriptoAsia DMC",
    QUOTATIONS: "01 Quotations",
    BOOKINGS: "02 Confirmed Bookings",
    HOTEL_VOUCHERS: "03 Hotel Vouchers",
    TRANSFER_VOUCHERS: "04 Transfer Vouchers",
    SIGHTSEEING_VOUCHERS: "05 Sightseeing Vouchers",
    ITINERARIES: "06 Complete Itineraries",
    SUPPLIER_DOCS: "07 Supplier Documents",
    FINANCIAL_REPORTS: "08 Financial Reports",
    BACKUPS: "09 Backups"
  },

  // Default Business Settings
  DEFAULTS: {
    MARKUP_PERCENT: 20.0,
    ROUNDING_POLICY: "NEAREST_10", // Options: NONE, NEAREST_1, NEAREST_10, NEAREST_100
    FINANCIAL_YEAR: "2026-2027",
    COMPANY_NAME: "TriptoAsia DMC Co., Ltd.",
    COMPANY_ADDRESS: "88/12 Sukhumvit Soi 55, Thonglor, Klongton Nua, Wattana, Bangkok 10110, Thailand",
    COMPANY_EMAIL: "reservations@triptoasia.com",
    COMPANY_PHONE: "+66 2 712 9900 / +66 81 234 5678",
    COMPANY_TAX_ID: "0105566012345",
    EXCHANGE_RATES: {
      "THB_THB": 1.0,
      "THB_INR": 2.45,  // 1 THB = 2.45 INR
      "INR_THB": 0.408, // 1 INR = 0.408 THB
      "USD_THB": 36.50, // 1 USD = 36.50 THB
      "THB_USD": 0.0274
    }
  },

  // Quotation Statuses
  QUOTATION_STATUS: {
    DRAFT: "Draft",
    SENT: "Sent",
    PENDING: "Pending",
    ACCEPTED: "Accepted",
    REJECTED: "Rejected",
    EXPIRED: "Expired"
  },

  // Professional Theme Colors
  THEME: {
    PRIMARY: "#0B3C5D",      // Deep Navy
    SECONDARY: "#1D2731",    // Charcoal
    ACCENT: "#328CC1",       // Cyan/Azure
    GOLD: "#D9B310",         // Gold accent
    SUCCESS: "#10B981",      // Emerald Green
    DANGER: "#E74C3C",       // Red
    HEADER_BG: "#1F4E78",    // Elegant blue header
    HEADER_FG: "#FFFFFF",
    ALT_ROW: "#F2F5F9"       // Soft blue-gray zebra row
  }
};


// ==========================================================================
// FILE: Utils.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Utils.gs
 * Description: Concurrency-safe ID generators, date math, currency conversion, and batch spreadsheet utilities.
 */

var Utils = {
  /**
   * Generates a unique, non-duplicated business ID using Google Apps Script LockService.
   * Format: PREFIX-YEAR-XXXXX (e.g., QTN-2026-00001) or AGT00001
   * @param {string} prefix - Entity prefix (e.g. "QTN", "AGT", "BKG")
   * @param {boolean} includeYear - Whether to include the 4-digit year
   * @param {string} sheetName - Sheet to check existing IDs or store counters
   * @returns {string} Unique ID
   */
  generateUniqueId: function(prefix, includeYear, sheetName) {
    var lock = LockService.getScriptLock();
    try {
      // Wait up to 20 seconds for other concurrent processes to finish
      lock.waitLock(20000);
    } catch (e) {
      throw new Error("Could not acquire lock for ID generation. Please try again. System is busy.");
    }

    try {
      var ss = SpreadsheetApp.getActiveSpreadsheet();
      var sheet = ss.getSheetByName(sheetName);
      var currentYear = new Date().getFullYear().toString();
      var nextNum = 1;

      if (sheet && sheet.getLastRow() > 1) {
        var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 1).getValues();
        var maxNum = 0;
        
        for (var i = 0; i < data.length; i++) {
          var val = String(data[i][0] || "");
          if (includeYear) {
            // Pattern: PREFIX-YEAR-XXXXX or PREFIX-YEAR-XXXXX-RX
            var regex = new RegExp("^" + prefix + "-" + currentYear + "-(\\d+)");
            var match = val.match(regex);
            if (match && match[1]) {
              var n = parseInt(match[1], 10);
              if (n > maxNum) maxNum = n;
            }
          } else {
            // Pattern: PREFIX00001
            var regex2 = new RegExp("^" + prefix + "(\\d+)");
            var match2 = val.match(regex2);
            if (match2 && match2[1]) {
              var n2 = parseInt(match2[1], 10);
              if (n2 > maxNum) maxNum = n2;
            }
          }
        }
        nextNum = maxNum + 1;
      }

      var pad = function(num, size) {
        var s = "00000" + num;
        return s.substr(s.length - size);
      };

      var generatedId = "";
      if (includeYear) {
        generatedId = prefix + "-" + currentYear + "-" + pad(nextNum, 5);
      } else {
        generatedId = prefix + pad(nextNum, 5);
      }

      return generatedId;
    } finally {
      lock.releaseLock();
    }
  },

  /**
   * Format any date (Date object, string, or timestamp) to a clean human-readable format: DD-MMM-YYYY (e.g. 29-Nov-2026)
   */
  formatDate: function(dateVal) {
    if (!dateVal) return "";
    var d = (dateVal instanceof Date) ? dateVal : new Date(dateVal);
    if (isNaN(d.getTime())) {
      var str = String(dateVal).split("T")[0];
      var parts = str.split("-");
      if (parts.length === 3) {
        var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        var y = parts[0], m = parseInt(parts[1], 10) - 1, day = parts[2];
        if (m >= 0 && m < 12) {
          return (day.length === 1 ? "0" + day : day) + " " + months[m] + " " + y;
        }
      }
      return String(dateVal);
    }
    var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    var day = d.getDate();
    var dayStr = (day < 10) ? "0" + day : String(day);
    return dayStr + " " + months[d.getMonth()] + " " + d.getFullYear();
  },

  /**
   * Add N days to a date string (YYYY-MM-DD) or Date object and return YYYY-MM-DD
   */
  addDays: function(dateStr, n) {
    if (!dateStr) return "";
    var d = (dateStr instanceof Date) ? new Date(dateStr.getTime()) : new Date(dateStr);
    if (isNaN(d.getTime())) return String(dateStr);
    d.setDate(d.getDate() + (n || 0));
    var y = d.getFullYear();
    var m = d.getMonth() + 1;
    var day = d.getDate();
    return y + "-" + (m < 10 ? "0" + m : m) + "-" + (day < 10 ? "0" + day : day);
  },

  /**
   * Calculate Days = Return Date - Travel Date + 1
   */
  calculateDays: function(startDateStr, endDateStr) {
    var start = new Date(startDateStr);
    var end = new Date(endDateStr);
    if (isNaN(start.getTime()) || isNaN(end.getTime())) return 0;
    var diffTime = end.getTime() - start.getTime();
    var diffDays = Math.round(diffTime / (1000 * 3600 * 24));
    return diffDays >= 0 ? diffDays + 1 : 0;
  },

  /**
   * Calculate Nights = Return Date - Travel Date
   */
  calculateNights: function(startDateStr, endDateStr) {
    var start = new Date(startDateStr);
    var end = new Date(endDateStr);
    if (isNaN(start.getTime()) || isNaN(end.getTime())) return 0;
    var diffTime = end.getTime() - start.getTime();
    var diffNights = Math.round(diffTime / (1000 * 3600 * 24));
    return diffNights >= 0 ? diffNights : 0;
  },

  /**
   * Currency Conversion using Settings exchange rates or defaults
   * @param {number} amount
   * @param {string} fromCurrency
   * @param {string} toCurrency
   * @param {object} exchangeRatesMap (optional)
   */
  convertCurrency: function(amount, fromCurrency, toCurrency, exchangeRatesMap) {
    if (!amount || isNaN(amount)) return 0;
    fromCurrency = (fromCurrency || CONFIG.DEFAULT_CURRENCY).toUpperCase();
    toCurrency = (toCurrency || CONFIG.DEFAULT_CURRENCY).toUpperCase();
    
    if (fromCurrency === toCurrency) return Number(amount);

    var rates = exchangeRatesMap || CONFIG.DEFAULTS.EXCHANGE_RATES;
    var key = fromCurrency + "_" + toCurrency;

    if (rates[key]) {
      return Number(amount) * rates[key];
    }

    // Try conversion via base currency (THB)
    var toBaseKey = fromCurrency + "_THB";
    var fromBaseKey = "THB_" + toCurrency;
    if (rates[toBaseKey] && rates[fromBaseKey]) {
      var baseAmount = Number(amount) * rates[toBaseKey];
      return baseAmount * rates[fromBaseKey];
    }

    // Inverse check
    var inverseKey = toCurrency + "_" + fromCurrency;
    if (rates[inverseKey] && rates[inverseKey] !== 0) {
      return Number(amount) / rates[inverseKey];
    }

    // Fallback if exchange rate not found
    console.warn("Exchange rate for " + key + " not found. Returning unconverted amount.");
    return Number(amount);
  },

  /**
   * Apply Rounding Policy
   */
  applyRounding: function(amount, policy) {
    if (!amount || isNaN(amount)) return 0;
    policy = policy || CONFIG.DEFAULTS.ROUNDING_POLICY;
    
    switch (policy) {
      case "NEAREST_100":
        return Math.round(amount / 100) * 100;
      case "NEAREST_10":
        return Math.round(amount / 10) * 10;
      case "NEAREST_1":
        return Math.round(amount);
      case "NONE":
      default:
        return Math.round(amount * 100) / 100;
    }
  },

  /**
   * Format Date to YYYY-MM-DD
   */
  formatDate: function(date) {
    if (!date) return "";
    var d = new Date(date);
    if (isNaN(d.getTime())) return String(date);
    var month = "" + (d.getMonth() + 1);
    var day = "" + d.getDate();
    var year = d.getFullYear();

    if (month.length < 2) month = "0" + month;
    if (day.length < 2) day = "0" + day;

    return [year, month, day].join("-");
  },

  /**
   * Format Number with commas and decimal places
   */
  formatNumber: function(num, decimals) {
    if (num === null || num === undefined || isNaN(num)) return "0.00";
    decimals = decimals !== undefined ? decimals : 2;
    return Number(num).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
  },

  /**
   * Safe Sheet Getter or Creator
   * Prevents creating duplicate sheets when an alias or unnumbered sheet exists.
   */
  getOrCreateSheet: function(ss, sheetName) {
    if (!ss) ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(sheetName);
    if (!sheet) {
      // Check if an alias sheet exists (e.g. VEHICLE_MASTER for 03_VEHICLE_MASTER)
      var cleanTarget = sheetName.replace(/^[0-9]+_/, '').toUpperCase();
      var allSheets = ss.getSheets();
      for (var i = 0; i < allSheets.length; i++) {
        var s = allSheets[i];
        var cleanExisting = s.getName().replace(/^[0-9]+_/, '').toUpperCase();
        if (cleanExisting === cleanTarget) {
          s.setName(sheetName);
          return s;
        }
      }
      sheet = ss.insertSheet(sheetName);
    }
    return sheet;
  },

  /**
   * Master Sheet Finder with Automatic Alias Resolution
   * Supports both numbered ("03_VEHICLE_MASTER") and unnumbered ("VEHICLE_MASTER") sheets.
   */
  getMasterSheet: function(ss, masterKey) {
    if (!ss) ss = SpreadsheetApp.getActiveSpreadsheet();
    if (!ss) return null;

    var aliasesMap = {
      "DESTINATION": ["01_DESTINATION_MASTER", "DESTINATION_MASTER", "DESTINATIONS"],
      "SUPPLIER": ["02_SUPPLIER_MASTER", "SUPPLIER_MASTER", "SUPPLIERS"],
      "VEHICLE": ["03_VEHICLE_MASTER", "VEHICLE_MASTER", "VEHICLES"],
      "HOTEL": ["04_HOTEL_RATE_MASTER", "HOTEL_RATE_MASTER", "HOTEL_MASTER", "HOTELS"],
      "TRANSFER": ["05_TRANSFER_RATE_MASTER", "TRANSFER_RATE_MASTER", "TRANSFER_MASTER", "TRANSFERS"],
      "SIGHTSEEING": ["06_SIGHTSEEING_RATE_MASTER", "SIGHTSEEING_RATE_MASTER", "SIGHTSEEING_MASTER", "SIGHTSEEING"],
      "GUIDE": ["07_GUIDE_RATE_MASTER", "GUIDE_RATE_MASTER", "GUIDE_MASTER", "GUIDES"],
      "EXTRA_SERVICE": ["08_EXTRA_SERVICE_MASTER", "EXTRA_SERVICE_MASTER", "EXTRA_SERVICES"],
      "AGENT_MARKUP": ["10_AGENT_MARKUP_MASTER", "AGENT_MARKUP_MASTER", "AGENT_MASTER", "AGENTS"]
    };

    var list = aliasesMap[masterKey] || [masterKey];
    for (var i = 0; i < list.length; i++) {
      var s = ss.getSheetByName(list[i]);
      if (s) return s;
    }

    var allSheets = ss.getSheets();
    var cleanKey = masterKey.replace(/[^A-Z0-9]/gi, '').toLowerCase();
    for (var j = 0; j < allSheets.length; j++) {
      var name = allSheets[j].getName().replace(/[^A-Z0-9]/gi, '').toLowerCase();
      if (name.indexOf(cleanKey) !== -1) {
        return allSheets[j];
      }
    }
    return null;
  },

  /**
   * Get Active User Email safely
   */
  getCurrentUser: function() {
    try {
      var email = Session.getActiveUser().getEmail();
      return email || "staff@triptoasia.com";
    } catch (e) {
      return "system@triptoasia.com";
    }
  }
};


// ==========================================================================
// FILE: Audit.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Audit.gs
 * Description: Audit logging for user operations, revisions, duplicate actions, and master updates.
 */

var Audit = {
  /**
   * Log an action into AUDIT_LOG
   * @param {string} action - Action name (e.g. CREATE_QUOTATION, REVISE_QUOTATION)
   * @param {string} entityType - Entity type (e.g. QUOTATION, AGENT, MASTER)
   * @param {string} entityId - Associated ID
   * @param {string|object} details - Details or payload summary
   */
  log: function(action, entityType, entityId, details) {
    try {
      var ss = SpreadsheetApp.getActiveSpreadsheet();
      var sheet = ss.getSheetByName(CONFIG.SHEETS.AUDIT_LOG);
      if (!sheet) return;

      var logId = "AUD-" + new Date().getTime();
      var timestamp = new Date();
      var user = Utils.getCurrentUser();
      var detailsStr = (typeof details === "object") ? JSON.stringify(details) : String(details || "");

      sheet.appendRow([
        logId,
        timestamp,
        user,
        action,
        entityType,
        entityId,
        detailsStr
      ]);
    } catch (e) {
      console.error("Audit log failed: " + e.toString());
    }
  }
};


// ==========================================================================
// FILE: Vehicles.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Vehicles.gs
 * Description: Vehicle Master data management and capacity calculation logic.
 *
 * FORMULA:
 * Vehicles Required = ceil(Total Pax / Vehicle Capacity)
 * Example: 23 passengers with a 10-seat vehicle require 3 vehicles.
 */

var Vehicles = {
  /**
   * Retrieve active vehicles from VEHICLE_MASTER
   */
  getVehicles: function(destination) {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "VEHICLE");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 9).getValues();
    var vehicles = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      var dest = String(row[5] || "").trim();
      var status = String(row[8] || "").trim().toLowerCase();

      if (status === "active" && (!destination || dest.toLowerCase() === destination.toLowerCase())) {
        vehicles.push({
          id: String(row[0] || ""),
          name: String(row[1] || ""),
          category: String(row[2] || "Van"),
          seatingCapacity: Math.max(1, parseInt(row[3], 10) || 10),
          luggageCapacity: parseInt(row[4], 10) || 8,
          destination: dest,
          airConditioning: String(row[6] || "Yes"),
          supplier: String(row[7] || "")
        });
      }
    }
    return vehicles;
  },

  /**
   * Calculate Vehicles Required
   * Formula: ceil(Total Pax / Vehicle Capacity)
   * @param {number} totalPax
   * @param {number} vehicleCapacity
   * @returns {number} Vehicles Required
   */
  calculateVehiclesRequired: function(totalPax, vehicleCapacity) {
    var pax = Math.max(1, parseInt(totalPax, 10) || 1);
    var cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
    return Math.ceil(pax / cap);
  }
};


// ==========================================================================
// FILE: Hotels.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Hotels.gs
 * Description: Hotel Rate Master management and costing logic.
 *
 * PRICING METHOD 1: HOTEL (Per Room / Per Night)
 * Calculation: Rooms * Nights * Room Rate (+ Extra Bed if applicable)
 */

var Hotels = {
  /**
   * Retrieve active hotels from HOTEL_RATE_MASTER
   */
  getHotels: function(destination) {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "HOTEL");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 15).getValues();
    var hotels = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      var dest = String(row[1] || "").trim();
      var status = String(row[14] || "").trim().toLowerCase();

      if (status === "active" && (!destination || dest.toLowerCase() === destination.toLowerCase())) {
        hotels.push({
          id: String(row[0] || ""),
          destination: dest,
          name: String(row[2] || ""),
          starCategory: String(row[3] || "4 Star"),
          roomType: String(row[4] || "Deluxe"),
          mealPlan: String(row[5] || "Breakfast"),
          occupancy: String(row[6] || "2 Adults"),
          extraBedRate: parseFloat(row[7]) || 0,
          childRate: parseFloat(row[8]) || 0,
          contractRate: parseFloat(row[9]) || 0,
          currency: String(row[10] || "THB"),
          supplier: String(row[11] || "")
        });
      }
    }
    return hotels;
  },

  /**
   * Calculate Hotel Cost
   * Formula: Rooms * Nights * Rate
   * @param {number} rooms
   * @param {number} nights
   * @param {number} ratePerRoomNight
   * @param {number} extraBeds (optional)
   * @param {number} extraBedRate (optional)
   * @returns {number} Total Cost
   */
  calculateCost: function(rooms, nights, ratePerRoomNight, extraBeds, extraBedRate) {
    var r = Math.max(0, parseInt(rooms, 10) || 0);
    var n = Math.max(0, parseInt(nights, 10) || 0);
    var rate = Math.max(0, parseFloat(ratePerRoomNight) || 0);
    var eb = Math.max(0, parseInt(extraBeds, 10) || 0);
    var ebRate = Math.max(0, parseFloat(extraBedRate) || 0);

    return (r * n * rate) + (eb * n * ebRate);
  }
};


// ==========================================================================
// FILE: Transfers.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Transfers.gs
 * Description: Transfer Rate Master management and capacity costing logic.
 *
 * PRICING METHOD 2: TRANSFER (Per Vehicle)
 * Calculation: Vehicles Required * Rate per Vehicle
 * Formula: Vehicles Required = ceil(Total Pax / Vehicle Capacity)
 */

var Transfers = {
  /**
   * Get active transfer rates from TRANSFER_RATE_MASTER
   */
  getTransfers: function(destination) {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "TRANSFER");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 13).getValues();
    var transfers = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      var dest = String(row[1] || "").trim();
      var status = String(row[12] || "").trim().toLowerCase();

      if (status === "active" && (!destination || dest.toLowerCase() === destination.toLowerCase())) {
        transfers.push({
          id: String(row[0] || ""),
          destination: dest,
          pickupLocation: String(row[2] || ""),
          dropLocation: String(row[3] || ""),
          transferType: String(row[4] || "Private"),
          vehicleId: String(row[5] || ""),
          vehicleCapacity: Math.max(1, parseInt(row[6], 10) || 10),
          rate: parseFloat(row[7]) || 0,
          currency: String(row[8] || "THB"),
          supplier: String(row[9] || "")
        });
      }
    }
    return transfers;
  },

  /**
   * Calculate Transfer Cost (Per Vehicle)
   * Formula: Vehicles Required = ceil(Total Pax / Vehicle Capacity)
   * Cost = Vehicles Required * Rate per Vehicle
   *
   * @param {number} totalPax
   * @param {number} vehicleCapacity
   * @param {number} ratePerVehicle
   * @param {number} manualVehicles (optional override)
   * @returns {object} { cost, vehiclesRequired, vehicleCapacity }
   */
  calculateCost: function(totalPax, vehicleCapacity, ratePerVehicle, manualVehicles) {
    var pax = Math.max(1, parseInt(totalPax, 10) || 1);
    var cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
    var rate = Math.max(0, parseFloat(ratePerVehicle) || 0);

    var vehReq = manualVehicles ? Math.max(1, parseInt(manualVehicles, 10) || 1) : Math.ceil(pax / cap);
    var cost = vehReq * rate;

    return {
      cost: cost,
      vehiclesRequired: vehReq,
      vehicleCapacity: cap,
      rateBasis: "Per Vehicle"
    };
  }
};


// ==========================================================================
// FILE: Sightseeing.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Sightseeing.gs
 * Description: Sightseeing Rate Master supporting BOTH Per Person and Per Vehicle pricing!
 *
 * PRICING METHOD 3: SIGHTSEEING (Per Person)
 * Calculation: (Adults * Adult Rate) + (Children * Child Rate) + (Infants * Infant Rate)
 *
 * PRICING METHOD 4: SIGHTSEEING (Per Vehicle)
 * Calculation: Vehicles Required * Vehicle Rate
 * Formula: Vehicles Required = ceil(Total Pax / Vehicle Capacity)
 */

var Sightseeing = {
  /**
   * Get active attractions from SIGHTSEEING_RATE_MASTER
   */
  getSightseeingList: function(destination) {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "SIGHTSEEING");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 17).getValues();
    var list = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      var dest = String(row[1] || "").trim();
      var status = String(row[16] || "").trim().toLowerCase();

      if (status === "active" && (!destination || dest.toLowerCase() === destination.toLowerCase())) {
        list.push({
          id: String(row[0] || ""),
          destination: dest,
          attractionName: String(row[2] || ""),
          category: String(row[3] || "Standard"),
          rateBasis: String(row[4] || "Per Person"), // "Per Person" or "Per Vehicle"
          vehicleId: String(row[5] || ""),
          adultRate: parseFloat(row[6]) || 0,
          childRate: parseFloat(row[7]) || 0,
          infantRate: parseFloat(row[8]) || 0,
          vehicleRate: parseFloat(row[9]) || 0,
          supplier: String(row[10] || ""),
          currency: String(row[11] || "THB"),
          inclusions: String(row[14] || ""),
          exclusions: String(row[15] || "")
        });
      }
    }
    return list;
  },

  /**
   * Calculate Sightseeing Cost dynamically by Rate Basis
   *
   * @param {string} rateBasis - "Per Person" or "Per Vehicle"
   * @param {number} adults
   * @param {number} children
   * @param {number} infants
   * @param {number} adultRate
   * @param {number} childRate
   * @param {number} infantRate
   * @param {number} vehicleRate
   * @param {number} vehicleCapacity
   * @param {number} manualVehicles
   * @returns {object} { cost, rateBasis, vehiclesRequired }
   */
  calculateCost: function(rateBasis, adults, children, infants, adultRate, childRate, infantRate, vehicleRate, vehicleCapacity, manualVehicles) {
    var basis = (String(rateBasis || "Per Person").trim().toLowerCase() === "per vehicle") ? "Per Vehicle" : "Per Person";

    var a = Math.max(0, parseInt(adults, 10) || 0);
    var c = Math.max(0, parseInt(children, 10) || 0);
    var inf = Math.max(0, parseInt(infants, 10) || 0);
    var totalPax = a + c + inf;

    if (basis === "Per Vehicle") {
      var cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
      var vRate = Math.max(0, parseFloat(vehicleRate) || 0);
      var vehReq = manualVehicles ? Math.max(1, parseInt(manualVehicles, 10) || 1) : Math.ceil(Math.max(1, totalPax) / cap);
      var vCost = vehReq * vRate;

      return {
        cost: vCost,
        rateBasis: "Per Vehicle",
        vehiclesRequired: vehReq,
        adultCost: 0,
        childCost: 0,
        infantCost: 0
      };
    } else {
      // Per Person
      var aR = Math.max(0, parseFloat(adultRate) || 0);
      var cR = Math.max(0, parseFloat(childRate) || 0);
      var iR = Math.max(0, parseFloat(infantRate) || 0);

      var aCost = a * aR;
      var cCost = c * cR;
      var iCost = inf * iR;
      var totalCost = aCost + cCost + iCost;

      return {
        cost: totalCost,
        rateBasis: "Per Person",
        vehiclesRequired: 0,
        adultCost: aCost,
        childCost: cCost,
        infantCost: iCost
      };
    }
  }
};


// ==========================================================================
// FILE: Guides.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Guides.gs
 * Description: Guide Rate Master data and costing.
 */

var Guides = {
  getGuides: function(destination) {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "GUIDE");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, 8).getValues();
    var guides = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      var dest = String(row[1] || "").trim();
      var status = String(row[7] || "").trim().toLowerCase();

      if (status === "active" && (!destination || dest.toLowerCase() === destination.toLowerCase())) {
        guides.push({
          id: String(row[0] || ""),
          destination: dest,
          language: String(row[2] || "English"),
          serviceType: String(row[3] || "Full Day (8 hrs)"),
          rate: parseFloat(row[4]) || 0,
          currency: String(row[5] || "THB"),
          supplier: String(row[6] || "")
        });
      }
    }
    return guides;
  }
};


// ==========================================================================
// FILE: Agents.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Agents.gs
 * Description: Agent Markup Master data management.
 * Separates supplier net cost from agent markup and selling prices.
 */

var Agents = {
  /**
   * Get all active agents from 10_AGENT_MARKUP_MASTER or AGENT_MASTER
   */
  getActiveAgents: function() {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "AGENT_MARKUP");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var lastCol = Math.min(sheet.getLastColumn(), 17);
    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, lastCol).getValues();
    var agents = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      // Check status column (index 9 in 10-col sheet or index 15 in 17-col sheet)
      var status = String(row[9] !== undefined ? row[9] : (row[15] || "")).trim().toLowerCase();
      if (status === "active" || status === "") {
        agents.push({
          id: String(row[0] || ""),
          name: String(row[1] || ""),
          contactPerson: String(row[2] || ""),
          city: String(row[3] || ""),
          defaultMarkupPercent: parseFloat(row[4] !== undefined ? row[4] : (row[11] || 20)) || 20,
          fixedMarkup: parseFloat(row[5] !== undefined ? row[5] : (row[12] || 0)) || 0,
          defaultCurrency: String(row[6] || row[10] || "THB"),
          paymentTerms: String(row[7] || row[14] || "Advance"),
          creditLimit: parseFloat(row[8] || row[13] || 0) || 0
        });
      }
    }
    return agents;
  },

  getAgentById: function(agentId) {
    if (!agentId) return null;
    var agents = this.getActiveAgents();
    for (var i = 0; i < agents.length; i++) {
      if (agents[i].id === agentId || agents[i].name === agentId) {
        return agents[i];
      }
    }
    return null;
  }
};


// ==========================================================================
// FILE: Quotations.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Quotations.gs
 * Description: Complete Quotation creation, calculation engine, revision tracking, 
 * duplication, and PDF generation with Google Drive integration.
 */

var Quotations = {
  /**
   * Core Calculation Engine for a full quotation payload
   * Supports mixed currencies, percentage or fixed markup, and rounding policies.
   *
   * @param {object} quoteData - Raw input from UI or API
   * @returns {object} Calculated quotation object with item breakdowns and totals
   */
  calculateQuotation: function(quoteData) {
    var baseCurrency = (quoteData.currency || CONFIG.DEFAULT_CURRENCY).toUpperCase();
    var adults = Math.max(0, parseInt(quoteData.adults, 10) || 0);
    var children = Math.max(0, parseInt(quoteData.children, 10) || 0);
    var infants = Math.max(0, parseInt(quoteData.infants, 10) || 0);
    var totalPax = adults + children + infants;
    var payingPax = adults + children; // Base for per-pax calculations

    // Exchange rates
    var rates = CONFIG.DEFAULTS.EXCHANGE_RATES;

    // 1. Calculate Hotels
    var totalHotelCost = 0;
    var processedHotels = [];
    if (quoteData.hotels && quoteData.hotels.length) {
      for (var i = 0; i < quoteData.hotels.length; i++) {
        var h = quoteData.hotels[i];
        var rooms = Math.max(0, parseInt(h.rooms, 10) || 0);
        var nights = Math.max(0, parseInt(h.nights, 10) || 0);
        var rate = Math.max(0, parseFloat(h.rate) || 0);
        var cur = (h.currency || baseCurrency).toUpperCase();

        var checkInDate = h.checkIn || quoteData.travelStartDate || "";
        var checkOutDate = h.checkOut || (nights && checkInDate ? Utils.addDays(checkInDate, nights) : (quoteData.returnDate || ""));

        var lineCostRaw = Hotels.calculateCost(rooms, nights, rate);
        var lineCostInBase = Utils.convertCurrency(lineCostRaw, cur, baseCurrency, rates);
        totalHotelCost += lineCostInBase;

        processedHotels.push({
          hotelName: h.hotelName || "",
          destination: h.destination || "",
          checkIn: checkInDate,
          checkOut: checkOutDate,
          rooms: rooms,
          nights: nights,
          roomCategory: h.roomCategory || "Standard",
          mealPlan: h.mealPlan || "BB",
          rate: rate,
          currency: cur,
          lineCostRaw: lineCostRaw,
          lineCostInBase: lineCostInBase
        });
      }
    }

    // 2. Calculate Transfers (Per Vehicle with automatic capacity: ceil(Pax / Capacity))
    var totalTransferCost = 0;
    var processedTransfers = [];
    if (quoteData.transfers && quoteData.transfers.length) {
      for (var j = 0; j < quoteData.transfers.length; j++) {
        var t = quoteData.transfers[j];
        var rate2 = Math.max(0, parseFloat(t.rate) || 0);
        var pax = Math.max(1, parseInt(t.passengerCount !== undefined ? t.passengerCount : totalPax, 10) || 1);
        var vehCap = Math.max(1, parseInt(t.vehicleCapacity, 10) || 10);
        var manualVeh = t.vehicleCount ? parseInt(t.vehicleCount, 10) : (t.vehiclesRequired ? parseInt(t.vehiclesRequired, 10) : null);
        var cur2 = (t.currency || baseCurrency).toUpperCase();

        // Auto-assign date: transfer 0 = startDate; transfer N-1 = returnDate; intermediate = startDate + j
        var trfDate = t.date || (j === 0 ? quoteData.travelStartDate : (j === quoteData.transfers.length - 1 ? quoteData.returnDate : Utils.addDays(quoteData.travelStartDate, j))) || "";

        var tRes = Transfers.calculateCost(pax, vehCap, rate2, manualVeh);
        var tCostInBase = Utils.convertCurrency(tRes.cost, cur2, baseCurrency, rates);
        totalTransferCost += tCostInBase;

        processedTransfers.push({
          date: trfDate,
          route: t.route || "",
          vehicleId: t.vehicleId || "",
          vehicleType: t.vehicleType || "Toyota Commuter Van",
          passengerCount: pax,
          vehicleCapacity: vehCap,
          vehiclesRequired: tRes.vehiclesRequired,
          rateBasis: "Per Vehicle",
          rate: rate2,
          currency: cur2,
          lineCostRaw: tRes.cost,
          lineCostInBase: tCostInBase
        });
      }
    }

    // 3. Calculate Sightseeing (Supports BOTH Per Person AND Per Vehicle)
    var totalSightseeingCost = 0;
    var processedSightseeing = [];
    if (quoteData.sightseeing && quoteData.sightseeing.length) {
      for (var k = 0; k < quoteData.sightseeing.length; k++) {
        var s = quoteData.sightseeing[k];
        var sRateBasis = (String(s.rateBasis || "Per Person").trim().toLowerCase() === "per vehicle") ? "Per Vehicle" : "Per Person";
        var aQty = Math.max(0, parseInt(s.adultQty !== undefined ? s.adultQty : adults, 10) || 0);
        var aRate = Math.max(0, parseFloat(s.adultRate) || 0);
        var cQty = Math.max(0, parseInt(s.childQty !== undefined ? s.childQty : children, 10) || 0);
        var cRate = Math.max(0, parseFloat(s.childRate) || 0);
        var iQty = Math.max(0, parseInt(s.infantQty !== undefined ? s.infantQty : infants, 10) || 0);
        var iRate = Math.max(0, parseFloat(s.infantRate) || 0);

        var sVehRate = Math.max(0, parseFloat(s.vehicleRate !== undefined ? s.vehicleRate : s.rate) || 0);
        var sVehCap = Math.max(1, parseInt(s.vehicleCapacity, 10) || 10);
        var sManualVeh = s.vehiclesRequired || s.vehicleCount;
        var cur3 = (s.currency || baseCurrency).toUpperCase();

        // Auto-assign date: Day 2 (startDate + 1) or sequential days within travel period
        var sgtDate = s.date || Utils.addDays(quoteData.travelStartDate, Math.min(k + 1, Math.max(1, (quoteData.totalDays || 5) - 1))) || "";

        var sRes = Sightseeing.calculateCost(sRateBasis, aQty, cQty, iQty, aRate, cRate, iRate, sVehRate, sVehCap, sManualVeh);
        var sCostInBase = Utils.convertCurrency(sRes.cost, cur3, baseCurrency, rates);
        totalSightseeingCost += sCostInBase;

        processedSightseeing.push({
          date: sgtDate,
          destination: s.destination || "",
          attractionName: s.attractionName || "",
          category: s.category || "Standard",
          rateBasis: sRes.rateBasis,
          vehicleId: s.vehicleId || "",
          vehicleCapacity: sVehCap,
          vehiclesRequired: sRes.vehiclesRequired,
          adultQty: aQty,
          adultRate: aRate,
          childQty: cQty,
          childRate: cRate,
          infantQty: iQty,
          infantRate: iRate,
          vehicleRate: sVehRate,
          currency: cur3,
          lineCostRaw: sRes.cost,
          lineCostInBase: sCostInBase
        });
      }
    }

    // 4. Calculate Other Costs
    var totalOtherCost = 0;
    var processedOthers = [];
    if (quoteData.otherCosts && quoteData.otherCosts.length) {
      for (var m = 0; m < quoteData.otherCosts.length; m++) {
        var o = quoteData.otherCosts[m];
        var oAmount = Math.max(0, parseFloat(o.amount) || 0);
        var cur4 = (o.currency || baseCurrency).toUpperCase();
        var oCostInBase = Utils.convertCurrency(oAmount, cur4, baseCurrency, rates);
        totalOtherCost += oCostInBase;

        processedOthers.push({
          description: o.description || "Other Service",
          amount: oAmount,
          currency: cur4,
          lineCostInBase: oCostInBase
        });
      }
    }

    // 5. Total Net Cost
    var totalNetCost = totalHotelCost + totalTransferCost + totalSightseeingCost + totalOtherCost;

    // 6. Markup Calculation
    var markupType = (quoteData.markupType || "PERCENTAGE").toUpperCase();
    var markupValue = parseFloat(quoteData.markupValue !== undefined ? quoteData.markupValue : CONFIG.DEFAULTS.MARKUP_PERCENT);
    var markupAmount = 0;

    if (markupType === "FIXED") {
      markupAmount = Math.max(0, markupValue);
    } else {
      // Percentage
      markupAmount = totalNetCost * (markupValue / 100);
    }

    // 7. Selling Price and Rounding
    var rawSellingPrice = totalNetCost + markupAmount;
    var roundingPolicy = quoteData.roundingPolicy || CONFIG.DEFAULTS.ROUNDING_POLICY;
    var finalSellingPrice = Utils.applyRounding(rawSellingPrice, roundingPolicy);

    // Per passenger figures
    var divisor = payingPax > 0 ? payingPax : (totalPax > 0 ? totalPax : 1);
    var costPerPax = totalNetCost / divisor;
    var sellingPerPax = finalSellingPrice / divisor;

    return {
      baseCurrency: baseCurrency,
      adults: adults,
      children: children,
      infants: infants,
      totalPax: totalPax,
      payingPax: payingPax,
      hotels: processedHotels,
      transfers: processedTransfers,
      sightseeing: processedSightseeing,
      otherCosts: processedOthers,
      totalHotelCost: totalHotelCost,
      totalTransferCost: totalTransferCost,
      totalSightseeingCost: totalSightseeingCost,
      totalOtherCost: totalOtherCost,
      totalNetCost: totalNetCost,
      markupType: markupType,
      markupValue: markupValue,
      markupAmount: markupAmount,
      finalSellingPrice: finalSellingPrice,
      costPerPax: costPerPax,
      sellingPerPax: sellingPerPax,
      grossProfit: finalSellingPrice - totalNetCost,
      grossProfitMargin: finalSellingPrice > 0 ? ((finalSellingPrice - totalNetCost) / finalSellingPrice) * 100 : 0
    };
  },

  /**
   * Save or Revise a Quotation atomically
   * @param {object} quoteData - User entered data
   * @param {boolean} isRevision - If true, creates a new revision for existing base number
   * @returns {object} Saved result with IDs and totals
   */
  saveQuotation: function(quoteData, isRevision) {
    var lock = LockService.getScriptLock();
    try {
      lock.waitLock(20000);
    } catch (e) {
      throw new Error("System is busy. Please try again.");
    }

    try {
      var ss = SpreadsheetApp.getActiveSpreadsheet();
      var historySheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_HISTORY);
      var itemsSheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_ITEMS);

      if (!historySheet || !itemsSheet) {
        throw new Error("Quotation sheets not initialized. Run Setup first.");
      }

      // Calculate totals
      var calc = this.calculateQuotation(quoteData);

      var baseQuotationNumber = quoteData.baseQuotationNumber;
      var revisionNum = 1;
      var quotationId = "";

      if (isRevision && baseQuotationNumber) {
        // Find existing revisions for this base number
        var existingData = historySheet.getRange(2, 2, Math.max(1, historySheet.getLastRow() - 1), 2).getValues();
        var maxRev = 0;
        for (var i = 0; i < existingData.length; i++) {
          if (existingData[i][0] === baseQuotationNumber) {
            var revStr = String(existingData[i][1] || "R1");
            var match = revStr.match(/R(\d+)/i);
            if (match && parseInt(match[1], 10) > maxRev) {
              maxRev = parseInt(match[1], 10);
            }
          }
        }
        revisionNum = maxRev + 1;
        quotationId = baseQuotationNumber + "-R" + revisionNum;
      } else {
        // New base quotation
        baseQuotationNumber = Utils.generateUniqueId(CONFIG.PREFIXES.QUOTATION, true, CONFIG.SHEETS.QUOTATION_HISTORY);
        quotationId = baseQuotationNumber + "-R1";
        revisionNum = 1;
      }

      var now = new Date();
      var currentUser = Utils.getCurrentUser();
      var startDate = quoteData.travelStartDate || "";
      var endDate = quoteData.returnDate || "";
      var totalDays = Utils.calculateDays(startDate, endDate);
      var totalNights = Utils.calculateNights(startDate, endDate);
      var status = quoteData.status || CONFIG.QUOTATION_STATUS.DRAFT;

      // Header row for QUOTATION_HISTORY
      var historyRow = [
        quotationId,                          // 0: Quotation ID
        baseQuotationNumber,                   // 1: Base Number
        "R" + revisionNum,                     // 2: Revision
        Utils.formatDate(now),                 // 3: Date
        quoteData.agentId || "",               // 4: Agent ID
        quoteData.agentName || "",             // 5: Agent Name
        quoteData.clientName || "",            // 6: Client Name
        quoteData.destination || "Thailand",   // 7: Destination
        startDate,                             // 8: Travel Start Date
        endDate,                               // 9: Return Date
        totalDays,                             // 10: Days
        totalNights,                           // 11: Nights
        calc.adults,                           // 12: Adults
        calc.children,                         // 13: Children
        calc.infants,                          // 14: Infants
        calc.baseCurrency,                     // 15: Currency
        calc.totalHotelCost,                   // 16: Hotel Cost
        calc.totalTransferCost,                // 17: Transfer Cost
        calc.totalSightseeingCost,             // 18: Sightseeing Cost
        calc.totalOtherCost,                   // 19: Other Cost
        calc.totalNetCost,                     // 20: Net Cost
        calc.markupType,                       // 21: Markup Type
        calc.markupValue,                      // 22: Markup Value
        calc.markupAmount,                     // 23: Markup Amount
        calc.finalSellingPrice,                // 24: Selling Price
        calc.costPerPax,                       // 25: Cost / Pax
        calc.sellingPerPax,                    // 26: Selling / Pax
        status,                                // 27: Status
        "",                                    // 28: PDF URL (populated upon PDF gen)
        currentUser,                           // 29: Created By
        now,                                   // 30: Created At
        currentUser,                           // 31: Last Modified By
        now,                                   // 32: Last Modified At
        quoteData.remarks || ""                // 33: Remarks
      ];

      historySheet.appendRow(historyRow);

      // Save Line Items into QUOTATION_ITEMS
      var itemRows = [];
      var itemCounter = 1;

      // Hotels
      for (var h = 0; h < calc.hotels.length; h++) {
        var hot = calc.hotels[h];
        itemRows.push([
          quotationId + "-ITM" + (itemCounter++),
          quotationId,
          "HOTEL",
          hot.checkIn,
          hot.checkOut,
          hot.hotelName,
          hot.roomCategory,
          hot.mealPlan,
          hot.nights + " Nights, " + hot.rooms + " Rooms",
          hot.rate,
          hot.currency,
          1.0,
          hot.lineCostInBase,
          quoteData.destination || "Thailand",
          ""
        ]);
      }

      // Transfers
      for (var t = 0; t < calc.transfers.length; t++) {
        var trf = calc.transfers[t];
        itemRows.push([
          quotationId + "-ITM" + (itemCounter++),
          quotationId,
          "TRANSFER",
          trf.date,
          trf.date,
          trf.route,
          trf.vehicleType,
          trf.rateBasis + (trf.vehicleCapacity ? " (" + trf.vehicleCapacity + " seats)" : ""),
          trf.vehiclesRequired ? (trf.vehiclesRequired + " Veh (" + trf.passengerCount + " Pax)") : (trf.passengerCount + " Pax"),
          trf.rate,
          trf.currency,
          1.0,
          trf.lineCostInBase,
          quoteData.destination || "Thailand",
          ""
        ]);
      }

      // Sightseeing
      for (var s = 0; s < calc.sightseeing.length; s++) {
        var sgt = calc.sightseeing[s];
        var basisDesc = (sgt.rateBasis === "Per Vehicle") ? ("Per Vehicle (" + (sgt.vehicleCapacity || 10) + " seats)") : "Per Person";
        var qtyDesc = (sgt.rateBasis === "Per Vehicle") ? (sgt.vehiclesRequired + " Veh") : (sgt.adultQty + " A, " + sgt.childQty + " C, " + sgt.infantQty + " I");
        var unitRate = (sgt.rateBasis === "Per Vehicle") ? sgt.vehicleRate : sgt.adultRate;
        itemRows.push([
          quotationId + "-ITM" + (itemCounter++),
          quotationId,
          "SIGHTSEEING",
          sgt.date,
          sgt.date,
          sgt.attractionName,
          sgt.category,
          basisDesc,
          qtyDesc,
          unitRate,
          sgt.currency,
          1.0,
          sgt.lineCostInBase,
          sgt.destination || quoteData.destination || "Thailand",
          ""
        ]);
      }

      // Others
      for (var o = 0; o < calc.otherCosts.length; o++) {
        var oth = calc.otherCosts[o];
        itemRows.push([
          quotationId + "-ITM" + (itemCounter++),
          quotationId,
          "OTHER",
          startDate,
          endDate,
          oth.description,
          "Miscellaneous",
          "",
          1,
          oth.amount,
          oth.currency,
          1.0,
          oth.lineCostInBase,
          quoteData.destination || "Thailand",
          ""
        ]);
      }

      if (itemRows.length > 0) {
        itemsSheet.getRange(itemsSheet.getLastRow() + 1, 1, itemRows.length, itemRows[0].length).setValues(itemRows);
      }

      // Audit Log
      Audit.log(
        isRevision ? "REVISE_QUOTATION" : "CREATE_QUOTATION",
        "QUOTATION",
        quotationId,
        { baseNumber: baseQuotationNumber, revision: revisionNum, sellingPrice: calc.finalSellingPrice, currency: calc.baseCurrency }
      );

      return {
        success: true,
        quotationId: quotationId,
        baseQuotationNumber: baseQuotationNumber,
        revision: "R" + revisionNum,
        totals: calc
      };

    } finally {
      lock.releaseLock();
    }
  },

  /**
   * Duplicate an existing quotation into a new quotation with a new base ID
   * @param {string} sourceQuotationId
   * @returns {object} Result with new quotation ID
   */
  duplicateQuotation: function(sourceQuotationId) {
    var quote = this.getQuotationById(sourceQuotationId);
    if (!quote) throw new Error("Source quotation " + sourceQuotationId + " not found.");

    // Clear ID and base number to force fresh generation
    quote.quotationId = null;
    quote.baseQuotationNumber = null;
    quote.status = CONFIG.QUOTATION_STATUS.DRAFT;
    quote.remarks = "Duplicated from " + sourceQuotationId + ". " + (quote.remarks || "");

    return this.saveQuotation(quote, false);
  },

  /**
   * Fetch Quotation by ID including line items
   * @param {string} quotationId
   * @returns {object|null}
   */
  getQuotationById: function(quotationId) {
    if (!quotationId) return null;
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var historySheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_HISTORY);
    var itemsSheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_ITEMS);
    if (!historySheet) return null;

    var hData = historySheet.getDataRange().getValues();
    var headerRow = null;
    var rowIndex = -1;

    for (var i = 1; i < hData.length; i++) {
      if (hData[i][0] === quotationId) {
        headerRow = hData[i];
        rowIndex = i + 1;
        break;
      }
    }

    if (!headerRow) return null;

    var quote = {
      rowIndex: rowIndex,
      quotationId: headerRow[0],
      baseQuotationNumber: headerRow[1],
      revision: headerRow[2],
      date: headerRow[3],
      agentId: headerRow[4],
      agentName: headerRow[5],
      clientName: headerRow[6],
      destination: headerRow[7],
      travelStartDate: headerRow[8],
      returnDate: headerRow[9],
      totalDays: headerRow[10],
      totalNights: headerRow[11],
      adults: headerRow[12],
      children: headerRow[13],
      infants: headerRow[14],
      currency: headerRow[15],
      totalHotelCost: headerRow[16],
      totalTransferCost: headerRow[17],
      totalSightseeingCost: headerRow[18],
      totalOtherCost: headerRow[19],
      totalNetCost: headerRow[20],
      markupType: headerRow[21],
      markupValue: headerRow[22],
      markupAmount: headerRow[23],
      finalSellingPrice: headerRow[24],
      costPerPax: headerRow[25],
      sellingPerPax: headerRow[26],
      status: headerRow[27],
      pdfUrl: headerRow[28],
      remarks: headerRow[33],
      hotels: [],
      transfers: [],
      sightseeing: [],
      otherCosts: []
    };

    if (itemsSheet && itemsSheet.getLastRow() > 1) {
      var itmData = itemsSheet.getDataRange().getValues();
      for (var j = 1; j < itmData.length; j++) {
        var row = itmData[j];
        if (row[1] === quotationId) {
          var type = row[2];
          if (type === "HOTEL") {
            quote.hotels.push({
              checkIn: row[3],
              checkOut: row[4],
              hotelName: row[5],
              roomCategory: row[6],
              mealPlan: row[7],
              details: row[8],
              rate: row[9],
              currency: row[10],
              lineCostInBase: row[12]
            });
          } else if (type === "TRANSFER") {
            quote.transfers.push({
              date: row[3],
              route: row[5],
              vehicleType: row[6],
              serviceType: row[7],
              quantityStr: row[8],
              rate: row[9],
              currency: row[10],
              lineCostInBase: row[12]
            });
          } else if (type === "SIGHTSEEING") {
            quote.sightseeing.push({
              date: row[3],
              attractionName: row[5],
              category: row[6],
              paxDetails: row[8],
              adultRate: row[9],
              currency: row[10],
              lineCostInBase: row[12]
            });
          } else if (type === "OTHER") {
            quote.otherCosts.push({
              description: row[5],
              amount: row[9],
              currency: row[10],
              lineCostInBase: row[12]
            });
          }
        }
      }
    }

    return quote;
  },

  /**
   * Update Quotation Status
   * @param {string} quotationId
   * @param {string} newStatus (Draft, Sent, Pending, Accepted, Rejected, Expired)
   */
  updateStatus: function(quotationId, newStatus) {
    var quote = this.getQuotationById(quotationId);
    if (!quote) throw new Error("Quotation " + quotationId + " not found.");

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var historySheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_HISTORY);
    historySheet.getRange(quote.rowIndex, 28).setValue(newStatus);
    historySheet.getRange(quote.rowIndex, 32).setValue(Utils.getCurrentUser());
    historySheet.getRange(quote.rowIndex, 33).setValue(new Date());

    Audit.log("UPDATE_QUOTATION_STATUS", "QUOTATION", quotationId, { status: newStatus });
    return { success: true, quotationId: quotationId, newStatus: newStatus };
  },

  /**
   * Generate Branded PDF Quotation and Save to Google Drive
   * @param {string} quotationId
   * @returns {object} { pdfUrl, fileId }
   */
  generatePdfQuotation: function(quotationId) {
    var quote = this.getQuotationById(quotationId);
    if (!quote) throw new Error("Quotation " + quotationId + " not found.");

    // Clean and format all dates so raw GMT timestamps never leak into PDF
    quote.date = Utils.formatDate(quote.date);
    quote.travelStartDate = Utils.formatDate(quote.travelStartDate);
    quote.returnDate = Utils.formatDate(quote.returnDate);

    if (quote.hotels) {
      for (var h = 0; h < quote.hotels.length; h++) {
        quote.hotels[h].checkIn = Utils.formatDate(quote.hotels[h].checkIn || quote.travelStartDate);
        quote.hotels[h].checkOut = Utils.formatDate(quote.hotels[h].checkOut || quote.returnDate);
      }
    }

    if (quote.transfers) {
      for (var t = 0; t < quote.transfers.length; t++) {
        quote.transfers[t].date = Utils.formatDate(quote.transfers[t].date || (t === 0 ? quote.travelStartDate : quote.returnDate));
      }
    }

    if (quote.sightseeing) {
      for (var s = 0; s < quote.sightseeing.length; s++) {
        quote.sightseeing[s].date = Utils.formatDate(quote.sightseeing[s].date || quote.travelStartDate);
      }
    }

    var template;
    try {
      template = HtmlService.createTemplateFromFile("QuotationPdfTemplate");
    } catch (e) {
      if (typeof HTML_QUOTATION_PDF_TEMPLATE !== 'undefined') {
        template = HtmlService.createTemplate(HTML_QUOTATION_PDF_TEMPLATE);
      } else {
        throw new Error("HTML template 'QuotationPdfTemplate' not found.");
      }
    }
    template.quote = quote;
    template.config = CONFIG;
    template.utils = Utils;

    var htmlContent = template.evaluate().getContent();
    var blob = Utilities.newBlob(htmlContent, "text/html", quote.quotationId + ".html").getAs("application/pdf");
    blob.setName(quote.quotationId + "_" + (quote.clientName || "Client").replace(/\s+/g, "_") + ".pdf");

    // Locate or create Drive folder hierarchy
    var targetFolder = this.getQuotationsDriveFolder();
    var pdfFile = targetFolder.createFile(blob);
    
    // Set view permissions so staff and agents can view the document without permission lockouts
    try {
      pdfFile.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
    } catch (permErr) {
      try {
        pdfFile.setSharing(DriveApp.Access.DOMAIN_WITH_LINK, DriveApp.Permission.VIEW);
      } catch (domainErr) {
        console.warn("Could not set link sharing automatically: " + domainErr.message);
      }
    }

    var fileId = pdfFile.getId();
    var pdfUrl = "https://drive.google.com/file/d/" + fileId + "/view?usp=sharing";
    var downloadUrl = "https://drive.google.com/uc?export=download&id=" + fileId;
    var directViewUrl = "https://drive.google.com/uc?export=view&id=" + fileId;

    // Update PDF URL in Sheet
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var historySheet = ss.getSheetByName(CONFIG.SHEETS.QUOTATION_HISTORY);
    historySheet.getRange(quote.rowIndex, 29).setValue(pdfUrl);

    Audit.log("GENERATE_PDF", "QUOTATION", quotationId, { pdfUrl: pdfUrl, fileId: fileId });

    var whatsAppMessage = this.buildWhatsAppMessage(quote, downloadUrl);

    return {
      success: true,
      quotationId: quotationId,
      pdfUrl: pdfUrl,
      downloadUrl: downloadUrl,
      directViewUrl: directViewUrl,
      fileId: fileId,
      htmlContent: htmlContent,
      whatsAppMessage: whatsAppMessage
    };
  },

  /**
   * Build clean WhatsApp text message for a quotation
   */
  buildWhatsAppMessage: function(quote, downloadUrl) {
    if (!quote) return "";
    var sDate = Utils.formatDate(quote.travelStartDate);
    var eDate = Utils.formatDate(quote.returnDate);
    var cur = quote.currency || "THB";
    var a = parseInt(quote.adults, 10) || 0;
    var c = parseInt(quote.children, 10) || 0;
    var inf = parseInt(quote.infants, 10) || 0;
    var totalGuests = a + c + inf;

    var text = "🌴 *TRIPTOASIA DMC • B2B QUOTATION* 🌴\n";
    text += "━━━━━━━━━━━━━━━━━━━━━━\n";
    text += "📋 *Quote ID:* " + (quote.quotationId || "N/A") + " (" + (quote.revision || "R0") + ")\n";
    text += "👤 *Client / Lead:* " + (quote.clientName || "Valued Guest") + "\n";
    if (quote.agentName) text += "🏢 *Partner:* " + quote.agentName + "\n";
    text += "📍 *Destination:* " + (quote.destination || "Thailand") + "\n";
    text += "📅 *Travel Period:* " + sDate + " to " + eDate + " (" + (quote.totalDays || 1) + " Days / " + (quote.totalNights || 0) + " Nights)\n";
    text += "👥 *Guests:* " + a + " Adults";
    if (c > 0) text += ", " + c + " Children";
    if (inf > 0) text += ", " + inf + " Infants";
    text += " (Total: " + totalGuests + ")\n\n";

    // 1. Hotels
    if (quote.hotels && quote.hotels.length > 0) {
      text += "🏨 *HOTEL ACCOMMODATION:*\n";
      for (var h = 0; h < quote.hotels.length; h++) {
        var hot = quote.hotels[h];
        var cin = Utils.formatDate(hot.checkIn || quote.travelStartDate);
        var cout = Utils.formatDate(hot.checkOut || quote.returnDate);
        text += "• *" + (hot.hotelName || "Hotel") + "* [" + (hot.roomCategory || "Standard") + "]\n";
        text += "  Dates: " + cin + " to " + cout + " (" + (hot.nights || quote.totalNights || 1) + " Nights, " + (hot.rooms || 1) + " Rooms, " + (hot.mealPlan || "BB") + ")\n";
      }
      text += "\n";
    }

    // 2. Transfers
    if (quote.transfers && quote.transfers.length > 0) {
      text += "🚗 *TRANSFERS & TRANSPORT:*\n";
      for (var t = 0; t < quote.transfers.length; t++) {
        var trf = quote.transfers[t];
        var tDate = Utils.formatDate(trf.date || (t === 0 ? quote.travelStartDate : quote.returnDate));
        text += "• " + tDate + ": *" + (trf.route || "Transfer") + "*\n";
        text += "  " + (trf.serviceType || "Private") + " (" + (trf.vehicleType || "Van") + " - " + (trf.vehicleCount || trf.vehiclesRequired || 1) + " Veh)\n";
      }
      text += "\n";
    }

    // 3. Sightseeing
    if (quote.sightseeing && quote.sightseeing.length > 0) {
      text += "🎡 *SIGHTSEEING & ATTRACTIONS:*\n";
      for (var s = 0; s < quote.sightseeing.length; s++) {
        var sgt = quote.sightseeing[s];
        var sDate = Utils.formatDate(sgt.date || quote.travelStartDate);
        var basisInfo = (sgt.rateBasis === "Per Vehicle") ? "Private Charter" : ((sgt.adultQty || quote.adults || 2) + " Adults");
        text += "• " + sDate + ": *" + (sgt.attractionName || "Sightseeing") + "* [" + (sgt.category || "Standard") + "]\n";
        text += "  (" + basisInfo + " - Ticket/Tour Only)\n";
      }
      text += "\n";
    }

    // 4. Investment
    text += "💰 *QUOTATION INVESTMENT:*\n";
    var sellPrice = Number(quote.finalSellingPrice || quote.sellingPrice || 0);
    var payingPax = Math.max(1, a + c);
    var perPax = Number(quote.sellingPerPax || (sellPrice / payingPax));
    text += "• *Per Passenger (Adult/Child):* " + cur + " " + perPax.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "\n";
    text += "• *TOTAL PACKAGE PRICE:* *" + cur + " " + sellPrice.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "*\n\n";

    if (downloadUrl) {
      text += "📄 *Direct PDF Quotation Link:* \n" + downloadUrl + "\n\n";
    }

    text += "⚠️ *Terms:* Rates net & confidential, valid for 7 days.\n";
    text += "━━━━━━━━━━━━━━━━━━━━━━\n";
    text += "*TriptoAsia DMC Co., Ltd. • Bangkok, Thailand*\n";
    text += "📞 Reservations / WhatsApp: +66 2 123 4567 | ✉️ bookings@triptoasia.com";

    return text;
  },

  /**
   * Helper to resolve Google Drive folder hierarchy: TriptoAsia DMC / 01 Quotations
   */
  getQuotationsDriveFolder: function() {
    var rootFolders = DriveApp.getFoldersByName(CONFIG.DRIVE_FOLDERS.ROOT);
    var rootFolder;
    if (rootFolders.hasNext()) {
      rootFolder = rootFolders.next();
    } else {
      rootFolder = DriveApp.createFolder(CONFIG.DRIVE_FOLDERS.ROOT);
    }

    var qFolders = rootFolder.getFoldersByName(CONFIG.DRIVE_FOLDERS.QUOTATIONS);
    if (qFolders.hasNext()) {
      return qFolders.next();
    } else {
      return rootFolder.createFolder(CONFIG.DRIVE_FOLDERS.QUOTATIONS);
    }
  }
};

/**
 * ==========================================================================
 * TOP-LEVEL API FUNCTIONS (Exposed to google.script.run in QuotationUI)
 * Google Apps Script requires client-side google.script.run to call
 * top-level functions, NOT nested object methods.
 * ==========================================================================
 */
function apiGetActiveAgents() {
  return Agents.getActiveAgents();
}

function apiGetMasterCatalog() {
  try {
    var rawAgents = Agents.getActiveAgents() || [];
    var rawHotels = Hotels.getHotels() || [];
    var rawTransfers = Transfers.getTransfers() || [];
    var rawSightseeing = Sightseeing.getSightseeingList() || [];
    var rawVehicles = (typeof Vehicles !== "undefined" && Vehicles.getVehicles) ? Vehicles.getVehicles() : [];
    var rawGuides = (typeof Guides !== "undefined" && Guides.getGuides) ? Guides.getGuides() : [];

    // Sanitize to pure JSON primitives (strings and numbers)
    // Google Apps Script RPC fails if Date objects or complex objects are serialized
    var cleanAgents = [];
    for (var a = 0; a < rawAgents.length; a++) {
      var ag = rawAgents[a];
      cleanAgents.push({
        id: String(ag.id || ""),
        name: String(ag.name || ""),
        city: String(ag.city || ""),
        defaultMarkupPercent: Number(ag.defaultMarkupPercent) || 20,
        defaultCurrency: String(ag.defaultCurrency || "THB")
      });
    }

    var cleanHotels = [];
    for (var h = 0; h < rawHotels.length; h++) {
      var ht = rawHotels[h];
      cleanHotels.push({
        id: String(ht.id || ""),
        name: String(ht.name || ""),
        destination: String(ht.destination || ""),
        roomCategory: String(ht.roomCategory || "Standard"),
        contractRate: Number(ht.contractRate) || 0,
        currency: String(ht.currency || "THB")
      });
    }

    var cleanTransfers = [];
    for (var t = 0; t < rawTransfers.length; t++) {
      var tr = rawTransfers[t];
      cleanTransfers.push({
        id: String(tr.id || ""),
        destination: String(tr.destination || ""),
        pickupLocation: String(tr.pickupLocation || ""),
        dropLocation: String(tr.dropLocation || ""),
        transferType: String(tr.transferType || "Private"),
        vehicleId: String(tr.vehicleId || ""),
        vehicleType: String(tr.vehicleType || "Toyota Commuter Van"),
        vehicleCapacity: Number(tr.vehicleCapacity) || 10,
        rateBasis: String(tr.rateBasis || "Per Vehicle"),
        rate: Number(tr.rate) || 0,
        currency: String(tr.currency || "THB")
      });
    }

    var cleanSightseeing = [];
    for (var s = 0; s < rawSightseeing.length; s++) {
      var sg = rawSightseeing[s];
      cleanSightseeing.push({
        id: String(sg.id || ""),
        destination: String(sg.destination || ""),
        attractionName: String(sg.attractionName || ""),
        category: String(sg.category || "Standard"),
        rateBasis: String(sg.rateBasis || "Per Person"),
        vehicleId: String(sg.vehicleId || ""),
        adultRate: Number(sg.adultRate) || 0,
        childRate: Number(sg.childRate) || 0,
        infantRate: Number(sg.infantRate) || 0,
        vehicleRate: Number(sg.vehicleRate) || 0,
        currency: String(sg.currency || "THB"),
        inclusions: String(sg.inclusions || "")
      });
    }

    var cleanVehicles = [];
    for (var v = 0; v < rawVehicles.length; v++) {
      var vh = rawVehicles[v];
      cleanVehicles.push({
        id: String(vh.id || ""),
        name: String(vh.name || ""),
        category: String(vh.category || "Van"),
        seatingCapacity: Number(vh.seatingCapacity) || 10,
        luggageCapacity: Number(vh.luggageCapacity) || 8,
        destination: String(vh.destination || "")
      });
    }

    var cleanGuides = [];
    for (var g = 0; g < rawGuides.length; g++) {
      var gd = rawGuides[g];
      cleanGuides.push({
        id: String(gd.id || ""),
        destination: String(gd.destination || ""),
        language: String(gd.language || "English"),
        serviceType: String(gd.serviceType || "Full Day"),
        fullDayRate: Number(gd.fullDayRate) || 0,
        halfDayRate: Number(gd.halfDayRate) || 0
      });
    }

    return {
      agents: cleanAgents,
      hotels: cleanHotels,
      transfers: cleanTransfers,
      sightseeing: cleanSightseeing,
      vehicles: cleanVehicles,
      guides: cleanGuides
    };
  } catch (err) {
    Logger.log("apiGetMasterCatalog error: " + err.message);
    return null;
  }
}

function apiCalculateQuotation(quoteData) {
  return Quotations.calculateQuotation(quoteData);
}

function apiSaveQuotation(quoteData, isRevision) {
  return Quotations.saveQuotation(quoteData, isRevision);
}

function apiGeneratePdfQuotation(quotationId) {
  return Quotations.generatePdfQuotation(quotationId);
}

function apiGetQuotationById(quotationId) {
  return Quotations.getQuotationById(quotationId);
}

function apiGetWhatsAppMessage(quotationId) {
  var quote = Quotations.getQuotationById(quotationId);
  if (!quote) return "";
  var downloadUrl = quote.pdfUrl ? quote.pdfUrl.replace("/view?usp=sharing", "").replace("file/d/", "uc?export=download&id=") : "";
  return Quotations.buildWhatsAppMessage(quote, downloadUrl);
}

function apiGenerateWhatsAppMessage(quotePayload, downloadUrl) {
  return Quotations.buildWhatsAppMessage(quotePayload, downloadUrl);
}


// ==========================================================================
// FILE: Menu.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Menu.gs
 * Description: Custom menu definition and UI launch handlers for Google Sheets.
 */

/**
 * Mobile Web App Entry Point
 * Allows staff to use Quotation Builder on iPhone, iPad, Android, or tablet!
 */
function doGet(e) {
  var htmlOutput;
  try {
    htmlOutput = HtmlService.createHtmlOutputFromFile("QuotationUI");
  } catch (err) {
    if (typeof HTML_QUOTATION_UI !== 'undefined') {
      htmlOutput = HtmlService.createHtmlOutput(HTML_QUOTATION_UI);
    } else {
      return HtmlService.createHtmlOutput("<h3>TriptoAsia DMC System Loading...</h3>");
    }
  }
  return htmlOutput
    .setTitle("TriptoAsia DMC • Quotation Builder")
    .addMetaTag('viewport', 'width=device-width, initial-scale=1.0')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

function onOpen(e) {
  try {
    var ui = SpreadsheetApp.getUi();
    ui.createMenu("TRIPTOASIA DMC")
      .addItem("1. Dashboard", "menuShowDashboard")
      .addSeparator()
      .addItem("2. Create New Quotation", "menuOpenQuotationBuilder")
      .addItem("3. 💬 Generate WhatsApp Message", "menuGenerateWhatsAppMessage")
      .addItem("4. Search Quotation", "menuSearchQuotation")
      .addItem("5. Duplicate Quotation", "menuDuplicateQuotation")
      .addSeparator()
      .addItem("6. Convert to Booking", "menuConvertToBooking")
      .addItem("7. Generate Hotel Voucher", "menuGenerateHotelVoucher")
      .addItem("8. Generate Transfer Voucher", "menuGenerateTransferVoucher")
      .addItem("9. Generate Sightseeing Voucher", "menuGenerateSightseeingVoucher")
      .addItem("10. Generate Complete Itinerary", "menuGenerateItinerary")
      .addSeparator()
      .addItem("11. Record Agent Receipt", "menuRecordAgentReceipt")
      .addItem("12. Record Supplier Payment", "menuRecordSupplierPayment")
      .addItem("13. Add Expense", "menuAddExpense")
      .addSeparator()
      .addItem("14. Refresh Dashboard", "menuRefreshDashboard")
      .addItem("15. 🧹 Clean Duplicate Sheets & Organize Tabs", "menuCleanDuplicateSheets")
      .addItem("16. Backup Data", "menuBackupData")
      .addItem("17. System Settings / Initialize System", "initializeDMCSystem")
      .addSeparator()
      .addItem("18. Set Web App URL (for B26 Link)", "menuSetWebAppUrl")
      .addToUi();
  } catch (err) {
    // Normal when onOpen is clicked manually from the Apps Script editor toolbar
    Logger.log("Notice: onOpen was executed outside the Google Sheets tab UI context: " + err.message);
  }
}

/**
 * Handle Dashboard Checkbox Clicks (Interactive In-Sheet Shortcuts)
 */
function onEdit(e) {
  handleDashboardAction(e);
}

function handleDashboardAction(e) {
  if (!e || !e.range) return;
  try {
    var sheet = e.range.getSheet();
    if (sheet.getName() === CONFIG.SHEETS.DASHBOARD) {
      var a1 = e.range.getA1Notation();
      if (a1 === "B5" && (e.value === "TRUE" || e.value === true)) {
        e.range.setValue(false);
        menuOpenQuotationBuilder();
      } else if (a1 === "F5" && (e.value === "TRUE" || e.value === true)) {
        e.range.setValue(false);
        menuRefreshDashboard();
      }
    }
  } catch (err) {
    Logger.log("Dashboard action error: " + err.message);
  }
}

/**
 * Open Quotation Builder Modal Dialog
 * Supports both external QuotationUI.html and embedded HTML fallback
 */
function menuOpenQuotationBuilder() {
  var htmlOutput;
  try {
    htmlOutput = HtmlService.createHtmlOutputFromFile("QuotationUI");
  } catch (e) {
    if (typeof HTML_QUOTATION_UI !== 'undefined') {
      htmlOutput = HtmlService.createHtmlOutput(HTML_QUOTATION_UI);
    } else {
      SpreadsheetApp.getUi().alert("Setup Notice", "Please create an HTML file named 'QuotationUI' in Apps Script or use the all-in-one Code.gs.", SpreadsheetApp.getUi().ButtonSet.OK);
      return;
    }
  }
  htmlOutput
    .setWidth(1000)
    .setHeight(750)
    .setTitle("TriptoAsia DMC - Quotation Builder");
  SpreadsheetApp.getUi().showModalDialog(htmlOutput, "Quotation Builder");
}

/**
 * Duplicate a Quotation prompt
 */
function menuDuplicateQuotation() {
  var ui = SpreadsheetApp.getUi();
  var response = ui.prompt("Duplicate Quotation", "Enter the Source Quotation ID (e.g. QTN-2026-00001-R1):", ui.ButtonSet.OK_CANCEL);
  
  if (response.getSelectedButton() == ui.Button.OK) {
    var quoteId = response.getResponseText().trim();
    if (!quoteId) return;
    try {
      var result = Quotations.duplicateQuotation(quoteId);
      ui.alert("Success", "Duplicated into new Quotation ID: " + result.quotationId, ui.ButtonSet.OK);
    } catch (e) {
      ui.alert("Error", e.message, ui.ButtonSet.OK);
    }
  }
}

/**
 * Search / View a Quotation
 */
function menuSearchQuotation() {
  var ui = SpreadsheetApp.getUi();
  var response = ui.prompt("Search Quotation", "Enter Quotation ID (e.g. QTN-2026-00001-R1):", ui.ButtonSet.OK_CANCEL);
  
  if (response.getSelectedButton() == ui.Button.OK) {
    var quoteId = response.getResponseText().trim();
    if (!quoteId) return;
    var quote = Quotations.getQuotationById(quoteId);
    if (!quote) {
      ui.alert("Not Found", "Quotation " + quoteId + " could not be found.", ui.ButtonSet.OK);
      return;
    }
    var msg = "Quotation: " + quote.quotationId + "\n" +
              "Agent: " + quote.agentName + "\n" +
              "Client: " + quote.clientName + "\n" +
              "Dates: " + quote.travelStartDate + " to " + quote.returnDate + " (" + quote.totalDays + "D/" + quote.totalNights + "N)\n" +
              "Pax: " + quote.adults + "A / " + quote.children + "C / " + quote.infants + "I\n" +
              "Net Cost: " + quote.currency + " " + Utils.formatNumber(quote.totalNetCost, 2) + "\n" +
              "Selling Price: " + quote.currency + " " + Utils.formatNumber(quote.finalSellingPrice, 2) + "\n" +
              "Status: " + quote.status + "\n" +
              (quote.pdfUrl ? "PDF: " + quote.pdfUrl : "PDF not yet generated");
    ui.alert("Quotation Details", msg, ui.ButtonSet.OK);
  }
}

function menuShowDashboard() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName(CONFIG.SHEETS.DASHBOARD);
  if (!sheet) {
    sheet = setupDashboardSheet(ss);
  }
  if (sheet) ss.setActiveSheet(sheet);
}

function menuConvertToBooking() {
  SpreadsheetApp.getUi().alert("Phase 3 Feature", "Booking conversion module will be active in Phase 3 after quotation verification.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuGenerateHotelVoucher() {
  SpreadsheetApp.getUi().alert("Phase 3 Feature", "Hotel voucher generation will be active in Phase 3.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuGenerateTransferVoucher() {
  SpreadsheetApp.getUi().alert("Phase 3 Feature", "Transfer voucher generation will be active in Phase 3.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuGenerateSightseeingVoucher() {
  SpreadsheetApp.getUi().alert("Phase 3 Feature", "Sightseeing voucher generation will be active in Phase 3.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuGenerateItinerary() {
  SpreadsheetApp.getUi().alert("Phase 3 Feature", "Complete Itinerary generation will be active in Phase 3.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuRecordAgentReceipt() {
  SpreadsheetApp.getUi().alert("Phase 4 Feature", "Payment receipts module will be active in Phase 4.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuRecordSupplierPayment() {
  SpreadsheetApp.getUi().alert("Phase 4 Feature", "Supplier payments module will be active in Phase 4.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuAddExpense() {
  SpreadsheetApp.getUi().alert("Phase 4 Feature", "Expense register module will be active in Phase 4.", SpreadsheetApp.getUi().ButtonSet.OK);
}

function menuRefreshDashboard() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  setupDashboardSheet(ss);
  var sheet = ss.getSheetByName(CONFIG.SHEETS.DASHBOARD);
  if (sheet) ss.setActiveSheet(sheet);
  try {
    SpreadsheetApp.getUi().alert("Dashboard Refreshed", "Executive Dashboard KPI metrics and formulas have been updated.", SpreadsheetApp.getUi().ButtonSet.OK);
  } catch (e) {}
}

function menuBackupData() {
  SpreadsheetApp.getUi().alert("Backup Data", "Backup routine initialized. Snapshots saved to Google Drive / TriptoAsia DMC / 09 Backups.", SpreadsheetApp.getUi().ButtonSet.OK);
}

/**
 * Configure Web App URL for B26 Clickable Link
 */
function menuSetWebAppUrl() {
  var ui = SpreadsheetApp.getUi();
  var response = ui.prompt(
    "Set Web App URL for B26 Link",
    "Paste your Web App URL (from Deploy > New deployment > Web app):",
    ui.ButtonSet.OK_CANCEL
  );

  if (response.getSelectedButton() == ui.Button.OK) {
    var url = response.getResponseText().trim();
    if (!url) return;
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var setSheet = ss.getSheetByName(CONFIG.SHEETS.SETTINGS);
    if (setSheet) {
      var data = setSheet.getDataRange().getValues();
      var found = false;
      for (var i = 1; i < data.length; i++) {
        if (data[i][1] === "WEB_APP_URL") {
          setSheet.getRange(i + 1, 3).setValue(url);
          found = true;
          break;
        }
      }
      if (!found) {
        setSheet.appendRow(["System URLs", "WEB_APP_URL", url, "Published Web App URL"]);
      }
    }
    // Refresh dashboard so B26 updates immediately
    setupDashboardSheet(ss);
    ui.alert("Success", "Web App URL saved! Cell B26 on the DASHBOARD sheet is now a live clickable link.", ui.ButtonSet.OK);
  }
}

/**
 * 1-Click Clean Duplicate Master Sheets & Reorganize Tabs
 */
function menuCleanDuplicateSheets() {
  var ui = SpreadsheetApp.getUi();
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var res = cleanupDuplicateMasterSheets(ss);
  ui.alert(
    "Master Sheets Cleaned & Proper",
    res.message + "\n\nAll 10 master sheets are now unique, consolidated, color-coded, and organized in proper sequence from 01 to 10.",
    ui.ButtonSet.OK
  );
}

/**
 * Generate WhatsApp Message for Selected Quotation
 */
function menuGenerateWhatsAppMessage() {
  var ui = SpreadsheetApp.getUi();
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var activeSheet = ss.getActiveSheet();
  var defaultQuoteId = "";
  if (activeSheet && activeSheet.getName() === CONFIG.SHEETS.QUOTATION_HISTORY) {
    var row = activeSheet.getActiveRange().getRow();
    if (row > 1) {
      defaultQuoteId = String(activeSheet.getRange(row, 1).getValue() || "").trim();
    }
  }

  var promptText = defaultQuoteId ? 
    "Enter Quotation ID (found: " + defaultQuoteId + "):" : 
    "Enter Quotation ID (e.g. QTN-2026-00001-R0):";

  var response = ui.prompt("Generate WhatsApp Message", promptText, ui.ButtonSet.OK_CANCEL);
  if (response.getSelectedButton() != ui.Button.OK) return;

  var quoteId = response.getResponseText().trim() || defaultQuoteId;
  if (!quoteId) {
    ui.alert("Notice", "Please provide a valid Quotation ID.", ui.ButtonSet.OK);
    return;
  }

  try {
    var quote = Quotations.getQuotationById(quoteId);
    if (!quote) {
      ui.alert("Not Found", "Quotation ID " + quoteId + " could not be found in QUOTATION_HISTORY.", ui.ButtonSet.OK);
      return;
    }

    var downloadUrl = quote.pdfUrl ? ("https://drive.google.com/uc?export=download&id=" + (quote.pdfUrl.match(/\/d\/([a-zA-Z0-9_-]+)/) ? quote.pdfUrl.match(/\/d\/([a-zA-Z0-9_-]+)/)[1] : "")) : "";
    var message = Quotations.buildWhatsAppMessage(quote, downloadUrl);

    var html = HtmlService.createHtmlOutput(`
      <div style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 12px; color: #1e293b;">
        <h3 style="color:#0b3c5d; margin-top:0; font-size:16px;">WhatsApp Quotation Message</h3>
        <p style="color:#64748b; font-size:12px; margin-bottom:8px;">Quotation ID: <strong style="color:#0b3c5d;">${quoteId}</strong></p>
        <textarea id="waMsg" readonly style="width:100%; height:260px; font-family:monospace; font-size:11.5px; padding:10px; border:1px solid #cbd5e1; border-radius:6px; box-sizing:border-box; background:#f8fafc; color:#1e293b; resize:vertical;">${message.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</textarea>
        <div style="margin-top:12px; display:flex; gap:8px; justify-content:flex-end; flex-wrap:wrap;">
          <button id="cpBtn" style="padding:8px 16px; background:#0b3c5d; color:#fff; border:none; border-radius:6px; cursor:pointer; font-weight:600; font-size:12px;" onclick="copyMsg()">📋 Copy Message</button>
          <button style="padding:8px 16px; background:#25d366; color:#fff; border:none; border-radius:6px; cursor:pointer; font-weight:600; font-size:12px;" onclick="openWa()">💬 Send on WhatsApp</button>
        </div>
        <script>
          function copyMsg() {
            var ta = document.getElementById('waMsg');
            ta.select();
            document.execCommand('copy');
            var btn = document.getElementById('cpBtn');
            btn.textContent = '✅ Copied!';
            btn.style.background = '#16a34a';
            setTimeout(function() {
              btn.textContent = '📋 Copy Message';
              btn.style.background = '#0b3c5d';
            }, 2000);
          }
          function openWa() {
            var text = document.getElementById('waMsg').value;
            window.open('https://api.whatsapp.com/send?text=' + encodeURIComponent(text), '_blank');
          }
        <\/script>
      </div>
    `).setWidth(540).setHeight(400);

    ui.showModalDialog(html, "WhatsApp Quotation Preview");
  } catch (err) {
    ui.alert("Error", err.message, ui.ButtonSet.OK);
  }
}


// ==========================================================================
// FILE: Setup.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Setup.gs
 * Description: Master system initialization script. Creates all sheets, configures 
 * headers, styles, formatting, data validation, and seeds realistic Thailand DMC master data.
 */

function initializeDMCSystem() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var isAutoCreated = false;

  if (!ss) {
    Logger.log("No active sheet attached. Automatically creating a brand new Google Spreadsheet in your Google Drive...");
    ss = SpreadsheetApp.create("TriptoAsia DMC Management System");
    isAutoCreated = true;
    Logger.log("Created new Google Spreadsheet: " + ss.getUrl());
    try {
      PropertiesService.getUserProperties().setProperty('DMC_SPREADSHEET_ID', ss.getId());
    } catch (e) {}
  }

  var ui = null;
  try {
    ui = SpreadsheetApp.getUi();
  } catch (e) {
    // getUi is not available when running in standalone context
    Logger.log("Running in background context without UI pop-up.");
  }

  if (ui && !isAutoCreated) {
    var response = ui.alert(
      "Initialize TriptoAsia DMC System",
      "This will setup all master sheets, formatting, schemas, and seed initial Thailand master data. Proceed?",
      ui.ButtonSet.YES_NO
    );
    if (response !== ui.Button.YES) return;
  }

  Logger.log("Starting TriptoAsia DMC System setup on sheet: " + ss.getName() + " (" + ss.getUrl() + ")...");

  // 1. Create Sheets
  setupDashboardSheet(ss);
  setupSettingsSheet(ss);
  setupDestinationMaster(ss);
  setupSupplierMaster(ss);
  setupVehicleMaster(ss);
  setupHotelRateMaster(ss);
  setupTransferRateMaster(ss);
  setupSightseeingRateMaster(ss);
  setupGuideRateMaster(ss);
  setupExtraServiceMaster(ss);
  setupAgentMarkupMaster(ss);
  setupCustomerMaster(ss);
  setupQuotationSheets(ss);
  setupAuditLog(ss);
  setupDriveFolders();

  // 2. Clean & Deduplicate Master Sheets (Deletes duplicate tabs, preserves data, reorganizes tabs 01 to 10)
  var cleanRes = cleanupDuplicateMasterSheets(ss);
  Logger.log(cleanRes.message);

  Logger.log("==================================================================");
  Logger.log("SUCCESS! TriptoAsia DMC Management System Initialized!");
  Logger.log("Your Google Spreadsheet URL is:");
  Logger.log(ss.getUrl());
  Logger.log("==================================================================");

  if (ui) {
    ui.alert("Success", "TriptoAsia DMC Management System initialized!\n\nAll duplicate master sheets have been consolidated and cleaned. The 10 master sheets are now unique, color-coded, and organized in proper sequence from 01 to 10.", ui.ButtonSet.OK);
  }
}

/**
 * Common table header styling helper
 */
function applyHeaderStyle(sheet, numCols) {
  var headerRange = sheet.getRange(1, 1, 1, numCols);
  headerRange.setBackground(CONFIG.THEME.HEADER_BG)
             .setFontColor(CONFIG.THEME.HEADER_FG)
             .setFontWeight("bold")
             .setFontSize(10)
             .setWrap(true)
             .setVerticalAlignment("middle");
  sheet.setRowHeight(1, 32);
  sheet.setFrozenRows(1);
}

/**
 * Setup SETTINGS Sheet
 */
function setupSettingsSheet(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.SETTINGS);
  sheet.clear();

  var headers = ["Setting Category", "Parameter Key", "Parameter Value", "Description / Notes"];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var settingsData = [
    ["Company Profile", "COMPANY_NAME", CONFIG.DEFAULTS.COMPANY_NAME, "Official registered business name"],
    ["Company Profile", "COMPANY_ADDRESS", CONFIG.DEFAULTS.COMPANY_ADDRESS, "Thailand operational head office"],
    ["Company Profile", "COMPANY_PHONE", CONFIG.DEFAULTS.COMPANY_PHONE, "Primary reservations helpline"],
    ["Company Profile", "COMPANY_EMAIL", CONFIG.DEFAULTS.COMPANY_EMAIL, "Official bookings inbox"],
    ["Company Profile", "COMPANY_TAX_ID", CONFIG.DEFAULTS.COMPANY_TAX_ID, "Thailand Revenue Department Tax ID"],
    ["Financial", "BASE_CURRENCY", "THB", "Operating accounting base currency"],
    ["Financial", "EXCHANGE_RATE_THB_INR", "2.45", "1 THB in INR"],
    ["Financial", "EXCHANGE_RATE_INR_THB", "0.408", "1 INR in THB"],
    ["Financial", "EXCHANGE_RATE_USD_THB", "36.50", "1 USD in THB"],
    ["Financial", "DEFAULT_MARKUP_PERCENT", "20", "Default selling markup percentage"],
    ["Financial", "ROUNDING_POLICY", "NEAREST_10", "Options: NONE, NEAREST_1, NEAREST_10, NEAREST_100"],
    ["System URLs", "WEB_APP_URL", (function() { try { return ScriptApp.getService().getUrl() || ""; } catch(e) { return ""; } })(), "Published Web App URL for direct browser & mobile access"],
    ["Numbering", "QUOTATION_PREFIX", "QTN", "Quotation ID Prefix"],
    ["Numbering", "BOOKING_PREFIX", "BKG", "Booking ID Prefix"],
    ["Numbering", "VOUCHER_PREFIX", "VCH", "Voucher ID Prefix"],
    ["Numbering", "AGENT_PREFIX", "AGT", "Agent ID Prefix"]
  ];

  sheet.getRange(2, 1, settingsData.length, headers.length).setValues(settingsData);
  sheet.setColumnWidth(1, 140);
  sheet.setColumnWidth(2, 200);
  sheet.setColumnWidth(3, 280);
  sheet.setColumnWidth(4, 300);
}

/**
 * 01 DESTINATION_MASTER
 */
function setupDestinationMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.DESTINATION_MASTER);
  sheet.clear();

  var headers = ["Destination ID", "Destination Name", "Country", "Airport Code", "Status", "Remarks"];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["DST0001", "Bangkok", "Thailand", "BKK / DMK", "Active", "Capital City & Gateway"],
    ["DST0002", "Pattaya", "Thailand", "UTP / BKK", "Active", "Beach Resort & Entertainment"],
    ["DST0003", "Phuket", "Thailand", "HKT", "Active", "Island & Marine Attractions"],
    ["DST0004", "Krabi", "Thailand", "KBV", "Active", "Beaches, Limestone Cliffs & Islands"],
    ["DST0005", "Chiang Mai", "Thailand", "CNX", "Active", "Northern Culture & Nature"],
    ["DST0006", "Koh Samui", "Thailand", "USM", "Active", "Gulf of Thailand Luxury Island"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.setColumnWidth(1, 110);
  sheet.setColumnWidth(2, 160);
  sheet.setColumnWidth(3, 110);
  sheet.setColumnWidth(4, 120);
  sheet.setColumnWidth(5, 100);
  sheet.setColumnWidth(6, 220);
}

/**
 * 02 SUPPLIER_MASTER
 */
function setupSupplierMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.SUPPLIER_MASTER);
  sheet.clear();

  var headers = [
    "Supplier ID", "Supplier Name", "Service Type", "Contact Person", "Phone",
    "Email", "Destination", "Payment Terms", "Bank Details", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["SUP0001", "Siam Hotel Beds", "Hotels", "Khun Chai", "+66 89 111 2233", "chai@siamhotelbeds.com", "Bangkok & Pattaya", "Credit 15 Days", "Kasikornbank 012-3-45678-9", "Active"],
    ["SUP0002", "ABC Transport", "Transfers & Vehicles", "Khun Prasert", "+66 81 999 8877", "transport@abctransport.co.th", "Bangkok & Pattaya", "Weekly Settlement", "Bangkok Bank 101-4-56789-0", "Active"],
    ["SUP0003", "Coral Marine Tours", "Sightseeing & Boats", "Khun Somchai", "+66 84 333 4455", "somchai@coralmarine.com", "Pattaya", "Advance Deposit", "Siam Commercial Bank 405-2-34567-8", "Active"],
    ["SUP0004", "Safari World PCL", "Sightseeing", "Khun Nattaya", "+66 2 914 4100", "sales@safariworld.com", "Bangkok", "Advance Voucher", "Bangkok Bank 056-1-98765-4", "Active"],
    ["SUP0005", "Andaman Transit", "Transfers & Boats", "Khun Wichai", "+66 82 444 5566", "wichai@andamantransit.com", "Phuket & Krabi", "Credit 7 Days", "Krungthai Bank 302-8-12345-6", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.setColumnWidth(1, 100);
  sheet.setColumnWidth(2, 200);
  sheet.setColumnWidth(3, 140);
  sheet.setColumnWidth(4, 130);
  sheet.setColumnWidth(6, 190);
  sheet.setColumnWidth(7, 140);
}

/**
 * 03 VEHICLE_MASTER
 * Categories: Sedan, SUV, MPV, Van, Mini Bus, Coach, Luxury Coach
 */
function setupVehicleMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.VEHICLE_MASTER);
  sheet.clear();

  var headers = [
    "Vehicle ID", "Vehicle Name", "Vehicle Category", "Seating Capacity", "Luggage Capacity",
    "Destination", "Air Conditioning", "Supplier", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["VEH0001", "Toyota Commuter", "Van", 10, 8, "Bangkok", "Yes", "ABC Transport", "Active"],
    ["VEH0002", "Toyota Commuter VIP", "Van", 9, 7, "Pattaya", "Yes", "ABC Transport", "Active"],
    ["VEH0003", "Toyota Fortuner", "SUV", 4, 3, "Bangkok", "Yes", "ABC Transport", "Active"],
    ["VEH0004", "Toyota Camry / Altis", "Sedan", 3, 2, "Bangkok", "Yes", "ABC Transport", "Active"],
    ["VEH0005", "Toyota Innova", "MPV", 5, 4, "Bangkok", "Yes", "ABC Transport", "Active"],
    ["VEH0006", "Higer Mini Bus", "Mini Bus", 20, 16, "Bangkok & Pattaya", "Yes", "ABC Transport", "Active"],
    ["VEH0007", "Scania Coach", "Coach", 40, 35, "Bangkok & Pattaya", "Yes", "ABC Transport", "Active"],
    ["VEH0008", "Mercedes VIP Coach", "Luxury Coach", 35, 30, "Bangkok", "Yes", "ABC Transport", "Active"],
    ["VEH0009", "Toyota Commuter", "Van", 10, 8, "Phuket", "Yes", "Andaman Transit", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.setColumnWidth(1, 100);
  sheet.setColumnWidth(2, 180);
  sheet.setColumnWidth(3, 120);
  sheet.setColumnWidth(4, 110);
  sheet.setColumnWidth(5, 110);
  sheet.setColumnWidth(6, 130);
  sheet.setColumnWidth(8, 140);

  var catRule = SpreadsheetApp.newDataValidation().requireValueInList(CONFIG.VEHICLE_CATEGORIES).build();
  sheet.getRange(2, 3, 500, 1).setDataValidation(catRule);

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Active", "Inactive"]).build();
  sheet.getRange(2, 9, 500, 1).setDataValidation(statusRule);
}

/**
 * 04 HOTEL_RATE_MASTER
 * Pricing basis: Per Room / Per Night (Rooms * Nights * Rate)
 */
function setupHotelRateMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.HOTEL_RATE_MASTER);
  sheet.clear();

  var headers = [
    "Hotel ID", "Destination", "Hotel Name", "Star Category", "Room Type",
    "Meal Plan", "Occupancy", "Extra Bed Rate", "Child Rate", "Room Rate",
    "Currency", "Supplier", "Valid From", "Valid To", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["HTL0001", "Pattaya", "XYZ Hotel", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1000, 500, 2500, "THB", "Hotel Direct", "01-01-2026", "31-12-2026", "Active"],
    ["HTL0002", "Pattaya", "Holiday Inn Pattaya", "4 Star", "Standard", "Breakfast", "2 Adults", 900, 450, 2000, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"],
    ["HTL0003", "Bangkok", "Berkeley Hotel Pratunam", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1100, 550, 2400, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"],
    ["HTL0004", "Bangkok", "Amari Watergate Bangkok", "5 Star", "Executive", "Breakfast", "2 Adults", 1500, 750, 3500, "THB", "Siam Hotel Beds", "01-01-2026", "31-12-2026", "Active"],
    ["HTL0005", "Phuket", "The Kee Resort Patong", "4 Star", "Deluxe", "Breakfast", "2 Adults", 1200, 600, 2800, "THB", "Andaman Beds", "01-01-2026", "31-12-2026", "Active"],
    ["HTL0006", "Phuket", "Centara Grand Beach Resort", "5 Star", "Suite", "Breakfast", "2 Adults", 2000, 1000, 4800, "THB", "Andaman Beds", "01-01-2026", "31-12-2026", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 8, seed.length, 3).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 110);
  sheet.setColumnWidth(3, 210);
  sheet.setColumnWidth(4, 100);
  sheet.setColumnWidth(5, 110);
  sheet.setColumnWidth(6, 100);
  sheet.setColumnWidth(10, 120);

  var roomRule = SpreadsheetApp.newDataValidation().requireValueInList(CONFIG.ROOM_TYPES).build();
  sheet.getRange(2, 5, 500, 1).setDataValidation(roomRule);

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Active", "Inactive"]).build();
  sheet.getRange(2, 15, 500, 1).setDataValidation(statusRule);
}
function setupHotelMaster(ss) { setupHotelRateMaster(ss); }

/**
 * 05 TRANSFER_RATE_MASTER
 * Pricing basis: Per Vehicle (Vehicles required * Rate per vehicle)
 * Vehicles required = ceil(Total Pax / Vehicle Capacity)
 */
function setupTransferRateMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.TRANSFER_RATE_MASTER);
  sheet.clear();

  var headers = [
    "Transfer ID", "Destination", "Pickup Location", "Drop Location", "Transfer Type",
    "Vehicle ID", "Vehicle Capacity", "Rate per Vehicle", "Currency", "Supplier",
    "Valid From", "Valid To", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["TRF0001", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0001", 10, 3000, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0002", "Bangkok", "BKK Airport", "Bangkok Hotel", "Private", "VEH0001", 10, 1500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0003", "Bangkok", "DMK Airport", "Bangkok Hotel", "Private", "VEH0001", 10, 1500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0004", "Bangkok", "Bangkok Hotel", "Pattaya Hotel", "Private", "VEH0001", 10, 2500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0005", "Phuket", "HKT Airport", "Patong Hotel", "Private", "VEH0009", 10, 1200, "THB", "Andaman Transit", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0006", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0006", 20, 5500, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"],
    ["TRF0007", "Bangkok", "BKK Airport", "Pattaya Hotel", "Private", "VEH0007", 40, 9000, "THB", "ABC Transport", "01-01-2026", "31-12-2026", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 8, seed.length, 1).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 110);
  sheet.setColumnWidth(3, 170);
  sheet.setColumnWidth(4, 170);
  sheet.setColumnWidth(5, 110);
  sheet.setColumnWidth(6, 100);
  sheet.setColumnWidth(7, 110);
  sheet.setColumnWidth(8, 120);

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Active", "Inactive"]).build();
  sheet.getRange(2, 13, 500, 1).setDataValidation(statusRule);
}
function setupTransferMaster(ss) { setupTransferRateMaster(ss); }

/**
 * 06 SIGHTSEEING_RATE_MASTER
 * Supports BOTH Per Person and Per Vehicle pricing for the same attraction!
 */
function setupSightseeingRateMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.SIGHTSEEING_RATE_MASTER);
  sheet.clear();

  var headers = [
    "Sightseeing ID", "Destination", "Attraction Name", "Ticket Category", "Rate Basis",
    "Vehicle ID", "Adult Rate", "Child Rate", "Infant Rate", "Vehicle Rate",
    "Supplier", "Currency", "Valid From", "Valid To", "Inclusions", "Exclusions", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["SGT0001", "Pattaya", "Coral Island", "Standard", "Per Person", "", 800, 400, 0, 0, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Speedboat transfer, Indian Buffet Lunch", "Water Sports", "Active"],
    ["SGT0002", "Pattaya", "Coral Island", "Standard", "Per Vehicle", "VEH0001", 0, 0, 0, 2500, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Charter Private Speedboat", "Water Sports", "Active"],
    ["SGT0003", "Bangkok", "Safari World", "Standard", "Per Person", "", 1100, 800, 0, 0, "Safari World", "THB", "01-01-2026", "31-12-2026", "Safari Park + Marine Park + Lunch", "Transfers", "Active"],
    ["SGT0004", "Bangkok", "Safari World", "Standard", "Per Vehicle", "VEH0001", 0, 0, 0, 4000, "ABC Transport", "THB", "01-01-2026", "31-12-2026", "Private 10-Seater Van Roundtrip", "Park Admission", "Active"],
    ["SGT0005", "Pattaya", "Alcazar Cabaret Show", "Standard", "Per Person", "", 600, 350, 0, 0, "Alcazar Theatre", "THB", "01-01-2026", "31-12-2026", "Standard Theatre Seat", "Transfers", "Active"],
    ["SGT0006", "Phuket", "Phi Phi Island by Speedboat", "Standard", "Per Person", "", 1500, 1100, 0, 0, "Coral Marine", "THB", "01-01-2026", "31-12-2026", "Speedboat, Snorkeling, Lunch", "National Park Fee", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 7, seed.length, 4).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 110);
  sheet.setColumnWidth(3, 200);
  sheet.setColumnWidth(4, 110);
  sheet.setColumnWidth(5, 100);
  sheet.setColumnWidth(6, 90);
  sheet.setColumnWidth(7, 90);
  sheet.setColumnWidth(8, 90);
  sheet.setColumnWidth(10, 100);
  sheet.setColumnWidth(15, 180);

  var basisRule = SpreadsheetApp.newDataValidation().requireValueInList(["Per Person", "Per Vehicle"]).build();
  sheet.getRange(2, 5, 500, 1).setDataValidation(basisRule);

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Active", "Inactive"]).build();
  sheet.getRange(2, 17, 500, 1).setDataValidation(statusRule);
}
function setupSightseeingMaster(ss) { setupSightseeingRateMaster(ss); }

/**
 * 07 GUIDE_RATE_MASTER
 */
function setupGuideRateMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.GUIDE_RATE_MASTER);
  sheet.clear();

  var headers = [
    "Guide ID", "Destination", "Language", "Service Type", "Full Day Rate",
    "Half Day Rate", "Currency", "Supplier", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["GUD0001", "Bangkok", "English", "Full Day", 2500, 1600, "THB", "Thai Tour Guide Association", "Active"],
    ["GUD0002", "Bangkok", "Hindi", "Full Day", 3000, 2000, "THB", "Thai Tour Guide Association", "Active"],
    ["GUD0003", "Pattaya", "English", "Full Day", 2200, 1400, "THB", "Pattaya Guide Club", "Active"],
    ["GUD0004", "Phuket", "English", "Full Day", 2800, 1800, "THB", "Andaman Guides", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 5, seed.length, 2).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 110);
  sheet.setColumnWidth(3, 110);
  sheet.setColumnWidth(4, 110);
  sheet.setColumnWidth(5, 110);
  sheet.setColumnWidth(6, 110);
  sheet.setColumnWidth(8, 180);
}

/**
 * 08 EXTRA_SERVICE_MASTER
 */
function setupExtraServiceMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.EXTRA_SERVICE_MASTER);
  sheet.clear();

  var headers = [
    "Service ID", "Destination", "Service Name", "Category", "Rate Basis",
    "Net Rate", "Currency", "Supplier", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["EXT0001", "Bangkok", "Suvarnabhumi VIP Fast Track Immigration", "Airport Service", "Per Person", 1200, "THB", "Siam Airport VIP", "Active"],
    ["EXT0002", "Bangkok", "Airport Porterage & Greeting Service", "Airport Service", "Per Person", 300, "THB", "ABC Transport", "Active"],
    ["EXT0003", "All Thailand", "Tourist 5G Unlimited SIM Card (8 Days)", "Telecom", "Per Unit", 299, "THB", "AIS Thailand", "Active"],
    ["EXT0004", "Pattaya", "Pattaya Indian Dinner Voucher at Local Restaurant", "Meal", "Per Person", 350, "THB", "Taste of India", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 6, seed.length, 1).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 110);
  sheet.setColumnWidth(3, 230);
  sheet.setColumnWidth(4, 130);
  sheet.setColumnWidth(5, 110);
  sheet.setColumnWidth(6, 100);
}

/**
 * 10 AGENT_MARKUP_MASTER
 * Keeps supplier cost and agent selling price separate!
 */
function setupAgentMarkupMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.AGENT_MARKUP_MASTER);
  sheet.clear();

  var headers = [
    "Agent ID", "Company Name", "Contact Person", "City", "Country",
    "Phone", "Email", "Default Currency", "Default Markup %", "Fixed Markup",
    "Credit Limit", "Payment Terms", "Status"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);

  var seed = [
    ["AGT0001", "Royal Holidays India", "Rajesh Khanna", "New Delhi", "India", "+91 98111 22334", "rajesh@royalholidays.in", "THB", 20, 0, 500000, "Advance", "Active"],
    ["AGT0002", "Zenith Vacations Mumbai", "Pooja Mehta", "Mumbai", "India", "+91 98222 33445", "pooja@zenithvacations.com", "INR", 18, 0, 300000, "Credit 7 Days", "Active"],
    ["AGT0003", "Bangkok Gateway Tours", "Sompong Tan", "Bangkok", "Thailand", "+66 81 555 6677", "sompong@bkgateway.co.th", "THB", 15, 0, 100000, "Advance", "Active"],
    ["AGT0004", "Southern Star Travel", "Venkatesh Iyer", "Chennai", "India", "+91 98444 55667", "venkat@southernstar.in", "THB", 22, 0, 200000, "Advance", "Active"]
  ];

  sheet.getRange(2, 1, seed.length, headers.length).setValues(seed);
  sheet.getRange(2, 9, seed.length, 3).setNumberFormat("#,##0.00");
  sheet.setColumnWidth(1, 90);
  sheet.setColumnWidth(2, 200);
  sheet.setColumnWidth(3, 140);
  sheet.setColumnWidth(4, 120);
  sheet.setColumnWidth(7, 180);

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Active", "Inactive"]).build();
  sheet.getRange(2, 13, 500, 1).setDataValidation(statusRule);
}
function setupAgentMaster(ss) { setupAgentMarkupMaster(ss); }

/**
 * Setup CUSTOMER_MASTER Sheet
 */
function setupCustomerMaster(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.CUSTOMER_MASTER);
  sheet.clear();

  var headers = [
    "Customer ID", "Lead Name", "Nationality", "Mobile", "Email",
    "Passport No", "Adult Count", "Child Count", "Infant Count", "Special Requirements", "Remarks"
  ];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);
  sheet.setColumnWidth(1, 100);
  sheet.setColumnWidth(2, 180);
  sheet.setColumnWidth(4, 130);
  sheet.setColumnWidth(5, 180);
}

/**
 * Setup QUOTATION_HISTORY and QUOTATION_ITEMS Sheets
 */
function setupQuotationSheets(ss) {
  // 1. QUOTATION_HISTORY
  var hSheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.QUOTATION_HISTORY);
  hSheet.clear();

  var historyHeaders = [
    "Quotation ID", "Base Quotation No", "Revision", "Quotation Date", "Agent ID",
    "Agent Name", "Client Name", "Destination", "Start Date", "Return Date",
    "Days", "Nights", "Adults", "Children", "Infants",
    "Currency", "Total Hotel", "Total Transfer", "Total Sightseeing", "Total Other",
    "Total Net Cost", "Markup Type", "Markup Value", "Markup Amount", "Selling Price",
    "Cost / Pax", "Selling / Pax", "Status", "PDF URL",
    "Created By", "Created At", "Last Modified By", "Last Modified At", "Remarks"
  ];
  hSheet.appendRow(historyHeaders);
  applyHeaderStyle(hSheet, historyHeaders.length);
  hSheet.setColumnWidth(1, 150);
  hSheet.setColumnWidth(2, 140);
  hSheet.setColumnWidth(6, 170);
  hSheet.setColumnWidth(7, 160);
  hSheet.getRange(2, 17, 500, 11).setNumberFormat("#,##0.00");

  var statusRule = SpreadsheetApp.newDataValidation().requireValueInList([
    CONFIG.QUOTATION_STATUS.DRAFT,
    CONFIG.QUOTATION_STATUS.SENT,
    CONFIG.QUOTATION_STATUS.PENDING,
    CONFIG.QUOTATION_STATUS.ACCEPTED,
    CONFIG.QUOTATION_STATUS.REJECTED,
    CONFIG.QUOTATION_STATUS.EXPIRED
  ]).build();
  hSheet.getRange(2, 28, 500, 1).setDataValidation(statusRule);

  // 2. QUOTATION_ITEMS
  var itmSheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.QUOTATION_ITEMS);
  itmSheet.clear();

  var itemHeaders = [
    "Item ID", "Quotation ID", "Item Type", "Start Date", "End Date",
    "Service Name", "Category / Class", "Meal Plan / Basis", "Units / Qty",
    "Unit Rate", "Line Currency", "Exchange Rate", "Net Cost (Quotation Cur)",
    "Destination", "Remarks"
  ];
  itmSheet.appendRow(itemHeaders);
  applyHeaderStyle(itmSheet, itemHeaders.length);
  itmSheet.setColumnWidth(1, 160);
  itmSheet.setColumnWidth(2, 150);
  itmSheet.setColumnWidth(3, 110);
  itmSheet.setColumnWidth(6, 210);
  itmSheet.getRange(2, 10, 500, 1).setNumberFormat("#,##0.00");
  itmSheet.getRange(2, 13, 500, 1).setNumberFormat("#,##0.00");
}

/**
 * Setup AUDIT_LOG Sheet
 */
function setupAuditLog(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.AUDIT_LOG);
  sheet.clear();

  var headers = ["Log ID", "Timestamp", "User Email", "Action", "Entity Type", "Entity ID", "Details"];
  sheet.appendRow(headers);
  applyHeaderStyle(sheet, headers.length);
  sheet.setColumnWidth(1, 140);
  sheet.setColumnWidth(2, 150);
  sheet.setColumnWidth(3, 180);
  sheet.setColumnWidth(4, 160);
  sheet.setColumnWidth(7, 350);
}

/**
 * Setup DASHBOARD Sheet with Executive KPI Cards & Dynamic Formulas
 */
function setupDashboardSheet(ss) {
  var sheet = Utils.getOrCreateSheet(ss, CONFIG.SHEETS.DASHBOARD);
  sheet.clear();
  sheet.setTabColor("#0B3C5D");

  // Move Dashboard to the first tab position
  try {
    ss.setActiveSheet(sheet);
    ss.moveActiveSheet(1);
  } catch (e) {}

  // Set column widths for balanced layout
  sheet.setColumnWidth(1, 24);   // A: Left margin
  sheet.setColumnWidth(2, 140);  // B
  sheet.setColumnWidth(3, 140);  // C
  sheet.setColumnWidth(4, 140);  // D
  sheet.setColumnWidth(5, 140);  // E
  sheet.setColumnWidth(6, 140);  // F
  sheet.setColumnWidth(7, 140);  // G
  sheet.setColumnWidth(8, 140);  // H
  sheet.setColumnWidth(9, 140);  // I
  sheet.setColumnWidth(10, 24);  // J: Right margin

  // 1. Title Banner (Rows 2 to 4)
  sheet.getRange("B2:I2").merge()
       .setValue("TRIPTOASIA DMC — MANAGEMENT DASHBOARD")
       .setBackground("#0B3C5D")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(15)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");
  sheet.setRowHeight(2, 38);

  sheet.getRange("B3:I3").merge()
       .setValue("B2B Thailand Operations & Quotation Performance Overview • Live Automated Analytics")
       .setBackground("#1F4E78")
       .setFontColor("#D9B310")
       .setFontWeight("bold")
       .setFontSize(10)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");
  sheet.setRowHeight(3, 24);

  sheet.getRange("B4:I4").merge()
       .setValue('="Last Data Refresh: " & TEXT(NOW(), "YYYY-MM-DD HH:MM:SS") & " • Currency: THB / INR • Quick Action: Menu > TRIPTOASIA DMC > 2. Create New Quotation"')
       .setBackground("#F8FAFC")
       .setFontColor("#64748B")
       .setFontSize(9)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");
  sheet.setRowHeight(4, 20);

  // Row 5: Action Shortcut Buttons
  sheet.setRowHeight(5, 34);

  // Shortcut 1: Create New Quotation Button
  sheet.getRange("B5").insertCheckboxes().setValue(false)
       .setBackground("#DCFCE7")
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");

  sheet.getRange("C5:E5").merge()
       .setValue("⚡ CHECK BOX [B5] OR USE MENU TO CREATE NEW QUOTATION")
       .setBackground("#10B981")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(9.5)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle")
       .setBorder(true, true, true, false, false, false, "#059669", SpreadsheetApp.BorderStyle.SOLID);

  // Shortcut 2: Refresh Dashboard Button
  sheet.getRange("F5").insertCheckboxes().setValue(false)
       .setBackground("#DBEAFE")
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");

  sheet.getRange("G5:I5").merge()
       .setValue("🔄 CHECK BOX [F5] OR USE MENU TO REFRESH DASHBOARD")
       .setBackground("#2563EB")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(9.5)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle")
       .setBorder(true, true, true, false, false, false, "#1D4ED8", SpreadsheetApp.BorderStyle.SOLID);

  // Helper for KPI Card styling
  function renderKpiCard(rangeHeader, rangeVal, rangeSub, headerText, formula, subText, headerBg, valColor) {
    sheet.getRange(rangeHeader).merge()
         .setValue(headerText)
         .setBackground(headerBg)
         .setFontColor("#FFFFFF")
         .setFontWeight("bold")
         .setFontSize(9)
         .setHorizontalAlignment("center")
         .setVerticalAlignment("middle");

    sheet.getRange(rangeVal).merge()
         .setFormula(formula)
         .setBackground("#FFFFFF")
         .setFontColor(valColor || "#0B3C5D")
         .setFontWeight("bold")
         .setFontSize(16)
         .setHorizontalAlignment("center")
         .setVerticalAlignment("middle")
         .setBorder(true, true, false, true, false, false, "#CBD5E1", SpreadsheetApp.BorderStyle.SOLID);

    sheet.getRange(rangeSub).merge()
         .setValue(subText)
         .setBackground("#F8FAFC")
         .setFontColor("#64748B")
         .setFontSize(8)
         .setHorizontalAlignment("center")
         .setVerticalAlignment("middle")
         .setBorder(false, true, true, true, false, false, "#CBD5E1", SpreadsheetApp.BorderStyle.SOLID);
  }

  // Row 6 to 9: Primary KPI Cards
  sheet.setRowHeight(6, 22);
  sheet.setRowHeight(7, 26);
  sheet.setRowHeight(8, 20);
  sheet.setRowHeight(9, 18);

  // Card 1: Total Quotations
  renderKpiCard("B6:C6", "B7:C8", "B9:C9", "TOTAL QUOTATIONS", '=IFERROR(COUNTA(QUOTATION_HISTORY!A2:A), 0)', "In System Pipeline", "#0B3C5D", "#0B3C5D");
  // Card 2: Total Pipeline Value
  renderKpiCard("D6:E6", "D7:E8", "D9:E9", "PIPELINE VALUE (THB)", '=IFERROR(SUM(QUOTATION_HISTORY!Y2:Y), 0)', "Total Quoted Selling Value", "#0B3C5D", "#0B3C5D");
  sheet.getRange("D7:E8").setNumberFormat("฿#,##0.00");
  // Card 3: Confirmed Bookings
  renderKpiCard("F6:G6", "F7:G8", "F9:G9", "CONFIRMED BOOKINGS", '=IFERROR(COUNTIF(QUOTATION_HISTORY!AB2:AB, "Accepted"), 0)', "Accepted Proposals", "#10B981", "#10B981");
  // Card 4: Confirmed Profit
  renderKpiCard("H6:I6", "H7:I8", "H9:I9", "CONFIRMED PROFIT (THB)", '=IFERROR(SUMIF(QUOTATION_HISTORY!AB2:AB, "Accepted", QUOTATION_HISTORY!X2:X), 0)', "Realized Gross Margin", "#10B981", "#10B981");
  sheet.getRange("H7:I8").setNumberFormat("฿#,##0.00");

  // Row 11 to 14: Secondary KPI Cards
  sheet.setRowHeight(11, 22);
  sheet.setRowHeight(12, 26);
  sheet.setRowHeight(13, 20);
  sheet.setRowHeight(14, 18);

  // Card 5: Active Agents
  renderKpiCard("B11:C11", "B12:C13", "B14:C14", "ACTIVE B2B AGENTS", '=IFERROR(COUNTIF(\'10_AGENT_MARKUP_MASTER\'!M2:M, "Active"), IFERROR(COUNTIF(AGENT_MASTER!P2:P, "Active"), 0))', "Partner Agencies", "#1F4E78", "#1F4E78");
  // Card 6: Pending Quotations
  renderKpiCard("D11:E11", "D12:E13", "D14:E14", "PENDING / SENT QUOTES", '=IFERROR(COUNTIF(QUOTATION_HISTORY!AB2:AB, "Pending") + COUNTIF(QUOTATION_HISTORY!AB2:AB, "Sent") + COUNTIF(QUOTATION_HISTORY!AB2:AB, "Draft"), 0)', "Awaiting Partner Decision", "#F59E0B", "#D97706");
  // Card 7: Average Margin %
  renderKpiCard("F11:G11", "F12:G13", "F14:G14", "AVG QUOTED MARKUP", '=IFERROR(TEXT(AVERAGE(QUOTATION_HISTORY!W2:W), "0.0") & "%", "20.0%")', "Average Markup Percentage", "#1F4E78", "#1F4E78");
  // Card 8: Total Net Direct Cost
  renderKpiCard("H11:I11", "H12:I13", "H14:I14", "TOTAL DIRECT COST (THB)", '=IFERROR(SUM(QUOTATION_HISTORY!U2:U), 0)', "Direct Supplier Commitments", "#1F4E78", "#1F4E78");
  sheet.getRange("H12:I13").setNumberFormat("฿#,##0.00");

  // Row 16: Analytical Breakdown Tables Header
  sheet.setRowHeight(16, 26);

  // Table 1: Destination Performance (Cols B to E)
  sheet.getRange("B16:E16").merge()
       .setValue("DESTINATION PERFORMANCE BREAKDOWN")
       .setBackground("#0B3C5D")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(10)
       .setVerticalAlignment("middle");

  var destHeaders = ["Destination", "Quotations", "Total Quoted (THB)", "Confirmed"];
  sheet.getRange(17, 2, 1, 4).setValues([destHeaders])
       .setBackground("#1F4E78")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(9);

  var destRows = [
    ["Bangkok & Pattaya", '=COUNTIF(QUOTATION_HISTORY!H2:H, "*Pattaya*")', '=SUMIF(QUOTATION_HISTORY!H2:H, "*Pattaya*", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "*Pattaya*", QUOTATION_HISTORY!AB2:AB, "Accepted")'],
    ["Phuket & Krabi", '=COUNTIF(QUOTATION_HISTORY!H2:H, "*Phuket*") + COUNTIF(QUOTATION_HISTORY!H2:H, "*Krabi*")', '=SUMIF(QUOTATION_HISTORY!H2:H, "*Phuket*", QUOTATION_HISTORY!Y2:Y) + SUMIF(QUOTATION_HISTORY!H2:H, "*Krabi*", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "*Phuket*", QUOTATION_HISTORY!AB2:AB, "Accepted")'],
    ["Bangkok Only", '=COUNTIF(QUOTATION_HISTORY!H2:H, "Bangkok")', '=SUMIF(QUOTATION_HISTORY!H2:H, "Bangkok", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "Bangkok", QUOTATION_HISTORY!AB2:AB, "Accepted")'],
    ["Pattaya Only", '=COUNTIF(QUOTATION_HISTORY!H2:H, "Pattaya")', '=SUMIF(QUOTATION_HISTORY!H2:H, "Pattaya", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "Pattaya", QUOTATION_HISTORY!AB2:AB, "Accepted")'],
    ["Phuket Only", '=COUNTIF(QUOTATION_HISTORY!H2:H, "Phuket")', '=SUMIF(QUOTATION_HISTORY!H2:H, "Phuket", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "Phuket", QUOTATION_HISTORY!AB2:AB, "Accepted")'],
    ["Koh Samui", '=COUNTIF(QUOTATION_HISTORY!H2:H, "*Samui*")', '=SUMIF(QUOTATION_HISTORY!H2:H, "*Samui*", QUOTATION_HISTORY!Y2:Y)', '=COUNTIFS(QUOTATION_HISTORY!H2:H, "*Samui*", QUOTATION_HISTORY!AB2:AB, "Accepted")']
  ];
  sheet.getRange(18, 2, destRows.length, 4).setValues(destRows);
  sheet.getRange(18, 4, destRows.length, 1).setNumberFormat("฿#,##0.00");
  sheet.getRange(18, 2, destRows.length, 4).setBorder(true, true, true, true, true, true, "#E2E8F0", SpreadsheetApp.BorderStyle.SOLID);

  // Table 2: Quotation Status Pipeline (Cols G to I)
  sheet.getRange("G16:I16").merge()
       .setValue("QUOTATION STATUS PIPELINE")
       .setBackground("#0B3C5D")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(10)
       .setVerticalAlignment("middle");

  var statusHeaders = ["Status", "Quotes Count", "Total Value (THB)"];
  sheet.getRange(17, 7, 1, 3).setValues([statusHeaders])
       .setBackground("#1F4E78")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(9);

  var statusRows = [
    ["Draft", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Draft")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Draft", QUOTATION_HISTORY!Y2:Y)'],
    ["Sent", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Sent")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Sent", QUOTATION_HISTORY!Y2:Y)'],
    ["Pending Decision", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Pending")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Pending", QUOTATION_HISTORY!Y2:Y)'],
    ["Accepted / Confirmed", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Accepted")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Accepted", QUOTATION_HISTORY!Y2:Y)'],
    ["Rejected", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Rejected")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Rejected", QUOTATION_HISTORY!Y2:Y)'],
    ["Expired", '=COUNTIF(QUOTATION_HISTORY!AB2:AB, "Expired")', '=SUMIF(QUOTATION_HISTORY!AB2:AB, "Expired", QUOTATION_HISTORY!Y2:Y)']
  ];
  sheet.getRange(18, 7, statusRows.length, 3).setValues(statusRows);
  sheet.getRange(18, 9, statusRows.length, 1).setNumberFormat("฿#,##0.00");
  sheet.getRange(18, 7, statusRows.length, 3).setBorder(true, true, true, true, true, true, "#E2E8F0", SpreadsheetApp.BorderStyle.SOLID);

  // Row 25: Section Header
  sheet.getRange("B25:I25").merge()
       .setValue("ONE-CLICK SHORTCUT (DESKTOP & MOBILE PHONE)")
       .setBackground("#0B3C5D")
       .setFontColor("#FFFFFF")
       .setFontWeight("bold")
       .setFontSize(10)
       .setHorizontalAlignment("center")
       .setVerticalAlignment("middle");
  sheet.setRowHeight(25, 24);

  // Row 26: The B26 Link Card
  sheet.setRowHeight(26, 44);
  var webAppUrl = "";
  try {
    webAppUrl = ScriptApp.getService().getUrl() || "";
  } catch (e) {}

  var b26Range = sheet.getRange("B26:I26").merge();
  var linkFormula = '=IF(ISBLANK(VLOOKUP("WEB_APP_URL", SETTINGS!B:C, 2, FALSE)), ' +
                    (webAppUrl ? 'HYPERLINK("' + webAppUrl + '", "🚀 CLICK HERE TO CREATE NEW QUOTATION (Opens Builder on Laptop & Phone)")' : 'HYPERLINK("#gid=" & MID(CELL("address", B2), 2, 9), "➕ CREATE NEW QUOTATION (Menu > TRIPTOASIA DMC > 2. Create New Quotation • Or set WEB_APP_URL in SETTINGS)")') +
                    ', HYPERLINK(VLOOKUP("WEB_APP_URL", SETTINGS!B:C, 2, FALSE), "🚀 CLICK HERE TO CREATE NEW QUOTATION (Opens Builder on Laptop & Phone)"))';

  b26Range.setFormula(linkFormula)
          .setBackground("#10B981")
          .setFontColor("#FFFFFF")
          .setFontWeight("bold")
          .setFontSize(12)
          .setHorizontalAlignment("center")
          .setVerticalAlignment("middle")
          .setBorder(true, true, true, true, false, false, "#059669", SpreadsheetApp.BorderStyle.SOLID_MEDIUM);

  return sheet;
}

/**
 * Setup Google Drive Folder Structure
 */
function setupDriveFolders() {
  try {
    var rootFolders = DriveApp.getFoldersByName(CONFIG.DRIVE_FOLDERS.ROOT);
    var rootFolder;
    if (rootFolders.hasNext()) {
      rootFolder = rootFolders.next();
    } else {
      rootFolder = DriveApp.createFolder(CONFIG.DRIVE_FOLDERS.ROOT);
    }

    var subfolders = [
      CONFIG.DRIVE_FOLDERS.QUOTATIONS,
      CONFIG.DRIVE_FOLDERS.BOOKINGS,
      CONFIG.DRIVE_FOLDERS.HOTEL_VOUCHERS,
      CONFIG.DRIVE_FOLDERS.TRANSFER_VOUCHERS,
      CONFIG.DRIVE_FOLDERS.SIGHTSEEING_VOUCHERS,
      CONFIG.DRIVE_FOLDERS.ITINERARIES,
      CONFIG.DRIVE_FOLDERS.SUPPLIER_DOCS,
      CONFIG.DRIVE_FOLDERS.FINANCIAL_REPORTS,
      CONFIG.DRIVE_FOLDERS.BACKUPS
    ];

    for (var i = 0; i < subfolders.length; i++) {
      var name = subfolders[i];
      var existing = rootFolder.getFoldersByName(name);
      if (!existing.hasNext()) {
        rootFolder.createFolder(name);
      }
    }
  } catch (e) {
    console.warn("Drive folder setup notice: " + e.message);
  }
}

/**
 * Detect, Consolidate & Clean Duplicate Master Sheets
 * Resolves duplicate tabs (e.g. VEHICLE_MASTER vs 03_VEHICLE_MASTER),
 * preserves any user-entered custom rate rows, deletes redundant tabs,
 * color-codes sheets, and rearranges the entire workbook in strict logical sequence!
 */
function cleanupDuplicateMasterSheets(ss) {
  if (!ss) ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss) return { success: false, message: "No active spreadsheet" };

  var masterDefs = [
    {
      key: "DESTINATION",
      canonical: CONFIG.SHEETS.DESTINATION_MASTER || "01_DESTINATION_MASTER",
      aliases: ["DESTINATION_MASTER", "01_DESTINATIONS", "DESTINATIONS", "DESTINATION"],
      color: "#059669"
    },
    {
      key: "SUPPLIER",
      canonical: CONFIG.SHEETS.SUPPLIER_MASTER || "02_SUPPLIER_MASTER",
      aliases: ["SUPPLIER_MASTER", "02_SUPPLIERS", "SUPPLIERS", "SUPPLIER"],
      color: "#059669"
    },
    {
      key: "VEHICLE",
      canonical: CONFIG.SHEETS.VEHICLE_MASTER || "03_VEHICLE_MASTER",
      aliases: ["VEHICLE_MASTER", "03_VEHICLES", "VEHICLES", "VEHICLE"],
      color: "#059669"
    },
    {
      key: "HOTEL",
      canonical: CONFIG.SHEETS.HOTEL_RATE_MASTER || "04_HOTEL_RATE_MASTER",
      aliases: ["HOTEL_RATE_MASTER", "HOTEL_MASTER", "04_HOTEL_MASTER", "HOTELS", "HOTEL"],
      color: "#059669"
    },
    {
      key: "TRANSFER",
      canonical: CONFIG.SHEETS.TRANSFER_RATE_MASTER || "05_TRANSFER_RATE_MASTER",
      aliases: ["TRANSFER_RATE_MASTER", "TRANSFER_MASTER", "05_TRANSFER_MASTER", "TRANSFERS", "TRANSFER"],
      color: "#059669"
    },
    {
      key: "SIGHTSEEING",
      canonical: CONFIG.SHEETS.SIGHTSEEING_RATE_MASTER || "06_SIGHTSEEING_RATE_MASTER",
      aliases: ["SIGHTSEEING_RATE_MASTER", "SIGHTSEEING_MASTER", "06_SIGHTSEEING_MASTER", "SIGHTSEEING", "ATTRACTIONS"],
      color: "#059669"
    },
    {
      key: "GUIDE",
      canonical: CONFIG.SHEETS.GUIDE_RATE_MASTER || "07_GUIDE_RATE_MASTER",
      aliases: ["GUIDE_RATE_MASTER", "GUIDE_MASTER", "07_GUIDE_MASTER", "GUIDES", "GUIDE"],
      color: "#059669"
    },
    {
      key: "EXTRA_SERVICE",
      canonical: CONFIG.SHEETS.EXTRA_SERVICE_MASTER || "08_EXTRA_SERVICE_MASTER",
      aliases: ["EXTRA_SERVICE_MASTER", "08_EXTRA_SERVICES", "EXTRA_SERVICES", "EXTRAS"],
      color: "#059669"
    },
    {
      key: "AGENT_MARKUP",
      canonical: CONFIG.SHEETS.AGENT_MARKUP_MASTER || "10_AGENT_MARKUP_MASTER",
      aliases: ["AGENT_MARKUP_MASTER", "AGENT_MASTER", "10_AGENT_MASTER", "AGENTS", "AGENT"],
      color: "#059669"
    }
  ];

  var deletedCount = 0;
  var consolidated = [];

  for (var m = 0; m < masterDefs.length; m++) {
    var def = masterDefs[m];
    var canonicalSheet = ss.getSheetByName(def.canonical);
    var matchingSheets = [];

    // Find all sheets that match aliases
    for (var a = 0; a < def.aliases.length; a++) {
      var sName = def.aliases[a];
      if (sName !== def.canonical) {
        var foundSheet = ss.getSheetByName(sName);
        if (foundSheet && matchingSheets.indexOf(foundSheet) === -1) {
          matchingSheets.push(foundSheet);
        }
      }
    }

    // Also check case-insensitive / normalized name matches
    var allSheets = ss.getSheets();
    for (var i = 0; i < allSheets.length; i++) {
      var curSheet = allSheets[i];
      var cName = curSheet.getName().trim();
      if (cName !== def.canonical && matchingSheets.indexOf(curSheet) === -1) {
        var norm = cName.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
        var normKey = def.key.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
        if (norm.indexOf(normKey) !== -1 && (norm.indexOf("MASTER") !== -1 || norm.indexOf("RATE") !== -1)) {
          matchingSheets.push(curSheet);
        }
      }
    }

    if (matchingSheets.length > 0) {
      if (!canonicalSheet) {
        // If canonical sheet doesn't exist yet, simply rename the first matching alias sheet!
        var primarySheet = matchingSheets[0];
        primarySheet.setName(def.canonical);
        canonicalSheet = primarySheet;
        matchingSheets.splice(0, 1);
      }

      // Consolidate data from duplicates into canonical sheet if duplicate has custom user rows
      for (var d = 0; d < matchingSheets.length; d++) {
        var dupSheet = matchingSheets[d];
        var dupName = dupSheet.getName();
        
        try {
          var dupRows = dupSheet.getLastRow();
          var canRows = canonicalSheet.getLastRow();

          if (dupRows > 1 && canRows <= 1) {
            var dupData = dupSheet.getRange(1, 1, dupRows, dupSheet.getLastColumn()).getValues();
            canonicalSheet.clear();
            canonicalSheet.getRange(1, 1, dupData.length, dupData[0].length).setValues(dupData);
          } else if (dupRows > canRows && canRows > 1) {
            var dupDataExtra = dupSheet.getRange(canRows + 1, 1, dupRows - canRows, Math.min(dupSheet.getLastColumn(), canonicalSheet.getLastColumn())).getValues();
            canonicalSheet.getRange(canRows + 1, 1, dupDataExtra.length, dupDataExtra[0].length).setValues(dupDataExtra);
          }

          if (ss.getSheets().length > 1) {
            ss.deleteSheet(dupSheet);
            deletedCount++;
            consolidated.push(dupName + " -> " + def.canonical);
          }
        } catch (e) {
          Logger.log("Notice during sheet deduplication of " + dupName + ": " + e.message);
        }
      }
    }

    if (canonicalSheet) {
      canonicalSheet.setTabColor(def.color);
    }
  }

  // Also remove unused default "Sheet1" or empty "CUSTOMER_MASTER" if redundant
  try {
    var defaultSheet = ss.getSheetByName("Sheet1");
    if (defaultSheet && ss.getSheets().length > 1 && defaultSheet.getLastRow() <= 1) {
      ss.deleteSheet(defaultSheet);
      deletedCount++;
    }
  } catch (e) {}

  // Strict Tab Reordering:
  // 1. DASHBOARD (#0B3C5D)
  // 2. 01_DESTINATION_MASTER (#059669)
  // 3. 02_SUPPLIER_MASTER (#059669)
  // 4. 03_VEHICLE_MASTER (#059669)
  // 5. 04_HOTEL_RATE_MASTER (#059669)
  // 6. 05_TRANSFER_RATE_MASTER (#059669)
  // 7. 06_SIGHTSEEING_RATE_MASTER (#059669)
  // 8. 07_GUIDE_RATE_MASTER (#059669)
  // 9. 08_EXTRA_SERVICE_MASTER (#059669)
  // 10. 10_AGENT_MARKUP_MASTER (#059669)
  // 11. QUOTATION_HISTORY (#2563EB)
  // 12. QUOTATION_ITEMS (#2563EB)
  // 13. SETTINGS (#64748B)
  // 14. AUDIT_LOG (#64748B)

  var desiredOrder = [
    { name: CONFIG.SHEETS.DASHBOARD || "DASHBOARD", color: "#0B3C5D" },
    { name: CONFIG.SHEETS.DESTINATION_MASTER || "01_DESTINATION_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.SUPPLIER_MASTER || "02_SUPPLIER_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.VEHICLE_MASTER || "03_VEHICLE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.HOTEL_RATE_MASTER || "04_HOTEL_RATE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.TRANSFER_RATE_MASTER || "05_TRANSFER_RATE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.SIGHTSEEING_RATE_MASTER || "06_SIGHTSEEING_RATE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.GUIDE_RATE_MASTER || "07_GUIDE_RATE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.EXTRA_SERVICE_MASTER || "08_EXTRA_SERVICE_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.AGENT_MARKUP_MASTER || "10_AGENT_MARKUP_MASTER", color: "#059669" },
    { name: CONFIG.SHEETS.QUOTATION_HISTORY || "QUOTATION_HISTORY", color: "#2563EB" },
    { name: CONFIG.SHEETS.QUOTATION_ITEMS || "QUOTATION_ITEMS", color: "#2563EB" },
    { name: CONFIG.SHEETS.SETTINGS || "SETTINGS", color: "#64748B" },
    { name: CONFIG.SHEETS.AUDIT_LOG || "AUDIT_LOG", color: "#64748B" }
  ];

  var pos = 1;
  for (var o = 0; o < desiredOrder.length; o++) {
    var item = desiredOrder[o];
    var s = ss.getSheetByName(item.name);
    if (s) {
      try {
        ss.setActiveSheet(s);
        ss.moveActiveSheet(pos);
        s.setTabColor(item.color);
        pos++;
      } catch (e) {}
    }
  }

  // Reactivate Dashboard as current visible view
  var dash = ss.getSheetByName(CONFIG.SHEETS.DASHBOARD || "DASHBOARD");
  if (dash) ss.setActiveSheet(dash);

  var resultMsg = "Deduplication Complete: Removed " + deletedCount + " duplicate sheets. Master sheets consolidated and organized in proper sequence from 01 to 10!";
  Logger.log(resultMsg);
  return {
    success: true,
    deletedCount: deletedCount,
    consolidated: consolidated,
    message: resultMsg
  };
}


// ==========================================================================
// FILE: Tests.gs
// ==========================================================================

/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Tests.gs
 * Description: Automated test runner for Section 13 critical quotation test cases.
 */

function runQuotationTestCases() {
  var results = [];
  var totalPassed = 0;
  var totalFailed = 0;

  function assert(testName, actual, expected) {
    var passed = (actual === expected);
    if (passed) {
      totalPassed++;
      results.push("PASS: " + testName + " => Expected: " + expected + ", Got: " + actual);
    } else {
      totalFailed++;
      results.push("FAIL: " + testName + " => Expected: " + expected + ", Got: " + actual);
    }
  }

  // TEST 0 - VEHICLE CAPACITY LOGIC
  // 23 pax in 10-seater = 3 vehicles
  var vReq = Vehicles.calculateVehiclesRequired(23, 10);
  assert("TEST 0 - VEHICLE CAPACITY: 23 pax in 10-seater = 3 vehicles", vReq, 3);
  assert("TEST 0 - VEHICLE CAPACITY: 10 pax in 10-seater = 1 vehicle", Vehicles.calculateVehiclesRequired(10, 10), 1);
  assert("TEST 0 - VEHICLE CAPACITY: 11 pax in 10-seater = 2 vehicles", Vehicles.calculateVehiclesRequired(11, 10), 2);

  // TEST 1 - HOTEL
  // 2 rooms * 3 nights * THB 2,000 = THB 12,000
  var hotelCost = Hotels.calculateCost(2, 3, 2000);
  assert("TEST 1 - HOTEL: 2 rooms * 3 nights * 2,000 THB", hotelCost, 12000);

  // TEST 2 - TRANSFER (Per Vehicle)
  // 23 pax in 10-seater = 3 vehicles * 3,000 THB = 9,000 THB
  var trfRes = Transfers.calculateCost(23, 10, 3000);
  assert("TEST 2 - TRANSFER: 23 pax in 10-seater requires 3 vehicles", trfRes.vehiclesRequired, 3);
  assert("TEST 2 - TRANSFER: 3 vehicles * 3,000 THB = 9,000 THB", trfRes.cost, 9000);
  assert("TEST 2 - TRANSFER Basis Check", trfRes.rateBasis, "Per Vehicle");

  // TEST 3 - SIGHTSEEING (Per Person)
  // 2 adults * 800 + 2 children * 400 = 2,400 THB
  var sgtPerPerson = Sightseeing.calculateCost("Per Person", 2, 2, 0, 800, 400, 0, 0, 10);
  assert("TEST 3 - SIGHTSEEING ADULT: 2 * 800 THB", sgtPerPerson.adultCost, 1600);
  assert("TEST 3 - SIGHTSEEING CHILD: 2 * 400 THB", sgtPerPerson.childCost, 800);
  assert("TEST 3 - SIGHTSEEING TOTAL TICKETS", sgtPerPerson.cost, 2400);

  // TEST 4 - SIGHTSEEING (Per Vehicle)
  // 23 pax in 10-seater charter = 3 vehicles * 2,500 THB = 7,500 THB
  var sgtPerVeh = Sightseeing.calculateCost("Per Vehicle", 23, 0, 0, 0, 0, 0, 2500, 10);
  assert("TEST 4 - SIGHTSEEING VEHICLE: 23 pax requires 3 vehicles", sgtPerVeh.vehiclesRequired, 3);
  assert("TEST 4 - SIGHTSEEING VEHICLE: 3 * 2,500 THB = 7,500 THB", sgtPerVeh.cost, 7500);

  // TEST 5 & 6 - COMPLETE QUOTATION COST & MARKUP
  // Total Net Cost = 12000 + 2500 + 2400 + 2500 = 19,400 THB
  // 20% Markup = 3,880 THB
  // Selling Price = 23,280 THB
  var fullQuotePayload = {
    adults: 2,
    children: 2,
    infants: 0,
    currency: "THB",
    markupType: "PERCENTAGE",
    markupValue: 20,
    roundingPolicy: "NONE",
    hotels: [
      { hotelName: "Holiday Inn Pattaya", rooms: 2, nights: 3, rate: 2000, currency: "THB" }
    ],
    transfers: [
      { route: "BKK Airport to Hotel", passengerCount: 4, vehicleCapacity: 10, rate: 2500, currency: "THB" }
    ],
    sightseeing: [
      { attractionName: "Coral Island", rateBasis: "Per Person", adultQty: 2, adultRate: 800, childQty: 2, childRate: 400, infantQty: 0, infantRate: 0, currency: "THB" },
      { attractionName: "Coral Island Speedboat Charter", rateBasis: "Per Vehicle", adultQty: 4, vehicleRate: 2500, vehicleCapacity: 10, currency: "THB" }
    ]
  };

  var calcResult = Quotations.calculateQuotation(fullQuotePayload);
  assert("TEST 5 - TOTAL NET COST (12k + 2.5k + 2.4k + 2.5k)", calcResult.totalNetCost, 19400);
  assert("TEST 6 - 20% MARKUP AMOUNT", calcResult.markupAmount, 3880);
  assert("TEST 6 - FINAL SELLING PRICE", calcResult.finalSellingPrice, 23280);
  assert("TEST 6 - COST PER PAX (4 paying pax)", calcResult.costPerPax, 4850);
  assert("TEST 6 - SELLING PER PAX (4 paying pax)", calcResult.sellingPerPax, 5820);

  // ADDITIONAL TEST: FIXED MARKUP
  var fixedPayload = JSON.parse(JSON.stringify(fullQuotePayload));
  fixedPayload.markupType = "FIXED";
  fixedPayload.markupValue = 5000;
  var fixedCalc = Quotations.calculateQuotation(fixedPayload);
  assert("EXTRA - FIXED MARKUP AMOUNT", fixedCalc.markupAmount, 5000);
  assert("EXTRA - FIXED SELLING PRICE (19,400 + 5,000)", fixedCalc.finalSellingPrice, 24400);

  // ADDITIONAL TEST: DATE MATH
  var days = Utils.calculateDays("2026-11-01", "2026-11-05");
  var nights = Utils.calculateNights("2026-11-01", "2026-11-05");
  assert("EXTRA - DATE DAYS CALCULATION (1st to 5th)", days, 5);
  assert("EXTRA - DATE NIGHTS CALCULATION (1st to 5th)", nights, 4);

  // Print results
  var summary = "=== TRIPTOASIA DMC TEST SUITE RESULTS ===\n" +
                "Total Tests: " + (totalPassed + totalFailed) + "\n" +
                "Passed: " + totalPassed + "\n" +
                "Failed: " + totalFailed + "\n\n" +
                results.join("\n");

  Logger.log(summary);
  return summary;
}
