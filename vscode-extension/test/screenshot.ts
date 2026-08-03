import * as fs from 'fs';
import { CodeceptJS } from 'vscode-extension-tester';

async function run() {
    const extensionPath = vscode.extensions.getExtension('neilmanfred.generativeai-usage-counter')!.extensionPath;
    const testDataPath = `${extensionPath}/test/data/sample-analytics.log`;

    // Initialize the test environment
    const codeceptjs = new CodeceptJS();
    await codeceptjs.init();

    // Open the extension dashboard
    await vscode.commands.executeCommand('aiUsageCounter.showDashboard');

    // Take screenshot
    const screenshotPath = `${extensionPath}/docs/screenshots/dashboard.png`;
    await codeceptjs.takeScreenshot(screenshotPath);

    // Clean up
    await codeceptjs.teardown();
}

run().catch(console.error);
