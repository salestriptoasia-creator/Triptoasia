/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * Local Verification Test Suite (Node.js executable)
 * Verifies all Section 13 Critical Quotation Test Cases & Edge Cases
 */

const CONFIG = {
  DEFAULT_CURRENCY: "THB",
  DEFAULTS: {
    MARKUP_PERCENT: 20.0,
    ROUNDING_POLICY: "NEAREST_10",
    EXCHANGE_RATES: {
      "THB_THB": 1.0,
      "THB_INR": 2.45,
      "INR_THB": 0.408,
      "USD_THB": 36.50,
      "THB_USD": 0.0274
    }
  }
};

const Utils = {
  calculateDays: function(startDateStr, endDateStr) {
    const start = new Date(startDateStr);
    const end = new Date(endDateStr);
    if (isNaN(start.getTime()) || isNaN(end.getTime())) return 0;
    const diffTime = end.getTime() - start.getTime();
    const diffDays = Math.round(diffTime / (1000 * 3600 * 24));
    return diffDays >= 0 ? diffDays + 1 : 0;
  },

  calculateNights: function(startDateStr, endDateStr) {
    const start = new Date(startDateStr);
    const end = new Date(endDateStr);
    if (isNaN(start.getTime()) || isNaN(end.getTime())) return 0;
    const diffTime = end.getTime() - start.getTime();
    const diffNights = Math.round(diffTime / (1000 * 3600 * 24));
    return diffNights >= 0 ? diffNights : 0;
  },

  convertCurrency: function(amount, fromCurrency, toCurrency, exchangeRatesMap) {
    if (!amount || isNaN(amount)) return 0;
    fromCurrency = (fromCurrency || "THB").toUpperCase();
    toCurrency = (toCurrency || "THB").toUpperCase();
    if (fromCurrency === toCurrency) return Number(amount);

    const rates = exchangeRatesMap || CONFIG.DEFAULTS.EXCHANGE_RATES;
    const key = fromCurrency + "_" + toCurrency;
    if (rates[key]) return Number(amount) * rates[key];

    const toBase = fromCurrency + "_THB";
    const fromBase = "THB_" + toCurrency;
    if (rates[toBase] && rates[fromBase]) {
      return Number(amount) * rates[toBase] * rates[fromBase];
    }
    return Number(amount);
  },

  applyRounding: function(amount, policy) {
    if (!amount || isNaN(amount)) return 0;
    switch (policy) {
      case "NEAREST_100": return Math.round(amount / 100) * 100;
      case "NEAREST_10": return Math.round(amount / 10) * 10;
      case "NEAREST_1": return Math.round(amount);
      case "NONE":
      default: return Math.round(amount * 100) / 100;
    }
  }
};

const Hotels = {
  calculateCost: function(rooms, nights, ratePerRoomNight) {
    const r = Math.max(0, parseInt(rooms, 10) || 0);
    const n = Math.max(0, parseInt(nights, 10) || 0);
    const rate = Math.max(0, parseFloat(ratePerRoomNight) || 0);
    return r * n * rate;
  }
};

const Vehicles = {
  calculateVehiclesRequired: function(totalPax, vehicleCapacity) {
    const pax = Math.max(1, parseInt(totalPax, 10) || 1);
    const cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
    return Math.ceil(pax / cap);
  }
};

const Transfers = {
  calculateCost: function(totalPax, vehicleCapacity, ratePerVehicle, manualVehicles) {
    const pax = Math.max(1, parseInt(totalPax, 10) || 1);
    const cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
    const rate = Math.max(0, parseFloat(ratePerVehicle) || 0);
    const vehReq = manualVehicles ? Math.max(1, parseInt(manualVehicles, 10) || 1) : Math.ceil(pax / cap);
    const cost = vehReq * rate;

    return {
      cost: cost,
      vehiclesRequired: vehReq,
      vehicleCapacity: cap,
      rateBasis: "Per Vehicle"
    };
  }
};

