import os
import json
import datetime
import urllib.request
import xml.etree.ElementTree as ET
from google import genai

# 1. Gemini APIの初期化
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("エラー: GEMINI_API_KEY が設定されていません。")

client = genai.Client(api_key=api_key)

os.makedirs("docs/articles", exist_ok=True)
DB_FILE = "articles_db.json"

if os.path.exists(DB_FILE):
    with open(DB_FILE, "r", encoding="utf-8") as f:
        articles_db = json.load(f)
else:
    articles_db = []

existing_urls = {item["repo_url"] for item in articles_db}

# 2. 海外テックメディアの公開RSS（確実に通る一次情報源）から最新AIニュースを取得
def fetch_new_topics():
    rss_urls = [
        "https://techcrunch.com",
        "https://theverge.com"
    ]
    new_items = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    for rss_url in rss_urls:
        try:
            req = urllib.request.Request(rss_url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                xml_data = res.read()
            root = ET.fromstring(xml_data)
            for item in root.findall("./channel/item"):
                title = item.findtext("title") or ""
                link = item.findtext("link") or ""
                desc = item.findtext("description") or title
                if link and link not in existing_urls:
                    new_items.append({
                        "name": title,
                        "description": desc[:600],
                        "url": link,
                        "stars": 120
                    })
                    existing_urls.add(link)
                if len(new_items) >= 3:
                    return new_items
        except Exception as e:
            print(f"RSSスキップ ({rss_url}): {e}")

    if not new_items:
        now_tag = datetime.datetime.now().strftime("%Y%m%d%H%M")
        fallback_themes = [
            "n8n × Gemini APIで作る完全自動ニュース収集＆要約エージェント構築レシピ",
            "MCP (Model Context Protocol) を使ってローカルファイルとAIを安全に連携する実践ガイド",
            "DifyとPythonで構築する社内ドキュメント自動応答＆業務自動化ワークフロー"
        ]
        for idx, theme in enumerate(fallback_themes):
            new_items.append({
                "name": theme,
                "description": f"最新のAIエージェント技術を活用した実践自動化レシピ：{theme}",
                "url": f"https://github.com{now_tag}-{idx}",
                "stars": 150
            })
    return new_items[:3]

# 3. 利用可能な最新Geminiモデルを自動判定して記事生成
def get_working_model():
    candidates = ["gemini-2.5-flash-lite", "gemini-3-flash-preview", "gemini-2.5-pro"]
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "flash" in name and "image" not in name and "audio" not in name:
                if name not in candidates:
                    candidates.insert(0, name)
    except Exception:
        pass
    return candidates

def create_article_content(repo):
    prompt = f"""
あなたはAIエージェントと業務自動化の専門メディアの編集長です。
以下の海外最新AIニュース・トピック（一次情報）をもとに、日本のエンジニアや業務効率化を目指すユーザー向けの「実践解説記事」を作成してください。

【トピック情報】
- タイトル・テーマ: {repo['name']}
- 概要: {repo['description']}

【出力ルール】
1. 1行目に「検索に強い魅力的な日本語タイトル」だけを出力してください（記号や#は不要）。
2. 2行目以降に、記事本文を純粋なHTMLタグ（<h2>, <h3>, <p>, <ul>, <li>, <pre><code>）のみを使って出力してください（<html>や<body>、Markdownの```は不要）。
3. 構成は「①このAI自動化・エージェント技術で解決できること」「②仕組みと活用のポイント」「③導入のステップ・実践アイデア」「④まとめ」にしてください。
"""
    last_error = None
    for model_name in get_working_model():
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            raw_text = response.text.strip()
            first_line, _, rest_body = raw_text.partition("\n")
            title = first_line.replace("#", "").strip()
            body_html = rest_body.replace("```html", "").replace("```", "").strip()
            if title and body_html:
                print(f"使用モデル: {model_name}")
                return title, body_html
        except Exception as e:
            print(f"モデル {model_name} スキップ: {e}")
            last_error = e
    raise RuntimeError(f"記事生成エラー: {last_error}")

# 4. 収益枠
AD_BLOCK = """
<div class="ad-box">
    <p class="ad-label">RECOMMENDED TOOL / SPONSOR</p>
    <h4>🚀 AIエージェント・n8nを24時間自動で動かすなら</h4>
    <p>海外の最新自動化ワークフローを自分のサーバーで常時稼働させるには、低コストで高速なVPS（仮想専用サーバー）が最適です。</p>
    <a href="#YOUR_AFFILIATE_LINK" class="ad-btn" target="_blank" rel="nofollow">おすすめのAI対応クラウドサーバーを見る →</a>
</div>
"""

# 5. HTMLページ生成処理
new_repos = fetch_new_topics()
today_str = datetime.datetime.now().strftime("%Y-%m-%d")

for idx, repo in enumerate(new_repos):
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
        <div class="meta">公開日: {today_str} | 🔥 注目度: {repo['stars']}</div>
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

with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(articles_db, f, ensure_ascii=False, indent=2)

# 6. トップページ（index.html）の自動再構築
cards_html = ""
for art in articles_db:
    cards_html += f"""
    <article class="card">
        <div class="meta">{art['date']} | 🔥 {art['stars']} | {art['repo_name']}</div>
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
