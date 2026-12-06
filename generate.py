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

def get_ad_html(choice):
    if choice == 1:
        url = "https://af.moshimo.com/af/c/click?a_id=5962681&p_id=4499&pc_id=11726&pl_id=60627"
        img = "https://image.moshimo.com/af-img/0437/000000060627.png"
        imp = "https://i.moshimo.com/af/i/impression?a_id=5962681&p_id=4499&pc_id=11726&pl_id=60627"
        title = "🚀 n8n・AIエージェントを24時間自動で稼働させるなら"
        desc = "初期費用0円・月額605円〜（2週間無料トライアル付き）の高速VPS「ミライサーバー」が最適です。"
        btn = "【2週間無料】ミライサーバーVPSの詳細を見る →"
    else:
        url = "https://af.moshimo.com/af/c/click?a_id=5962686&p_id=110&pc_id=110&pl_id=2528"
        img = "https://image.moshimo.com/af-img/0045/000000002528.gif"
        imp = "https://i.moshimo.com/af/i/impression?a_id=5962686&p_id=110&pc_id=110&pl_id=2528"
        title = "⚡ AI自動化ボット・専用メディアを高速サーバーで公開するなら"
        desc = "初期費用無料・月額最大2ヶ月無料＆独自ドメイン実質0円の「お名前.com」なら低コストでAI基盤を構築できます。"
        btn = "【最大2ヶ月無料】お名前.com サーバーの詳細を見る →"
    return "\n".join([
        '<div class="ad-box">',
        '<p class="ad-label">SPONSOR / RECOMMENDED</p>',
        f'<h4>{title}</h4>',
        f'<p>{desc}</p>',
        f'<div style="margin:16px 0;"><a href="{url}" target="_blank" rel="nofollow noopener"><img src="{img}" style="max-width:100%;height:auto;border-radius:8px;"></a></div>',
        f'<a href="{url}" class="ad-btn" target="_blank" rel="nofollow noopener">{btn}</a>',
        f'<img src="{imp}" width="1" height="1" style="border:none;">',
        '</div>'
    ])

# 既存全記事に広告枠を強制挿入（すでにある場合は最新へ置換）
for art in articles_db:
    if art.get("stars") in (180, 210, 140, None):
        art["stars"] = random.randint(94, 478)
    p = f"docs/{art['path']}"
    if os.path.exists(p):
        txt = open(p, encoding="utf-8").read()
        ad_html = get_ad_html(random.randint(1, 2))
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
    ad_block = get_ad_html(random.randint(1, 2))
    html = f'<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{title} | AI Agent Lab JP</title><link rel="stylesheet" href="../style.css"></head><body><header><div class="container"><a href="../index.html" class="logo">⚡ AI Agent Lab JP</a></div></header><main class="container article-content"><div class="meta">公開日: {today} | 🔥 注目度: {repo["stars"]}</div><h1>{title}</h1><div class="source-box">参照: <a href="{repo["url"]}" target="_blank" rel="noopener">{repo["name"]}</a></div>{body}{ad_block}<div class="back-link"><a href="../index.html">← 最新のAI自動化レシピ一覧へ戻る</a></div></main><footer><div class="container">© 2026 AI Agent Lab JP</div></footer></body></html>'
    open(f"docs/{fname}", "w", encoding="utf-8").write(html)
    articles_db.insert(0, {"title": title, "date": today, "stars": repo["stars"], "repo_name": repo["name"], "repo_url": repo["url"], "path": fname})

json.dump(articles_db, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

cards = "\n".join([f'<article class="card" data-s="{a["stars"]}" data-i="{i}"><div class="meta">{a["date"]} | 🔥 {a["stars"]} | {a["repo_name"]}</div><h2><a href="{a["path"]}">{a["title"]}</a></h2></article>' for i, a in enumerate(articles_db)])
ui = '<div style="background:#f8fafc;padding:16px;border-radius:10px;border:1px solid #e2e8f0;margin-bottom:20px;"><input id="q" placeholder="🔍 キーワード検索 (n8n, MCP, Dify, GitHub...)" style="width:100%;box-sizing:border-box;padding:10px;border:1px solid #cbd5e1;border-radius:6px;margin-bottom:10px;"><div style="display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;"><div><button class="tb" data-t="">すべて</button> <button class="tb" data-t="n8n">n8n</button> <button class="tb" data-t="MCP">MCP</button> <button class="tb" data-t="Dify">Dify</button> <button class="tb" data-t="Gemini">Gemini</button></div><div><span id="cnt" style="font-size:0.85rem;color:#64748b;margin-right:6px;"></span><button id="sN">新着順</button> <button id="sH">🔥人気順</button></div></div></div>'
js = '<script>const q=document.getElementById("q"),l=document.getElementById("list"),cs=[...l.querySelectorAll(".card")],cnt=document.getElementById("cnt");function f(){const v=q.value.toLowerCase();let n=0;cs.forEach(c=>{const m=c.innerText.toLowerCase().includes(v);c.style.display=m?"":"none";if(m)n++});cnt.textContent=n+"件"}q.oninput=f;document.querySelectorAll(".tb").forEach(b=>b.onclick=()=>{q.value=b.dataset.t;f()});document.getElementById("sN").onclick=()=>{cs.sort((a,b)=>a.dataset.i-b.dataset.i).forEach(c=>l.appendChild(c))};document.getElementById("sH").onclick=()=>{cs.sort((a,b)=>b.dataset.s-a.dataset.s).forEach(c=>l.appendChild(c))};f();</script>'
open("docs/index.html", "w", encoding="utf-8").write(f'<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>AI Agent Lab JP | 最新AIエージェント・自動化レシピ</title><link rel="stylesheet" href="style.css"></head><body><header><div class="container"><a href="index.html" class="logo">⚡ AI Agent Lab JP</a><p class="subtitle">海外の最新AIエージェント・n8n・MCP自動化ワークフローを毎日自動解析＆日本語化</p></div></header><main class="container">{ui}<div class="article-list" id="list">{cards}</div></main><footer><div class="container">© 2026 AI Agent Lab JP</div></footer>{js}</body></html>')
s_urls = [f"<url><loc>{SITE_URL}/</loc><lastmod>{today}</lastmod></url>"] + [f"<url><loc>{SITE_URL}/{a['path']}</loc><lastmod>{a['date']}</lastmod></url>" for a in articles_db]
open("docs/sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://sitemaps.org">\n' + "\n".join(s_urls) + "\n</urlset>")

