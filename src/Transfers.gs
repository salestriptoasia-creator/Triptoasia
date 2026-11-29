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
