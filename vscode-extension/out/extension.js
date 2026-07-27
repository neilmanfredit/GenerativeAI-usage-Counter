"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = require("vscode");
const parser_1 = require("./parser");
const treeView_1 = require("./treeView");
const dashboard_1 = require("./dashboard");
let myStatusBarItem;
let refreshInterval;
function activate(context) {
    myStatusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    myStatusBarItem.command = 'aiUsageCounter.showDashboard';
    context.subscriptions.push(myStatusBarItem);
    const stats = (0, parser_1.getStats)();
    const agg = (0, parser_1.getAggregatedStats)(stats);
    myStatusBarItem.text = "$(" + "pulse) AI: \\$" + agg.cost.toFixed(2);
    myStatusBarItem.tooltip = "Tokens In: " + agg.tokensIn + " | Tokens Out: " + agg.tokensOut;
    myStatusBarItem.show();
    const treeProvider = new treeView_1.ProviderTreeDataProvider(stats);
    vscode.window.registerTreeDataProvider('aiUsageTree', treeProvider);
    const disposable = vscode.commands.registerCommand('aiUsageCounter.showDashboard', () => {
        const currentStats = (0, parser_1.getStats)();
        (0, dashboard_1.showDashboard)(context, currentStats);
    });
    context.subscriptions.push(disposable);
    refreshInterval = setInterval(() => {
        const updatedStats = (0, parser_1.getStats)();
        const updatedAgg = (0, parser_1.getAggregatedStats)(updatedStats);
        myStatusBarItem.text = "$(" + "pulse) AI: \\$" + updatedAgg.cost.toFixed(2);
        myStatusBarItem.tooltip = "Tokens In: " + updatedAgg.tokensIn + " | Tokens Out: " + updatedAgg.tokensOut;
        treeProvider.refresh(updatedStats);
    }, 60000);
}
function deactivate() {
    if (refreshInterval)
        clearInterval(refreshInterval);
}
//# sourceMappingURL=extension.js.map