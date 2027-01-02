# -*- coding: utf-8 -*-
"""
Taiwan Wang Lai Biotech Co., Ltd. (台灣旺萊生技股份有限公司)
Enterprise Official Website & Smart RFQ Management Platform
- Flask backend (Gunicorn ready + pywebview desktop compatible)
- SSR + SPA hybrid routing with per-route SEO Meta & JSON-LD
- 4-Language i18n (zh-TW, en, ja, ko)
- Edge TTS Neural Voice Guide with local cache
- Password-protected Admin CRM with HMAC signed token cookie
- Cloud Persistence: GitHub `cloud-backup` auto-backup ([skip ci]) & startup auto-restore + PostgreSQL + Google Sheets
- /api/health & background Keep-Alive worker
"""
import gzip
import hashlib
import hmac
import json
import os
import random
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, Tuple

import requests
from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
)
from werkzeug.utils import secure_filename

from config import Config, BASE_DIR, UPLOAD_DIR
from data.catalog import CATEGORIES, CERTIFICATIONS, COMPANY_INFO, DEFAULT_LANG, FAQS, PRODUCTS, SUPPORTED_LANGS
from data.i18n_ui import UI_TRANSLATIONS

_ORIGINAL_ARCHIVE_PATH = BASE_DIR / "data" / "original_tw0909.json"
if _ORIGINAL_ARCHIVE_PATH.exists():
    ORIGINAL_ARCHIVE = json.loads(_ORIGINAL_ARCHIVE_PATH.read_text(encoding="utf-8"))
else:
    ORIGINAL_ARCHIVE = {"pages": [], "photos": [], "articles": []}
from services.ai_assistant import answer_user_query
from services.analytics_service import AnalyticsService
from services.backup_service import backup_service
from services.lead_autopilot import lead_autopilot
from services.facebook_service import (
    IMAGE_EXTS,
    VIDEO_EXTS,
    get_fb_credentials,
    list_builtin_media,
    load_post_history,
    publish_post,
    verify_page_connection,
)
from services.mail_service import send_rfq_emails_async
from services.storage import storage
from services.tts_service import get_or_create_tts_audio

analytics_service = AnalyticsService()

app = Flask(__name__)
app.config.from_object(Config)

_GZIP_MIME_PREFIXES = ("text/", "application/javascript", "application/json", "image/svg+xml")


@app.after_request
def _optimize_http_response(response: Response) -> Response:
    # Long-term browser caching for static assets (CSS/JS use ?v= cache busting)
    if request.path.startswith("/static/") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=2592000"

    # On-the-fly Gzip compression for text/JSON/CSS/JS payloads > 1 KB
    if (
        response.status_code == 200
        and not response.direct_passthrough
        and "Content-Encoding" not in response.headers
        and "gzip" in request.headers.get("Accept-Encoding", "").lower()
    ):
        ct = response.content_type or ""
        if any(ct.startswith(p) for p in _GZIP_MIME_PREFIXES):
            data = response.get_data()
            if len(data) > 1024:
                compressed = gzip.compress(data, compresslevel=6)
                response.set_data(compressed)
                response.headers["Content-Encoding"] = "gzip"
                response.headers["Content-Length"] = str(len(compressed))
                vary = response.headers.get("Vary", "")
                if "Accept-Encoding" not in vary:
                    response.headers["Vary"] = f"{vary}, Accept-Encoding".strip(", ")
    return response

# ---------------------------------------------------------------------------
# Startup Cloud Restore & Background Keep-Alive
# ---------------------------------------------------------------------------
_startup_initialized = False
_last_keep_alive_at = ""
_last_keep_alive_status = "idle"


def _keep_alive_loop():
    global _last_keep_alive_at, _last_keep_alive_status
    url = Config.KEEP_ALIVE_URL
    interval = max(60, min(Config.KEEP_ALIVE_INTERVAL, 780))  # Always stay under Render's 15-min spin-down
    # Small staggered startup delay so multiple gunicorn workers don't ping at the exact same instant
    time.sleep(25 + random.randint(0, 20))
    while url:
        ping_endpoint = f"{url.rstrip('/')}/ping"
        try:
            resp = requests.get(
                ping_endpoint,
                timeout=15,
                headers={"User-Agent": "Wanglai-KeepAlive/1.0"},
            )
            _last_keep_alive_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            _last_keep_alive_status = f"ok ({resp.status_code})"
        except Exception as exc:
            _last_keep_alive_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            _last_keep_alive_status = f"error: {type(exc).__name__}"
        time.sleep(interval)


def bootstrap_services():
    global _startup_initialized
    if _startup_initialized:
        return
    _startup_initialized = True
    # Restore from GitHub cloud-backup branch if configured
    restore_result = backup_service.restore_on_startup()
    if restore_result.get("restored"):
        storage.init_db()
        analytics_service.init_table()
        lead_autopilot._init_db()
    # Start Keep-Alive ping thread if KEEP_ALIVE_URL is set
    if Config.KEEP_ALIVE_URL:
        threading.Thread(target=_keep_alive_loop, daemon=True).start()


bootstrap_services()

