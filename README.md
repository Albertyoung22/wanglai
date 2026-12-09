# 台灣旺萊生技股份有限公司 — 企業級高質感形象官網暨智慧詢價管理平台

**TAIWAN WANG LAI BIOTECH CO., LTD.**（[www.tw0909.com](https://www.tw0909.com)）

## 核心架構與功能亮點

1. **前後端混合架構（Flask + Gunicorn + pywebview + SSR/SPA）**
   - 後端採用 Python Flask，搭配 Gunicorn (`Procfile` / `render.yaml`) 支援一鍵雲端部署，並提供 `desktop_app.py` 透過 `pywebview` 封裝為原生桌面應用程式。
   - 前端採 SSR + SPA 混合路由：`/`、`/products`、`/tools`、`/certifications`、`/about`、`/rfq` 皆具獨立 URL、專屬 SEO Meta 與 JSON-LD 結構化資料，點擊導覽列使用 History API 無刷新流暢切換。
   - 全站融入可愛 3D CG 吉祥物插畫（旺萊寶系列），兼具國際生技工藝質感與親和力。

2. **核心互動功能模組**
   - **產品與規格檢索中心**：多分類篩選、即時關鍵字搜尋、規格詳情彈窗、單品語音介紹與一鍵加入詢價清單。
   - **智慧規格試算與 ESG 減塑工具**：即時計算 6mm/8mm/12mm 吸管報價、裝箱數、塑膠廢棄物減量與碳排節省，一鍵帶入 RFQ 詢價單。
   - **四國語言即時切換（i18n）**：完整支援繁體中文、英文、日文、韓文。
   - **Edge TTS 神經語音導覽**：整合 `edge-tts` 與本地 SHA-256 音訊快取。
   - **旺萊寶 AI 智慧客服**：右下角浮動視窗，支援多語系 FAQ 與產品推薦。
   - **線上智慧詢價單（RFQ）**：多品項清單與附件圖檔/規格書上傳（最大 16MB）。

3. **業務管理後台（Admin CRM）與雲端防遺失機制**
   - 路徑 `/admin`，採 HMAC 簽章 Cookie 驗證（預設密碼：`wanglai2026`，可由環境變數 `ADMIN_PASSWORD` 覆寫）。
   - 支援檢視詢價單、修改處理狀態與備註、下載附件、匯出 UTF-8 CSV 報表、線上設定 SMTP 郵件通知參數。
   - **雲端資料持久化**：支援 GitHub `cloud-backup` 分支自動備份（附 `[skip ci]`）與冷啟動自動還原，並相容外部 PostgreSQL (`DATABASE_URL`) 與 Google Sheets 同步。
   - 內建 `/api/health` 健康檢查與背景 Keep-Alive 防休眠機制。

## 快速啟動

### 1. 本機 Web 伺服器
```bash
python app.py
# 開啟 http://127.0.0.1:5000/ （業務後台：http://127.0.0.1:5000/admin）
```

### 2. 原生桌面端應用程式（pywebview）
```bash
python desktop_app.py
```

### 3. 雲端生產部署（Gunicorn）
```bash
gunicorn app:app --bind 0.0.0.0:5000 --workers 2 --threads 4 --timeout 120
```
