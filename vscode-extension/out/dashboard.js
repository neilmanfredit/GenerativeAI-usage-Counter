"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.showDashboard = showDashboard;
const vscode = require("vscode");
function showDashboard(context, stats) {
    const panel = vscode.window.createWebviewPanel('aiUsageDashboard', 'AI Cognitive Resource Dashboard', vscode.ViewColumn.One, { enableScripts: true });
    const totalCost = stats.reduce((sum, s) => sum + s.cost, 0);
    let html = "<!DOCTYPE html>\n" +
        "<html lang=\"en\">\n" +
        "<head>\n" +
        "    <style>\n" +
        "        body { font-family: 'Inter', sans-serif; background-color: #f0f4f8; padding: 20px; color: #4a5568; }\n" +
        "        .hero { background-color: #0d1b3e; color: #ffffff; padding: 40px; border-radius: 12px; margin-bottom: 20px; text-align: center; }\n" +
        "        .hero h1 { margin: 0; font-family: 'Playfair Display', serif; }\n" +
        "        .hero .accent { color: #c8a82c; font-size: 24px; margin-top: 10px; }\n" +
        "        .card { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; margin-bottom: 15px; }\n" +
        "        .card h2 { margin-top: 0; color: #0d1b3e; border-bottom: 2px solid #c8a82c; padding-bottom: 10px; display: inline-block; }\n" +
        "        table { width: 100%; border-collapse: collapse; margin-top: 10px; }\n" +
        "        th, td { text-align: left; padding: 12px; border-bottom: 1px solid #e2e8f0; }\n" +
        "        th { color: #0d1b3e; }\n" +
        "        .total { font-weight: bold; background-color: #f0f4f8; }\n" +
        "    </style>\n" +
        "</head>\n" +
        "<body>\n" +
        "    <div class=\"hero\">\n" +
        "        <h1>Fredian Shield | AI Cognitive Allocation</h1>\n" +
        "        <div class=\"accent\">Total Estimated Cost: \$" + totalCost.toFixed(2) + "</div>\n" +
        "    </div>\n" +
        "    \n" +
        "    <div class=\"card\">\n" +
        "        <h2>Provider Breakdown</h2>\n" +
        "        <table>\n" +
        "            <tr>\n" +
        "                <th>Provider</th>\n" +
        "                <th>Tokens In</th>\n" +
        "                <th>Tokens Out</th>\n" +
        "                <th>Est. Cost</th>\n" +
        "            </tr>\n";
    stats.forEach(s => {
        html += "            <tr>\n" +
            "                <td>" + s.name + "</td>\n" +
            "                <td>" + s.tokensIn.toLocaleString() + "</td>\n" +
            "                <td>" + s.tokensOut.toLocaleString() + "</td>\n" +
            "                <td>\$" + s.cost.toFixed(2) + "</td>\n" +
            "            </tr>\n";
    });
    html += "        </table>\n" +
        "    </div>\n" +
        "</body>\n" +
        "</html>\n";
    panel.webview.html = html;
}
//# sourceMappingURL=dashboard.js.map