from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import asyncio, os
import logging
import json
import re
import html
import mcp.types as types

def parse_brave_rawtext(raw: str):
    # 1件は3行（Title/URL/Description）＋空行の塊
    blocks = [b.strip() for b in raw.strip().split("\n\n") if b.strip()]
    items = []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if len(lines) < 2:  # Title と URL は最低限必要
            continue
        title = re.sub(r"^Title:\s*", "", lines[0], flags=re.I)
        url   = re.sub(r"^URL:\s*",   "", lines[1], flags=re.I)
        desc  = re.sub(r"^Description:\s*", "", lines[2], flags=re.I) if len(lines) >= 3 else ""
        # 簡易にタグ除去 & 実体参照デコード
        strip_tags = lambda s: re.sub(r"<[^>]+>", "", s)
        title = html.unescape(strip_tags(title))
        desc  = html.unescape(strip_tags(desc))
        items.append({"title": title, "url": url, "description": desc})
    return items

logging.basicConfig(level=logging.ERROR)   # ルートロガーを抑制


server_params = StdioServerParameters(
    command="npx",
    args=["-y", "brave-search-mcp"],  # npmのワンショット実行
    env={"BRAVE_API_KEY": "xxxxx"},
)

async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            # 例: Web検索
            res = await session.call_tool("brave_web_search", {"query": "Raspberry Pi 5 specs", "count": 5})
            # 1) structured があればそれを使う
            if res.structuredContent is not None:
                data = res.structuredContent
            else:
                if res.content and isinstance(res.content[0], types.TextContent):
                    raw = res.content[0].text or ""
                    data = {"results": parse_brave_rawtext(raw)}

            for i, r in enumerate(data["results"][:5], 1):
                print(f"{i}. {r['title']}\n   {r['url']}\n   {r['description']}\n")

asyncio.run(main())
