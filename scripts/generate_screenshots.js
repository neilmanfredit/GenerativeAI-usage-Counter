#!/usr/bin/env node
/**
 * generate_screenshots.js
 * Renders mock views of the AI Usage Dashboard and Status Bar using Playwright
 * and saves crisp PNG screenshots to docs/screenshots/.
 *
 * Usage: node scripts/generate_screenshots.js
 */

// Resolve playwright from global npm install if not in local node_modules
let playwrightPath;
try {
  playwrightPath = require.resolve('playwright');
} catch {
  playwrightPath = '/home/nixadmin/.npm-global/lib/node_modules/playwright';
}
const { chromium } = require(playwrightPath);
const path = require('path');
const fs = require('fs');

const OUT_DIR = path.join(__dirname, '..', 'docs', 'screenshots');
fs.mkdirSync(OUT_DIR, { recursive: true });

const NAVY  = '#0d1b3e';
const GOLD  = '#c8a82c';
const WHITE = '#ffffff';
const LIGHT = '#f0f4f8';
const BORDER = '#e2e8f0';
const TEXT  = '#4a5568';

const PROVIDERS = [
  { name: 'Claude Code',    tokensIn: 225_637, tokensOut: 1_991_764, cost: 116.86 },
  { name: 'Gemini CLI',     tokensIn: 33_265_535, tokensOut: 163_141, cost: 4.57  },
  { name: 'ChatGPT',        tokensIn: 0,      tokensOut: 0,        cost: 0.00  },
  { name: 'Codex',          tokensIn: 0,      tokensOut: 0,        cost: 0.00  },
  { name: 'GitHub Copilot', tokensIn: 0,      tokensOut: 0,        cost: 0.00  },
];

const totalCost = PROVIDERS.reduce((s, p) => s + p.cost, 0).toFixed(2);

function fmtNum(n) {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + 'M';
  if (n >= 1_000)     return (n / 1_000).toFixed(1)     + 'k';
  return n.toString();
}

function providerRows() {
  return PROVIDERS.map(p => `
    <tr>
      <td>${p.name}</td>
      <td>${fmtNum(p.tokensIn)}</td>
      <td>${fmtNum(p.tokensOut)}</td>
      <td>$${p.cost.toFixed(2)}</td>
    </tr>`).join('');
}

