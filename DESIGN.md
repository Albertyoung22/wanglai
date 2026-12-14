# DESIGN.md — 台灣旺萊生技（Taiwan Wang Lai Biotech）設計系統與介面規範

> 本文件為本專案的唯一視覺設計規範（Single Source of Truth）。凡新增頁面、調整版面、或未來拆分 **B2B 環保科技站** 與 **B2C 農產酒品站** 時，皆應嚴格遵循本規範，確保視覺一致、專業高級且不走鐘。

---

## 1. 品牌視覺定位（Visual Direction）

- **風格關鍵字**：`Warm Biotech Elegance`（溫潤生技 × 在地職人 × 國際認證信任感）
- **核心原則**：
  - **拒絕冷冰冰的工業模板**：用象牙米白（`#fbfaf5`）與柔霧綠（`#f2f7f3`）取代死白與深灰，傳遞「對人體安全、對土地友善」的品牌溫度。
  - **視覺層次清楚、零雜訊**：每個區塊只聚焦一個主訊息（Single-Focus Editorial Rhythm），不塞滿閃爍廣告或過多裝飾框線。
  - **影音優先、實拍佐證**：用 3D 吉祥物「旺萊寶」與實測短影音吸引目光，再用原站實拍圖、認證正本與對比數據建立 B2B 採購信任。

---

## 2. 色彩系統（Color Tokens）

所有元件**必須使用 CSS 變數**（定義於 `static/css/style.css` `:root`），禁止隨意寫死無關色碼：

| 用途 | CSS Variable | 色碼 | 使用場景 |
| :--- | :--- | :--- | :--- |
| 頁面主底色 | `--bg-ivory` | `#fbfaf5` | 全站背景、暖白基底 |
| 區隔區塊底色 | `--bg-tinted` | `#f2f7f3` | 交替區塊背景（與主底色交錯形成節奏） |
| 卡片純白表面 | `--surface` | `#ffffff` | 產品卡、試算卡、表單卡、Modal |
| 主文字（深墨綠） | `--ink` | `#102a22` | 正文、數據數值（比純黑 `#000` 更溫潤） |
| 次文字（柔霧綠灰） | `--ink-soft` | `#476258` | 副標、說明文字、Meta 資訊 |
| 品牌主色（深祖母綠） | `--emerald-deep` | `#0f3d2e` | 主標題、主按鈕、導覽強調、頁尾深色塊 |
| 品牌輔色（生機綠） | `--emerald` | `#15803d` | Hover 狀態、SKU 標籤、互動重點 |
| 亮點綠 | `--emerald-bright` | `#22c55e` | 在線狀態點、語音播放指示 |
| 品牌點綴（旺萊金） | `--gold` | `#eab308` | 吉祥物外框、次要 CTA（RFQ）、焦點徽章 |
| 深金色 | `--gold-deep` | `#b45309` | 金色漸層與深色文字對比 |
| 邊框色 | `--border` | `#dce7e0` | 卡片外框、分隔線、輸入框邊線 |
| 官方 LINE 專屬綠 | *(component)* | `#06c755` / `#05b34c` | 僅限官方 LINE `@742mmdwz` 按鈕與懸浮鍵 |

### 漸層規範（克制使用）
- **Hero 背景光暈**：雙重極淡徑向漸層（右上淡金 `#fef9c3` + 左下淡綠 `#dcfce7`），保持通透感。
- **標題重點字（`.accent-text`）**：`linear-gradient(120deg, #15803d 0%, #ca8a04 100%)`
- **深色高轉換 CTA 區塊**：`linear-gradient(120deg, #0f3d2e 0%, #14532d 100%)` 配 `#fef08a` 標題與純白內文。

---

## 3. 字體與排版系統（Typography）

- **四語系字體堆疊**（繁中 / 英文 / 日文 / 韓文無縫對齊）：
  ```css
  font-family: "Plus Jakarta Sans", "Noto Sans TC", "Noto Sans JP", "Noto Sans KR", -apple-system, BlinkMacSystemFont, sans-serif;
  ```
- **字級與行高層級**：
  - **Hero 主標（`.hero-title`）**：`clamp(2.1rem, 4vw, 3.25rem)`、`font-weight: 800`、`line-height: 1.18`、`letter-spacing: -0.02em`
  - **區塊大標（`.section-title`）**：`clamp(1.5rem, 2.6vw, 2.15rem)`、`font-weight: 800`、`color: var(--emerald-deep)`
  - **卡片標題**：`1.02rem – 1.15rem`、`font-weight: 700–800`、`line-height: 1.35`
  - **正文**：`0.95rem – 1.05rem`、`line-height: 1.65`、`color: var(--ink)`
  - **輔助說明 / Meta**：`0.78rem – 0.88rem`、`color: var(--ink-soft)`
- **排版紀律**：
  - 導覽列與按鈕一律 `white-space: nowrap`，避免四語切換時斷行變形。
  - 副標題寬度限制在 `max-width: 580px – 820px`，維持舒適閱讀寬度。

---

## 4. 版面網格、圓角與陰影（Layout & Elevation）

- **容器寬度**：`.container { width: min(1280px, 94vw); margin: 0 auto; }`
- **圓角系統**：
  - `--radius-sm: 12px`（輸入框、小按鈕、統計小卡）
  - `--radius-md: 20px`（產品卡、影片卡、事業核心卡）
  - `--radius-lg: 28px`（大型焦點容器、試算面板、Hero 框）
  - `999px`（膠囊按鈕、分類 Tab、徽章 Pill、語系切換器）
