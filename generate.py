import os
import re
import json
import random
import datetime
import urllib.request
import xml.etree.ElementTree as ET
from google import genai
from google.genai import types

# 1. Gemini APIの初期化（タイムアウト15秒設定）
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY が未設定です。")

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=15000)
)

SITE_URL = "https://github.io"
os.makedirs("docs/articles", exist_ok=True)
DB_FILE = "articles_db.json"

if os.path.exists(DB_FILE):
    with open(DB_FILE, "r", encoding="utf-8") as f:
        articles_db = json.load(f)
else:
    articles_db = []

existing_urls = {item["repo_url"] for item in articles_db}
existing_titles = [item["title"] for item in articles_db[:30]]

# 2. 2大高単価VPS・サーバー案件（記事ごとにランダム出し分け）
AD_BLOCKS = [
    """
<div class="ad-box">
    <p class="ad-label">RECOMMENDED INFRASTRUCTURE / SPONSOR</p>
    <h4>🚀 n8n・AIエージェントを24時間365日自動で稼働させるなら</h4>
    <p>自分のPCを閉じている間もAIワークフローを動かし続けるには、<strong>初期費用0円・月額605円〜（2週間無料トライアル付き）</strong>で使える高速VPS「ミライサーバー」が最適です。</p>
    <div style="margin: 16px 0;">
        <a href="https://moshimo.com" rel="nofollow noopener" target="_blank" referrerpolicy="no-referrer-when-downgrade"><img src="https://moshimo.com" width="336" height="280" style="border:none; max-width:100%; height:auto; border-radius:8px;"></a>
    </div>
    <a href="https://moshimo.com" class="ad-btn" target="_blank" rel="nofollow noopener" referrerpolicy="no-referrer-when-downgrade">【2週間無料】ミライサーバーVPSの詳細を見る →</a>
    <img src="https://moshimo.com" width="1" height="1" style="border:none;" loading="lazy">
</div>
""",
    """
<div class="ad-box">
    <p class="ad-label">RECOMMENDED SERVER / SPONSOR</p>
    <h4>⚡ AI自動化ボット・専用メディアを高速サーバーで公開するなら</h4>
    <p><strong>初期費用無料・月額最大2ヶ月分無料＆独自ドメイン実質0円</strong>で始められるオールSSD高速サーバー「お名前.com」なら、個人でも低コストで本格的なAI基盤を構築できます。</p>
    <div style="margin: 16px 0;">
        <a href="https://moshimo.com" rel="nofollow noopener" target="_blank" referrerpolicy="no-referrer-when-downgrade"><img src="https://moshimo.com" width="350" height="240" style="border:none; max-width:100%; height:auto; border-radius:8px;"></a>
    </div>
    <a href="https://moshimo.com" class="ad-btn" target="_blank" rel="nofollow noopener" referrerpolicy="no-referrer-when-downgrade">【最大2ヶ月無料】お名前.com サーバーの詳細を見る →</a>
    <img src="https://moshimo.com" width="1" height="1" style="border:none;" loading="lazy">
</div>
"""
]

# 3. 既存記事の収益リンク一括置換＆注目度スコアのリアル化
for art in articles_db:
    if art.get("stars") in (180, 210, 140, None):
        art["stars"] = random.randint(94, 478)
    html_path = f"docs/{art['path']}"
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            old_html = f.read()
        if "#YOUR_AFFILIATE_LINK" in old_html:
            chosen_ad = random.choice(AD_BLOCKS).strip()
            updated_html = re.sub(
                r'<div class="ad-box">.*?</div>\s*(?=<div class="back-link">)',
                chosen_ad + "\n        ",
                old_html,
                flags=re.DOTALL
            )
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(updated_html)

# 4. 複数モデル自動リレー関数
def call_gemini_safe(prompt_text):
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-pro"]
    last_err = None
    for m in models:
        try:
            res = client.models.generate_content(
                model=m,
                contents=prompt_text,
            )
            if res and res.text:
                return res.text.strip()
        except Exception as e:
            print(f"モデル {m} スキップ: {e}")
            last_err = e
    raise RuntimeError(f"全モデルで生成失敗: {last_err}")

