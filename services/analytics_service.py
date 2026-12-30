# -*- coding: utf-8 -*-
"""
Privacy-Friendly Built-in Traffic & Pageview Analytics Service
- Stores pageviews in SQLite (`wanglai_crm.db` -> `page_views` table) so GitHub cloud-backup
  and startup auto-restore automatically preserve traffic history across Render restarts.
- Filters out bots, crawlers, and keep-alive pings.
- Computes KPIs (Today / 7d / 30d / All-Time PV & UV), 14-day daily trend, Top Pages,
  Language breakdown, Device breakdown, Referrer sources, Recent visits, and CSV export.
"""
import csv
import hashlib
import io
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from config import DB_PATH

TW_TZ = timezone(timedelta(hours=8))
_lock = threading.Lock()

BOT_KEYWORDS = (
    "bot",
    "crawler",
    "spider",
    "slurp",
    "bingpreview",
    "facebookexternalhit",
    "whatsapp",
    "telegrambot",
    "headless",
    "puppeteer",
    "playwright",
    "curl/",
    "wget/",
    "python-requests",
    "python-urllib",
    "go-http-client",
    "render-health",
    "uptimerobot",
    "pingdom",
    "monitoring",
)

IGNORED_PATH_PREFIXES = ("/api/", "/static/", "/admin", "/ping", "/favicon", "/robots.txt", "/sitemap.xml", "/old-site")

PATH_LABELS = {
    "/": "🏠 首頁總覽",
    "/products": "📦 產品與規格",
    "/tools": "🧮 智慧試算與 ESG",
    "/certifications": "🏅 國際認證與檢驗",
    "/gallery": "🖼️ 產品與實拍圖庫",
    "/about": "🏢 關於旺萊生技",
    "/rfq": "📩 線上詢價單",
    "/spirits": "🍶 職人酒品與醇化專頁",
    "/en/straws": "🇺🇸 EN 紙吸管專頁",
    "/en/machine": "🇺🇸 EN 成型機專頁",
    "/thank-you": "🎉 詢價完成頁",
}


def _label_for_path(path: str, page_title: str = "") -> str:
    if page_title and page_title.strip():
        return page_title.strip()[:80]
    norm = _normalize_path(path)
    return PATH_LABELS.get(norm, norm)


def _tw_now() -> datetime:
    return datetime.now(TW_TZ)


