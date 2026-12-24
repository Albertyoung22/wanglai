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
    "eu_machinery": "🇪🇺 歐洲吸管／紙加工機械廠",
    "na_machinery": "🇺🇸 北美捲紙與包裝設備廠",
    "jp_machinery": "🇯🇵 日本紙加工與設備商",
    "sea_machinery": "🌏 東南亞機械代理與整廠商",
    "in_machinery": "🇮🇳 印度／南亞紙吸管設備商",
    "global_oem": "⚙️ 全球整廠設備／專利授權",
}

# Verified Real Overseas Paper Straw, Converting & Packaging Machinery Prospects (Machine Pitch Only)
PROSPECT_POOL: List[Dict[str, str]] = [
    {
        "company_name": "Tembo Paper B.V.",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Europe",
        "website": "https://www.tembopaper.com",
        "contact_email": "info@tembo.eu",
        "contact_phone": "",
        "pain_point": "Conventional high-speed spiral paper straw lines rely on multi-ply gluing, glue-tank cleaning, and energy-intensive drying ovens.",
        "recommended_product": "Bossway 1200W Glue-Free One-Piece Paper Straw Machine (No Glue Tanks, No Drying Oven, Patent Licensing)",
    },
    {
        "company_name": "PAKEA (BLEMA Group)",
        "industry_key": "eu_machinery",
        "region": "Rixheim, France / Europe",
        "website": "https://www.pakea.eu",
        "contact_email": "contact@pakea.eu",
        "contact_phone": "",
        "pain_point": "European paper-converting equipment buyers face strict EU SUPD & PFAS regulations and rising factory electricity costs on 5000W+ winding lines.",
        "recommended_product": "1200W Single-Sheet Thermo-Pressed Paper Straw Line (-75% Power, 700×150cm Compact Footprint)",
    },
    {
        "company_name": "IMA Group (IMA T&T Division)",
        "industry_key": "eu_machinery",
        "region": "Bologna, Italy / Europe",
        "website": "https://imagroup.com",
        "contact_email": "info@ima.it",
        "contact_phone": "",
        "pain_point": "Integrated straw forming & wrapping lines require zero-adhesive food-contact compliance and lower thermal drying footprint.",
        "recommended_product": "Patented 1200W Glue-Free Paper Straw Forming Unit & European Technology Licensing",
    },
    {
        "company_name": "VBD Industrial",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Europe",
        "website": "https://vbdindustrial.com",
        "contact_email": "info@vbdindustrial.com",
        "contact_phone": "",
        "pain_point": "European buyers of industrial straw production lines increasingly reject legacy glued spiral machines due to soggy straw complaints.",
        "recommended_product": "Turnkey 1200W Glue-Free Paper Straw Forming Machine (100% Food-Grade Stainless Steel)",
    },
    {
        "company_name": "Krudo Industrial",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Poland",
        "website": "https://www.krudo.nl",
        "contact_email": "info@krudo.nl",
        "contact_phone": "",
        "pain_point": "Industrial converting machinery clients seek next-generation glue-free straw lines with lower energy OPEX and compact floor layout.",
        "recommended_product": "Bossway 1200W Glue-Free Paper Straw Machine (Turnkey Distribution & EU Partnership)",
    },
    {
        "company_name": "Converting Systems Inc. (CSI)",
        "industry_key": "na_machinery",
        "region": "Schaumburg, IL, USA",
        "website": "https://www.convertingsystems.com",
        "contact_email": "info@convertingsystems.com",
        "contact_phone": "",
        "pain_point": "North American web-converting manufacturers need differentiated PFAS-free, glue-free paper straw forming lines to replace legacy 3-ply winders.",
        "recommended_product": "1200W Single-Sheet Glue-Free Paper Straw Forming Machine (North America Turnkey / OEM)",
    },
    {
        "company_name": "Converting Equipment International (CEI)",
        "industry_key": "na_machinery",
        "region": "USA & Canada",
        "website": "https://www.slitandrewind.com",
        "contact_email": "eric@slitandrewind.com",
        "contact_phone": "",
        "pain_point": "Paper converting clients require high-margin sustainable equipment that eliminates glue maintenance and drying tunnels.",
        "recommended_product": "Patented 1200W Glue-Free Paper Straw Machine (Single-Strip Feed, Water-Cooling Shaping)",
    },
    {
        "company_name": "International Machinery",
        "industry_key": "na_machinery",
        "region": "Ontario, Canada",
        "website": "https://www.intequip.net",
        "contact_email": "info@intequip.net",
        "contact_phone": "",
        "pain_point": "Canadian packaging & converting plants face strict single-use plastic bans and need low-power, glue-free paper straw production equipment.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine & Full Turnkey Production Line",
    },
    {
        "company_name": "Future Packs",
        "industry_key": "in_machinery",
        "region": "India / South Asia",
        "website": "https://www.futurepacks.co.in",
        "contact_email": "info.futuremachines@gmail.com",
        "contact_phone": "",
        "pain_point": "High competition in conventional 3-ply glued spiral straw machines; upgrading to patented glue-free single-sheet tech unlocks premium export markets.",
        "recommended_product": "Taiwan Patented 1200W Glue-Free Paper Straw Forming Machine & Technology Partnership",
    },
    {
        "company_name": "Radiant Technologies",
        "industry_key": "in_machinery",
        "region": "India",
        "website": "",
        "contact_email": "radianttgy@yahoo.co.in",
        "contact_phone": "",
        "pain_point": "Packaging and straw machinery buyers in India demand lower electricity cost (1200W vs 5000W+) and zero glue-tank downtime.",
        "recommended_product": "1200W Energy-Saving Glue-Free Paper Straw Machine (Regional Agency & Turnkey Supply)",
    },
    {
        "company_name": "Gojo Paper Mfg. Co., Ltd.",
        "industry_key": "jp_machinery",
        "region": "Japan",
        "website": "https://www.gojo.co.jp",
        "contact_email": "shanghai@gojo.co.jp",
        "contact_phone": "",
        "pain_point": "Japanese food-packaging standards demand 0% adhesive odor, 100% food-grade stainless steel machinery, and compact cleanroom footprint.",
        "recommended_product": "Bossway 1200W Glue-Free One-Piece Paper Straw Machine (100% Stainless Steel + HMI)",
    },
    {
        "company_name": "Gojo Paper (Vietnam) Co., Ltd.",
        "industry_key": "sea_machinery",
        "region": "Vietnam / Southeast Asia",
        "website": "",
        "contact_email": "contact@vietnam-gojo.com",
        "contact_phone": "",
        "pain_point": "Vietnam packaging plants need fast-ROI, low-power paper straw forming equipment with zero drying oven heat load in tropical factories.",
        "recommended_product": "1200W Glue-Free Paper Straw Forming Machine (No Drying Oven, 75% Power Savings)",
    },
    {
        "company_name": "Vietnam Sunway Joint Stock Company",
        "industry_key": "sea_machinery",
        "region": "Vietnam",
        "website": "",
        "contact_email": "sunwayjsc@gmail.com",
        "contact_phone": "",
        "pain_point": "Industrial machinery distributors in Vietnam seek patented eco-packaging equipment with strong differentiation over standard Chinese spiral machines.",
        "recommended_product": "Taiwan Patented 1200W Glue-Free Paper Straw Machine (Vietnam Distributor Program)",
    },
    {
        "company_name": "Citytron Machinery Sdn. Bhd.",
        "industry_key": "sea_machinery",
        "region": "Malaysia",
        "website": "",
        "contact_email": "ctytron@yahoo.com",
        "contact_phone": "",
        "pain_point": "Malaysian beverage & Halal-certified packaging factories need 0% glue, MUI Halal-ready paper straw manufacturing equipment.",
        "recommended_product": "1200W Glue-Free Paper Straw Forming Machine (Halal-Ready, 100% Food-Grade Stainless Steel)",
    },
    {
        "company_name": "Best Tech Machine Co., Ltd.",
        "industry_key": "sea_machinery",
        "region": "Thailand",
        "website": "",
        "contact_email": "sales.besttechmachine@gmail.com",
        "contact_phone": "",
        "pain_point": "Thai packaging machinery buyers want compact 700×150cm straw lines that save 70% floor space and eliminate adhesive cleanup.",
        "recommended_product": "Bossway 1200W One-Piece Paper Straw Machine (Thailand Agency & Turnkey Line)",
    },
    {
        "company_name": "N.S. Service Machinery",
        "industry_key": "sea_machinery",
        "region": "Thailand",
        "website": "",
        "contact_email": "naynoyclab@gmail.com",
        "contact_phone": "",
        "pain_point": "Local engineering & production line suppliers seek reliable, low-maintenance paper straw forming machines with global patent protection.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine (Turnkey Supply + Technical Training)",
    },
]


