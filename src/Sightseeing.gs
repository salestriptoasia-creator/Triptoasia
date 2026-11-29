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
