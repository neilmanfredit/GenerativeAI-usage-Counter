import * as fs from 'fs';
import * as path from 'path';
import * as os from 'os';

export interface ProviderStats {
    name: string;
    tokensIn: number;
    tokensOut: number;
    cost: number;
}

const PRICING = {
    claude: { in: 3.0, out: 15.0, c_read: 0.3, c_write: 3.75 },
    gemini_flash: { in: 0.075, out: 0.3, cached: 0.01875 },
    chatgpt: { in: 2.5, out: 10.0 },
    codex: { in: 1.5, out: 7.5 },
    // Aider delegates to the underlying model; these rates assume claude-3-5-sonnet as default
    aider: { in: 3.0, out: 15.0 }
};

function getHomeDir() { return os.homedir(); }

function parseTokensFromFile(filePath: string): { inp: number, outp: number } {
    let inp = 0;
    let outp = 0;
    try {
        if (!fs.existsSync(filePath)) return { inp, outp };
        const content = fs.readFileSync(filePath, 'utf-8');
        const promptMatches = content.match(/"(?:prompt_tokens|input_tokens|promptTokens|tokens_sent|input)"\s*:\s*(\d+)/g);
        const compMatches = content.match(/"(?:completion_tokens|output_tokens|completionTokens|tokens_received|output)"\s*:\s*(\d+)/g);
        
        if (promptMatches) {
            promptMatches.forEach(m => {
                const val = m.match(/\d+/);
                if (val) inp += parseInt(val[0], 10);
            });
        }
        if (compMatches) {
            compMatches.forEach(m => {
                const val = m.match(/\d+/);
                if (val) outp += parseInt(val[0], 10);
            });
        }
    } catch (e) {}
    return { inp, outp };
}

function scanDir(dir: string, ext: string): string[] {
    let results: string[] = [];
    try {
        if (!fs.existsSync(dir)) return results;
        const list = fs.readdirSync(dir);
        list.forEach(file => {
            const filePath = path.join(dir, file);
            const stat = fs.statSync(filePath);
            if (stat && stat.isDirectory()) {
                results = results.concat(scanDir(filePath, ext));
            } else if (filePath.endsWith(ext)) {
                results.push(filePath);
            }
        });
    } catch (e) {}
    return results;
}

export function getStats(): ProviderStats[] {
    const stats: ProviderStats[] = [
        { name: 'Claude Code', tokensIn: 0, tokensOut: 0, cost: 0 },
        { name: 'Gemini CLI', tokensIn: 0, tokensOut: 0, cost: 0 },
        { name: 'ChatGPT', tokensIn: 0, tokensOut: 0, cost: 0 },
        { name: 'Codex', tokensIn: 0, tokensOut: 0, cost: 0 },
        { name: 'GitHub Copilot', tokensIn: 0, tokensOut: 0, cost: 0 },
        { name: 'Aider', tokensIn: 0, tokensOut: 0, cost: 0 }
    ];

    const home = getHomeDir();

    const claudeDir = process.env.CLAUDE_DIR || path.join(home, '.claude');
    scanDir(claudeDir, '.jsonl').forEach(f => {
        const { inp, outp } = parseTokensFromFile(f);
        stats[0].tokensIn += inp;
        stats[0].tokensOut += outp;
        stats[0].cost += (inp * PRICING.claude.in + outp * PRICING.claude.out) / 1000000;
    });

    const geminiDir = process.env.GEMINI_CLI_HOME || path.join(home, '.gemini');
    const geminiFiles = scanDir(geminiDir, '.jsonl').concat(scanDir(geminiDir, '.json'));
    geminiFiles.forEach(f => {
        const { inp, outp } = parseTokensFromFile(f);
        stats[1].tokensIn += inp;
        stats[1].tokensOut += outp;
        stats[1].cost += (inp * PRICING.gemini_flash.in + outp * PRICING.gemini_flash.out) / 1000000;
    });

    const chatgptDir = process.env.OPENAI_DIR || path.join(home, '.openai');
    scanDir(chatgptDir, '.json').forEach(f => {
        const { inp, outp } = parseTokensFromFile(f);
        stats[2].tokensIn += inp;
        stats[2].tokensOut += outp;
        stats[2].cost += (inp * PRICING.chatgpt.in + outp * PRICING.chatgpt.out) / 1000000;
    });

    const codexDir = process.env.CODEX_DIR || path.join(home, '.codex');
    scanDir(codexDir, '.json').forEach(f => {
        const { inp, outp } = parseTokensFromFile(f);
        stats[3].tokensIn += inp;
        stats[3].tokensOut += outp;
        stats[3].cost += (inp * PRICING.codex.in + outp * PRICING.codex.out) / 1000000;
    });

    const copilotDirs: string[] = [];
    copilotDirs.push(path.join(home, '.config', 'github-copilot'));
    copilotDirs.push(path.join(home, 'Library', 'Logs', 'GitHub Copilot'));
    copilotDirs.push(path.join(home, '.config', 'Code', 'logs'));
    copilotDirs.push(path.join(home, 'Library', 'Application Support', 'Code', 'logs'));
    if (process.env.LOCALAPPDATA) copilotDirs.push(path.join(process.env.LOCALAPPDATA, 'GitHub Copilot'));
    if (process.env.APPDATA) {
        copilotDirs.push(path.join(process.env.APPDATA, 'Microsoft', 'VisualStudio'));
        copilotDirs.push(path.join(process.env.APPDATA, 'Code', 'logs'));
    }
    
    copilotDirs.forEach(dir => {
        scanDir(dir, '.log').forEach(f => {
            const { inp, outp } = parseTokensFromFile(f);
            stats[4].tokensIn += inp;
            stats[4].tokensOut += outp;
        });
    });

    const aiderAnalytics = path.join(home, '.aider', 'analytics.jsonl');
    const { inp: aiderInp, outp: aiderOutp } = parseTokensFromFile(aiderAnalytics);
    stats[5].tokensIn += aiderInp;
    stats[5].tokensOut += aiderOutp;
    stats[5].cost += (aiderInp * PRICING.aider.in + aiderOutp * PRICING.aider.out) / 1000000;

    return stats;
}

export function getAggregatedStats(stats: ProviderStats[]) {
    return stats.reduce((acc, curr) => ({
        tokensIn: acc.tokensIn + curr.tokensIn,
        tokensOut: acc.tokensOut + curr.tokensOut,
        cost: acc.cost + curr.cost
    }), { tokensIn: 0, tokensOut: 0, cost: 0 });
}
