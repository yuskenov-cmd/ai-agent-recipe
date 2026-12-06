import os, json, random, datetime, urllib.request, xml.etree.ElementTree as ET
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=15000))
SITE_URL = "https://yuskenov-cmd.github.io/ai-agent-recipe"
os.makedirs("docs/articles", exist_ok=True)
DB_FILE = "articles_db.json"

articles_db = json.load(open(DB_FILE, encoding="utf-8")) if os.path.exists(DB_FILE) else []
existing_urls = {x["repo_url"] for x in articles_db}
existing_titles = [x["title"] for x in articles_db[:30]]

def get_ad_html(choice, topic=""):
    t = topic.lower()
    if "n8n" in t or "webhook" in t:
        hook = "このn8nワークフローやWebhook連携をPCを閉じたまま24時間自動稼働させるには、常時起動の専用サーバーが必須です。"
    elif "mcp" in t or "claude" in t:
        hook = "MCPサーバーや自律型AIエージェントをローカルPCの負荷なく安定稼働させるなら、高速VPS環境の導入が最適です。"
    elif "dify" in t:
        hook = "Difyの社内ナレッジボットやAIアプリを安全にチーム・外部へ公開するなら、独自ドメイン対応の高速サーバーが不可欠です。"
    else:
        hook = "この記事で解説したAIエージェント・自動化レシピを24時間365日自動で動かし続けるための推奨インフラ環境です。"
    if choice == 1:
        url = "https://af.moshimo.com/af/c/click?a_id=5962681&p_id=4499&pc_id=11726&pl_id=60627"
        img = "https://image.moshimo.com/af-img/0437/000000060627.png"
        imp = "https://i.moshimo.com/af/i/impression?a_id=5962681&p_id=4499&pc_id=11726&pl_id=60627"
        title = "🚀 24時間稼働のAIエージェント基盤なら「ミライサーバー VPS」"
        desc = f"{hook} 初期費用0円・月額605円〜、2週間の無料トライアルですぐに検証できます。"
        btn = "【2週間無料】ミライサーバーVPSで環境を作る →"
    else:
        url = "https://af.moshimo.com/af/c/click?a_id=5962686&p_id=110&pc_id=110&pl_id=2528"
        img = "https://image.moshimo.com/af-img/0045/000000002528.gif"
        imp = "https://i.moshimo.com/af/i/impression?a_id=5962686&p_id=110&pc_id=110&pl_id=2528"
        title = "⚡ AIボット・自動化メディアの高速公開なら「お名前.com サーバー」"
        desc = f"{hook} 初期費用無料・月額最大2ヶ月無料＆独自ドメイン実質0円で低コスト構築が可能です。"
        btn = "【最大2ヶ月無料】お名前.com サーバーの詳細を見る →"
    return f'<div class="ad-box"><p class="ad-label">RECOMMENDED INFRASTRUCTURE / PR</p><h4>{title}</h4><p>{desc}</p><div style="margin:14px 0;"><a href="{url}" target="_blank" rel="nofollow noopener"><img src="{img}" style="max-width:100%;height:auto;border-radius:8px;"></a></div><a href="{url}" class="ad-btn" target="_blank" rel="nofollow noopener">{btn}</a><img src="{imp}" width="1" height="1" style="border:none;"></div>'


# 既存全記事に広告枠を強制挿入（すでにある場合は最新へ置換）
for art in articles_db:
    if art.get("stars") in (180, 210, 140, None):
        art["stars"] = random.randint(94, 478)
    p = f"docs/{art['path']}"
    if os.path.exists(p):
        txt = open(p, encoding="utf-8").read()
        ad_html = get_ad_html(random.randint(1, 2), art["title"])
        s = txt.find('<div class="ad-box">')
        e = txt.find('<div class="back-link">')
        if s != -1 and e != -1:
            txt = txt[:s] + ad_html + "\n" + txt[e:]
            open(p, "w", encoding="utf-8").write(txt)
        elif e != -1:
            txt = txt[:e] + ad_html + "\n" + txt[e:]
            open(p, "w", encoding="utf-8").write(txt)

