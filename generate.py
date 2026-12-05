import os
import json
import datetime
import requests
from google import genai

# 1. Gemini APIの初期化
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

os.makedirs("docs/articles", exist_ok=True)
DB_FILE = "articles_db.json"

# 既存記事データベースの読み込み
if os.path.exists(DB_FILE):
    with open(DB_FILE, "r", encoding="utf-8") as f:
        articles_db = json.load(f)
else:
    articles_db = []

existing_urls = {item["repo_url"] for item in articles_db}

# 2. 海外GitHubから最新のAIエージェント・自動化ワークフローを取得（認証トークン付き）
def fetch_new_repos():
    url = "https://github.com"
    params = {
        "q": "n8n OR dify OR mcp-server OR ai-agent workflow stars:>15",
        "sort": "updated",
        "order": "desc",
        "per_page": 10
    }
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "AI-Agent-Lab-JP"
    }
    gh_token = os.environ.get("GITHUB_TOKEN")
    if gh_token:
        headers["Authorization"] = f"token {gh_token}"

    res = requests.get(url, params=params, headers=headers)
    if res.status_code != 200:
        print(f"GitHub API エラー: {res.status_code} - {res.text}")
        return []

    items = res.json().get("items", [])
    
    new_repos = []
    for item in items:
        if item["html_url"] not in existing_urls:
            new_repos.append({
                "name": item["full_name"],
                "description": item["description"] or "AI自動化ワークフロー・エージェントツール",
                "url": item["html_url"],
                "stars": item["stargazers_count"],
                "topics": ", ".join(item.get("topics", []))
            })
        if len(new_repos) >= 2:  # 1回の実行で2記事ずつ確実に生成
            break
    return new_repos

# 3. Geminiで日本語記事（HTMLボディ）を生成
def create_article_content(repo):
    prompt = f"""
あなたはAIエージェントと業務自動化の専門メディアの編集長です。
以下の海外GitHubリポジトリをもとに、日本のエンジニアや業務効率化を目指すユーザー向けの「実践解説記事」を作成してください。

【一次情報】
- リポジトリ名: {repo['name']}
- 概要: {repo['description']}
- URL: {repo['url']}
- スター数: {repo['stars']}
- トピック: {repo['topics']}

【出力ルール】
1. 1行目に「検索に強い魅力的な日本語タイトル」だけを出力してください（記号や#は不要）。
2. 2行目以降に、記事本文を純粋なHTMLタグ（<h2>, <h3>, <p>, <ul>, <li>, <pre><code>）のみを使って出力してください（<html>や<body>、Markdownの```は不要）。
3. 構成は「①この自動化レシピで解決できること」「②仕組みと連携ツールの解説」「③導入ステップと活用アイデア」「④まとめ」にしてください。
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    lines = response.text.strip().split("\n", 1)
    title = lines[0].replace("#", "").strip()
    body_html = lines[1].strip() if len(lines) > 1 else ""
    body_html = body_html.replace("```html", "").replace("```", "")
    return title, body_html

# 4. 収益枠（アフィリエイト・広告プレースホルダー）
AD_BLOCK = """
<div class="ad-box">
    <p class="ad-label">RECOMMENDED TOOL / SPONSOR</p>
    <h4>🚀 AIエージェント・n8nを24時間自動で動かすなら</h4>
    <p>海外の最新自動化ワークフローを自分のサーバーで常時稼働させるには、低コストで高速なVPS（仮想専用サーバー）が最適です。</p>
    <a href="#YOUR_AFFILIATE_LINK" class="ad-btn" target="_blank" rel="nofollow">おすすめのAI対応クラウドサーバーを見る →</a>
</div>
"""

# 5. HTMLページ生成処理
new_repos = fetch_new_repos()
today_str = datetime.datetime.now().strftime("%Y-%m-%d")

for idx, repo in enumerate(new_repos):
    try:
        title, body_html = create_article_content(repo)
        slug = f"{today_str}-{len(articles_db) + 1}"
        filename = f"articles/{slug}.html"
        
        full_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | AI Agent Lab JP</title>
    <link rel="stylesheet" href="../style.css">
</head>
<body>
    <header><div class="container"><a href="../index.html" class="logo">⚡ AI Agent Lab JP</a></div></header>
    <main class="container article-content">
        <div class="meta">公開日: {today_str} | ⭐ GitHub Stars: {repo['stars']}</div>
        <h1>{title}</h1>
        <div class="source-box">一次情報ソース: <a href="{repo['url']}" target="_blank">{repo['name']}</a></div>
        {body_html}
        {AD_BLOCK}
        <div class="back-link"><a href="../index.html">← 最新のAI自動化レシピ一覧へ戻る</a></div>
    </main>
    <footer><div class="container">© 2026 AI Agent Lab JP - Automated AI Workflow Database</div></footer>
</body>
</html>"""
        
        with open(f"docs/{filename}", "w", encoding="utf-8") as f:
            f.write(full_html)
            
        articles_db.insert(0, {
            "title": title,
            "date": today_str,
            "stars": repo["stars"],
            "repo_name": repo["name"],
            "repo_url": repo["url"],
            "path": filename
        })
        print(f"生成完了: {title}")
    except Exception as e:
        print(f"エラー発生 ({repo['name']}): {e}")

# データベース保存
with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(articles_db, f, ensure_ascii=False, indent=2)

# 6. トップページ（index.html）の自動再構築
cards_html = ""
for art in articles_db:
    cards_html += f"""
    <article class="card">
        <div class="meta">{art['date']} | ⭐ {art['stars']} | {art['repo_name']}</div>
        <h2><a href="{art['path']}">{art['title']}</a></h2>
    </article>
    """

index_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Agent Lab JP | 海外最新AIエージェント・自動化レシピデータベース</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <header>
        <div class="container">
            <a href="index.html" class="logo">⚡ AI Agent Lab JP</a>
            <p class="subtitle">海外の最新AIエージェント・n8n・MCP自動化ワークフローを毎日自動解析＆日本語化</p>
        </div>
    </header>
    <main class="container">
        <div class="article-list">{cards_html}</div>
    </main>
    <footer><div class="container">© 2026 AI Agent Lab JP</div></footer>
</body>
</html>"""

with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(index_html)
