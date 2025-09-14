# mcp_call.py
import subprocess, json, shutil, os

def call_brave_agent(query: str) -> str:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node が見つかりません。PATH を確認してください。")

    # Nodeの出力をバイナリで受け取る（text=False）。後でUTF-8でデコードする。
    proc = subprocess.run(
        [node, "index.mjs", query],
        capture_output=True,
        text=False,                 # ← 重要: バイナリで受け取る
        shell=False,
        env={**os.environ, "NODE_DISABLE_COLORS": "1", "FORCE_COLOR": "0"},  # 余計な色コード抑制
        check=False,                # 自前で returncode を見る
    )

    stdout = proc.stdout.decode("utf-8", errors="replace").strip()
    stderr = proc.stderr.decode("utf-8", errors="replace").strip()

    if proc.returncode != 0:
        raise RuntimeError(f"Node script failed (code {proc.returncode}).\nSTDERR:\n{stderr}")

    # もし他のログが混ざる可能性がある場合に備え、先頭/末尾のJSON行を拾う簡易ガード
    # ここでは素直に1行JSONを想定（index.mjs側がJSONのみをconsole.logする前提）。
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        # 万一混ざったら、波括弧の最初と最後を抜く簡易フォールバック
        import re
        m = re.search(r"\{.*\}", stdout, flags=re.S)
        if not m:
            raise RuntimeError(f"JSONの解析に失敗しました。STDOUT:\n{stdout}\n\nSTDERR:\n{stderr}")
        data = json.loads(m.group(0))

    return data["output"]

if __name__ == "__main__":
    # ans = call_brave_agent("https://news.ycombinator.com にアクセスして、'new' を開いてタイトルを3件教えて。そのあと30秒待って")
    ans = call_brave_agent("超魔界村について調べて")
    print("=== Python received ===")
    print(ans)
