#!/usr/bin/env python3
"""從 episodes.json + episodes/* 產生：
- index.html        首頁：搜尋輸入盒 + 全台地圖（已介紹鄉鎮標記與範圍）+ 集數清單
- ep/<slug>/index.html  每集獨立頁，供外部引用（slug = 音檔檔名去副檔名，
                    例 ep/001-manzhou/，網址一經發布不要改）
- feed.xml          RSS（每集 link 指向獨立頁，enclosure 為 MP3）
- sitemap.xml
並把 slug/url/lat/lng 補回 episodes.json。
新增一集：把 mp3/map/script/places/boundary/villages/lines 放進 episodes/，
在 episodes.json 最前面加一筆，跑 python3 scripts/build.py，再 push 全部產出。
資料格式見 README.md；沒有 places 的集數只顯示靜態地理位置圖。"""
import html, json, pathlib
from email.utils import format_datetime
from datetime import datetime, timezone, timedelta

root = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sekewei.github.io/tw_towns/"
eps = json.loads((root / "episodes.json").read_text(encoding="utf-8"))


def slug_of(e):
    return pathlib.Path(e["audio"]).stem


def load_geo(e, key):
    if e.get(key) and (root / e[key]).exists():
        return json.loads((root / e[key]).read_text(encoding="utf-8"))
    return None


def ring_centroid(ring):
    """多邊形外環形心與面積（經緯度近似即可）。"""
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        cross = x1 * y2 - x2 * y1
        a += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(a) < 1e-12:
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        return (sum(xs) / len(xs), sum(ys) / len(ys), 0.0)
    return (cx / (3 * a), cy / (3 * a), abs(a) / 2)


def boundary_center(boundary):
    """取最大一塊陸地的形心，避免離島（例：彭佳嶼）把標記拉走。"""
    if not boundary:
        return None
    geom = boundary.get("geometry") or {}
    polys = []
    if geom.get("type") == "Polygon":
        polys = [geom["coordinates"]]
    elif geom.get("type") == "MultiPolygon":
        polys = geom["coordinates"]
    best = None
    for poly in polys:
        if not poly:
            continue
        lng, lat, area = ring_centroid(poly[0])
        if best is None or area > best[2]:
            best = (lng, lat, area)
    return (round(best[1], 5), round(best[0], 5)) if best else None


# 補齊 slug/url/座標，寫回 episodes.json（外部引用與機器讀取用）
for e in eps:
    e["slug"] = slug_of(e)
    e["url"] = f"ep/{e['slug']}/"
    c = boundary_center(load_geo(e, "boundary"))
    if c:
        e["lat"], e["lng"] = c
