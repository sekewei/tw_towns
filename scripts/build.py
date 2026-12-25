#!/usr/bin/env python3
"""從 episodes.json + episodes/*-script.txt + *-places.json + *-boundary.geojson
+ *-villages.geojson + *-lines.geojson 產生 index.html。
新增一集：把 mp3/map/script/places/boundary/villages/lines 放進 episodes/，在 episodes.json
最前面加一筆（含 places、boundary、villages、lines、durationSec），跑 python3 scripts/build.py，再 push。
資料格式見 README.md；沒有 places 的集數只顯示靜態地理位置圖。"""
import html, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
eps = json.loads((root / "episodes.json").read_text(encoding="utf-8"))
cards = []
for e in eps:
    script = (root / e["script"]).read_text(encoding="utf-8").strip()
    paras = "".join(f"<p>{html.escape(p.strip())}</p>" for p in script.split("\n") if p.strip())
    search = html.escape(f"{e['county']} {e['township']} {e['title']}")
    dyn = ""
    if e.get("places") and (root / e["places"]).exists():
        places = json.loads((root / e["places"]).read_text(encoding="utf-8"))["places"]
        boundary = None
        if e.get("boundary") and (root / e["boundary"]).exists():
            boundary = json.loads((root / e["boundary"]).read_text(encoding="utf-8"))
        def load_geo(key):
            if e.get(key) and (root / e[key]).exists():
                return json.loads((root / e[key]).read_text(encoding="utf-8"))
            return None
        data = {"places": places, "boundary": boundary,
                "villages": load_geo("villages"), "lines": load_geo("lines"),
                "durationSec": e.get("durationSec"), "township": e["township"]}
        data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        dyn = f"""
  <section class="dynmap" data-ep="{e['no']}">
    <div class="maphead"><strong>動態地圖</strong><span class="nowplace">按播放，地名會跟著旁白出現</span>
    <label class="alltoggle"><input type="checkbox" class="showall"> 全部顯示</label></div>
    <div class="mapbox"></div>
    <p class="maplegend"><span class="lg lg-town"></span>{html.escape(e['township'])}範圍
    <span class="lg lg-village"></span>村里輪廓
    <span class="lg lg-river"></span>河流
    <span class="lg lg-road"></span>公路</p>
    <ol class="placelist"></ol>
    <ol class="placelist featurelist"></ol>
    <p class="mapnote">紅色半透明是{html.escape(e['township'])}範圍，綠色半透明是講稿提到的村里輪廓，藍線是河流、棕線是公路（線條為 OpenStreetMap 幾何）。地名、村里和線條快被提到時先淡淡出現，提到時變亮，之後變暗留著；點地名、清單或線條可以跳到那一段。出現時間用講稿位置估計，不是逐字對時。標記位置為近似，尚未逐點驗證對位。底圖 © OpenStreetMap contributors。</p>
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
    cards.append(f"""
<article class="ep" data-search="{search}">
  <div class="meta">第 {e['no']} 集 · {e['date']} · {html.escape(e['county'])}{html.escape(e['township'])} · {html.escape(e.get('duration',''))}</div>
  <h2>{html.escape(e['title'])}</h2>
  <audio controls preload="metadata" src="{e['audio']}"></audio>{dyn}
  <figure>
    <img src="{e['map']}" alt="{html.escape(e['county']+e['township'])}地理位置圖" loading="lazy" onclick="zoom(this.src)">
    <figcaption>{html.escape(e['county'])}{html.escape(e['township'])}地理位置圖（點圖放大）。底圖 © OpenStreetMap contributors；紅色半透明為鄉鎮範圍。景點標記位置為示意，尚未逐點驗證對位。</figcaption>
  </figure>
  <details><summary>完整講稿</summary><div class="script">{paras}</div></details>