const DASHBOARD_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Usage Dashboard</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: ${LIGHT};
    padding: 24px;
    color: ${TEXT};
    width: 900px;
  }
  .hero {
    background: ${NAVY};
    color: ${WHITE};
    padding: 32px 40px;
    border-radius: 12px;
    margin-bottom: 20px;
    text-align: center;
  }
  .hero h1 {
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.5px;
    margin-bottom: 8px;
  }
  .hero .subtitle {
    font-size: 13px;
    opacity: 0.7;
    margin-bottom: 12px;
  }
  .hero .total-cost {
    color: ${GOLD};
    font-size: 28px;
    font-weight: 800;
  }
  .hero .cost-label {
    color: ${GOLD};
    font-size: 13px;
    opacity: 0.9;
    margin-top: 4px;
  }
  .card {
    background: ${WHITE};
    border: 1px solid ${BORDER};
    border-radius: 10px;
    padding: 20px 24px;
    margin-bottom: 16px;
  }
  .card-title {
    font-size: 14px;
    font-weight: 700;
    color: ${NAVY};
    border-bottom: 2px solid ${GOLD};
    padding-bottom: 8px;
    margin-bottom: 16px;
    display: inline-block;
    letter-spacing: 0.3px;
    text-transform: uppercase;
  }
  table { width: 100%; border-collapse: collapse; }
  th {
    text-align: left;
    padding: 10px 14px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: ${NAVY};
    background: ${LIGHT};
    border-bottom: 2px solid ${BORDER};
  }
  td {
    text-align: left;
    padding: 11px 14px;
    font-size: 13px;
    border-bottom: 1px solid ${BORDER};
  }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: #f8fafc; }
  .zero { color: #a0aec0; }
  .cost-val { font-weight: 600; color: ${NAVY}; }
  .cost-pos { font-weight: 700; color: #2d6a4f; }
  .pill {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 9999px;
    font-size: 11px;
    font-weight: 600;
    background: ${GOLD}22;
    color: #92700a;
  }
  .summary-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
    margin-bottom: 16px;
  }
  .summary-card {
    background: ${WHITE};
    border: 1px solid ${BORDER};
    border-radius: 10px;
    padding: 16px 20px;
    text-align: center;
  }
  .summary-card .val {
    font-size: 22px;
    font-weight: 800;
    color: ${NAVY};
  }
  .summary-card .lbl {
    font-size: 11px;
    color: #718096;
    margin-top: 4px;
    text-transform: uppercase;
    letter-spacing: 0.4px;
  }
  .accent-bar {
    height: 3px;
    background: linear-gradient(90deg, ${GOLD}, ${NAVY});
    border-radius: 2px;
    margin-bottom: 20px;
  }
</style>
</head>
<body>
<div class="hero">
  <div class="subtitle">Fredian Shield — Cognitive Resource Allocation</div>
  <h1>AI Usage Counter Dashboard</h1>
  <div class="total-cost">$${totalCost}</div>
  <div class="cost-label">Total Estimated Cost · All Providers</div>
</div>
<div class="accent-bar"></div>
<div class="summary-grid">
  <div class="summary-card">
    <div class="val">58</div>
    <div class="lbl">Active Sessions</div>
  </div>
  <div class="summary-card">
    <div class="val">33.5M</div>
    <div class="lbl">Total Tokens In</div>
  </div>
  <div class="summary-card">
    <div class="val">2.15M</div>
    <div class="lbl">Total Tokens Out</div>
  </div>
</div>
<div class="card">
  <div class="card-title">Provider Breakdown</div>
  <table>
    <thead>
      <tr>
        <th>Provider</th>
        <th>Tokens In</th>
        <th>Tokens Out</th>
        <th>Est. Cost</th>
      </tr>
    </thead>
    <tbody>
      ${providerRows()}
    </tbody>
  </table>
</div>
<div class="card">
  <div class="card-title">Top Projects by Cost</div>
  <table>
    <thead>
      <tr><th>Project</th><th>Tool</th><th>Sessions</th><th>Est. Cost</th></tr>
    </thead>
    <tbody>
      <tr><td>~/repos/astro-rig</td><td><span class="pill">Claude</span></td><td>19</td><td class="cost-pos">$53.91</td></tr>
      <tr><td>~/repos/astro-rig/mobile-controller</td><td><span class="pill">Claude</span></td><td>2</td><td class="cost-pos">$35.20</td></tr>
      <tr><td>~/repos</td><td><span class="pill">Claude</span></td><td>9</td><td class="cost-pos">$9.50</td></tr>
      <tr><td>~/repos/neil-manfred-cv</td><td><span class="pill">Claude</span></td><td>1</td><td class="cost-pos">$8.85</td></tr>
      <tr><td>~/repos/GenerativeAI-usage-Counter</td><td><span class="pill">Gemini</span></td><td>3</td><td class="cost-pos">$2.84</td></tr>
    </tbody>
  </table>
</div>
</body>
</html>`;

const STATUSBAR_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Status Bar Preview</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #1e1e1e;
    width: 900px;
    height: 240px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
  }
  .editor-area {
    flex: 1;
    padding: 20px 28px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
  }
  .breadcrumb {
    font-size: 12px;
    color: #858585;
    margin-bottom: 10px;
    letter-spacing: 0.2px;
  }
  .breadcrumb span { color: #cccccc; }
  .code-line {
    font-family: 'Cascadia Code', 'Fira Code', monospace;
    font-size: 13px;
    color: #9cdcfe;
    margin-bottom: 4px;
    white-space: nowrap;
  }
  .kw  { color: #569cd6; }
  .fn  { color: #dcdcaa; }
  .str { color: #ce9178; }
  .cm  { color: #6a9955; }
  .statusbar {
    height: 26px;
    background: ${NAVY};
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 14px;
    font-size: 12px;
    color: rgba(255,255,255,0.85);
    flex-shrink: 0;
  }
  .sb-left  { display: flex; align-items: center; gap: 14px; }
  .sb-right { display: flex; align-items: center; gap: 14px; }
  .sb-item  { display: flex; align-items: center; gap: 5px; cursor: pointer; padding: 0 4px; }
  .sb-item:hover { background: rgba(255,255,255,0.1); border-radius: 3px; }
  .branch-icon { font-size: 13px; }
  .ai-badge {
    background: ${GOLD};
    color: ${NAVY};
    border-radius: 3px;
    padding: 1px 7px;
    font-weight: 700;
    font-size: 11.5px;
    letter-spacing: 0.3px;
  }
  .remote { color: rgba(255,255,255,0.6); font-size: 11px; }
  .errors   { color: #f48771; }
  .warnings { color: #cca700; }
  .ln-col   { color: rgba(255,255,255,0.7); }
</style>
</head>
<body>
<div class="editor-area">
  <div class="breadcrumb">EXPLORER › <span>parser.ts</span> › <span>getStats</span></div>
  <div class="code-line"><span class="kw">export function</span> <span class="fn">getStats</span>(): ProviderStats[] {</div>
  <div class="code-line">&nbsp;&nbsp;<span class="kw">const</span> stats: ProviderStats[] = [];</div>
  <div class="code-line">&nbsp;&nbsp;<span class="cm">// Parse Claude Code ~/.claude/projects/**/*.jsonl</span></div>
  <div class="code-line">&nbsp;&nbsp;<span class="kw">const</span> claudeDir = <span class="fn">path.join</span>(home, <span class="str">'.claude'</span>);</div>
</div>
<div class="statusbar">
  <div class="sb-left">
    <div class="sb-item"><span class="branch-icon">⎇</span> main</div>
    <div class="sb-item remote">origin/main ✓</div>
  </div>
  <div class="sb-right">
    <div class="sb-item errors">⊗ 0</div>
    <div class="sb-item warnings">⚠ 0</div>
    <div class="sb-item ai-badge">⚡ AI: $121.43</div>
    <div class="sb-item ln-col">Ln 42, Col 18</div>
    <div class="sb-item">TypeScript</div>
    <div class="sb-item">UTF-8</div>
  </div>
</div>
</body>
</html>`;

(async () => {
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ deviceScaleFactor: 2 });

  // Dashboard screenshot
  const dashPage = await ctx.newPage();
  await dashPage.setViewportSize({ width: 900, height: 800 });
  await dashPage.setContent(DASHBOARD_HTML, { waitUntil: 'networkidle' });
  const dashHeight = await dashPage.evaluate(() => document.body.scrollHeight);
  await dashPage.setViewportSize({ width: 900, height: dashHeight });
  const dashOut = path.join(OUT_DIR, 'dashboard-preview.png');
  await dashPage.screenshot({ path: dashOut, fullPage: true });
  console.log('Dashboard screenshot saved:', dashOut);

  // Status bar screenshot
  const sbPage = await ctx.newPage();
  await sbPage.setViewportSize({ width: 900, height: 240 });
  await sbPage.setContent(STATUSBAR_HTML, { waitUntil: 'networkidle' });
  const sbOut = path.join(OUT_DIR, 'statusbar-preview.png');
  await sbPage.screenshot({ path: sbOut });
  console.log('Status bar screenshot saved:', sbOut);

  await browser.close();
  console.log('Done — screenshots written to docs/screenshots/');
})();