def _is_bot(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    if not ua:
        return True
    return any(k in ua for k in BOT_KEYWORDS)


def _detect_device(user_agent: str) -> str:
    ua = (user_agent or "").lower()
    if any(k in ua for k in ("ipad", "tablet", "playbook", "silk")):
        return "tablet"
    if any(k in ua for k in ("mobi", "android", "iphone", "ipod", "windows phone")):
        return "mobile"
    return "desktop"


def _classify_referrer(ref: str, host: str = "") -> str:
    raw = (ref or "").strip()
    if not raw:
        return "Direct (直接造訪)"
    try:
        parsed = urlparse(raw)
        dom = (parsed.netloc or "").lower()
        if dom.startswith("www."):
            dom = dom[4:]
    except Exception:
        return "Direct (直接造訪)"

    if not dom:
        return "Direct (直接造訪)"
    host_clean = (host or "").lower().replace("www.", "").split(":")[0]
    if host_clean and (dom == host_clean or dom.endswith("." + host_clean)):
        return "Direct (站內切換)"
    if "google." in dom:
        return "Google 搜尋"
    if "facebook." in dom or "fb." in dom or "l.facebook." in dom or "m.facebook." in dom:
        return "Facebook"
    if "line." in dom or "lin.ee" in dom:
        return "LINE 官方帳號"
    if "youtube." in dom or "youtu.be" in dom:
        return "YouTube"
    if "instagram." in dom:
        return "Instagram"
    if "bing." in dom or "yahoo." in dom or "duckduckgo." in dom:
        return "其他搜尋引擎"
    return dom[:48]


def _normalize_path(path: str) -> str:
    p = (path or "/").split("?")[0].split("#")[0].strip()
    if not p.startswith("/"):
        p = "/" + p
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p[:120]


class AnalyticsService:
    def __init__(self):
        self._last_backup_ts = 0.0
        self._hits_since_backup = 0
        self.init_table()

    def _connect(self):
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection):
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS page_views (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                day TEXT NOT NULL,
                path TEXT NOT NULL,
                lang TEXT NOT NULL,
                device TEXT NOT NULL,
                referrer TEXT NOT NULL,
                visitor_hash TEXT NOT NULL,
                ip TEXT NOT NULL DEFAULT '',
                page_title TEXT NOT NULL DEFAULT ''
            )
            """
        )
        # Auto-migrate existing DBs created before ip / page_title columns existed
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(page_views)").fetchall()}
        if "ip" not in cols:
            conn.execute("ALTER TABLE page_views ADD COLUMN ip TEXT NOT NULL DEFAULT ''")
        if "page_title" not in cols:
            conn.execute("ALTER TABLE page_views ADD COLUMN page_title TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pv_day ON page_views(day)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pv_path ON page_views(path)")

    def init_table(self):
        with _lock:
            conn = self._connect()
            self._ensure_schema(conn)
            conn.commit()
            conn.close()

    def record_pageview(
        self,
        path: str,
        lang: str = "zh-TW",
        user_agent: str = "",
        referrer: str = "",
        ip: str = "",
        host: str = "",
        page_title: str = "",
        backup_callback=None,
    ) -> bool:
        norm_path = _normalize_path(path)
        if any(norm_path.startswith(pref) for pref in IGNORED_PATH_PREFIXES):
            return False
        if _is_bot(user_agent):
            return False

        now = _tw_now()
        ts_str = now.strftime("%Y-%m-%d %H:%M:%S")
        day_str = now.strftime("%Y-%m-%d")
        device = _detect_device(user_agent)
        ref_label = _classify_referrer(referrer, host)
        clean_lang = (lang or "zh-TW")[:12]
        clean_ip = (ip or "").strip()[:64]
        clean_title = _label_for_path(norm_path, page_title)

        # Daily visitor fingerprint for UV counting
        raw_fp = f"{clean_ip}|{user_agent}|{day_str}|wanglai-pv"
        visitor_hash = hashlib.sha256(raw_fp.encode("utf-8", "ignore")).hexdigest()[:16]

        should_backup = False
        with _lock:
            conn = self._connect()
            self._ensure_schema(conn)
            conn.execute(
                """
                INSERT INTO page_views (ts, day, path, lang, device, referrer, visitor_hash, ip, page_title)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts_str, day_str, norm_path, clean_lang, device, ref_label, visitor_hash, clean_ip, clean_title),
            )
            conn.commit()
            conn.close()

            self._hits_since_backup += 1
            now_mono = time.time()
            if backup_callback and (
                self._hits_since_backup >= 5 or (now_mono - self._last_backup_ts) >= 180
            ):
                self._hits_since_backup = 0
                self._last_backup_ts = now_mono
                should_backup = True

        if should_backup and backup_callback:
            try:
                backup_callback(reason="analytics-sync")
            except Exception:
                pass
        return True

    def get_summary(self, days: int = 14) -> Dict[str, Any]:
        days = max(7, min(int(days or 14), 90))
        now = _tw_now()
        today_str = now.strftime("%Y-%m-%d")
        d7_str = (now - timedelta(days=6)).strftime("%Y-%m-%d")
        d30_str = (now - timedelta(days=29)).strftime("%Y-%m-%d")
        start_trend_str = (now - timedelta(days=days - 1)).strftime("%Y-%m-%d")

        with _lock:
            conn = self._connect()
            self._ensure_schema(conn)

            def _kpi(where_sql: str, params=()):
                row = conn.execute(
                    f"SELECT COUNT(*) AS pv, COUNT(DISTINCT visitor_hash) AS uv FROM page_views {where_sql}",
                    params,
                ).fetchone()
                return {"pv": int(row["pv"] or 0), "uv": int(row["uv"] or 0)}

            kpi_today = _kpi("WHERE day = ?", (today_str,))
            kpi_7d = _kpi("WHERE day >= ?", (d7_str,))
            kpi_30d = _kpi("WHERE day >= ?", (d30_str,))
            kpi_all = _kpi("")

            # Daily trend for last `days`
            trend_rows = conn.execute(
                """
                SELECT day, COUNT(*) AS pv, COUNT(DISTINCT visitor_hash) AS uv
                FROM page_views
                WHERE day >= ?
                GROUP BY day
                ORDER BY day ASC
                """,
                (start_trend_str,),
            ).fetchall()
            trend_map = {r["day"]: {"pv": int(r["pv"]), "uv": int(r["uv"])} for r in trend_rows}
            daily_trend: List[Dict[str, Any]] = []
            for i in range(days):
                d_str = (now - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
                item = trend_map.get(d_str, {"pv": 0, "uv": 0})
                daily_trend.append({"day": d_str, "label": d_str[5:], "pv": item["pv"], "uv": item["uv"]})

            # Top pages (30d)
            top_pages = [
                {
                    "path": r["path"],
                    "label": _label_for_path(r["path"], r["page_title"]),
                    "pv": int(r["pv"]),
                    "uv": int(r["uv"]),
                }
                for r in conn.execute(
                    """
                    SELECT path, MAX(page_title) AS page_title, COUNT(*) AS pv, COUNT(DISTINCT visitor_hash) AS uv
                    FROM page_views
                    WHERE day >= ?
                    GROUP BY path
                    ORDER BY pv DESC
                    LIMIT 12
                    """,
                    (d30_str,),
                ).fetchall()
            ]

            # Languages (30d)
            by_lang = [
                {"lang": r["lang"], "pv": int(r["pv"])}
                for r in conn.execute(
                    """
                    SELECT lang, COUNT(*) AS pv
                    FROM page_views
                    WHERE day >= ?
                    GROUP BY lang
                    ORDER BY pv DESC
                    """,
                    (d30_str,),
                ).fetchall()
            ]

            # Devices (30d)
            by_device = [
                {"device": r["device"], "pv": int(r["pv"])}
                for r in conn.execute(
                    """
                    SELECT device, COUNT(*) AS pv
                    FROM page_views
                    WHERE day >= ?
                    GROUP BY device
                    ORDER BY pv DESC
                    """,
                    (d30_str,),
                ).fetchall()
            ]

            # Referrers (30d)
            by_referrer = [
                {"referrer": r["referrer"], "pv": int(r["pv"])}
                for r in conn.execute(
                    """
                    SELECT referrer, COUNT(*) AS pv
                    FROM page_views
                    WHERE day >= ?
                    GROUP BY referrer
                    ORDER BY pv DESC
                    LIMIT 10
                    """,
                    (d30_str,),
                ).fetchall()
            ]

            # Recent 30 visits
            recent = [
                {
                    "ts": r["ts"],
                    "path": r["path"],
                    "page_label": _label_for_path(r["path"], r["page_title"]),
                    "ip": r["ip"] or "-",
                    "lang": r["lang"],
                    "device": r["device"],
                    "referrer": r["referrer"],
                }
                for r in conn.execute(
                    """
                    SELECT ts, path, page_title, ip, lang, device, referrer
                    FROM page_views
                    ORDER BY id DESC
                    LIMIT 30
                    """
                ).fetchall()
            ]
            conn.close()

        return {
            "ok": True,
            "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "kpi": {
                "today": kpi_today,
                "last_7d": kpi_7d,
                "last_30d": kpi_30d,
                "all_time": kpi_all,
            },
            "daily_trend": daily_trend,
            "top_pages": top_pages,
            "by_lang": by_lang,
            "by_device": by_device,
            "by_referrer": by_referrer,
            "recent": recent,
        }

    def export_csv(self) -> str:
        with _lock:
            conn = self._connect()
            self._ensure_schema(conn)
            rows = conn.execute(
                "SELECT id, ts, day, path, page_title, ip, lang, device, referrer, visitor_hash FROM page_views ORDER BY id DESC LIMIT 10000"
            ).fetchall()
            conn.close()

        buf = io.StringIO()
        buf.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(buf)
        writer.writerow(["ID", "時間 (UTC+8)", "日期", "瀏覽頁面", "路徑", "來源 IP", "語系", "裝置", "流量來源", "訪客雜湊"])
        for r in rows:
            writer.writerow([
                r["id"],
                r["ts"],
                r["day"],
                _label_for_path(r["path"], r["page_title"]),
                r["path"],
                r["ip"] or "-",
                r["lang"],
                r["device"],
                r["referrer"],
                r["visitor_hash"],
            ])
        return buf.getvalue()
