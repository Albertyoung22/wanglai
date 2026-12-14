# -*- coding: utf-8 -*-
"""
Taiwan Wang Lai Biotech — Facebook Page Auto-Post CLI Tool
Target Page: https://www.facebook.com/profile.php?id=61597380750795&locale=zh_TW

Usage Examples:
  1. Test connection:
     python fb_autopost.py --verify

  2. Post text + video immediately:
     python fb_autopost.py --message "台灣旺萊無膠紙吸管 8 小時實測！" --title "8小時耐泡實測" --media static/videos/cg_straw_8h.mp4

  3. Post text + multiple photos:
     python fb_autopost.py --message "最新產品實拍" --media img1.jpg img2.jpg

  4. Schedule a post (ISO format, 10 min to 30 days ahead):
     python fb_autopost.py --message "明日排程貼文" --media static/videos/cg_straw_compost.mp4 --schedule "2026-12-15 10:00"

  5. Read message from a .txt file:
     python fb_autopost.py --message-file post.txt --media static/videos/cg_straw_8h.mp4
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

from services.facebook_service import publish_post, verify_page_connection


def main():
    parser = argparse.ArgumentParser(description="台灣旺萊生技 Facebook 粉專自動發圖文／影片工具 (Meta Graph API v21.0)")
    parser.add_argument("--page-id", default="", help="Facebook Page ID（預設讀取後台設定或 1559067233948543）")
    parser.add_argument("--token", default="", help="Page Access Token（預設讀取後台設定或環境變數 FB_PAGE_ACCESS_TOKEN）")
    parser.add_argument("--verify", action="store_true", help="僅測試粉專 Token 連線狀態")
    parser.add_argument("--message", default="", help="貼文文案內容")
    parser.add_argument("--message-file", default="", help="從文字檔讀取貼文文案（UTF-8）")
    parser.add_argument("--title", default="", help="影片標題（僅上傳影片時使用）")
    parser.add_argument("--media", nargs="*", default=[], help="圖片（可多張）或單支影片檔案路徑")
    parser.add_argument("--schedule", default="", help='排程時間，格式 "YYYY-MM-DD HH:MM"（須在 10 分鐘後～30 天內）')
    args = parser.parse_args()

    if args.verify:
        res = verify_page_connection(args.page_id or None, args.token or None)
        if res.get("ok"):
            print(f"[OK] 已連線至粉專：{res.get('page_name')} (ID: {res.get('page_id')})")
            print(f"     連結：{res.get('page_link')}")
            sys.exit(0)
        else:
            print(f"[ERROR] {res.get('error')}")
            sys.exit(1)

    message = args.message
    if args.message_file:
        p = Path(args.message_file)
        if not p.exists():
            print(f"[ERROR] 找不到文案檔：{p}")
            sys.exit(1)
        message = p.read_text(encoding="utf-8")

    scheduled_ts = None
    if args.schedule:
        try:
            dt = datetime.fromisoformat(args.schedule.replace("/", "-"))
            scheduled_ts = int(dt.timestamp())
        except Exception:
            print('[ERROR] 排程時間格式錯誤，請使用 "YYYY-MM-DD HH:MM"')
            sys.exit(1)

    media_paths = [Path(m) for m in args.media]
    for mp in media_paths:
        if not mp.exists():
            print(f"[ERROR] 找不到媒體檔案：{mp}")
            sys.exit(1)

    res = publish_post(
        message=message,
        media_paths=media_paths,
        title=args.title,
        scheduled_ts=scheduled_ts,
        page_id=args.page_id or None,
        access_token=args.token or None,
    )
    if res.get("ok"):
        status_label = "已排程" if res.get("status") == "scheduled" else "已發布"
        print(f"[OK] {status_label}成功！類型：{res.get('media_type')}")
        print(f"     Post ID：{res.get('post_id')}")
        print(f"     貼文網址：{res.get('post_url')}")
        sys.exit(0)
    else:
        print(f"[ERROR] {res.get('error')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
