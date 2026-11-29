/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Audit.gs
 * Description: Audit logging for user operations, revisions, duplicate actions, and master updates.
 */

var Audit = {
  /**
   * Log an action into AUDIT_LOG
   * @param {string} action - Action name (e.g. CREATE_QUOTATION, REVISE_QUOTATION)
   * @param {string} entityType - Entity type (e.g. QUOTATION, AGENT, MASTER)
   * @param {string} entityId - Associated ID
   * @param {string|object} details - Details or payload summary
   */
  log: function(action, entityType, entityId, details) {
    try {
      var ss = SpreadsheetApp.getActiveSpreadsheet();
      var sheet = ss.getSheetByName(CONFIG.SHEETS.AUDIT_LOG);
      if (!sheet) return;

      var logId = "AUD-" + new Date().getTime();
      var timestamp = new Date();
      var user = Utils.getCurrentUser();
      var detailsStr = (typeof details === "object") ? JSON.stringify(details) : String(details || "");

      sheet.appendRow([
        logId,
        timestamp,
        user,
        action,
        entityType,
        entityId,
        detailsStr
      ]);
    } catch (e) {
      console.error("Audit log failed: " + e.toString());
    }
  }
};
