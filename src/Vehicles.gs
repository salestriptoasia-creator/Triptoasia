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
