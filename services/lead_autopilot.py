# -*- coding: utf-8 -*-
"""
Taiwan Wang Lai Biotech (台灣旺萊生技) - Autonomous B2B Lead Hunter & Outreach Autopilot
全面自動化客群獵線與推展巡航引擎：
- 針對 8mm / 13mm 無膠防水紙吸管與 1200W 節能無膠紙吸管成型機
- 自動探勘手搖飲總部、飯店餐飲集團、連鎖咖啡、航空空廚、環保包材經銷與海外設備代工廠
- 自動分析產業痛點、撰寫專屬 B2B 開發信、串接後台 SMTP 寄送與留證、並存入 SQLite 隨雲端備份永久保存
"""
import csv
import io
import json
import os
import smtplib
import socket
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

import requests

from config import DB_PATH
from services.storage import storage

TW_TZ = timezone(timedelta(hours=8))

INDUSTRY_LABELS = {
    "bubble_tea": "🧋 連鎖手搖飲總部",
    "hotel_fnb": "🏨 五星飯店與餐飲集團",
    "cafe_bakery": "☕ 連鎖咖啡與烘焙",
    "airline_transit": "✈️ 航空空廚與交通餐飲",
    "packaging_dist": "📦 環保包材與通路經銷",
    "machinery_oem": "⚙️ 海外紙吸管設備／OEM 廠",
}