(root / "episodes.json").write_text(
    json.dumps(eps, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

CSS = """
body{font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;margin:0;background:#f6f4ef;color:#222;line-height:1.7}
header{background:#1d4e4a;color:#fff;padding:28px 20px}
header h1{margin:0 0 6px;font-size:1.6rem} header p{margin:0;opacity:.9}
header a{color:#fff;text-decoration:none}
main{max-width:820px;margin:0 auto;padding:20px 16px 48px}
#q{width:100%;box-sizing:border-box;padding:12px 14px;font-size:1rem;border:1px solid #bbb;border-radius:10px;margin:6px 0 10px}
#count{color:#555;font-size:.9rem;margin:0 0 14px}
#homemap{height:460px;border-radius:14px;overflow:hidden;background:#e8eef0;z-index:0;margin-bottom:22px;box-shadow:0 1px 5px rgba(0,0,0,.08)}
@media(max-width:600px){#homemap{height:360px}}
.mapmsg{padding:20px;color:#555}
.homopin{background:#c8432b;color:#fff;border:2px solid #fff;border-radius:999px;
 min-width:26px;height:26px;padding:0 5px;display:flex;align-items:center;justify-content:center;
 font-size:12px;font-weight:700;box-shadow:0 1px 4px rgba(0,0,0,.4);white-space:nowrap}
.pop h3{margin:0 0 4px;font-size:1rem;line-height:1.4}
.pop p{margin:0 0 6px;color:#555;font-size:.9rem}
.pop a{font-weight:700;color:#1d4e4a}
.card{background:#fff;border-radius:14px;padding:16px 20px;margin-bottom:16px;box-shadow:0 1px 5px rgba(0,0,0,.08)}
.card h2{margin:4px 0 8px;font-size:1.15rem;line-height:1.45}
.card h2 a{color:#222;text-decoration:none}
.card h2 a:hover{color:#1d4e4a;text-decoration:underline}
.card .go{font-weight:700;color:#1d4e4a}
.ep{background:#fff;border-radius:14px;padding:20px;margin-bottom:22px;box-shadow:0 1px 5px rgba(0,0,0,.08)}
.meta{color:#1d4e4a;font-size:.9rem;font-weight:600}
.ep h1{margin:6px 0 12px;font-size:1.35rem;line-height:1.45}
audio{width:100%}
figure{margin:14px 0} figure img{width:100%;border-radius:10px;cursor:zoom-in}
figcaption{font-size:.85rem;color:#555;margin-top:6px}
details summary{cursor:pointer;font-weight:600;color:#1d4e4a}
.script p{margin:.6em 0}
.dynmap{margin:14px 0}
.maphead{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}
.maphead .nowplace{color:#555;font-size:.9rem;flex:1}
.alltoggle{font-size:.9rem;cursor:pointer}
.mapbox{height:420px;border-radius:10px;overflow:hidden;background:#e8eef0;z-index:0}
@media(max-width:600px){.mapbox{height:340px}}
.mapnote{font-size:.85rem;color:#555;margin:8px 0 0}
.pinwrap{background:none;border:none}
.pin{display:flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;
 background:#c8432b;color:#fff;font-size:12px;font-weight:700;border:2px solid #fff;
 box-shadow:0 1px 4px rgba(0,0,0,.4);transition:opacity .4s,transform .4s,background .4s}
.pin-preview{opacity:.45;background:#e08a76}
.pin-active{opacity:1;transform:scale(1.45);background:#a82c14}
.pin-past{opacity:.55;background:#8a6a60}
.pin-hidden{opacity:0}
.placelist{list-style:none;display:flex;flex-wrap:wrap;gap:6px;padding:0;margin:10px 0 0}
.placelist li button{border:1px solid #ccc;background:#faf8f4;border-radius:999px;
 padding:3px 10px;font-size:.85rem;cursor:pointer;color:#333}
.placelist li.pl-hidden button{opacity:.35}
.placelist li.pl-preview button{opacity:.7;border-color:#e08a76}
.placelist li.pl-active button{background:#c8432b;color:#fff;border-color:#c8432b;font-weight:700}
.placelist li.pl-past button{opacity:.6}
.maplegend{font-size:.85rem;color:#444;margin:8px 0 0;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}
.lg{display:inline-block;width:22px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:4px}
.lg-town{background:rgba(200,67,43,.25);border:2px solid #c8432b}
.lg-village{background:rgba(46,125,50,.2);border:2px solid #2e7d32}
.lg-river{background:none;border:none;border-top:4px solid #2563eb;height:0}
.lg-road{background:none;border:none;border-top:4px solid #b45309;height:0}
details.terrain{margin:14px 0}
.t3dview{border-radius:10px;overflow:hidden;background:#dfe9ec;min-height:60px}
.t3dview canvas{display:block;width:100%}
.t3dctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px;font-size:.9rem}
.t3dctl button{border:1px solid #1d4e4a;background:#fff;color:#1d4e4a;border-radius:8px;
 padding:5px 12px;cursor:pointer;font-size:.9rem}
.cite{background:#faf8f4;border:1px solid #e3ddd0;border-radius:10px;padding:12px 14px;margin:16px 0;font-size:.92rem}
.cite code{word-break:break-all}
.cite button{border:1px solid #1d4e4a;background:#fff;color:#1d4e4a;border-radius:8px;
 padding:4px 12px;cursor:pointer;font-size:.9rem;margin-left:8px}
nav.prevnext{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:18px 0}
nav.prevnext a{color:#1d4e4a;font-weight:600;text-decoration:none}
#light{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:99;overflow:auto;cursor:zoom-out}
#light img{width:100%;max-width:none}
footer{text-align:center;color:#666;font-size:.85rem;padding:0 16px 32px}
.noresult{display:none;color:#666;text-align:center;padding:24px}
"""

FOOTER = """<footer>地圖底圖 © OpenStreetMap contributors。講稿與音檔由 Muse 製作。</footer>
<div id="light" onclick="this.style.display='none'"><img alt="放大地圖"></div>
<script>
function zoom(src){var l=document.getElementById('light');l.querySelector('img').src=src;l.style.display='block';}
</script>
</body>
</html>
"""


def dynmap_html(e, prefix):
    if not (e.get("places") and (root / e["places"]).exists()):
        return ""
    places = json.loads((root / e["places"]).read_text(encoding="utf-8"))["places"]
    data = {"places": places, "boundary": load_geo(e, "boundary"),
            "villages": load_geo(e, "villages"), "lines": load_geo(e, "lines"),
            "durationSec": e.get("durationSec"), "township": e["township"]}
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    town = html.escape(e["township"])
    return f"""
  <section class="dynmap" data-ep="{e['no']}">
    <div class="maphead"><strong>動態地圖</strong><span class="nowplace">按播放，地名會跟著旁白出現</span>
    <label class="alltoggle"><input type="checkbox" class="showall"> 全部顯示</label></div>
    <div class="mapbox"></div>
    <p class="maplegend"><span class="lg lg-town"></span>{town}範圍
    <span class="lg lg-village"></span>村里輪廓
    <span class="lg lg-river"></span>河流
    <span class="lg lg-road"></span>公路</p>
    <ol class="placelist"></ol>
    <ol class="placelist featurelist"></ol>
    <p class="mapnote">紅色半透明是{town}範圍，綠色半透明是講稿提到的村里輪廓，藍線是河流、棕線是公路（線條為 OpenStreetMap 幾何）。地名、村里和線條快被提到時先淡淡出現，提到時變亮，之後變暗留著；點地名、清單或線條可以跳到那一段。出現時間用講稿位置估計，不是逐字對時。標記位置為近似，尚未逐點驗證對位。底圖 © OpenStreetMap contributors。</p>
  </section>
  <details class="terrain" data-ep="{e['no']}">
    <summary>3D 地形圖（點開載入）</summary>
    <div class="t3dview"></div>
    <div class="t3dctl">
      <button type="button" class="t3dauto">自動旋轉</button>
      <button type="button" class="t3dreset">回正視角</button>
      <label>高度誇張 <input type="range" class="t3dheight" min="0.5" max="3" step="0.1" value="1.5"></label>
    </div>
    <p class="t3dstatus mapnote">點開後載入地形。底圖 © OpenStreetMap contributors，高程 AWS Terrain Tiles。</p>
  </details>
  <script type="application/json" id="data-{e['no']}">{data_json}</script>"""


# ---------- 每集獨立頁 ----------
by_no = sorted(eps, key=lambda x: x["no"])
for i, e in enumerate(by_no):
    prefix = "../../"
    script = (root / e["script"]).read_text(encoding="utf-8").strip()
    paras = "".join(f"<p>{html.escape(p.strip())}</p>"
                    for p in script.split("\n") if p.strip())
    canonical = SITE + e["url"]
    place = html.escape(e["county"] + e["township"])
    title = html.escape(e["title"])
    prev_e = by_no[i - 1] if i > 0 else None
    next_e = by_no[i + 1] if i + 1 < len(by_no) else None
    nav = ['<nav class="prevnext">']
    nav.append(f'<a href="../{prev_e["slug"]}/">← 第 {prev_e["no"]} 集 {html.escape(prev_e["county"]+prev_e["township"])}</a>'
               if prev_e else "<span></span>")
    nav.append(f'<a href="../../">回首頁找鄉鎮</a>')
    nav.append(f'<a href="../{next_e["slug"]}/">第 {next_e["no"]} 集 {html.escape(next_e["county"]+next_e["township"])} →</a>'
               if next_e else "<span></span>")
    nav.append("</nav>")
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>第 {e['no']} 集 {place}｜{title}｜台灣鄉鎮地理人文 Podcast</title>
<meta name="description" content="{place}：{title}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="第 {e['no']} 集 {place}｜{title}">
<meta property="og:description" content="台灣鄉鎮地理人文 Podcast 第 {e['no']} 集，{place}。">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}{e['map']}">
<link rel="alternate" type="application/rss+xml" title="台灣鄉鎮地理人文 Podcast" href="../../feed.xml">
<style>{CSS}</style>
</head>
<body>
<header>
<h1><a href="../../">台灣鄉鎮地理人文 Podcast</a></h1>
<p>每天一個鄉鎮，從地圖出發，看地理怎麼影響人怎麼生活。</p>
</header>
<main>
<article class="ep">
  <div class="meta">第 {e['no']} 集 · {e['date']} · {place} · {html.escape(e.get('duration',''))}</div>
  <h1>{title}</h1>
  <audio controls preload="metadata" src="{prefix}{e['audio']}"></audio>{dynmap_html(e, prefix)}
  <figure>
    <img src="{prefix}{e['map']}" alt="{place}地理位置圖" loading="lazy" onclick="zoom(this.src)">
    <figcaption>{place}地理位置圖（點圖放大）。底圖 © OpenStreetMap contributors；紅色半透明為鄉鎮範圍。景點標記位置為示意，尚未逐點驗證對位。</figcaption>
  </figure>
  <details open><summary>完整講稿</summary><div class="script">{paras}</div></details>
  <div class="cite">引用這一集：<code id="citeurl">{canonical}</code><button type="button" id="copycite">複製連結</button></div>
</article>
{''.join(nav)}
</main>
<script>
document.getElementById('copycite').addEventListener('click',function(){{
  var u=document.getElementById('citeurl').textContent,btn=this;
  function done(){{btn.textContent='已複製';setTimeout(function(){{btn.textContent='複製連結';}},2000);}}
  if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(u).then(done,done);}}
  else{{var t=document.createElement('textarea');t.value=u;document.body.appendChild(t);t.select();
       try{{document.execCommand('copy');}}catch(err){{}}document.body.removeChild(t);done();}}
}});
</script>
<script src="{prefix}assets/map.js"></script>
<script src="{prefix}assets/terrain3d.js"></script>
{FOOTER}"""
    out = root / "ep" / e["slug"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")

# ---------- 首頁：搜尋 + 地圖 + 清單 ----------
cards = []
for e in eps:  # 最新在前
    place = html.escape(e["county"] + e["township"])
    search = html.escape(f"{e['no']} {e['county']} {e['township']} {e['county']}{e['township']} {e['title']}")
    cards.append(f"""
