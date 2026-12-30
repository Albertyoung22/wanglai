# -*- coding: utf-8 -*-
"""
Official Meta Graph API (v21.0) Facebook Page Auto-Publisher
Supports:
- Text posts
- Single photo + text posts
- Multi-photo carousel + text posts
- Video (MP4/MOV) + text posts
- Immediate publishing & Scheduled publishing (10 min to 30 days ahead)
Target Page: Taiwan Wang Lai Biotech (https://www.facebook.com/profile.php?id=61597380750795&locale=zh_TW)
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from config import BASE_DIR, DATA_DIR
from services.storage import storage

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
GRAPH_VIDEO_BASE = f"https://graph-video.facebook.com/{GRAPH_API_VERSION}"
FB_HISTORY_PATH = DATA_DIR / "fb_post_history.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi"}

BUILTIN_MEDIA_LABELS = {
    "static/videos/cg_straw_8h.mp4": "🧋 珍奶 8 小時耐泡實測影片（9秒）",
    "static/videos/cg_straw_compost.mp4": "🌱 100% 家庭堆肥分解影片（9秒）",
    "static/videos/hero_mascot.mp4": "🍍 旺萊寶 3D 品牌開場動畫",
    "static/videos/cg_machine_real3d.mp4": "🎬 1200W 成型機實機 1:1 3D CG 運鏡動畫（12秒）",
    "static/videos/cg_machine.mp4": "⚙️ 1200W 無膠紙吸管成型機介紹影片",
    "static/videos/cg_noodles.mp4": "🍜 關廟五道日曬養生蕎麥麵影片",
    "static/videos/cg_sake_aging.mp4": "🍶 24 個月果醋與液體醇化科技影片",
    "static/videos/yiqizui_sake_15.mp4": "🍶 一起醉 147 香米清酒 15度750ml 形象片（20秒）",
    "static/videos/strong_burdock_whisky.mp4": "🥃 強蒡威士忌 43度700ml 形象片（10秒）",
    "static/videos/spinning_sufi_aging.mp4": "🌀 旋轉蘇菲專利液體醇化系統形象片（20秒）",
    "static/videos/cg_certifications.mp4": "🏆 八大國際權威認證介紹影片",
    "static/images/original/eco-friendly-paper-straws-the-sustainable-choice-for-a-better-planet_22_paper_straws_comparison_en.png": "📊 旺萊 vs 傳統紙吸管實測對比圖",
    "static/images/original/about-us_54_bossway_paper_straws.jpg": "📸 Bossway 一體成型紙吸管實品照",
    "static/images/original/home_56_wanglai_paper_straws_image.png": "📸 台灣旺萊無膠紙吸管主視覺圖",
}


def _now_str() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


def get_fb_credentials() -> Dict[str, str]:
    settings = storage.get_settings()
    page_id = (settings.get("fb_page_id") or os.environ.get("FB_PAGE_ID", "1559067233948543")).strip()
    token = (settings.get("fb_page_access_token") or os.environ.get("FB_PAGE_ACCESS_TOKEN", "")).strip()
    return {"page_id": page_id, "access_token": token}


def load_post_history() -> List[Dict[str, Any]]:
    if not FB_HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(FB_HISTORY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _append_history(entry: Dict[str, Any]) -> None:
    rows = load_post_history()
    rows.insert(0, entry)
    FB_HISTORY_PATH.write_text(
        json.dumps(rows[:50], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def list_builtin_media() -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    for rel_path, label in BUILTIN_MEDIA_LABELS.items():
        full = BASE_DIR / rel_path
        if full.exists():
            ext = full.suffix.lower()
            items.append({
                "path": rel_path,
                "label": label,
                "type": "video" if ext in VIDEO_EXTS else "image",
                "url": f"/{rel_path}",
            })
    return items


def _parse_graph_error(resp: requests.Response) -> str:
    try:
        data = resp.json()
        err = data.get("error") or {}
        code = err.get("code", resp.status_code)
        msg = err.get("message") or resp.text[:300]
        return f"Meta API Error ({code}): {msg}"
    except Exception:
        return f"HTTP {resp.status_code}: {resp.text[:300]}"


def verify_page_connection(page_id: Optional[str] = None, access_token: Optional[str] = None) -> Dict[str, Any]:
    creds = get_fb_credentials()
    pid = (page_id or creds["page_id"]).strip()
    tok = (access_token or creds["access_token"]).strip()
    if not pid or not tok:
        return {"ok": False, "error": "請先填寫粉絲專頁 Page ID 與 Page Access Token。"}
    try:
        resp = requests.get(
            f"{GRAPH_BASE}/{pid}",
            params={"fields": "id,name,link", "access_token": tok},
            timeout=20,
        )
        # If pid is a New Pages Experience profile ID that differs from Graph API Page ID, fallback to /me
        if not resp.ok:
            me_resp = requests.get(
                f"{GRAPH_BASE}/me",
                params={"fields": "id,name,link", "access_token": tok},
                timeout=20,
            )
            if me_resp.ok:
                info = me_resp.json()
                real_pid = str(info.get("id", pid))
                storage.save_settings({"fb_page_id": real_pid})
                return {
                    "ok": True,
                    "page_id": real_pid,
                    "page_name": info.get("name", ""),
                    "page_link": info.get("link", f"https://www.facebook.com/{real_pid}"),
                }
            return {"ok": False, "error": _parse_graph_error(resp)}
        info = resp.json()
        return {
            "ok": True,
            "page_id": info.get("id", pid),
            "page_name": info.get("name", ""),
            "page_link": info.get("link", f"https://www.facebook.com/{pid}"),
        }
    except Exception as exc:
        return {"ok": False, "error": f"連線失敗：{exc}"}


def publish_post(
    message: str,
    media_paths: Optional[List[Path]] = None,
    title: str = "",
    scheduled_ts: Optional[int] = None,
    page_id: Optional[str] = None,
    access_token: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Publish or schedule a text / single-photo / multi-photo / video post to the Facebook Page.
    """
    creds = get_fb_credentials()
    pid = (page_id or creds["page_id"]).strip()
    tok = (access_token or creds["access_token"]).strip()
    msg = (message or "").strip()
    files = [Path(p) for p in (media_paths or []) if Path(p).exists()]

    if not pid or not tok:
        return {"ok": False, "error": "尚未設定 Facebook Page ID 或 Page Access Token，請先完成設定並測試連線。"}
    if not msg and not files:
        return {"ok": False, "error": "請至少輸入貼文文案，或選擇一張圖片／一支影片。"}

    # Validate scheduled time if provided (Meta requires 10 min to 30 days in the future)
    is_scheduled = False
    if scheduled_ts is not None:
        now_ts = int(time.time())
        if scheduled_ts < now_ts + 600:
            return {"ok": False, "error": "排程時間必須在目前時間的 10 分鐘以後（Meta API 規定）。"}
        if scheduled_ts > now_ts + 30 * 86400:
            return {"ok": False, "error": "排程時間不可超過 30 天後（Meta API 規定）。"}
        is_scheduled = True

    videos = [f for f in files if f.suffix.lower() in VIDEO_EXTS]
    images = [f for f in files if f.suffix.lower() in IMAGE_EXTS]

    if videos and images:
        return {"ok": False, "error": "Meta Graph API 不支援單篇貼文同時混傳圖片與影片，請分開選擇圖片或單支影片。"}
    if len(videos) > 1:
        return {"ok": False, "error": "單篇影片貼文一次僅支援上傳 1 支影片。"}

    media_type = "text"
    post_id = ""

    try:
        # Case 1: Video post
        if len(videos) == 1:
            media_type = "video"
            vpath = videos[0]
            data: Dict[str, Any] = {
                "description": msg,
                "access_token": tok,
            }
            if title.strip():
                data["title"] = title.strip()
            if is_scheduled:
                data["published"] = "false"
                data["scheduled_publish_time"] = str(scheduled_ts)

            with open(vpath, "rb") as fp:
                resp = requests.post(
                    f"{GRAPH_VIDEO_BASE}/{pid}/videos",
                    data=data,
                    files={"source": (vpath.name, fp, "video/mp4")},
                    timeout=300,
                )
            if not resp.ok:
                err_msg = _parse_graph_error(resp)
                _append_history({
                    "created_at": _now_str(),
                    "status": "failed",
                    "media_type": media_type,
                    "media_names": [vpath.name],
                    "message_preview": msg[:120],
                    "error": err_msg,
                })
                return {"ok": False, "error": err_msg}
            post_id = str(resp.json().get("id", ""))

        # Case 2: Single photo post
        elif len(images) == 1:
            media_type = "photo"
            ipath = images[0]
            data = {
                "caption": msg,
                "access_token": tok,
            }
            if is_scheduled:
                data["published"] = "false"
                data["scheduled_publish_time"] = str(scheduled_ts)

            with open(ipath, "rb") as fp:
                resp = requests.post(
                    f"{GRAPH_BASE}/{pid}/photos",
                    data=data,
                    files={"source": (ipath.name, fp)},
                    timeout=120,
                )
            if not resp.ok:
                err_msg = _parse_graph_error(resp)
                _append_history({
                    "created_at": _now_str(),
                    "status": "failed",
                    "media_type": media_type,
                    "media_names": [ipath.name],
                    "message_preview": msg[:120],
                    "error": err_msg,
                })
                return {"ok": False, "error": err_msg}
            res_json = resp.json()
            post_id = str(res_json.get("post_id") or res_json.get("id") or "")

        # Case 3: Multi-photo carousel post
        elif len(images) > 1:
            media_type = "multi_photo"
            uploaded_ids: List[str] = []
            for ipath in images:
                with open(ipath, "rb") as fp:
                    up_resp = requests.post(
                        f"{GRAPH_BASE}/{pid}/photos",
                        data={"published": "false", "access_token": tok},
                        files={"source": (ipath.name, fp)},
                        timeout=120,
                    )
                if not up_resp.ok:
                    err_msg = _parse_graph_error(up_resp)
                    _append_history({
                        "created_at": _now_str(),
                        "status": "failed",
                        "media_type": media_type,
                        "media_names": [p.name for p in images],
                        "message_preview": msg[:120],
                        "error": err_msg,
                    })
                    return {"ok": False, "error": err_msg}
                uploaded_ids.append(str(up_resp.json().get("id")))

            feed_data: Dict[str, Any] = {
                "message": msg,
                "access_token": tok,
            }
            for idx, mid in enumerate(uploaded_ids):
                feed_data[f"attached_media[{idx}]"] = json.dumps({"media_fbid": mid})
            if is_scheduled:
                feed_data["published"] = "false"
                feed_data["scheduled_publish_time"] = str(scheduled_ts)

            resp = requests.post(f"{GRAPH_BASE}/{pid}/feed", data=feed_data, timeout=60)
            if not resp.ok:
                err_msg = _parse_graph_error(resp)
                _append_history({
                    "created_at": _now_str(),
                    "status": "failed",
                    "media_type": media_type,
                    "media_names": [p.name for p in images],
                    "message_preview": msg[:120],
                    "error": err_msg,
                })
                return {"ok": False, "error": err_msg}
            post_id = str(resp.json().get("id", ""))

        # Case 4: Text-only post
        else:
            media_type = "text"
            feed_data = {
                "message": msg,
                "access_token": tok,
            }
            if is_scheduled:
                feed_data["published"] = "false"
                feed_data["scheduled_publish_time"] = str(scheduled_ts)

            resp = requests.post(f"{GRAPH_BASE}/{pid}/feed", data=feed_data, timeout=60)
            if not resp.ok:
                err_msg = _parse_graph_error(resp)
                _append_history({
                    "created_at": _now_str(),
                    "status": "failed",
                    "media_type": media_type,
                    "media_names": [],
                    "message_preview": msg[:120],
                    "error": err_msg,
                })
                return {"ok": False, "error": err_msg}
            post_id = str(resp.json().get("id", ""))

        post_url = f"https://www.facebook.com/{post_id}" if post_id else f"https://www.facebook.com/{pid}"
        record = {
            "created_at": _now_str(),
            "status": "scheduled" if is_scheduled else "published",
            "scheduled_for": datetime.fromtimestamp(scheduled_ts).strftime("%Y-%m-%d %H:%M") if is_scheduled and scheduled_ts else "",
            "media_type": media_type,
            "media_names": [f.name for f in files],
            "message_preview": msg[:140],
            "post_id": post_id,
            "post_url": post_url,
        }
        _append_history(record)
        return {"ok": True, **record}

    except Exception as exc:
        err_msg = f"發文過程發生例外錯誤：{exc}"
        _append_history({
            "created_at": _now_str(),
            "status": "failed",
            "media_type": media_type,
            "media_names": [f.name for f in files],
            "message_preview": msg[:120],
            "error": err_msg,
        })
        return {"ok": False, "error": err_msg}
