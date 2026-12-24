#!/usr/bin/env python3
"""從 episodes.json + episodes/*-script.txt 產生 index.html。
新增一集：把 mp3/map/script 放進 episodes/，在 episodes.json 最前面加一筆，跑 python3 scripts/build.py，再 push。"""
import html, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
eps = json.loads((root / "episodes.json").read_text(encoding="utf-8"))
cards = []
for e in eps:
    script = (root / e["script"]).read_text(encoding="utf-8").strip()
    paras = "".join(f"<p>{html.escape(p.strip())}</p>" for p in script.split("\n") if p.strip())
    search = html.escape(f"{e['county']} {e['township']} {e['title']}")
    cards.append(f"""
<article class="ep" data-search="{search}">
  <div class="meta">第 {e['no']} 集 · {e['date']} · {html.escape(e['county'])}{html.escape(e['township'])} · {html.escape(e.get('duration',''))}</div>
  <h2>{html.escape(e['title'])}</h2>
  <audio controls preload="metadata" src="{e['audio']}"></audio>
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
#light{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:9;overflow:auto;cursor:zoom-out}}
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
</body>
</html>
"""
(root / "index.html").write_text(page, encoding="utf-8")
print(f"index.html written, {len(eps)} episodes, {len(page.encode())} bytes")
