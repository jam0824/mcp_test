# MCP エージェント環境セットアップ（Windows + Python + Node）

このリポは **Python から Node の Agents SDK を呼び出し**、
- **Brave Search MCP（stdio, ローカル子プロセス）**
- **Playwright MCP（HTTP/SSE, ngrok 経由のリモート）**

を **LLM (gpt-4o-mini)** に自動選択させて使う最小構成です。  
以下の手順に従えば、`python mcp_call.py "<指示>"` で検索／ブラウザ操作まで実行できます。

---

## 構成ファイル

```
.
├─ mcp_call.py           # Python 入口（Node の index.mjs をサブプロセス起動）
├─ index.mjs             # Agents SDK（Brave=stdio, Playwright=HTTP/SSE）
└─ （任意）.env          # 環境変数をまとめる場合
```

---

## 前提条件

- **Windows（PowerShell）**
- **Python 3.10+**（3.11推奨）
- **Node.js 20+（推奨 22） / npm**
- ngrok（無料OK）

> すでに `npm i @openai/agents`、`pip install --upgrade openai` は済んでいる前提です。

---

## 1. APIキーとURLの準備

- OpenAI: `OPENAI_API_KEY`
- Brave Search: `BRAVE_API_KEY`
- Playwright MCP の公開URL（ngrok で後述）。Playwright は **`/mcp` がエンドポイント** です。

例：`https://<random>.ngrok-free.app/mcp`

---

## 2. Brave Search MCP をローカル（stdio）で使う

**何もしなくてOK**（`index.mjs` が `npx -y brave-search-mcp` を子プロセス起動）。  
ただし **`BRAVE_API_KEY` は必須** です。

永続化したいときは以下。
```powershell
[Environment]::SetEnvironmentVariable("BRAVE_API_KEY", "あなたのAPIキー", "User")
```

---

## 3. Playwright MCP をリモート（HTTP/SSE）で公開

### 3.1 Playwright MCP をローカル or Raspberry Pi で起動

```powershell
# 例: ポート 8931 で待受、GUIを見たいなら HEADLESS は未設定（デフォで可視）
npx -y @playwright/mcp@latest --host 0.0.0.0 --port 8931

# （ブラウザが未導入なら）一度だけ
npx playwright install chromium
```

### 3.2 ngrok で公開（別ターミナル）

```powershell
ngrok config add-authtoken <YOUR_NGROK_TOKEN>   # 初回のみ
ngrok http 8931
```
domainを固定している場合は以下。
```powershell
$ ngrok http --domain=<コピーしたドメイン> <ポート（例:3000）>
```

表示に出る **https の Forwarding URL** をメモ：  
例）`https://abc123.ngrok-free.app -> http://localhost:8931`

> **Playwright は `/mcp` がエンドポイント**：最終URLは `https://abc123.ngrok-free.app/mcp`。

---

## 4. 環境変数の設定（推奨：.env か 実行前にPowerShellで都度設定）

### 4.1 実行セッションで都度設定する例

```powershell
$env:OPENAI_API_KEY = "sk-..."
$env:BRAVE_API_KEY  = "..."

# ngrok のURLは毎回変わる → 都度更新
$env:PLAYWRIGHT_MCP_URL = "https://abc123.ngrok-free.app/mcp"
```

### 4.2 .env を使う（任意）

`.env`（プロジェクト直下）:
```
OPENAI_API_KEY=sk-...
BRAVE_API_KEY=...
PLAYWRIGHT_MCP_URL=https://abc123.ngrok-free.app/mcp
```

`index.mjs` の先頭で `dotenv` を有効化：

```bash
npm i dotenv
```

```js
// index.mjs の先頭に追加
import "dotenv/config";
```

---

## 5. 実行

```powershell
# 例1: ニュースサイトを開いて遷移＆抽出
python mcp_call.py "https://news.ycombinator.com にアクセスして、'new' を開いてタイトルを3件教えて"

# 例2: 普通の検索
python mcp_call.py "超魔界村について調べて"
```