def ask_gemini(prompt):
    for m in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-pro"]:
        try:
            r = client.models.generate_content(model=m, contents=prompt)
            if r and r.text:
                return r.text.strip()
        except Exception:
            pass
    raise RuntimeError("AI生成エラー")

def get_topics():
    items = []
    for u in ["https://techcrunch.com", "https://theverge.com"]:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=8).read())
            for it in root.findall("./channel/item"):
                t, l, d = it.findtext("title") or "", it.findtext("link") or "", it.findtext("description") or ""
                if l and l not in existing_urls:
                    items.append({"name": t, "desc": d[:400] or t, "url": l, "stars": random.randint(110, 485)})
                    existing_urls.add(l)
                if len(items) >= 2:
                    return items
        except Exception:
            pass
    need = 2 - len(items)
    if need > 0:
        past = "\n".join(existing_titles) if existing_titles else "なし"
        ideas = ask_gemini(f"n8n, Dify, MCP, AIエージェント自動化の専門家として、既存タイトルと重複しない最新レシピのテーマを{need}個考案してください。1行1テーマで{need}行のみ出力（記号・番号不要）。\n既存:\n{past}")
        tag = datetime.datetime.now().strftime("%Y%m%d%H%M")
        for i, line in enumerate(ideas.split("\n")):
            if line.strip():
                items.append({"name": line.strip(), "desc": line.strip(), "url": f"https://github.com{tag}-{i}", "stars": random.randint(95, 460)})
            if len(items) >= 2:
                break
    return items[:2]

today = datetime.datetime.now().strftime("%Y-%m-%d")
for repo in get_topics():
    raw = ask_gemini(f"AI自動化メディア編集長として解説記事を作成。テーマ:{repo['name']}\n概要:{repo['desc']}\n1行目に検索キーワード入り日本語タイトルのみ(#不要)。2行目以降にHTMLタグ(<h2><h3><p><ul><li><pre><code>)のみで本文出力(<html><body>```不要)。構成:①解決できる課題②仕組み③導入手順④まとめ")
    t_line, _, body = raw.partition("\n")
    title = t_line.replace("#", "").strip()
    body = body.replace("```html", "").replace("```", "").strip()
    fname = f"articles/{today}-{len(articles_db)+1}.html"
    ad_block = get_ad_html(random.randint(1, 2), title)
    html = f'<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{title} | AI Agent Lab JP</title><link rel="stylesheet" href="../style.css"></head><body><header><div class="container"><a href="../index.html" class="logo">⚡ AI Agent Lab JP</a></div></header><main class="container article-content"><div class="meta">公開日: {today} | 🔥 注目度: {repo["stars"]}</div><h1>{title}</h1><div class="source-box">参照: <a href="{repo["url"]}" target="_blank" rel="noopener">{repo["name"]}</a></div>{body}{ad_block}<div class="back-link"><a href="../index.html">← 最新のAI自動化レシピ一覧へ戻る</a></div></main><footer><div class="container">© 2026 AI Agent Lab JP</div></footer></body></html>'
    open(f"docs/{fname}", "w", encoding="utf-8").write(html)
    articles_db.insert(0, {"title": title, "date": today, "stars": repo["stars"], "repo_name": repo["name"], "repo_url": repo["url"], "path": fname})