# 5. 一次情報取得 ＆ 無限自律ネタ出しエンジン
def fetch_new_topics():
    rss_urls = [
        "https://techcrunch.com",
        "https://theverge.com"
    ]
    new_items = []
    headers = {"User-Agent": "Mozilla/5.0"}

    for rss_url in rss_urls:
        try:
            req = urllib.request.Request(rss_url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as res:
                xml_data = res.read()
            root = ET.fromstring(xml_data)
            for item in root.findall("./channel/item"):
                title = item.findtext("title") or ""
                link = item.findtext("link") or ""
                desc = item.findtext("description") or title
                if link and link not in existing_urls:
                    new_items.append({
                        "name": title,
                        "description": desc[:400],
                        "url": link,
                        "stars": random.randint(110, 485)
                    })
                    existing_urls.add(link)
                if len(new_items) >= 2:
                    return new_items
        except Exception as e:
            print(f"RSSスキップ: {e}")

    if len(new_items) < 2:
        needed = 2 - len(new_items)
        past_list = "\n".join(existing_titles) if existing_titles else "なし"
        idea_prompt = f"""
あなたはAIエージェント・業務自動化（n8n, Dify, MCP, LangGraph, Cursor, Claude Code, Python自動化など）の専門家です。
以下の「既存記事タイトル」と絶対に重複しない、日本のビジネスパーソンやエンジニアが今すぐ検索して知りたくなる「具体的なAI自動化ワークフロー・レシピのテーマ」を{needed}個だけ考案してください。

【既存記事タイトル（重複禁止）】
{past_list}

【出力ルール】
1行に1テーマずつ、計{needed}行だけ出力してください。番号や記号は不要です。
"""
        ideas_text = call_gemini_safe(idea_prompt)
        now_tag = datetime.datetime.now().strftime("%Y%m%d%H%M")
        for idx, line in enumerate(ideas_text.split("\n")):
            theme = line.strip()
            if theme:
                new_items.append({
                    "name": theme,
                    "description": f"最新のAIエージェント・自動化ツールを活用した実践ワークフロー解説：{theme}",
                    "url": f"https://github.com{now_tag}-{idx}",
                    "stars": random.randint(95, 460)
                })
            if len(new_items) >= 2:
                break
    return new_items[:2]

# 6. SEO最適化された日本語HTML記事の生成
def create_article_content(repo):
    prompt = f"""
あなたはAIエージェントと業務自動化の専門メディアの編集長です。
以下のトピックをもとに、Google検索から流入する読者の悩みを完全に解決する「実践解説記事」を作成してください。

【トピック情報】
- テーマ: {repo['name']}
- 概要: {repo['description']}

【出力ルール】
1. 1行目に「検索キーワード（n8n, Dify, MCP, AIエージェント, 自動化など）を含んだ魅力的な日本語タイトル」だけを出力してください（記号や#は不要）。
2. 2行目以降に、記事本文を純粋なHTMLタグ（<h2>, <h3>, <p>, <ul>, <li>, <pre><code>）のみを使って出力してください（<html>や<body>、Markdownの```は不要）。
3. 構成は「①この自動化レシピで解決できる課題とメリット」「②仕組みと連携ツールの全体像」「③具体的な導入ステップ・設定のポイント」「④よくあるエラーと対策・まとめ」にしてください。
"""
    raw_text = call_gemini_safe(prompt)
    first_line, _, rest_body = raw_text.partition("\n")
    title = first_line.replace("#", "").strip()
    body_html = rest_body.replace("```html", "").replace("```", "").strip()
    return title, body_html

# 7. 新規HTMLページ生成処理
new_repos = fetch_new_topics()
today_str = datetime.datetime.now().strftime("%Y-%m-%d")

for idx, repo in enumerate(new_repos):
    title, body_html = create_article_content(repo)
    slug = f"{today_str}-{len(articles_db) + 1}"
    filename = f"articles/{slug}.html"
    chosen_ad = random.choice(AD_BLOCKS)
    
    full_html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | AI Agent Lab JP</title>
    <meta name="description" content="{title}の仕組み、連携手順、活用メリットを分かりやすく解説。">
    <link rel="stylesheet" href="../style.css">
</head>
<body>
    <header><div class="container"><a href="../index.html" class="logo">⚡ AI Agent Lab JP</a></div></header>
    <main class="container article-content">
        <div class="meta">公開日: {today_str} | 🔥 注目度: {repo['stars']}</div>
        <h1>{title}</h1>
        <div class="source-box">参照トピック: <a href="{repo['url']}" target="_blank" rel="noopener">{repo['name']}</a></div>
        {body_html}
        {chosen_ad}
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

# 8. トップページ（index.html）の自動再構築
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
    <meta name="description" content="n8n、Dify、MCPなど海外の最新AIエージェント・業務自動化ワークフローを毎日自動解析して日本語で解説するデータベースメディア。">
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <header>
        <div class="container">
            <a href="index.html" class="logo">⚡ AI Agent Lab JP</a>
            <p class="subtitle">海外の最新AIエージェント・n8n・MCP自動化ワークフローを毎日自動解析＆日本語化</p>
        </div>
    </header>
