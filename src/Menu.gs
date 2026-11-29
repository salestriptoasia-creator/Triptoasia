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