- **陰影系統（以品牌深綠為基底，不用死黑陰影）**：
  - `--shadow-sm: 0 4px 16px rgba(15, 61, 46, 0.06)`
  - `--shadow-md: 0 14px 36px rgba(15, 61, 46, 0.10)`
  - `--shadow-lg: 0 24px 60px rgba(15, 61, 46, 0.14)`
- **響應式斷點**：
  - 桌機預設：3 欄產品網格 / 4 欄事業核心 / 2 欄影片與試算
  - 平板與手機（`@media (max-width: 900px)`）：自動收斂為單欄或 2 欄，保持左右留白一致。

---

## 5. 核心元件規範（Component Patterns）

1. **黏性毛玻璃導覽列（`.site-header`）**
   - `background: rgba(251, 250, 245, 0.88); backdrop-filter: blur(16px);`
   - 左側品牌圓形吉祥物＋中英文名；中間精簡 SPA 路由（含深綠 RFQ 膠囊與金色計數徽章）；右側 Edge TTS 語音按鈕＋四語切換器。
2. **按鈕階層（Buttons）**
   - `.btn-primary`：深祖母綠實心膠囊（主要轉換動作：探索產品、送出詢價）。
   - `.btn-gold`：暖金漸層膠囊（高優先級動作：立即詢價、已加入清單）。
   - `.btn-line`：LINE 品牌綠（`#06c755`）＋官方向量圖示（立即加官 LINE）。
   - `.btn-outline-voice` / `.btn-soft`：白底綠框或淡綠底（輔助動作：語音介紹、檢視規格）。
   - 所有按鈕 hover 統一 `transform: translateY(-2px)`，禁止過度彈跳。
3. **影音展示元件（Video Cards）**
   - 一律 `autoplay loop muted playsinline` 並設定對應 `poster` 靜態預覽圖（避免載入黑屏）。
   - 右上角統一配置 `.video-sound-toggle` 語音切換鍵，且**全站影片採互斥靜音**（開啟任一支影片聲音時，自動靜音其他所有影片）。
   - 左上角可配半透明深綠／生機綠毛玻璃徽章（如 `🧋 09:00–17:00 實測耐泡 8 小時+`、`🌱 100% 家庭堆肥分解`）。
4. **右下角固定互動堆疊（`.ai-widget`）**
   - 垂直 `flex-direction: column; align-items: flex-end; gap: 10px;`
   - 上方：綠色膠囊「官LINE」直連快捷鍵（`.line-fab`）
   - 下方：金框圓形「旺萊寶 AI 客服」FAB（`.ai-fab`）

---

## 6. 動效與無障礙規範（Motion & Accessibility）

- **捲動進場**：使用 `IntersectionObserver`（`.reveal-on-scroll` → `.is-visible`），上移 `22px`、時間 `0.6s cubic-bezier(0.22, 1, 0.36, 1)`，同排錯開 `65ms`。
- **減緩動效尊重**：凡有持續循環動畫（飄浮、旋轉、呼吸），一律在 `@media (prefers-reduced-motion: reduce)` 中關閉。
- **點擊放大燈箱**：所有產品實拍圖、認證正本、對比圖表皆掛載 `data-lightbox-src` 與 `data-lightbox-cap`，支援點擊高解析檢視。

---

## 7. 未來「雙站分流」延伸規範（B2B vs. B2C）

未來若依建議拆分為兩個獨立子網域站點，請沿用同一套設計骨架並微調主色比例：

- **B2B 環保科技站（`www.tw0909.com` — 紙吸管 / 1200W 成型機 / 整廠授權）**
  - 主視覺強化：`--emerald-deep`（70%）＋ `--bg-ivory`（25%）＋ `--gold`（5%）
  - 首頁核心模組：8h 耐泡實測影音、100% 家庭堆肥影音、傳統 vs. 旺萊數據對比表、ESG 減塑試算器、八大認證正本、RFQ 詢價與官方 LINE。
- **B2C 農產酒品站（`food.tw0909.com` — 關廟日曬麵 / 24 個月果醋 / 清酒與醇化科技）**
  - 主視覺強化：暖米白 `--bg-ivory`＋溫潤金 `--gold` 比例提高，強調陽光日曬、六大鮮果色彩與職人釀造故事。
  - 首頁核心模組：五道日曬工藝、六大鮮果風味牆、2019 TWSA 獲獎榮耀、創辦人良心故事、禮盒團購與官方 LINE 訂購入口。

---

## 8. 設計紅線（Strict Don'ts）

- ❌ **禁止**在任何頁面使用未經定義的刺眼高飽和螢光色（如純 `#00ff00`、`#ff0000`）或廉價漸層彩虹字。
- ❌ **禁止**導入肥大的第三方 UI 框架或數十支外部 CSS/JS；維持「單一乾淨 CSS + 原生 JS」的極速架構。
- ❌ **禁止**中文版出現英文直譯怪詞（如「紙草」「液體老化」）或點擊後誤跳其他語系的斷裂連結。
- ❌ **禁止**在未設 `poster` 的情況下放置 `<video>`，避免行動網路慢時出現整塊黑畫面。
- ❌ **禁止**同時讓兩支以上影片發聲，所有新增影片皆須掛載 `.video-sound-toggle` 納入互斥音效管理。
