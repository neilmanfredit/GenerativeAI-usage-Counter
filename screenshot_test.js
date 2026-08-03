const { expect } = require('chai');
const { until, By } = require('selenium-webdriver');
const { WebDriver, Key } = require('vscode-extension-tester');

describe('AI Usage Counter Screenshot Test', function() {
    this.timeout(60000);

    let driver;

    before(async () => {
        driver = await new WebDriver().init();
    });

    after(async () => {
        await driver.quit();
    });

    it('should capture a screenshot of the extension dashboard', async () => {
        const extension = await driver.getExtension('neilmanfred.generativeai-usage-counter');
        await extension.activate();

        const view = await extension.openView('aiUsageCounter.aiUsageTree');
        await driver.wait(until.elementLocated(By.id('aiUsageTree')));

        const screenshotPath = './screenshots/dashboard.png';
        await driver.takeScreenshot().then((data) => {
            require('fs').writeFileSync(screenshotPath, data, 'base64');
        });

        expect(fs.existsSync(screenshotPath)).to.be.true;
    });
});