const Sightseeing = {
  calculateCost: function(rateBasis, adults, children, infants, adultRate, childRate, infantRate, vehicleRate, vehicleCapacity, manualVehicles) {
    const basis = (String(rateBasis || "Per Person").trim().toLowerCase() === "per vehicle") ? "Per Vehicle" : "Per Person";
    const a = Math.max(0, parseInt(adults, 10) || 0);
    const c = Math.max(0, parseInt(children, 10) || 0);
    const inf = Math.max(0, parseInt(infants, 10) || 0);
    const totalPax = a + c + inf;

    if (basis === "Per Vehicle") {
      const cap = Math.max(1, parseInt(vehicleCapacity, 10) || 10);
      const vRate = Math.max(0, parseFloat(vehicleRate) || 0);
      const vehReq = manualVehicles ? Math.max(1, parseInt(manualVehicles, 10) || 1) : Math.ceil(Math.max(1, totalPax) / cap);
      const vCost = vehReq * vRate;

      return {
        totalCost: vCost,
        cost: vCost,
        rateBasis: "Per Vehicle",
        vehiclesRequired: vehReq,
        adultCost: 0,
        childCost: 0,
        infantCost: 0
      };
    } else {
      const aR = Math.max(0, parseFloat(adultRate) || 0);
      const cR = Math.max(0, parseFloat(childRate) || 0);
      const iR = Math.max(0, parseFloat(infantRate) || 0);
      const aCost = a * aR;
      const cCost = c * cR;
      const iCost = inf * iR;
      const totalCost = aCost + cCost + iCost;

      return {
        totalCost: totalCost,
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

const Quotations = {
  calculateQuotation: function(quoteData) {
    const baseCurrency = (quoteData.currency || "THB").toUpperCase();
    const adults = Math.max(0, parseInt(quoteData.adults, 10) || 0);
    const children = Math.max(0, parseInt(quoteData.children, 10) || 0);
    const infants = Math.max(0, parseInt(quoteData.infants, 10) || 0);
    const totalPax = adults + children + infants;
    const payingPax = adults + children;
    const rates = CONFIG.DEFAULTS.EXCHANGE_RATES;

    // 1. Hotels
    let totalHotelCost = 0;
    if (quoteData.hotels) {
      for (const h of quoteData.hotels) {
        const lineCost = Hotels.calculateCost(h.rooms, h.nights, h.rate);
        totalHotelCost += Utils.convertCurrency(lineCost, h.currency || baseCurrency, baseCurrency, rates);
      }
    }

    // 2. Transfers
    let totalTransferCost = 0;
    if (quoteData.transfers) {
      for (const t of quoteData.transfers) {
        const pax = t.passengerCount !== undefined ? t.passengerCount : totalPax;
        const cap = t.vehicleCapacity || 10;
        const veh = t.vehicleCount || t.vehiclesRequired || null;
        const tRes = Transfers.calculateCost(pax, cap, t.rate, veh);
        totalTransferCost += Utils.convertCurrency(tRes.cost, t.currency || baseCurrency, baseCurrency, rates);
      }
    }

    // 3. Sightseeing (Supports BOTH Per Person and Per Vehicle)
    let totalSightseeingCost = 0;
    if (quoteData.sightseeing) {
      for (const s of quoteData.sightseeing) {
        const basis = s.rateBasis || "Per Person";
        const aq = s.adultQty !== undefined ? s.adultQty : adults;
        const cq = s.childQty !== undefined ? s.childQty : children;
        const iq = s.infantQty !== undefined ? s.infantQty : infants;
        const vRate = s.vehicleRate !== undefined ? s.vehicleRate : s.rate;
        const vCap = s.vehicleCapacity || 10;
        const veh = s.vehicleCount || s.vehiclesRequired || null;
        const sRes = Sightseeing.calculateCost(basis, aq, cq, iq, s.adultRate, s.childRate, s.infantRate, vRate, vCap, veh);
        totalSightseeingCost += Utils.convertCurrency(sRes.cost, s.currency || baseCurrency, baseCurrency, rates);
      }
    }

    // 4. Other
    let totalOtherCost = 0;
    if (quoteData.otherCosts) {
      for (const o of quoteData.otherCosts) {
        totalOtherCost += Utils.convertCurrency(o.amount || 0, o.currency || baseCurrency, baseCurrency, rates);
      }
    }

    // 5. Total Net Cost
    const totalNetCost = totalHotelCost + totalTransferCost + totalSightseeingCost + totalOtherCost;

    // 6. Markup
    const markupType = (quoteData.markupType || "PERCENTAGE").toUpperCase();
    const markupValue = parseFloat(quoteData.markupValue !== undefined ? quoteData.markupValue : 20);
    const markupAmount = (markupType === "FIXED") ? markupValue : (totalNetCost * (markupValue / 100));

    // 7. Selling Price
    const rawSellingPrice = totalNetCost + markupAmount;
    const finalSellingPrice = Utils.applyRounding(rawSellingPrice, quoteData.roundingPolicy || "NONE");

    const divisor = payingPax > 0 ? payingPax : (totalPax > 0 ? totalPax : 1);
    const costPerPax = totalNetCost / divisor;
    const sellingPerPax = finalSellingPrice / divisor;

    return {
      baseCurrency,
      adults,
      children,
      infants,
      totalPax,
      payingPax,
      totalHotelCost,
      totalTransferCost,
      totalSightseeingCost,
      totalOtherCost,
      totalNetCost,
      markupType,
      markupValue,
      markupAmount,
      finalSellingPrice,
      costPerPax,
      sellingPerPax
    };
  }
};

// =================== TEST EXECUTION ===================

let passed = 0;
let failed = 0;

function assert(desc, actual, expected) {
  if (actual === expected) {
    passed++;
    console.log(`  [PASS] ${desc} => Expected: ${expected}, Got: ${actual}`);
  } else {
    failed++;
    console.error(`  [FAIL] ${desc} => Expected: ${expected}, Got: ${actual}`);
  }
}

console.log("\n=======================================================");
console.log(" TRIPTOASIA DMC - CRITICAL QUOTATION VERIFICATION SUITE");
console.log("=======================================================\n");

// TEST 0: Vehicle Capacity Calculation: ceil(Total Pax / Capacity)
console.log("RUNNING TEST 0: Vehicle Capacity Logic");
assert("23 pax with 10-seat vehicle requires 3 vehicles", Vehicles.calculateVehiclesRequired(23, 10), 3);
assert("10 pax with 10-seat vehicle requires 1 vehicle", Vehicles.calculateVehiclesRequired(10, 10), 1);
assert("11 pax with 10-seat vehicle requires 2 vehicles", Vehicles.calculateVehiclesRequired(11, 10), 2);
assert("42 pax with 40-seat coach requires 2 coaches", Vehicles.calculateVehiclesRequired(42, 40), 2);

// TEST 1 - HOTEL
// 2 rooms * 3 nights * THB 2,000 = THB 12,000.
console.log("\nRUNNING TEST 1: Hotel Calculation (Per Room / Per Night)");
const t1 = Hotels.calculateCost(2, 3, 2000);
assert("2 rooms * 3 nights * THB 2,000", t1, 12000);

// TEST 2 - TRANSFER (Per Vehicle)
// 23 pax in 10-seater = 3 vehicles * THB 3,000 = THB 9,000
console.log("\nRUNNING TEST 2: Transfer Calculation (Per Vehicle: Vehicles Required * Rate)");
const t2 = Transfers.calculateCost(23, 10, 3000);
assert("23 pax in 10-seat van => 3 vehicles", t2.vehiclesRequired, 3);
assert("3 vehicles * THB 3,000 => THB 9,000", t2.cost, 9000);
assert("Rate basis check", t2.rateBasis, "Per Vehicle");

// TEST 3 - SIGHTSEEING (Per Person)
// 2 adults * THB 800 + 2 children * THB 400 = THB 2,400
console.log("\nRUNNING TEST 3: Sightseeing (Per Person)");
const t3 = Sightseeing.calculateCost("Per Person", 2, 2, 0, 800, 400, 0, 0, 10);
assert("2 adults * THB 800", t3.adultCost, 1600);
assert("2 children * THB 400", t3.childCost, 800);
assert("Total tickets", t3.cost, 2400);

// TEST 4 - SIGHTSEEING (Per Vehicle: e.g. Private Speedboat / Van Charter)
// 23 pax in 10-seat vehicle = 3 vehicles * THB 2,500 = THB 7,500
console.log("\nRUNNING TEST 4: Sightseeing (Per Vehicle: Charter Speedboat / Van)");
const t4 = Sightseeing.calculateCost("Per Vehicle", 23, 0, 0, 0, 0, 0, 2500, 10);
assert("23 pax in 10-seat van => 3 vehicles required", t4.vehiclesRequired, 3);
assert("3 vehicles * THB 2,500 => THB 7,500", t4.cost, 7500);

// TEST 5 & 6 - COMPLETE QUOTATION WITH ALL 4 PRICING METHODS
console.log("\nRUNNING TEST 5 & 6: Full Multi-Service Quotation & 20% Markup");
const fullQuote = {
  adults: 2,
  children: 2,
  infants: 0,
  currency: "THB",
  markupType: "PERCENTAGE",
  markupValue: 20,
  roundingPolicy: "NONE",
  hotels: [
    { rooms: 2, nights: 3, rate: 2000 } // 12,000
  ],
  transfers: [
    { passengerCount: 4, vehicleCapacity: 10, rate: 2500 } // ceil(4/10) = 1 veh * 2,500 = 2,500
  ],
  sightseeing: [
    { rateBasis: "Per Person", adultQty: 2, adultRate: 800, childQty: 2, childRate: 400 }, // 2,400
    { rateBasis: "Per Vehicle", adultQty: 4, vehicleRate: 2500, vehicleCapacity: 10 } // 1 veh * 2,500 = 2,500
  ]
};

const qRes = Quotations.calculateQuotation(fullQuote);
assert("Hotel Net Cost", qRes.totalHotelCost, 12000);
assert("Transfer Net Cost", qRes.totalTransferCost, 2500);
assert("Sightseeing Net Cost (2,400 tickets + 2,500 vehicle charter)", qRes.totalSightseeingCost, 4900);
assert("TEST 5 - Total Net Cost (12k + 2.5k + 4.9k)", qRes.totalNetCost, 19400);
assert("TEST 6 - 20% Markup Amount (19,400 * 0.20)", qRes.markupAmount, 3880);
assert("TEST 6 - Final Selling Price (19,400 + 3,880)", qRes.finalSellingPrice, 23280);
assert("Cost Per Pax (19,400 / 4 pax)", qRes.costPerPax, 4850);
assert("Selling Per Pax (23,280 / 4 pax)", qRes.sellingPerPax, 5820);

// EXTRA TEST: FIXED MARKUP
console.log("\nRUNNING EXTRA TEST: Fixed Markup Amount");
const fixedQuote = { ...fullQuote, markupType: "FIXED", markupValue: 5000 };
const fRes = Quotations.calculateQuotation(fixedQuote);
assert("Fixed Markup Amount", fRes.markupAmount, 5000);
assert("Fixed Selling Price (19,400 + 5,000)", fRes.finalSellingPrice, 24400);

// EXTRA TEST: MULTI-CURRENCY CONVERSION (THB TO INR)
console.log("\nRUNNING EXTRA TEST: Currency Conversion (THB to INR at 2.45)");
const inrQuote = {
  adults: 2,
  children: 0,
  currency: "INR",
  markupType: "PERCENTAGE",
  markupValue: 20,
  hotels: [{ rooms: 1, nights: 2, rate: 2000, currency: "THB" }] // 4,000 THB = 9,800 INR
};
const inrRes = Quotations.calculateQuotation(inrQuote);
assert("Hotel Net in INR (4,000 THB * 2.45)", inrRes.totalNetCost, 9800);
assert("Markup 20% in INR (9,800 * 0.20)", inrRes.markupAmount, 1960);
assert("Selling Price in INR", inrRes.finalSellingPrice, 11760);

// EXTRA TEST: DATE MATH
console.log("\nRUNNING EXTRA TEST: Date Calculations");
assert("Days: 2026-12-01 to 2026-12-05", Utils.calculateDays("2026-12-01", "2026-12-05"), 5);
assert("Nights: 2026-12-01 to 2026-12-05", Utils.calculateNights("2026-12-01", "2026-12-05"), 4);

console.log("\n-------------------------------------------------------");
console.log(`TOTAL TESTS: ${passed + failed} | PASSED: ${passed} | FAILED: ${failed}`);
console.log("-------------------------------------------------------\n");

if (failed > 0) {
  process.exit(1);
}
