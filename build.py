"""
静的サイトビルダー: data/programs.json → site/*.html
「子育て世帯がもらえるお金」ガイド(作業名)。モバイルファースト・信頼重視のクリーンなデザイン。
標準ライブラリのみ。python build.py で site/ に出力。
"""
import html
import datetime
import hashlib
import json
import urllib.parse
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "programs.json")
ENRICH = os.path.join(ROOT, "data", "enrich.json")
IRYOHI = os.path.join(ROOT, "data", "iryohi_municipalities.json")
TAIKI = os.path.join(ROOT, "data", "taiki_municipalities.json")
IRYOHI_PREF = os.path.join(ROOT, "data", "iryohi_prefectures.json")
SITE = os.path.join(ROOT, "site")

SITE_NAME = "こそだて給付ナビ"
TAGLINE = "子育て世帯が“もらえるお金”を、ムダなく受け取るための地図"
DOMAIN = "kosodate-kyufu.com"
BASE_URL = f"https://{DOMAIN}"
GA4_ID = "G-ZW9ZH2FCPS"  # GA4測定ID。ここ1箇所で全ページに反映される
GSC_TOKEN = "q0qAeAIxlo6jsG2oXXGQfxLfMg-FL-Gf--5B3YYFuDQ"  # Search Console 所有権確認
VC_LINKSWITCH_PID = "892667160"  # バリューコマース LinkSwitch(通常リンクを自動でアフィリエイト化)
VC_SID = "3776805"
# お問い合わせフォーム(Googleフォーム)。メールアドレスを公開せずに連絡手段を用意するため。
CONTACT_FORM = "https://docs.google.com/forms/d/e/1FAIpQLSdzkTiL7dqWmIKnurJG4bOQoQVJV8vbX6ttMS0GXp1yR0VrAA/viewform"
OPERATOR_NAME = "こそだて給付ナビ 編集部"

# 「家計を軽くする」まとめページに載せる比較ページと、その一言。
# 見出しの「N つの見直し」はこの並びから数える。増やしたときに数字がずれないように。
KAKEI_ORDER = ["hikaku-sim", "hikaku-net", "hikaku-denki", "hikaku-furusato",
               "hikaku-kawanai", "hikaku-kyozai", "hikaku-card"]
KAKEI_WHY = {
    "hikaku-sim": "効果が大きく、一度やれば戻らない。まず手をつけるならここ。",
    "hikaku-net": "引っ越しや育休のタイミングで要る。工事の可否で選択肢が変わる。",
    "hikaku-denki": "生活を変えずに単価だけ下げられる。手続きもオンラインで完結。",
    "hikaku-furusato": "実質2,000円の負担で、おむつや米など必ず使うものが届く。",
    "hikaku-kyozai": "塾より費用を抑えたい家庭の選択肢。合うかどうかは試してから。",
    "hikaku-card": "毎月必ず出ていく支出の支払い方を変えるだけ。",
    "hikaku-kawanai": "短い期間しか使わないものは、買わずに済ませる手もある。",
}
KAKEI_N = len(KAKEI_ORDER)


def related_article_card(prog, articles):
    """制度に1本だけ紐づける解説記事。programs.json に "article" を足すと出る。
    kakei.html への導線(related_card)は広告まとめなので、読み物はこちらに分ける。"""
    aid = prog.get("article")
    if not aid:
        return ""
    a = {x["id"]: x for x in (articles or [])}.get(aid)
    if not a:
        return ""
    return ('<div class="sec-title">この制度を受ける年に、知っておきたいこと</div>'
            f'<a class="card" href="./{a["id"]}.html">'
            f'<div class="t">{a.get("emoji", "")} {html.escape(a["title"])}</div>'
            f'<div class="d">{html.escape(a["desc"][:80])}… →</div></a>')


def related_card(prog_id=None, hikaku_pages=()):
    """制度ページ下部の導線。制度ごとに広告を紐づけると不自然になるため、
    「家計を軽くする」まとめページ1本に集約する。"""
    if not hikaku_pages:
        return ""
    return f"""<div class="sec-title">もらうだけでなく、減らす</div>
<a class="card" href="./kakei.html">
  <div class="t">🏠 家計を軽くする、{KAKEI_N}つの見直し</div>
  <div class="s">固定費は一度下げれば、効果がずっと続きます</div>
  <div class="d">ふるさと納税・通信費・電気ガス・教育費などをまとめました →</div>
</a>"""


GSEARCH = "https://www.google.com/search?q="

NAV = [
    ("./index.html", "ホーム"),
    ("./shindan.html", "もらえる診断"),
    ("./ichiran.html", "金額の早見表"),
    ("./chiiki.html", "地域で調べる"),
    ("./kabe.html", "年収の壁"),
    ("./kakei.html", "家計の見直し"),
]


def site_nav(current=""):
    """全ページ共通のナビ。下までスクロールしないと移動できない状態を解消する。"""
    items = "".join(
        f'<a href="{u}" class="{"on" if u.endswith(current) and current else ""}">{html.escape(t)}</a>'
        for u, t in NAV)
    return f'<nav class="gnav"><div class="wrap">{items}</div></nav>'


# ---- 共通パーツ -------------------------------------------------------------

def crumb_nav(items):
    """画面に出すパンくず。items は (表示名, href or None)。最後は現在地なのでリンクにしない。"""
    out = []
    for i, (name, href) in enumerate(items):
        if i:
            out.append('<span style="color:var(--sub);margin:0 6px">›</span>')
        out.append(f'<a href="{href}">{html.escape(name)}</a>' if href
                   else f'<span style="color:var(--sub)">{html.escape(name)}</span>')
    return ('<nav class="crumbs" style="font-size:.84rem;margin:2px 0 10px">'
            + "".join(out) + "</nav>")


def breadcrumb_ld(crumbs):
    """パンくずの構造化データ。検索結果にサイト内の階層が出る(URLの羅列より読まれる)。
    crumbs は (名前, サイト内パス) の並び。パスは / から始める。"""
    items = [{"@type": "ListItem", "position": i, "name": name,
              "item": BASE_URL + path}
             for i, (name, path) in enumerate(crumbs, 1)]
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org",
                          "@type": "BreadcrumbList", "itemListElement": items},
                         ensure_ascii=False)
            + "</script>")


def head(title, desc, path="/", crumbs=(), robots=""):
    ga = ""
    if GA4_ID:
        ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>'
              f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
              f"gtag('js',new Date());gtag('config','{GA4_ID}');</script>")
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{BASE_URL}{path}">
<meta property="og:site_name" content="{html.escape(SITE_NAME)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{BASE_URL}{path}">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
{f'<meta name="google-site-verification" content="{GSC_TOKEN}">' if GSC_TOKEN else ''}{f'<meta name="robots" content="{robots}">' if robots else ''}
{breadcrumb_ld(crumbs) if crumbs else ''}
{ga}
<style>{CSS}</style>
</head>
<body>
"""

CSS = """
:root{
  --bg:#fffdf9; --card:#ffffff; --ink:#2b2b33; --sub:#6b6b76;
  --brand:#ff8a65; --brand-d:#f4643b; --accent:#4db6ac; --line:#efe7dd;
  --shadow:0 2px 12px rgba(120,90,60,.08); --radius:16px;
}
*{box-sizing:border-box}
body{margin:0;font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",system-ui,sans-serif;
  background:var(--bg);color:var(--ink);line-height:1.7;-webkit-text-size-adjust:100%}
