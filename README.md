# 台灣鄉鎮地理人文 Podcast（tw_towns）

每天一個台灣鄉鎮，從地圖看地理與人文。靜態網站，部署在 GitHub Pages：
https://sekewei.github.io/tw_towns/

## 結構

- `index.html` — 首頁（由 `scripts/build.py` 產生，不要直接手改）
- `episodes.json` — 集數清單（最新在最前面）
- `episodes/` — 每集的 MP3、地理位置圖 PNG、講稿 TXT
  - 命名：`NNN-<slug>.mp3`、`NNN-<slug>-map.png`、`NNN-<slug>-script.txt`
- `scripts/build.py` — 從 `episodes.json` 與講稿產生 `index.html`
- `.github/workflows/deploy.yml` — push 到 `main` 時自動部署 GitHub Pages

## 新增一集

1. 把新集的 MP3、地圖 PNG、講稿 TXT 放進 `episodes/`，用上面的命名。
2. 在 `episodes.json` 最前面加一筆（no、date、county、township、title、audio、map、script、duration）。
3. 跑 `python3 scripts/build.py` 重新產生 `index.html`。
4. 把新檔案、`episodes.json`、`index.html` push 到 `main`，GitHub Actions 會自動部署。

## 注意

- 每集約 11 MB（MP3 約 9 MB＋地圖約 2 MB）。368 集約 4 GB，會超過 GitHub Pages 建議的 1 GB 上限；集數變多時需要把舊集音檔移到別處，或只保留最近的集數。
- 地圖底圖 © OpenStreetMap contributors。圖上景點標記位置為示意，尚未逐點驗證對位。