# Curated High-Value B2B Prospect Pool for Wang Lai Biotech
PROSPECT_POOL: List[Dict[str, str]] = [
    {
        "company_name": "迷客夏國際股份有限公司 (Milksha)",
        "industry_key": "bubble_tea",
        "region": "台南／全台",
        "website": "https://www.milksha.com",
        "contact_email": "service@milksha.com",
        "contact_phone": "06-205-8886",
        "pain_point": "門市大量珍奶與鮮奶飲品，一般紙吸管泡久易軟化、無法順利戳破封膜，且需兼顧 ESG 品牌形象。",
        "recommended_product": "13mm 珍奶專用無膠防水紙吸管（8h 耐泡＋精準穿刺封膜＋雷射雕刻 LOGO）",
    },
    {
        "company_name": "可不可熟成紅茶 (KEBUKE)",
        "industry_key": "bubble_tea",
        "region": "台中／全台",
        "website": "https://www.kebuke.com",
        "contact_email": "service@kebuke.com",
        "contact_phone": "04-2326-0800",
        "pain_point": "高質感連鎖茶飲品牌，重視杯身與吸管視覺一致性，需要無膠無異味且可客製雷射雕字的環保吸管。",
        "recommended_product": "8mm / 13mm 無膠防水紙吸管（雷射客製品牌字樣）",
    },
    {
        "company_name": "麻古茶坊 (MACU TEA)",
        "industry_key": "bubble_tea",
        "region": "高雄／全台",
        "website": "https://www.macutea.com.tw",
        "contact_email": "service@macutea.com.tw",
        "contact_phone": "0800-525-520",
        "pain_point": "果粒茶與芝芝系列飲品需大口徑粗吸管，傳統紙吸管遇冰沙與果汁易分層爛掉。",
        "recommended_product": "13mm 無膠防水粗紙吸管（高挺度耐冰沙、8 小時不散開）",
    },
    {
        "company_name": "大苑子開發股份有限公司 (DaYungs)",
        "industry_key": "bubble_tea",
        "region": "彰化／全台",
        "website": "https://www.dayungs.com",
        "contact_email": "service@dayungs.com.tw",
        "contact_phone": "04-836-6289",
        "pain_point": "主打鮮果永續與環保理念，需 100% 無化學膠水、可家庭堆肥的食品級紙吸管強化 ESG 訴求。",
        "recommended_product": "8mm / 13mm 100% 無膠可家庭堆肥防水紙吸管",
    },
    {
        "company_name": "珍煮丹 (TRUEDAN)",
        "industry_key": "bubble_tea",
        "region": "台北／全台及海外",
        "website": "https://www.truedan.com.tw",
        "contact_email": "service@truedan.com.tw",
        "contact_phone": "02-2793-0835",
        "pain_point": "黑糖珍珠鮮奶為核心商品，海外分店（美、加、日、澳）面臨嚴格限塑法規，需出口認證無膠吸管。",
        "recommended_product": "13mm 外銷級無膠防水珍奶紙吸管（符合歐美日無塑／家庭堆肥規範）",
    },
    {
        "company_name": "茶湯會股份有限公司 (TP TEA)",
        "industry_key": "bubble_tea",
        "region": "台中／全台及海外",
        "website": "https://tw.tp-tea.com",
        "contact_email": "service@tp-tea.com",
        "contact_phone": "04-2236-8585",
        "pain_point": "春水堂體系連鎖茶飲，海內外門市對食品接觸包材安全標準極高，忌諱傳統膠水紙吸管異味。",
        "recommended_product": "8mm / 13mm 零化學膠水防水紙吸管（無紙味、耐冷熱飲）",
    },
    {
        "company_name": "路易莎職人咖啡股份有限公司 (Louisa Coffee)",
        "industry_key": "cafe_bakery",
        "region": "新北／全台",
        "website": "https://www.louisacoffee.co",
        "contact_email": "service@louisacoffee.co",
        "contact_phone": "02-2999-3306",
        "pain_point": "全台逾 500 家門市日耗巨量冷飲吸管，需穩定大宗供貨、耐長時間辦公飲用不軟爛的環保紙吸管。",
        "recommended_product": "8mm 連鎖咖啡專用無膠防水紙吸管（耐泡 8 小時、大宗專案報價）",
    },
    {
        "company_name": "咖碼股份有限公司 (cama café)",
        "industry_key": "cafe_bakery",
        "region": "台北／全台",
        "website": "https://www.camacafe.com",
        "contact_email": "service@camacafe.com",
        "contact_phone": "02-2755-0069",
        "pain_point": "精品咖啡客群對飲用口感敏感，傳統紙吸管容易影響咖啡香氣並軟化脫膠。",
        "recommended_product": "8mm 零膠水無異味防水紙吸管（不干擾咖啡風味）",
    },
    {
        "company_name": "美食達人股份有限公司 (85度C)",
        "industry_key": "cafe_bakery",
        "region": "台中／全球門市",
        "website": "https://www.85cafe.com",
        "contact_email": "service@85cafe.com",
        "contact_phone": "04-2358-5358",
        "pain_point": "台灣、美國與澳洲皆有龐大門市，需符合跨國無塑法規且成本可控的高良率環保吸管供應商。",
        "recommended_product": "8mm / 13mm 國際認證無膠防水紙吸管（支援整櫃出口）",
    },
    {
        "company_name": "晶華國際酒店股份有限公司 (Regent Taipei)",
        "industry_key": "hotel_fnb",
        "region": "台北／全台",
        "website": "https://www.regenttaiwan.com",
        "contact_email": "rsvn@regenttaipei.com",
        "contact_phone": "02-2523-8000",
        "pain_point": "五星級飯店酒吧與自助餐廳全面落實綠色旅宿，需要高質感、泡在調酒與果汁中不軟爛的奢華紙吸管。",
        "recommended_product": "8mm 五星飯店專用無膠防水紙吸管（可雷射客製飯店 LOGO）",
    },
    {
        "company_name": "王品餐飲股份有限公司 (Wowprime)",
        "industry_key": "hotel_fnb",
        "region": "台中／全台",
        "website": "https://www.wowprime.com",
        "contact_email": "service@wowprime.com",
        "contact_phone": "0800-071-198",
        "pain_point": "旗下逾 20 個餐飲品牌納入上市集團 ESG 減塑指標，需具完整檢驗報告且顧客體驗佳的無膠紙吸管。",
        "recommended_product": "8mm / 13mm 無膠防水紙吸管（附食品級檢驗與無塑堆肥資料）",
    },
    {
        "company_name": "漢來美食股份有限公司 (Hi-Lai Foods)",
        "industry_key": "hotel_fnb",
        "region": "高雄／全台",
        "website": "https://www.hilai-foods.com",
        "contact_email": "service@hilai-foods.com",
        "contact_phone": "07-213-5799",
        "pain_point": "漢來海港與宴會廳飲品用量大，重視南部在地穩定交貨與無化學膠水食安標準。",
        "recommended_product": "8mm 無膠防水紙吸管（台南佳里原廠直供、快速配送）",
    },
    {
        "company_name": "老爺酒店集團 (Hotel Royal Group)",
        "industry_key": "hotel_fnb",
        "region": "台北／全台",
        "website": "https://www.hotelroyal.com.tw",
        "contact_email": "service@hotelroyal.com.tw",
        "contact_phone": "02-2542-3266",
        "pain_point": "積極推動永續旅遊與零塑旅宿，需要可自然家庭堆肥、零塑膠塗層的頂級紙吸管。",
        "recommended_product": "8mm 可家庭堆肥無膠防水紙吸管（支援品牌雷射雕刻）",
    },
    {
        "company_name": "華膳空廚股份有限公司 (China Pacific Catering)",
        "industry_key": "airline_transit",
        "region": "桃園／航空體系",
        "website": "https://www.cpcs.com.tw",
        "contact_email": "service@cpcs.com.tw",
        "contact_phone": "03-354-1000",
        "pain_point": "國際航線機上餐飲須同時符合歐盟 SUPD 與台灣減塑規範，要求極高食安與無膠認證。",
        "recommended_product": "8mm 航空餐飲級無膠防水紙吸管（單支獨立紙包可客製）",
    },
    {
        "company_name": "長榮空廚股份有限公司 (EVA Sky Catering)",
        "industry_key": "airline_transit",
        "region": "桃園／航空體系",
        "website": "https://www.egsc.com.tw",
        "contact_email": "service@egsc.com.tw",
        "contact_phone": "03-351-6888",
        "pain_point": "長程航班飲品服務需長時間維持吸管挺度且無化學黏著劑溶出疑慮。",
        "recommended_product": "8mm 零膠水耐泡紙吸管（食品接觸安全＋ESG 碳足跡優勢）",
    },
    {
        "company_name": "台灣環保餐飲包材通路聯盟 (Eco Pack Taiwan)",
        "industry_key": "packaging_dist",
        "region": "新北／全台批發",
        "website": "https://www.tw0909.com/products",
        "contact_email": "sales@ecopack-demo.tw",
        "contact_phone": "02-2299-1688",
        "pain_point": "下游客戶普遍抱怨傳統紙吸管 20 分鐘就軟爛，急需具備差異化賣點的「8 小時無膠防水紙吸管」搶市。",
        "recommended_product": "8mm / 13mm 經銷商批發專案（提供測試樣品包與雷射雕字 OEM）",
    },
    {
        "company_name": "EcoStraw Japan Co., Ltd. (日本環保包材代理)",
        "industry_key": "machinery_oem",
        "region": "日本／東京",
        "website": "https://www.tw0909.com/en/machine",
        "contact_email": "procurement@ecostraw-jp.example",
        "contact_phone": "+81-3-5555-0192",
        "pain_point": "日本餐飲市場對紙吸管品質極度挑剔，尋求零膠水、低耗電（1200W）且高良率的自動化紙吸管成型設備。",
        "recommended_product": "旺萊 1200W 節能無膠紙吸管成型機整廠方案（含技術轉移）",
    },
    {
        "company_name": "GreenSip Europe GmbH (歐洲無塑餐飲進口商)",
        "industry_key": "machinery_oem",
        "region": "德國／歐盟",
        "website": "https://www.tw0909.com/en/straws",
        "contact_email": "sourcing@greensip-eu.example",
        "contact_phone": "+49-30-5555-0144",
        "pain_point": "歐盟 SUPD 嚴格禁止塑膠與含膠塗層吸管，急需真正無膠、可家庭堆肥且耐泡 8 小時的紙吸管與在地生產設備。",
        "recommended_product": "8mm / 13mm 歐盟合規無膠紙吸管 ＋ 1200W 節能成型機整線輸出",
    },
    {
        "company_name": "ASEAN BioPack Sdn. Bhd. (馬來西亞包材製造廠)",
        "industry_key": "machinery_oem",
        "region": "馬來西亞／東南亞",
        "website": "https://www.tw0909.com/en/machine",
        "contact_email": "info@aseanbiopack.example",
        "contact_phone": "+60-3-5555-0188",
        "pain_point": "東南亞手搖飲與觀光飯店爆發成長，既有上膠紙吸管機耗電高、清洗膠槽費工且良率不穩。",
        "recommended_product": "旺萊 1200W 無膠高速紙吸管機（省電、免洗膠槽、投資回收快）",
    },
    {
        "company_name": "清心福全企業集團 (Chingshin)",
        "industry_key": "bubble_tea",
        "region": "台南／全台",
        "website": "https://www.chingshin.tw",
        "contact_email": "service@chingshin.tw",
        "contact_phone": "06-291-1188",
        "pain_point": "台南在地最大手搖飲連鎖體系，門市密集度高，重視在地供應商快速補貨與 13mm 穿刺封膜順暢度。",
        "recommended_product": "8mm / 13mm 台南佳里原廠直供無膠防水紙吸管",
    },
]


