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
