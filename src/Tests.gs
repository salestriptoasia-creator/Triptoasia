/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Tests.gs
 * Description: Automated test runner for Section 13 critical quotation test cases.
 */

function runQuotationTestCases() {
  var results = [];
  var totalPassed = 0;
  var totalFailed = 0;

  function assert(testName, actual, expected) {
    var passed = (actual === expected);
    if (passed) {
      totalPassed++;
      results.push("PASS: " + testName + " => Expected: " + expected + ", Got: " + actual);
    } else {
      totalFailed++;
      results.push("FAIL: " + testName + " => Expected: " + expected + ", Got: " + actual);
    }
  }

  // TEST 0 - VEHICLE CAPACITY LOGIC
  // 23 pax in 10-seater = 3 vehicles
  var vReq = Vehicles.calculateVehiclesRequired(23, 10);
  assert("TEST 0 - VEHICLE CAPACITY: 23 pax in 10-seater = 3 vehicles", vReq, 3);
  assert("TEST 0 - VEHICLE CAPACITY: 10 pax in 10-seater = 1 vehicle", Vehicles.calculateVehiclesRequired(10, 10), 1);
  assert("TEST 0 - VEHICLE CAPACITY: 11 pax in 10-seater = 2 vehicles", Vehicles.calculateVehiclesRequired(11, 10), 2);

  // TEST 1 - HOTEL
  // 2 rooms * 3 nights * THB 2,000 = THB 12,000
  var hotelCost = Hotels.calculateCost(2, 3, 2000);
  assert("TEST 1 - HOTEL: 2 rooms * 3 nights * 2,000 THB", hotelCost, 12000);

  // TEST 2 - TRANSFER (Per Vehicle)
  // 23 pax in 10-seater = 3 vehicles * 3,000 THB = 9,000 THB
  var trfRes = Transfers.calculateCost(23, 10, 3000);
  assert("TEST 2 - TRANSFER: 23 pax in 10-seater requires 3 vehicles", trfRes.vehiclesRequired, 3);
  assert("TEST 2 - TRANSFER: 3 vehicles * 3,000 THB = 9,000 THB", trfRes.cost, 9000);
  assert("TEST 2 - TRANSFER Basis Check", trfRes.rateBasis, "Per Vehicle");

  // TEST 3 - SIGHTSEEING (Per Person)
  // 2 adults * 800 + 2 children * 400 = 2,400 THB
  var sgtPerPerson = Sightseeing.calculateCost("Per Person", 2, 2, 0, 800, 400, 0, 0, 10);
  assert("TEST 3 - SIGHTSEEING ADULT: 2 * 800 THB", sgtPerPerson.adultCost, 1600);
  assert("TEST 3 - SIGHTSEEING CHILD: 2 * 400 THB", sgtPerPerson.childCost, 800);
  assert("TEST 3 - SIGHTSEEING TOTAL TICKETS", sgtPerPerson.cost, 2400);

  // TEST 4 - SIGHTSEEING (Per Vehicle)
  // 23 pax in 10-seater charter = 3 vehicles * 2,500 THB = 7,500 THB
  var sgtPerVeh = Sightseeing.calculateCost("Per Vehicle", 23, 0, 0, 0, 0, 0, 2500, 10);
  assert("TEST 4 - SIGHTSEEING VEHICLE: 23 pax requires 3 vehicles", sgtPerVeh.vehiclesRequired, 3);
  assert("TEST 4 - SIGHTSEEING VEHICLE: 3 * 2,500 THB = 7,500 THB", sgtPerVeh.cost, 7500);

  // TEST 5 & 6 - COMPLETE QUOTATION COST & MARKUP
  // Total Net Cost = 12000 + 2500 + 2400 + 2500 = 19,400 THB
  // 20% Markup = 3,880 THB
  // Selling Price = 23,280 THB
  var fullQuotePayload = {
    adults: 2,
    children: 2,
    infants: 0,
    currency: "THB",
    markupType: "PERCENTAGE",
    markupValue: 20,
    roundingPolicy: "NONE",
    hotels: [
      { hotelName: "Holiday Inn Pattaya", rooms: 2, nights: 3, rate: 2000, currency: "THB" }
    ],
    transfers: [
      { route: "BKK Airport to Hotel", passengerCount: 4, vehicleCapacity: 10, rate: 2500, currency: "THB" }
    ],
    sightseeing: [
      { attractionName: "Coral Island", rateBasis: "Per Person", adultQty: 2, adultRate: 800, childQty: 2, childRate: 400, infantQty: 0, infantRate: 0, currency: "THB" },
      { attractionName: "Coral Island Speedboat Charter", rateBasis: "Per Vehicle", adultQty: 4, vehicleRate: 2500, vehicleCapacity: 10, currency: "THB" }
    ]
  };

  var calcResult = Quotations.calculateQuotation(fullQuotePayload);
  assert("TEST 5 - TOTAL NET COST (12k + 2.5k + 2.4k + 2.5k)", calcResult.totalNetCost, 19400);
  assert("TEST 6 - 20% MARKUP AMOUNT", calcResult.markupAmount, 3880);
  assert("TEST 6 - FINAL SELLING PRICE", calcResult.finalSellingPrice, 23280);
  assert("TEST 6 - COST PER PAX (4 paying pax)", calcResult.costPerPax, 4850);
  assert("TEST 6 - SELLING PER PAX (4 paying pax)", calcResult.sellingPerPax, 5820);

  // ADDITIONAL TEST: FIXED MARKUP
  var fixedPayload = JSON.parse(JSON.stringify(fullQuotePayload));
  fixedPayload.markupType = "FIXED";
  fixedPayload.markupValue = 5000;
  var fixedCalc = Quotations.calculateQuotation(fixedPayload);
  assert("EXTRA - FIXED MARKUP AMOUNT", fixedCalc.markupAmount, 5000);
  assert("EXTRA - FIXED SELLING PRICE (19,400 + 5,000)", fixedCalc.finalSellingPrice, 24400);

  // ADDITIONAL TEST: DATE MATH
  var days = Utils.calculateDays("2026-11-01", "2026-11-05");
  var nights = Utils.calculateNights("2026-11-01", "2026-11-05");
  assert("EXTRA - DATE DAYS CALCULATION (1st to 5th)", days, 5);
  assert("EXTRA - DATE NIGHTS CALCULATION (1st to 5th)", nights, 4);

  // Print results
  var summary = "=== TRIPTOASIA DMC TEST SUITE RESULTS ===\n" +
                "Total Tests: " + (totalPassed + totalFailed) + "\n" +
                "Passed: " + totalPassed + "\n" +
                "Failed: " + totalFailed + "\n\n" +
                results.join("\n");

  Logger.log(summary);
  return summary;
}
