# 台灣鄉鎮地理人文 Podcast（tw_towns）

每天一個台灣鄉鎮，從地圖看地理與人文。靜態網站，部署在 GitHub Pages：
https://sekewei.github.io/tw_towns/

首頁有搜尋輸入盒與全台地圖（已介紹鄉鎮以集數標記＋紅色範圍顯示，點標記
或清單進該集；搜尋同時篩清單與地圖，網址帶 `?q=` 可分享搜尋結果）。
每集有獨立頁 `ep/<slug>/`（例：https://sekewei.github.io/tw_towns/ep/001-manzhou/），
供外部引用，頁內有「複製連結」與上一集／下一集；另有 `feed.xml`（RSS）
與 `sitemap.xml`。每集頁有：播放器、**動態地圖**（Leaflet + OpenStreetMap，地名、綠色村里透明
輪廓、藍色河流線、棕色公路線跟著旁白進度預告／亮起／變暗，可點地名、
清單或線條跳段，有「全部顯示」和圖例）、**3D 地形圖**
（three.js + AWS Terrain Tiles 高程 + OSM 貼圖，村里輪廓與河流／公路線
貼著地形同步亮暗，點開才載入，可旋轉／縮放／調高度誇張）、
地理位置圖 PNG、完整講稿。

## 結構

- `index.html` — 首頁：搜尋＋地圖＋清單（由 `scripts/build.py` 產生，不要直接手改）
- `ep/<slug>/index.html` — 每集獨立頁（build 產生；slug = 音檔檔名去副檔名，
  一經發布不要改，外部引用靠它）
- `feed.xml`、`sitemap.xml` — RSS 與網站地圖（build 產生）
- `episodes.json` — 集數清單（最新在最前面；build 會補 slug/url/lat/lng）
- `episodes/` — 每集的 MP3、地理位置圖 PNG、講稿 TXT、地名資料、鄉鎮界線、
  村里輪廓、河流／公路線條
  - 命名：`NNN-<slug>.mp3`、`NNN-<slug>-map.png`、`NNN-<slug>-script.txt`、
    `NNN-<slug>-places.json`、`NNN-<slug>-boundary.geojson`、
    `NNN-<slug>-villages.geojson`、`NNN-<slug>-lines.geojson`
- `assets/map.js` — 動態地圖（Leaflet 由 CDN 載入，捲到該集才初始化）
- `assets/terrain3d.js` — 3D 地形圖（three.js 由 CDN 載入，點開才初始化）
- `scripts/build.py` — 從 `episodes.json`、講稿、places、boundary、villages、
  lines 產生首頁、每集獨立頁、feed.xml、sitemap.xml，並把 slug/url/lat/lng
  補回 episodes.json（lat/lng 為鄉鎮最大陸塊形心）
- `.github/workflows/deploy.yml` — push 到 `main` 時自動部署 GitHub Pages

## 地名資料格式（NNN-<slug>-places.json）

```json
{
  "episode": 4,
  "county": "範例縣",
  "township": "範例鄉",
  "note": "frac = 地名在講稿第一次出現位置 / 講稿長度；出現時間估計 = frac × 音檔秒數",
  "places": [
    {"name": "範例村", "lat": 23.12345, "lng": 120.12345, "frac": 0.1234, "source": "座標來源"}
  ]
}
```

- `places` 依講稿第一次提到的順序排（frac 由小到大）。
- `frac`：地名在講稿第一次出現的字元位置 ÷ 講稿總字數。出現時間是估計，
  不是逐字對時，頁面上有註明。
- 座標要查證（製圖腳本 pts 或 OSM Nominatim），查不到就不要放，不要猜。
- `NNN-<slug>-boundary.geojson`：該鄉鎮的界線 Feature（GeoJSON，
  座標 [lng, lat]），可從內政部鄉鎮市區界線資料抽出單一鄉鎮。
- `NNN-<slug>-villages.geojson`：講稿提到的村里輪廓 FeatureCollection，
  每個 Feature 的 properties 是 `{name, frac}`（frac 同上）。來源是內政部
  村里界線資料（`village-boundaries.geojson`），只抽該鄉鎮被講稿提到的村里，
  座標簡化到約 25 公尺。注意資料裡村名可能和講稿寫法不同
  （例：資料「响林村」、講稿「響林村」），比對時要處理異體字。
- `NNN-<slug>-lines.geojson`：講稿提到的河流／公路線條 FeatureCollection，
  properties 是 `{name, kind: "river"|"road", frac}`，geometry 是
  LineString／MultiLineString。來源是 OpenStreetMap（Overpass API 查
  waterway 名稱、highway ref；台灣省道／縣道 ref 是純數字，如台8線
  ref="8"、縣道200號 ref="200"），裁到鄉鎮範圍附近並簡化。
  OSM 查不到的河流／公路就不要放，不要手繪假線（例：米崙溪、麥嶼厝溪
  在 OSM 沒有對應水道名稱，未收錄）。

## 新增一集

1. 把新集的 MP3、地圖 PNG、講稿 TXT、places.json、boundary.geojson、
   villages.geojson、lines.geojson 放進 `episodes/`，用上面的命名。
2. 在 `episodes.json` 最前面加一筆（no、date、county、township、title、
   audio、map、script、duration、places、boundary、villages、lines、
   durationSec）。
   `durationSec` 是 MP3 秒數（ffprobe 量），動態地圖估計時間要用。
3. 跑 `python3 scripts/build.py` 重新產生首頁、該集獨立頁、feed.xml、sitemap.xml。
4. 把新檔案、`episodes.json`、`index.html`、`ep/<slug>/index.html`、
   `feed.xml`、`sitemap.xml` push 到 `main`，GitHub Actions 會自動部署。
   新集獨立連結就是 `https://sekewei.github.io/tw_towns/ep/<slug>/`。

## 注意

- 每集約 11 MB（MP3 約 9 MB＋地圖約 2 MB）。368 集約 4 GB，會超過
  GitHub Pages 建議的 1 GB 上限；集數變多時需要把舊集音檔移到別處，
  或只保留最近的集數。
- 地圖底圖 © OpenStreetMap contributors；3D 高程來自 AWS Terrain Tiles。
  圖上標記位置為近似，尚未逐點驗證對位。
- 動態地圖與 3D 地形圖需要網路載入 CDN 程式與圖磚；載入失敗時頁面會
  顯示說明，靜態地理位置圖照常可看。
