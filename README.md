# 台灣鄉鎮地理人文 Podcast（tw_towns）

每天一個台灣鄉鎮，從地圖看地理與人文。靜態網站，部署在 GitHub Pages：
https://sekewei.github.io/tw_towns/

每集有：播放器、**動態地圖**（Leaflet + OpenStreetMap，地名跟著旁白進度
預告／亮起／變暗，可點地名跳段，有「全部顯示」）、**3D 地形圖**
（three.js + AWS Terrain Tiles 高程 + OSM 貼圖，點開才載入，可旋轉／縮放／
調高度誇張）、地理位置圖 PNG、完整講稿。

## 結構

- `index.html` — 首頁（由 `scripts/build.py` 產生，不要直接手改）
- `episodes.json` — 集數清單（最新在最前面）
- `episodes/` — 每集的 MP3、地理位置圖 PNG、講稿 TXT、地名資料、鄉鎮界線
  - 命名：`NNN-<slug>.mp3`、`NNN-<slug>-map.png`、`NNN-<slug>-script.txt`、
    `NNN-<slug>-places.json`、`NNN-<slug>-boundary.geojson`
- `assets/map.js` — 動態地圖（Leaflet 由 CDN 載入，捲到該集才初始化）
- `assets/terrain3d.js` — 3D 地形圖（three.js 由 CDN 載入，點開才初始化）
- `scripts/build.py` — 從 `episodes.json`、講稿、places、boundary 產生 `index.html`
  （places 與 boundary 會內嵌進 index.html，頁面不用再抓資料檔）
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

## 新增一集

1. 把新集的 MP3、地圖 PNG、講稿 TXT、places.json、boundary.geojson 放進
   `episodes/`，用上面的命名。
2. 在 `episodes.json` 最前面加一筆（no、date、county、township、title、
   audio、map、script、duration、places、boundary、durationSec）。
   `durationSec` 是 MP3 秒數（ffprobe 量），動態地圖估計時間要用。
3. 跑 `python3 scripts/build.py` 重新產生 `index.html`。
4. 把新檔案、`episodes.json`、`index.html` push 到 `main`，
   GitHub Actions 會自動部署。

## 注意

- 每集約 11 MB（MP3 約 9 MB＋地圖約 2 MB）。368 集約 4 GB，會超過
  GitHub Pages 建議的 1 GB 上限；集數變多時需要把舊集音檔移到別處，
  或只保留最近的集數。
- 地圖底圖 © OpenStreetMap contributors；3D 高程來自 AWS Terrain Tiles。
  圖上標記位置為近似，尚未逐點驗證對位。
- 動態地圖與 3D 地形圖需要網路載入 CDN 程式與圖磚；載入失敗時頁面會
  顯示說明，靜態地理位置圖照常可看。
- 目前網頁版沒有 Space 版的河流／道路線圖徵和村里透明輪廓。