# ---------------------------------------------------------------------------
# HMAC Admin Authentication Helpers
# ---------------------------------------------------------------------------
def _sign_admin_token(exp_ts: int) -> str:
    payload = f"wanglai_admin:{exp_ts}"
    sig = hmac.new(
        Config.HMAC_SECRET.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{exp_ts}.{sig}"


def _verify_admin_token(token: str) -> bool:
    if not token or "." not in token:
        return False
    try:
        exp_str, sig = token.split(".", 1)
        exp_ts = int(exp_str)
        if exp_ts < int(time.time()):
            return False
        expected = hmac.new(
            Config.HMAC_SECRET.encode("utf-8"),
            f"wanglai_admin:{exp_ts}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(sig, expected)
    except Exception:
        return False


def _is_admin_authenticated() -> bool:
    token = request.cookies.get(Config.ADMIN_COOKIE_NAME, "")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
    return _verify_admin_token(token)


def _require_admin():
    if not _is_admin_authenticated():
        return jsonify({"ok": False, "error": "Unauthorized"}), 401
    return None


# ---------------------------------------------------------------------------
# SSR + SPA Route Definitions & Per-Route SEO Meta / JSON-LD
# ---------------------------------------------------------------------------
SPA_PAGES: Dict[str, Dict[str, Dict[str, str]]] = {
    "/": {
        "section": "home",
        "title": {
            "zh-TW": "台灣旺萊生技股份有限公司 | 無膠專利紙吸管・農產加工與生技研發",
            "en": "TAIWAN WANG LAI BIOTECH CO., LTD. | Glue-Free Patented Paper Straws & Biotech",
            "ja": "台湾旺萊生技株式会社 | 特許無接着紙ストロー・農産加工・バイオ研究開発",
            "ko": "대만 왕라이 바이오텍 | 무접착 특허 종이빨대·농산가공 및 바이오 연구개발",
            "vi": "TAIWAN WANG LAI BIOTECH | Ống Hút Giấy Không Keo Độc Quyền & Công Nghệ Sinh Học",
        },
        "desc": {
            "zh-TW": "台灣旺萊生技（www.tw0909.com）專注100%生物分解無膠專利紙吸管、1200W成型機、日曬蕎麥麵、24個月果醋、台灣清酒與專利液體醇化科技，具八大國際認證。",
            "en": "Patented single-piece glue-free & PFAS-free paper straws, 1200W forming machines, sun-dried buckwheat noodles, 24-month fruit vinegar, Taiwanese sake, and vortex aging tech.",
            "ja": "接着剤不使用の特許紙ストロー、1200W成形機、天日干しそば、24ヶ月熟成果実酢、台湾清酒、特許液体熟成装置を開発・製造。",
            "ko": "무접착제 특허 종이빨대, 1200W 성형기, 햇볕 건조 메밀국수, 24개월 과일식초, 대만 사케 및 특허 액체 숙성 장치 선도 기업.",
            "vi": "Ống hút giấy nguyên khối không keo & không PFAS bền trên 8 giờ, máy sản xuất 1200W, mì kiều mạch phơi nắng, giấm trái cây 24 tháng, rượu sake và công nghệ ủ lỏng Spinning Sufi.",
        },
    },
    "/products": {
        "section": "products",
        "title": {
            "zh-TW": "產品與規格檢索中心 | 台灣旺萊生技股份有限公司",
            "en": "Products & Specifications Center | Taiwan Wang Lai Biotech",
            "ja": "製品・仕様検索センター | 台湾旺萊生技株式会社",
            "ko": "제품 및 규격 검색 센터 | 대만 왕라이 바이오텍",
            "vi": "Trung Tâm Sản Phẩm & Thông Số | Taiwan Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "瀏覽 8mm/13mm 無膠專利紙吸管、1200W 成型機、日曬養生蕎麥麵、24個月純釀果醋、一起醉清酒、強蒡威士忌與專利液體醇化裝置。",
            "en": "Explore 8mm/13mm glue-free paper straws, 1200W forming machinery, sun-dried buckwheat noodles, 24-month fruit vinegar, sake, whisky, and liquid aging devices.",
            "ja": "8/13mm無接着紙ストロー、1200W成形機、天日干しそば、24ヶ月果実酢、清酒・ウイスキー、液体熟成装置の全仕様を検索。",
            "ko": "8/13mm 무접착 종이빨대, 1200W 성형기, 메밀국수, 24개월 과일식초, 사케·위스키 및 액체 숙성 장치 전체 규격 확인.",
            "vi": "Khám phá ống hút giấy không keo 8/13mm, máy sản xuất 1200W, mì kiều mạch phơi nắng, giấm trái cây 24 tháng, rượu sake và thiết bị ủ rượu.",
        },
    },
    "/tools": {
        "section": "tools",
        "title": {
            "zh-TW": "智慧規格試算與 ESG 減塑工具 | 台灣旺萊生技",
            "en": "Smart Spec Calculator & ESG Plastic Reduction Optimizer | Wang Lai Biotech",
            "ja": "スマート仕様試算・ESG脱プラ計算機 | 台湾旺萊生技",
            "ko": "스마트 규격 계산기 및 ESG 절감 시뮬레이터 | 왕라이 바이오텍",
            "vi": "Công Cụ Tính Thông Số & Giảm Nhựa ESG | Taiwan Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "即時試算無膠紙吸管客製口徑、包裝方案、參考報價、紙箱數、塑膠廢棄物減量與碳排節省效益。",
            "en": "Instantly estimate custom paper straw pricing, carton volume, plastic waste avoided, and CO2 reduction.",
            "ja": "紙ストローの口径・包装・数量から参考単価、箱数、プラスチック削減量、CO2削減効果を即時計算。",
            "ko": "종이빨대 구경·포장·수량별 예상 단가, 박스 수, 플라스틱 폐기물 및 탄소 감축량을 즉시 계산하세요.",
            "vi": "Ước tính nhanh đơn giá, số thùng carton, lượng rác nhựa cắt giảm và lượng CO2 tiết kiệm.",
        },
    },
    "/labs": {
        "section": "labs",
        "title": {
            "zh-TW": "旺萊科技互動實驗室 | 捲動敘事・流體・力學・堆肥模擬引擎 | 台灣旺萊生技",
            "en": "Interactive Science Lab | Fluid, Bending Physics & Compost Engines | Wang Lai Biotech",
            "ja": "旺萊インタラクティブ体験ラボ | 流体・力学・堆肥シミュレーション | 台湾旺萊生技",
            "ko": "왕라이 인터랙티브 과학 실험실 | 유체·역학·퇴비화 엔진 | 대만 왕라이 바이오텍",
            "vi": "Phòng Thí Nghiệm Tương Tác | Mô phỏng Vật lý & Phân hủy | Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "獨立互動實驗室：體驗 Apple 風格捲動敘事製程、可樂碳酸氣泡流體引擎、紙吸管懸重彎矩力學與 180 天家庭堆肥分解模擬。",
            "en": "Explore 4 real-time interactive engines: scroll-driven thermo-press storytelling, cola carbonation fluid, cantilever load-bending physics, and 180-day home compost simulation.",
            "ja": "単紙熱圧成形スクロール体験、炭酸気泡流体、荷重曲げ力学、180日家庭用コンポスト分解の4大シミュレーション。",
            "ko": "단일 시트 열압착 스크롤, 탄산 기포 유체, 하중 굽힘 역학, 180일 가정 퇴비화 분해 시뮬레이션 체험.",
            "vi": "Trải nghiệm 4 động cơ tương tác trực tiếp về quy trình ép nhiệt không keo, bọt khí Coca, chịu tải và phân hủy 180 ngày.",
        },
    },
    "/certifications": {
        "section": "certifications",
        "title": {
            "zh-TW": "八大國際認證（OK compost HOME・FLUSTIX・FDA・ISO22000・清真）| 台灣旺萊生技",
            "en": "8 Global Certifications (OK compost HOME, FLUSTIX, FDA, Halal, ISO22000) | Wang Lai Biotech",
            "ja": "8大国際認証（OK compost HOME・FLUSTIX・FDA・ハラール・ISO22000）| 台湾旺萊生技",
            "ko": "8대 국제 인증 (OK compost HOME·FLUSTIX·FDA·할랄·ISO22000) | 대만 왕라이 바이오텍",
            "vi": "8 Chứng Nhận Quốc Tế (OK compost HOME, FLUSTIX, FDA, Halal, ISO22000) | Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "完整公開歐盟家庭堆肥、FLUSTIX 減塑認證、美國 FDA、PEFC 森林、無 PFAS 檢測、ISO22000、HACCP 與印尼 MUI 清真認證。",
            "en": "Verified by EU TÜV OK compost HOME, FLUSTIX Plastic Reduction, US FDA, PEFC, PFAS-Free Lab Test, ISO22000, HACCP, and Indonesia MUI Halal.",
            "ja": "EU家庭用コンポスト、FLUSTIX、米国FDA、PEFC、PFASフリー試験、ISO22000、HACCP、MUIハラール認証の詳細。",
            "ko": "EU 가정용 퇴비화, FLUSTIX 플라스틱 저감 인증, 미국 FDA, PEFC, 무PFAS 시험, ISO22000, HACCP, 인도네시아 MUI 할랄 인증 안내.",
            "vi": "Chứng nhận EU TÜV OK compost HOME, FLUSTIX, FDA Hoa Kỳ, PEFC, kiểm định không PFAS, ISO22000, HACCP và MUI Halal.",
        },
    },
    "/gallery": {
        "section": "gallery",
        "title": {
            "zh-TW": "原官網實拍圖庫・專利證書正本與完整技術檔案 | 台灣旺萊生技",
            "en": "Original Website Photo Gallery, Patent Certificates & Archive | Wang Lai Biotech",
            "ja": "公式サイト実写ギャラリー・特許証書・技術アーカイブ | 台湾旺萊生技",
            "ko": "공식 웹사이트 실사 갤러리·특허 증서 및 기술 아카이브 | 대만 왕라이 바이오텍",
            "vi": "Thư Viện Ảnh Thực Tế & Bằng Sáng Chế | Taiwan Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "完整收錄台灣旺萊生技原官網 59 張實拍照片（紙吸管、1200W成型機、專利證書、日曬蕎麥麵、6種口味純釀果醋、清酒威士忌與海外展覽）及完整技術資料。",
            "en": "Browse all 59 authentic photos from www.tw0909.com including paper straws, 1200W machinery, patent certificates, buckwheat noodles, fruit vinegar, sake, and global exhibitions.",
            "ja": "公式サイトの全59枚の実写写真（紙ストロー、成形機、特許証書、そば、果実酢、清酒、海外展示会）と技術資料を完全収録。",
            "ko": "공식 웹사이트의 모든 실사 사진 59장(종이빨대, 성형기, 특허 증서, 메밀국수, 과일식초, 사케, 해외 전시회)과 전체 기술 자료.",
            "vi": "Xem trọn bộ 59 ảnh thực tế ống hút giấy, máy 1200W, bằng sáng chế, mì kiều mạch, giấm trái cây và triển lãm quốc tế.",
        },
    },
    "/about": {
        "section": "about",
        "title": {
            "zh-TW": "關於台灣旺萊生技 | 台南佳里總部與展示中心",
            "en": "About Taiwan Wang Lai Biotech | Tainan Jiali HQ & Showroom",
            "ja": "企業情報・台南佳里ショールーム | 台湾旺萊生技株式会社",
            "ko": "회사 소개 및 타이난 자리 쇼룸 | 대만 왕라이 바이오텍",
            "vi": "Về Taiwan Wang Lai Biotech | Trụ Sở & Showroom Đài Nam",
        },
        "desc": {
            "zh-TW": "董事長黃淇笙（建明）帶領台灣旺萊生技深耕台南佳里，以無膠專利紙吸管與農產生技研發服務全球客戶。",
            "en": "Led by Chairman Chi-Sheng Huang in Jiali, Tainan — pioneering sustainable packaging and artisan Taiwanese biotech.",
            "ja": "台南佳里を拠点に代表取締役会長 黃淇笙（建明）が率いる台湾旺萊生技の理念・アクセス情報。",
            "ko": "대만 타이난 자리구에 위치한 대만 왕라이 바이오텍의 비전, 연혁 및 오시는 길 안내.",
            "vi": "Dưới sự dẫn dắt của Chủ tịch Chi-Sheng Huang tại Đài Nam — tiên phong bao bì xanh và công nghệ sinh học Đài Loan.",
        },
    },
    "/rfq": {
        "section": "rfq",
        "title": {
            "zh-TW": "線上智慧詢價單（RFQ）| 台灣旺萊生技股份有限公司",
            "en": "Online Request for Quotation (RFQ) | Taiwan Wang Lai Biotech",
            "ja": "オンラインお見積り依頼（RFQ）| 台湾旺萊生技株式会社",
            "ko": "온라인 스마트 견적 요청 (RFQ) | 대만 왕라이 바이오텍",
            "vi": "Yêu Cầu Báo Giá Trực Tuyến (RFQ) | Taiwan Wang Lai Biotech",
        },
        "desc": {
            "zh-TW": "多品項詢價與圖檔規格書上傳，支援 OEM/ODM 客製紙吸管、1200W 成型機整廠授權與農產食品批發。",
            "en": "Submit multi-item RFQ with artwork uploads for custom paper straws, 1200W machinery licensing, and artisan foods.",
            "ja": "複数品目の見積りと図面添付に対応。OEM紙ストロー・成形機・農産食品のお問い合わせはこちら。",
            "ko": "다중 품목 견적 및 디자인 파일 업로드 지원. OEM 종이빨대, 1200W 성형기, 농산 가공식품 문의.",
            "vi": "Gửi yêu cầu báo giá đa sản phẩm kèm file thiết kế cho ống hút giấy OEM/ODM, máy 1200W và thực phẩm nông sản.",
        },
    },
}


def _resolve_lang() -> str:
    lang = request.args.get("lang") or request.cookies.get("wanglai_lang") or DEFAULT_LANG
    return lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def _build_json_ld(path: str, lang: str) -> str:
    site_base = Config.SITE_URL.rstrip("/")
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": COMPANY_INFO["name"][lang],
        "alternateName": "TAIWAN WANG LAI BIOTECH CO.,LTD.",
        "url": Config.SITE_URL,
        "logo": f"{site_base}/static/images/cg/cg_avatar.png",
        "sameAs": [
            COMPANY_INFO["youtube_url"],
            COMPANY_INFO["facebook_url"],
            COMPANY_INFO["line_url"],
        ],
        "email": COMPANY_INFO["email"],
        "telephone": f"+886-{COMPANY_INFO['phone'].lstrip('0')}",
        "taxID": COMPANY_INFO["tax_id"],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": COMPANY_INFO["address"][lang],
            "addressLocality": "Jiali District, Tainan City",
            "addressCountry": "TW",
        },
    }
    graph = [org]

    if path == "/":
        graph.extend([
            {
                "@context": "https://schema.org",
                "@type": "VideoObject",
                "name": "台灣旺萊 0% 膠紙吸管 20 秒實境對比（8小時堅挺・0% PFAS・八大認證）",
                "description": "對比傳統螺旋紙吸管 30 分鐘軟爛與台灣旺萊 Bossway 專利單張熱壓無膠紙吸管 8 小時堅挺表現。",
                "thumbnailUrl": f"{site_base}/static/images/cg/straw_contrast_poster.jpg",
                "contentUrl": f"{site_base}/static/videos/wanglai_contrast_20s.mp4",
                "uploadDate": "2026-12-16",
                "duration": "PT20S",
            },
            {
                "@context": "https://schema.org",
                "@type": "VideoObject",
                "name": "BOSSWAY 專利無膠紙吸管成型機 3D CG 完整介紹",
                "description": "單張原紙熱壓成型、0% 膠水、免烘乾 1200W 省電 75%，七大工站全自動製程與八大國際認證介紹。",
                "thumbnailUrl": f"{site_base}/static/images/cg/cg_bossway_machine_full.jpg",
                "contentUrl": f"{site_base}/static/videos/cg_bossway_machine_full.mp4",
                "uploadDate": "2026-12-16",
                "duration": "PT37S",
            },
        ])

    if path == "/products":
        graph.append({
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Taiwan Wang Lai Biotech Product Catalog",
            "itemListElement": [
                {
                    "@type": "Product",
                    "position": idx + 1,
                    "sku": p["sku"],
                    "name": p["name"][lang],
                    "description": p["summary"][lang],
                    "brand": {"@type": "Brand", "name": COMPANY_INFO["short_name"][lang]},
                }
                for idx, p in enumerate(PRODUCTS)
            ],
        })
    elif path in ("/", "/about"):
        graph.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f["q"][lang],
                    "acceptedAnswer": {"@type": "Answer", "text": f["a"][lang]},
                }
                for f in FAQS
            ],
        })

    return json.dumps(graph, ensure_ascii=False)


