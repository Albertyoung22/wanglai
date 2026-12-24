# -*- coding: utf-8 -*-
"""
Build standalone ZhanGuoCe (NSS Plesk/LiteSpeed PHP) deployment bundle in `dist_nss/`
Target URL: https://fapolu.com.tw/wanglai/
Includes:
- Pre-rendered SSR+SPA index.html with SEO Meta & JSON-LD
- Pre-synthesized Edge TTS MP3 audio files (4 languages + all products)
- All 7 cute 3D CG illustrations
- Native PHP 8 APIs: health.php, rfq.php (with attachment upload), chat.php, admin_api.php (HMAC auth, CSV export, SMTP config)
- Clean SPA .htaccess scoped strictly inside /wanglai/
"""
import asyncio
import json
import os
import re
import shutil
from pathlib import Path

import edge_tts

from app import app, SPA_PAGES, EN_LANDING_PAGES, _build_json_ld, _get_tracking_ctx
from data.catalog import CATEGORIES, CERTIFICATIONS, COMPANY_INFO, FAQS, PRODUCTS, SUPPORTED_LANGS
from data.i18n_ui import UI_TRANSLATIONS
from services.tts_service import VOICE_MAP

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = Path(os.environ.get("PHP_DIST_DIR", str(BASE_DIR / "dist_nss")))
_raw_base = os.environ.get("PHP_BASE_URL", "/wanglai").strip().rstrip("/")
BASE_URL = "" if _raw_base in ("", "/") else (_raw_base if _raw_base.startswith("/") else "/" + _raw_base)


async def _gen_one_tts(text: str, lang: str, out_path: Path):
    if out_path.exists() and out_path.stat().st_size > 1000:
        return
    voice = VOICE_MAP.get(lang, VOICE_MAP["zh-TW"])
    comm = edge_tts.Communicate(text=text, voice=voice, rate="+2%")
    await comm.save(str(out_path))


async def generate_all_tts_audio(audio_dir: Path):
    audio_dir.mkdir(parents=True, exist_ok=True)
    tasks = []
    # 4-language company voice guides
    for lang in SUPPORTED_LANGS:
        out = audio_dir / f"intro_{lang}.mp3"
        tasks.append(_gen_one_tts(COMPANY_INFO["tts_intro"][lang], lang, out))
    # Product voice intros (zh-TW & en for instant product playback)
    for p in PRODUCTS:
        for lang in ("zh-TW", "en"):
            text = f"{p['name'][lang]}。{p['summary'][lang]}" if lang == "zh-TW" else f"{p['name'][lang]}. {p['summary'][lang]}"
            out = audio_dir / f"prod_{p['id']}_{lang}.mp3"
            tasks.append(_gen_one_tts(text, lang, out))
    await asyncio.gather(*tasks)
    print(f"Generated/verified {len(tasks)} Edge TTS MP3 files in {audio_dir}")


def write_htaccess():
    rewrite_base = f"{BASE_URL}/" if BASE_URL else "/"
    root_ht = f"""# Taiwan Wang Lai Biotech ({rewrite_base}) LiteSpeed / Apache Rules
RewriteEngine On
RewriteBase {rewrite_base}

# Protect private data directory
RewriteRule ^data/ - [F,L]

# Map admin to admin.php
RewriteRule ^admin/?$ admin.php [L]

# Clean SPA routes
RewriteCond %{{REQUEST_FILENAME}} !-f
RewriteCond %{{REQUEST_FILENAME}} !-d
RewriteRule ^(products|tools|labs|certifications|gallery|about|rfq)/?$ index.html [L,QSA]

<IfModule mod_deflate.c>
    AddOutputFilterByType DEFLATE text/html text/plain text/css application/javascript application/json image/svg+xml
</IfModule>

<IfModule mod_expires.c>
    ExpiresActive On
    ExpiresByType text/html "access plus 0 seconds"
    ExpiresByType text/css "access plus 30 days"
    ExpiresByType application/javascript "access plus 30 days"
    ExpiresByType image/webp "access plus 30 days"
    ExpiresByType image/jpeg "access plus 30 days"
    ExpiresByType image/png "access plus 30 days"
    ExpiresByType image/svg+xml "access plus 30 days"
    ExpiresByType video/mp4 "access plus 30 days"
    ExpiresByType audio/mpeg "access plus 30 days"
</IfModule>
"""
    (DIST_DIR / ".htaccess").write_text(root_ht, encoding="utf-8")
    data_dir = DIST_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / ".htaccess").write_text("Deny from all\n", encoding="utf-8")
    (data_dir / "uploads").mkdir(parents=True, exist_ok=True)


