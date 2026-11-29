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