> `mcp_call.py` は Node の標準出力(JSON)をUTF-8で受け取って整形します。  
> `index.mjs` は **標準出力をJSONのみ**にしているため、連携が安定します。

---

## 6. よくあるエラーと対処

### 6.1 `BRAVE_API_KEY environment variable is required`
- `BRAVE_API_KEY` が Node 子プロセスに渡っていません。  
  → PowerShell で `$env:BRAVE_API_KEY="..."` を設定、または `mcp_call.py` の `env` に直書き。

### 6.2 `Error POSTing to endpoint (HTTP 404): The endpoint ... is offline. ERR_NGROK_3200`
- `PLAYWRIGHT_MCP_URL` が古い（ngrok は起動ごとにURLが変わる）。  
  → ngrok の **最新URLに更新**。**末尾 `/mcp`** を忘れずに。

### 6.3 Windows で標準出力の文字化け／デコードエラー
- `mcp_call.py` は **バイナリで受け → UTF-8 decode** にしているため回避済み。  
  それでも混在ログで JSON パースに失敗したら、`index.mjs` 側の **stdout は JSON のみ**、ログは stderr へ。

### 6.4 npx が見つからない／プロンプトが出て止まる
- `where npx` で PATH を確認。  
- `fullCommand: "npx -y ..."` の **`-y`** で確認プロンプトをスキップ。

### 6.5 Playwright の画面がすぐ閉じる／見えない
- GUI を見たい → Playwright MCP を **headless なし（デフォ）**で起動（`--headless` を付けない）。  
- 画面を残したい → 運用上は **ユーザーデータを指定**するのが安全：  
  `--user-data-dir=./playwright-profile`（公式CLIのオプション。プロファイルが保持されます）

> 画面確認は公開側のマシン（例：Raspberry Pi など）で行います。リモートからは VNC 等でデスクトップを覗く形が一般的です。

---

## 7. 追加Tips

- **allowedTools** でツールを絞ると、モデルの選択が安定＆高速化します。
- デバッグ時は、`index.mjs` 内で `result.toolInvocations` を stderr に出すと、どの MCP ツールがどう呼ばれたか見えます：
  ```js
  // after run(agent, query)
  // console.error(JSON.stringify(result.toolInvocations, null, 2));
  ```
- 長期運用は ngrok Free だと URL が変わります。固定化したいときは ngrok の **カスタムドメイン**か **cloudflared tunnel** を検討。

---

## 8. アップデート

```powershell
# Nodeパッケージ
npm i @openai/agents@latest

# Pythonライブラリ
pip install --upgrade openai
```

---

## 9. 仕組みの要約（アーキテクチャ）

```
Python(mcp_call.py)
  └─(subprocess)→ Node(index.mjs) [Agents SDK]
        ├─ Brave MCP (stdio; npx brave-search-mcp)
        └─ Playwright MCP (HTTP/SSE; https://<ngrok>/mcp)
               ↑
            ngrok ← Playwright MCP（port 8931）
```

---

## 10. 動作確認チェックリスト

- [ ] `OPENAI_API_KEY` / `BRAVE_API_KEY` を設定した
- [ ] Playwright MCP を `--port 8931 --host 0.0.0.0` で起動した
- [ ] `ngrok http 8931` の URL を `PLAYWRIGHT_MCP_URL`（末尾 `/mcp`）に設定した
- [ ] `python mcp_call.py "任意の指示"` で応答が返る

---

以上でセットアップは完了です。  
詰まったら、**エラーメッセージ（特に stderr）** と、
- `PLAYWRIGHT_MCP_URL` の実際の値（ドメイン部分でOK）
- ngrok の `Forwarding` 行
- `index.mjs` の該当箇所

を添えて報告してください。こちらで最短で原因を切り分けます。
