# HANDOFF.md — 台灣旺萊生技（Wanglai）跨電腦對話交接紀錄

> 最後更新：2026-12-16 ｜ 對應基準 Commit：`a7f9a38`（`main`）

---

## 一、本機對話已完成的重要項目

1. **紙吸管實測影片與文案上架**
   - `static/videos/cg_straw_8h.mp4`（09:00–17:00 珍奶 8 小時耐泡實測）
   - `static/videos/cg_straw_compost.mp4`（100% 家庭堆肥分解）
   - 首頁新增「Bossway 專利單張熱壓技術 × 影音實測」專區與 5 大賣點文案；產品中心 `WL-PS-12` 與 `WL-PS-06` 同步綁定影片。
2. **1200W 成型機 1:1 實機 3D CG 動畫**
   - 依實機照生成 3D CG 渲染圖 `static/images/cg/cg_machine_3d_wide.png`
   - 合成 1080p 運鏡動畫＋中文語音旁白 `static/videos/cg_machine_real3d.mp4`（已嵌入成型機分頁與 FB 發文素材庫）。
3. **關廟日曬 3Q 養生蕎麥麵完整補齊**
   - 首頁「🍜 關廟日曬麵 5 道工藝」分頁補上三款口味實拍縮圖（原味／薑黃／3Q 綜合）、精準秤重包裝實拍，以及「火龍果／薑黃／抹茶」三大食材營養益處卡片；產品規格四語系同步更新。
4. **官方社群全面串接**
   - **官方 LINE（`@742mmdwz`）**：`https://lin.ee/uocyRne`（右下懸浮按鈕、首頁 CTA、關於我們、RFQ 側欄、頁尾、AI 客服）。
   - **Facebook 官方粉絲專頁**：`https://www.facebook.com/profile.php?id=61597380750795&locale=zh_TW`
   - **Meta Graph API 真正粉專 Page ID**：`1559067233948543`（名稱：`台灣旺萊生技股份有限公司`）。
5. **Facebook 粉專自動發圖文／影片系統（Meta Graph API v21.0）**
   - Python 版後端 `services/facebook_service.py` ＋ `/admin`「📘 FB 粉專自動發文」分頁 ＋ CLI 工具 `fb_autopost.py`（支援純文字、單圖、多圖輪播、MP4 影片、立即發布與排程發布）。
   - PHP 方案 A 版（`build_nss_dist.py`）亦已同步補齊原生 PHP cURL 版 FB 自動發文，且支援透過 `PHP_BASE_URL` 彈性切換子網域根目錄（`/`）或子資料夾。
6. **Render 免費空間防休眠＋雲端備份**
   - `config.py` 自動讀取 `RENDER_EXTERNAL_URL`，每 480 秒自我 ping `/ping`，`/api/health` 回報保活狀態。
   - Render 已設定 `GITHUB_TOKEN` 與 `GITHUB_REPO`，自動備份 CRM 資料庫、附件與設定至 `cloud-backup` 分支（重啟自動還原）。
   - 本機另有 `.github/workflows/keep-alive.yml` 外部定時喚醒範本（因 PAT 無 workflow scope 未推入 repo，需要時可於 GitHub 網頁版貼上）。
7. **設計系統文件化**
   - 建立 `DESIGN.md`（象牙米白＋深祖母綠＋旺萊金＋官方 LINE 綠規範、四語字體、元件與未來 B2B／B2C 雙站分流指南）。

---

## 二、與旺萊董事長／資訊公司目前的商務與技術進度

- **報價方向（提供程式＋官 LINE＋FB 粉專整套買斷，100% 歸屬旺萊生技）**：
  - 方案一（單一整合旗艦官網＋社群整合）：NT\$ 80,000
  - 方案二（B2B 環保科技站＋B2C 農產酒品站 雙站分流＋社群整合）：NT\$ 120,000
- **部署策略（已選定方案 A — 獨立 PHP 環境）**：
  - 原資訊公司（振家）僅開放 WordPress 文章更新權限，不建議動到舊站。
  - 已整理好「方案 A 主機規格需求」請對方確認：**獨立子網域（如 `eco.tw0909.com`）或子資料夾 ＋ PHP 7.4/8.x（`curl`/`json`/`fileinfo`）＋ `.htaccess`（`mod_rewrite`）＋ SSL ＋ 該獨立目錄 FTP 權限**。
  - 另一台電腦已完成 Phase 1（效能／WebP／Lazy-load）、Phase 2（四語系／SEO／sitemap）、Phase 3（快速索樣 RFQ／手機浮動 CTA／增量 FTP 部署），皆已合併至 `main`（`a7f9a38`）。

---

## 三、待辦事項（Next Steps）

1. **Facebook 永久 Token 替換**：先前測試用的短效 Token（2 小時效期）需於 Meta Access Token Debugger 延伸並透過 `me/accounts` 換取**永不過期 Page Access Token**，貼回 `/admin` →「📘 FB 粉專自動發文」儲存（自動備份至 `cloud-backup`）。
2. **等待旺萊資訊公司回覆 FTP 與子網域資訊**：取得後執行 `PHP_BASE_URL=/ python build_nss_dist.py`（或指定子資料夾路徑）並透過 `deploy_nss_ftp.py` 增量上傳上線。
3. **確認 `tw0909.com` 網域所有權**：確保未來舊約到期時可無痛切換主網域 DNS。