def _get_tracking_ctx() -> Dict[str, str]:
    return {
        "ga4_id": Config.GA4_MEASUREMENT_ID,
        "gtm_id": Config.GTM_CONTAINER_ID,
        "ads_id": Config.GOOGLE_ADS_ID,
        "whatsapp_number": Config.WHATSAPP_NUMBER,
    }


EN_LANDING_PAGES = {
    "straws": {
        "slug": "straws",
        "meta_title": "Glue-Free & PFAS-Free Paper Straws Wholesale | Taiwan Factory | Wang Lai Biotech",
        "meta_desc": "Single-sheet thermo-pressed glue-free paper straws that stay rigid for 8+ hours. 0% glue, 0% plastic lining, 0% PFAS. OK compost HOME, FLUSTIX, FDA, Halal & ISO 22000 certified.",
        "eyebrow": "🇹🇼 Direct Taiwan Manufacturer · 0% Glue · 0% PFAS",
        "h1": "Glue-Free Paper Straws That Stay Rigid for 8+ Hours",
        "sub": "Single-sheet thermo-pressed straws with 0% glue, 0% plastic lining and 0% PFAS — made in Taiwan for beverage brands, cafés and distributors.",
        "cta_label": "Request a Quote",
        "highlights": [
            "8+ Hours Soggy-Free",
            "0% Glue & 0% Plastic Lining",
            "8mm / 13mm Boba",
            "OEM & Custom Packaging",
        ],
        "video_path": "/static/videos/wanglai_contrast_20s.mp4",
        "poster_path": "/static/images/cg/straw_contrast_poster.jpg",
        "video_badge": "▶ 20s Real Test: Legacy 30-Min Soggy vs. Wang Lai 8h+ Rigid",
        "specs_title": "Full Wholesale Sizes & OEM Specifications",
        "specs_sub": "Engineered from a single continuous sheet of food-grade paper — no papery taste, clean seal piercing, and 100% home compostable.",
        "spec_cards": [
            {
                "tag": "8mm · Coffee, Tea & Smoothies",
                "title": "8mm All-Purpose Beverage Straws",
                "desc": "Ideal for iced coffee, juices, iced tea, shakes and blended drinks. Available in 18cm / 21cm lengths, natural kraft or pure white, staying rigid 8+ hours.",
            },
            {
                "tag": "OEM · Custom Branding & Wrap",
                "title": "Laser Logo & Individual Paper Wrap",
                "desc": "Chemical-free laser-engraved brand logos, bulk eco-cartons or hygienic individual paper wrapping tailored for global chains and distributors.",
            },
            {
                "tag": "13mm · Bubble Tea / Boba",
                "title": "13mm Reinforced Beveled Boba Straws",
                "desc": "Heavy-duty beveled tip pierces boba cup sealing films cleanly in one push while delivering smooth tapioca pearl flow. OEM laser-engraved logo supported.",
            },
        ],
        "compare_title": "Why Beverage Brands Switch to Bossway One-Piece Straws",
        "compare_sub": "Side-by-side comparison against conventional 3-ply spiral-wound paper straws.",
        "compare_old_col": "Traditional Spiral Paper Straws",
        "compare_new_col": "Wang Lai Glue-Free One-Piece Straws",
        "compare_rows": [
            ("Soak Endurance", "Softens & unravels in ~30 min", "Stays rigid for 8+ hours"),
            ("Adhesives & Taste", "Uses chemical white glue, papery odor", "0% glue, 0% plastic lining, neutral taste"),
            ("Paper Structure", "3-strip spiral winding", "1 single sheet food-grade thermo-pressed"),
            ("PFAS & Compostability", "Often coated or hard to decompose", "0% PFAS · OK compost HOME & FLUSTIX certified"),
            ("Boba Seal Piercing", "Tip bends easily on cup film", "Reinforced 13mm beveled tip pierces cleanly"),
        ],
        "faqs": [
            {
                "q": "Are they home compostable?",
                "a": "Yes. Our straws are made from 100% food-grade paper with zero glue and zero plastic lining, certified to EU OK compost HOME and FLUSTIX plastic-reduced standards.",
            },
            {
                "q": "Do they contain PFAS or plastic lining?",
                "a": "No. They are 0% PFAS, 0% chemical adhesive, and 0% plastic lining, compliant with US FDA food-contact standards, ISO 22000, HACCP and MUI Halal.",
            },
            {
                "q": "Can you do OEM printing and custom sizes?",
                "a": "Yes. We support 8mm and 13mm diameters, 18cm / 21cm lengths, flat or beveled tips, chemical-free laser-engraved logos, and custom individual paper wrapping.",
            },
            {
                "q": "What is the MOQ and lead time?",
                "a": "MOQ and production lead time depend on diameter, packaging format and OEM customization. Submit your target specs and quantity in the form to receive an exact schedule and quotation.",
            },
            {
                "q": "Can we request samples?",
                "a": "Yes. Please share your company details, country and preferred sizes in the quote form and our export team will confirm sample availability and shipping details.",
            },
        ],
        "form_title": "Request Factory-Direct Wholesale Quote",
        "form_sub": "Reply within 1 business day with spec sheet, MOQ, lead time and FOB/CIF pricing.",
        "message_placeholder": "Tell us your target sizes (8mm / 13mm), packaging (bulk / wrapped / OEM), estimated quantity and destination port...",
        "default_sku": "WL-PS-12",
        "default_prod_name": "Glue-Free Paper Straws Wholesale (8mm / 13mm)",
    },
    "machine": {
        "slug": "machine",
        "meta_title": "1200W Glue-Free Paper Straw Making Machine | No Drying Oven | Taiwan Wang Lai",
        "meta_desc": "Patented 1200W single-sheet one-piece paper straw forming machine. No glue tanks, no drying ovens, 75%+ power savings, 100% food-grade stainless steel. Turnkey lines from Taiwan.",
        "eyebrow": "🇹🇼 Global Patented Equipment · Turnkey Lines & Licensing",
        "h1": "1200W Glue-Free Paper Straw Machine — No Drying Oven",
        "sub": "Single-sheet, one-piece forming with no glue tanks and no drying ovens. 75%+ less power than legacy spiral-winding lines.",
        "cta_label": "Get Specs & Quote",
        "highlights": [
            "Only 1,200W Power (-75%)",
            "No Glue Tank · No Drying Oven",
            "100% Food-Grade Stainless Steel",
            "Global Shipping & Licensing",
        ],
        "video_path": "/static/videos/cg_bossway_machine_full.mp4",
        "poster_path": "/static/images/cg/cg_bossway_machine_full.jpg",
        "video_badge": "▶ 3D CG Overview: 7-Station Automated Glue-Free Production Line",
        "specs_title": "Key Engineering Advantages for Modern Factories",
        "specs_sub": "Eliminate glue cleanup, drying tunnels and high energy bills with Taiwan Wang Lai's patented single-sheet thermo-pressing line.",
        "spec_cards": [
            {
                "tag": "1,200W Ultra-Low Power",
                "title": "75%+ Lower Electricity Cost",
                "desc": "Consumes only 1,200W compared to 5,000W+ on legacy spiral machines — and eliminates energy-hungry drying ovens completely.",
            },
            {
                "tag": "700 × 150 cm Footprint",
                "title": "Compact 7-Station Automated Line",
                "desc": "Integrates dual-roll auto paper splicing, laser mark sensing, glue-free thermo-forming, water-cooling shaping, speed sensor and dual-stage flying saw.",
            },
            {
                "tag": "Turnkey & Patent Licensing",
                "title": "100% Food-Grade Stainless Steel",
                "desc": "Hygienic stainless steel construction with intuitive HMI touchscreen. Available for turnkey plant export, training and global patent licensing.",
            },
        ],
        "compare_title": "1200W One-Piece Machine vs. Legacy 5000W Spiral Winding Machine",
        "compare_sub": "Lower CAPEX footprint, lower OPEX electricity, and zero adhesive waste.",
        "compare_old_col": "Legacy Spiral Winding Machine",
        "compare_new_col": "Bossway 1200W One-Piece Machine",
        "compare_rows": [
            ("Rated Power", "> 5,000 W high consumption", "Only 1,200 W (75%+ power savings)"),
            ("Factory Footprint", "> 700 × 500 cm + drying tunnel", "Compact 700 × 150 cm (-70% space)"),
            ("Adhesive & Drying", "Requires glue tanks & drying ovens", "0% glue · No drying oven needed"),
            ("Paper Feeding", "3 separate paper strips", "1 single continuous paper strip"),
            ("Machine Body", "Partial painted steel", "100% food-grade stainless steel + HMI"),
        ],
        "faqs": [
            {
                "q": "Does the machine really need no glue and no drying oven?",
                "a": "Yes. Our patented thermo-pressing and water-cooling stations form a single sheet of food-grade paper directly into a rigid straw with zero glue tanks and zero drying ovens.",
            },
            {
                "q": "What straw sizes can one line produce?",
                "a": "The machine supports standard 8mm and 13mm boba paper straws (custom tooling available) as well as optional inline laser logo marking and individual paper wrapping.",
            },
            {
                "q": "Do you provide turnkey installation and overseas shipping?",
                "a": "Yes. We ship globally from Taiwan and offer complete turnkey production line consulting, technical training and regional patent licensing.",
            },
            {
                "q": "How can I receive full technical specs, output data and pricing?",
                "a": "Submit your company email, country and target monthly capacity in the quote form—our engineering export team will send the full machine dossier and quotation within 1 business day.",
            },
        ],
        "form_title": "Get Full Machine Specs, Output Data & Quote",
        "form_sub": "Direct from Taiwan Wang Lai Biotech — receive technical brochure, layout and turnkey pricing.",
        "message_placeholder": "Tell us your target monthly output, straw sizes (8mm/13mm), whether you need wrapping/laser modules and destination country...",
        "default_sku": "WL-MC-1200",
        "default_prod_name": "1200W Patented Glue-Free Paper Straw Forming Machine",
    },
}