def write_php_apis():
    api_dir = DIST_DIR / "api"
    api_dir.mkdir(parents=True, exist_ok=True)

    # Shared PHP config & storage helper (JSON-file atomic store for zero-dependency PHP 7/8 compatibility)
    common_php = r"""<?php
// Shared config & JSON storage helper for Taiwan Wang Lai Biotech (ZhanGuoCe NSS)
define('WL_DATA_DIR', dirname(__DIR__) . '/data');
define('WL_RFQ_FILE', WL_DATA_DIR . '/rfqs.json');
define('WL_SETTINGS_FILE', WL_DATA_DIR . '/settings.json');
define('WL_UPLOAD_DIR', WL_DATA_DIR . '/uploads');
define('WL_ADMIN_PASSWORD', 'wanglai2026');
define('WL_HMAC_SECRET', 'wanglai-biotech-tw0909-nss-hmac-secret-2026');
define('WL_COOKIE_NAME', 'wanglai_admin_token');

if (!is_dir(WL_DATA_DIR)) @mkdir(WL_DATA_DIR, 0755, true);
if (!is_dir(WL_UPLOAD_DIR)) @mkdir(WL_UPLOAD_DIR, 0755, true);

function wl_json_response($data, $code = 200) {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

function wl_load_rfqs() {
    if (!file_exists(WL_RFQ_FILE)) return [];
    $raw = file_get_contents(WL_RFQ_FILE);
    $arr = json_decode($raw, true);
    return is_array($arr) ? $arr : [];
}

function wl_save_rfqs($rows) {
    file_put_contents(WL_RFQ_FILE, json_encode($rows, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
}

function wl_load_settings() {
    $defaults = [
        'smtp_enabled' => false,
        'smtp_host' => 'smtp.gmail.com',
        'smtp_port' => 587,
        'smtp_use_tls' => true,
        'smtp_username' => '',
        'smtp_password' => '',
        'smtp_from_name' => '台灣旺萊生技股份有限公司',
        'smtp_from_email' => 'tw09090911@gmail.com',
        'admin_notify_email' => 'tw09090911@gmail.com',
        'fb_page_id' => '1559067233948543',
        'fb_page_access_token' => '',
    ];
    if (!file_exists(WL_SETTINGS_FILE)) return $defaults;
    $saved = json_decode(file_get_contents(WL_SETTINGS_FILE), true);
    return is_array($saved) ? array_merge($defaults, $saved) : $defaults;
}

function wl_sign_token($exp) {
    $sig = hash_hmac('sha256', "wanglai_admin:$exp", WL_HMAC_SECRET);
    return "$exp.$sig";
}

function wl_verify_token($token) {
    if (!$token || strpos($token, '.') === false) return false;
    list($expStr, $sig) = explode('.', $token, 2);
    $exp = intval($expStr);
    if ($exp < time()) return false;
    $expected = hash_hmac('sha256', "wanglai_admin:$exp", WL_HMAC_SECRET);
    return hash_equals($expected, $sig);
}

function wl_is_authed() {
    $token = isset($_COOKIE[WL_COOKIE_NAME]) ? $_COOKIE[WL_COOKIE_NAME] : '';
    return wl_verify_token($token);
}
"""
    (api_dir / "_common.php").write_text(common_php, encoding="utf-8")

    # health.php
    health_php = r"""<?php
require_once __DIR__ . '/_common.php';
$rfqs = wl_load_rfqs();
wl_json_response([
    'status' => 'ok',
    'service' => 'Taiwan Wang Lai Biotech Enterprise Platform (NSS Live)',
    'storage_engine' => 'json-file-locked',
    'rfq_count' => count($rfqs),
    'php_version' => PHP_VERSION,
    'timestamp' => date('c')
]);
"""
    (api_dir / "health.php").write_text(health_php, encoding="utf-8")

    # rfq.php
    rfq_php = r"""<?php
require_once __DIR__ . '/_common.php';
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    wl_json_response(['ok' => false, 'error' => 'Method not allowed'], 405);
}

$company = trim($_POST['company'] ?? '');
$contact_name = trim($_POST['contact_name'] ?? '');
$email = trim($_POST['email'] ?? '');
$phone = trim($_POST['phone'] ?? '');
$country = trim($_POST['country'] ?? '');
$message = trim($_POST['message'] ?? '');
$lang = trim($_POST['lang'] ?? 'zh-TW');
$items = json_decode($_POST['items'] ?? '[]', true);
if (!is_array($items)) $items = [];

if (!$company || !$contact_name || !$email || !$phone) {
    wl_json_response(['ok' => false, 'error' => 'Please fill in all required fields.'], 400);
}

$allowed = ['png','jpg','jpeg','gif','webp','pdf','ai','eps','svg','xlsx','csv','zip'];
$att_name = '';
$att_stored = '';
if (isset($_FILES['attachment']) && $_FILES['attachment']['error'] === UPLOAD_ERR_OK) {
    $orig = basename($_FILES['attachment']['name']);
    $ext = strtolower(pathinfo($orig, PATHINFO_EXTENSION));
    if (!in_array($ext, $allowed, true)) {
        wl_json_response(['ok' => false, 'error' => 'Unsupported attachment file type.'], 400);
    }
    $safe = preg_replace('/[^a-zA-Z0-9._-]/', '_', $orig);
    $stored = substr(md5(uniqid('', true)), 0, 10) . '_' . $safe;
    if (move_uploaded_file($_FILES['attachment']['tmp_name'], WL_UPLOAD_DIR . '/' . $stored)) {
        $att_name = $orig;
        $att_stored = $stored;
    }
}

$rfq_id = 'WL-' . date('Ymd') . '-' . strtoupper(substr(md5(uniqid('', true)), 0, 6));
$now = date('Y-m-d H:i:s');
$record = [
    'id' => $rfq_id,
    'created_at' => $now,
    'updated_at' => $now,
    'lang' => $lang,
    'company' => $company,
    'contact_name' => $contact_name,
    'email' => $email,
    'phone' => $phone,
    'country' => $country,
    'items' => $items,
    'message' => $message,
    'attachment_name' => $att_name,
    'attachment_stored' => $att_stored,
    'status' => 'new',
    'admin_notes' => ''
];

$rows = wl_load_rfqs();
array_unshift($rows, $record);
wl_save_rfqs($rows);

// Optional mail notification if enabled in settings
$settings = wl_load_settings();
if (!empty($settings['smtp_enabled']) && !empty($settings['admin_notify_email'])) {
    $subject = "=?UTF-8?B?" . base64_encode("[新詢價單 $rfq_id] $company - $contact_name") . "?=";
    $body = "單號：$rfq_id\n公司：$company\n聯絡人：$contact_name\n信箱：$email\n電話：$phone\n需求：$message\n";
    $headers = "From: " . ($settings['smtp_from_email'] ?: 'tw09090911@gmail.com') . "\r\nContent-Type: text/plain; charset=UTF-8\r\n";
    @mail($settings['admin_notify_email'], $subject, $body, $headers);
}

wl_json_response(['ok' => true, 'id' => $rfq_id, 'record' => $record], 201);
"""
    (api_dir / "rfq.php").write_text(rfq_php, encoding="utf-8")

    # admin_api.php
    admin_api_php = r"""<?php
require_once __DIR__ . '/_common.php';
$action = $_GET['action'] ?? '';

if ($action === 'login' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $body = json_decode(file_get_contents('php://input'), true) ?: [];
    $pwd = (string)($body['password'] ?? '');
    if (!hash_equals(WL_ADMIN_PASSWORD, $pwd)) {
        wl_json_response(['ok' => false, 'error' => 'Invalid password'], 401);
    }
    $exp = time() + 43200;
    $token = wl_sign_token($exp);
    setcookie(WL_COOKIE_NAME, $token, [
        'expires' => $exp,
        'path' => '/',
        'httponly' => true,
        'samesite' => 'Lax'
    ]);
    wl_json_response(['ok' => true, 'expires_at' => $exp]);
}

if ($action === 'logout') {
    setcookie(WL_COOKIE_NAME, '', time() - 3600, '/');
    wl_json_response(['ok' => true]);
}

if (!wl_is_authed()) {
    wl_json_response(['ok' => false, 'error' => 'Unauthorized'], 401);
}

if ($action === 'rfqs') {
    $status = $_GET['status'] ?? 'all';
    $rows = wl_load_rfqs();
    if ($status !== 'all') {
        $rows = array_values(array_filter($rows, function($r) use ($status) {
            return ($r['status'] ?? '') === $status;
        }));
    }
    wl_json_response(['ok' => true, 'items' => $rows, 'total' => count($rows)]);
}

if ($action === 'update_rfq' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $body = json_decode(file_get_contents('php://input'), true) ?: [];
    $id = $body['id'] ?? '';
    $rows = wl_load_rfqs();
    $found = null;
    foreach ($rows as &$r) {
        if ($r['id'] === $id) {
            if (isset($body['status']) && in_array($body['status'], ['new','in_progress','quoted','won','archived'], true)) {
                $r['status'] = $body['status'];
            }
            if (isset($body['admin_notes'])) {
                $r['admin_notes'] = (string)$body['admin_notes'];
            }
            $r['updated_at'] = date('Y-m-d H:i:s');
            $found = $r;
            break;
        }
    }
    unset($r);
    if (!$found) wl_json_response(['ok' => false, 'error' => 'Not found'], 404);
    wl_save_rfqs($rows);
    wl_json_response(['ok' => true, 'record' => $found]);
}

if ($action === 'attachment') {
    $id = $_GET['id'] ?? '';
    foreach (wl_load_rfqs() as $r) {
        if ($r['id'] === $id && !empty($r['attachment_stored'])) {
            $path = WL_UPLOAD_DIR . '/' . basename($r['attachment_stored']);
            if (file_exists($path)) {
                header('Content-Type: application/octet-stream');
                header('Content-Disposition: attachment; filename="' . basename($r['attachment_name'] ?: $path) . '"');
                readfile($path);
                exit;
            }
        }
    }
    http_response_code(404);
    exit;
}

if ($action === 'export_csv') {
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="wanglai_rfq_export.csv"');
    $out = fopen('php://output', 'w');
    fwrite($out, "\xEF\xBB\xBF");
    fputcsv($out, ['RFQ ID','Created At','Updated At','Status','Lang','Company','Contact Name','Email','Phone','Country','Items','Message','Attachment','Admin Notes']);
    foreach (wl_load_rfqs() as $r) {
        $itemsStr = implode('; ', array_map(function($it) {
            return ($it['name'] ?? $it['sku'] ?? '') . ' x ' . ($it['qty'] ?? 1);
        }, $r['items'] ?? []));
        fputcsv($out, [
            $r['id'], $r['created_at'], $r['updated_at'], $r['status'], $r['lang'],
            $r['company'], $r['contact_name'], $r['email'], $r['phone'], $r['country'],
            $itemsStr, $r['message'], $r['attachment_name'], $r['admin_notes']
        ]);
    }
    fclose($out);
    exit;
}

if ($action === 'settings') {
    if ($_SERVER['REQUEST_METHOD'] === 'POST') {
        $updates = json_decode(file_get_contents('php://input'), true) ?: [];
        $cur = wl_load_settings();
        foreach ($cur as $k => $v) {
            if (array_key_exists($k, $updates)) {
                if (($k === 'smtp_password' || $k === 'fb_page_access_token') && $updates[$k] === '********') continue;
                $cur[$k] = $updates[$k];
            }
        }
        file_put_contents(WL_SETTINGS_FILE, json_encode($cur, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
    }
    $s = wl_load_settings();
    if (!empty($s['smtp_password'])) $s['smtp_password'] = '********';
    if (!empty($s['fb_page_access_token'])) $s['fb_page_access_token'] = '********';
    $s['github_backup_configured'] = false;
    $s['last_backup_status'] = 'PHP 主機本地持久化 (JSON Lock)';
    wl_json_response(['ok' => true, 'settings' => $s]);
}

// ---------- Facebook Page Auto-Post (Meta Graph API v21.0 via PHP cURL) ----------
define('WL_FB_HISTORY_FILE', WL_DATA_DIR . '/fb_post_history.json');
define('WL_FB_GRAPH', 'https://graph.facebook.com/v21.0');
define('WL_FB_GRAPH_VIDEO', 'https://graph-video.facebook.com/v21.0');

function wl_fb_load_history() {
    if (!file_exists(WL_FB_HISTORY_FILE)) return [];
    $arr = json_decode(file_get_contents(WL_FB_HISTORY_FILE), true);
    return is_array($arr) ? $arr : [];
}

function wl_fb_append_history($entry) {
    $rows = wl_fb_load_history();
    array_unshift($rows, $entry);
    file_put_contents(WL_FB_HISTORY_FILE, json_encode(array_slice($rows, 0, 50), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
}

function wl_fb_curl($url, $postFields = null, $timeout = 60) {
    if (!function_exists('curl_init')) {
        return ['http' => 500, 'json' => ['error' => ['message' => '伺服器未啟用 PHP cURL 模組']]];
    }
    $ch = curl_init($url);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, $timeout);
    if ($postFields !== null) {
        curl_setopt($ch, CURLOPT_POST, true);
        curl_setopt($ch, CURLOPT_POSTFIELDS, $postFields);
    }
    $raw = curl_exec($ch);
    $http = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err = curl_error($ch);
    curl_close($ch);
    if ($raw === false) {
        return ['http' => 500, 'json' => ['error' => ['message' => 'cURL 連線失敗：' . $err]]];
    }
    return ['http' => $http, 'json' => json_decode($raw, true) ?: ['raw' => $raw]];
}

if ($action === 'fb_status') {
    $s = wl_load_settings();
    $rootDir = dirname(__DIR__);
    $catalog = [
        'static/videos/cg_straw_8h.mp4' => '🧋 珍奶 8 小時耐泡實測影片（9秒）',
        'static/videos/cg_straw_compost.mp4' => '🌱 100% 家庭堆肥分解影片（9秒）',
        'static/videos/hero_mascot.mp4' => '🍍 旺萊寶 3D 品牌開場動畫',
        'static/videos/cg_machine_real3d.mp4' => '🎬 1200W 成型機實機 1:1 3D CG 運鏡動畫（12秒）',
        'static/videos/cg_machine.mp4' => '⚙️ 1200W 無膠紙吸管成型機介紹影片',
        'static/videos/cg_noodles.mp4' => '🍜 關廟五道日曬養生蕎麥麵影片',
        'static/videos/cg_sake_aging.mp4' => '🍶 24 個月果醋與液體醇化科技影片',
        'static/videos/cg_certifications.mp4' => '🏆 八大國際權威認證介紹影片',
        'static/images/original/eco-friendly-paper-straws-the-sustainable-choice-for-a-better-planet_22_paper_straws_comparison_en.png' => '📊 旺萊 vs 傳統紙吸管實測對比圖',
        'static/images/original/about-us_54_bossway_paper_straws.jpg' => '📸 Bossway 一體成型紙吸管實品照',
        'static/images/original/home_56_wanglai_paper_straws_image.png' => '📸 台灣旺萊無膠紙吸管主視覺圖',
    ];
    $media = [];
    foreach ($catalog as $rel => $label) {
        if (file_exists($rootDir . '/' . $rel)) {
            $ext = strtolower(pathinfo($rel, PATHINFO_EXTENSION));
            $media[] = [
                'path' => $rel,
                'label' => $label,
                'type' => in_array($ext, ['mp4','mov','m4v','avi'], true) ? 'video' : 'image',
                'url' => $rel,
            ];
        }
    }
    wl_json_response([
        'ok' => true,
        'page_id' => $s['fb_page_id'] ?: '1559067233948543',
        'token_configured' => !empty($s['fb_page_access_token']),
        'builtin_media' => $media,
        'history' => wl_fb_load_history(),
    ]);
}

if ($action === 'fb_config' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $body = json_decode(file_get_contents('php://input'), true) ?: [];
    $cur = wl_load_settings();
    if (isset($body['fb_page_id'])) $cur['fb_page_id'] = trim((string)$body['fb_page_id']);
    if (!empty($body['fb_page_access_token']) && $body['fb_page_access_token'] !== '********') {
        $cur['fb_page_access_token'] = trim((string)$body['fb_page_access_token']);
    }
    file_put_contents(WL_SETTINGS_FILE, json_encode($cur, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);

    $pid = $cur['fb_page_id'] ?: '1559067233948543';
    $tok = $cur['fb_page_access_token'] ?? '';
    if (!$tok) wl_json_response(['ok' => false, 'error' => '請先填入 Page Access Token'], 400);

    $r = wl_fb_curl(WL_FB_GRAPH . '/' . rawurlencode($pid) . '?fields=id,name,link&access_token=' . rawurlencode($tok), null, 20);
    if ($r['http'] >= 400 || !empty($r['json']['error'])) {
        $me = wl_fb_curl(WL_FB_GRAPH . '/me?fields=id,name,link&access_token=' . rawurlencode($tok), null, 20);
        if ($me['http'] < 400 && !empty($me['json']['id'])) {
            $cur['fb_page_id'] = (string)$me['json']['id'];
            file_put_contents(WL_SETTINGS_FILE, json_encode($cur, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
            wl_json_response([
                'ok' => true,
                'page_id' => $cur['fb_page_id'],
                'page_name' => $me['json']['name'] ?? '',
                'page_link' => $me['json']['link'] ?? ('https://www.facebook.com/' . $cur['fb_page_id']),
            ]);
        }
        $msg = $r['json']['error']['message'] ?? 'Meta API 驗證失敗';
        wl_json_response(['ok' => false, 'error' => $msg], 400);
    }
    wl_json_response([
        'ok' => true,
        'page_id' => $r['json']['id'] ?? $pid,
        'page_name' => $r['json']['name'] ?? '',
        'page_link' => $r['json']['link'] ?? ('https://www.facebook.com/' . $pid),
    ]);
}

if ($action === 'fb_post' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $s = wl_load_settings();
    $pid = trim((string)($s['fb_page_id'] ?: '1559067233948543'));
    $tok = trim((string)($s['fb_page_access_token'] ?? ''));
    if (!$pid || !$tok) wl_json_response(['ok' => false, 'error' => '尚未設定 Facebook Page Token'], 400);

    $message = trim((string)($_POST['message'] ?? ''));
    $title = trim((string)($_POST['title'] ?? ''));
    $schedRaw = trim((string)($_POST['scheduled_time'] ?? ''));
    $schedTs = null;
    if ($schedRaw !== '') {
        $ts = strtotime($schedRaw);
        if (!$ts || $ts < time() + 600 || $ts > time() + 30 * 86400) {
            wl_json_response(['ok' => false, 'error' => '排程時間須在目前時間 10 分鐘後至 30 天內'], 400);
        }
        $schedTs = $ts;
    }

    $rootDir = realpath(dirname(__DIR__));
    $staticRoot = realpath($rootDir . '/static');
    $files = [];
    $builtinRaw = trim((string)($_POST['builtin_media'] ?? ''));
    if ($builtinRaw !== '') {
        $picks = json_decode($builtinRaw, true);
        if (is_array($picks)) {
            foreach ($picks as $rel) {
                $full = realpath($rootDir . '/' . ltrim((string)$rel, '/'));
                if ($full && $staticRoot && strpos($full, $staticRoot) === 0 && file_exists($full)) {
                    $files[] = ['path' => $full, 'name' => basename($full)];
                }
            }
        }
    }
    if (!empty($_FILES['media_files']['tmp_name'])) {
        $tmps = is_array($_FILES['media_files']['tmp_name']) ? $_FILES['media_files']['tmp_name'] : [$_FILES['media_files']['tmp_name']];
        $names = is_array($_FILES['media_files']['name']) ? $_FILES['media_files']['name'] : [$_FILES['media_files']['name']];
        foreach ($tmps as $i => $tmp) {
            if ($tmp && is_uploaded_file($tmp)) {
                $files[] = ['path' => $tmp, 'name' => basename($names[$i] ?? 'upload.bin')];
            }
        }
    }
    if (!$message && empty($files)) wl_json_response(['ok' => false, 'error' => '請輸入文案或選擇圖片／影片'], 400);

    $videos = [];
    $images = [];
    foreach ($files as $f) {
        $ext = strtolower(pathinfo($f['name'], PATHINFO_EXTENSION));
        if (in_array($ext, ['mp4','mov','m4v','avi'], true)) $videos[] = $f;
        elseif (in_array($ext, ['jpg','jpeg','png','gif','webp','bmp'], true)) $images[] = $f;
    }
    if (!empty($videos) && !empty($images)) wl_json_response(['ok' => false, 'error' => '單篇貼文不可同時混傳圖片與影片'], 400);
    if (count($videos) > 1) wl_json_response(['ok' => false, 'error' => '單篇貼文一次僅支援 1 支影片'], 400);

    $mediaType = 'text';
    $postId = '';
    if (count($videos) === 1) {
        $mediaType = 'video';
        $fields = ['description' => $message, 'access_token' => $tok, 'source' => new CURLFile($videos[0]['path'], 'video/mp4', $videos[0]['name'])];
        if ($title !== '') $fields['title'] = $title;
        if ($schedTs) { $fields['published'] = 'false'; $fields['scheduled_publish_time'] = (string)$schedTs; }
        $r = wl_fb_curl(WL_FB_GRAPH_VIDEO . '/' . rawurlencode($pid) . '/videos', $fields, 300);
        if ($r['http'] >= 400 || !empty($r['json']['error'])) {
            $err = $r['json']['error']['message'] ?? '影片上傳失敗';
            wl_fb_append_history(['created_at' => date('Y-m-d H:i:s'), 'status' => 'failed', 'media_type' => $mediaType, 'message_preview' => mb_substr($message, 0, 120), 'error' => $err]);
            wl_json_response(['ok' => false, 'error' => $err], 400);
        }
        $postId = (string)($r['json']['id'] ?? '');
    } elseif (count($images) === 1) {
        $mediaType = 'photo';
        $fields = ['caption' => $message, 'access_token' => $tok, 'source' => new CURLFile($images[0]['path'], '', $images[0]['name'])];
        if ($schedTs) { $fields['published'] = 'false'; $fields['scheduled_publish_time'] = (string)$schedTs; }
        $r = wl_fb_curl(WL_FB_GRAPH . '/' . rawurlencode($pid) . '/photos', $fields, 120);
        if ($r['http'] >= 400 || !empty($r['json']['error'])) {
            $err = $r['json']['error']['message'] ?? '圖片上傳失敗';
            wl_fb_append_history(['created_at' => date('Y-m-d H:i:s'), 'status' => 'failed', 'media_type' => $mediaType, 'message_preview' => mb_substr($message, 0, 120), 'error' => $err]);
            wl_json_response(['ok' => false, 'error' => $err], 400);
        }
        $postId = (string)($r['json']['post_id'] ?? $r['json']['id'] ?? '');
    } elseif (count($images) > 1) {
        $mediaType = 'multi_photo';
        $ids = [];
        foreach ($images as $im) {
            $up = wl_fb_curl(WL_FB_GRAPH . '/' . rawurlencode($pid) . '/photos', ['published' => 'false', 'access_token' => $tok, 'source' => new CURLFile($im['path'], '', $im['name'])], 120);
            if ($up['http'] >= 400 || empty($up['json']['id'])) {
                $err = $up['json']['error']['message'] ?? '多圖上傳失敗';
                wl_json_response(['ok' => false, 'error' => $err], 400);
            }
            $ids[] = (string)$up['json']['id'];
        }
        $fields = ['message' => $message, 'access_token' => $tok];
        foreach ($ids as $idx => $mid) $fields["attached_media[$idx]"] = json_encode(['media_fbid' => $mid]);
        if ($schedTs) { $fields['published'] = 'false'; $fields['scheduled_publish_time'] = (string)$schedTs; }
        $r = wl_fb_curl(WL_FB_GRAPH . '/' . rawurlencode($pid) . '/feed', $fields, 60);
        if ($r['http'] >= 400 || !empty($r['json']['error'])) wl_json_response(['ok' => false, 'error' => $r['json']['error']['message'] ?? '發布失敗'], 400);
        $postId = (string)($r['json']['id'] ?? '');
    } else {
        $fields = ['message' => $message, 'access_token' => $tok];
        if ($schedTs) { $fields['published'] = 'false'; $fields['scheduled_publish_time'] = (string)$schedTs; }
        $r = wl_fb_curl(WL_FB_GRAPH . '/' . rawurlencode($pid) . '/feed', $fields, 60);
        if ($r['http'] >= 400 || !empty($r['json']['error'])) wl_json_response(['ok' => false, 'error' => $r['json']['error']['message'] ?? '發布失敗'], 400);
        $postId = (string)($r['json']['id'] ?? '');
    }

    $rec = [
        'created_at' => date('Y-m-d H:i:s'),
        'status' => $schedTs ? 'scheduled' : 'published',
        'scheduled_for' => $schedTs ? date('Y-m-d H:i', $schedTs) : '',
        'media_type' => $mediaType,
        'message_preview' => mb_substr($message, 0, 140),
        'post_id' => $postId,
        'post_url' => $postId ? ('https://www.facebook.com/' . $postId) : ('https://www.facebook.com/' . $pid),
    ];
    wl_fb_append_history($rec);
    wl_json_response(array_merge(['ok' => true], $rec));
}

wl_json_response(['ok' => false, 'error' => 'Unknown action'], 400);
"""
    (api_dir / "admin_api.php").write_text(admin_api_php, encoding="utf-8")
    shutil.copy2(BASE_DIR / "nss_leads_api.php", api_dir / "leads_api.php")
    shutil.copy2(BASE_DIR / "nss_smtp_relay.php", api_dir / "smtp_relay.php")


