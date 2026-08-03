import * as vscode from 'vscode';
import { takeScreenshot } from '@vscode/vsce-tester';

async function run() {
    const extensionPath = vscode.extensions.getExtension('neilmanfred.generativeai-usage-counter')!.extensionPath;
    const testDataPath = `${extensionPath}/test/data/sample-analytics.log`;

    // Load sample data
    const data = fs.readFileSync(testDataPath, 'utf8');
    // Assuming there's a function to load data into the extension
    await loadDataIntoExtension(data);

    // Show dashboard
    await vscode.commands.executeCommand('aiUsageCounter.showDashboard');

    // Take screenshot
    const screenshotPath = `${extensionPath}/docs/screenshots/dashboard.png`;
    await takeScreenshot(screenshotPath);
}

run().catch(console.error);
