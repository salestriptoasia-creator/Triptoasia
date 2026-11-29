/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Config.gs
 * Description: Master configuration, sheet names, ID prefixes, and business constants.
 */

var CONFIG = {
  APP_NAME: "TriptoAsia DMC Management System",
  VERSION: "2.0.0 (Master Pricing & Vehicle Architecture)",
  DEFAULT_CURRENCY: "THB",
  SUPPORTED_CURRENCIES: ["THB", "INR", "USD", "EUR"],

  // Sheet Names matching the 10 Master Architecture
  SHEETS: {
    DASHBOARD: "DASHBOARD",
    DESTINATION_MASTER: "01_DESTINATION_MASTER",
    SUPPLIER_MASTER: "02_SUPPLIER_MASTER",
    VEHICLE_MASTER: "03_VEHICLE_MASTER",
    HOTEL_RATE_MASTER: "04_HOTEL_RATE_MASTER",
    TRANSFER_RATE_MASTER: "05_TRANSFER_RATE_MASTER",
    SIGHTSEEING_RATE_MASTER: "06_SIGHTSEEING_RATE_MASTER",
    GUIDE_RATE_MASTER: "07_GUIDE_RATE_MASTER",
    EXTRA_SERVICE_MASTER: "08_EXTRA_SERVICE_MASTER",
    AGENT_MARKUP_MASTER: "10_AGENT_MARKUP_MASTER",
    QUOTATION_HISTORY: "QUOTATION_HISTORY",
    QUOTATION_ITEMS: "QUOTATION_ITEMS",
    CUSTOMER_MASTER: "CUSTOMER_MASTER",
    AUDIT_LOG: "AUDIT_LOG",
    SETTINGS: "SETTINGS"
  },

  // ID Prefixes
  PREFIXES: {
    DESTINATION: "DST",
    SUPPLIER: "SUP",
    VEHICLE: "VEH",
    HOTEL: "HTL",
    TRANSFER: "TRF",
    SIGHTSEEING: "SGT",
    GUIDE: "GUD",
    EXTRA: "EXT",
    AGENT: "AGT",
    QUOTATION: "QTN",
    BOOKING: "BKG",
    VOUCHER: "VCH",
    PAYMENT: "PAY",
    EXPENSE: "EXP",
    CUSTOMER: "CST",
    ITEM: "ITM",
    AUDIT: "AUD"
  },

  // Vehicle Categories
  VEHICLE_CATEGORIES: [
    "Sedan",
    "SUV",
    "MPV",
    "Van",
    "Mini Bus",
    "Coach",
    "Luxury Coach"
  ],

  // Room Types
  ROOM_TYPES: [
    "Standard",
    "Superior",
    "Deluxe",
    "Executive",
    "Suite",
    "Family Room"
  ],

  // Drive Folder Structure
  DRIVE_FOLDERS: {
    ROOT: "TriptoAsia DMC",
    QUOTATIONS: "01 Quotations",
    BOOKINGS: "02 Confirmed Bookings",
    HOTEL_VOUCHERS: "03 Hotel Vouchers",
    TRANSFER_VOUCHERS: "04 Transfer Vouchers",
    SIGHTSEEING_VOUCHERS: "05 Sightseeing Vouchers",
    ITINERARIES: "06 Complete Itineraries",
    SUPPLIER_DOCS: "07 Supplier Documents",
    FINANCIAL_REPORTS: "08 Financial Reports",
    BACKUPS: "09 Backups"
  },

  // Default Business Settings
  DEFAULTS: {
    MARKUP_PERCENT: 20.0,
    ROUNDING_POLICY: "NEAREST_10", // Options: NONE, NEAREST_1, NEAREST_10, NEAREST_100
    FINANCIAL_YEAR: "2026-2027",
    COMPANY_NAME: "TriptoAsia DMC Co., Ltd.",
    COMPANY_ADDRESS: "88/12 Sukhumvit Soi 55, Thonglor, Klongton Nua, Wattana, Bangkok 10110, Thailand",
    COMPANY_EMAIL: "reservations@triptoasia.com",
    COMPANY_PHONE: "+66 2 712 9900 / +66 81 234 5678",
    COMPANY_TAX_ID: "0105566012345",
    EXCHANGE_RATES: {
      "THB_THB": 1.0,
      "THB_INR": 2.45,  // 1 THB = 2.45 INR
      "INR_THB": 0.408, // 1 INR = 0.408 THB
      "USD_THB": 36.50, // 1 USD = 36.50 THB
      "THB_USD": 0.0274
    }
  },

  // Quotation Statuses
  QUOTATION_STATUS: {
    DRAFT: "Draft",
    SENT: "Sent",
    PENDING: "Pending",
    ACCEPTED: "Accepted",
    REJECTED: "Rejected",
    EXPIRED: "Expired"
  },

  // Professional Theme Colors
  THEME: {
    PRIMARY: "#0B3C5D",      // Deep Navy
    SECONDARY: "#1D2731",    // Charcoal
    ACCENT: "#328CC1",       // Cyan/Azure
    GOLD: "#D9B310",         // Gold accent
    SUCCESS: "#10B981",      // Emerald Green
    DANGER: "#E74C3C",       // Red
    HEADER_BG: "#1F4E78",    // Elegant blue header
    HEADER_FG: "#FFFFFF",
    ALT_ROW: "#F2F5F9"       // Soft blue-gray zebra row
  }
};
