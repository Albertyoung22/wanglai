# -*- coding: utf-8 -*-
"""
Dual-Layer CRM Storage Service (SQLite default + Optional External PostgreSQL)
Also manages persistent runtime settings (SMTP & Cloud Backup parameters) and CSV exports.
"""
import csv
import io
import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import Config, DB_PATH, SETTINGS_PATH

_lock = threading.Lock()

DEFAULT_SETTINGS = {
    "smtp_enabled": False,
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_use_tls": True,
    "smtp_username": "",
    "smtp_password": "",
    "smtp_from_name": "台灣旺萊生技股份有限公司",
    "smtp_from_email": "tw09090911@gmail.com",
    "admin_notify_email": "tw09090911@gmail.com",
    "github_backup_enabled": bool(Config.GITHUB_TOKEN and Config.GITHUB_REPO),
    "github_repo": Config.GITHUB_REPO,
    "github_branch": Config.GITHUB_BACKUP_BRANCH,
    "google_sheets_enabled": bool(Config.GOOGLE_SHEETS_CREDENTIALS_JSON and Config.GOOGLE_SHEETS_ID),
    "fb_page_id": os.environ.get("FB_PAGE_ID", "1559067233948543").strip(),
    "fb_page_access_token": os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip(),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


class StorageService:
    def __init__(self):
        self.pg_url = Config.DATABASE_URL
        self.use_pg = False
        self._pg_module = None
        if self.pg_url:
            try:
                import psycopg2  # type: ignore
                import psycopg2.extras  # type: ignore
                self._pg_module = psycopg2
                self.use_pg = True
            except Exception:
                self.use_pg = False
        self.init_db()

    def _connect_sqlite(self):
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _connect_pg(self):
        return self._pg_module.connect(self.pg_url)

    def init_db(self):
        with _lock:
            if self.use_pg:
                try:
                    conn = self._connect_pg()
                    cur = conn.cursor()
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS rfq_inquiries (
                            id TEXT PRIMARY KEY,
                            created_at TEXT NOT NULL,
                            updated_at TEXT NOT NULL,
                            lang TEXT NOT NULL,
                            company TEXT NOT NULL,
                            contact_name TEXT NOT NULL,
                            email TEXT NOT NULL,
                            phone TEXT NOT NULL,
                            country TEXT DEFAULT '',
                            items_json TEXT NOT NULL,
                            message TEXT DEFAULT '',
                            attachment_name TEXT DEFAULT '',
                            attachment_stored TEXT DEFAULT '',
                            status TEXT NOT NULL DEFAULT 'new',
                            admin_notes TEXT DEFAULT ''
                        )
                        """
                    )
                    conn.commit()
                    cur.close()
                    conn.close()
                    return
                except Exception:
                    self.use_pg = False

            conn = self._connect_sqlite()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rfq_inquiries (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    lang TEXT NOT NULL,
                    company TEXT NOT NULL,
                    contact_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    country TEXT DEFAULT '',
                    items_json TEXT NOT NULL,
                    message TEXT DEFAULT '',
                    attachment_name TEXT DEFAULT '',
                    attachment_stored TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'new',
                    admin_notes TEXT DEFAULT ''
                )
                """
            )
            conn.commit()
            conn.close()

    def create_rfq(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        rfq_id = f"WL-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        now = _now_iso()
        record = {
            "id": rfq_id,
            "created_at": now,
            "updated_at": now,
            "lang": payload.get("lang", "zh-TW"),
            "company": payload.get("company", "").strip(),
            "contact_name": payload.get("contact_name", "").strip(),
            "email": payload.get("email", "").strip(),
            "phone": payload.get("phone", "").strip(),
            "country": payload.get("country", "").strip(),
            "items_json": json.dumps(payload.get("items", []), ensure_ascii=False),
            "message": payload.get("message", "").strip(),
            "attachment_name": payload.get("attachment_name", ""),
            "attachment_stored": payload.get("attachment_stored", ""),
            "status": "new",
            "admin_notes": "",
        }
        cols = list(record.keys())
        vals = [record[c] for c in cols]

        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor()
                placeholders = ", ".join(["%s"] * len(cols))
                cur.execute(
                    f"INSERT INTO rfq_inquiries ({', '.join(cols)}) VALUES ({placeholders})",
                    vals,
                )
                conn.commit()
                cur.close()
                conn.close()
            else:
                conn = self._connect_sqlite()
                placeholders = ", ".join(["?"] * len(cols))
                conn.execute(
                    f"INSERT INTO rfq_inquiries ({', '.join(cols)}) VALUES ({placeholders})",
                    vals,
                )
                conn.commit()
                conn.close()

        record["items"] = payload.get("items", [])
        return record

    def list_rfqs(self, status_filter: str = "") -> List[Dict[str, Any]]:
        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor(cursor_factory=self._pg_module.extras.RealDictCursor)
                if status_filter and status_filter != "all":
                    cur.execute(
                        "SELECT * FROM rfq_inquiries WHERE status = %s ORDER BY created_at DESC",
                        (status_filter,),
                    )
                else:
                    cur.execute("SELECT * FROM rfq_inquiries ORDER BY created_at DESC")
                rows = [dict(r) for r in cur.fetchall()]
                cur.close()
                conn.close()
            else:
                conn = self._connect_sqlite()
                if status_filter and status_filter != "all":
                    rows = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT * FROM rfq_inquiries WHERE status = ? ORDER BY created_at DESC",
                            (status_filter,),
                        ).fetchall()
                    ]
                else:
                    rows = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT * FROM rfq_inquiries ORDER BY created_at DESC"
                        ).fetchall()
                    ]
                conn.close()

        for r in rows:
            try:
                r["items"] = json.loads(r.get("items_json") or "[]")
            except Exception:
                r["items"] = []
        return rows

    def get_rfq(self, rfq_id: str) -> Optional[Dict[str, Any]]:
        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor(cursor_factory=self._pg_module.extras.RealDictCursor)
                cur.execute("SELECT * FROM rfq_inquiries WHERE id = %s", (rfq_id,))
                row = cur.fetchone()
                cur.close()
                conn.close()
                data = dict(row) if row else None
            else:
                conn = self._connect_sqlite()
                row = conn.execute("SELECT * FROM rfq_inquiries WHERE id = ?", (rfq_id,)).fetchone()
                conn.close()
                data = dict(row) if row else None

        if data:
            try:
                data["items"] = json.loads(data.get("items_json") or "[]")
            except Exception:
                data["items"] = []
        return data

    def update_rfq(self, rfq_id: str, status: Optional[str], admin_notes: Optional[str]) -> Optional[Dict[str, Any]]:
        existing = self.get_rfq(rfq_id)
        if not existing:
            return None
        new_status = status if status in ("new", "in_progress", "quoted", "won", "archived") else existing["status"]
        new_notes = admin_notes if admin_notes is not None else existing["admin_notes"]
        now = _now_iso()

        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor()
                cur.execute(
                    "UPDATE rfq_inquiries SET status=%s, admin_notes=%s, updated_at=%s WHERE id=%s",
                    (new_status, new_notes, now, rfq_id),
                )
                conn.commit()
                cur.close()
                conn.close()
            else:
                conn = self._connect_sqlite()
                conn.execute(
                    "UPDATE rfq_inquiries SET status=?, admin_notes=?, updated_at=? WHERE id=?",
                    (new_status, new_notes, now, rfq_id),
                )
                conn.commit()
                conn.close()

        return self.get_rfq(rfq_id)

    def delete_rfq(self, rfq_id: str) -> bool:
        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor()
                cur.execute("DELETE FROM rfq_inquiries WHERE id=%s", (rfq_id,))
                deleted = cur.rowcount > 0
                conn.commit()
                cur.close()
                conn.close()
                return deleted
            conn = self._connect_sqlite()
            cur = conn.execute("DELETE FROM rfq_inquiries WHERE id=?", (rfq_id,))
            deleted = cur.rowcount > 0
            conn.commit()
            conn.close()
            return deleted

    def count_rfqs(self) -> int:
        with _lock:
            if self.use_pg:
                conn = self._connect_pg()
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM rfq_inquiries")
                cnt = cur.fetchone()[0]
                cur.close()
                conn.close()
                return int(cnt)
            conn = self._connect_sqlite()
            cnt = conn.execute("SELECT COUNT(*) FROM rfq_inquiries").fetchone()[0]
            conn.close()
            return int(cnt)

    def export_csv(self) -> str:
        rows = self.list_rfqs()
        buf = io.StringIO()
        buf.write("\ufeff")  # UTF-8 BOM for Excel compatibility
        writer = csv.writer(buf)
        writer.writerow([
            "RFQ ID", "Created At", "Updated At", "Status", "Lang",
            "Company", "Contact Name", "Email", "Phone", "Country",
            "Items Summary", "Message", "Attachment", "Admin Notes",
        ])
        for r in rows:
            items_str = "; ".join(
                f"{it.get('name', it.get('sku', ''))} x {it.get('qty', 1)}"
                for it in r.get("items", [])
            )
            writer.writerow([
                r["id"], r["created_at"], r["updated_at"], r["status"], r["lang"],
                r["company"], r["contact_name"], r["email"], r["phone"], r["country"],
                items_str, r["message"], r["attachment_name"], r["admin_notes"],
            ])
        return buf.getvalue()

    # ---------- Runtime Settings ----------
    def get_settings(self) -> Dict[str, Any]:
        settings = dict(DEFAULT_SETTINGS)
        if SETTINGS_PATH.exists():
            try:
                saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    settings.update(saved)
            except Exception:
                pass
        return settings

    def save_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        current = self.get_settings()
        allowed_keys = set(DEFAULT_SETTINGS.keys())
        for k, v in updates.items():
            if k in allowed_keys:
                if k in ("smtp_password", "fb_page_access_token") and v == "********":
                    continue
                current[k] = v
        SETTINGS_PATH.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
        return current


storage = StorageService()
