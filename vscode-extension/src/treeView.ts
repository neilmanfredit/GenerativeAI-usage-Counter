import * as vscode from 'vscode';
import { ProviderStats } from './parser';

export class ProviderTreeDataProvider implements vscode.TreeDataProvider<ProviderTreeItem> {
    private _onDidChangeTreeData = new vscode.EventEmitter<ProviderTreeItem | undefined | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;
    private stats: ProviderStats[] = [];

    constructor(stats: ProviderStats[]) {
        this.stats = stats;
    }

    refresh(stats: ProviderStats[]): void {
        this.stats = stats;
        this._onDidChangeTreeData.fire();
    }

    getTreeItem(element: ProviderTreeItem): vscode.TreeItem {
        return element;
    }

    getChildren(element?: ProviderTreeItem): vscode.ProviderResult<ProviderTreeItem[]> {
        if (!element) {
            return Promise.resolve(this.stats.map(s => new ProviderTreeItem(s)));
        }
        return Promise.resolve([]);
    }
}

export class ProviderTreeItem extends vscode.TreeItem {
    constructor(public readonly stat: ProviderStats) {
        super(stat.name, vscode.TreeItemCollapsibleState.None);
        this.description = "$" + stat.cost.toFixed(2) + " | In: " + this.format(stat.tokensIn) + " | Out: " + this.format(stat.tokensOut);
    }

    format(num: number) {
        return num > 1000 ? (num/1000).toFixed(1) + 'k' : num.toString();
    }
}
