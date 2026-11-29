/**
 * TRIPTOASIA DMC - MANAGEMENT SYSTEM
 * File: Agents.gs
 * Description: Agent Markup Master data management.
 * Separates supplier net cost from agent markup and selling prices.
 */

var Agents = {
  /**
   * Get all active agents from 10_AGENT_MARKUP_MASTER or AGENT_MASTER
   */
  getActiveAgents: function() {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = Utils.getMasterSheet(ss, "AGENT_MARKUP");
    if (!sheet || sheet.getLastRow() <= 1) return [];

    var lastCol = Math.min(sheet.getLastColumn(), 17);
    var data = sheet.getRange(2, 1, sheet.getLastRow() - 1, lastCol).getValues();
    var agents = [];

    for (var i = 0; i < data.length; i++) {
      var row = data[i];
      // Check status column (index 9 in 10-col sheet or index 15 in 17-col sheet)
      var status = String(row[9] !== undefined ? row[9] : (row[15] || "")).trim().toLowerCase();
      if (status === "active" || status === "") {
        agents.push({
          id: String(row[0] || ""),
          name: String(row[1] || ""),
          contactPerson: String(row[2] || ""),
          city: String(row[3] || ""),
          defaultMarkupPercent: parseFloat(row[4] !== undefined ? row[4] : (row[11] || 20)) || 20,
          fixedMarkup: parseFloat(row[5] !== undefined ? row[5] : (row[12] || 0)) || 0,
          defaultCurrency: String(row[6] || row[10] || "THB"),
          paymentTerms: String(row[7] || row[14] || "Advance"),
          creditLimit: parseFloat(row[8] || row[13] || 0) || 0
        });
      }
    }
    return agents;
  },

  getAgentById: function(agentId) {
    if (!agentId) return null;
    var agents = this.getActiveAgents();
    for (var i = 0; i < agents.length; i++) {
      if (agents[i].id === agentId || agents[i].name === agentId) {
        return agents[i];
      }
    }
    return null;
  }
};
