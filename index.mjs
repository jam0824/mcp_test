// index.mjs
// npm i @openai/agents
import { Agent, run, MCPServerStdio, MCPServerStreamableHttp } from "@openai/agents";

// Brave（検索）— 同一PCで子プロセス起動（stdio）
const brave = new MCPServerStdio({
  name: "brave",
  // 公式なら: "npx -y @brave/brave-search-mcp-server"
  fullCommand: "npx -y brave-search-mcp",
  env: { BRAVE_API_KEY: process.env.BRAVE_API_KEY },
});

// Playwright（ブラウザ操作）— ngrok の公開URLへ HTTP/SSE で接続
const playwright = new MCPServerStreamableHttp({
  name: "playwright",
  // ★ あなたの ngrok の https URL に置き換え（※Playwrightは /mcp がエンドポイント）
  url: process.env.PLAYWRIGHT_MCP_URL || "https://cef31baf7374.ngrok-free.app/mcp",
  // 認証をかけている場合はヘッダも渡せます:
  // requestInit: { headers: { Authorization: "Bearer xxx" } },
});

await brave.connect();
await playwright.connect();

try {
  const agent = new Agent({
    name: "multi-mcp-agent",
    model: "gpt-4o-mini",
    instructions: `
あなたはMCPツールを使ってユーザーの依頼を解決します。
- Web/ニュース/画像の検索: 「brave」を使う。
- 実ブラウザ操作（遷移/クリック/入力/待機など）: 「playwright」を使う。
- 出典URLや実行手順を簡潔に示し、日本語で答える。`,
    mcpServers: [brave, playwright],
  });

  const query =
    process.argv[2] ??
    "https://news.ycombinator.com にアクセスして 'new' を開き、タイトルを3件教えて";
  const result = await run(agent, query);

  process.stdout.write(JSON.stringify({ output: result.finalOutput }) + "\n");
} catch (e) {
  console.error(e?.stack || String(e));
  process.exitCode = 1;
} finally {
  await Promise.allSettled([brave.close(), playwright.close()]);
}
