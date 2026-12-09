# -*- coding: utf-8 -*-
"""
Cloud Persistence & Anti-Data-Loss Service
1. GitHub dedicated backup branch (`cloud-backup`) auto-backup with `[skip ci]`
2. Startup auto-restore from `cloud-backup` branch if local storage was wiped by cloud redeployment
3. Optional Google Sheets real-time append sync
"""
import base64
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import requests

from config import Config, DB_PATH, SETTINGS_PATH, UPLOAD_DIR


class CloudBackupService:
    def __init__(self):
        self.token = Config.GITHUB_TOKEN
        self.repo = Config.GITHUB_REPO
        self.branch = Config.GITHUB_BACKUP_BRANCH or "cloud-backup"
        self._lock = threading.Lock()
        self.last_backup_at: Optional[str] = None
        self.last_backup_status: str = "idle"

    @property
    def github_configured(self) -> bool:
        return bool(self.token and self.repo)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _ensure_branch(self) -> bool:
        if not self.github_configured:
            return False
        ref_url = f"https://api.github.com/repos/{self.repo}/git/ref/heads/{self.branch}"
        r = requests.get(ref_url, headers=self._headers(), timeout=15)
        if r.status_code == 200:
            return True
        # Create branch from default branch
        repo_r = requests.get(f"https://api.github.com/repos/{self.repo}", headers=self._headers(), timeout=15)
        if repo_r.status_code != 200:
            return False
        default_branch = repo_r.json().get("default_branch", "main")
        base_ref = requests.get(
            f"https://api.github.com/repos/{self.repo}/git/ref/heads/{default_branch}",
            headers=self._headers(),
            timeout=15,
        )
        if base_ref.status_code != 200:
            return False
        sha = base_ref.json()["object"]["sha"]
        create_r = requests.post(
            f"https://api.github.com/repos/{self.repo}/git/refs",
            headers=self._headers(),
            json={"ref": f"refs/heads/{self.branch}", "sha": sha},
            timeout=15,
        )
        return create_r.status_code in (200, 201)

    def _upload_file_to_github(self, remote_path: str, content_bytes: bytes, message: str) -> bool:
        url = f"https://api.github.com/repos/{self.repo}/contents/{remote_path}"
        sha = None
        get_r = requests.get(url, headers=self._headers(), params={"ref": self.branch}, timeout=15)
        if get_r.status_code == 200:
            sha = get_r.json().get("sha")

        payload: Dict[str, Any] = {
            "message": f"{message} [skip ci]",
            "content": base64.b64encode(content_bytes).decode("ascii"),
            "branch": self.branch,
        }
        if sha:
            payload["sha"] = sha
        put_r = requests.put(url, headers=self._headers(), json=payload, timeout=20)
        return put_r.status_code in (200, 201)

    def backup_now(self, extra_upload_file: Optional[Path] = None, reason: str = "auto-backup") -> Dict[str, Any]:
        if not self.github_configured:
            self.last_backup_status = "github_not_configured"
            return {"ok": False, "status": "github_not_configured"}

        with self._lock:
            try:
                if not self._ensure_branch():
                    self.last_backup_status = "branch_error"
                    return {"ok": False, "status": "branch_error"}

                ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                uploaded = []
                if DB_PATH.exists():
                    if self._upload_file_to_github(
                        "backup/wanglai_crm.db", DB_PATH.read_bytes(), f"chore(backup): sync CRM DB ({reason}) {ts}"
                    ):
                        uploaded.append("wanglai_crm.db")
                if SETTINGS_PATH.exists():
                    if self._upload_file_to_github(
                        "backup/runtime_settings.json",
                        SETTINGS_PATH.read_bytes(),
                        f"chore(backup): sync settings ({reason}) {ts}",
                    ):
                        uploaded.append("runtime_settings.json")
                if extra_upload_file and extra_upload_file.exists():
                    if self._upload_file_to_github(
                        f"backup/uploads/{extra_upload_file.name}",
                        extra_upload_file.read_bytes(),
                        f"chore(backup): archive attachment {extra_upload_file.name}",
                    ):
                        uploaded.append(extra_upload_file.name)

                self.last_backup_at = ts
                self.last_backup_status = f"ok ({len(uploaded)} files)"
                return {"ok": True, "uploaded": uploaded, "timestamp": ts}
            except Exception as exc:
                self.last_backup_status = f"error: {exc}"
                return {"ok": False, "error": str(exc)}

    def backup_async(self, extra_upload_file: Optional[Path] = None, reason: str = "rfq-update"):
        if not self.github_configured:
            return
        t = threading.Thread(target=self.backup_now, args=(extra_upload_file, reason), daemon=True)
        t.start()

    def restore_on_startup(self) -> Dict[str, Any]:
        """Automatically restore CRM DB, settings, and uploads from GitHub cloud-backup branch on cold start."""
        if not self.github_configured:
            return {"restored": False, "reason": "github_not_configured"}

        restored_files = []
        try:
            # Restore DB if local DB doesn't exist or is tiny/empty
            for remote, local in [
                ("backup/wanglai_crm.db", DB_PATH),
                ("backup/runtime_settings.json", SETTINGS_PATH),
            ]:
                url = f"https://api.github.com/repos/{self.repo}/contents/{remote}"
                r = requests.get(url, headers=self._headers(), params={"ref": self.branch}, timeout=15)
                if r.status_code == 200 and r.json().get("content"):
                    raw = base64.b64decode(r.json()["content"])
                    if not local.exists() or local.stat().st_size < 4096:
                        local.write_bytes(raw)
                        restored_files.append(local.name)

            # Restore uploads directory
            uploads_url = f"https://api.github.com/repos/{self.repo}/contents/backup/uploads"
            ur = requests.get(uploads_url, headers=self._headers(), params={"ref": self.branch}, timeout=15)
            if ur.status_code == 200 and isinstance(ur.json(), list):
                for entry in ur.json():
                    name = entry.get("name")
                    dl_url = entry.get("download_url")
                    if name and dl_url and not (UPLOAD_DIR / name).exists():
                        fr = requests.get(dl_url, timeout=20)
                        if fr.status_code == 200:
                            (UPLOAD_DIR / name).write_bytes(fr.content)
                            restored_files.append(f"uploads/{name}")

            return {"restored": True, "files": restored_files}
        except Exception as exc:
            return {"restored": False, "error": str(exc)}

    def sync_google_sheets_async(self, rfq_record: Dict[str, Any]):
        if not (Config.GOOGLE_SHEETS_CREDENTIALS_JSON and Config.GOOGLE_SHEETS_ID):
            return

        def _worker():
            try:
                import gspread  # type: ignore
                from google.oauth2.service_account import Credentials  # type: ignore

                creds_dict = json.loads(Config.GOOGLE_SHEETS_CREDENTIALS_JSON)
                scopes = ["https://www.googleapis.com/auth/spreadsheets"]
                creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
                client = gspread.authorize(creds)
                sheet = client.open_by_key(Config.GOOGLE_SHEETS_ID).sheet1
                items_str = "; ".join(
                    f"{i.get('name', i.get('sku', ''))} x {i.get('qty', 1)}"
                    for i in rfq_record.get("items", [])
                )
                sheet.append_row([
                    rfq_record["id"],
                    rfq_record["created_at"],
                    rfq_record["status"],
                    rfq_record["company"],
                    rfq_record["contact_name"],
                    rfq_record["email"],
                    rfq_record["phone"],
                    rfq_record["country"],
                    items_str,
                    rfq_record["message"],
                    rfq_record["attachment_name"],
                ])
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()


backup_service = CloudBackupService()