def write_admin_php():
    admin_html = (BASE_DIR / "templates" / "admin.html").read_text(encoding="utf-8")
    # Convert Jinja directives to PHP and rewrite paths to /wanglai/
    php_head = "<?php require_once __DIR__ . '/api/_common.php'; $authed = wl_is_authed(); ?>\n"
    html = admin_html
    html = html.replace('href="/static/css/admin.css"', f'href="{BASE_URL}/static/css/admin.css"')
    html = html.replace('src="/static/images/cg/cg_avatar.png"', f'src="{BASE_URL}/static/images/cg/cg_avatar.png"')
    html = html.replace('src="/static/js/admin.js?v=20261223"', f'src="{BASE_URL}/static/js/admin_nss.js?v=20261223"')
    html = html.replace('src="/static/js/admin.js"', f'src="{BASE_URL}/static/js/admin_nss.js?v=20261223"')
    html = html.replace('href="/"', f'href="{BASE_URL}/"')
    html = html.replace('href="/api/admin/export.csv"', f'href="{BASE_URL}/api/admin_api.php?action=export_csv"')
    html = html.replace('href="/api/admin/leads/export.csv"', f'href="{BASE_URL}/api/leads_api.php?action=export_csv"')
    html = html.replace("data-authenticated=\"{{ 'true' if authenticated else 'false' }}\"", 'data-authenticated="<?php echo $authed ? \'true\' : \'false\'; ?>"')
    html = html.replace('{% if authenticated %}hidden{% endif %}', '<?php if ($authed) echo \'hidden\'; ?>')
    html = html.replace('{% if not authenticated %}hidden{% endif %}', '<?php if (!$authed) echo \'hidden\'; ?>')
    (DIST_DIR / "admin.php").write_text(php_head + html, encoding="utf-8")

    # Adapted admin_nss.js
    admin_js = (BASE_DIR / "static" / "js" / "admin.js").read_text(encoding="utf-8")
    admin_js = admin_js.replace('"/api/admin/login"', f'"{BASE_URL}/api/admin_api.php?action=login"')
    admin_js = admin_js.replace('"/api/admin/logout"', f'"{BASE_URL}/api/admin_api.php?action=logout"')
    admin_js = admin_js.replace('`/api/admin/rfqs?status=${encodeURIComponent(status)}`', f'`{BASE_URL}/api/admin_api.php?action=rfqs&status=${{encodeURIComponent(status)}}`')
    admin_js = admin_js.replace('href="/api/admin/rfqs/${r.id}/attachment"', f'href="{BASE_URL}/api/admin_api.php?action=attachment&id=${{r.id}}"')
    admin_js = admin_js.replace(
        'fetch(`/api/admin/rfqs/${id}`, {\n          method: "PATCH",\n          headers: { "Content-Type": "application/json" },\n          body: JSON.stringify({ status: newStatus, admin_notes: newNotes }),\n        })',
        f'fetch("{BASE_URL}/api/admin_api.php?action=update_rfq", {{\n          method: "POST",\n          headers: {{ "Content-Type": "application/json" }},\n          body: JSON.stringify({{ id, status: newStatus, admin_notes: newNotes }}),\n        }})'
    )
    admin_js = admin_js.replace('"/api/admin/settings"', f'"{BASE_URL}/api/admin_api.php?action=settings"')
    admin_js = admin_js.replace('"/api/admin/backup"', f'"{BASE_URL}/api/health.php"')
    admin_js = admin_js.replace('"/api/admin/fb/status"', f'"{BASE_URL}/api/admin_api.php?action=fb_status"')
    admin_js = admin_js.replace('"/api/admin/fb/config"', f'"{BASE_URL}/api/admin_api.php?action=fb_config"')
    admin_js = admin_js.replace('"/api/admin/fb/post"', f'"{BASE_URL}/api/admin_api.php?action=fb_post"')
    # Map Lead Hunter & Autopilot routes to ZhanGuoCe PHP api/leads_api.php
    admin_js = admin_js.replace(
        '`/api/admin/leads?status=${encodeURIComponent(status)}&industry=${encodeURIComponent(industry)}&q=${encodeURIComponent(q)}`',
        f'`{BASE_URL}/api/leads_api.php?action=list&status=${{encodeURIComponent(status)}}&industry=${{encodeURIComponent(industry)}}&q=${{encodeURIComponent(q)}}`'
    )
    admin_js = admin_js.replace('"/api/admin/leads/send-all"', f'"{BASE_URL}/api/leads_api.php?action=send_all"')
    admin_js = admin_js.replace('"/api/admin/leads/autopilot/run"', f'"{BASE_URL}/api/leads_api.php?action=autopilot_run"')
    admin_js = admin_js.replace('"/api/admin/leads/autopilot/config"', f'"{BASE_URL}/api/leads_api.php?action=autopilot_config"')
    admin_js = admin_js.replace('"/api/admin/leads"', f'"{BASE_URL}/api/leads_api.php?action=add"')
    admin_js = admin_js.replace('`/api/admin/leads/${id}`', f'`{BASE_URL}/api/leads_api.php?action=update&id=${{id}}`')
    admin_js = admin_js.replace(
        f'await fetch(`{BASE_URL}/api/leads_api.php?action=update&id=${{id}}`, {{ method: "DELETE" }});',
        f'await fetch(`{BASE_URL}/api/leads_api.php?action=delete&id=${{id}}`, {{ method: "POST" }});'
    )
    admin_js = admin_js.replace('`/api/admin/leads/${activeModalLeadId}`', f'`{BASE_URL}/api/leads_api.php?action=update&id=${{activeModalLeadId}}`')
    admin_js = admin_js.replace('`/api/admin/leads/${activeModalLeadId}/send-email`', f'`{BASE_URL}/api/leads_api.php?action=send_email&id=${{activeModalLeadId}}`')
    (DIST_DIR / "static" / "js" / "admin_nss.js").write_text(admin_js, encoding="utf-8")


