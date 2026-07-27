"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.ProviderTreeItem = exports.ProviderTreeDataProvider = void 0;
const vscode = require("vscode");
class ProviderTreeDataProvider {
    constructor(stats) {
        this._onDidChangeTreeData = new vscode.EventEmitter();
        this.onDidChangeTreeData = this._onDidChangeTreeData.event;
        this.stats = [];
        this.stats = stats;
    }
    refresh(stats) {
        this.stats = stats;
        this._onDidChangeTreeData.fire();
    }
    getTreeItem(element) {
        return element;
    }
    getChildren(element) {
        if (!element) {
            return Promise.resolve(this.stats.map(s => new ProviderTreeItem(s)));
        }
        return Promise.resolve([]);
    }
}
exports.ProviderTreeDataProvider = ProviderTreeDataProvider;
class ProviderTreeItem extends vscode.TreeItem {
    constructor(stat) {
        super(stat.name, vscode.TreeItemCollapsibleState.None);
        this.stat = stat;
        this.description = "$" + stat.cost.toFixed(2) + " | In: " + this.format(stat.tokensIn) + " | Out: " + this.format(stat.tokensOut);
    }
    format(num) {
        return num > 1000 ? (num / 1000).toFixed(1) + 'k' : num.toString();
    }
}
exports.ProviderTreeItem = ProviderTreeItem;
//# sourceMappingURL=treeView.js.map