json.dump(articles_db, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# --- 右サイドバー（プロフィール・TOP5・用語集リンク） ---
top5 = sorted(articles_db, key=lambda x: x["stars"], reverse=True)[:5]
rank_html = "".join([
    f'<li style="margin-bottom:12px;padding-bottom:10px;border-bottom:1px solid #30363d;">'
    f'<span style="background:#238636;color:#fff;font-size:0.75rem;font-weight:bold;padding:2px 6px;border-radius:4px;margin-right:6px;">{idx}位</span>'
    f'<span style="font-size:0.8rem;color:#ff7b72;">🔥 {a["stars"]}</span><br>'
    f'<a href="{a["path"]}" style="color:#c9d1d9;text-decoration:none;font-size:0.88rem;font-weight:bold;display:inline-block;margin-top:4px;line-height:1.4;">{a["title"]}</a></li>'
    for idx, a in enumerate(top5, 1)
])

sidebar_html = f'''<aside class="sidebar" style="width:310px;flex-shrink:0;">
  <div class="widget" style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:20px;margin-bottom:20px;text-align:center;">
    <img src="avatar.png" alt="運営者アイコン" style="width:84px;height:84px;border-radius:50%;border:2px solid #58a6ff;object-fit:cover;margin-bottom:10px;">
    <h3 style="margin:0 0 8px;font-size:1.1rem;color:#f0f6fc;">AI Agent Lab JP</h3>
    <p style="font-size:0.85rem;color:#8b949e;line-height:1.6;margin:0 0 14px;text-align:left;">海外の最新AIエージェント・n8n・MCP自動化ワークフローを毎日自動解析＆日本語化する技術メディア。</p>
    <a href="glossary.html" style="display:block;background:#1f6feb;color:#fff;text-decoration:none;padding:10px;border-radius:6px;font-weight:bold;font-size:0.9rem;">📖 AI自動化用語集＆検索</a>
  </div>
  <div class="widget" style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:20px;">
    <h3 style="margin:0 0 14px;font-size:1.05rem;color:#f0f6fc;border-bottom:1px solid #30363d;padding-bottom:8px;">🔥 注目度ランキング TOP5</h3>
    <ul style="list-style:none;padding:0;margin:0;">{rank_html}</ul>
  </div>
</aside>'''

# --- 用語集＆リアルタイム検索ページ（docs/glossary.html）生成 ---
terms = [
    ("MCP (Model Context Protocol)", "プロトコル", "AIモデルと外部データ（ローカルファイル、DB、Slack、GitHub等）を標準化された方法で安全に接続するオープンプロトコル。"),
    ("n8n", "自動化ツール", "ノードベースでワークフローを構築できるオープンソース自動化基盤。セルフホスト可能でAIエージェント連携に最適。"),
    ("Dify", "AI開発基盤", "LLMアプリやAIエージェント、RAGをノーコード・ローコードで視覚的に構築・運用できるオープンソースプラットフォーム。"),
    ("AIエージェント", "概念", "自律的にタスクを計画し、外部ツール（APIやブラウザ、DB）を操作してゴールを達成するAIシステム。"),
    ("RAG (検索拡張生成)", "技術", "社内文書やDBから関連情報を検索して回答を生成し、AIのハルシネーション（誤情報）を防ぐ技術。"),
    ("Webhook", "連携", "特定イベント発生時に別システムへリアルタイム通知を送る仕組み。n8nやDifyの自動起動トリガーとして必須。"),
    ("VPS (仮想専用サーバー)", "インフラ", "n8nやDify、MCPサーバーを24時間365日クラウド上で安価にセルフホストするための専用サーバー環境。"),
    ("マルチエージェント", "設計", "調査役・執筆役・検証役など異なる役割の複数AIが協調して複雑な業務を自動完結させるアーキテクチャ。")
]
g_cards = "".join([
    f'<div class="g-card" style="background:#161b22;border:1px solid #30363d;border-radius:8px;padding:16px;margin-bottom:14px;">'
    f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;"><strong style="color:#58a6ff;font-size:1.08rem;">{t}</strong>'
    f'<span style="background:#21262d;color:#8b949e;font-size:0.75rem;padding:2px 8px;border-radius:10px;">{c}</span></div>'
    f'<p style="margin:0;color:#c9d1d9;font-size:0.9rem;line-height:1.6;">{d}</p></div>'
    for t, c, d in terms
])
g_html = f'''<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>AI自動化用語集＆検索 | AI Agent Lab JP</title><link rel="stylesheet" href="style.css"></head><body>
<header><div class="container" style="display:flex;justify-content:space-between;align-items:center;"><a href="index.html" class="logo">⚡ AI Agent Lab JP</a><a href="index.html" style="color:#58a6ff;text-decoration:none;font-size:0.9rem;">← 記事一覧へ</a></div></header>
<div class="container" style="display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap;margin-top:24px;">
  <main style="flex:1;min-width:300px;">
    <h1 style="margin-top:0;font-size:1.5rem;">📖 AI自動化用語集＆リアルタイム検索</h1>
    <input id="gq" placeholder="🔍 用語をリアルタイム検索 (MCP, n8n, Dify, VPS...)" style="width:100%;box-sizing:border-box;padding:12px;background:#0d1117;color:#f0f6fc;border:1px solid #58a6ff;border-radius:8px;margin-bottom:20px;">
    <div id="glist">{g_cards}</div>
  </main>{sidebar_html}
</div>
<footer><div class="container">© 2026 AI Agent Lab JP</div></footer>
<script>document.getElementById("gq").oninput=e=>{{const v=e.target.value.toLowerCase();document.querySelectorAll(".g-card").forEach(c=>c.style.display=c.innerText.toLowerCase().includes(v)?"":"none")}};</script>
</body></html>'''
open("docs/glossary.html", "w", encoding="utf-8").write(g_html)

# --- トップページ（2カラム対応 docs/index.html）生成 ---
cards = "\n".join([f'<article class="card" data-s="{a["stars"]}" data-i="{i}"><div class="meta">{a["date"]} | 🔥 {a["stars"]} | {a["repo_name"]}</div><h2><a href="{a["path"]}">{a["title"]}</a></h2></article>' for i, a in enumerate(articles_db)])
ui = '<div style="background:#161b22;padding:16px;border-radius:10px;border:1px solid #30363d;margin-bottom:20px;"><input id="q" placeholder="🔍 キーワード検索 (n8n, MCP, Dify, GitHub...)" style="width:100%;box-sizing:border-box;padding:10px;background:#0d1117;color:#f0f6fc;border:1px solid #30363d;border-radius:6px;margin-bottom:10px;"><div style="display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;"><div><button class="tb" data-t="">すべて</button> <button class="tb" data-t="n8n">n8n</button> <button class="tb" data-t="MCP">MCP</button> <button class="tb" data-t="Dify">Dify</button> <button class="tb" data-t="Gemini">Gemini</button></div><div><span id="cnt" style="font-size:0.85rem;color:#8b949e;margin-right:6px;"></span><button id="sN">新着順</button> <button id="sH">🔥人気順</button></div></div></div>'
js = '<script>const q=document.getElementById("q"),l=document.getElementById("list"),cs=[...l.querySelectorAll(".card")],cnt=document.getElementById("cnt");function f(){const v=q.value.toLowerCase();let n=0;cs.forEach(c=>{const m=c.innerText.toLowerCase().includes(v);c.style.display=m?"":"none";if(m)n++});cnt.textContent=n+"件"}q.oninput=f;document.querySelectorAll(".tb").forEach(b=>b.onclick=()=>{q.value=b.dataset.t;f()});document.getElementById("sN").onclick=()=>{cs.sort((a,b)=>a.dataset.i-b.dataset.i).forEach(c=>l.appendChild(c))};document.getElementById("sH").onclick=()=>{cs.sort((a,b)=>b.dataset.s-a.dataset.s).forEach(c=>l.appendChild(c))};f();</script>'

index_html = f'''<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>AI Agent Lab JP | 最新AIエージェント・自動化レシピ</title><link rel="stylesheet" href="style.css"></head><body>
<header><div class="container"><a href="index.html" class="logo">⚡ AI Agent Lab JP</a><p style="margin:6px 0 0;font-size:0.9rem;color:#8b949e;">海外の最新AIエージェント・n8n・MCP自動化ワークフローを毎日自動解析＆日本語化</p></div></header>
<div class="container" style="display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap;margin-top:24px;">
  <main style="flex:1;min-width:300px;">{ui}<div id="list">{cards}</div></main>
  {sidebar_html}
</div>
<footer><div class="container">© 2026 AI Agent Lab JP</div></footer>{js}</body></html>'''
open("docs/index.html", "w", encoding="utf-8").write(index_html)

# --- サイトマップ（docs/sitemap.xml）生成 ---
urls = [f"<url><loc>{SITE_URL}/</loc></url>", f"<url><loc>{SITE_URL}/glossary.html</loc></url>"] + [f"<url><loc>{SITE_URL}/{a['path']}</loc></url>" for a in articles_db]
open("docs/sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://sitemaps.org">' + "".join(urls) + "</urlset>")
