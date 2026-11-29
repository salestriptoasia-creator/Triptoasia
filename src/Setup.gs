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