def _record_visit(path: str, lang: str, referrer_override: str = "", page_title: str = "") -> None:
    try:
        ip = (
            request.headers.get("CF-Connecting-IP")
            or request.headers.get("True-Client-IP")
            or (request.headers.get("X-Forwarded-For", "").split(",")[0].strip())
            or (request.remote_addr or "")
        )
        ua = request.headers.get("User-Agent", "")
        ref = referrer_override if referrer_override is not None and referrer_override != "" else request.headers.get("Referer", "")
        host = request.host or ""
        analytics_service.record_pageview(
            path=path,
            lang=lang,
            user_agent=ua,
            referrer=ref,
            ip=ip,
            host=host,
            page_title=page_title,
            backup_callback=backup_service.backup_async,
        )
    except Exception:
        pass


def _render_spa_page(route_path: str):
    lang = _resolve_lang()
    _record_visit(route_path, lang)
    meta = SPA_PAGES.get(route_path, SPA_PAGES["/"])
    canonical_url = f"{Config.SITE_URL}{route_path if route_path != '/' else ''}"
    bootstrap_data = {
        "initialRoute": route_path,
        "initialSection": meta["section"],
        "lang": lang,
        "company": COMPANY_INFO,
        "categories": CATEGORIES,
        "products": PRODUCTS,
        "certifications": CERTIFICATIONS,
        "faqs": FAQS,
        "ui": UI_TRANSLATIONS,
        "routes": SPA_PAGES,
        "originalArchive": ORIGINAL_ARCHIVE,
    }
    html = render_template(
        "index.html",
        lang=lang,
        page_title=meta["title"][lang],
        page_desc=meta["desc"][lang],
        canonical_url=canonical_url,
        json_ld=_build_json_ld(route_path, lang),
        ui=UI_TRANSLATIONS[lang],
        company=COMPANY_INFO,
        categories=CATEGORIES,
        products=PRODUCTS,
        certifications=CERTIFICATIONS,
        faqs=FAQS,
        initial_section=meta["section"],
        tracking=_get_tracking_ctx(),
        bootstrap_json=json.dumps(bootstrap_data, ensure_ascii=False),
    )
    if Config.MEDIA_CDN_BASE:
        cdn = Config.MEDIA_CDN_BASE
        html = html.replace('"/static/videos/', f'"{cdn}/static/videos/')
        html = html.replace('"/static/images/original/', f'"{cdn}/static/images/original/')
        html = html.replace('"/static/images/cg/', f'"{cdn}/static/images/cg/')
    return html


