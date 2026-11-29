const fs = require('fs');
const path = require('path');

const rootDir = path.resolve(__dirname, '..');
const srcDir = path.join(rootDir, 'src');
const distDir = path.join(rootDir, 'dist');

if (!fs.existsSync(distDir)) {
  fs.mkdirSync(distDir, { recursive: true });
}

const uiHtml = fs.readFileSync(path.join(srcDir, 'QuotationUI.html'), 'utf8');
const pdfHtml = fs.readFileSync(path.join(srcDir, 'QuotationPdfTemplate.html'), 'utf8');

const order = [
  'Config.gs',
  'Utils.gs',
  'Audit.gs',
  'Vehicles.gs',
  'Hotels.gs',
  'Transfers.gs',
  'Sightseeing.gs',
  'Guides.gs',
  'Agents.gs',
  'Quotations.gs',
  'Menu.gs',
  'Setup.gs',
  'Tests.gs'
];

let bundle = `/**
 * ==========================================================================
 * TRIPTOASIA DMC - COMPLETE ALL-IN-ONE SYSTEM ENGINE
 * Version: 2.0.0 (Master Pricing & Vehicle Architecture)
 * Architecture: 10 Dedicated Masters & 4 Core Pricing Methods:
 *   1. Hotel: Per Room / Per Night (Rooms * Nights * Rate)
 *   2. Transfer: Per Vehicle (Vehicles * Rate, Vehicles = ceil(Total Pax / Capacity))
 *   3. Sightseeing: Per Person ((Adults * Rate) + (Children * Rate) + (Infants * Rate))
 *   4. Sightseeing: Per Vehicle (Vehicles * Rate, Vehicles = ceil(Total Pax / Capacity))
 *
 * Dedicated Master Sheets:
 *   01_DESTINATION_MASTER
 *   02_SUPPLIER_MASTER
 *   03_VEHICLE_MASTER
 *   04_HOTEL_RATE_MASTER
 *   05_TRANSFER_RATE_MASTER
 *   06_SIGHTSEEING_RATE_MASTER
 *   07_GUIDE_RATE_MASTER
 *   08_EXTRA_SERVICE_MASTER
 *   10_AGENT_MARKUP_MASTER
 *
 * Features:
 *   - Standalone & Container-Bound Google Apps Script Deployment
 *   - Clickable B26 Dashboard Card & Mobile Web App Mode
 *   - Direct PDF Download & Instant Print Preview (bypassing Google Drive account redirection issues)
 *   - Supplier Net Cost completely isolated from Agent Selling Price & Markup
 * ==========================================================================
 */

// PRIMARY TOOLBAR & SHORTCUT ENTRY POINTS
function initializeDMCSystemEntry() { initializeDMCSystem(); }
function openQuotationBuilderEntry() { menuOpenQuotationBuilder(); }
function showDashboardEntry() { menuShowDashboard(); }
function refreshDashboardEntry() { menuRefreshDashboard(); }
function runSystemTestsEntry() { return runQuotationTestCases(); }

// EMBEDDED HTML TEMPLATES (Guarantees UI works even without separate HTML files)
var HTML_QUOTATION_UI = ${JSON.stringify(uiHtml)};

var HTML_QUOTATION_PDF_TEMPLATE = ${JSON.stringify(pdfHtml)};

`;

for (const file of order) {
  const filePath = path.join(srcDir, file);
  if (fs.existsSync(filePath)) {
    bundle += `\n\n// ==========================================================================\n`;
    bundle += `// FILE: ${file}\n`;
    bundle += `// ==========================================================================\n\n`;
    bundle += fs.readFileSync(filePath, 'utf8');
  } else {
    console.warn(`File missing: ${file}`);
  }
}

const outputPath = path.join(distDir, 'Code.gs');
fs.writeFileSync(outputPath, bundle, 'utf8');
console.log(`Bundle generated successfully: ${outputPath} (${(bundle.length / 1024).toFixed(1)} KB)`);