def build_index_and_frontend():
    # Copy static assets (including all 59 original website photos!)
    for sub in ("css", "images/cg", "images/original", "videos"):
        src = BASE_DIR / "static" / sub
        dst = DIST_DIR / "static" / sub
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)
    (DIST_DIR / "static" / "js").mkdir(parents=True, exist_ok=True)

    # Render index.html via Flask test client
    with app.test_client() as client:
        resp = client.get("/")
        html = resp.data.decode("utf-8")

    # Prefix all asset and route paths with /wanglai
    html = html.replace('href="/static/', f'href="{BASE_URL}/static/')
    html = html.replace('src="/static/', f'src="{BASE_URL}/static/')
    html = html.replace('data-src="/static/', f'data-src="{BASE_URL}/static/')
    html = html.replace('poster="/static/', f'poster="{BASE_URL}/static/')
    html = html.replace('data-lightbox-src="/static/', f'data-lightbox-src="{BASE_URL}/static/')
    html = html.replace('"/static/images/cg/', f'"{BASE_URL}/static/images/cg/')
    html = html.replace('"/static/images/original/', f'"{BASE_URL}/static/images/original/')
    html = html.replace('"/static/videos/', f'"{BASE_URL}/static/videos/')
    html = re.sub(
        rf'src="{re.escape(BASE_URL)}/static/js/app\.js(?:\?v=[^"]*)?"',
        lambda m: m.group(0).replace("/static/js/app.js", "/static/js/app_nss.js"),
        html,
    )
    html = html.replace('href="/admin"', f'href="{BASE_URL}/admin.php"')
    for r in ("/products", "/tools", "/labs", "/certifications", "/gallery", "/about", "/rfq"):
        html = html.replace(f'href="{r}"', f'href="{BASE_URL}{r}"')
    html = html.replace('href="/" class="brand-logo"', f'href="{BASE_URL}/" class="brand-logo"')
    html = html.replace('href="/" class="nav-link"', f'href="{BASE_URL}/" class="nav-link"')
    html = html.replace('href="/" data-spa-route="/"', f'href="{BASE_URL}/" data-spa-route="/"')

    (DIST_DIR / "index.html").write_text(html, encoding="utf-8")

    # Build app_nss.js: supports /wanglai subpath, instant pre-rendered Edge TTS MP3s, local 4-lang AI assistant, and PHP RFQ API
    app_js = (BASE_DIR / "static" / "js" / "app.js").read_text(encoding="utf-8")

    # 1. Subpath routing support
    app_js = app_js.replace(
        'if (push && window.location.pathname !== cleanPath) {\n      window.history.pushState({ route: cleanPath }, "", cleanPath);\n    }',
        f'const fullPath = "{BASE_URL}" + (cleanPath === "/" ? "/" : cleanPath);\n    if (push && window.location.pathname !== fullPath) {{\n      window.history.pushState({{ route: cleanPath }}, "", fullPath);\n    }}'
    )
    app_js = app_js.replace(
        'activateRoute(window.location.pathname, false);',
        f'activateRoute(window.location.pathname.replace(/^\\{BASE_URL}/, "") || "/", false);'
    )
    app_js = app_js.replace(
        'activateRoute(window.location.pathname || DATA.initialRoute, false);',
        f'activateRoute(window.location.pathname.replace(/^\\{BASE_URL}/, "") || "/", false);'
    )

    # 2. Instant Edge TTS MP3 playback (pre-synthesized static files on NSS!)
    old_tts = '''  async function speakText(text) {
    if (!audioPlayer) return;
    if (state.ttsPlaying && !text) {
      audioPlayer.pause();
      audioPlayer.currentTime = 0;
      setVoiceButtonState(false);
      return;
    }

    try {
      setVoiceButtonState(true);
      const res = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: text || DATA.company.tts_intro[state.lang],
          lang: state.lang,
        }),
      });
      if (!res.ok) throw new Error("TTS failed");
      const blob = await res.blob();
      if (state.ttsCurrentUrl) URL.revokeObjectURL(state.ttsCurrentUrl);
      state.ttsCurrentUrl = URL.createObjectURL(blob);
      audioPlayer.src = state.ttsCurrentUrl;
      await audioPlayer.play();
    } catch (err) {
      setVoiceButtonState(false);
      showToast("Voice guide unavailable right now.");
    }
  }'''
    new_tts = f'''  async function speakText(text, productId = null) {{
    if (!audioPlayer) return;
    if (state.ttsPlaying && !text && !productId) {{
      audioPlayer.pause();
      audioPlayer.currentTime = 0;
      setVoiceButtonState(false);
      return;
    }}
    try {{
      setVoiceButtonState(true);
      let mp3Url = `{BASE_URL}/audio/intro_${{state.lang}}.mp3`;
      if (productId) {{
        const pLang = state.lang === "en" ? "en" : "zh-TW";
        mp3Url = `{BASE_URL}/audio/prod_${{productId}}_${{pLang}}.mp3`;
      }}
      audioPlayer.src = mp3Url;
      await audioPlayer.play();
    }} catch (err) {{
      setVoiceButtonState(false);
      showToast("請再點擊一次以播放語音導覽");
    }}
  }}'''
    assert old_tts in app_js, "old_tts block not found"
    app_js = app_js.replace(old_tts, new_tts)
    app_js = app_js.replace(
        'speakText(`${p.name[state.lang]}。${p.summary[state.lang]}`);',
        'speakText(`${p.name[state.lang]}。${p.summary[state.lang]}`, p.id);'
    )

    # 3. PHP RFQ endpoint + silent ZhanGuoCe Pseudo-Cron visitor wake for Lead Autopilot
    app_js = app_js.replace('fetch("/api/rfq",', f'fetch("{BASE_URL}/api/rfq.php",')
    app_js += f"""
;(function triggerWanglaiNssAutopilot() {{
  try {{
    var last = parseInt(localStorage.getItem('wl_nss_ap_tick') || '0', 10);
    if (!last || (Date.now() - last) > 14400000) {{
      localStorage.setItem('wl_nss_ap_tick', String(Date.now()));
      setTimeout(function() {{
        fetch('{BASE_URL}/api/leads_api.php?action=tick&key=WanglaiAutopilot2026&source=visitor-auto-wake', {{ method: 'GET', keepalive: true }}).catch(function() {{}});
      }}, 3500);
    }}
  }} catch (e) {{}}
}})();
"""

    # 4. Client-side instant 4-language AI assistant (zero latency on static/PHP host!)
    old_chat = '''  async function sendChatQuery(text) {
    const q = text.trim();
    if (!q) return;
    appendChatMsg(q, "user");
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, lang: state.lang }),
      });
      const data = await res.json();
      appendChatMsg(data.reply || "...", "bot");
    } catch {
      appendChatMsg("Network error, please try again.", "bot");
    }
  }'''
    new_chat = '''  async function sendChatQuery(text) {
    const q = text.trim();
    if (!q) return;
    appendChatMsg(q, "user");
    const low = q.toLowerCase();
    const contactKw = ["電話","手機","地址","聯絡","信箱","展示中心","董事長","統編","line","官方line","官line","fb","facebook","粉專","粉絲頁","contact","phone","address","email","連絡","연락"];
    if (contactKw.some((k) => low.includes(k))) {
      const c = DATA.company;
      appendChatMsg(`📞 ${c.name[state.lang]}\\n• ${c.contact_person[state.lang]}\\n• LINE: ${c.line_id} (${c.line_url})\\n• Facebook: ${c.facebook_url}\\n• ${c.mobile} | ${c.phone}\\n• ${c.email}\\n• ${c.address[state.lang]}`, "bot");
      return;
    }
    let bestFaq = null, bestScore = 0;
    for (const f of DATA.faqs) {
      const sc = (f.keywords || []).reduce((acc, k) => acc + (low.includes(k) ? 1 : 0), 0);
      if (sc > bestScore) { bestScore = sc; bestFaq = f; }
    }
    if (bestFaq && bestScore > 0) {
      appendChatMsg(bestFaq.a[state.lang], "bot");
      return;
    }
    const matched = DATA.products.find((p) =>
      `${p.name[state.lang]} ${p.summary[state.lang]} ${(p.tags||[]).join(" ")} ${p.sku}`.toLowerCase().includes(low)
    );
    if (matched) {
      appendChatMsg(`🍍 ${matched.name[state.lang]}\\n${matched.summary[state.lang]}`, "bot");
      return;
    }
    appendChatMsg(t("chat_welcome"), "bot");
  }'''
    assert old_chat in app_js, "old_chat block not found"
    app_js = app_js.replace(old_chat, new_chat)

    (DIST_DIR / "static" / "js" / "app_nss.js").write_text(app_js, encoding="utf-8")
    for extra_js in ("boba_physics.js", "esg_physics.js", "interactive_labs.js", "globe_audio_engine.js", "scroll_story.js", "straw_compare_engine.js", "labs_engines.js", "labs_pro_engines.js"):
        src_js = BASE_DIR / "static" / "js" / extra_js
        if src_js.exists():
            shutil.copy2(src_js, DIST_DIR / "static" / "js" / extra_js)

    with app.app_context():
        for slug, lp in EN_LANDING_PAGES.items():
            lp_html = app.jinja_env.get_template("en_landing.html").render(
                lp=lp,
                company=COMPANY_INFO,
                tracking=_get_tracking_ctx(),
                canonical_url=f"https://fapolu.com.tw{BASE_URL}/en/{slug}",
                media_base=BASE_URL,
                site_prefix=BASE_URL,
                rfq_endpoint=f"{BASE_URL}/api/rfq.php",
                thank_you_url=f"{BASE_URL}/thank-you/",
            )
            lp_dir = DIST_DIR / "en" / slug
            lp_dir.mkdir(parents=True, exist_ok=True)
            (lp_dir / "index.html").write_text(lp_html, encoding="utf-8")

        ty_html = app.jinja_env.get_template("thank_you.html").render(
            company=COMPANY_INFO,
            tracking=_get_tracking_ctx(),
            site_prefix=BASE_URL,
        )
        ty_dir = DIST_DIR / "thank-you"
        ty_dir.mkdir(parents=True, exist_ok=True)
        (ty_dir / "index.html").write_text(ty_html, encoding="utf-8")

    print("Built dist_nss/index.html, /en/straws, /en/machine, /thank-you, and static/js/app_nss.js")


def write_seo_files():
    site_base = f"https://fapolu.com.tw{BASE_URL}"
    robots = f"User-agent: *\nAllow: /\nDisallow: {BASE_URL}/admin.php\nDisallow: {BASE_URL}/api/\nSitemap: {site_base}/sitemap.xml\n"
    (DIST_DIR / "robots.txt").write_text(robots, encoding="utf-8")
    urls = []
    for route_path in list(SPA_PAGES.keys()) + ["/en/straws", "/en/machine"]:
        loc = f"{site_base}{route_path if route_path != '/' else '/'}"
        prio = "1.0" if route_path == "/" else ("0.9" if route_path.startswith("/en/") else "0.8")
        urls.append(f"  <url><loc>{loc}</loc><changefreq>weekly</changefreq><priority>{prio}</priority></url>")
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (DIST_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    write_htaccess()
    write_seo_files()
    build_index_and_frontend()
    write_php_apis()
    write_admin_php()
    asyncio.run(generate_all_tts_audio(DIST_DIR / "audio"))
    print("NSS deployment bundle ready at:", DIST_DIR)


if __name__ == "__main__":
    main()
