// index.mjs
import { Agent, run, MCPServerStdio } from "@openai/agents";

const brave = new MCPServerStdio({
  name: "brave",
  fullCommand: "npx -y brave-search-mcp",
  env: { BRAVE_API_KEY: process.env.BRAVE_API_KEY },
});

try {
  await brave.connect();

  const agent = new Agent({
    name: "my-agent",
    model: "gpt-4o-mini",
    instructions: "Use Brave MCP to search and summarize with sources. Reply in Japanese.",
    mcpServers: [brave],
  });

  const query = process.argv[2] ?? "Raspberry Pi 5 の仕様を3点で。出典も。";
  const result = await run(agent, query);

  // 標準出力はJSONのみにする
  process.stdout.write(JSON.stringify({ output: result.finalOutput }) + "\n");
} catch (e) {
  // 例外は標準エラーに出す
  console.error(e?.stack || String(e));
  process.exitCode = 1;
} finally {
  await brave.close().catch(() => {});
}
