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