@app.route("/")
def route_home():
    return _render_spa_page("/")


@app.route("/products")
def route_products():
    return _render_spa_page("/products")


@app.route("/tools")
def route_tools():
    return _render_spa_page("/tools")


@app.route("/labs")
def route_labs():
    return _render_spa_page("/labs")


@app.route("/certifications")
def route_certifications():
    return _render_spa_page("/certifications")


@app.route("/gallery")
def route_gallery():
    return _render_spa_page("/products")


@app.route("/about")
def route_about():
    return _render_spa_page("/about")


@app.route("/rfq")
def route_rfq():
    return _render_spa_page("/rfq")


@app.route("/spirits")
@app.route("/spirits/")
def route_spirits():
    _record_visit("/spirits", _resolve_lang(), page_title="🍶 職人酒品與醇化專頁")
    return render_template(
        "spirits.html",
        company=COMPANY_INFO,
        tracking=_get_tracking_ctx(),
        canonical_url=f"{Config.SITE_URL}/spirits",
        media_base=Config.MEDIA_CDN_BASE,
    )


@app.route("/en/straws")
@app.route("/en/straws/")
def route_en_straws():
    _record_visit("/en/straws", "en")
    lp = EN_LANDING_PAGES["straws"]
    return render_template(
        "en_landing.html",
        lp=lp,
        company=COMPANY_INFO,
        tracking=_get_tracking_ctx(),
        canonical_url=f"{Config.SITE_URL}/en/straws",
        media_base=Config.MEDIA_CDN_BASE,
        site_prefix="",
        rfq_endpoint="/api/rfq",
        thank_you_url="/thank-you",
    )


@app.route("/en/machine")
@app.route("/en/machine/")
def route_en_machine():
    _record_visit("/en/machine", "en")
    lp = EN_LANDING_PAGES["machine"]
    return render_template(
        "en_landing.html",
        lp=lp,
        company=COMPANY_INFO,
        tracking=_get_tracking_ctx(),
        canonical_url=f"{Config.SITE_URL}/en/machine",
        media_base=Config.MEDIA_CDN_BASE,
        site_prefix="",
        rfq_endpoint="/api/rfq",
        thank_you_url="/thank-you",
    )


@app.route("/thank-you")
@app.route("/thank-you/")
def route_thank_you():
    _record_visit("/thank-you", _resolve_lang())
    return render_template(
        "thank_you.html",
        company=COMPANY_INFO,
        tracking=_get_tracking_ctx(),
        site_prefix="",
    )


@app.route("/admin")
def route_admin():
    return render_template(
        "admin.html",
        company=COMPANY_INFO,
        authenticated=_is_admin_authenticated(),
    )


# ---------------------------------------------------------------------------
# Archived Original Website Mirror (/old-site/ -> tw0909_mirror/)
# Served directly so tw0909.com -> new site redirect never loops,
# with strict bot/crawler 403 shield + 30-day cache to save Render bandwidth.
# ---------------------------------------------------------------------------
OLD_SITE_DIR = Path(__file__).resolve().parent / "tw0909_mirror"


@app.route("/old-site")
def route_old_site_redirect():
    return redirect("/old-site/", code=301)


@app.route("/old-site/")
@app.route("/old-site/<path:subpath>")
def route_old_site(subpath: str = ""):
    ua = (request.headers.get("User-Agent") or "").lower()
    if any(b in ua for b in ("bot", "crawler", "spider", "scraper", "ahrefs", "semrush", "bytespider", "gptbot", "claudebot")):
        return Response("Archived mirror is not indexed for bots.", status=403, mimetype="text/plain")
    if not OLD_SITE_DIR.exists():
        abort(404)
    target = (OLD_SITE_DIR / subpath).resolve()
    try:
        target.relative_to(OLD_SITE_DIR.resolve())
    except ValueError:
        abort(403)
    if target.is_dir():
        if subpath and not subpath.endswith("/"):
            return redirect(f"/old-site/{subpath}/", code=301)
        index_file = target / "index.html"
        if index_file.is_file():
            rel = index_file.relative_to(OLD_SITE_DIR).as_posix()
            resp = send_from_directory(OLD_SITE_DIR, rel)
            resp.headers["Cache-Control"] = "public, max-age=86400"
            return resp
        abort(404)
    if target.is_file():
        rel = target.relative_to(OLD_SITE_DIR).as_posix()
        resp = send_from_directory(OLD_SITE_DIR, rel)
        resp.headers["Cache-Control"] = "public, max-age=2592000"
        return resp
    abort(404)


