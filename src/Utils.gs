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