a{color:var(--brand-d);text-decoration:none}
.wrap{max-width:720px;margin:0 auto;padding:0 16px}
header.site{background:linear-gradient(135deg,#ffd9c9,#ffe9dc);padding:22px 0 18px;text-align:center}
header.site .logo{font-size:1.4rem;font-weight:800;color:var(--brand-d);letter-spacing:.02em}
header.site .tag{font-size:.82rem;color:#8a5a44;margin-top:4px}
.hero{padding:26px 0 8px;text-align:center}
.hero h1{font-size:1.5rem;margin:.2em 0;letter-spacing:.01em}
.hero p{color:var(--sub);font-size:.92rem;margin:.4em 0 0}
.cta{display:inline-block;background:var(--brand);color:#fff;font-weight:700;
  padding:14px 26px;border-radius:999px;margin:18px 0 6px;box-shadow:var(--shadow);font-size:1rem}
.cta:active{transform:translateY(1px)}
.sec-title{font-size:1.05rem;font-weight:800;margin:28px 0 12px;padding-left:10px;border-left:5px solid var(--brand)}
.cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.cat{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:14px 12px;text-align:center;box-shadow:var(--shadow)}
.cat .emoji{font-size:1.6rem}.cat .lb{font-weight:700;font-size:.9rem;margin-top:4px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:16px;margin:12px 0;box-shadow:var(--shadow);display:block}
.card .t{font-weight:800;font-size:1.05rem}
.card .s{color:var(--brand-d);font-weight:700;font-size:.86rem;margin:4px 0 6px}
.card .d{color:var(--sub);font-size:.88rem}
.badge{display:inline-block;background:#f6efe6;font-size:.72rem;color:#8a7a68;
  border-radius:999px;padding:2px 10px;margin-right:6px}
.prog dl{margin:0}
.prog dt{font-weight:800;font-size:.82rem;color:var(--accent);margin-top:14px;letter-spacing:.02em}
.prog dd{margin:3px 0 0;font-size:.95rem}
.amount{background:#fff5ef;border:1px dashed var(--brand);border-radius:12px;padding:12px 14px;margin:12px 0;font-weight:700}
.ngrp{font-size:.82rem;font-weight:800;color:var(--sub);margin:14px 0 6px}
.nrow{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;
  padding:10px 12px;margin-bottom:6px;text-decoration:none;color:inherit}
.nname{display:block;font-weight:800;font-size:.94rem}
.nnote{display:block;font-size:.82rem;color:var(--sub);margin-top:2px}
.note{background:#f4faf9;border-left:4px solid var(--accent);padding:10px 12px;border-radius:8px;font-size:.86rem;color:#4a6a66;margin-top:14px}
.offbtn{display:inline-block;margin-top:16px;border:2px solid var(--brand);color:var(--brand-d);
  font-weight:700;padding:10px 18px;border-radius:999px;font-size:.9rem}
.back{display:inline-block;margin:16px 0;color:var(--sub);font-size:.86rem}
.pr{font-size:.72rem;color:#a99;text-align:center;margin:6px 0}
.disc{font-size:.76rem;color:#9a8f83;background:#faf5ee;border-radius:12px;padding:12px 14px;margin:22px 0}
footer{text-align:center;color:var(--sub);font-size:.78rem;padding:26px 0 40px}
footer a{color:var(--sub)}
/* 診断 */
.q{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;margin:10px 0;box-shadow:var(--shadow)}
.q label{display:flex;align-items:center;gap:10px;font-size:.95rem;cursor:pointer}
.q input{width:20px;height:20px;accent-color:var(--brand)}
#result{margin-top:16px}
/* 読み物パート */
.body p{margin:.9em 0}
.why{background:#fff8f4;border-radius:12px;padding:14px 16px;font-size:.92rem;color:#6b5348}
.case{background:#f2faf8;border:1px solid #d6ece7;border-radius:12px;padding:14px 16px;margin:14px 0}
.tbwrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:12px 0}
.tb{border-collapse:collapse;width:100%;min-width:520px;font-size:.86rem}
.tb th,.tb td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
.tb th{background:#fff5ef;font-weight:800;white-space:nowrap}
.tb tbody tr:nth-child(even){background:#fffaf7}
.case .h{font-weight:800;color:#2f7f74;font-size:.86rem;margin-bottom:4px}
ul.tips,ul.mis{padding-left:0;list-style:none;margin:8px 0}
ul.tips li,ul.mis li{position:relative;padding:8px 0 8px 30px;border-bottom:1px dashed var(--line);font-size:.93rem}
ul.tips li:before{content:"✅";position:absolute;left:2px}
ul.mis li:before{content:"⚠️";position:absolute;left:2px}
.faq dt{font-weight:800;font-size:.95rem;color:var(--ink);margin-top:14px}
.faq dt:before{content:"Q. ";color:var(--brand-d)}
.faq dd{margin:4px 0 0;font-size:.92rem;color:#55525c}
.faq dd:before{content:"A. ";font-weight:800;color:var(--accent)}
/* 地域検索 */
.search{width:100%;padding:14px 16px;font-size:1rem;border:2px solid var(--line);border-radius:12px;margin:10px 0}
.search:focus{outline:none;border-color:var(--brand)}
.mrow{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:8px 0;box-shadow:var(--shadow)}
.mrow .n{font-weight:800}
.mrow .meta{font-size:.85rem;color:var(--sub);margin-top:4px}
.pill{display:inline-block;font-size:.74rem;border-radius:999px;padding:2px 9px;margin-right:5px}
.p-good{background:#e6f5f1;color:#2f7f74}.p-warn{background:#fdeee6;color:#b4623c}
table.rank{width:100%;border-collapse:collapse;font-size:.88rem;margin:10px 0}
table.rank th,table.rank td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left}
table.rank th{color:var(--sub);font-size:.8rem}
.stat{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
.stat div{flex:1;min-width:100px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;text-align:center;box-shadow:var(--shadow)}
.stat .v{font-size:1.3rem;font-weight:800;color:var(--brand-d)}
.stat .l{font-size:.74rem;color:var(--sub)}
/* グローバルナビ(横スクロール可・スマホ前提) */
.gnav{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.gnav .wrap{display:flex;gap:4px;overflow-x:auto;-webkit-overflow-scrolling:touch;padding:0 12px}
.gnav a{flex:0 0 auto;padding:12px 14px;font-size:.88rem;font-weight:700;color:var(--sub);
  white-space:nowrap;border-bottom:3px solid transparent}
.gnav a.on{color:var(--brand-d);border-bottom-color:var(--brand)}
.gnav::-webkit-scrollbar{display:none}
/* 地域の検索結果の補足 */
.localnote{background:#fff8f4;border-radius:12px;padding:14px 16px;margin:14px 0;font-size:.9rem}
.dsec{border-top:1px solid var(--line);margin-top:10px;padding-top:10px}
.dsec:first-of-type{border-top:0;margin-top:6px;padding-top:0}
.dh{font-weight:800;font-size:.86rem;color:var(--accent);margin-bottom:2px}
.mrow{padding:14px 16px}
.localnote a{font-weight:700}
"""

def footer():
    return f"""
<div class="wrap">
  <div class="disc">{html.escape(DISCLAIMER)}<br>
  ※本サイトは制度紹介のための情報提供であり、申請の可否・金額を保証するものではありません。最新・正確な情報は各公式ページと市区町村でご確認ください。</div>
</div>
<footer><div class="wrap">
  {html.escape(SITE_NAME)} ／ <a href="./index.html">ホーム</a> ・ <a href="./shindan.html">もらえるお金しんだん</a> ・ <a href="./chiiki.html">地域別で調べる</a><br>
  <a href="./policy.html">プライバシーポリシー・免責事項</a> ・ <a href="{html.escape(CONTACT_FORM)}" target="_blank" rel="noopener">お問い合わせ</a><br>
  出典は各制度ページの公式リンクをご確認ください。
</div></footer>
</body></html>"""

DISCLAIMER = ""

# ---- ページ生成 -------------------------------------------------------------

def build_index(data):
    cats = data["categories"]
    progs = data["programs"]
    parts = [head(f"{SITE_NAME}｜{TAGLINE}",
                  "子育て世帯がもらえるお金・返ってくるお金を、妊娠・出産・育児・ひとり親・教育の場面ごとにやさしく解説。", "/")]
    parts.append(f"""
<header class="site"><div class="wrap">
  <div class="logo">{html.escape(SITE_NAME)}</div>
  <div class="tag">{html.escape(TAGLINE)}</div>
</div></header>
{site_nav("index.html")}
<div class="wrap">
  <div class="hero">
    <h1>知らないと損する、<br>子育ての「もらえるお金」</h1>
    <p>制度はたくさんあるのに、案内は来ません。<br>あなたが受け取れるお金を、いっしょに確認しましょう。</p>
    <a class="cta" href="./shindan.html">▶ もらえるお金を30秒でしんだん</a>
  </div>

  <a class="card" href="./kabe.html" style="background:linear-gradient(135deg,#f7f9fc,#fff6f0)">
    <div class="t">🧱 「103万の壁」は、もうありません</div>
    <div class="s">いくらまで働くと得か、スライダーで試算できます</div>
    <div class="d">年収の壁は令和8年分で動きました。いまの壁は136万・130万・178万です →</div>
  </a>

  <a class="card" href="./chiiki.html" style="background:linear-gradient(135deg,#fff6f0,#f2faf8)">
    <div class="t">📍 あなたの街は何歳まで医療費が無料?</div>
    <div class="s">全国1,740市区町村を検索できます</div>
    <div class="d">子ども医療費助成は自治体の制度。住む場所で驚くほど違います →</div>
  </a>

  <div class="sec-title">制度をさがす</div>
  <input class="search" id="pq" type="search" placeholder="例: 児童手当／医療費／高校／ひとり親" autocomplete="off">
  <p style="font-size:.82rem;color:var(--sub);margin:4px 0 0">キーワードで下の制度一覧をしぼり込めます。
  金額だけざっと見たい方は <a href="./ichiran.html"><strong>金額の早見表</strong></a> へ。</p>

  <div class="sec-title">場面から探す</div>
  <div class="cats">""")
    for c in cats:
        parts.append(f'<a class="cat" href="#{c["id"]}"><div class="emoji">{c["emoji"]}</div><div class="lb">{html.escape(c["label"])}</div></a>')
    parts.append("</div>")

    for c in cats:
        cprogs = [p for p in progs if p["category"] == c["id"]]
        if not cprogs:
            continue
        parts.append(f'<div class="sec-title pgroup" id="{c["id"]}">{c["emoji"]} {html.escape(c["label"])}</div>')
        for p in cprogs:
            hay = html.escape((p["title"] + p["subtitle"] + p["summary"] + p.get("target", "")).lower())
            parts.append(f"""<a class="card pcard" data-hay="{hay}" href="./{p['id']}.html">
  <div class="t">{html.escape(p['title'])}</div>
  <div class="s">{html.escape(p['subtitle'])}</div>
  <div class="d">{html.escape(p['summary'][:70])}…</div>
</a>""")
    hk = data.get("_hikaku") or []
    if hk:
        parts.append('<div class="sec-title">もらうだけじゃない、減らす工夫も</div>')
        for p in hk:
            parts.append(f"""<a class="card" href="./{p['id']}.html">
  <div class="t">{p.get('emoji','')} {html.escape(p.get('nav_title', p['title']))}</div>
  <div class="d">{html.escape(p['lead'][:64])}… →</div>
</a>""")
    # 解説記事。トップから記事への導線が無いと、記事が孤立してクロールされにくい。
    arts = data.get("_articles") or []
    if arts:
        parts.append('<div class="sec-title">くわしく読む</div>')
        for a in arts:
            parts.append(f"""<a class="card" href="./{a['id']}.html">
  <div class="t">{a.get('emoji','')} {html.escape(a['title'])}</div>
  <div class="d">{html.escape(a['desc'][:76])}… →</div>
</a>""")
    parts.append("</div>")
    parts.append("""<script>
const pq = document.getElementById('pq');
const cards = [...document.querySelectorAll('.pcard')];
const groups = [...document.querySelectorAll('.pgroup')];
pq && pq.addEventListener('input', () => {
  const v = pq.value.trim().toLowerCase();
  cards.forEach(c => { c.style.display = (!v || c.dataset.hay.includes(v)) ? '' : 'none'; });
  groups.forEach(g => {
    let el = g.nextElementSibling, any = false;
    while (el && !el.classList.contains('pgroup') && !el.classList.contains('sec-title')) {
      if (el.classList.contains('pcard') && el.style.display !== 'none') any = true;
      el = el.nextElementSibling;
    }
    g.style.display = (!v || any) ? '' : 'none';
  });
});
</script>""")
    parts.append(footer())
    return "".join(parts)


_IRY_PREF_CACHE = None


def iryohi_pref_stats():
    """全国1,740市区町村の医療費助成データを都道府県別に集計する。
    「子ども医療費助成 全国 比較」に答えられるのは、一次データを持っている側だけ。
    完全無料(所得制限なし・自己負担なし)の割合が高い順に並べる。"""
    global _IRY_PREF_CACHE
    if _IRY_PREF_CACHE is None:
        rows = []
        if os.path.exists(IRYOHI):
            ms = json.load(open(IRYOHI, encoding="utf-8"))["municipalities"]
            by = {}
            for m in ms:
                by.setdefault(m["pref"], []).append(m)
            for pref, lst in by.items():
                n = len(lst)
                rows.append((pref, n,
                             sum(1 for x in lst if not x["limit_out"] and not x["copay_out"]),
                             sum(1 for x in lst if x["copay_out"]),
                             sum(1 for x in lst if x["limit_out"])))
            rows.sort(key=lambda r: (-r[2] / r[1], r[0]))
        _IRY_PREF_CACHE = rows
    return _IRY_PREF_CACHE


def build_program(p, data):
    # 「いつ振り込まれるか」は制度名と並んでよく検索されるのに、どの解説にも書いていない。
    # 対象・申請先と同じ高さに置く。
    e = p.get("_enrich") or {}
    timing = (f'<dt>いつ受け取れる?</dt><dd>{html.escape(e["timing"])}</dd>'
              if e.get("timing") else "")
    # 検索結果に出る題は、制度名だけだとどのサイトとも同じになる。
    # GSCで差が出たページだけ seo_title で上書きする(無ければ従来どおり制度名＋屋号)。
    parts = [head(p.get("seo_title") or f"{p['title']}｜{SITE_NAME}", p["summary"][:100], f"/{p['id']}.html",
                  crumbs=[("ホーム", "/"), ("制度をさがす", "/ichiran.html"),
                          (p["title"], f"/{p['id']}.html")])]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap prog">
  <a class="back" href="./index.html">← 一覧にもどる</a>
  <h1 style="font-size:1.35rem;margin:.2em 0">{html.escape(p['title'])}</h1>
  <div class="s" style="color:var(--brand-d);font-weight:700">{html.escape(p['subtitle'])}</div>
  <div class="amount">💰 {html.escape(p['amount'])}</div>
  <p>{html.escape(p['summary'])}</p>
  <dl>
    <dt>対象になる人</dt><dd>{html.escape(p['target'])}</dd>
    <dt>申請先・方法</dt><dd>{html.escape(p['how'])}</dd>
    <dt>申請の期限</dt><dd>{html.escape(p['deadline'])}</dd>{timing}
  </dl>""")
    if e.get("why"):
        parts.append(f'<div class="sec-title">なぜこの制度があるの?</div><div class="why">{html.escape(e["why"])}</div>')
    if e.get("detail"):
        parts.append('<div class="sec-title">くわしく知る</div><div class="body">')
        for para in e["detail"]:
            parts.append(f"<p>{html.escape(para)}</p>")
        parts.append("</div>")
    if e.get("table"):
        tb = e["table"]
        parts.append(f'<div class="sec-title">{html.escape(tb["title"])}</div>')
        if tb.get("lead"):
            parts.append(f'<p>{html.escape(tb["lead"])}</p>')
        parts.append('<div class="tbwrap"><table class="tb"><thead><tr>')
        parts.extend(f"<th>{html.escape(h)}</th>" for h in tb["head"])
        parts.append("</tr></thead><tbody>")
        for row in tb["rows"]:
            parts.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>")
        parts.append("</tbody></table></div>")
        if tb.get("note"):
            parts.append(f'<div class="note">📌 {html.escape(tb["note"])}</div>')
    if e.get("case"):
        parts.append(f'<div class="case"><div class="h">💡 モデルケース</div>{html.escape(e["case"])}</div>')
    if e.get("prefectures"):
        pf = e["prefectures"]
        parts.append(f'<div class="sec-title">{html.escape(pf["title"])}</div>')
        parts.append(f'<p>{html.escape(pf["lead"])}</p>')
        for r in pf["rows"]:
            parts.append(f"""<div class="card" style="cursor:default">
  <div class="t">{html.escape(r['name'])}</div>
  <div class="s">{html.escape(r['headline'])}</div>
  <div class="d">{html.escape(r['detail'])}</div>
  <a class="offbtn" href="{html.escape(r['url'])}" target="_blank" rel="noopener">公式ページで確認する</a>
</div>""")
        if pf.get("note"):
            parts.append(f'<div class="note">📌 {html.escape(pf["note"])}</div>')
    if p.get("id") == "kodomo-iryohi":
        st = iryohi_pref_stats()
        if st:
            parts.append('<div class="sec-title">都道府県別に見ると、どうなっているか</div>')
            parts.append('<p>全国1,740市区町村のデータを都道府県ごとに集計しました。'
                         '「完全無料」は所得制限も窓口の自己負担もない市区町村の数です。'
                         '割合の高い順に並べています。</p>')
            parts.append('<div class="tbwrap"><table class="tb"><thead><tr>'
                         '<th>都道府県</th><th>市区町村数</th><th>完全無料</th>'
                         '<th>自己負担あり</th><th>所得制限あり</th></tr></thead><tbody>')
            for pref, n, free, copay, limit in st:
                parts.append(f"<tr><td>{html.escape(pref)}</td><td>{n}</td>"
                             f"<td><strong>{free}</strong></td><td>{copay}</td><td>{limit}</td></tr>")
            parts.append('</tbody></table></div>')
            parts.append('<div class="note">📌 出典: こども家庭庁の調査(令和7年4月1日時点)をもとに集計。'
                         '通院の助成についての数字です。入院は条件が異なる場合があります。</div>')
        parts.append('<a class="cta" href="./chiiki.html" style="display:block;text-align:center">📍 お住まいの市区町村の助成を調べる</a>')
    if e.get("tips"):
        parts.append('<div class="sec-title">申請のコツ</div><ul class="tips">')
        for t in e["tips"]:
            parts.append(f"<li>{html.escape(t)}</li>")
        parts.append("</ul>")
    if e.get("mistakes"):
        parts.append('<div class="sec-title">よくある“もったいない”</div><ul class="mis">')
        for t in e["mistakes"]:
            parts.append(f"<li>{html.escape(t)}</li>")
        parts.append("</ul>")
    if e.get("faq"):
        parts.append('<div class="sec-title">よくある質問</div><dl class="faq">')
        for qa in e["faq"]:
            parts.append(f'<dt>{html.escape(qa["q"])}</dt><dd>{html.escape(qa["a"])}</dd>')
        parts.append("</dl>")
    if p.get("note"):
        parts.append(f'<div class="note">📌 {html.escape(p["note"])}</div>')
    if p.get("official_url"):
        parts.append(f'<a class="offbtn" href="{html.escape(p["official_url"])}" target="_blank" rel="noopener">🔗 {html.escape(p["official_name"])}の公式ページで確認</a>')
    else:
        parts.append(f'<div class="note">🔗 {html.escape(p["official_name"])}</div>')
    parts.append(f'<p style="font-size:.74rem;color:#a99;margin-top:16px">最終更新: {html.escape(p.get("updated",""))}／出典: {html.escape(p["official_name"])}</p>')
    # 同じカテゴリの制度へ回遊(読んで終わりの行き止まりを防ぐ)
    same = [x for x in data["programs"] if x["category"] == p["category"] and x["id"] != p["id"]][:3]
    if same:
        cat = next((c for c in data["categories"] if c["id"] == p["category"]), None)
        label = f'{cat["emoji"]} {cat["label"]}' if cat else "同じ場面"
        parts.append(f'<div class="sec-title">{html.escape(label)}の他の制度</div>')
        for x in same:
            parts.append(f"""<a class="card" href="./{x['id']}.html">
  <div class="t">{html.escape(x['title'])}</div>
  <div class="s">{html.escape(x['subtitle'])}</div>
</a>""")
    # 制度に対応する解説記事があれば、その制度ページから導線を張る
    # (新しい記事を作るたびにリンク元を用意しないと孤立ページになる)
    ART_FOR = {"ikuji-kyugyo-kyufu": ["ikukyu-itsu", "ikukyu-encho", "jitan-kyufu", "ikukyu-jiki"],
               "shaho-menjo": ["shaho-getsumatsu"],
               "iryohi-kojo": ["iryohi-5nen", "furusato-onestop"],
               "kogaku-ryoyohi": ["kogaku-2nen"],
               "shussan-ichijikin": ["shussan-2tsu", "mutsu-bunben-josei"],
               "shussan-teate": ["shussan-2tsu"],
               "jido-teate": ["jido-teate-dochira"],
               "kokunen-menjo": ["kokunen-ikuji-menjo"],
               "koyo-encho": ["koyo-encho-4nen"],
               "hoiku-mushouka": ["ikukyu-encho"],
               "jido-fuyo-teate": ["hitorioya-kojo"],
               "hitorioya-iryohi": ["hitorioya-kojo"]}
    _arts = {x["id"]: x for x in (data.get("_articles") or [])}
    _list = [_arts[a] for a in ART_FOR.get(p["id"], []) if a in _arts]
    if _list:
        parts.append('<div class="sec-title">あわせて読みたい</div>')
        for _a in _list:
            parts.append(f'<a class="card" href="./{_a["id"]}.html">'
                         f'<div class="t">{_a.get("emoji","")} {html.escape(_a["title"])}</div>'
                         f'<div class="d">{html.escape(_a["desc"][:80])}… →</div></a>')
    parts.append(related_article_card(p, data.get("_articles") or []))
    parts.append(related_card(p["id"], data.get("_hikaku") or []))
    parts.append("</div>")
    parts.append(footer())
    return "".join(parts)


def build_shindan(data):
    progs = data["programs"]
    hikaku_pages = data.get("_hikaku") or []
    # 簡易チェック: 状況にチェック → 該当しうる制度を表示(クライアントサイド)
    checks = [
        ("pregnant", "いま妊娠中／妊娠を予定している", ["ninpu-shien-kyufu", "ninpu-kenshin", "shussan-ichijikin", "shussan-teate", "iryohi-kojo"]),
        ("funin", "不妊治療を受けている／検討している", ["funin-chiryo"]),
        ("postnatal", "出産して1年以内(産後の体調や育児が不安)", ["sango-care"]),
        ("company", "会社員・公務員で産休・育休を取る(取った)", ["shussan-teate", "ikuji-kyugyo-kyufu", "shaho-menjo"]),
        ("jieigyo", "自営業・フリーランス・個人事業主である(国民年金の第1号)", ["kokunen-menjo"]),
        ("taishoku", "妊娠・出産・育児で仕事を辞めた(辞める予定)", ["koyo-encho"]),
        ("baby", "0〜2歳／未就学の子どもがいる", ["jido-teate", "kodomo-iryohi", "hoiku-mushouka"]),
        ("shougaku", "小・中学生の子どもがいる", ["jido-teate", "kyushoku", "shugaku-enjo", "kodomo-iryohi"]),
        ("koukou", "高校生年代の子どもがいる", ["jido-teate", "koko-shushi-kin", "koko-shogaku-kyufu"]),
        ("daigaku", "大学・専門学校への進学を控えている(在学中)", ["kyufu-shogakukin"]),
        ("tashi", "扶養している子どもが3人以上いる", ["jido-teate", "tashi-mushouka"]),
        ("single", "ひとり親家庭である", ["jido-fuyo-teate", "hitorioya-iryohi", "kodomo-iryohi"]),
        ("shogai", "障害のある子どもを育てている", ["tokubetsu-jido-fuyo", "shogaiji-fukushi"]),
        ("iryohi", "今年は医療費が多い(帝王切開・入院・通院が続いた)", ["kogaku-ryoyohi", "iryohi-kojo"]),
    ]
    title_map = {p["id"]: [p["title"], p["subtitle"]] for p in progs}
    import json as _j
    parts = [head(f"もらえるお金しんだん｜{SITE_NAME}", "かんたんな質問で、あなたが受け取れる可能性のある子育て支援制度がわかります。", "/shindan.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap">
  <a class="back" href="./index.html">← ホーム</a>
  <h1 style="font-size:1.3rem">もらえるお金しんだん</h1>
  <p style="color:var(--sub);font-size:.9rem">あてはまるものにチェックしてください。該当しうる制度を表示します(参考情報です)。</p>
  <div id="qs">""")
    for cid, label, _ in checks:
        parts.append(f'<div class="q"><label><input type="checkbox" data-k="{cid}"> {html.escape(label)}</label></div>')
    parts.append("""</div>
  <div id="result"></div>

  <div class="sec-title">もらうだけでなく、減らす</div>
  <p style="color:var(--sub);font-size:.92rem">受け取れる制度を確認したら、出ていくお金も見直してみてください。
  固定費は一度下げれば、その効果がずっと続きます。</p>
  """ + hikaku_cards(hikaku_pages) + """
</div>""")
    parts.append(f"""<script>
const MAP = {_j.dumps({c[0]: c[2] for c in checks}, ensure_ascii=False)};
const TITLES = {_j.dumps(title_map, ensure_ascii=False)};
const boxes = document.querySelectorAll('input[data-k]');
function render(){{
  const hit = new Set();
  boxes.forEach(b=>{{ if(b.checked) (MAP[b.dataset.k]||[]).forEach(id=>hit.add(id)); }});
  const r = document.getElementById('result');
  if(hit.size===0){{ r.innerHTML=''; return; }}
  let h = '<div class="sec-title">受け取れる可能性のある制度</div>';
  hit.forEach(id=>{{ const t = TITLES[id]; h += '<a class="card" href="./'+id+'.html"><div class="t">'+t[0]+'</div><div class="s">'+t[1]+'</div><div class="d">タップで詳細と申請方法へ →</div></a>'; }});
  h += '<div class="note">※チェック内容から機械的に表示しています。実際の対象可否・金額は各公式ページと市区町村でご確認ください。</div>';
  r.innerHTML = h;
}}
boxes.forEach(b=>b.addEventListener('change',render));
</script>""")
    parts.append(footer())
    return "".join(parts)


def build_ichiran(data):
    """金額の早見表。全制度を1画面でざっと見比べられる。SNSからの「まとめて見たい」需要に応える。"""
    cats = data["categories"]
    progs = data["programs"]
    parts = [head(f"子育てでもらえるお金 金額の早見表｜{SITE_NAME}",
                  "児童手当・出産育児一時金・高校無償化など、子育て世帯がもらえるお金の金額を一覧表にまとめました。",
                  "/ichiran.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav("ichiran.html")}
<div class="wrap">
  <a class="back" href="./index.html">← ホーム</a>
  <h1 style="font-size:1.35rem;margin:.2em 0">金額の早見表</h1>
  <p style="color:var(--sub);font-size:.92rem">全{len(progs)}制度の「いくらもらえるか」を一覧にしました。
  制度名をタップすると、対象者や申請方法のくわしい解説に飛べます。</p>""")
    for c in cats:
        cprogs = [p for p in progs if p["category"] == c["id"]]
        if not cprogs:
            continue
        parts.append(f'<div class="sec-title">{c["emoji"]} {html.escape(c["label"])}</div>')
        parts.append('<div style="overflow-x:auto"><table class="rank"><tr><th style="min-width:9em">制度</th><th>金額・内容</th></tr>')
        for p in cprogs:
            parts.append(
                f'<tr><td><a href="./{p["id"]}.html"><strong>{html.escape(p["title"])}</strong></a>'
                f'<div style="font-size:.76rem;color:var(--sub)">{html.escape(p["subtitle"])}</div></td>'
                f'<td style="font-size:.88rem">{html.escape(p["amount"])}</td></tr>')
        parts.append("</table></div>")
    parts.append("""
  <div class="note">📌 金額・条件は改正や自治体によって変わります。この表は概要をつかむためのもので、
  申請前に必ず各制度ページの公式リンクからご確認ください。</div>
  <a class="cta" href="./shindan.html" style="display:block;text-align:center">▶ 自分がもらえる制度を30秒でしんだん</a>
</div>""")
    parts.append(footer())
    return "".join(parts)


def taiki_section(taiki):
    """待機児童の全国像。「ゼロが9割」なのに1歳児だけ突出している点を伝える。"""
    ms = taiki["municipalities"]
    total = sum(m["wait"] for m in ms)
    zero = sum(1 for m in ms if m["wait"] == 0)
    by_age = {k: sum(m["wait_age"].get(k, 0) for m in ms) for k in ("0", "1", "2", "3+")}
    top = sorted([m for m in ms if m["wait"] > 0], key=lambda m: -m["wait"])[:10]

    rows = "".join(
        f'<tr><td>{html.escape(m["pref"])} {html.escape(m["city"])}</td>'
        f'<td style="text-align:right">{m["wait"]}人</td>'
        f'<td style="text-align:right">{m["wait_age"].get("1", 0)}人</td></tr>'
        for m in top)

    return f"""
  <div class="sec-title">保育園には入れる? 待機児童のいま</div>
  <div class="stat">
    <div><div class="v">{total:,}</div><div class="l">全国の待機児童</div></div>
    <div><div class="v">{zero:,}</div><div class="l">待機児童ゼロの<br>自治体</div></div>
    <div><div class="v">{by_age['1']:,}</div><div class="l">うち1歳児</div></div>
  </div>
  <p style="font-size:.92rem">全国{len(ms):,}市区町村のうち<strong>{zero:,}({zero/len(ms)*100:.0f}%)は待機児童ゼロ</strong>です。
  「保活は大変」というイメージほど、いまは全国的に厳しくはありません。</p>
  <p style="font-size:.92rem">ただし中身を見ると話が変わります。待機児童{total:,}人のうち
  <strong>{by_age['1']:,}人({by_age['1']/total*100:.0f}%)が1歳児</strong>。0歳児は{by_age['0']}人、2歳児は{by_age['2']}人、3歳以上は{by_age['3+']}人です。</p>
  <div class="note">📌 <strong>これは「育休明けの壁」です。</strong>0歳の4月に入園させれば入りやすく、
  1年間の育休を取って1歳の4月に申し込むと急に入りにくくなる。
  育休をいつまで取るかを決めるときは、お住まいの自治体の1歳児の状況を確認しておくと安心です。</div>

  <div class="sec-title">待機児童が多い自治体</div>
  <table class="rank"><tr><th>自治体</th><th style="text-align:right">待機児童</th><th style="text-align:right">うち1歳児</th></tr>
  {rows}
  </table>
  <p style="font-size:.78rem;color:#a99">
    出典: {html.escape(taiki["source"])}({html.escape(taiki["as_of"])})<br>
    <a href="{html.escape(taiki["source_url"])}" target="_blank" rel="noopener">こども家庭庁の公表資料はこちら</a><br>
    ※待機児童の定義は国が定めていますが、認可外を利用しているなど数に含まれない「隠れ待機児童」もいます。
  </p>
"""


def build_chiiki(iry, hikaku_pages=(), taiki=None, iry_pref=None, cities=()):
    """全市区町村の「子育てのしやすさ」を検索できるページ。地域差の可視化がこのサイトの核。
    子ども医療費助成 + 保育園の待機児童数を1つの検索にまとめる。"""
    import json as _j
    ms = iry["municipalities"]
    tk = {(t["pref"], t["city"]): t for t in (taiki or {}).get("municipalities", [])}
    pf = {p["pref"]: p for p in (iry_pref or {}).get("prefectures", [])}

    # 県内での位置づけ(医療費の手厚さ順位)を先に算出しておく
    by_pref = {}
    for m in ms:
        by_pref.setdefault(m["pref"], []).append(m)
    rank_of = {}
    for pref, lst in by_pref.items():
        # 対象年齢が高い→所得制限なし→自己負担なし の順で手厚いとみなす
        ordered = sorted(lst, key=lambda x: (-x["rank_out"], x["limit_out"], x["copay_out"]))
        for i, x in enumerate(ordered, 1):
            rank_of[(x["pref"], x["city"])] = i

    rows_js = []
    for m in ms:
        t = tk.get((m["pref"], m["city"])) or {}
        wa = t.get("wait_age", {})
        rows_js.append([
            m["pref"], m["city"], m["age_out"], m["age_in"],
            m["limit_out"], m["copay_out"],
            t.get("wait", -1),
            [wa.get("0", 0), wa.get("1", 0), wa.get("2", 0), wa.get("3+", 0)],
            t.get("apply", 0),
            rank_of.get((m["pref"], m["city"]), 0),
            len(by_pref.get(m["pref"], [])),
        ])
    pref_js = {k: [v.get("age_out"), v.get("limit_out"), v.get("copay_out"), v.get("has_program")]
               for k, v in pf.items()}
    city_js = {f'{c["pref"]}{c["city"]}': c["id"] for c in (cities or [])}
    total = len(ms)
    n18 = sum(1 for m in ms if m["rank_out"] >= 18)
    nolimit = sum(1 for m in ms if not m["limit_out"])
    nocopay = sum(1 for m in ms if not m["copay_out"])
    top = [m for m in ms if m["rank_out"] >= 20]
    top.sort(key=lambda m: -m["rank_out"])
    low = [m for m in ms if m["rank_out"] <= 12]

    parts = [head(f"あなたの街の子育て環境を調べる｜{SITE_NAME}",
                  f"全国{total}市区町村の子ども医療費助成(対象年齢・所得制限・自己負担)を検索できます。住む場所で驚くほど違います。", "/chiiki.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap">
  <a class="back" href="./index.html">← ホーム</a>
  <h1 style="font-size:1.35rem;margin:.2em 0">あなたの街の子育て環境を調べる</h1>
  <a class="card" href="./chiiki-list.html">
    <div class="t">📚 市区町村の一覧から探す</div>
    <div class="d">医療費助成の対象年齢・待機児童・県内順位を、市区町村ごとにまとめています →</div>
  </a>
  <p style="color:var(--sub);font-size:.92rem">子ども医療費助成は<strong>国ではなく自治体の制度</strong>。だから住む場所で大きく違います。
  全国{total:,}市区町村を検索できます。</p>

  <div class="stat">
    <div><div class="v">{n18:,}</div><div class="l">18歳年度末まで<br>助成(通院)</div></div>
    <div><div class="v">{nolimit:,}</div><div class="l">所得制限なし</div></div>
    <div><div class="v">{nocopay:,}</div><div class="l">自己負担なし</div></div>
  </div>

  <div class="sec-title">市区町村を検索</div>
  <p style="color:var(--sub);font-size:.88rem;margin:0 0 6px">
  医療費助成に加えて、<strong>保育園の待機児童数</strong>もあわせて表示します。</p>
  <input class="search" id="q" type="search" placeholder="例: 世田谷区／札幌市／京丹後市" autocomplete="off">
  <div id="mres"></div>

  <div class="localnote">
    <strong>💡 実は、給付金の多くは全国共通です</strong><br>
    児童手当・出産育児一時金・育児休業給付金など、金額の大きい制度は、どこに住んでいても同じ内容で受け取れます。
    「うちの地域はどうなんだろう」と不安になりがちですが、<strong>まずは全国共通の制度を取りこぼさないこと</strong>が
    いちばん効きます。<br>
    <a href="./shindan.html">▶ 受け取れる制度を30秒で確認する</a>
  </div>

  <div class="note">
    <strong>逆に、地域によって変わるのはこの4つです</strong><br>
    ① <strong>子ども医療費助成</strong>(上の検索で確認できます)<br>
    ② <strong>保育園の入りやすさ</strong>(同上)<br>
    ③ <strong>高校授業料の上乗せ支援</strong> — 国の就学支援金に都道府県が独自に上乗せしています。
    大阪府は所得制限なしで年63万円超の授業料にも対応、東京都は国と合わせて年最大50万1,000円など、
    差がとても大きい部分です。<strong>多くは「県内進学」が条件</strong>なので越境通学は要注意。
    <a href="./koko-shushi-kin.html">▶ くわしく</a><br>
    ④ <strong>自治体独自の給付金・助成</strong>(出産祝い金、中学校の給食費無償化など)<br>
    ③④は全国をまとめた公的データが存在しないため、検索結果の
    「公式サイトで探す」リンクから、お住まいの自治体・都道府県のページをご確認ください。
  </div>

  <div class="sec-title">👑 いちばん手厚い自治体(通院 20歳年度末〜)</div>
  <table class="rank"><tr><th>自治体</th><th>通院</th><th>入院</th></tr>""")
    for m in top:
        parts.append(f'<tr><td>{html.escape(m["pref"])} {html.escape(m["city"])}</td><td>{html.escape(m["age_out"])}</td><td>{html.escape(m["age_in"])}</td></tr>')
    parts.append(f"""</table>
  <div class="note">大学生年代(22歳年度末)まで助成する自治体が{sum(1 for m in ms if m["rank_out"]>=22)}あります。移住・引っ越しを考えるときの意外な判断材料になります。</div>

  <div class="sec-title">通院が「就学前まで」の自治体</div>
  <table class="rank"><tr><th>自治体</th><th>通院</th><th>入院</th></tr>""")
    for m in low:
        parts.append(f'<tr><td>{html.escape(m["pref"])} {html.escape(m["city"])}</td><td>{html.escape(m["age_out"])}</td><td>{html.escape(m["age_in"])}</td></tr>')
    parts.append(f"""</table>
  <p style="font-size:.78rem;color:#a99;margin-top:18px">
    出典: {html.escape(iry["source"])}({html.escape(iry["as_of"])})<br>
    <a href="{html.escape(iry["source_url"])}" target="_blank" rel="noopener">こども家庭庁の公表資料はこちら</a><br>
    ※本表は公表資料をもとに整理したものです。実際の助成内容(対象範囲・手続き)は各市区町村の最新情報をご確認ください。
  </p>

  <div class="sec-title">くわしく調べた自治体</div>
  <a class="card" href="./tokyo23.html">
    <div class="t">🗼 東京23区の子育て支援をくらべる</div>
    <div class="s">23区すべての医療費・待機児童・区独自の制度を一覧で</div>
    <div class="d">018サポートなど東京都共通の制度も含めてまとめました →</div>
  </a>
  <a class="card" href="./saitama-misato.html">
    <div class="t">📍 埼玉県三郷市の子育て支援</div>
    <div class="s">子育て移動支援(1万円相当)など市独自の制度</div>
    <div class="d">市の公式サイトで確認した制度をまとめました →</div>
  </a>

  {taiki_section(taiki) if taiki else ""}

  <div class="sec-title">住む場所は変えられなくても</div>
  <p style="color:var(--sub);font-size:.92rem">医療費の助成額は自治体が決めることなので、自分では変えられません。
  でも、毎月の固定費は自分で下げられます。浮いたお金は、助成の差を埋めるくらいの効果になることもあります。</p>
  {hikaku_cards([p for p in hikaku_pages if p["id"] in ("hikaku-denki", "hikaku-sim", "hikaku-furusato")])}
</div>
<script>
const M = {_j.dumps(rows_js, ensure_ascii=False)};
const PREF = {_j.dumps(pref_js, ensure_ascii=False)};
const CITYPAGE = {_j.dumps(city_js, ensure_ascii=False)};
const q = document.getElementById('q'), out = document.getElementById('mres');
function draw(){{
  const v = q.value.trim();
  if(!v){{ out.innerHTML=''; return; }}
  const hits = M.filter(r => (r[0]+r[1]).includes(v)).slice(0,12);
  if(!hits.length){{ out.innerHTML='<div class="note">見つかりませんでした。市区町村名の一部で試してください(例:世田谷)。</div>'; return; }}
  out.innerHTML = hits.map(r => {{
    const [pref, city, ageOut, ageIn, limitOut, copayOut, wait, waitAge, apply, rank, total] = r;
    let h = '<div class="mrow"><div class="n">'+pref+' '+city+'</div>';

    // 医療費助成
    h += '<div class="dsec"><div class="dh">🏥 子ども医療費助成</div>'+
      '<div class="meta">通院 <strong>'+ageOut+'</strong>まで ／ 入院 <strong>'+ageIn+'</strong>まで</div>'+
      '<div style="margin-top:6px">'+
      (limitOut?'<span class="pill p-warn">所得制限あり</span>':'<span class="pill p-good">所得制限なし</span>')+
      (copayOut?'<span class="pill p-warn">自己負担あり</span>':'<span class="pill p-good">自己負担なし</span>')+
      '</div>';
    if (rank && total > 1) {{
      h += '<div class="meta">県内の手厚さ <strong>'+pref+'内 '+total+'市区町村中 '+rank+'位</strong></div>';
    }}
    const p = PREF[pref];
    if (p) {{
      h += '<div class="meta">※'+pref+'の制度: ' +
        (p[3] === false ? '県独自の助成なし(市区町村が実施)' :
          ('通院 '+(p[0]||'—')+'まで' + (p[1]===true?' / 所得制限あり':p[1]===false?' / 所得制限なし':''))) +
        '</div>';
    }}
    h += '</div>';

    // 保育園
    if (wait >= 0) {{
      h += '<div class="dsec"><div class="dh">🍼 保育園</div>'+
        '<div class="meta">待機児童 <strong>'+(wait===0?'0人':wait+'人')+'</strong>'+
        (apply?'（申込 '+apply.toLocaleString()+'人）':'')+'</div>';
      if (wait > 0) {{
        const labels = ['0歳','1歳','2歳','3歳〜'];
        const parts = waitAge.map((v,i)=> v>0 ? labels[i]+' '+v+'人' : null).filter(Boolean);
        if (parts.length) h += '<div class="meta">内訳: '+parts.join(' / ')+'</div>';
        if (waitAge[1] > 0 && waitAge[1] >= Math.max(...waitAge)) {{
          h += '<div class="meta" style="color:var(--brand-d)">⚠️ 1歳児がいちばん入りにくい地域です（育休明けは要注意）</div>';
        }}
      }} else {{
        h += '<div style="margin-top:4px"><span class="pill p-good">待機児童ゼロ</span></div>';
      }}
      h += '</div>';
    }}

    // 次の行動
    const q2 = encodeURIComponent(pref + city + ' 子育て 給付金 助成');
    const cp = CITYPAGE[pref + city];
    if (cp) {{
      h += '<div class="dsec"><div class="dh">📖 くわしい市の支援</div>'+
        '<div class="meta">'+city+'独自の給付金・助成を調べてまとめました。</div>'+
        '<a class="offbtn" style="margin-top:8px" href="./'+cp+'.html">'+city+'の子育て支援を見る</a></div>';
    }}
    h += '<div class="dsec"><div class="dh">📋 この街で確認すること</div>'+
      '<div class="meta">出産祝い金・入学祝い金・中学校の給食費など、自治体独自の支援は公式サイトで確認できます。</div>'+
      '<div style="margin-top:8px;font-size:.86rem">'+
      '<a href="https://www.google.com/search?q='+q2+'" target="_blank" rel="noopener">🔎 '+city+'の独自支援を探す</a>'+
      '　<a href="#" data-pref="'+pref+'" class="samepref">📍 '+pref+'内で比べる</a>'+
      '</div></div>';

    return h + '</div>';
  }}).join('');
  document.querySelectorAll('.samepref').forEach(a=>a.addEventListener('click',e=>{{
    e.preventDefault(); q.value = e.target.dataset.pref; draw();
  }}));
}}
q.addEventListener('input', draw);
</script>""")
    parts.append(footer())
    return "".join(parts)


def build_kakei(hikaku_pages):
    """「家計を軽くする」まとめページ。制度ページからの導線をここに集約する。"""
    parts = [head(f"家計を軽くする、{KAKEI_N}つの見直し｜{SITE_NAME}",
                  "子育て世帯が使える制度を確認したら、出ていくお金も見直してみませんか。ふるさと納税・通信費・電気ガス・教育費の考え方をまとめました。",
                  "/kakei.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="./index.html">← ホーム</a>
  <div class="pr">※本ページはプロモーションを含みます</div>
  <h1 style="font-size:1.35rem;margin:.2em 0">家計を軽くする、{KAKEI_N}つの見直し</h1>

  <p>このサイトでは「もらえるお金」を中心に紹介しています。ただ、家計を楽にする方法は
  受け取ることだけではありません。<strong>出ていくお金を減らす</strong>という方向もあります。</p>

  <p>しかも給付金の多くが一度きりなのに対して、<strong>固定費は一度下げれば効果がずっと続きます</strong>。
  月3,000円下がれば、年間で36,000円。子どもが小学校を卒業するまで続ければ、それなりの金額になります。</p>

  <div class="note">💡 全部をやる必要はありません。手をつけやすいものから1つずつで十分です。
  それぞれのページに、選び方と注意点をまとめています。</div>

  <div class="sec-title">見直しの候補</div>""")

    order, why = KAKEI_ORDER, KAKEI_WHY
    pages = {p["id"]: p for p in hikaku_pages}
    for i, pid in enumerate(order, 1):
        p = pages.get(pid)
        if not p:
            continue
        parts.append(f"""<a class="card" href="./{pid}.html">
  <div class="t">{p.get('emoji','')} {html.escape(p.get('nav_title', p['title']))}</div>
  <div class="s">{html.escape(why.get(pid,''))}</div>
  <div class="d">{html.escape(p['lead'][:70])}… →</div>
</a>""")

    parts.append("""
  <div class="sec-title">やる順番に迷ったら</div>
  <ul class="tips">
    <li>まず<strong>通信費</strong>。家族分をまとめて見直すと効果が一番大きく出ます</li>
    <li>次に<strong>電気・ガス</strong>。使用量が多い家庭ほど差が出ます</li>
    <li><strong>ふるさと納税</strong>は年末に向けて。上限額の確認から始めてください</li>
    <li><strong>自宅のネット回線</strong>は、引っ越しや育休が決まったときに。工事が要るかどうかで選択肢が変わります</li>
    <li>教育費とカードは、生活が落ち着いてからで構いません</li>
  </ul>

  <div class="note">⚠️ 料金やキャンペーンの条件は頻繁に変わります。申し込み前に必ず各社の公式サイトで
  最新の条件をご確認ください。当サイトは特定の事業者を推奨するものではありません。</div>

  <a class="cta" href="./shindan.html" style="display:block;text-align:center">
    ▶ 受け取れる制度も確認する
  </a>
</div>""")
    parts.append(footer())
    return "".join(parts)


# 自治体ページに置く「全国共通の制度」の早見。
#
# GSCの実測で「佐世保 育児休業給付金 申請」が10.4位・41表示・0クリックだった。
# 自治体ページが表示されているのに、そのページに育休給付金のことが1行も無い。
# 来ても答えが無いので戻られている。
#
# ここで効くのは金額より【どこに出すか】。自治体名で検索して来た人は市役所に
# 行けばいいと思っているが、育休給付金は勤務先経由でハローワーク、出産育児一時金は
# 健康保険、就学支援金は高校と、市役所では受け付けない。この振り分けが答えになる。
#
# 金額は programs.json が正だが、表に入れるには長すぎるので短縮形を持つ。
# id が変わったら気づけるように、ビルド時に存在チェックする。
NATIONAL = [
    ("市区町村の窓口に出すもの", [
        ("jido-teate", "0〜2歳は月1.5万円、3歳〜高校生は月1万円（第3子以降は一律月3万円）"),
        ("ninpu-shien-kyufu", "妊娠時に5万円＋胎児の数×5万円"),
    ]),
    ("市区町村ではなく、勤務先や健康保険に出すもの", [
        ("ikuji-kyugyo-kyufu", "賃金の67%（181日目から50%）／勤務先を通じてハローワークへ"),
        ("shussan-teate", "標準報酬日額の2/3×最大98日／勤務先または健康保険へ"),
        ("shussan-ichijikin", "子ども1人につき50万円／健康保険へ（多くは病院が代行）"),
        ("kogaku-ryoyohi", "1か月の上限を超えた分／健康保険へ"),
    ]),
    ("学校を通して出すもの", [
        ("koko-shushi-kin", "公立は年11万8,800円、私立は上限年45万7,200円／高校のe-Shienから"),
    ]),
]

_NATIONAL_HTML = None


def national_block(city, progs):
    """全国共通の制度の早見。自治体ページの下部に置く。
    全ページ同じ内容になるので、長い解説は入れずに表だけにとどめる。"""
    global _NATIONAL_HTML
    if _NATIONAL_HTML is None:
        titles = {p["id"]: p["title"] for p in progs}
        rows = []
        for group, items in NATIONAL:
            rows.append(f'<div class="ngrp">{html.escape(group)}</div>')
            for pid, note in items:
                # programs.json 側で id を変えたらここで落として気づけるようにする
                assert pid in titles, f"national_block: 未知のプログラム id {pid}"
                rows.append(
                    f'<a class="nrow" href="./{pid}.html">'
                    f'<span class="nname">{html.escape(titles[pid])}</span>'
                    f'<span class="nnote">{html.escape(note)}</span></a>')
        _NATIONAL_HTML = "".join(rows)
    return (f'<div class="sec-title" id="shinsei">📋 {html.escape(city)}に住んでいても、'
            f'国の制度は全国同じです</div>'
            f'<p style="font-size:.9rem;color:var(--sub);margin:0 0 10px">'
            f'金額はどこに住んでいても変わりません。変わるのは'
            f'<strong>どこに申請するか</strong>です。'
            f'市区町村では受け付けないものがあります。</p>'
            f'{_NATIONAL_HTML}')


def city_meta(c, med, tk, rank):
    """自治体ページの <title> と meta description を、そのページが実際に持っている
    数字から組み立てる。

    直す前は全ページ共通で「市独自の給付金・助成金・補助金・支援金をまとめました」と
    書いていた。自動生成のページに市独自の制度は入っていないので、これは検索結果に
    出る説明文だけが嘘をついている状態だった(本文には「含まれていません」と書いてある)。

    もうひとつ、GSCの実測で「中野区 子育て 補助金」8.6位・「白山市 子育て支援」9.3位と
    1ページ目に出ているのにCTRが0%だった。順位の問題ではなく、検索結果に出ている
    文言がどこのサイトとも同じで選ばれていない。このサイトだけが持っている数字
    (何歳まで・所得制限と自己負担の有無・県内順位・待機児童)を出して差をつける。
    """
    name = f'{c["pref"]}{c["city"]}'
    free = bool(med) and not med["limit_out"] and not med["copay_out"]

    # タイトルは検索語(子育て支援/助成金)を残しつつ、末尾を屋号ではなく事実にする。
    # 所得制限も自己負担も無いときだけ「無料」と書く。どちらかでもあれば「助成」。
    if med:
        tail = f'医療費は{med["age_out"]}まで{"無料" if free else "助成"}'
        # 検索結果は32文字あたりで切られる。末尾の「無料/助成」がいちばん効くので、
        # 長い自治体名のときは頭のキーワードのほうを削って尻を残す。
        for head_part in ("の子育て支援・助成金", "の子育て支援", ""):
            title = f"{name}{head_part}｜{tail}"
            if len(title) <= 32:
                break
    else:
        title = f"{name}の子育て支援・助成金・補助金｜{SITE_NAME}"

    # 東京の区は医療費が全区18歳まで無料で、末尾に書いても差にならない。
    # 実際の検索は「杉並区 子供 手当 10万円」「中野区 出産 10万円」のように金額で来ている
    # (GSC 2026-09-21)。手で調べた給付の中に該当があるページだけ、金額を題に出す。
    pnames = " ".join(p["name"] for p in c.get("programs", []))
    if c["pref"] == "東京都" and "赤ちゃんファースト" in pnames and "018サポート" in pnames:
        for cand in (f'{c["city"]}の子育て給付金｜妊娠・出産で10万円・018で月5千円',
                     f'{c["city"]}の子育て給付金｜出産で10万円・月5千円'):
            title = cand
            if len(title) <= 32:
                break

    bits = []
    if c["pref"] == "東京都" and "赤ちゃんファースト" in pnames and "018サポート" in pnames:
        bits.append("妊婦のための支援給付で妊娠・出産時に計10万円（現金）、"
                    "都の赤ちゃんファースト、018サポート月5,000円。")
    if med:
        span = (f'通院・入院とも{med["age_out"]}まで'
                if med["age_out"] == med["age_in"]
                else f'通院{med["age_out"]}・入院{med["age_in"]}まで')
        bits.append(f'{name}の子ども医療費助成は{span}、'
                    f'{"所得制限あり" if med["limit_out"] else "所得制限なし"}・'
                    f'{"自己負担あり" if med["copay_out"] else "自己負担なし"}。')
        if rank:
            bits.append(f'{c["pref"]}内{rank[1]}市区町村中{rank[0]}位。')
    if tk:
        bits.append(f'待機児童{tk["wait"]}人(申込{tk["apply"]:,}人)。')
    # 市独自の制度を手で登録しているページだけ、そう名乗る
    bits.append("市独自の給付金もまとめました。" if c.get("programs")
                else "児童手当など全国共通の制度も確認できます。")
    desc = "".join(bits) or f"{name}の子育て支援をまとめました。"
    # 手作業で入れた自治体は、そのページだけが持っている強みを題名に出せるようにする。
    # (自動生成の題名は医療費の年齢で揃えてあるが、独自制度があるならそちらが効く)
    return c.get("seo_title") or title, c.get("seo_desc") or desc


def city_key(pref, city):
    """市区町村名の表記ゆれを吸収した突き合わせキー。
    省庁の公表データどうしでも「鶴ヶ島市(待機児童)」と「鶴ケ島市(医療費助成)」のように
    小書きの「ヶ」と片仮名の「ケ」が混ざる。一致しないと自治体ページが1件まるごと
    作られないので、キーを作るところで必ずここを通す。"""
    return (pref, city.replace("ヶ", "ケ").replace("ヵ", "カ"))


# 給食費のように申請期限そのものが無い制度は、「—」ではなく行ごと出さない
def deadline_row(p):
    d = (p.get("deadline") or "").strip()
    if not d or d == "—":
        return ""
    return ('<dt style="font-weight:800;font-size:.78rem;color:var(--accent);margin-top:8px">期限</dt>'
            f'<dd style="margin:2px 0 0;font-size:.9rem">{html.escape(d)}</dd>')


def build_city(c, iry_map, taiki_map, rank_map, progs=()):
    """自治体ページ。全国データ(医療費・保育園)＋手作業で調べた市独自の支援。"""
    key = city_key(c["pref"], c["city"])
    med = iry_map.get(key)
    tk = taiki_map.get(key)
    rank = rank_map.get(key)
    name = f'{c["pref"]}{c["city"]}'

    _title, _desc = city_meta(c, med, tk, rank)
    _pid = pref_id(c["pref"])
    parts = [head(_title, _desc, f"/{urllib.parse.quote(c['id'])}.html",
                  crumbs=[("ホーム", "/"), ("地域で調べる", "/chiiki.html"),
                          (c["pref"], f"/{urllib.parse.quote(_pid)}.html"),
                          (c["city"], f"/{urllib.parse.quote(c['id'])}.html")])]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  {crumb_nav([("ホーム", "./index.html"), ("地域で調べる", "./chiiki.html"),
              (c["pref"], f"./{urllib.parse.quote(_pid)}.html"), (c["city"], None)])}
  <h1 style="font-size:1.4rem;margin:.2em 0">{html.escape(name)}の子育て支援</h1>
  <p>{html.escape(c['lead'])}</p>
  <p style="font-size:.92rem;color:var(--sub)">{html.escape(c["city"])}の子育て支援は、
  「助成金」「補助金」「支援金」「給付金」と呼び方がわかれています。
  名前がちがうだけで同じ制度のこともあるので、このページではまとめて確認できるようにしました。</p>""")
    # 「佐世保 育児休業給付金 申請」のように、自治体名＋国の制度＋申請で来る検索が多い
    # (GSC 2026-09-21)。答え(申請先の表)がページ下にあるので、冒頭から飛べるようにする。
    toc = []
    if med:
        toc.append('<a href="#iryo">子ども医療費</a>')
    if tk:
        toc.append('<a href="#hoiku">保育園の待機児童</a>')
    if progs:
        toc.append('<a href="#shinsei">児童手当・育休給付金・出産育児一時金の申請先</a>')
    if toc:
        parts.append('<div class="note" style="font-size:.88rem">このページでわかること：'
                     + "／".join(toc) + "</div>")

    if med:
        parts.append(f"""
  <div class="sec-title" id="iryo">🏥 こども医療費助成</div>
  <div class="amount">通院 {html.escape(med['age_out'])}まで ／ 入院 {html.escape(med['age_in'])}まで</div>
  <div style="margin:8px 0">
    {'<span class="pill p-warn">所得制限あり</span>' if med['limit_out'] else '<span class="pill p-good">所得制限なし</span>'}
    {'<span class="pill p-warn">自己負担あり</span>' if med['copay_out'] else '<span class="pill p-good">自己負担なし</span>'}
  </div>
  <p style="font-size:.86rem;color:var(--sub)">自治体によって
  「子ども医療費助成」「子供医療費助成」「乳幼児医療費助成」と名前がちがいますが、同じ制度です。</p>""")
        if rank:
            parts.append(f'<p style="font-size:.9rem;color:var(--sub)">県内の手厚さ: {html.escape(c["pref"])}内 {rank[1]}市区町村中 <strong>{rank[0]}位</strong></p>')

    if tk:
        w = tk["wait"]
        wa = tk["wait_age"]
        parts.append(f"""
  <div class="sec-title" id="hoiku">🍼 保育園</div>
  <div class="amount">待機児童 {('0人' if w == 0 else str(w) + '人')}（申込 {tk['apply']:,}人）</div>""")
        if w > 0:
            det = " / ".join(f"{lb} {wa.get(k,0)}人" for k, lb in
                             (("0", "0歳"), ("1", "1歳"), ("2", "2歳"), ("3+", "3歳〜")) if wa.get(k, 0) > 0)
            parts.append(f'<p style="font-size:.9rem;color:var(--sub)">内訳: {det}</p>')
            # 待機児童がいる自治体でだけ出す。入れなかった人がいま必要としている情報。
            parts.append(
                '<div class="localnote">'
                '<strong>入れなかったときは、育休を延ばせます</strong><br>'
                '保育園に入れなかった場合、育児休業給付金は最長2歳まで延長できます。'
                'ただし申込みの時期と、入所保留通知書の受け取り方に条件があります。'
                '落ちてから動くと間に合わないことがあります。<br>'
                '<a href="./ikukyu-encho.html">▶ 育休を延長する条件と、やってはいけない申込み方</a>'
                '</div>')
        else:
            parts.append('<p style="font-size:.9rem;color:var(--sub)">直近の調査では、希望しても入れなかった児童はいませんでした。ただし年度途中の入園は別なので、市の窓口で空き状況をご確認ください。</p>')

    if progs:
        parts.append(national_block(c["city"], progs))
        # 表の金額は全国共通。読んだ人の次の疑問は「で、自分はいくら?」になる。
        # シミュレーターは協会けんぽの都道府県別料率を持っているので、県を渡して開く。
        parts.append(
            '<div class="localnote">'
            '<strong>働き方を変えると、手取りはいくら変わるか</strong><br>'
            '上の金額はどこに住んでいても同じです。変わるのは社会保険料で、'
            f'{html.escape(c["pref"])}の健康保険料率で計算すると結果が変わります。'
            '年収を入れると、社会保険料と住民税の内訳まで出ます。<br>'
            f'<a href="./kabe.html?pref={urllib.parse.quote(c["pref"])}">'
            f'▶ {html.escape(c["pref"])}の料率で、年収の壁を計算する</a>'
            '</div>')

    # 同じ県の近い規模の自治体。引っ越し先を比べる導線で、ページごとに中身が変わる。
    if c.get("neighbors"):
        parts.append(f'<div class="sec-title">🗾 {html.escape(c["pref"])}のほかの市区町村</div>')
        parts.append('<p style="font-size:.9rem;color:var(--sub);margin:0 0 10px">'
                     '医療費助成の年齢や待機児童は、となりの市区町村でも違います。'
                     '引っ越し先を検討しているなら、並べて見てください。</p>')
        parts.append('<div class="ngrp" style="margin:0">保育所の申込数が近い自治体</div>')
        for nid, ncity, napply in c["neighbors"]:
            parts.append(f'<a class="nrow" href="./{urllib.parse.quote(nid)}.html">'
                         f'<span class="nname">{html.escape(ncity)}</span>'
                         f'<span class="nnote">保育所の申込 {napply:,}人</span></a>')
        parts.append(f'<a class="nrow" href="./{urllib.parse.quote(_pid)}.html">'
                     f'<span class="nname">{html.escape(c["pref"])}全体を見る</span>'
                     f'<span class="nnote">県内の医療費助成の比較と、出産でもらえる額</span></a>')

    # 自動生成のページは programs が空なので、見出しだけ出て中身が無い状態になっていた。
    # 見出しの文言を「調べ方の案内」に変えて、下の公式サイトボタンにつなげる。
    parts.append('<div class="sec-title">💰 {}</div>'.format(
        html.escape(c["city"]) + ("の支援制度" if c.get("programs")
                                  else "が独自に出しているお金を調べる")))
    if c.get("own_note"):
        parts.append(f'<div class="note">🔍 {html.escape(c["own_note"])}</div>')
    for p in c["programs"]:
        parts.append(f"""<div class="card" style="cursor:default">
  <div><span class="badge">{html.escape(p['tag'])}</span></div>
  <div class="t" style="margin-top:6px">{html.escape(p['name'])}</div>
  <div class="s">{html.escape(p['amount'])}</div>
  <div class="d" style="margin:8px 0">{html.escape(p['summary'])}</div>
  <dl style="margin:0">
    <dt style="font-weight:800;font-size:.78rem;color:var(--accent);margin-top:10px">対象</dt>
    <dd style="margin:2px 0 0;font-size:.9rem">{html.escape(p['target'])}</dd>
    <dt style="font-weight:800;font-size:.78rem;color:var(--accent);margin-top:8px">申請</dt>
    <dd style="margin:2px 0 0;font-size:.9rem">{html.escape(p['how'])}</dd>
    {deadline_row(p)}
  </dl>
  {f'<div class="note">📌 {html.escape(p["note"])}</div>' if p.get('note') else ''}
  <a class="offbtn" href="{html.escape(p['url'])}" target="_blank" rel="noopener">市の公式ページで確認</a>
</div>""")

    parts.append(f"""
  <div class="note">📌 {html.escape(c['note'])}</div>
  <div class="localnote">
    <strong>自分が受け取れるものを確かめる</strong><br>
    上の表は全国共通の分です。年齢・働き方・世帯の状況で、受け取れるものは変わります。<br>
    <a href="./shindan.html">▶ 受け取れる制度を30秒で確認する</a>
  </div>
  <a class="offbtn" href="{html.escape(c['kosodate_top']) if c.get('kosodate_top') else GSEARCH + urllib.parse.quote(c['pref'] + c['city'] + ' 子育て 給付金 公式')}" target="_blank" rel="noopener">🔗 {html.escape(c['city'])}の子育て支援ページ(公式)</a>
""")
    parts.append(related_card(None, [1]))
    parts.append("</div>")
    parts.append(footer())
    return "".join(parts)


def pref_id(pref):
    return "pref-" + pref


# 出産〜3歳までに受け取る金額の合計。県ページの<title>が「いくら」と
# 約束しているのに、本文に合計が無かったので足した。
#
# 金額の根拠(いずれも令和8年度の確定値):
#   出産育児一時金   50万円(全国一律)
#   妊婦のための支援給付 妊娠時5万円＋胎児の数×5万円 → 単胎で10万円
#   出産手当金       標準報酬月額÷30×2/3×98日(産前42日＋産後56日)
#   育児休業給付金   休業開始時賃金日額×67%×180日＋×50%×残り
#                    産後休業56日の翌日から1歳の誕生日前日まで = 約307日
#                    上限(厚労省 LL080731保02 令和8年8月1日〜):
#                      休業開始時の賃金月額 上限496,200円(日額16,540円)
#                      支給上限 67%なら332,454円/月、50%なら248,100円/月
#   児童手当         0〜2歳は月1.5万円 → 3年で54万円
#
# 標準報酬月額は等級で丸められるが、ここでは月給をそのまま使う。
# 画面に「目安」と明記しているので、等級のずれは許容する。
MONTHLY_CASES = (200000, 250000, 300000)
IKUKYU_DAYS = 307          # 産後休業あけ〜1歳の誕生日前日
IKUKYU_DAY_CAP = 16540     # 休業開始時賃金日額の上限(496,200円÷30)
SHUSSAN_DAYS = 98          # 産前42日＋産後56日
ICHIJIKIN = 500000
NINPU_KYUFU = 100000
JIDO_0_2 = 15000 * 36      # 0〜2歳の3年分


def _shussan_teate(monthly):
    return monthly / 30 * 2 / 3 * SHUSSAN_DAYS


def _ikukyu(monthly):
    day = min(monthly / 30, IKUKYU_DAY_CAP)
    first = min(IKUKYU_DAYS, 180)
    return day * 0.67 * first + day * 0.50 * max(0, IKUKYU_DAYS - first)


def _man(yen):
    """万円に丸める。端数は切り捨てて、少なめに見せる。"""
    return int(yen // 10000)


def total_block(pref):
    rows = []
    for m in MONTHLY_CASES:
        st, ik = _shussan_teate(m), _ikukyu(m)
        total = ICHIJIKIN + NINPU_KYUFU + st + ik + JIDO_0_2
        rows.append(
            f'<tr><td>月給 {m // 10000}万円</td>'
            f'<td><strong>約{_man(total)}万円</strong></td></tr>')
    sub = ICHIJIKIN + NINPU_KYUFU + JIDO_0_2
    body = "".join(rows)
    p = html.escape(pref)
    return f"""
  <div class="sec-title">💰 {p}で出産すると、合計いくらもらえるか</div>
  <p style="font-size:.92rem;color:var(--sub)">第1子・単胎で、育休を1歳まで取った場合の目安です。
  下の金額は<strong>全国どこでも同じ</strong>で、{p}だから増えたり減ったりはしません。</p>

  <div class="card" style="cursor:default">
    <div class="t">会社員で、産休・育休を取る場合</div>
    <div class="tbwrap"><table class="tb" style="min-width:0"><thead><tr>
      <th>月給(額面)</th><th>3歳までの合計</th>
    </tr></thead><tbody>{body}</tbody></table></div>
    <div class="d" style="margin-top:10px">内訳は、月給25万円の場合で
    出産育児一時金50万円＋妊婦のための支援給付10万円＋出産手当金{_man(_shussan_teate(250000))}万円
    ＋育児休業給付金{_man(_ikukyu(250000))}万円＋児童手当の0〜2歳分54万円です。
    出産手当金と育児休業給付金だけが月給で変わり、あとの3つは誰でも同じ額です。</div>
  </div>

  <div class="card" style="cursor:default">
    <div class="t">扶養内のパート・自営業・専業主婦(夫)の場合</div>
    <div class="amount">約{_man(sub)}万円</div>
    <div class="d">出産育児一時金50万円＋妊婦のための支援給付10万円＋児童手当の0〜2歳分54万円。
    出産手当金と育児休業給付金は、雇用保険や健康保険に入って働いている人の制度なので入りません。</div>
  </div>

  <div class="note">📌 目安です。出産手当金と育児休業給付金は、月給そのものではなく
  標準報酬月額や休業開始時賃金日額で計算するため、実際の額は数万円ずれます。
  育休を1歳より早く切り上げれば減り、保育園に入れずに延長すれば増えます。
  産休・育休中は社会保険料が免除されるので、手取りで見るとこの表より有利になります。</div>
"""


def build_pref(pref, meds, tks, id_of, progs=()):
    """都道府県ページ。

    GSCの実測(2026-09-21・直近28日)で「新潟 出産 助成金 いくら」「宮崎 出産 助成金 いくら」
    のような<都道府県>+出産+いくら が19県で210表示・クリック0だった。県単位のページが
    1つも無く、市区町村ページが代わりに出て内容がずれている。
    答えるべきことは2つで、どちらもいま持っているデータで書ける。
      ①出産でもらえる額は全国共通(一時金50万円ほか) → national_block
      ②県内で変わるのは医療費助成と保育園 → 県内の集計と順位
    市区町村ページ1,013件へのハブにもなる。
    """
    n = len(meds)
    order = sorted(meds, key=lambda m: (-m["rank_out"], m["limit_out"], m["copay_out"]))
    free = [m for m in meds if not m["limit_out"] and not m["copay_out"]]
    ages = {}
    for m in meds:
        ages[m["age_out"]] = ages.get(m["age_out"], 0) + 1
    top_age, top_age_n = max(ages.items(), key=lambda kv: kv[1])
    apply_sum = sum(t.get("apply") or 0 for t in tks)
    wait_sum = sum(t.get("wait") or 0 for t in tks)
    waits = sorted([t for t in tks if (t.get("wait") or 0) > 0],
                   key=lambda t: -(t.get("wait") or 0))

    # タイトルは検索語(出産・いくら)を残す。32文字を超えたら「はいくら」から削る。
    for cand in (f"{pref}の出産でもらえるお金はいくら｜{n}市区町村を比較",
                 f"{pref}の出産でもらえるお金｜{n}市区町村を比較",
                 f"{pref}の出産・子育ての給付金"):
        title = cand
        if len(title) <= 32:
            break
    emp = _man(ICHIJIKIN + NINPU_KYUFU + _shussan_teate(250000)
                + _ikukyu(250000) + JIDO_0_2)
    sub_total = _man(ICHIJIKIN + NINPU_KYUFU + JIDO_0_2)
    desc = (f"{pref}で出産してもらえるお金は3歳までに約{emp}万円、"
            f"扶養内なら約{sub_total}万円が目安です。"
            f"{pref}で変わるのは子ども医療費で、{n}市区町村のうち{top_age}までが{top_age_n}件、"
            f"所得制限も自己負担もないのが{len(free)}件。"
            f"保育所の申込{apply_sum:,}人・待機児童{wait_sum}人。")

    parts = [head(title, desc, f"/{urllib.parse.quote(pref_id(pref))}.html",
                  crumbs=[("ホーム", "/"), ("地域で調べる", "/chiiki.html"),
                          (pref, f"/{urllib.parse.quote(pref_id(pref))}.html")])]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  {crumb_nav([("ホーム", "./index.html"), ("地域で調べる", "./chiiki.html"), (pref, None)])}
  <h1 style="font-size:1.4rem;margin:.2em 0">{html.escape(pref)}で出産・子育てでもらえるお金</h1>
  <p>{html.escape(pref)}で出産したときに受け取れるお金は、大きく2つに分かれます。
  <strong>全国どこでも同じ額のもの</strong>と、<strong>市区町村ごとに違うもの</strong>です。
  金額がいくらになるかは、ほとんどが前者で決まります。</p>""")

    parts.append(total_block(pref))

    if progs:
        parts.append(national_block(pref, progs))

    parts.append(f"""
  <div class="sec-title">🏥 {html.escape(pref)}で変わるのは子ども医療費助成</div>
  <p style="font-size:.92rem;color:var(--sub)">子どもの医療費をどこまで助成するかは、
  国ではなく市区町村が決めています。{html.escape(pref)}の{n}市区町村を集計しました。</p>
  <div class="amount">通院は{html.escape(top_age)}までが{top_age_n}／{n}市区町村</div>
  <div style="margin:8px 0">
    <span class="pill p-good">所得制限も自己負担もなし {len(free)}件</span>
    <span class="pill p-warn">どちらかあり {n - len(free)}件</span>
  </div>""")

    # 「手厚い順」に1件ずつ並べると、県内が全部同条件のとき(香川17/17など)に
    # まったく同じ行が並んで意味を持たない。条件ごとにまとめて、何件がどの条件かを見せる。
    groups = {}
    for m in order:
        groups.setdefault((m["age_out"], m["limit_out"], m["copay_out"]), []).append(m)
    if len(groups) == 1:
        age, lim, cop = next(iter(groups))
        parts.append(f'<p>{html.escape(pref)}は、{n}市区町村すべてが同じ条件です。'
                     f'通院{html.escape(age)}まで・'
                     f'{"所得制限あり" if lim else "所得制限なし"}・'
                     f'{"自己負担あり" if cop else "自己負担なし"}。'
                     f'県内で引っ越しても、子ども医療費助成の条件は変わりません。</p>')
    else:
        parts.append('<div class="ngrp">条件ごとの内訳（手厚い順）</div>')
        for (age, lim, cop), g in groups.items():
            cond = (f'通院{age}まで／{"所得制限あり" if lim else "所得制限なし"}・'
                    f'{"自己負担あり" if cop else "自己負担なし"}')
            names = []
            for m in sorted(g, key=lambda m: m["city"])[:12]:
                cid = id_of.get(city_key(m["pref"], m["city"]))
                names.append(f'<a href="./{urllib.parse.quote(cid)}.html">{html.escape(m["city"])}</a>'
                             if cid else html.escape(m["city"]))
            if len(g) > 12:
                names.append(f'ほか{len(g) - 12}件')
            parts.append(f'<div class="nrow" style="display:block">'
                         f'<div class="nname">{html.escape(cond)}（{len(g)}市区町村）</div>'
                         f'<div class="nnote" style="line-height:2">{"　".join(names)}</div></div>')
    parts.append('<p style="font-size:.86rem;color:var(--sub)">'
                 '助成の対象や申請方法は市区町村によって細かく異なります。'
                 'お住まいの市区町村の公式ページでもご確認ください。</p>')

    if tks:
        parts.append(f"""
  <div class="sec-title">🍼 {html.escape(pref)}の保育園</div>
  <div class="amount">待機児童 {wait_sum}人（申込 {apply_sum:,}人）</div>""")
        if waits:
            parts.append(f'<div class="ngrp">待機児童が多い市区町村</div>')
            for t in waits[:5]:
                cid = id_of.get(city_key(t["pref"], t["city"]))
                note = f'待機児童 {t["wait"]}人／申込 {(t.get("apply") or 0):,}人'
                if cid:
                    parts.append(f'<a class="nrow" href="./{urllib.parse.quote(cid)}.html">'
                                 f'<span class="nname">{html.escape(t["city"])}</span>'
                                 f'<span class="nnote">{html.escape(note)}</span></a>')
                else:
                    parts.append(f'<div class="nrow"><span class="nname">{html.escape(t["city"])}</span>'
                                 f'<span class="nnote">{html.escape(note)}</span></div>')
        else:
            parts.append('<p style="font-size:.9rem;color:var(--sub)">'
                         '直近の調査では、県内で待機児童は確認されていません。'
                         '年度途中の入園は別なので、市区町村の窓口でご確認ください。</p>')

    linked = [(m["city"], id_of.get(city_key(m["pref"], m["city"]))) for m in
              sorted(meds, key=lambda m: m["city"])]
    linked = [(c, i) for c, i in linked if i]
    if linked:
        parts.append(f'<div class="sec-title">🗾 {html.escape(pref)}の市区町村から調べる</div>'
                     '<p style="line-height:2.2">')
        for city, cid in linked:
            parts.append(f'<a href="./{urllib.parse.quote(cid)}.html" '
                         f'style="display:inline-block;margin:0 8px 4px 0">{html.escape(city)}</a>')
        parts.append("</p>")

    parts.append(f"""
  <div class="note">📌 このページは、こども家庭庁が公表している全国データ({pref}の{n}市区町村)を
  集計して作成しています。市区町村が独自に出している出産祝い金などは含まれていません。</div>
  <div class="localnote">
    <strong>自分が受け取れるものを確かめる</strong><br>
    金額は年齢・働き方・世帯の状況で変わります。<br>
    <a href="./shindan.html">▶ 受け取れる制度を30秒で確認する</a>
  </div>
  <a class="offbtn" href="{GSEARCH + urllib.parse.quote(pref + ' 子育て 支援 公式')}" target="_blank" rel="noopener">🔗 {html.escape(pref)}の子育て支援ページ(公式)</a>
""")
    parts.append(related_card(None, [1]))
    parts.append("</div>")
    parts.append(footer())
    return "".join(parts)


def build_city_index(cities, iry_map, taiki_map, rank_map, group_pref, page_id, title, lead):
    """同じ都道府県の自治体を横並びで比較できる一覧。引っ越し検討に直結する。"""
    rows = [c for c in cities if c["pref"] == group_pref]
    if not rows:
        return None
    parts = [head(f"{title}｜{SITE_NAME}", lead[:100], f"/{page_id}.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="./chiiki.html">← 地域で調べる</a>
  <h1 style="font-size:1.4rem;margin:.2em 0">{html.escape(title)}</h1>
  <p>{html.escape(lead)}</p>
  <div style="overflow-x:auto">
  <table class="rank"><tr><th>自治体</th><th>医療費(通院)</th><th style="text-align:right">待機児童</th><th style="text-align:right">独自制度</th></tr>""")
    for c in sorted(rows, key=lambda x: x["city"]):
        k = city_key(c["pref"], c["city"])
        med = iry_map.get(k)
        tk = taiki_map.get(k)
        own = sum(1 for p in c["programs"] if "独自" in p.get("tag", ""))
        own_txt = str(own) if own else ("なし" if c.get("checked_own") else "—")
        parts.append(
            f'<tr><td><a href="./{c["id"]}.html">{html.escape(c["city"])}</a></td>'
            f'<td>{html.escape(med["age_out"]) if med else "—"}</td>'
            f'<td style="text-align:right">{(str(tk["wait"]) + "人") if tk else "—"}</td>'
            f'<td style="text-align:right">{own_txt}</td></tr>')
    parts.append("""</table></div>
  <div class="note">「独自制度」は、当サイトが公式サイトなどで確認できた<strong>その自治体独自の支援</strong>の件数です。
  「なし」は調べたうえで独自の大きな現金給付が確認できなかったという意味で、支援が何もないわけではありません
  (産後ケアや一時預かりなどのサービスは各区で実施されています)。<br>
  なお各区が「出産応援ギフト」などの名前で案内している10万円分のギフトは、
  <strong>国の給付に東京都が上乗せしたもの</strong>で、23区共通です。区独自の制度と混同されやすいので注意してください。</div>
</div>""")
    parts.append(footer())
    return "".join(parts)


def build_link(data):
    """Instagramのプロフィールに貼る着地ページ。ボタンを大きく、1タップで目的地へ。
    リールごとに誘導先が変わっても、プロフィールのリンクはここに固定しておける。
    検索に出す必要はないので noindex。サイトマップにも入れない。"""
    arts = (data.get("_articles") or [])[-3:][::-1]
    btns = [
        ("📊", "年収の壁シミュレーター",
         "年収と都道府県を入れると、社会保険料・所得税・住民税がいくら引かれるか出ます",
         "./kabe.html?from=ig"),
        ("✅", "もらえる給付金しんだん",
         "あてはまるものを選ぶだけ。受け取れる可能性のある制度が30秒で分かります",
         "./shindan.html?from=ig"),
        ("🗾", "お住まいの地域を調べる",
         "子ども医療費が何歳まで無料か、保育園の待機児童は何人か。市区町村ごとに",
         "./chiiki.html?from=ig"),
        ("💰", "金額の早見表",
         "出産・育児・教育でもらえるお金を、金額と申請先で一覧にしています",
         "./ichiran.html?from=ig"),
    ]
    parts = [head(f"リンクまとめ｜{SITE_NAME}",
                  "こそだて給付ナビの主なページへのリンクです。年収の壁シミュレーター、"
                  "もらえる給付金しんだん、地域ごとの子育て支援を確認できます。",
                  "/link.html", robots="noindex,follow")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html?from=ig">{html.escape(SITE_NAME)}</a>
<div class="tag">国と自治体の子育て支援を、一次情報で確認できるサイトです</div></div></header>
<div class="wrap body">
  <p style="text-align:center;color:var(--sub);font-size:.92rem;margin:16px 0 4px">
  Instagramから来てくださった方へ。よく見られているページです。</p>""")
    for em, t, d, href in btns:
        parts.append(f"""<a class="card" href="{href}" style="display:block">
  <div class="t">{em} {html.escape(t)}</div>
  <div class="d" style="margin-top:4px">{html.escape(d)} →</div>
</a>""")
    if arts:
        parts.append('<div class="sec-title">新しい記事</div>')
        for a in arts:
            parts.append(f"""<a class="card" href="./{a['id']}.html?from=ig" style="display:block">
  <div class="t">{a.get('emoji','')} {html.escape(a['title'])}</div>
  <div class="d" style="margin-top:4px">{html.escape(a['desc'][:70])}… →</div>
</a>""")
    parts.append("""
  <a class="cta" href="./index.html?from=ig" style="display:block;text-align:center">サイトのトップを見る →</a>
  <div class="note">金額や条件は制度改正で変わります。各ページに出典(こども家庭庁・厚生労働省・国税庁など)を
  載せていますので、手続きの前に公式ページとお住まいの市区町村でご確認ください。</div>
</div>""")
    parts.append(footer())
    return "".join(parts)


def build_policy():
    """プライバシーポリシー・免責事項。GA4のCookie利用とアフィリエイト表記のために必要。"""
    parts = [head(f"プライバシーポリシー・免責事項｜{SITE_NAME}",
                  f"{SITE_NAME}のプライバシーポリシーおよび免責事項です。", "/policy.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="./index.html">← ホーム</a>
  <h1 style="font-size:1.3rem">プライバシーポリシー・免責事項</h1>

  <div class="sec-title">当サイトについて</div>
  <p>{html.escape(SITE_NAME)}(以下「当サイト」)は、子育て世帯が利用できる国や自治体の支援制度について、
  公的機関が公表している情報をもとに、わかりやすく整理して提供する情報サイトです。</p>

  <div class="sec-title">アクセス解析ツールについて</div>
  <p>当サイトでは、サイトの利用状況を把握するためにGoogleアナリティクス(Google LLC提供)を利用しています。
  Googleアナリティクスはトラフィックデータの収集のためにCookieを使用しますが、
  このデータは匿名で収集されており、個人を特定するものではありません。</p>
  <p>この機能はブラウザの設定でCookieを無効にすることで収集を拒否できます。
  詳しくは<a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">Googleのポリシーと規約</a>をご確認ください。</p>

  <div class="sec-title">広告について</div>
  <p>当サイトでは、第三者配信のアフィリエイトプログラムを利用しています。
  これにより、広告主から支払われる成果報酬を得る場合があります。
  当該ページには、その旨を「本ページはプロモーションを含みます」等の表記で明示しています。</p>
  <p>アフィリエイトプログラムにおいて、広告配信事業者がCookieを使用して
  利用者の当サイトへの過去のアクセス情報に基づいて広告を配信することがあります。</p>

  <div class="sec-title">免責事項</div>
  <p>当サイトに掲載する情報は、公的機関の公表資料をもとに、可能な限り正確を期して作成しています。
  ただし、制度の内容・金額・対象条件は法改正や年度の切り替え、お住まいの自治体によって異なり、
  また変更される場合があります。</p>
  <p><strong>当サイトの情報は制度の概要をつかむための参考情報であり、
  申請の可否や受給額を保証するものではありません。</strong>
  実際の申請にあたっては、必ず各制度の公式ページおよびお住まいの市区町村の窓口で
  最新かつ正確な情報をご確認ください。</p>
  <p>当サイトの情報を利用したことにより生じたいかなる損害についても、当サイトは責任を負いかねます。
  また、当サイトは特定の金融商品・サービスの購入や申込みを勧誘するものではなく、
  投資助言・税務相談・法律相談を行うものではありません。</p>

  <div class="sec-title">著作権について</div>
  <p>当サイトが引用・参照する公的機関の公表資料の著作権は、各機関に帰属します。
  当サイトは各情報の出典を明示し、公式ページへのリンクを掲載しています。</p>

  <div class="sec-title">リンクについて</div>
  <p>当サイトは原則リンクフリーです。リンクを行う場合の許可・連絡は不要です。</p>

  <div class="sec-title">運営者情報</div>
  <dl>
    <dt>サイト名</dt><dd>{html.escape(SITE_NAME)}</dd>
    <dt>URL</dt><dd>{BASE_URL}</dd>
    <dt>運営者</dt><dd>{html.escape(OPERATOR_NAME)}</dd>
    <dt>お問い合わせ</dt><dd>下記のフォームよりご連絡ください。掲載内容の誤りのご指摘も歓迎しています。</dd>
  </dl>
  <a class="offbtn" href="{html.escape(CONTACT_FORM)}" target="_blank" rel="noopener">✉️ お問い合わせフォーム</a>

  <p style="font-size:.78rem;color:#a99;margin-top:20px">制定日: 2026年7月25日</p>
</div>""")
    parts.append(footer())
    return "".join(parts)


def build_city_auto_index(rows):
    """自動生成した自治体ページの一覧。都道府県ごとにまとめる。
    孤立ページにするとGoogleにも人にも辿り着けないので、必ずここから繋ぐ。

    rows は (都道府県, 市区町村, ページid)。以前はidの文字列から県名を切り出していたが、
    「栃木県宇都宮市」を先頭の「都」で切って「栃木県宇都」と誤認していた(京都市・宮崎県都城市も同様)。
    県名はデータ側が知っているので、推測せずそのまま受け取る。"""
    byp = {}
    for pref, city, cid in rows:
        byp.setdefault(pref, []).append((cid, city))
    parts = [head(f"市区町村から探す｜{SITE_NAME}",
                  "子ども医療費助成が何歳までか、保育園の待機児童が何人かを、市区町村ごとにまとめています。",
                  "/chiiki-list.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="./chiiki.html">← 地域で調べる</a>
  <h1 style="font-size:1.35rem;margin:.2em 0">市区町村から探す</h1>
  <p>子ども医療費助成が何歳までか、保育園の待機児童が何人か、県内で何番目に手厚いかを
  市区町村ごとにまとめています。まずは規模の大きい市区町村から掲載しています。</p>""")
    for pref in sorted(byp):
        parts.append(f'<div class="sec-title">'
                     f'<a href="./{urllib.parse.quote(pref_id(pref))}.html">{html.escape(pref)}</a>'
                     f'</div><p style="line-height:2.2">')
        for cid, city in sorted(byp[pref], key=lambda x: x[1]):
            parts.append(f'<a href="./{urllib.parse.quote(cid)}.html" '
                         f'style="display:inline-block;margin:0 8px 4px 0">{html.escape(city)}</a>')
        parts.append("</p>")
    parts.append('<div class="note">掲載のない市区町村は、'
                 '<a href="./chiiki.html">地域で調べる</a>から検索できます。</div>')
    parts.append("</div>" + footer())
    return "".join(parts)


def build_kabe():
    """「年収の壁」試算ツール。スライダーを動かすと世帯の手取りが追従する。
    しきい値は国税庁・厚労省の一次情報から取った確定値のみを使う(下のTHRESHOLDS)。
    社会保険料率と税率は概算なので、画面上で「目安」と明示すること。"""
    parts = [head(f"年収の壁シミュレーター｜{SITE_NAME}",
                  "妻(配偶者)の年収をスライダーで動かすと、世帯の手取りがどう変わるかがその場で分かります。"
                  "136万・130万・178万の壁を国税庁と厚生労働省の資料にもとづいて整理しました。",
                  "/kabe.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="./index.html">← ホーム</a>
  <div class="pr">※本ページはプロモーションを含みます</div>
  <h1 style="font-size:1.35rem;margin:.2em 0">年収の壁シミュレーター</h1>
  <p>2025年(令和7年)の税制改正で「103万円の壁」はなくなりました。いまの壁がどこにあるのか、
  スライダーを動かして確かめてください。<strong>世帯の手取り</strong>がその場で計算されます。</p>

  <div class="card" style="cursor:default">
    <label style="display:block;font-weight:700;margin-bottom:6px">パートで働く方の年収
      <span id="kIncome" style="color:#F4643B;font-size:1.3rem">1,000,000</span> 円</label>
    <input id="kSlider" type="range" min="0" max="2500000" step="10000" value="1000000"
           style="width:100%;accent-color:#FF8A65;height:28px">
    <div style="display:flex;justify-content:space-between;font-size:.75rem;color:#6B6B76">
      <span>0円</span><span>250万円</span></div>

    <label style="display:block;font-weight:700;margin:16px 0 6px">配偶者(働いている側)の年収
      <span id="kHIncome" style="color:#2F8A80;font-size:1.15rem">5,000,000</span> 円</label>
    <input id="kHSlider" type="range" min="1000000" max="14000000" step="100000" value="5000000"
           style="width:100%;accent-color:#4DB6AC;height:24px">

    <div style="margin-top:14px;font-size:.9rem">
      <label style="display:block;margin-bottom:4px"><input type="checkbox" id="kBig" checked> 勤務先の従業員が50人超</label>
      <label style="display:block;margin-bottom:4px"><input type="checkbox" id="kHours" checked> 週20時間以上働く</label>
      <label style="display:block"><input type="checkbox" id="kStudent"> 学生である</label>
      <label style="display:block;margin:10px 0 4px;font-weight:700">お住まいの都道府県
        <select id="kPref" style="font-size:1rem;padding:4px 6px;border-radius:8px;border:1px solid #E2D8CE"><option value="北海道">北海道 10.28%</option><option value="青森県">青森県 9.85%</option><option value="岩手県">岩手県 9.51%</option><option value="宮城県">宮城県 10.1%</option><option value="秋田県">秋田県 10.01%</option><option value="山形県">山形県 9.75%</option><option value="福島県">福島県 9.5%</option><option value="茨城県">茨城県 9.52%</option><option value="栃木県">栃木県 9.82%</option><option value="群馬県">群馬県 9.68%</option><option value="埼玉県">埼玉県 9.67%</option><option value="千葉県">千葉県 9.73%</option><option value="東京都" selected>東京都 9.85%</option><option value="神奈川県">神奈川県 9.92%</option><option value="新潟県">新潟県 9.21%</option><option value="富山県">富山県 9.59%</option><option value="石川県">石川県 9.7%</option><option value="福井県">福井県 9.71%</option><option value="山梨県">山梨県 9.55%</option><option value="長野県">長野県 9.63%</option><option value="岐阜県">岐阜県 9.8%</option><option value="静岡県">静岡県 9.61%</option><option value="愛知県">愛知県 9.93%</option><option value="三重県">三重県 9.77%</option><option value="滋賀県">滋賀県 9.88%</option><option value="京都府">京都府 9.89%</option><option value="大阪府">大阪府 10.13%</option><option value="兵庫県">兵庫県 10.12%</option><option value="奈良県">奈良県 9.91%</option><option value="和歌山県">和歌山県 10.06%</option><option value="鳥取県">鳥取県 9.86%</option><option value="島根県">島根県 9.94%</option><option value="岡山県">岡山県 10.05%</option><option value="広島県">広島県 9.78%</option><option value="山口県">山口県 10.15%</option><option value="徳島県">徳島県 10.24%</option><option value="香川県">香川県 10.02%</option><option value="愛媛県">愛媛県 9.98%</option><option value="高知県">高知県 10.05%</option><option value="福岡県">福岡県 10.11%</option><option value="佐賀県">佐賀県 10.55%</option><option value="長崎県">長崎県 10.06%</option><option value="熊本県">熊本県 10.08%</option><option value="大分県">大分県 10.08%</option><option value="宮崎県">宮崎県 9.77%</option><option value="鹿児島県">鹿児島県 10.13%</option><option value="沖縄県">沖縄県 9.44%</option></select></label>
      <div style="color:#6B6B76;font-size:.8rem;margin-bottom:6px">健康保険料率は都道府県で違います(協会けんぽ・令和8年度)。</div>
      <label style="display:block;margin-bottom:4px"><input type="checkbox" id="kAge40"> 40歳以上（介護保険料がかかる）</label>
      <div style="color:#6B6B76;font-size:.8rem;margin-top:8px;line-height:1.6">
        上の3つは<strong>勤務先の社会保険に入るかどうか</strong>を決める条件です。
        <strong>2026年10月1日に「月額賃金8.8万円以上」の条件が撤廃されました</strong>。
        「従業員50人超」と「週20時間以上」の両方にあてはまり、学生でなければ、
        <strong>年収に関係なく加入します（106万円の壁はなくなりました）</strong>。
        どちらか一方でも外れる場合は、配偶者の扶養から外れる130万円が分かれ目になります。
      </div>
    </div>

    <div id="kQuick" style="margin-top:14px;padding:12px;border-radius:10px;background:#FFF5EF;
         line-height:1.8;font-size:.95rem"></div>
    <div style="color:#6B6B76;font-size:.8rem;margin-top:8px;line-height:1.6">
      グラフの縦軸は<strong>世帯の手取り合計</strong>です。ふたりぶんの収入から、
      社会保険料・所得税・住民税を引いた目安を出しています。
      相手の年収を動かすと世帯の水準ごと上下し、働く側の年収を動かすと軸は固定されたまま線が動きます。
    </div>
  </div>

  <canvas id="kChart" width="720" height="380"
          style="width:100%;height:auto;background:#FFFDF9;border-radius:12px;margin:10px 0"></canvas>

  <div id="kVerdict"></div>

  <div class="sec-title">いまの壁の一覧</div>
  <ul class="tips">
    <li><strong>136万円</strong> … 「配偶者控除」から「配偶者特別控除」に切り替わります。<strong>ただし控除額は満額のまま引き継がれるので、ここで手取りが減ることはありません</strong></li>
    <li><strong>178万円</strong> … 本人に所得税がかかり始め、<strong>配偶者特別控除もここから段階的に減り始めます</strong>。実質的な分かれ目はこちら</li>
    <li><strong>130万円</strong> … 配偶者の健康保険の扶養から外れます(週20時間未満、従業員50人以下の勤務先などの場合)</li>
    <li><strong>106万円</strong> … <strong>2026年10月1日になくなりました</strong>。月額賃金8.8万円以上という条件が撤廃されたためです</li>
    <li><strong>207万円</strong> … 配偶者特別控除もここで終わります</li>
  </ul>

  <div class="note">📌 <strong>103万円の壁は、もうありません。</strong>
  さらに<strong>令和8年分から金額が動きました</strong>。基礎控除が最大95万円から104万円に、
  給与所得控除の最低保障が65万円から74万円に引き上げられたためです(令和8年12月1日施行・令和8年分から適用)。
  扶養に入れるかどうかの線は123万円から<strong>136万円</strong>に、
  本人に所得税がかかり始める線は160万円から<strong>178万円</strong>に移りました。
  このページの計算はすべて令和8年分の金額で行っています。</div>

  <div class="sec-title">106万円の壁は、2026年10月になくなりました</div>
  <p>社会保険の加入要件だった<strong>月額賃金8.8万円以上という条件が、2026年(令和8年)10月1日に撤廃</strong>されました。
  最低賃金が上がり、週20時間働けばほとんどの地域でこの額を超えるようになったためです。
  いまの加入要件は<strong>週20時間以上・従業員51人以上・学生でない・2か月を超える雇用の見込み</strong>の4つです。
  勤務先の規模の条件も、これから段階的に下がります。</p>
  <ul class="tips">
    <li>2027年10月 … 従業員36人以上</li>
    <li>2029年10月 … 従業員21人以上</li>
    <li>2032年10月 … 従業員11人以上</li>
    <li>2035年10月 … 従業員10人以下も対象に</li>
  </ul>
  <div class="note">📌 つまり、いま社会保険に入るかどうかは<strong>働く時間と勤務先の規模</strong>で決まります。
  年収の額では決まりません。いま50人以下の職場で働いている方も、いずれ対象になります。
  なお、配偶者の扶養に残れるかどうかの130万円は、健康保険の被扶養者の基準なので残ります。</div>

  <div class="sec-title">この試算の前提</div>
  <ul class="mis">
    <li>健康保険料は<strong>協会けんぽの令和8年度の都道府県別料率</strong>で計算しています(子ども・子育て支援金0.23%を含み、労使折半の本人分)。勤務先が健康保険組合の場合は料率が変わります</li>
    <li>厚生年金は18.300%、雇用保険は令和8年度の労働者負担5/1000(一般の事業)、介護保険は40〜64歳の方に1.62%で計算しています</li>
    <li>保険料は本来<strong>標準報酬月額の等級</strong>にあてはめて決まります。ここでは月収をそのまま使っているので、実際とは数百円程度ずれます</li>
    <li>住民税は所得割10%＋均等割5,000円＋森林環境税1,000円で計算しています。<strong>非課税になる基準は自治体(級地)で違い</strong>、給与収入110万円前後が目安です。名古屋市のように税率が違う市や、均等割に上乗せのある県もあります</li>
    <li>所得税は超過累進税率＋復興特別所得税2.1%で、社会保険料控除と基礎控除を反映しています</li>
    <li>配偶者特別控除は配偶者の収入に応じて段階的に減りますが、ここでは簡略化しています</li>
    <li>勤務先の家族手当・扶養手当が年収で決まる場合は、別途その影響があります</li>
  </ul>

  <div class="note">この試算は一般的な制度の説明であり、個別の税務相談ではありません。
  正確な金額は勤務先・お住まいの市区町村・税務署にご確認ください。</div>

  <div class="sec-title">出典</div>
  <ul class="tips">
    <li><a href="https://www.nta.go.jp/users/gensen/2025kiso/index.htm" target="_blank" rel="noopener">国税庁 令和7年度税制改正による所得税の基礎控除の見直し等について</a></li>
    <li><a href="https://www.mhlw.go.jp/stf/taiou_001_00002.html" target="_blank" rel="noopener">厚生労働省「年収の壁」への対応</a></li>
    <li><a href="https://www.kyoukaikenpo.or.jp/about/business/insurance_rate/rate_prefectures/r08/index.html" target="_blank" rel="noopener">全国健康保険協会 令和8年度の都道府県毎の保険料率</a></li>
    <li><a href="https://www.nenkin.go.jp/service/kounen/hokenryo/hoken/20120827.html" target="_blank" rel="noopener">日本年金機構 厚生年金保険の保険料</a></li>
    <li><a href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/roudoukijun/hoken/hokenryouritsu/index.html" target="_blank" rel="noopener">厚生労働省 雇用保険料率について</a></li>
  </ul>

  <div class="sec-title">ここから先は、計算では出せません</div>
  <p>このシミュレーターで分かるのは、壁をどこで超えるかと手取りの目安までです。
  実際には、社会保険をどちらの扶養に入れるか、保険を見直すべきか、教育資金をどう準備するか——
  といった条件が絡み合います。<strong>そこは計算式ではなく、個別に見てもらうしかない領域です。</strong></p>

  <div class="card" style="cursor:default">
    <div class="t">お金の専門家(FP)に無料で相談する</div>
    <div class="d" style="margin:6px 0 10px">全国約3,000名のFPから紹介を受けられるサービスです。
    訪問でもオンラインでも相談でき、何度でも無料。担当者が合わなければ変更も無料でできます。</div>
    <ul class="mis" style="margin:0">
      <li>次に当てはまる方は対象外です: 世帯年収100万円以下 / 20歳未満 / 無職・学生 / 海外在住</li>
      <li>生命保険に関する相談が前提です。損害保険だけの相談は対象外です</li>
      <li>相談は無料ですが、面談の時間は必要です。数分で終わる形だけの面談はできません</li>
    </ul>
    <div class="note">📌 当サイトは特定の保険や事業者をすすめる立場にありません。
    自分で判断しきれないときの選択肢のひとつとしてご覧ください。</div>
    <a class="offbtn" href="https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=3776805&pid=892679912"
       target="_blank" rel="noopener sponsored nofollow"><img
       src="https://ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3776805&pid=892679912"
       height="1" width="1" border="0" alt="">FPの無料相談について見る</a>
  </div>

  <div class="sec-title">もっとくわしく</div>
  <a class="card" href="./nenmatsu-chosei.html">
    <div class="t">📋 年末調整、子育て世帯が書き忘れるところ</div>
    <div class="d">16歳未満の子どもは扶養控除の対象外ですが、住民税の欄には記載が必要です →</div>
  </a>
  <a class="card" href="./nenshu-kabe.html">
    <div class="t">📊 106万円の壁は2026年10月になくなりました</div>
    <div class="d">なぜ壁が動いたのか、配偶者控除と配偶者特別控除の関係を、国税庁と厚生労働省の資料にもとづいて解説しています →</div>
  </a>

  <a class="cta" href="./shindan.html" style="display:block;text-align:center">もらえる給付金も調べる →</a>
</div>
<script>
(function(){{
  var S=document.getElementById('kSlider'), L=document.getElementById('kIncome'),
      V=document.getElementById('kVerdict'), C=document.getElementById('kChart'),
      B=document.getElementById('kBig'), H=document.getElementById('kHours'),
      ST=document.getElementById('kStudent'),
      HS=document.getElementById('kHSlider'), HL=document.getElementById('kHIncome'),
      Q=document.getElementById('kQuick');
  var yen=function(n){{return Math.round(n).toLocaleString('ja-JP');}};

  // 社会保険に入るかどうか(厚労省の要件)
  // 2026年10月1日に賃金要件(月8.8万円)が撤廃され、106万円の壁は無くなった。
  // 週20時間以上・従業員51人以上・学生でない、を満たせば年収に関係なく加入する。
  // 満たさない場合は、配偶者の健康保険の扶養から外れる130万円が分かれ目。
  function insured(inc){{
    if(ST.checked) return false;                        // 学生は対象外
    if(B.checked && H.checked) return true;             // 勤務先の社会保険に加入
    return inc>=1300000;                                // 扶養から外れる(130万円)
  }}
  // 配偶者(働いている側)の合計所得ざっくり。給与所得控除を引いた額
  function partnerIncome(h){{
    var ded = h<=2200000 ? 740000
            : h<=3600000 ? h*0.3+80000
            : h<=6600000 ? h*0.2+440000
            : h<=8500000 ? h*0.1+1100000 : 1950000;
    return Math.max(0, h-ded);
  }}
  // 【国税庁 No.1195 の表(令和7年分以後)をそのまま持つ】控除は2つの軸で決まる。
  //  ・配偶者控除か配偶者特別控除かの「区分」は、働く側の合計所得(58万円以下かどうか)で決まる
  //  ・控除額は 働く側の所得=行 / 相手の所得=列 の組み合わせで決まる
  //  相手の合計所得が1,000万円を超えると、どちらの控除も使えない。
  var SPOUSE_TABLE = [
    [ 950000, [380000,260000,130000]],
    [1000000, [360000,240000,120000]],
    [1050000, [310000,210000,110000]],
    [1100000, [260000,180000, 90000]],
    [1150000, [210000,140000, 70000]],
    [1200000, [160000,110000, 60000]],
    [1250000, [110000, 80000, 40000]],
    [1300000, [ 60000, 40000, 20000]],
    [1330000, [ 30000, 20000, 10000]]
  ];
  function spouseAllowance(wInc, h){{
    var a = partnerIncome(wInc);        // 働く側の合計所得
    var b = partnerIncome(h);           // 相手の合計所得
    if(b>10000000) return {{amt:0, kind:'対象外'}};
    var col = b>9500000 ? 2 : b>9000000 ? 1 : 0;
    if(a<=620000) return {{amt:[380000,260000,130000][col], kind:'配偶者控除'}};
    for(var i=0;i<SPOUSE_TABLE.length;i++){{
      if(a<=SPOUSE_TABLE[i][0]) return {{amt:SPOUSE_TABLE[i][1][col], kind:'配偶者特別控除'}};
    }}
    return {{amt:0, kind:'控除なし'}};
  }}
  function spouseDeduction(h){{ return spouseAllowance(0,h).amt; }}
  // 控除を失ったときの増税額は相手の税率で決まる(所得税+住民税10%の概算)
  function partnerRate(h){{
    var a = partnerIncome(h);
    var it = a<=1950000 ? 0.05 : a<=3300000 ? 0.10 : a<=6950000 ? 0.20
           : a<=9000000 ? 0.23 : a<=18000000 ? 0.33 : 0.40;
    return it + 0.10;
  }}
  // 満額からいくら減ったか。表が5万円刻みなので、グラフは階段状になる。
  function lostDeduction(inc, h){{
    return spouseDeduction(h) - spouseAllowance(inc,h).amt;
  }}
  // 基礎控除(令和8年分。合計所得で変わる)
  // 本則62万円に、租税特別措置法の加算(489万円以下は42万、655万円以下は5万)が乗る
  function basicDed(a){{
    return a<=4890000 ? 1040000 : a<=6550000 ? 670000
         : a<=23500000 ? 620000 : 0;
  }}
  // 所得税(超過累進)。課税所得から求める
  function incomeTax(t){{
    if(t<=0) return 0;
    if(t<=1950000)  return t*0.05;
    if(t<=3300000)  return t*0.10 - 97500;
    if(t<=6950000)  return t*0.20 - 427500;
    if(t<=9000000)  return t*0.23 - 636000;
    if(t<=18000000) return t*0.33 - 1536000;
    if(t<=40000000) return t*0.40 - 2796000;
    return t*0.45 - 4796000;
  }}
  // ---- 保険料率(一次情報) --------------------------------------------------
  // 健康保険: 協会けんぽ 令和8年度の都道府県別料率 + 子ども・子育て支援金0.23%。労使折半。
  // 介護保険: 全国一律1.62%(40〜64歳)。厚生年金: 18.300%。雇用保険: 労働者負担5/1000。
  var PREF_RATE = {{"北海道":10.28,"青森県":9.85,"岩手県":9.51,"宮城県":10.1,"秋田県":10.01,"山形県":9.75,"福島県":9.5,"茨城県":9.52,"栃木県":9.82,"群馬県":9.68,"埼玉県":9.67,"千葉県":9.73,"東京都":9.85,"神奈川県":9.92,"新潟県":9.21,"富山県":9.59,"石川県":9.7,"福井県":9.71,"山梨県":9.55,"長野県":9.63,"岐阜県":9.8,"静岡県":9.61,"愛知県":9.93,"三重県":9.77,"滋賀県":9.88,"京都府":9.89,"大阪府":10.13,"兵庫県":10.12,"奈良県":9.91,"和歌山県":10.06,"鳥取県":9.86,"島根県":9.94,"岡山県":10.05,"広島県":9.78,"山口県":10.15,"徳島県":10.24,"香川県":10.02,"愛媛県":9.98,"高知県":10.05,"福岡県":10.11,"佐賀県":10.55,"長崎県":10.06,"熊本県":10.08,"大分県":10.08,"宮崎県":9.77,"鹿児島県":10.13,"沖縄県":9.44}};
  var KODOMO=0.23, KAIGO=1.62, KOSEI=18.30, KOYO=0.5;
  var PR=document.getElementById('kPref'), A40=document.getElementById('kAge40');
  // 市区町村ページから ?pref=◯◯県 で来たときは、その県を選んだ状態で開く
  try{{
    var _p=new URLSearchParams(location.search).get('pref');
    if(_p && PREF_RATE[_p]) PR.value=_p;
  }}catch(e){{}}
  function healthRate(){{ return PREF_RATE[PR.value] || 9.85; }}
  // 標準報酬月額の上限・下限だけ反映する(等級の刻みまでは追わない)
  function clampBase(m, lo, hi){{ return Math.min(hi, Math.max(lo, m)); }}
  // 本人が負担する社会保険料(年額)の内訳
  function insBreak(annual, joined, emp20, is40){{
    var m = annual/12, o = {{health:0, kaigo:0, pension:0, koyo:0, total:0}};
    if(joined){{
      var hb = clampBase(m, 58000, 1390000), pb = clampBase(m, 88000, 650000);
      o.health  = hb*((healthRate()+KODOMO)/100)/2*12;
      o.kaigo   = is40 ? hb*(KAIGO/100)/2*12 : 0;
      o.pension = pb*(KOSEI/100)/2*12;
    }}
    // 雇用保険は週20時間以上で加入する。106万・130万の壁とは別の条件。
    if(emp20 && annual>0) o.koyo = annual*(KOYO/100);
    o.total = o.health+o.kaigo+o.pension+o.koyo;
    return o;
  }}
  // 給与所得控除(令和8年分)
  function kyuyoDed(inc){{
    if(inc<=2200000) return Math.min(inc, 740000);
    if(inc<=3600000) return inc*0.3+80000;
    if(inc<=6600000) return inc*0.2+440000;
    if(inc<=8500000) return inc*0.1+1100000;
    return 1950000;
  }}
  // 所得税(復興特別所得税2.1%込み)と住民税。社会保険料は全額控除できる。
  function taxes(inc, socialIns, spouseDed){{
    var a = Math.max(0, inc - kyuyoDed(inc));            // 給与所得
    var ti = Math.max(0, a - socialIns - basicDed(a) - (spouseDed||0));
    var it = incomeTax(ti)*1.021;
    // 住民税: 基礎控除43万円。均等割5,000円＋森林環境税1,000円。
    // 所得が45万円以下なら非課税(1級地。給与収入なら110万円が目安)。
    // 住民税の配偶者控除は33万円が上限(所得税の38万円とは別)
    var tj = Math.max(0, a - socialIns - 430000 - Math.min(spouseDed||0, 330000));
    var res = a<=450000 ? 0 : tj*0.10 + 6000;
    return {{income: it, resident: res}};
  }}
  // 働いている側(相手)の手取り。配偶者(特別)控除の有無で変わる
  function partnerNet(h, deduction){{
    var ins = insBreak(h, true, true, false).total;
    var t = taxes(h, ins, deduction);
    return h - ins - t.income - t.resident;
  }}
  // 働く側の内訳(画面にそのまま出す)
  function selfBreak(inc, noTax){{
    var ins = insBreak(inc, insured(inc), H.checked, A40.checked);
    var t = taxes(inc, ins.total, 0);
    if(noTax){{ t = {{income:0, resident:0}}; }}
    return {{ins:ins, tax:t, net: inc - ins.total - t.income - t.resident}};
  }}
  // 世帯の手取り合計(目安)。noTax=true なら働く側の税がなかった場合の比較線
  function net(inc, noTax){{
    var h = +HS.value;
    return partnerNet(h, spouseAllowance(inc,h).amt) + selfBreak(inc, noTax).net;
  }}

  function draw(cur){{
    var ctx=C.getContext('2d'), W=C.width, Hh=C.height, PL=68, PR=16, PT=46, PB=40;
    ctx.clearRect(0,0,W,Hh);
    var max=2500000, ny=[];
    for(var x=0;x<=max;x+=5000){{ ny.push([x,net(x)]); }}
    // 縦軸は0からではなく、変化が見えるように範囲を絞る。
    // ただし相手の年収を動かすたびに軸が動くと読みづらいので、
    // 「控除の損失が最大のとき」と「まったくないとき」の両端で固定する。
    // こうすると相手の年収を変えても軸は動かず、線だけが動く。
    // 縦軸は相手の年収だけで決める。働く側のスライダーを動かしても軸は動かず、
    // 線だけが動く。相手のスライダーを動かしたときは世帯の水準ごと上下する。
    var baseNet = partnerNet(+HS.value, spouseDeduction(+HS.value));
    var lo = baseNet - 250000, hi = baseNet + max*0.95;
    var sx=function(x){{return PL+(W-PL-PR)*x/max;}};
    var sy=function(v){{return Hh-PB-(Hh-PT-PB)*(v-lo)/(hi-lo);}};

    // 横目盛り(縦軸のラベル)
    ctx.font='11px sans-serif'; ctx.textAlign='right';
    var step=Math.pow(10,Math.floor(Math.log(hi-lo)/Math.LN10))/2;
    if((hi-lo)/step>7) step*=2;
    for(var g=Math.ceil(lo/step)*step; g<=hi; g+=step){{
      ctx.strokeStyle='#F0EAE4'; ctx.beginPath();
      ctx.moveTo(PL,sy(g)); ctx.lineTo(W-PR,sy(g)); ctx.stroke();
      ctx.fillStyle='#8A8A94'; ctx.fillText((Math.round(g/10000))+'万', PL-8, sy(g)+4);
    }}
    ctx.textAlign='left';

    // 壁の縦線
    var walls=[[1360000,'136万'],[1300000,'130万'],[1780000,'178万']];
    walls.forEach(function(w){{
      ctx.strokeStyle='#D9CEC6'; ctx.setLineDash([4,4]); ctx.beginPath();
      ctx.moveTo(sx(w[0]),PT); ctx.lineTo(sx(w[0]),Hh-PB); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle='#8A8A94'; ctx.textAlign='center';
      ctx.fillText(w[1], sx(w[0]), PT-6); ctx.textAlign='left';
    }});
    // 横軸の目盛り
    ctx.fillStyle='#8A8A94'; ctx.textAlign='center';
    [0,500000,1000000,1500000,2000000,2500000].forEach(function(x){{
      ctx.fillText((x/10000)+'万', sx(x), Hh-PB+16);
    }});
    ctx.textAlign='left';

    // 比較線: 所得税がなかった場合(178万円から実線と離れていくのが所得税の影響)
    ctx.strokeStyle='#9AA7B4'; ctx.lineWidth=2; ctx.setLineDash([6,5]); ctx.beginPath();
    for(var x2=0;x2<=max;x2+=5000){{
      var v2=net(x2,true);
      x2?ctx.lineTo(sx(x2),sy(v2)):ctx.moveTo(sx(x2),sy(v2));
    }}
    ctx.stroke(); ctx.setLineDash([]);
    // 手取りの線
    ctx.strokeStyle='#FF8A65'; ctx.lineWidth=3; ctx.beginPath();
    ny.forEach(function(p,i){{ i?ctx.lineTo(sx(p[0]),sy(p[1])):ctx.moveTo(sx(p[0]),sy(p[1])); }});
    ctx.stroke();
    // 凡例(横軸のラベルと重ならないよう、グラフの内側に置く)
    ctx.font='11px sans-serif';
    var lw=150, lh=40, lx=W-PR-lw-10, ly=Hh-PB-lh-12;
    ctx.fillStyle='rgba(255,255,255,0.88)';
    ctx.beginPath(); ctx.roundRect(lx, ly, lw, lh, 6); ctx.fill();
    ctx.strokeStyle='#EFE7E1'; ctx.lineWidth=1; ctx.stroke();
    ctx.fillStyle='#FF8A65'; ctx.fillRect(lx+10, ly+11, 14, 3);
    ctx.fillStyle='#6B6B76'; ctx.fillText('実際の手取り', lx+30, ly+15);
    ctx.fillStyle='#9AA7B4'; ctx.fillRect(lx+10, ly+27, 14, 3);
    ctx.fillStyle='#6B6B76'; ctx.fillText('所得税なしの場合', lx+30, ly+31);
    // 現在地
    ctx.strokeStyle='#F4643B'; ctx.setLineDash([3,3]); ctx.lineWidth=1; ctx.beginPath();
    ctx.moveTo(sx(cur),PT); ctx.lineTo(sx(cur),Hh-PB); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle='#F4643B'; ctx.beginPath();
    ctx.arc(sx(cur),sy(net(cur)),7,0,Math.PI*2); ctx.fill();

    ctx.fillStyle='#2B2B33'; ctx.font='bold 13px sans-serif';
    ctx.fillText('世帯の手取り合計(目安)', PL, 16);
    ctx.fillStyle='#8A8A94'; ctx.font='10px sans-serif';
    ctx.fillText('※縦軸は0からではありません(変化を見やすくするため)', PL, 30);
  }}

  function update(){{
    var inc=+S.value; L.textContent=yen(inc);
    var hInc=+HS.value; HL.textContent=yen(hInc);
    var ins=insured(inc), rows=[];
    // 所得税の有無は「178万円を超えたか」ではなく、実際に計算した税額で判定する。
    // 社会保険に入ると保険料が全額控除になるので、178万円を超えても0円のことがある。
    var sb0 = selfBreak(inc), hasTax = sb0.tax.income > 0;
    // スライダーのすぐ下に要点だけ出す(グラフまでスクロールしなくても分かるように)
    var ok=function(b,s){{return '<span style="color:'+(b?'#3F6F69':'#D14757')+'">'+s+'</span>';}};
    // 控除の判定は「働く側の年収」と「相手の所得」の両方で決まる。
    // 相手の合計所得が1,000万円を超えると、配偶者控除も配偶者特別控除も使えない。
    function spouseStatus(inc, h){{
      var r = spouseAllowance(inc,h), full = spouseDeduction(h);
      var man = function(v){{return (v/10000)+'万円';}};
      if(r.kind==='対象外') return ['控除なし(配偶者の所得が1,000万円超)', false,
        '配偶者の合計所得が1,000万円を超えているため、働く側の年収にかかわらず受けられません。'];
      if(r.kind==='控除なし') return ['控除なし(働く側の所得が133万円超)', false,
        '給与だけなら年収207万円を超えた状態です。配偶者特別控除もここで終わりです。'];
      if(r.kind==='配偶者控除') return ['配偶者控除 '+man(r.amt), true,
        '働く側の合計所得が62万円以下(給与なら136万円以下)なのでこちらです。'];
      return ['配偶者特別控除 '+man(r.amt)+(r.amt<full?'（満額'+man(full)+'から減っています）':''),
        r.amt>=full,
        '136万円を超えると配偶者特別控除に切り替わります。控除額は満額のまま178万円まで続き、'
        +'そこから5万円刻みで段階的に減っていきます。'];
    }}
    var sp = spouseStatus(inc, hInc);
    Q.innerHTML =
      '世帯の手取り合計 <span style="color:#F4643B;font-size:1.25rem">'+yen(net(inc))+'</span> 円<br>'
      + ok(sp[1], (sp[1]?'✓ ':'✗ ')+sp[0])
      + '<br>' + ok(!ins, ins?'✗ 社会保険に加入':'✓ 社会保険は扶養のまま')
      + '　' + ok(!hasTax, hasTax?'✗ 所得税あり':'✓ 所得税なし');
    rows.push(['配偶者の控除', sp[0], sp[1], sp[2]]);
    rows.push(['本人の所得税', hasTax ? 'かかります（年 '+yen(sb0.tax.income)+' 円）' : 'かかりません',
               !hasTax, hasTax ? '' :
               (ins ? '社会保険料が全額控除になるため、178万円を超えていてもかからない場合があります。' : '')]);
    rows.push(['社会保険', ins ? '自分で加入します' : '扶養のままです', !ins]);
    var h='<div class="sec-title">この年収だとどうなるか</div>';
    rows.forEach(function(r){{
      h+='<div class="card" style="cursor:default"><div class="t">'+r[0]+
         '</div><div class="d" style="color:'+(r[2]?'#3F6F69':'#D14757')+';font-weight:700">'+r[1]+'</div>'+
         (r[3]?'<div class="d" style="margin-top:4px">'+r[3]+'</div>':'')+'</div>';
    }});
    // 「いくら引かれるのか」を額で出す。率だけでは判断できないという声があったため。
    var sb = sb0, br = sb.ins, tx = sb.tax;
    var line = function(name, v, note){{
      return '<tr><td style="padding:4px 0">'+name+(note?'<br><span style="color:#6B6B76;font-size:.78rem">'+note+'</span>':'')
        +'</td><td style="text-align:right;white-space:nowrap">'+yen(v)+' 円</td>'
        +'<td style="text-align:right;color:#6B6B76;white-space:nowrap">月 '+yen(v/12)+'</td></tr>';
    }};
    h+='<div class="sec-title">年収'+yen(inc)+'円だと、いくら引かれるか</div>'
      +'<div class="card" style="cursor:default"><table style="width:100%;font-size:.92rem;border-collapse:collapse">'
      +'<tr style="color:#6B6B76;font-size:.8rem"><th style="text-align:left">項目</th><th style="text-align:right">年額</th><th style="text-align:right">月あたり</th></tr>'
      +line('健康保険料', br.health, PR.value+'の料率 '+healthRate()+'%＋子ども・子育て支援金0.23%の半分')
      +(A40.checked?line('介護保険料', br.kaigo, '40〜64歳。1.62%の半分'):'')
      +line('厚生年金保険料', br.pension, '18.3%の半分')
      +line('雇用保険料', br.koyo, '週20時間以上で加入。5/1000')
      +line('所得税', tx.income, '復興特別所得税2.1%を含む')
      +line('住民税', tx.resident, '所得割10%＋均等割5,000円＋森林環境税1,000円')
      +'<tr style="border-top:1px solid #EFE7E1;font-weight:800"><td style="padding:6px 0">引かれる合計</td>'
      +'<td style="text-align:right">'+yen(br.total+tx.income+tx.resident)+' 円</td>'
      +'<td style="text-align:right;color:#6B6B76">月 '+yen((br.total+tx.income+tx.resident)/12)+'</td></tr>'
      +'<tr style="font-weight:800;color:#F4643B"><td style="padding:6px 0">手取り(本人分)</td>'
      +'<td style="text-align:right">'+yen(sb.net)+' 円</td>'
      +'<td style="text-align:right">月 '+yen(sb.net/12)+'</td></tr>'
      +'</table>'
      +(insured(inc)?'':'<div class="d" style="margin-top:8px">いまは配偶者の扶養に入っているので、健康保険料と年金保険料の負担はありません。</div>')
      +'</div>';
    h+='<div class="note">世帯の手取り合計(目安): <strong>'+yen(net(inc))+' 円</strong>'+
       (ins?'（社会保険料の負担が発生しています）':'')+'</div>';
    // 働き損の区間を知らせる
    var best=net(inc), warn=0;
    for(var x=inc+10000;x<=inc+400000;x+=10000){{ if(net(x)<best){{ warn=x; break; }} }}
    if(warn) h+='<div class="note">📌 ここから少し増やすと、手取りが下がる区間に入ります。'+
       '増やすなら一気に超えたほうが有利です。</div>';
    V.innerHTML=h; draw(inc);
  }}
  S.addEventListener('input',update);
  HS.addEventListener('input',update);
  [B,H,ST,PR,A40].forEach(function(e){{e.addEventListener('change',update);}});
  update();
}})();
</script>""")
    parts.append(footer())
    return "".join(parts)


# 育休中のふるさと納税の上限額。計算式は総務省の「控除の仕組み」に従う:
#   上限 =(住民税所得割額 × 20%)÷(90% − 所得税率 × 1.021)+ 2,000円
# 税率と控除額は build_kabe と同じ令和8年分の値(一次情報は1か所にまとめる)。
# 育休の年に特有なのは2つ。給付金が非課税なので課税給与は働いた月の分だけ、
# 社会保険料も育休中は免除なので働いた月数ぶんしか乗らない。
def furusato_sim():
    return """
  <div class="card" id="fsim" style="cursor:default">
    <div class="t">育休中のふるさと納税 上限額シミュレーター</div>
    <div class="d" style="margin:6px 0 14px">
      育児休業給付金・出産手当金は非課税なので入力しません。<strong>給与として受け取る分だけ</strong>を入れてください。
    </div>

    <label style="display:block;font-weight:700;margin-bottom:6px">今年、給与が出る(出た)月数
      <span id="fsM" style="color:#F4643B;font-size:1.3rem">6</span> か月</label>
    <input id="fsMonths" type="range" min="0" max="12" step="1" value="6"
           style="width:100%;accent-color:#FF8A65;height:28px">
    <div style="display:flex;justify-content:space-between;font-size:.75rem;color:#6B6B76">
      <span>0か月(年間ずっと育休)</span><span>12か月</span></div>

    <label style="display:block;font-weight:700;margin:16px 0 4px">1か月あたりの給与(額面・円)</label>
    <input id="fsPay" type="number" value="250000" step="10000" min="0"
           style="width:100%;font-size:1rem;padding:8px;border-radius:8px;border:1px solid #E2D8CE">

    <label style="display:block;font-weight:700;margin:14px 0 4px">年内に出る賞与(額面・合計)・円</label>
    <input id="fsBonus" type="number" value="0" step="10000" min="0"
           style="width:100%;font-size:1rem;padding:8px;border-radius:8px;border:1px solid #E2D8CE">

    <label style="display:block;font-weight:700;margin:14px 0 4px">お住まいの都道府県
      <select id="fsPref" style="width:100%;font-size:1rem;padding:8px;border-radius:8px;border:1px solid #E2D8CE"><option value="北海道">北海道</option><option value="青森県">青森県</option><option value="岩手県">岩手県</option><option value="宮城県">宮城県</option><option value="秋田県">秋田県</option><option value="山形県">山形県</option><option value="福島県">福島県</option><option value="茨城県">茨城県</option><option value="栃木県">栃木県</option><option value="群馬県">群馬県</option><option value="埼玉県">埼玉県</option><option value="千葉県">千葉県</option><option value="東京都" selected>東京都</option><option value="神奈川県">神奈川県</option><option value="新潟県">新潟県</option><option value="富山県">富山県</option><option value="石川県">石川県</option><option value="福井県">福井県</option><option value="山梨県">山梨県</option><option value="長野県">長野県</option><option value="岐阜県">岐阜県</option><option value="静岡県">静岡県</option><option value="愛知県">愛知県</option><option value="三重県">三重県</option><option value="滋賀県">滋賀県</option><option value="京都府">京都府</option><option value="大阪府">大阪府</option><option value="兵庫県">兵庫県</option><option value="奈良県">奈良県</option><option value="和歌山県">和歌山県</option><option value="鳥取県">鳥取県</option><option value="島根県">島根県</option><option value="岡山県">岡山県</option><option value="広島県">広島県</option><option value="山口県">山口県</option><option value="徳島県">徳島県</option><option value="香川県">香川県</option><option value="愛媛県">愛媛県</option><option value="高知県">高知県</option><option value="福岡県">福岡県</option><option value="佐賀県">佐賀県</option><option value="長崎県">長崎県</option><option value="熊本県">熊本県</option><option value="大分県">大分県</option><option value="宮崎県">宮崎県</option><option value="鹿児島県">鹿児島県</option><option value="沖縄県">沖縄県</option></select></label>

    <label style="display:block;margin:14px 0 4px">
      <input id="fsSpouse" type="checkbox"> 配偶者を扶養に入れる(配偶者の給与が年136万円以下)</label>
    <div class="d" style="font-size:.78rem;margin-bottom:8px">
      夫名義で寄付する場合、妻が育休に入って収入が下がるとここに当てはまります。配偶者控除を使うぶん、夫の上限額は下がります。
    </div>

    <label style="display:block;font-weight:700;margin:10px 0 4px">16歳以上の扶養親族
      <select id="fsFuyo" style="width:100%;font-size:1rem;padding:8px;border-radius:8px;border:1px solid #E2D8CE">
        <option value="0">0人</option><option value="1">1人</option>
        <option value="2">2人</option><option value="3">3人</option></select></label>
    <div class="d" style="font-size:.78rem">15歳以下の子どもは数えません。扶養控除の対象ではないので、上限額に影響しません。</div>

    <div id="fsOut" style="margin-top:18px;padding:14px;border-radius:12px;background:#FFF6F0"></div>
    <div class="d" style="font-size:.76rem;margin-top:10px;color:#6B6B76">
      社会保険料は協会けんぽ令和8年度の都道府県別料率・厚生年金18.3%・雇用保険0.5%から出した目安です。
      住宅ローン控除・医療費控除・iDeCoは含んでいません。使う年は、実際の上限額はこれより下がります。
      所得税率は住民税の課税所得から人的控除の差を調整して求めるため、実際の判定と1段階ずれることがあります。
      目安として見て、少なめに寄付してください。
    </div>
  </div>
<script>
(function(){
  var PREF_RATE = {"北海道":10.28,"青森県":9.85,"岩手県":9.51,"宮城県":10.1,"秋田県":10.01,"山形県":9.75,"福島県":9.5,"茨城県":9.52,"栃木県":9.82,"群馬県":9.68,"埼玉県":9.67,"千葉県":9.73,"東京都":9.85,"神奈川県":9.92,"新潟県":9.21,"富山県":9.59,"石川県":9.7,"福井県":9.71,"山梨県":9.55,"長野県":9.63,"岐阜県":9.8,"静岡県":9.61,"愛知県":9.93,"三重県":9.77,"滋賀県":9.88,"京都府":9.89,"大阪府":10.13,"兵庫県":10.12,"奈良県":9.91,"和歌山県":10.06,"鳥取県":9.86,"島根県":9.94,"岡山県":10.05,"広島県":9.78,"山口県":10.15,"徳島県":10.24,"香川県":10.02,"愛媛県":9.98,"高知県":10.05,"福岡県":10.11,"佐賀県":10.55,"長崎県":10.06,"熊本県":10.08,"大分県":10.08,"宮崎県":9.77,"鹿児島県":10.13,"沖縄県":9.44};
  var KODOMO=0.23, KOSEI=18.30, KOYO=0.5;
  var M=document.getElementById('fsMonths'), PAY=document.getElementById('fsPay'),
      BN=document.getElementById('fsBonus'), PR=document.getElementById('fsPref'),
      SP=document.getElementById('fsSpouse'), FY=document.getElementById('fsFuyo'),
      OUT=document.getElementById('fsOut'), MLABEL=document.getElementById('fsM');
  if(!M) return;
  // 給与所得控除(令和8年分)
  function kyuyoDed(inc){
    if(inc<=2200000) return Math.min(inc, 740000);
    if(inc<=3600000) return inc*0.3+80000;
    if(inc<=6600000) return inc*0.2+440000;
    if(inc<=8500000) return inc*0.1+1100000;
    return 1950000;
  }
  // 基礎控除(令和8年分。合計所得で変わる)
  function basicDed(a){
    return a<=4890000 ? 1040000 : a<=6550000 ? 670000 : a<=23500000 ? 620000 : 0;
  }
  function rate(t){
    if(t<=0) return 0;
    if(t<=1950000)  return 0.05;
    if(t<=3300000)  return 0.10;
    if(t<=6950000)  return 0.20;
    if(t<=9000000)  return 0.23;
    if(t<=18000000) return 0.33;
    if(t<=40000000) return 0.40;
    return 0.45;
  }
  function yen(n){ return Math.round(n).toLocaleString('ja-JP'); }
  function calc(){
    var months = +M.value, pay = Math.max(0,+PAY.value||0), bonus = Math.max(0,+BN.value||0);
    MLABEL.textContent = months;
    var income = pay*months + bonus;                 // 課税される給与(年間)
    // 社会保険料。育休中は免除なので、給与が出る月数ぶんだけ乗せる
    var hr = (PREF_RATE[PR.value]||9.85);
    var r = (hr+KODOMO)/2/100 + KOSEI/2/100 + KOYO/100;
    var ins = income * r;
    var a = Math.max(0, income - kyuyoDed(income));  // 給与所得
    var spouseI = SP.checked ? 380000 : 0, spouseJ = SP.checked ? 330000 : 0;
    var fuyo = +FY.value;
    // 所得税の課税所得と、そこから決まる税率
    var tiI = Math.max(0, a - ins - basicDed(a) - spouseI - fuyo*380000);
    var rt = rate(tiI);
    // 住民税の所得割額(基礎控除43万。合計所得45万円以下なら非課税)
    var tiJ = Math.max(0, a - ins - 430000 - spouseJ - fuyo*330000);
    var shotokuwari = a<=450000 ? 0 : tiJ*0.10;
    var limit = shotokuwari<=0 ? 0 : shotokuwari*0.20/(0.90 - rt*1.021) + 2000;
    var out = '<div style="font-size:.8rem;color:#6B6B76">課税される給与(年間)</div>'
      + '<div style="font-weight:700;margin-bottom:8px">' + yen(income) + ' 円</div>'
      + '<div style="font-size:.8rem;color:#6B6B76">社会保険料(目安) ' + yen(ins) + ' 円'
      + ' ／ 住民税の所得割額(目安) ' + yen(shotokuwari) + ' 円</div>';
    if(limit < 2000){
      out += '<div style="margin-top:12px;font-size:1.25rem;font-weight:800;color:#C94A2B">上限額 0円</div>'
        + '<div style="margin-top:6px">今年あなたの名義で寄付すると、<strong>全額が自己負担</strong>になります。'
        + '差し引く住民税がないためです。働いている配偶者の名義で、その人の上限額で寄付してください。</div>';
    } else {
      out += '<div style="margin-top:12px;font-size:.8rem;color:#6B6B76">ふるさと納税の上限額(目安)</div>'
        + '<div style="font-size:1.7rem;font-weight:800;color:#C94A2B">' + yen(limit) + ' 円</div>'
        + '<div style="margin-top:6px">見込みで計算しているので、<strong>8割の ' + yen(limit*0.8)
        + ' 円</strong>までに抑えておくと、超過して自己負担になる失敗を避けられます。</div>';
    }
    OUT.innerHTML = out;
  }
  [M,PAY,BN,PR,SP,FY].forEach(function(e){
    e.addEventListener('input', calc); e.addEventListener('change', calc);
  });
  calc();
})();
</script>"""


def build_article(a, articles=()):
    """解説記事ページ。制度でも比較でもない読み物を汎用に描く。
    data/articles.json に足すだけでページが増える(将来の税金まわりもここに置く)。"""
    parts = [head(f"{a['title']}｜{SITE_NAME}", a["desc"], f"/{a['id']}.html",
                  crumbs=[("ホーム", "/"), (a["title"], f"/{a['id']}.html")])]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap body">
  <a class="back" href="{html.escape(a.get("back_href", "./hikaku-furusato.html"))}">← {html.escape(a.get("back_text", "ふるさと納税の比較へ"))}</a>
  {'<div class="pr">※本ページはプロモーションを含みます</div>' if a.get("pr", True) else ''}
  <h1 style="font-size:1.35rem;margin:.2em 0">{html.escape(a['title'])}</h1>
  <div class="s" style="margin:.2em 0 1em">最終更新: {html.escape(a.get('updated',''))}</div>
  <p>{html.escape(a['lead'])}</p>""")

    for s in a.get("sections", []):
        parts.append(f'<div class="sec-title">{html.escape(s["h"])}</div>')
        for para in s.get("p", []):
            parts.append(f"<p>{html.escape(para)}</p>")
        if s.get("list"):
            parts.append('<ul class="tips">')
            for it in s["list"]:
                parts.append(f"<li>{html.escape(it)}</li>")
            parts.append("</ul>")
        if s.get("table"):
            tb = s["table"]
            parts.append('<div class="tbwrap"><table class="tb"><thead><tr>')
            parts.extend(f"<th>{html.escape(h)}</th>" for h in tb["head"])
            parts.append("</tr></thead><tbody>")
            for row in tb["rows"]:
                parts.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>")
            parts.append("</tbody></table></div>")
        if s.get("note"):
            parts.append(f'<div class="note">📌 {html.escape(s["note"])}</div>')
        # 節の中に計算ツールを置く。data/articles.json の節に "tool" を足すと出る。
        if s.get("tool") == "furusato-sim":
            parts.append(furusato_sim())
        # 節の直後に申し込み先を置く。data/articles.json の節に "aff" を足すと出る。
        # 記事から比較ページを経由させると1手ぶん落ちるので、季節ものだけ直接つなぐ。
        if s.get("aff"):
            parts.append('<div class="card" style="cursor:default">')
            if s["aff"].get("lead"):
                parts.append(f'<div class="d" style="margin-bottom:10px">'
                             f'{html.escape(s["aff"]["lead"])}</div>')
            for it in s["aff"]["items"]:
                px = (f'<img src="{html.escape(it["pixel"])}" height="1" width="1" '
                      f'border="0" alt="">') if it.get("pixel") else ""
                parts.append(f'<a class="offbtn" href="{html.escape(it["url"])}" target="_blank" '
                             f'rel="noopener sponsored nofollow">{px}{html.escape(it["label"])}</a>')
            if s["aff"].get("compare"):
                parts.append(f'<div class="d" style="margin-top:10px">'
                             f'<a href="{html.escape(s["aff"]["compare"])}">'
                             f'{html.escape(s["aff"].get("compare_text", "選び方をくらべる"))} →</a></div>')
            parts.append("</div>")

    if a.get("faq"):
        parts.append('<div class="sec-title">よくある質問</div>')
        for q in a["faq"]:
            parts.append('<div class="card" style="cursor:default">'
                         f'<div class="t">{html.escape(q["q"])}</div>'
                         f'<div class="d" style="margin-top:6px">{html.escape(q["a"])}</div></div>')

    parts.append(f'<a class="cta" href="{html.escape(a.get("cta_href", "./hikaku-furusato.html"))}" '
                 'style="display:block;text-align:center">'
                 f'{html.escape(a.get("cta_text", "ふるさと納税の申し込み先をくらべる"))} →</a>')

    nxt = {x["id"]: x for x in articles}.get(a.get("next"))
    if nxt:
        parts.append('<div class="sec-title">あわせて読みたい</div>'
                     f'<a class="card" href="./{nxt["id"]}.html">'
                     f'<div class="t">{nxt.get("emoji", "")} {html.escape(nxt["title"])}</div>'
                     f'<div class="d">{html.escape(nxt["desc"][:70])}… →</div></a>')

    if a.get("official"):
        parts.append('<div class="sec-title">公式情報</div><ul class="tips">')
        for o in a["official"]:
            parts.append(f'<li><a href="{html.escape(o["url"])}" target="_blank" rel="noopener">'
                         f'{html.escape(o["name"])}</a></li>')
        parts.append("</ul>")

    parts.append('<div class="note">制度の内容や金額は変わることがあります。'
                 '実際の手続きの前に、必ず公式ページや各自治体の案内でご確認ください。'
                 'なお当サイトは個別の税務相談には応じられません。</div>')
    parts.append("</div>" + footer())
    return "".join(parts)


def hikaku_cards(pages, exclude=None):
    """比較ページ同士の相互リンク(カード)。"""
    out = []
    for p in pages:
        if p["id"] == exclude:
            continue
        out.append(f"""<a class="card" href="./{p['id']}.html">
  <div class="t">{html.escape(p.get('nav_title', p['title']))}</div>
  <div class="d">{html.escape(p['lead'][:60])}… →</div>
</a>""")
    return "".join(out)


def build_hikaku(pg, all_pages=()):
    """比較ページ(収益エンジン)。PR表記を明示し、公式情報へのリンクも併記する。"""
    parts = [head(f"{pg['title']}｜{SITE_NAME}", pg["lead"][:100], f"/{pg['id']}.html")]
    parts.append(f"""
<header class="site"><div class="wrap"><a class="logo" href="./index.html">{html.escape(SITE_NAME)}</a></div></header>
{site_nav()}
<div class="wrap">
  <a class="back" href="./index.html">← ホーム</a>
  <div class="pr">※本ページはプロモーションを含みます</div>
  <h1 style="font-size:1.35rem;margin:.2em 0">{html.escape(pg['title'])}</h1>
  <p>{html.escape(pg['lead'])}</p>

  <div class="sec-title">はじめかた(4ステップ)</div>
  <ul class="tips">""")
    for s in pg["howto"]:
        parts.append(f"<li>{html.escape(s)}</li>")
    parts.append("</ul>")
    # 比較ページに紐づく解説記事(あれば)。申し込み前に読ませたいものを先に置く。
    for a in (pg.get("_articles") or []):
        parts.append(f"""<a class="card" href="./{a['id']}.html">
  <div class="t">{a.get('emoji', '')} {html.escape(a['title'])}</div>
  <div class="d">{html.escape(a['desc'][:80])}… →</div>
</a>""")
    parts.append('<div class="sec-title">主要サイトの選び方</div>')

    for it in pg["items"]:
        parts.append(f"""<div class="card" style="cursor:default">
  <div class="t">{html.escape(it['name'])}</div>
  <div class="d" style="margin:6px 0 10px">{html.escape(it['point'])}</div>
  <ul class="tips" style="margin:0">""")
        for g in it["good"]:
            parts.append(f"<li>{html.escape(g)}</li>")
        parts.append("</ul><ul class=\"mis\" style=\"margin:0\">")
        for c in it["care"]:
            parts.append(f"<li>{html.escape(c)}</li>")
        parts.append("</ul>")
        if it.get("notice"):
            parts.append(f'<div class="note">📌 {html.escape(it["notice"])}</div>')
        url = it.get("aff_url") or it.get("official")
        if url:
            label = it.get("cta") or (f"{it['name']}を見る" if it.get("aff_url") else "公式サイトを見る")
            # ASPの計測用1x1ピクセルはアンカー内に置く必要がある
            pixel = (f'<img src="{html.escape(it["aff_pixel"])}" height="1" width="1" border="0" alt="">'
                     if it.get("aff_pixel") else "")
            parts.append(f'<a class="offbtn" href="{html.escape(url)}" target="_blank" '
                         f'rel="noopener sponsored nofollow">{pixel}{html.escape(label)}</a>')
        # 広告主が「この素材を使え」と指定してくる場合はバナーで置く(SoftBank Air)
        if it.get("aff_banner"):
            b = it["aff_banner"]
            if b.get("lead"):
                parts.append(f'<div class="d" style="margin-top:10px">{html.escape(b["lead"])}</div>')
            parts.append(
                f'<a href="https://ck.jp.ap.valuecommerce.com/servlet/referral?sid={VC_SID}&amp;pid={b["pid"]}" '
                f'target="_blank" rel="noopener sponsored nofollow" '
                f'style="display:block;margin-top:10px;text-align:center">'
                f'<img src="https://ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid={VC_SID}&amp;pid={b["pid"]}" '
                f'width="{b["w"]}" height="{b["h"]}" border="0" loading="lazy" '
                f'alt="{html.escape(b.get("alt", ""))}" style="max-width:100%;height:auto"></a>')
        # 広告主によっては公式サイトへの誘導文言が掲載条件になっている(SoftBank Air)
        if it.get("official_site"):
            o = html.escape(it["official_site"])
            parts.append(f'<div class="d" style="margin-top:10px;font-size:.78rem">'
                         f'詳細は公式サイト(<a href="{o}" target="_blank" rel="noopener nofollow">{o}</a>)'
                         f'でご確認ください。</div>')
        parts.append("</div>")

    parts.append('<div class="sec-title">子育て世帯の選び方のコツ</div><ul class="tips">')
    for t in pg["kosodate_tips"]:
        parts.append(f"<li>{html.escape(t)}</li>")
    parts.append("</ul>")
    parts.append(f'<div class="note">⚠️ {html.escape(pg["caution"])}</div>')
    if pg.get("official_ref"):
        parts.append(f'<a class="offbtn" href="{html.escape(pg["official_ref"])}" target="_blank" rel="noopener">🔗 公的機関の解説ページ</a>')
    others = hikaku_cards(all_pages, exclude=pg["id"])
    if others:
        parts.append('<div class="sec-title">ほかの見直しも</div>')
        parts.append(others)
    parts.append("</div>")
    # LinkSwitch は比較ページのみ(制度ページは広告を置かない方針)
    if VC_LINKSWITCH_PID:
        parts.append(f'<script>var vc_pid="{VC_LINKSWITCH_PID}";</script>'
                     '<script src="//aml.valuecommerce.com/vcdal.js" async></script>')
    parts.append(footer())
    return "".join(parts)


def main():
    global DISCLAIMER
    data = json.load(open(DATA, encoding="utf-8"))
    DISCLAIMER = data.get("disclaimer", "")
    # 読み物パートをマージ
    if os.path.exists(ENRICH):
        enrich = json.load(open(ENRICH, encoding="utf-8"))
        for p in data["programs"]:
            p["_enrich"] = enrich.get(p["id"])
    os.makedirs(SITE, exist_ok=True)
    # 比較ページ(収益)
    # 解説記事は比較ページより先に読む(比較ページ側に記事への導線を差し込むため)
    articles_path = os.path.join(ROOT, "data", "articles.json")
    arts = []
    if os.path.exists(articles_path):
        arts = json.load(open(articles_path, encoding="utf-8"))["articles"]
        data["_articles"] = arts

    hikaku_path = os.path.join(ROOT, "data", "hikaku.json")
    if os.path.exists(hikaku_path):
        hk = json.load(open(hikaku_path, encoding="utf-8"))
        data["_hikaku"] = hk["pages"]
        for pg in hk["pages"]:
            if pg["id"] == "hikaku-furusato":
                pg["_articles"] = arts
            with open(os.path.join(SITE, pg["id"] + ".html"), "w", encoding="utf-8") as f:
                f.write(build_hikaku(pg, hk["pages"]))
        print(f"  比較ページ: {len(hk['pages'])}本")

    with open(os.path.join(SITE, "kabe.html"), "w", encoding="utf-8") as f:
        f.write(build_kabe())
    print("  年収の壁シミュレーター: kabe.html")

    for a in arts:
        with open(os.path.join(SITE, a["id"] + ".html"), "w", encoding="utf-8") as f:
            f.write(build_article(a, arts))
    if arts:
        print(f"  解説記事: {len(arts)}本")

    # 自治体ページ(全国データが無いため手作業で調べた市独自の支援)
    cities_path = os.path.join(ROOT, "data", "cities.json")
    city_pages = []
    if os.path.exists(cities_path) and os.path.exists(IRYOHI):
        cj = json.load(open(cities_path, encoding="utf-8"))
        _iry = json.load(open(IRYOHI, encoding="utf-8"))["municipalities"]
        iry_map = {city_key(m["pref"], m["city"]): m for m in _iry}
        _tk = json.load(open(TAIKI, encoding="utf-8"))["municipalities"] if os.path.exists(TAIKI) else []
        taiki_map = {city_key(t["pref"], t["city"]): t for t in _tk}
        bp = {}
        for m in _iry:
            bp.setdefault(m["pref"], []).append(m)
        rank_map = {}
        for pref, lst in bp.items():
            for i, x in enumerate(sorted(lst, key=lambda x: (-x["rank_out"], x["limit_out"], x["copay_out"])), 1):
                rank_map[city_key(x["pref"], x["city"])] = (i, len(lst))
        for c in cj["cities"]:
            with open(os.path.join(SITE, c["id"] + ".html"), "w", encoding="utf-8") as f:
                f.write(build_city(c, iry_map, taiki_map, rank_map, data["programs"]))
            city_pages.append(c)
        # --- 全国データだけで作れる自治体ページを、規模の大きい順に自動生成する ---
        # 手作業の独自制度は無いが、医療費助成・待機児童の年齢別内訳・県内順位は
        # 一次データから出せる。競合が「自治体によります」で済ませている領域なので、
        # ロングテールの検索に対して意味のあるページになる。
        # 件数ではなく保育所の申込数で線を引く。順位で切ると「何位まで」に根拠が無いが、
        # 申込数なら「子育て世帯がこれだけいる自治体」という意味を持つ。
        #
        # 500件まで広げた結果(2026-09-12のGSC実測):
        #   ・追加した300件のうち新居浜市が実際にクリックを獲得(CTR 66.7%)
        #   ・「クロール済み-インデックス未登録」は500ページ中わずか2件。
        #     Googleが中身を見て弾いているわけではない
        # ので、さらに広げてよいと判断した。
        #
        # ただし全1,712件は作らない。申込300件未満の層は中央値153件、下位212件は
        # 中央値36件で申込0件の村も含む。そこは「○○村 子育て 給付金」の検索自体が
        # ほぼ発生せず、作っても表示されないページが積み上がるだけになる。
        AUTO_MIN_APPLY = 300
        have = {city_key(c["pref"], c["city"]) for c in cj["cities"]}
        pool = [t for t in _tk
                if city_key(t["pref"], t["city"]) in iry_map
                and city_key(t["pref"], t["city"]) not in have]
        pool = [t for t in pool if (t.get("apply") or 0) >= AUTO_MIN_APPLY]
        pool.sort(key=lambda t: -(t.get("apply") or 0))
        # 同じ都道府県の自治体を隣どうしでつなぐ。引っ越し先を比べたいという
        # このサイトの使われ方に合っていて、ページごとに中身の違う内部リンクになる。
        by_pref = {}
        for t in pool:
            by_pref.setdefault(t["pref"], []).append(t)
        auto_ids, auto_rows = [], []
        for t in pool:
            cid = f'chiiki-{t["pref"]}{t["city"]}'
            auto = {
                "id": cid, "pref": t["pref"], "city": t["city"],
                "lead": f'{t["pref"]}{t["city"]}の子ども医療費助成と保育園の状況を、'
                        'こども家庭庁の公表データからまとめました。'
                        '市区町村が独自に出している給付金は、下の公式サイト検索から確認できます。',
                "programs": [], "checked": "",
                "note": "このページは全国の公表データから自動で作成しています。"
                        "市区町村が独自に実施している給付金は含まれていません。",
            }
            # 同県で申込数が近い自治体を前後から拾う(自分は除く)
            sib = by_pref.get(t["pref"], [])
            i = sib.index(t)
            near = [x for x in sib[max(0, i - 3):i + 4] if x is not t][:6]
            auto["neighbors"] = [(f'chiiki-{x["pref"]}{x["city"]}', x["city"],
                                  x.get("apply") or 0) for x in near]
            with open(os.path.join(SITE, cid + ".html"), "w", encoding="utf-8") as f:
                f.write(build_city(auto, iry_map, taiki_map, rank_map, data["programs"]))
            auto_ids.append(cid)
            auto_rows.append((t["pref"], t["city"], cid))
        data["_city_auto"] = auto_ids
        with open(os.path.join(SITE, "chiiki-list.html"), "w", encoding="utf-8") as f:
            f.write(build_city_auto_index(auto_rows))
        print(f"  自動生成の自治体ページ: {len(auto_ids)}件")

        # --- 都道府県ページ。市区町村ページのハブであり、
        # 「<県名> 出産 助成金 いくら」の受け皿でもある(GSC 2026-09-21) ---
        id_of = {city_key(c["pref"], c["city"]): c["id"] for c in cj["cities"]}
        for t in pool:
            id_of.setdefault(city_key(t["pref"], t["city"]),
                             f'chiiki-{t["pref"]}{t["city"]}')
        by_pref_med, by_pref_tk = {}, {}
        for m in _iry:
            by_pref_med.setdefault(m["pref"], []).append(m)
        for t in _tk:
            by_pref_tk.setdefault(t["pref"], []).append(t)
        pref_ids = []
        for pref in sorted(by_pref_med):
            pid = pref_id(pref)
            with open(os.path.join(SITE, pid + ".html"), "w", encoding="utf-8") as f:
                f.write(build_pref(pref, by_pref_med[pref], by_pref_tk.get(pref, []),
                                   id_of, data["programs"]))
            pref_ids.append(pid)
        data["_pref"] = pref_ids
        print(f"  都道府県ページ: {len(pref_ids)}件")

        idx = build_city_index(city_pages, iry_map, taiki_map, rank_map, "東京都", "tokyo23",
                               "東京23区の子育て支援をくらべる",
                               "東京23区は、東京都全域の制度(018サポートなど)が共通して使えるうえに、区ごとの独自支援があります。医療費助成・待機児童・区独自の制度をまとめて比べられます。")
        if idx:
            with open(os.path.join(SITE, "tokyo23.html"), "w", encoding="utf-8") as f:
                f.write(idx)
            city_pages_extra = ["tokyo23"]
        else:
            city_pages_extra = []
        data["_city_extra"] = city_pages_extra
        print(f"  自治体ページ: {len(city_pages)}件 + 一覧{len(city_pages_extra)}件")
    data["_cities"] = city_pages

    # 地域ページ
    if os.path.exists(IRYOHI):
        iry = json.load(open(IRYOHI, encoding="utf-8"))
        tk = json.load(open(TAIKI, encoding="utf-8")) if os.path.exists(TAIKI) else None
        with open(os.path.join(SITE, "chiiki.html"), "w", encoding="utf-8") as f:
            ip = json.load(open(IRYOHI_PREF, encoding="utf-8")) if os.path.exists(IRYOHI_PREF) else None
            f.write(build_chiiki(iry, data.get("_hikaku") or [], tk, ip, data.get("_cities") or []))
        if tk:
            print(f"  待機児童データ: {tk['count']}市区町村")
        print(f"  地域ページ: {iry['count']}市区町村")

    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(data))
    for p in data["programs"]:
        with open(os.path.join(SITE, p["id"] + ".html"), "w", encoding="utf-8") as f:
            f.write(build_program(p, data))
    with open(os.path.join(SITE, "shindan.html"), "w", encoding="utf-8") as f:
        f.write(build_shindan(data))
    with open(os.path.join(SITE, "ichiran.html"), "w", encoding="utf-8") as f:
        f.write(build_ichiran(data))
    with open(os.path.join(SITE, "policy.html"), "w", encoding="utf-8") as f:
        f.write(build_policy())
    # Instagramのプロフィール用(noindex・サイトマップには入れない)
    with open(os.path.join(SITE, "link.html"), "w", encoding="utf-8") as f:
        f.write(build_link(data))

    if data.get("_hikaku"):
        with open(os.path.join(SITE, "kakei.html"), "w", encoding="utf-8") as f:
            f.write(build_kakei(data["_hikaku"]))

    # 独自ドメイン(GitHub Pages用)
    with open(os.path.join(SITE, "CNAME"), "w", encoding="utf-8") as f:
        f.write(DOMAIN + "\n")

    # sitemap.xml / robots.txt
    pages = ["/", "/shindan.html", "/ichiran.html", "/chiiki.html", "/kakei.html", "/policy.html"]
    pages += [f"/{c['id']}.html" for c in (data.get("_cities") or [])]
    pages += [f"/{x}.html" for x in (data.get("_city_extra") or [])]
    pages += [f"/{p['id']}.html" for p in data["programs"]]
    pages += [f"/{a['id']}.html" for a in (data.get("_articles") or [])]
    pages += ["/kabe.html"]
    pages += [f"/{x}.html" for x in (data.get("_city_auto") or [])]
    pages += [f"/{x}.html" for x in (data.get("_pref") or [])]
    pages += ["/chiiki-list.html"]
    if os.path.exists(hikaku_path):
        pages += [f"/{pg['id']}.html" for pg in json.load(open(hikaku_path, encoding="utf-8"))["pages"]]
    # ページごとの最終更新日。data/lastmod.json に中身のハッシュと日付を持ち、
    # ハッシュが変わったページだけ日付を更新する。
    # 全ページに同じ固定日を入れると「更新されていないサイト」と読まれて再クロールが遅れ、
    # 逆に毎回ビルド日を入れると「毎日全ページ変わる」ことになり信用されない。
    lm_path = os.path.join(ROOT, "data", "lastmod.json")
    lastmod = json.load(open(lm_path, encoding="utf-8")) if os.path.exists(lm_path) else {}
    build_day = datetime.date.today().isoformat()
    changed = 0
    for u in pages:
        fp = os.path.join(SITE, "index.html" if u == "/" else u.lstrip("/"))
        if not os.path.exists(fp):
            continue
        h = hashlib.md5(open(fp, "rb").read()).hexdigest()
        if lastmod.get(u, {}).get("hash") != h:
            lastmod[u] = {"hash": h, "date": build_day}
            changed += 1
    with open(lm_path, "w", encoding="utf-8") as f:
        json.dump(lastmod, f, ensure_ascii=False, indent=0, sort_keys=True)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in pages:
        d = lastmod.get(u, {}).get("date", build_day)
        sm.append(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{d}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))
    with open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n")

    print(f"ビルド完了: {len(data['programs'])}制度 + トップ + しんだん → {SITE}")
    # 自治体の制度は年度替わり(4月)と半年後(10月)に変わる。2026-12の監査では、
    # 7月に調べた東京23区のデータの多くが誤っていた。確認から半年たったものを知らせる。
    if "cj" in locals():
        stale = []
        for c in cj["cities"]:
            try:
                d = datetime.date.fromisoformat(c.get("checked", ""))
            except ValueError:
                stale.append((c["city"], "未記入"))
                continue
            if (datetime.date.today() - d).days > 183:
                stale.append((c["city"], c["checked"]))
        if stale:
            print(f"  ⚠ 確認から半年を過ぎた自治体ページ {len(stale)}件(公式で引き直してください):")
            for city, d in stale:
                print(f"    - {city}({d})")
    print(f"  CNAME({DOMAIN}) / sitemap.xml({len(pages)}URL・更新{changed}件) / robots.txt")
    if not GA4_ID:
        print("  ※GA4未設定: build.py の GA4_ID に測定IDを入れると全ページに反映されます")


if __name__ == "__main__":
    main()