# ---------------------------------------------------------------------------
# Public API Endpoints (Health, TTS, AI Chat, RFQ Submit)
# ---------------------------------------------------------------------------
@app.route("/robots.txt")
def robots_txt():
    site_base = (request.url_root or Config.SITE_URL).rstrip("/")
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin\n"
        "Disallow: /api/\n"
        "Disallow: /old-site/\n"
        "Disallow: /old-site\n"
        f"Sitemap: {site_base}/sitemap.xml\n"
    )
    return Response(body, mimetype="text/plain; charset=utf-8")


@app.route("/sitemap.xml")
def sitemap_xml():
    site_base = (request.url_root or Config.SITE_URL).rstrip("/")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    urls = []
    for route_path in list(SPA_PAGES.keys()) + ["/spirits", "/en/straws", "/en/machine"]:
        loc = f"{site_base}{route_path if route_path != '/' else '/'}"
        prio = "1.0" if route_path == "/" else ("0.9" if route_path.startswith("/en/") else "0.8")
        urls.append(f"  <url><loc>{loc}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>{prio}</priority></url>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    return Response(xml, mimetype="application/xml; charset=utf-8")


@app.route("/ping", methods=["GET", "HEAD"])
def api_ping():
    return Response("pong", status=200, mimetype="text/plain")


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "ok",
        "service": "Taiwan Wang Lai Biotech Enterprise Platform",
        "storage_engine": "postgresql" if storage.use_pg else "sqlite",
        "rfq_count": storage.count_rfqs(),
        "github_backup_configured": backup_service.github_configured,
        "last_backup_at": backup_service.last_backup_at,
        "last_backup_status": backup_service.last_backup_status,
        "keep_alive_enabled": bool(Config.KEEP_ALIVE_URL),
        "keep_alive_interval_sec": Config.KEEP_ALIVE_INTERVAL,
        "last_keep_alive_at": _last_keep_alive_at,
        "last_keep_alive_status": _last_keep_alive_status,
    })


@app.route("/api/tts", methods=["POST"])
def api_tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    lang = data.get("lang") or "zh-TW"
    if not text:
        text = COMPANY_INFO["tts_intro"].get(lang, COMPANY_INFO["tts_intro"]["zh-TW"])
    try:
        audio_path = get_or_create_tts_audio(text, lang)
        return send_file(audio_path, mimetype="audio/mpeg", as_attachment=False)
    except Exception as exc:
        return jsonify({"ok": False, "error": f"TTS synthesis error: {exc}"}), 500


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    query = data.get("query", "")
    lang = data.get("lang", "zh-TW")
    result = answer_user_query(query, lang)
    return jsonify({"ok": True, **result})


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


_RFQ_RATE_BUCKETS: Dict[str, list] = {}


def _looks_like_gibberish(text: str) -> bool:
    """Detect bot-generated random ASCII mixed-case tokens like 'qOSBbfSwgkzjPVssIXhaSj'."""
    s = (text or "").strip()
    if not s or " " in s or len(s) < 12:
        return False
    if not all(("a" <= c <= "z") or ("A" <= c <= "Z") for c in s):
        return False
    # Count case transitions (e.g. q->O->S->B->b->f->S->w...)
    transitions = sum(1 for i in range(1, len(s)) if s[i].isupper() != s[i - 1].isupper())
    vowels = sum(1 for c in s.lower() if c in "aeiou")
    vowel_ratio = vowels / max(1, len(s))
    return transitions >= 5 or vowel_ratio < 0.16


def _is_spam_rfq(company: str, contact_name: str, email: str, message: str, honeypot: str) -> str:
    if (honeypot or "").strip():
        return "honeypot_triggered"
    em = (email or "").strip().lower()
    if "@" in em:
        local, dom = em.split("@", 1)
        if dom in ("gmail.com", "googlemail.com") and local.count(".") >= 4:
            return "dot_stuffed_gmail_spam"
    if _looks_like_gibberish(contact_name):
        return "gibberish_contact_name"
    if _looks_like_gibberish(message):
        return "gibberish_message"
    if _looks_like_gibberish(company.replace(" LLC", "").replace(" Inc", "").strip()):
        return "gibberish_company"
    return ""


def _check_rfq_rate_limit(ip: str, limit: int = 5, window_sec: int = 600) -> bool:
    now = time.time()
    key = ip or "unknown"
    hits = [t for t in _RFQ_RATE_BUCKETS.get(key, []) if now - t < window_sec]
    if len(hits) >= limit:
        _RFQ_RATE_BUCKETS[key] = hits
        return False
    hits.append(now)
    _RFQ_RATE_BUCKETS[key] = hits
    return True


@app.route("/api/rfq", methods=["POST"])
def api_submit_rfq():
    # Supports multipart/form-data (with optional attachment) or JSON
    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        company = (form.get("company") or "").strip()
        contact_name = (form.get("contact_name") or "").strip()
        email = (form.get("email") or "").strip()
        phone = (form.get("phone") or "").strip()
        country = (form.get("country") or "").strip()
        message = (form.get("message") or "").strip()
        lang = (form.get("lang") or "zh-TW").strip()
        honeypot = (form.get("website_url") or "").strip()
        try:
            items = json.loads(form.get("items") or "[]")
        except Exception:
            items = []

        attachment_name = ""
        attachment_stored = ""
        saved_path = None
        file_obj = request.files.get("attachment")
        if file_obj and file_obj.filename:
            if not _allowed_file(file_obj.filename):
                return jsonify({"ok": False, "error": "Unsupported attachment file type."}), 400
            original_safe = secure_filename(file_obj.filename) or "attachment.bin"
            stored_name = f"{uuid.uuid4().hex[:10]}_{original_safe}"
            saved_path = UPLOAD_DIR / stored_name
            file_obj.save(str(saved_path))
            attachment_name = file_obj.filename
            attachment_stored = stored_name
    else:
        data = request.get_json(silent=True) or {}
        company = (data.get("company") or "").strip()
        contact_name = (data.get("contact_name") or "").strip()
        email = (data.get("email") or "").strip()
        phone = (data.get("phone") or "").strip()
        country = (data.get("country") or "").strip()
        message = (data.get("message") or "").strip()
        lang = (data.get("lang") or "zh-TW").strip()
        honeypot = (data.get("website_url") or "").strip()
        items = data.get("items") or []
        attachment_name = ""
        attachment_stored = ""
        saved_path = None

    if not company or not contact_name or not email or not phone:
        return jsonify({"ok": False, "error": "Please fill in all required fields."}), 400

    # Anti-spam & rate-limit shield
    client_ip = (
        request.headers.get("CF-Connecting-IP")
        or (request.headers.get("X-Forwarded-For", "").split(",")[0].strip())
        or (request.remote_addr or "")
    )
    spam_reason = _is_spam_rfq(company, contact_name, email, message, honeypot)
    if spam_reason:
        if saved_path and saved_path.exists():
            try:
                saved_path.unlink(missing_ok=True)
            except Exception:
                pass
        return jsonify({"ok": False, "error": "Submission blocked by anti-spam filter."}), 400
    if not _check_rfq_rate_limit(client_ip):
        return jsonify({"ok": False, "error": "Too many requests. Please try again later."}), 429

    record = storage.create_rfq({
        "lang": lang if lang in SUPPORTED_LANGS else DEFAULT_LANG,
        "company": company,
        "contact_name": contact_name,
        "email": email,
        "phone": phone,
        "country": country,
        "items": items,
        "message": message,
        "attachment_name": attachment_name,
        "attachment_stored": attachment_stored,
    })

    # Async side effects: email notifications, GitHub cloud-backup, Google Sheets sync
    send_rfq_emails_async(record, saved_path)
    backup_service.backup_async(saved_path, reason=f"new-rfq-{record['id']}")
    backup_service.sync_google_sheets_async(record)

    return jsonify({"ok": True, "id": record["id"], "record": record}), 201