<article class="card" data-no="{e['no']}" data-search="{search}">
  <div class="meta">第 {e['no']} 集 · {e['date']} · {place} · {html.escape(e.get('duration',''))}</div>
  <h2><a href="{e['url']}">{html.escape(e['title'])}</a></h2>
  <a class="go" href="{e['url']}">聽這一集、看地圖與講稿 →</a>
</article>""")

home_data = [{"no": e["no"], "county": e["county"], "township": e["township"],
              "title": e["title"], "date": e["date"], "url": e["url"],
              "lat": e.get("lat"), "lng": e.get("lng"),
              "boundary": load_geo(e, "boundary")} for e in eps]
home_json = json.dumps(home_data, ensure_ascii=False).replace("</", "<\\/")
suggestions = "".join(
    f'<option value="{html.escape(e["county"] + e["township"])}">'
    for e in sorted(eps, key=lambda x: (x["county"], x["township"])))

HOME_JS = """
<script>
(function(){
  var data=JSON.parse(document.getElementById('home-data').textContent);
  var q=document.getElementById('q'),count=document.getElementById('count');
  var cards={};
  document.querySelectorAll('.card').forEach(function(el){cards[el.dataset.no]=el;});
  function norm(s){return (s||'').toLowerCase().replace(/臺/g,'台');}
  function match(e,v){
    if(!v)return true;
    var hay=norm(e.no+' '+e.county+e.township+' '+e.county+' '+e.township+' '+e.title);
    return norm(v).split(/\\s+/).every(function(t){return !t||hay.indexOf(t)>=0;});
  }
  var map=null,layers={};
  function initMap(){
    if(!window.L){document.getElementById('homemap').innerHTML=
      '<p class="mapmsg">地圖載入失敗，請用上面的搜尋盒找鄉鎮。</p>';return;}
    map=L.map('homemap',{scrollWheelZoom:false});
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      {maxZoom:18,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
    data.forEach(function(e){
      if(e.lat==null)return;
      var g=L.layerGroup();
      if(e.boundary){L.geoJSON(e.boundary,{style:{color:'#c8432b',weight:2,
        fillColor:'#c8432b',fillOpacity:.18}}).addTo(g);}
      var m=L.marker([e.lat,e.lng],{icon:L.divIcon({className:'',
        html:'<div class="homopin">'+e.no+'</div>',iconSize:[26,26],iconAnchor:[13,13]})});
      m.bindPopup('<div class="pop"><h3>第 '+e.no+' 集 '+e.county+e.township+'</h3>'+
        '<p>'+e.title+'</p><a href="'+e.url+'">聽這一集 →</a></div>');
      m.addTo(g);g.addTo(map);layers[e.no]=g;
    });
    map.fitBounds([[21.9,119.3],[25.4,122.1]]);
    apply();
  }
  function apply(){
    var v=q.value.trim(),shown=0,pts=[];
    data.forEach(function(e){
      var ok=match(e,v);
      if(cards[e.no])cards[e.no].style.display=ok?'':'none';
      if(map&&layers[e.no]){
        if(ok){if(!map.hasLayer(layers[e.no]))layers[e.no].addTo(map);
               if(e.lat!=null)pts.push([e.lat,e.lng]);}
        else if(map.hasLayer(layers[e.no]))map.removeLayer(layers[e.no]);
      }
      if(ok)shown++;
    });
    count.textContent=v?('找到 '+shown+' 集'):( '共 '+data.length+' 集，點地圖上的數字或在下面選一集。');
    document.getElementById('none').style.display=shown?'none':'block';
    if(map&&v&&pts.length){map.fitBounds(L.latLngBounds(pts).pad(0.35),{maxZoom:11});}
    else if(map&&!v){map.fitBounds([[21.9,119.3],[25.4,122.1]]);}
    var url=v?('?q='+encodeURIComponent(v)):location.pathname;
    history.replaceState(null,'',url);
  }
  q.addEventListener('input',apply);
  var init=new URLSearchParams(location.search).get('q');
  if(init)q.value=init;
  apply();
  var css=document.createElement('link');css.rel='stylesheet';
  css.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';document.head.appendChild(css);
  var js=document.createElement('script');js.src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
  js.onload=initMap;js.onerror=initMap;document.head.appendChild(js);
})();
</script>
"""

home = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>台灣鄉鎮地理人文 Podcast</title>
<meta name="description" content="每天一個台灣鄉鎮，從地圖看地理與人文。用地圖或搜尋找已介紹的鄉鎮。">
<link rel="canonical" href="{SITE}">
<link rel="alternate" type="application/rss+xml" title="台灣鄉鎮地理人文 Podcast" href="feed.xml">
<style>{CSS}</style>
</head>
<body>
<header>
<h1>台灣鄉鎮地理人文 Podcast</h1>
<p>每天一個鄉鎮，從地圖出發，看地理怎麼影響人怎麼生活。共 {len(eps)} 集。</p>
</header>
<main>
<input id="q" type="search" list="towns" placeholder="搜尋已介紹的鄉鎮、縣市或標題，例如：福興、彰化、濕地" aria-label="搜尋鄉鎮">
<datalist id="towns">{suggestions}</datalist>
<p id="count"></p>
<div id="homemap" aria-label="已介紹鄉鎮地圖"></div>
{''.join(cards)}
<p class="noresult" id="none">還沒有這一集。換個鄉鎮或縣市試試。</p>
</main>
<script type="application/json" id="home-data">{home_json}</script>
{HOME_JS}
{FOOTER}"""
(root / "index.html").write_text(home, encoding="utf-8")

# ---------- RSS + sitemap ----------
tz = timezone(timedelta(hours=8))
items = []
for e in eps:
    audio_path = root / e["audio"]
    size = audio_path.stat().st_size if audio_path.exists() else 0
    pub = format_datetime(datetime.fromisoformat(e["date"] + "T17:00:00").replace(tzinfo=tz))
    items.append(f"""  <item>
    <title>第 {e['no']} 集 {html.escape(e['county']+e['township'])}｜{html.escape(e['title'])}</title>
    <link>{SITE}{e['url']}</link>
    <guid isPermaLink="true">{SITE}{e['url']}</guid>
    <pubDate>{pub}</pubDate>
    <description>{html.escape(e['county']+e['township'])}：{html.escape(e['title'])}</description>
    <enclosure url="{SITE}{e['audio']}" length="{size}" type="audio/mpeg"/>
  </item>""")
feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>台灣鄉鎮地理人文 Podcast</title>
  <link>{SITE}</link>
  <description>每天一個台灣鄉鎮，從地圖看地理與人文。</description>
  <language>zh-Hant-TW</language>
{chr(10).join(items)}
</channel>
</rss>
"""
(root / "feed.xml").write_text(feed, encoding="utf-8")

urls = [f"  <url><loc>{SITE}</loc></url>"] + [
    f"  <url><loc>{SITE}{e['url']}</loc><lastmod>{e['date']}</lastmod></url>"
    for e in by_no]
(root / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")

print(f"index.html + {len(eps)} episode pages + feed.xml + sitemap.xml written")
for e in by_no:
    print(e["no"], SITE + e["url"], e.get("lat"), e.get("lng"))