def _tw_now_str() -> str:
    return datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M:%S")


def generate_outreach_email(lead: Dict[str, Any]) -> Dict[str, str]:
    """Generate executive B2B English machinery outreach email pitching the 1200W Glue-Free Paper Straw Machine."""
    comp = lead.get("company_name") or "Valued Partner"
    pain = lead.get("pain_point") or "Conventional 3-ply spiral paper straw machines suffer from high 5000W+ energy consumption, glue-tank maintenance, and large drying ovens."
    rec = lead.get("recommended_product") or "Bossway 1200W Glue-Free One-Piece Paper Straw Forming Machine (Turnkey Line & Patent Licensing)"

    subject = f"Patented 1200W Glue-Free Paper Straw Machine (No Drying Oven, -75% Power) — Partnership Proposal for {comp}"

    body_html = f"""
<div style="font-family:'Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.7;border:1px solid #dbe7e0;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#0f3d2e,#15803d);color:#ffffff;padding:24px 28px;">
    <div style="font-size:11px;letter-spacing:1.2px;opacity:.88;text-transform:uppercase;">TAIWAN WANG LAI BIOTECH CO., LTD. · PATENTED MACHINERY DIVISION</div>
    <h2 style="margin:6px 0 0;font-size:20px;">1200W Glue-Free One-Piece Paper Straw Forming Machine</h2>
  </div>
  <div style="padding:26px 28px;background:#ffffff;">
    <p style="margin-top:0;">Dear <strong>{comp}</strong> Team,</p>
    <p>We are <strong>Taiwan Wang Lai Biotech Co., Ltd.</strong>, the patented equipment developer in Taiwan behind the globally unique <strong>Bossway Single-Sheet Glue-Free Paper Straw Forming Machine</strong>.</p>
    <p>We are reaching out regarding <strong>equipment distribution, turnkey production lines, or regional patent licensing</strong> — strictly focused on our <strong>machinery technology</strong>:</p>
    <div style="background:#f0fdf4;border-left:4px solid #15803d;padding:13px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#14532d;">
      <strong>Industry Challenge:</strong> {pain}<br/>
      <strong>Proposed Equipment Solution:</strong> {rec}
    </div>
    <p><strong>Why Machinery Buyers &amp; Distributors Switch to Our 1200W Line:</strong></p>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>Only 1,200W Rated Power (-75% Energy Savings):</strong> Eliminates 5,000W+ spiral winders and energy-hungry drying tunnels completely.</li>
      <li><strong>0% Glue &amp; Single-Sheet Forming:</strong> Forms rigid 8mm &amp; 13mm straws from 1 continuous paper strip via thermo-pressing + water-cooling — zero glue tanks, zero cleanup downtime.</li>
      <li><strong>70% Smaller Footprint (700 × 150 cm):</strong> Built with 100% food-grade stainless steel and touchscreen HMI, ready for EU/US/Japan food-contact standards.</li>
      <li><strong>Output Quality That Sells Itself:</strong> Straws produced on this machine stay rigid for 8+ hours (0% PFAS, OK compost HOME &amp; FLUSTIX compliant).</li>
    </ul>
    <p style="margin:20px 0;">
      <a href="https://wanglai.onrender.com/en/machine" style="display:inline-block;background:#15803d;color:#ffffff;text-decoration:none;padding:11px 22px;border-radius:999px;font-weight:bold;font-size:14px;">⚙️ View 1200W Machine 3D Video &amp; Technical Specs →</a>
    </p>
    <p>Would you be open to receiving our full machine dossier (output capacity, floor layout, ROI comparison, and turnkey pricing)? Simply reply directly to this email.</p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>Taiwan Wang Lai Biotech Co., Ltd. (台灣旺萊生技股份有限公司)</strong><br/>
      Chairman Chi-Sheng Huang ｜ Export Desk: tw09090911@gmail.com ｜ Tel: +886-6-6528528<br/>
      5F, No. 161, Jiabei Rd., Jiali Dist., Tainan City, Taiwan ｜ <a href="https://wanglai.onrender.com/en/machine" style="color:#15803d;">Machine Specs &amp; Quote</a>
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
        ind_key = str(data.get("industry_key") or "global_oem").strip()
        if ind_key not in INDUSTRY_LABELS:
            ind_key = "global_oem"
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
                        str(data.get("recommended_product") or "Bossway 1200W Glue-Free Paper Straw Forming Machine").strip(),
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
            summary = f"巡航檢查完成：內建 {len(PROSPECT_POOL)} 家海外吸管機械商皆已全數建檔（可手動新增更多目標設備商）"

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

    def reset_to_machinery_pool(self) -> Dict[str, Any]:
        """Clear old domestic straw leads and seed all verified overseas machinery prospects."""
        with self._lock:
            conn = self._conn()
            try:
                conn.execute("DELETE FROM b2b_leads")
                conn.commit()
            finally:
                conn.close()
        added = 0
        for p in PROSPECT_POOL:
            res = self.add_lead(p)
            if res.get("ok"):
                added += 1
        now_s = _tw_now_str()
        summary = f"已切換為海外吸管機械買家池：成功匯入 {added} 家歐美日與東南亞機械設備商（專推 1200W 無膠成型機）"
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "reset-machinery-pool", added, 0, summary),
                )
                conn.commit()
            finally:
                conn.close()
        return {"ok": True, "added_count": added, "summary": summary}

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