# ---------------------------------------------------------------------------
# Admin CRM API Endpoints (HMAC Protected + Brute-Force Lockout + Optional IP Allowlist)
# ---------------------------------------------------------------------------
_ADMIN_LOGIN_FAILS: Dict[str, list] = {}
_ADMIN_LOCKOUT_MAX = 5
_ADMIN_LOCKOUT_WINDOW = 900  # 15 minutes


def _get_client_ip() -> str:
    return (
        request.headers.get("CF-Connecting-IP")
        or request.headers.get("True-Client-IP")
        or (request.headers.get("X-Forwarded-For", "").split(",")[0].strip())
        or (request.remote_addr or "")
    ).strip()


def _is_admin_ip_allowed(ip: str) -> bool:
    raw = os.environ.get("ADMIN_IP_ALLOWLIST", "").strip()
    if not raw:
        return True
    allowed = {x.strip() for x in raw.split(",") if x.strip()}
    return ip in allowed


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    ip = _get_client_ip()
    if not _is_admin_ip_allowed(ip):
        return jsonify({"ok": False, "error": "此 IP 不在管理員白名單內"}), 403

    now = time.time()
    recent_fails = [t for t in _ADMIN_LOGIN_FAILS.get(ip, []) if now - t < _ADMIN_LOCKOUT_WINDOW]
    _ADMIN_LOGIN_FAILS[ip] = recent_fails
    if len(recent_fails) >= _ADMIN_LOCKOUT_MAX:
        wait_min = max(1, int((_ADMIN_LOCKOUT_WINDOW - (now - recent_fails[0])) / 60) + 1)
        return jsonify({"ok": False, "error": f"密碼錯誤次數過多，請 {wait_min} 分鐘後再試"}), 429

    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    if not hmac.compare_digest(str(password), str(Config.ADMIN_PASSWORD)):
        recent_fails.append(now)
        _ADMIN_LOGIN_FAILS[ip] = recent_fails
        rem = max(0, _ADMIN_LOCKOUT_MAX - len(recent_fails))
        return jsonify({"ok": False, "error": f"密碼錯誤（剩餘嘗試次數：{rem}）"}), 401

    _ADMIN_LOGIN_FAILS.pop(ip, None)
    exp_ts = int(time.time()) + Config.ADMIN_SESSION_TTL
    token = _sign_admin_token(exp_ts)
    resp = make_response(jsonify({"ok": True, "expires_at": exp_ts}))
    resp.set_cookie(
        Config.ADMIN_COOKIE_NAME,
        token,
        max_age=Config.ADMIN_SESSION_TTL,
        httponly=True,
        samesite="Lax",
    )
    return resp


@app.route("/api/admin/logout", methods=["POST"])
def api_admin_logout():
    resp = make_response(jsonify({"ok": True}))
    resp.delete_cookie(Config.ADMIN_COOKIE_NAME)
    return resp


@app.route("/api/admin/rfqs", methods=["GET"])
def api_admin_list_rfqs():
    err = _require_admin()
    if err:
        return err
    status_filter = request.args.get("status", "all")
    rows = storage.list_rfqs(status_filter)
    return jsonify({"ok": True, "items": rows, "total": len(rows)})


@app.route("/api/admin/rfqs/<rfq_id>", methods=["PATCH", "DELETE"])
def api_admin_update_rfq(rfq_id: str):
    err = _require_admin()
    if err:
        return err
    if request.method == "DELETE":
        ok = storage.delete_rfq(rfq_id)
        if not ok:
            return jsonify({"ok": False, "error": "RFQ not found"}), 404
        backup_service.backup_async(reason=f"delete-rfq-{rfq_id}")
        return jsonify({"ok": True})
    data = request.get_json(silent=True) or {}
    updated = storage.update_rfq(rfq_id, data.get("status"), data.get("admin_notes"))
    if not updated:
        return jsonify({"ok": False, "error": "RFQ not found"}), 404
    backup_service.backup_async(reason=f"update-rfq-{rfq_id}")
    return jsonify({"ok": True, "record": updated})


@app.route("/api/admin/rfqs/<rfq_id>/attachment", methods=["GET"])
def api_admin_download_attachment(rfq_id: str):
    err = _require_admin()
    if err:
        return err
    rec = storage.get_rfq(rfq_id)
    if not rec or not rec.get("attachment_stored"):
        abort(404)
    stored = rec["attachment_stored"]
    file_path = UPLOAD_DIR / stored
    if not file_path.exists():
        abort(404)
    return send_from_directory(
        str(UPLOAD_DIR),
        stored,
        as_attachment=True,
        download_name=rec.get("attachment_name") or stored,
    )


@app.route("/api/admin/export.csv", methods=["GET"])
def api_admin_export_csv():
    err = _require_admin()
    if err:
        return err
    csv_text = storage.export_csv()
    return Response(
        csv_text,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=wanglai_rfq_export.csv"},
    )


@app.route("/api/admin/settings", methods=["GET", "POST"])
def api_admin_settings():
    err = _require_admin()
    if err:
        return err
    if request.method == "GET":
        s = storage.get_settings()
        masked = dict(s)
        if masked.get("smtp_password"):
            masked["smtp_password"] = "********"
        if masked.get("fb_page_access_token"):
            masked["fb_page_access_token"] = "********"
        masked["github_backup_configured"] = backup_service.github_configured
        masked["last_backup_at"] = backup_service.last_backup_at
        masked["last_backup_status"] = backup_service.last_backup_status
        return jsonify({"ok": True, "settings": masked})

    updates = request.get_json(silent=True) or {}
    saved = storage.save_settings(updates)
    backup_service.backup_async(reason="settings-update")
    masked = dict(saved)
    if masked.get("smtp_password"):
        masked["smtp_password"] = "********"
    if masked.get("fb_page_access_token"):
        masked["fb_page_access_token"] = "********"
    return jsonify({"ok": True, "settings": masked})


@app.route("/api/admin/fb/status", methods=["GET"])
def api_admin_fb_status():
    err = _require_admin()
    if err:
        return err
    creds = get_fb_credentials()
    return jsonify({
        "ok": True,
        "page_id": creds["page_id"],
        "token_configured": bool(creds["access_token"]),
        "builtin_media": list_builtin_media(),
        "history": load_post_history(),
    })


@app.route("/api/admin/fb/config", methods=["POST"])
def api_admin_fb_config():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    updates = {}
    if "fb_page_id" in data:
        updates["fb_page_id"] = str(data.get("fb_page_id") or "").strip()
    if "fb_page_access_token" in data:
        tok = str(data.get("fb_page_access_token") or "").strip()
        if tok and tok != "********":
            updates["fb_page_access_token"] = tok
    if updates:
        storage.save_settings(updates)
        backup_service.backup_async(reason="fb-config-update")

    if data.get("verify", True):
        res = verify_page_connection()
        return jsonify(res), (200 if res.get("ok") else 400)
    return jsonify({"ok": True})


