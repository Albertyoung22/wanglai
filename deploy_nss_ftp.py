# -*- coding: utf-8 -*-
"""
Deploy `dist_nss/` to ZhanGuoCe (NSS) FTP Server -> httpdocs/wanglai/
Strictly isolated inside `httpdocs/wanglai/` (never modifies fapolu.com.tw root files).
"""
import ftplib
import os
from pathlib import Path

FTP_HOST = os.environ.get("NSS_FTP_HOST", "").strip()
FTP_USER = os.environ.get("NSS_FTP_USER", "").strip()
FTP_PASS = os.environ.get("NSS_FTP_PASS", "").strip()
REMOTE_ROOT = os.environ.get("NSS_REMOTE_ROOT", "httpdocs/wanglai").strip()
LOCAL_ROOT = Path(__file__).resolve().parent / "dist_nss"


def ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str):
    parts = [p for p in remote_dir.strip("/").split("/") if p]
    ftp.cwd("/")
    for part in parts:
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part)
            ftp.cwd(part)


def main():
    if not (FTP_HOST and FTP_USER and FTP_PASS):
        raise SystemExit("Please set NSS_FTP_HOST, NSS_FTP_USER, and NSS_FTP_PASS environment variables.")
    if not LOCAL_ROOT.exists():
        raise SystemExit("dist_nss/ does not exist. Run build_nss_dist.py first.")

    print(f"Connecting to ZhanGuoCe FTP {FTP_HOST}...")
    ftp = ftplib.FTP()
    ftp.connect(FTP_HOST, 21, timeout=30)
    ftp.login(FTP_USER, FTP_PASS)
    ftp.set_pasv(True)
    print("FTP login successful!")

    ensure_remote_dir(ftp, REMOTE_ROOT)

    uploaded = 0
    for root, dirs, files in os.walk(LOCAL_ROOT):
        rel_dir = Path(root).relative_to(LOCAL_ROOT).as_posix()
        target_dir = REMOTE_ROOT if rel_dir == "." else f"{REMOTE_ROOT}/{rel_dir}"
        ensure_remote_dir(ftp, target_dir)

        for fname in files:
            local_file = Path(root) / fname
            with open(local_file, "rb") as fp:
                ftp.storbinary(f"STOR {fname}", fp)
            uploaded += 1
            print(f"  [{uploaded}] {target_dir}/{fname} ({local_file.stat().st_size:,} bytes)")

    ftp.quit()
    print(f"\nDeployment complete! Uploaded {uploaded} files to https://fapolu.com.tw/wanglai/")


if __name__ == "__main__":
    main()