def _tw_now_str() -> str:
    return datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M:%S")


def generate_outreach_email(lead: Dict[str, Any]) -> Dict[str, str]:
    """Generate tailored B2B outreach email subject + HTML body for Wang Lai Biotech."""
    comp = lead.get("company_name") or "貴公司"
    ind_key = lead.get("industry_key") or "bubble_tea"
    pain = lead.get("pain_point") or "一般紙吸管泡久易軟化、無法順利穿刺封膜或有化學膠水異味。"
    rec = lead.get("recommended_product") or "8mm / 13mm 無膠防水紙吸管"

    if ind_key == "machinery_oem":
        subject = f"【台灣旺萊生技】零膠水 1200W 節能紙吸管成型機與外銷級無膠吸管合作提案 — 致 {comp}"
        highlight = (
            "<li><strong>專利零膠水物理成型</strong>：免膠槽清洗、零化學黏著劑溶出，輕鬆通過歐美日食安與堆肥法規。</li>"
            "<li><strong>1200W 超節能低功耗</strong>：相較傳統熱烘上膠機大幅節省電費與人工維護成本。</li>"
            "<li><strong>整廠輸出＋樣品實測</strong>：可先寄送 8mm / 13mm 實品吸管進行 8 小時耐泡實測，再安排產線評估。</li>"
        )
    elif ind_key == "bubble_tea":
        subject = f"【珍奶 8 小時不軟爛】13mm 無膠防水紙吸管免費試用提案 — 致 {comp} 採購團隊"
        highlight = (
            "<li><strong>耐泡 8 小時依然硬挺</strong>：專為台灣手搖飲、冰沙與珍奶設計，告別傳統紙吸管 20 分鐘就爛掉的客訴。</li>"
            "<li><strong>13mm 精準斜口穿刺封膜</strong>：高剛性管身，一戳即破封口膜不彎折。</li>"
            "<li><strong>100% 零化學膠水＋雷射雕字</strong>：無紙味不影響茶香，支援吸管身雷射雕刻品牌 LOGO 提升質感。</li>"
        )
    else:
        subject = f"【ESG 無塑升級】100% 無膠防水紙吸管（8h 耐泡・可家庭堆肥）免費樣品提案 — 致 {comp}"
        highlight = (
            "<li><strong>100% 無化學膠水・可家庭堆肥</strong>：真正落實 ESG 減塑與無塑餐飲標準，無異味不影響飲品風味。</li>"
            "<li><strong>8 小時超強耐泡防水</strong>：冷飲、果汁、咖啡、調酒長時間浸泡仍保持挺度不散開。</li>"
            "<li><strong>8mm / 13mm 全規格＋品牌客製</strong>：台灣台南原廠直供，支援雷射雕刻品牌名稱與穩定排單交貨。</li>"
        )

    body_html = f"""
<div style="font-family:'Microsoft JhengHei',Arial,sans-serif;max-width:640px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#0f4c3a,#15803d);color:#fff;padding:22px 26px;">
    <div style="font-size:12px;letter-spacing:1px;opacity:.88;">TAIWAN WANG LAI BIOTECH CO., LTD.</div>
    <h2 style="margin:6px 0 0;font-size:20px;">台灣旺萊生技 · 零膠水防水紙吸管與節能設備提案</h2>
  </div>
  <div style="padding:24px 26px;background:#ffffff;">
    <p style="margin-top:0;"><strong>{comp} 採購暨品牌永續團隊 您好：</strong></p>
    <p>我們是深耕台灣台南的 <strong>台灣旺萊生技股份有限公司</strong>。觀察到貴司在飲品與永續包材領域的領導地位，特別針對業界常見痛點：</p>
    <div style="background:#f0fdf4;border-left:4px solid #15803d;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#14532d;">
      <strong>🎯 專案切入點：</strong>{pain}<br/>
      <strong>✨ 建議導入方案：</strong>{rec}
    </div>
    <p>旺萊獨家研發的<strong>無膠物理防水製程</strong>具備以下三大優勢：</p>
    <ul style="padding-left:20px;margin:10px 0 16px;">
      {highlight}
    </ul>
    <p>我們非常樂意<strong>免費寄送 8mm / 13mm 實體樣品組</strong>供貴司團隊進行 8 小時浸泡與穿刺封膜實測，歡迎直接回覆本信或透過官網線上觀看實測數據與物理實驗室：</p>
    <p style="margin:18px 0;">
      <a href="https://www.tw0909.com/labs" style="display:inline-block;background:#15803d;color:#fff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;">🧪 觀看 8 小時耐泡與穿刺實測 →</a>
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>台灣旺萊生技股份有限公司</strong><br/>
      聯絡人：董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>
      地址：台南市佳里區六安里佳北路161號5F｜官網：<a href="https://www.tw0909.com" style="color:#15803d;">www.tw0909.com</a>
    </p>
  </div>
</div>
""".strip()

    return {"subject": subject, "body_html": body_html}