@app.route("/api/admin/fb/post", methods=["POST"])
def api_admin_fb_post():
    err = _require_admin()
    if err:
        return err

    message = (request.form.get("message") or "").strip()
    title = (request.form.get("title") or "").strip()
    scheduled_raw = (request.form.get("scheduled_time") or "").strip()
    scheduled_ts = None
    if scheduled_raw:
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(scheduled_raw)
            scheduled_ts = int(dt.timestamp())
        except Exception:
            return jsonify({"ok": False, "error": "排程時間格式不正確，請重新選擇日期與時間。"}), 400

    media_paths = []
    temp_files = []

    # 1. Built-in project media (strictly scoped under static/)
    builtin_raw = (request.form.get("builtin_media") or "").strip()
    if builtin_raw:
        try:
            selected_rel = json.loads(builtin_raw) if builtin_raw.startswith("[") else [builtin_raw]
        except Exception:
            selected_rel = []
        static_root = (BASE_DIR / "static").resolve()
        for rel in selected_rel:
            candidate = (BASE_DIR / str(rel)).resolve()
            if str(candidate).startswith(str(static_root)) and candidate.exists():
                media_paths.append(candidate)

    # 2. Uploaded local files
    allowed_media_exts = IMAGE_EXTS | VIDEO_EXTS
    for fobj in request.files.getlist("media_files"):
        if not fobj or not fobj.filename:
            continue
        ext = Path(fobj.filename).suffix.lower()
        if ext not in allowed_media_exts:
            return jsonify({"ok": False, "error": f"不支援的媒體格式：{fobj.filename}"}), 400
        safe_name = secure_filename(fobj.filename) or f"media{ext}"
        tmp_path = UPLOAD_DIR / f"fb_{uuid.uuid4().hex[:10]}_{safe_name}"
        fobj.save(str(tmp_path))
        media_paths.append(tmp_path)
        temp_files.append(tmp_path)

    try:
        result = publish_post(
            message=message,
            media_paths=media_paths,
            title=title,
            scheduled_ts=scheduled_ts,
        )
    finally:
        for tp in temp_files:
            try:
                tp.unlink(missing_ok=True)
            except Exception:
                pass

    return jsonify(result), (200 if result.get("ok") else 400)


@app.route("/api/track", methods=["POST"])
def api_track_pageview():
    data = request.get_json(silent=True) or {}
    path = str(data.get("path") or "/")
    lang = str(data.get("lang") or _resolve_lang())
    ref = str(data.get("referrer") or "")
    page_title = str(data.get("page_title") or "")
    _record_visit(path, lang, referrer_override=ref, page_title=page_title)
    return jsonify({"ok": True})


@app.route("/api/admin/analytics", methods=["GET"])
def api_admin_analytics():
    err = _require_admin()
    if err:
        return err
    try:
        days = int(request.args.get("days", "14"))
    except ValueError:
        days = 14
    return jsonify(analytics_service.get_summary(days=days))


@app.route("/api/admin/analytics.csv", methods=["GET"])
def api_admin_analytics_csv():
    err = _require_admin()
    if err:
        return err
    csv_text = analytics_service.export_csv()
    return Response(
        csv_text,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=wanglai_traffic_analytics.csv"},
    )


@app.route("/api/admin/backup", methods=["POST"])
def api_admin_trigger_backup():
    err = _require_admin()
    if err:
        return err
    result = backup_service.backup_now(reason="manual-admin-trigger")
    return jsonify(result)


# ====================================================================
#  全面自動化客群獵線與推展巡航 API (B2B Lead Hunter & Autopilot)
# ====================================================================
@app.route("/api/admin/leads", methods=["GET", "POST"])
def api_admin_leads():
    err = _require_admin()
    if err:
        return err
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        res = lead_autopilot.add_lead(data)
        if res.get("ok"):
            backup_service.backup_async(reason="lead-added")
        return jsonify(res), (200 if res.get("ok") else 400)
    status = request.args.get("status", "all")
    industry = request.args.get("industry", "all")
    product_line = request.args.get("product_line", "all")
    q = request.args.get("q", "")
    return jsonify(lead_autopilot.list_leads(status=status, industry=industry, q=q, product_line=product_line))


@app.route("/api/admin/leads/<int:lead_id>", methods=["PATCH", "DELETE"])
def api_admin_lead_item(lead_id: int):
    err = _require_admin()
    if err:
        return err
    if request.method == "DELETE":
        ok = lead_autopilot.delete_lead(lead_id)
        if ok:
            backup_service.backup_async(reason="lead-deleted")
        return jsonify({"ok": ok})
    data = request.get_json(silent=True) or {}
    res = lead_autopilot.update_lead(lead_id, data)
    if res.get("ok"):
        backup_service.backup_async(reason="lead-updated")
    return jsonify(res), (200 if res.get("ok") else 400)


@app.route("/api/admin/leads/<int:lead_id>/send-email", methods=["POST"])
def api_admin_lead_send_email(lead_id: int):
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    override_email = str(data.get("email") or "").strip()
    res = lead_autopilot.send_outreach_to_lead(lead_id, override_email=override_email)
    if res.get("ok"):
        backup_service.backup_async(reason="lead-outreach-sent")
    return jsonify(res), (200 if res.get("ok") else 400)


@app.route("/api/admin/leads/send-all", methods=["POST"])
def api_admin_leads_send_all():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    res = lead_autopilot.send_all_pending_leads(
        include_contacted=bool(data.get("include_contacted", False)),
        product_line=str(data.get("product_line") or "all"),
    )
    if res.get("ok") and res.get("sent_count", 0) > 0:
        backup_service.backup_async(reason="lead-bulk-send-all")
    return jsonify(res), (200 if res.get("ok") else 400)


@app.route("/api/admin/leads/reset-machinery", methods=["POST"])
def api_admin_leads_reset_machinery():
    err = _require_admin()
    if err:
        return err
    res = lead_autopilot.seed_all_product_lines()
    if res.get("ok"):
        backup_service.backup_async(reason="lead-seed-all-product-lines")
    return jsonify(res), 200


@app.route("/api/admin/leads/autopilot/run", methods=["POST"])
def api_admin_leads_autopilot_run():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    batch = data.get("batch_size")
    auto_email = data.get("auto_email")
    product_line = data.get("product_line")
    res = lead_autopilot.run_autopilot_cycle(
        trigger_source="manual-admin",
        batch_size=int(batch) if batch is not None else None,
        auto_email=bool(auto_email) if auto_email is not None else None,
        product_line=str(product_line) if product_line is not None else None,
    )
    backup_service.backup_async(reason="lead-autopilot-run")
    return jsonify(res)


@app.route("/api/admin/leads/autopilot/config", methods=["POST"])
def api_admin_leads_autopilot_config():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    cfg = lead_autopilot.update_autopilot_config(data)
    backup_service.backup_async(reason="lead-autopilot-config")
    return jsonify({"ok": True, "config": cfg})


@app.route("/api/admin/leads/export.csv", methods=["GET"])
def api_admin_leads_export_csv():
    err = _require_admin()
    if err:
        return err
    csv_text = lead_autopilot.export_csv()
    return Response(
        csv_text,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=wanglai_b2b_leads.csv"},
    )


@app.route("/api/autopilot/tick", methods=["GET", "POST"])
def api_autopilot_tick():
    key = request.args.get("key") or request.form.get("key") or ""
    if key != "WanglaiAutopilot2026":
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    cfg = lead_autopilot.get_autopilot_config()
    if not cfg.get("enabled"):
        return jsonify({"ok": True, "skipped": True, "reason": "Autopilot paused"})
    res = lead_autopilot.run_autopilot_cycle(trigger_source="cron-tick")
    backup_service.backup_async(reason="lead-autopilot-tick")
    return jsonify(res)


# Start background B2B lead hunting autopilot daemon
lead_autopilot.start_background_daemon()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
