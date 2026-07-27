import * as vscode from 'vscode';
import { getStats, getAggregatedStats } from './parser';
import { ProviderTreeDataProvider } from './treeView';
import { showDashboard } from './dashboard';

let myStatusBarItem: vscode.StatusBarItem;
let refreshInterval: NodeJS.Timeout;

export function activate(context: vscode.ExtensionContext) {
    myStatusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    myStatusBarItem.command = 'aiUsageCounter.showDashboard';
    context.subscriptions.push(myStatusBarItem);

    const stats = getStats();
    const agg = getAggregatedStats(stats);
    
    myStatusBarItem.text = "$(" + "pulse) AI: \\$" + agg.cost.toFixed(2);
    myStatusBarItem.tooltip = "Tokens In: " + agg.tokensIn + " | Tokens Out: " + agg.tokensOut;
    myStatusBarItem.show();

    const treeProvider = new ProviderTreeDataProvider(stats);
    vscode.window.registerTreeDataProvider('aiUsageTree', treeProvider);

    const disposable = vscode.commands.registerCommand('aiUsageCounter.showDashboard', () => {
        const currentStats = getStats();
        showDashboard(context, currentStats);
    });
    context.subscriptions.push(disposable);

    refreshInterval = setInterval(() => {
        const updatedStats = getStats();
        const updatedAgg = getAggregatedStats(updatedStats);
        myStatusBarItem.text = "$(" + "pulse) AI: \\$" + updatedAgg.cost.toFixed(2);
        myStatusBarItem.tooltip = "Tokens In: " + updatedAgg.tokensIn + " | Tokens Out: " + updatedAgg.tokensOut;
        treeProvider.refresh(updatedStats);
    }, 60000);
}

export function deactivate() {
    if (refreshInterval) clearInterval(refreshInterval);
}
