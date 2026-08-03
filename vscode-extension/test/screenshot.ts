// Automated screenshot capture is not feasible as a standalone script via
// vscode-extension-tester. That library's real API (ExTester) is a full
// Mocha + ChromeDriver harness that downloads VS Code and drives it via
// Selenium — there is no lightweight "take a screenshot" entry point.
//
// To capture a screenshot manually:
//   1. Build and install the extension:  npx @vscode/vsce package && code --install-extension *.vsix
//   2. Open VS Code, press Ctrl+Shift+P → "AI Usage: Show Dashboard"
//   3. Take a screenshot with your OS tool and save to docs/screenshots/