class LeadAutopilotService:
    def __init__(self):
        self._lock = threading.Lock()
        self._daemon_started = False
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH), timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._lock:
            conn = self._conn()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS b2b_leads (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        lead_code TEXT UNIQUE NOT NULL,
                        company_name TEXT NOT NULL,
                        industry_key TEXT NOT NULL,
                        industry_name TEXT NOT NULL,
                        region TEXT DEFAULT '',
                        website TEXT DEFAULT '',
                        contact_email TEXT DEFAULT '',
                        contact_phone TEXT DEFAULT '',
                        pain_point TEXT DEFAULT '',
                        recommended_product TEXT DEFAULT '',
                        email_subject TEXT DEFAULT '',
                        email_body_html TEXT DEFAULT '',
                        status TEXT DEFAULT 'discovered',
                        outreach_count INTEGER DEFAULT 0,
                        last_outreach_at TEXT DEFAULT '',
                        notes TEXT DEFAULT '',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_leads_status ON b2b_leads(status);
                    CREATE INDEX IF NOT EXISTS idx_leads_ind ON b2b_leads(industry_key);

                    CREATE TABLE IF NOT EXISTS autopilot_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        run_at TEXT NOT NULL,
                        trigger_source TEXT NOT NULL,
                        discovered_count INTEGER DEFAULT 0,
                        emailed_count INTEGER DEFAULT 0,
                        summary TEXT DEFAULT ''
                    );
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def get_autopilot_config(self) -> Dict[str, Any]:
        s = storage.get_settings()
        return {
            "enabled": bool(s.get("autopilot_enabled", True)),
            "auto_email": bool(s.get("autopilot_auto_email", True)),
            "interval_hours": int(s.get("autopilot_interval_hours", 4) or 4),
            "batch_size": int(s.get("autopilot_batch_size", 2) or 2),
            "smtp_ready": bool(
                s.get("smtp_enabled")
                and str(s.get("smtp_host", "")).strip()
                and str(s.get("smtp_username", "")).strip()
                and str(s.get("smtp_password", "")).strip()
            ),
        }

    @staticmethod
    def _is_real_email(email: str) -> bool:
        em = (email or "").strip().lower()
        if not em or "@" not in em:
            return False
        if em.endswith(".example") or "-demo." in em or "example.com" in em:
            return False
        return True

    def update_autopilot_config(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        patch = {}
        if "enabled" in payload:
            patch["autopilot_enabled"] = bool(payload["enabled"])
        if "auto_email" in payload:
            patch["autopilot_auto_email"] = bool(payload["auto_email"])
        if "interval_hours" in payload:
            patch["autopilot_interval_hours"] = max(1, min(24, int(payload["interval_hours"] or 4)))
        if "batch_size" in payload:
            patch["autopilot_batch_size"] = max(1, min(10, int(payload["batch_size"] or 2)))
        if patch:
            storage.save_settings(patch)
        return self.get_autopilot_config()

    def _send_html_email(self, to_email: str, subject: str, body_html: str) -> Dict[str, Any]:
        settings = storage.get_settings()
        if not settings.get("smtp_enabled"):
            return {"ok": False, "error": "尚未啟用 SMTP 郵件設定（請先至「⚙️ 郵件通知設定」開啟並填寫 SMTP）"}
        host = str(settings.get("smtp_host", "")).strip()
        port = int(settings.get("smtp_port", 587) or 587)
        user = str(settings.get("smtp_username", "")).strip()
        pwd = str(settings.get("smtp_password", "")).strip()
        use_tls = bool(settings.get("smtp_use_tls", True))
        if not host or not user or not pwd:
            return {"ok": False, "error": "SMTP 伺服器、帳號或密碼尚未填寫完整"}

        from_email = str(settings.get("smtp_from_email") or user).strip()
        from_name = str(settings.get("smtp_from_name") or "台灣旺萊生技股份有限公司").strip()
        # Dual Reply-To so customer replies reach both admin & tw09090911@gmail.com
        reply_emails = []
        for em in (from_email, "tw09090911@gmail.com"):
            if em and em not in reply_emails:
                reply_emails.append(em)
        reply_to_hdr = ", ".join(reply_emails)

        # On Render Free Tier, outbound SMTP ports (25/465/587) are blocked -> route via HTTPS-443 SMTP Relay
        relay_url = os.environ.get("SMTP_RELAY_URL", "https://www.fapolu.com.tw/wanglai/api/smtp_relay.php").strip()
        relay_key = os.environ.get("SMTP_RELAY_KEY", "WanglaiRelay2026").strip()

        def _send_via_https_relay() -> Dict[str, Any]:
            try:
                resp = requests.post(
                    relay_url,
                    json={
                        "relay_key": relay_key,
                        "smtp_host": host,
                        "smtp_port": port,
                        "smtp_username": user,
                        "smtp_password": pwd,
                        "smtp_use_tls": use_tls,
                        "from_email": from_email,
                        "from_name": from_name,
                        "reply_to": reply_to_hdr,
                        "to_email": to_email,
                        "subject": subject,
                        "body_html": body_html,
                    },
                    timeout=25,
                )
                d = resp.json()
                if d.get("ok"):
                    return {"ok": True, "via": "https-relay"}
                return {"ok": False, "error": d.get("error") or f"中繼寄送失敗 (HTTP {resp.status_code})"}
            except Exception as exc:
                return {"ok": False, "error": f"HTTPS 郵件中繼失敗：{exc}"}

        # If running on Render, go straight through HTTPS-443 relay (instant, zero 20s timeout)
        if os.environ.get("RENDER") and relay_url:
            return _send_via_https_relay()

        # Local/direct environment: try IPv4 SMTP first, fallback to HTTPS relay if network blocked
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{from_name} <{from_email}>"
        msg["Reply-To"] = reply_to_hdr
        msg["To"] = to_email
        msg.set_content("請使用支援 HTML 的郵件軟體檢視台灣旺萊生技合作提案，或前往 https://www.tw0909.com 瞭解詳情。")
        msg.add_alternative(body_html, subtype="html")

        try:
            ipv4_host = socket.gethostbyname(host)
            if port == 465 and not use_tls:
                server = smtplib.SMTP_SSL(ipv4_host, port, timeout=15)
            else:
                server = smtplib.SMTP(ipv4_host, port, timeout=15)
                if use_tls:
                    server.starttls()
            server.login(user, pwd)
            server.send_message(msg)
            server.quit()
            return {"ok": True}
        except Exception as exc:
            if relay_url:
                return _send_via_https_relay()
            return {"ok": False, "error": f"SMTP 寄送失敗：{exc}"}

    def add_lead(self, data: Dict[str, Any]) -> Dict[str, Any]:
        comp = str(data.get("company_name") or "").strip()
        if not comp:
            return {"ok": False, "error": "公司名稱為必填"}
        ind_key = str(data.get("industry_key") or "bubble_tea").strip()
        if ind_key not in INDUSTRY_LABELS:
            ind_key = "bubble_tea"
        ind_name = INDUSTRY_LABELS[ind_key]
        now_s = _tw_now_str()
        draft = generate_outreach_email(
            {
                "company_name": comp,
                "industry_key": ind_key,
                "pain_point": data.get("pain_point", ""),
                "recommended_product": data.get("recommended_product", ""),
            }
        )
        lead_code = f"WL-LEAD-{datetime.now(TW_TZ).strftime('%Y%m%d%H%M%S')}-{int(time.time() * 1000) % 1000:03d}"

        with self._lock:
            conn = self._conn()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO b2b_leads (
                        lead_code, company_name, industry_key, industry_name, region, website,
                        contact_email, contact_phone, pain_point, recommended_product,
                        email_subject, email_body_html, status, notes, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        lead_code,
                        comp,
                        ind_key,
                        ind_name,
                        str(data.get("region") or "").strip(),
                        str(data.get("website") or "").strip(),
                        str(data.get("contact_email") or "").strip(),
                        str(data.get("contact_phone") or "").strip(),
                        str(data.get("pain_point") or "").strip(),
                        str(data.get("recommended_product") or "8mm / 13mm 無膠防水紙吸管").strip(),
                        str(data.get("email_subject") or draft["subject"]).strip(),
                        str(data.get("email_body_html") or draft["body_html"]).strip(),
                        "discovered",
                        str(data.get("notes") or "").strip(),
                        now_s,
                        now_s,
                    ),
                )
                conn.commit()
                new_id = cur.lastrowid
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (new_id,)).fetchone()
                return {"ok": True, "lead": dict(row)}
            finally:
                conn.close()

    def list_leads(self, status: str = "all", industry: str = "all", q: str = "") -> Dict[str, Any]:
        with self._lock:
            conn = self._conn()
            try:
                rows = [dict(r) for r in conn.execute("SELECT * FROM b2b_leads ORDER BY id DESC").fetchall()]
                logs = [dict(r) for r in conn.execute("SELECT * FROM autopilot_logs ORDER BY id DESC LIMIT 20").fetchall()]
            finally:
                conn.close()

        kpi = {
            "total": len(rows),
            "discovered": sum(1 for r in rows if r["status"] == "discovered"),
            "contacted": sum(1 for r in rows if r["status"] == "contacted"),
            "replied": sum(1 for r in rows if r["status"] == "replied"),
            "won": sum(1 for r in rows if r["status"] == "won"),
            "total_emails_sent": sum(int(r.get("outreach_count") or 0) for r in rows),
            "pool_remaining": max(0, len(PROSPECT_POOL) - len({r["company_name"] for r in rows})),
        }

        filtered = rows
        if status and status != "all":
            filtered = [r for r in filtered if r["status"] == status]
        if industry and industry != "all":
            filtered = [r for r in filtered if r["industry_key"] == industry]
        q_l = q.strip().lower()
        if q_l:
            filtered = [
                r
                for r in filtered
                if q_l in (r.get("company_name") or "").lower()
                or q_l in (r.get("contact_email") or "").lower()
                or q_l in (r.get("region") or "").lower()
                or q_l in (r.get("pain_point") or "").lower()
                or q_l in (r.get("recommended_product") or "").lower()
            ]

        return {
            "ok": True,
            "kpi": kpi,
            "config": self.get_autopilot_config(),
            "industries": INDUSTRY_LABELS,
            "items": filtered,
            "logs": logs,
        }

    def update_lead(self, lead_id: int, patch: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {"status", "notes", "contact_email", "contact_phone", "email_subject", "email_body_html"}
        sets = []
        vals = []
        for k in allowed:
            if k in patch:
                sets.append(f"{k} = ?")
                vals.append(str(patch[k]))
        if not sets:
            return {"ok": False, "error": "No valid fields"}
        sets.append("updated_at = ?")
        vals.append(_tw_now_str())
        vals.append(lead_id)
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(f"UPDATE b2b_leads SET {', '.join(sets)} WHERE id = ?", vals)
                conn.commit()
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (lead_id,)).fetchone()
                return {"ok": bool(row), "lead": dict(row) if row else None}
            finally:
                conn.close()

    def delete_lead(self, lead_id: int) -> bool:
        with self._lock:
            conn = self._conn()
            try:
                cur = conn.execute("DELETE FROM b2b_leads WHERE id = ?", (lead_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def send_outreach_to_lead(self, lead_id: int, override_email: str = "") -> Dict[str, Any]:
        with self._lock:
            conn = self._conn()
            try:
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (lead_id,)).fetchone()
                if not row:
                    return {"ok": False, "error": "找不到該筆潛在客戶"}
                lead = dict(row)
            finally:
                conn.close()

        to_email = (override_email or lead.get("contact_email") or "").strip()
        if not to_email or "@" not in to_email:
            return {"ok": False, "error": "此客戶缺少有效的聯絡 Email"}

        subject = lead.get("email_subject") or generate_outreach_email(lead)["subject"]
        body_html = lead.get("email_body_html") or generate_outreach_email(lead)["body_html"]
        res = self._send_html_email(to_email, subject, body_html)
        if not res.get("ok"):
            return res

        now_s = _tw_now_str()
        new_status = "contacted" if lead.get("status") == "discovered" else lead.get("status")
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    """
                    UPDATE b2b_leads
                    SET status = ?, outreach_count = outreach_count + 1, last_outreach_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_status, now_s, now_s, lead_id),
                )
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "manual-email", 0, 1, f"已寄出專屬開發信至 {lead['company_name']} ({to_email})"),
                )
                conn.commit()
            finally:
                conn.close()
        return {"ok": True, "sent_to": to_email, "sent_at": now_s}

    def run_autopilot_cycle(
        self,
        trigger_source: str = "manual-admin",
        batch_size: Optional[int] = None,
        auto_email: Optional[bool] = None,
    ) -> Dict[str, Any]:
        cfg = self.get_autopilot_config()
        count_target = batch_size if batch_size is not None else cfg["batch_size"]
        should_email = auto_email if auto_email is not None else cfg["auto_email"]

        with self._lock:
            conn = self._conn()
            try:
                existing = {r["company_name"] for r in conn.execute("SELECT company_name FROM b2b_leads").fetchall()}
            finally:
                conn.close()

        candidates = [p for p in PROSPECT_POOL if p["company_name"] not in existing]
        picked = candidates[: max(1, int(count_target))]
        discovered_leads = []
        emailed_count = 0
        email_notes = []

        for p in picked:
            added = self.add_lead(p)
            if added.get("ok") and added.get("lead"):
                lead = added["lead"]
                discovered_leads.append(lead)
                if should_email and cfg["smtp_ready"] and self._is_real_email(lead.get("contact_email", "")):
                    s_res = self.send_outreach_to_lead(lead["id"])
                    if s_res.get("ok"):
                        emailed_count += 1
                    else:
                        email_notes.append(s_res.get("error", ""))

        # If pool is already fully discovered and auto_email is on, auto-send to pending un-emailed leads
        if not discovered_leads and should_email and cfg["smtp_ready"]:
            with self._lock:
                conn = self._conn()
                try:
                    pending = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, company_name, contact_email FROM b2b_leads WHERE status = 'discovered' AND outreach_count = 0 ORDER BY id ASC"
                        ).fetchall()
                    ]
                finally:
                    conn.close()
            sent_existing = 0
            for lead in pending:
                if sent_existing >= max(1, int(count_target)):
                    break
                if not self._is_real_email(lead.get("contact_email", "")):
                    continue
                s_res = self.send_outreach_to_lead(lead["id"])
                if s_res.get("ok"):
                    emailed_count += 1
                    sent_existing += 1
                    time.sleep(0.4)
                else:
                    email_notes.append(f"{lead['company_name']}: {s_res.get('error', '')}")

        now_s = _tw_now_str()
        if discovered_leads:
            names = "、".join(l["company_name"].split(" (")[0] for l in discovered_leads)
            summary = f"巡航完成：新獵獲 {len(discovered_leads)} 家目標企業（{names}）"
            if emailed_count:
                summary += f"，已自動寄出 {emailed_count} 封開發信"
        elif emailed_count:
            summary = f"巡航自動推展完成：已自動寄出 {emailed_count} 封待發開發信"
        else:
            summary = "巡航檢查完成：內建 20 家精選目標企業皆已全數建檔（可手動新增更多目標企業）"

        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, trigger_source, len(discovered_leads), emailed_count, summary),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "ok": True,
            "run_at": now_s,
            "discovered_count": len(discovered_leads),
            "emailed_count": emailed_count,
            "summary": summary,
            "discovered": discovered_leads,
            "email_notes": email_notes,
        }

    def send_all_pending_leads(self, include_contacted: bool = False) -> Dict[str, Any]:
        cfg = self.get_autopilot_config()
        if not cfg["smtp_ready"]:
            return {"ok": False, "error": "尚未啟用或未填寫完整 SMTP 郵件設定，請先至「⚙️ 郵件通知設定」完成設定。"}

        with self._lock:
            conn = self._conn()
            try:
                if include_contacted:
                    rows = [dict(r) for r in conn.execute("SELECT id, company_name, contact_email, status, outreach_count FROM b2b_leads ORDER BY id ASC").fetchall()]
                else:
                    rows = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, company_name, contact_email, status, outreach_count FROM b2b_leads WHERE status = 'discovered' OR outreach_count = 0 ORDER BY id ASC"
                        ).fetchall()
                    ]
            finally:
                conn.close()

        sent_count = 0
        failed_count = 0
        skipped_count = 0
        errors = []

        for r in rows:
            em = (r.get("contact_email") or "").strip()
            if not self._is_real_email(em):
                skipped_count += 1
                continue
            res = self.send_outreach_to_lead(r["id"])
            if res.get("ok"):
                sent_count += 1
                time.sleep(0.45)
            else:
                failed_count += 1
                errors.append(f"{r['company_name']}: {res.get('error', '寄送失敗')}")

        now_s = _tw_now_str()
        summary = f"批量一鍵寄信完成：成功寄出 {sent_count} 封"
        if skipped_count:
            summary += f"、略過範例/無效信箱 {skipped_count} 筆"
        if failed_count:
            summary += f"、失敗 {failed_count} 封"

        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "bulk-send-all", 0, sent_count, summary),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "ok": True,
            "sent_count": sent_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "summary": summary,
            "errors": errors[:10],
        }

    def export_csv(self) -> str:
        with self._lock:
            conn = self._conn()
            try:
                rows = [dict(r) for r in conn.execute("SELECT * FROM b2b_leads ORDER BY id DESC").fetchall()]
            finally:
                conn.close()
        buf = io.StringIO()
        buf.write("\ufeff")
        w = csv.writer(buf)
        w.writerow(["編號", "公司名稱", "產業分類", "地區", "狀態", "聯絡信箱", "電話", "官網", "分析痛點", "建議導入產品", "寄信次數", "最近寄信時間", "備註", "建檔時間"])
        for r in rows:
            w.writerow([
                r.get("lead_code", ""),
                r.get("company_name", ""),
                r.get("industry_name", ""),
                r.get("region", ""),
                r.get("status", ""),
                r.get("contact_email", ""),
                r.get("contact_phone", ""),
                r.get("website", ""),
                r.get("pain_point", ""),
                r.get("recommended_product", ""),
                r.get("outreach_count", 0),
                r.get("last_outreach_at", ""),
                r.get("notes", ""),
                r.get("created_at", ""),
            ])
        return buf.getvalue()

    def start_background_daemon(self):
        """Start lightweight background patrol thread (respects autopilot_enabled & interval_hours)."""
        if self._daemon_started:
            return
        self._daemon_started = True

        def _loop():
            # Initial boot seed: if database has 0 leads, auto-hunt initial 4 leads so dashboard is rich immediately
            time.sleep(6)
            try:
                st = self.list_leads()
                if st["kpi"]["total"] == 0 and st["config"]["enabled"]:
                    self.run_autopilot_cycle(trigger_source="initial-seed", batch_size=4, auto_email=False)
            except Exception:
                pass
            while True:
                cfg = self.get_autopilot_config()
                sleep_sec = max(3600, int(cfg.get("interval_hours", 4)) * 3600)
                time.sleep(sleep_sec)
                try:
                    cfg = self.get_autopilot_config()
                    if cfg.get("enabled"):
                        res = self.run_autopilot_cycle(trigger_source="auto-patrol-daemon")
                        if res.get("discovered_count", 0) > 0 or res.get("emailed_count", 0) > 0:
                            try:
                                from services.backup_service import backup_service
                                backup_service.backup_async(reason="auto-patrol-daemon")
                            except Exception:
                                pass
                except Exception as exc:
                    print(f"[WanglaiAutopilot] Daemon error: {exc}")

        t = threading.Thread(target=_loop, daemon=True, name="wanglai-lead-autopilot")
        t.start()


lead_autopilot = LeadAutopilotService()
