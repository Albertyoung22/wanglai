import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "runtime_data"
UPLOAD_DIR = DATA_DIR / "uploads"
TTS_CACHE_DIR = DATA_DIR / "tts_cache"
DB_PATH = DATA_DIR / "wanglai_crm.db"
SETTINGS_PATH = DATA_DIR / "runtime_settings.json"

for _d in (DATA_DIR, UPLOAD_DIR, TTS_CACHE_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "wanglai-biotech-tw0909-enterprise-secret-2026")
    HMAC_SECRET = os.environ.get("HMAC_SECRET", SECRET_KEY)
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "wanglai2026")
    ADMIN_COOKIE_NAME = "wanglai_admin_token"
    ADMIN_SESSION_TTL = int(os.environ.get("ADMIN_SESSION_TTL", "43200"))  # 12 hours

    # Optional External PostgreSQL
    DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

    # Upload limits (64 MB to support MP4 video uploads in Admin FB Auto-Post)
    MAX_CONTENT_LENGTH = 64 * 1024 * 1024  # 64 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "pdf", "ai", "eps", "svg", "xlsx", "csv", "zip"}

    # GitHub cloud-backup branch persistence
    GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
    GITHUB_REPO = os.environ.get("GITHUB_REPO", "").strip()  # e.g. "owner/repo"
    GITHUB_BACKUP_BRANCH = os.environ.get("GITHUB_BACKUP_BRANCH", "cloud-backup").strip()

    # Google Sheets optional sync
    GOOGLE_SHEETS_CREDENTIALS_JSON = os.environ.get("GOOGLE_SHEETS_CREDENTIALS_JSON", "").strip()
    GOOGLE_SHEETS_ID = os.environ.get("GOOGLE_SHEETS_ID", "").strip()

    # Keep-Alive self-ping (auto-detects Render's built-in RENDER_EXTERNAL_URL)
    KEEP_ALIVE_URL = (
        os.environ.get("KEEP_ALIVE_URL", "").strip()
        or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    )
    KEEP_ALIVE_INTERVAL = int(os.environ.get("KEEP_ALIVE_INTERVAL", "480"))  # 8 min (< Render 15 min idle timeout)

    # Offload heavy static media (videos + images) directly to Fapolu ZhanGuoCe hosting on Render
    # Saves ~99% of Render's 5 GB monthly outbound bandwidth quota & speeds up Taiwan loading!
    MEDIA_CDN_BASE = os.environ.get(
        "MEDIA_CDN_BASE",
        "https://fapolu.com.tw/wanglai" if os.environ.get("RENDER") else "",
    ).rstrip("/")

    # Site canonical URL
    SITE_URL = os.environ.get("SITE_URL", "https://www.tw0909.com").rstrip("/")

    # Marketing & Conversion Tracking (set in Render / .env when ready; empty = disabled)
    GA4_MEASUREMENT_ID = os.environ.get("GA4_MEASUREMENT_ID", "").strip()  # e.g. G-XXXXXXXXXX
    GTM_CONTAINER_ID = os.environ.get("GTM_CONTAINER_ID", "").strip()      # e.g. GTM-XXXXXXX
    GOOGLE_ADS_ID = os.environ.get("GOOGLE_ADS_ID", "").strip()            # e.g. AW-XXXXXXXXXX
    WHATSAPP_NUMBER = os.environ.get("WHATSAPP_NUMBER", "").strip()        # digits only, e.g. 886975929905