</article>""")
page = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>台灣鄉鎮地理人文 Podcast</title>
<meta name="description" content="每天一個台灣鄉鎮，從地圖看地理與人文。">
<style>
body{{font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;margin:0;background:#f6f4ef;color:#222;line-height:1.7}}
header{{background:#1d4e4a;color:#fff;padding:28px 20px}}
header h1{{margin:0 0 6px;font-size:1.6rem}} header p{{margin:0;opacity:.9}}
main{{max-width:820px;margin:0 auto;padding:20px 16px 48px}}
#q{{width:100%;box-sizing:border-box;padding:12px 14px;font-size:1rem;border:1px solid #bbb;border-radius:10px;margin:6px 0 18px}}
.ep{{background:#fff;border-radius:14px;padding:20px;margin-bottom:22px;box-shadow:0 1px 5px rgba(0,0,0,.08)}}
.meta{{color:#1d4e4a;font-size:.9rem;font-weight:600}}
.ep h2{{margin:6px 0 12px;font-size:1.25rem;line-height:1.45}}
audio{{width:100%}}
figure{{margin:14px 0}} figure img{{width:100%;border-radius:10px;cursor:zoom-in}}
figcaption{{font-size:.85rem;color:#555;margin-top:6px}}
details summary{{cursor:pointer;font-weight:600;color:#1d4e4a}}
.script p{{margin:.6em 0}}
.dynmap{{margin:14px 0}}
.maphead{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}}
.maphead .nowplace{{color:#555;font-size:.9rem;flex:1}}
.alltoggle{{font-size:.9rem;cursor:pointer}}
.mapbox{{height:420px;border-radius:10px;overflow:hidden;background:#e8eef0;z-index:0}}
@media(max-width:600px){{.mapbox{{height:340px}}}}
.mapmsg{{padding:20px;color:#555}}
.mapnote{{font-size:.85rem;color:#555;margin:8px 0 0}}
.pinwrap{{background:none;border:none}}
.pin{{display:flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;
 background:#c8432b;color:#fff;font-size:12px;font-weight:700;border:2px solid #fff;
 box-shadow:0 1px 4px rgba(0,0,0,.4);transition:opacity .4s,transform .4s,background .4s}}
.pin-preview{{opacity:.45;background:#e08a76}}
.pin-active{{opacity:1;transform:scale(1.45);background:#a82c14}}
.pin-past{{opacity:.55;background:#8a6a60}}
.pin-hidden{{opacity:0}}
.placelist{{list-style:none;display:flex;flex-wrap:wrap;gap:6px;padding:0;margin:10px 0 0}}
.placelist li button{{border:1px solid #ccc;background:#faf8f4;border-radius:999px;
 padding:3px 10px;font-size:.85rem;cursor:pointer;color:#333}}
.placelist li.pl-hidden button{{opacity:.35}}
.placelist li.pl-preview button{{opacity:.7;border-color:#e08a76}}
.placelist li.pl-active button{{background:#c8432b;color:#fff;border-color:#c8432b;font-weight:700}}
.placelist li.pl-past button{{opacity:.6}}
.maplegend{{font-size:.85rem;color:#444;margin:8px 0 0;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}}
.lg{{display:inline-block;width:22px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:4px}}
.lg-town{{background:rgba(200,67,43,.25);border:2px solid #c8432b}}
.lg-village{{background:rgba(46,125,50,.2);border:2px solid #2e7d32}}
.lg-river{{background:none;border:none;border-top:4px solid #2563eb;height:0}}
.lg-road{{background:none;border:none;border-top:4px solid #b45309;height:0}}
details.terrain{{margin:14px 0}}
.t3dview{{border-radius:10px;overflow:hidden;background:#dfe9ec;min-height:60px}}
.t3dview canvas{{display:block;width:100%}}
.t3dctl{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px;font-size:.9rem}}
.t3dctl button{{border:1px solid #1d4e4a;background:#fff;color:#1d4e4a;border-radius:8px;
 padding:5px 12px;cursor:pointer;font-size:.9rem}}
#light{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:99;overflow:auto;cursor:zoom-out}}
#light img{{width:100%;max-width:none}}
footer{{text-align:center;color:#666;font-size:.85rem;padding:0 16px 32px}}
.noresult{{display:none;color:#666;text-align:center;padding:24px}}
</style>
</head>
<body>
<header>
<h1>台灣鄉鎮地理人文 Podcast</h1>
<p>每天一個鄉鎮，從地圖出發，看地理怎麼影響人怎麼生活。共 {len(eps)} 集。</p>
</header>
<main>
<input id="q" type="search" placeholder="搜尋鄉鎮、縣市或標題，例如：福興、彰化、濕地" aria-label="搜尋集數">
{''.join(cards)}
<p class="noresult" id="none">沒有符合的集數。</p>
</main>
<footer>地圖底圖 © OpenStreetMap contributors。講稿與音檔由 Muse 製作。</footer>
<div id="light" onclick="this.style.display='none'"><img alt="放大地圖"></div>
<script>
function zoom(src){{var l=document.getElementById('light');l.querySelector('img').src=src;l.style.display='block';}}
var q=document.getElementById('q');
q.addEventListener('input',function(){{
  var v=q.value.trim();var shown=0;
  document.querySelectorAll('.ep').forEach(function(el){{
    var ok=!v||el.dataset.search.indexOf(v)>=0;
    el.style.display=ok?'':'none';if(ok)shown++;
  }});
  document.getElementById('none').style.display=shown?'none':'block';
}});
</script>
<script src="assets/map.js"></script>
<script src="assets/terrain3d.js"></script>
</body>
</html>
"""
(root / "index.html").write_text(page, encoding="utf-8")
print(f"index.html written, {len(eps)} episodes, {len(page.encode())} bytes")
