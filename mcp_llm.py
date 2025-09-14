from openai import OpenAI

client = OpenAI()

resp = client.responses.create(
    model="gpt-4o-mini",
    input="Raspberry Pi 5 の主な仕様を3点で要約し、出典URLも併記してください。",
    tools=[{
        "type": "mcp",
        "server_label": "brave",
        # Brave MCP (HTTPモード) をローカル 8080 で起動したと仮定
        "server_url": "http://localhost:8080",
        # 迷わせないため必要なツールに絞ると安定
        "allowed_tools": ["brave_web_search", "brave_news_search"],
        # 最初から承認フローを省略
        "require_approval": "never",
        # 認証が必要な場合はヘッダも渡せます（今回はサーバ側にキーを設定するので不要）
        # "headers": {"Authorization": "Bearer xxx"}
    }],
)