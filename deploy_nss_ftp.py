# -*- coding: utf-8 -*-
"""
Deploy `dist_nss/` to ZhanGuoCe (NSS) FTP Server -> httpdocs/wanglai/
- Strictly isolated inside `httpdocs/wanglai/` (never modifies fapolu.com.tw root files).
- Auto-loads `.env` if present (never tracked by git).
- Incremental SHA-256 manifest (`.nss_deploy_manifest.json`) skips unchanged files for ~2s deploys.
  Pass `--full` to force uploading all files.
"""
import ftplib
import hashlib
import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LOCAL_ROOT = BASE_DIR / "dist_nss"
MANIFEST_PATH = BASE_DIR / ".nss_deploy_manifest.json"


def _load_dotenv():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str, ensured: set):
    if remote_dir in ensured:
        return
    parts = [p for p in remote_dir.strip("/").split("/") if p]
    ftp.cwd("/")
    cur = ""
    for part in parts:
        cur = f"{cur}/{part}"
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part)
            ftp.cwd(part)
        ensured.add(cur.lstrip("/"))


def main():
    _load_dotenv()
    full_mode = "--full" in sys.argv
    ftp_host = os.environ.get("NSS_FTP_HOST", "").strip()
    ftp_user = os.environ.get("NSS_FTP_USER", "").strip()
    ftp_pass = os.environ.get("NSS_FTP_PASS", "").strip()
    remote_root = os.environ.get("NSS_REMOTE_ROOT", "httpdocs/wanglai").strip()

    if not (ftp_host and ftp_user and ftp_pass):
        raise SystemExit("Please set NSS_FTP_HOST, NSS_FTP_USER, and NSS_FTP_PASS (env vars or .env).")
    if not LOCAL_ROOT.exists():
        raise SystemExit("dist_nss/ does not exist. Run build_nss_dist.py first.")

    prev_manifest = {}
    if not full_mode and MANIFEST_PATH.exists():
        try:
            prev_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            prev_manifest = {}

    to_upload = []
    new_manifest = {}
    for root, _, files in os.walk(LOCAL_ROOT):
        for fname in files:
            local_file = Path(root) / fname
            rel_posix = local_file.relative_to(LOCAL_ROOT).as_posix()
            digest = _sha256(local_file)
            new_manifest[rel_posix] = digest
            if full_mode or prev_manifest.get(rel_posix) != digest:
                to_upload.append((rel_posix, local_file))

    if not to_upload:
        print("All files in dist_nss/ are already up to date on ZhanGuoCe FTP! (Use --full to force upload)")
        return

    print(f"Connecting to ZhanGuoCe FTP {ftp_host}... ({len(to_upload)} changed / {len(new_manifest)} total files)")
    ftp = ftplib.FTP()
    ftp.connect(ftp_host, 21, timeout=30)
    ftp.login(ftp_user, ftp_pass)
    ftp.set_pasv(True)
    print("FTP login successful!")

    ensured = set()
    ensure_remote_dir(ftp, remote_root, ensured)

    for idx, (rel_posix, local_file) in enumerate(to_upload, 1):
        rel_dir = Path(rel_posix).parent.as_posix()
        target_dir = remote_root if rel_dir == "." else f"{remote_root}/{rel_dir}"
        ensure_remote_dir(ftp, target_dir, ensured)
        ftp.cwd(f"/{target_dir}")
        with open(local_file, "rb") as fp:
            ftp.storbinary(f"STOR {local_file.name}", fp)
        print(f"  [{idx}/{len(to_upload)}] {target_dir}/{local_file.name} ({local_file.stat().st_size:,} bytes)")

    ftp.quit()
    MANIFEST_PATH.write_text(json.dumps(new_manifest, indent=2), encoding="utf-8")
    print(f"\nDeployment complete! Uploaded {len(to_upload)} file(s) to https://fapolu.com.tw/wanglai/")


if __name__ == "__main__":
    main()
