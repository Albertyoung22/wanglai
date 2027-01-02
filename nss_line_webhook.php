<?php
// ====================================================================
//  台灣旺萊生技股份有限公司 (TAIWAN WANG LAI BIOTECH CO., LTD.)
//  Stealth 24/7 Official LINE AI Customer Service Webhook (ZhanGuoCe PHP)
//  Endpoint: https://www.fapolu.com.tw/wanglai/api/line_webhook.php
//  - Hidden from public GET browsing (returns 404 on GET)
//  - Verifies LINE Messaging API HMAC-SHA256 X-Line-Signature
//  - 5-Language Auto-Detection (zh-TW / EN / JA / KO / VI)
//  - Answers 8mm/13mm Glue-Free Paper Straws, 1200W Machine, Guanmiao Noodles,
//    24-Month Fruit Vinegar, 8 Certifications, MOQ & Free Sample Requests
//  - Optional Gemini API smart fallback + Quick Reply buttons + Chat Logs
// ====================================================================
date_default_timezone_set('Asia/Taipei');
error_reporting(0);
ini_set('display_errors', '0');

define('WL_LINE_DATA_DIR', dirname(__DIR__) . '/data');
define('WL_LINE_CFG_FILE', WL_LINE_DATA_DIR . '/line_config.json');
define('WL_LINE_LOG_FILE', WL_LINE_DATA_DIR . '/line_chat_logs.json');
define('WL_LINE_ADMIN_KEY', 'WanglaiRelay2026');

if (!is_dir(WL_LINE_DATA_DIR)) {
    @mkdir(WL_LINE_DATA_DIR, 0755, true);
}

// Stealth mode: return 404 to any casual browser GET request
if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') {
    http_response_code(404);
    exit;
}

$rawBody = file_get_contents('php://input');
if ($rawBody === false) {
    $rawBody = '';
}

function wl_line_load_cfg() {
    $defaults = array(
        'channel_secret'       => '',
        'channel_access_token' => '',
        'gemini_api_key'       => '',
        'enabled'              => true,
    );
    if (file_exists(WL_LINE_CFG_FILE)) {
        $d = json_decode(@file_get_contents(WL_LINE_CFG_FILE), true);
        if (is_array($d)) {
            $defaults = array_merge($defaults, $d);
        }
    }
    return $defaults;
}

function wl_line_save_cfg($cfg) {
    @file_put_contents(WL_LINE_CFG_FILE, json_encode($cfg, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
}

function wl_line_append_log($entry) {
    $logs = array();
    if (file_exists(WL_LINE_LOG_FILE)) {
        $d = json_decode(@file_get_contents(WL_LINE_LOG_FILE), true);
        if (is_array($d)) {
            $logs = $d;
        }
    }
    array_unshift($logs, $entry);
    if (count($logs) > 80) {
        $logs = array_slice($logs, 0, 80);
    }
    @file_put_contents(WL_LINE_LOG_FILE, json_encode($logs, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
}

// --------------------------------------------------------------------
// 1. Authenticated Admin Management Actions (set_config / status / logs)
// --------------------------------------------------------------------
$jsonIn = json_decode($rawBody, true);
if (is_array($jsonIn) && isset($jsonIn['relay_key']) && hash_equals(WL_LINE_ADMIN_KEY, (string)$jsonIn['relay_key'])) {
    header('Content-Type: application/json; charset=utf-8');
    $action = (string)($jsonIn['action'] ?? 'status');
    $cfg = wl_line_load_cfg();

    if ($action === 'set_config') {
        if (isset($jsonIn['channel_secret']) && trim((string)$jsonIn['channel_secret']) !== '' && trim((string)$jsonIn['channel_secret']) !== '********') {
            $cfg['channel_secret'] = trim((string)$jsonIn['channel_secret']);
        }
        if (isset($jsonIn['channel_access_token']) && trim((string)$jsonIn['channel_access_token']) !== '' && trim((string)$jsonIn['channel_access_token']) !== '********') {
            $cfg['channel_access_token'] = trim((string)$jsonIn['channel_access_token']);
        }
        if (array_key_exists('gemini_api_key', $jsonIn) && trim((string)$jsonIn['gemini_api_key']) !== '********') {
            $cfg['gemini_api_key'] = trim((string)$jsonIn['gemini_api_key']);
        }
        if (isset($jsonIn['enabled'])) {
            $cfg['enabled'] = (bool)$jsonIn['enabled'];
        }
        wl_line_save_cfg($cfg);
    }

    $logs = array();
    if (file_exists(WL_LINE_LOG_FILE)) {
        $d = json_decode(@file_get_contents(WL_LINE_LOG_FILE), true);
        if (is_array($d)) {
            $logs = array_slice($d, 0, 25);
        }
    }

    echo json_encode(array(
        'ok'               => true,
        'enabled'          => (bool)$cfg['enabled'],
        'secret_ready'     => !empty($cfg['channel_secret']),
        'token_ready'      => !empty($cfg['channel_access_token']),
        'gemini_ready'     => !empty($cfg['gemini_api_key']),
        'webhook_url'      => 'https://www.fapolu.com.tw/wanglai/api/line_webhook.php',
        'recent_logs'      => $logs,
    ), JSON_UNESCAPED_UNICODE);
    exit;
}

// --------------------------------------------------------------------
// 2. LINE Messaging API Webhook Signature Verification
// --------------------------------------------------------------------
$cfg = wl_line_load_cfg();
$channelSecret = trim((string)$cfg['channel_secret']);
$channelToken  = trim((string)$cfg['channel_access_token']);

$sigHeader = '';
foreach ($_SERVER as $k => $v) {
    if (strtolower($k) === 'http_x_line_signature') {
        $sigHeader = trim((string)$v);
        break;
    }
}

if ($channelSecret !== '') {
    $expectedSig = base64_encode(hash_hmac('sha256', $rawBody, $channelSecret, true));
    if ($sigHeader === '' || !hash_equals($expectedSig, $sigHeader)) {
        http_response_code(403);
        echo 'Invalid signature';
        exit;
    }
} else {
    // Allow LINE Console empty verification ping before secret is configured, reject other unauthenticated traffic
    if (!is_array($jsonIn) || !isset($jsonIn['events']) || !is_array($jsonIn['events'])) {
        http_response_code(404);
        exit;
    }
}

if (!is_array($jsonIn) || !isset($jsonIn['events']) || !is_array($jsonIn['events'])) {
    http_response_code(200);
    echo 'OK';
    exit;
}

// --------------------------------------------------------------------
// 3. Language Detection & 5-Language Wang Lai AI Knowledge Engine
// --------------------------------------------------------------------
function wl_detect_lang($text) {
    if (preg_match('/[\x{3040}-\x{309F}\x{30A0}-\x{30FF}]/u', $text)) return 'ja';
    if (preg_match('/[\x{AC00}-\x{D7AF}]/u', $text)) return 'ko';
    if (preg_match('/[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]/u', $text)) return 'vi';
    if (preg_match('/[\x{4E00}-\x{9FFF}]/u', $text)) return 'zh-TW';
    return 'en';
}

function wl_call_gemini($query, $lang, $apiKey) {
    if ($apiKey === '' || !function_exists('curl_init')) return '';
    $sysPrompt = "你是「台灣旺萊生技股份有限公司（Taiwan Wang Lai Biotech）」官方 LINE (@742mmdwz) 的 24 小時專業 B2B 客服助理「旺萊寶」。\n"
        . "請以簡潔、親切、專業的語氣（不超過 260 字），使用與客戶相同的語言（{$lang}）回答。\n"
        . "【正確產品事實（嚴禁編造）】\n"
        . "1. 無膠專利防水紙吸管：主力規格為 8mm（咖啡/茶飲/果汁/冰沙）與 13mm（珍奶/波霸強化斜口），長度 18cm/21cm，單張原紙熱壓一體成型，0% 化學白膠、0% 塑膠淋膜、0% PFAS，耐泡 8 小時以上不軟化，支援雷射打標 Logo，室溫保存 2 年。勿提 6mm 或 12mm，勿提未經證實的 SGS。\n"
        . "2. 1200W 無膠紙吸管成型機：額定功率僅 1,200W（省電 75%+）、佔地 700×150cm（省 70% 空間）、免膠槽免烘箱、100% 食品級不鏽鋼＋HMI，支援全球整廠輸出與專利授權。\n"
        . "3. 關廟五道日曬養生麵：3Q 彈牙久煮不爛，蕎麥／紅藜／黑芝麻三款口味，全素無防腐劑。\n"
        . "4. 24 個月陶甕純釀六大鮮果果醋：鳳梨、芒果、荔枝、蘋果、柳橙、水梨，0 化學冰醋酸。\n"
        . "5. 國際認證與檢測：OK compost HOME 家庭堆肥、FLUSTIX 減塑、美國 FDA、PEFC 森林、無 PFAS 檢測、ISO22000、HACCP、印尼 MUI 清真。\n"
        . "6. 聯絡方式：官網 https://www.tw0909.com ｜線上詢價 https://wanglai.onrender.com/rfq ｜電話 06-6528528 ｜信箱 tw09090911@gmail.com。";

    $url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=' . urlencode($apiKey);
    $payload = array(
        'system_instruction' => array('parts' => array(array('text' => $sysPrompt))),
        'contents' => array(array('role' => 'user', 'parts' => array(array('text' => $query)))),
        'generationConfig' => array('temperature' => 0.4, 'maxOutputTokens' => 380),
    );
    $ch = curl_init($url);
    curl_setopt_array($ch, array(
        CURLOPT_POST           => true,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER     => array('Content-Type: application/json'),
        CURLOPT_POSTFIELDS     => json_encode($payload, JSON_UNESCAPED_UNICODE),
        CURLOPT_TIMEOUT        => 8,
    ));
    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($code === 200 && $resp) {
        $d = json_decode($resp, true);
        $txt = $d['candidates'][0]['content']['parts'][0]['text'] ?? '';
        return trim((string)$txt);
    }
    return '';
}

function wl_build_ai_reply($query, $cfg) {
    $q = trim((string)$query);
    $ql = mb_strtolower($q, 'UTF-8');
    $lang = wl_detect_lang($q);

    // 1. High-accuracy rule-based answers for core Wang Lai inquiries (instant <10ms!)
    // Machine
    if (preg_match('/(機器|成型機|設備|整廠|1200w|machine|equipment|turnkey|成形機|성형기|máy)/u', $ql)) {
        if ($lang === 'en') {
            return "⚙️ Bossway Patented 1200W Glue-Free Paper Straw Machine:\n"
                . "• Only 1,200W rated power (75%+ energy savings vs. legacy 5000W lines)\n"
                . "• Compact 700 × 150 cm footprint (-70% floor space)\n"
                . "• 0% glue tanks, NO drying oven, 100% food-grade stainless steel + HMI\n"
                . "• Produces rigid 8mm & 13mm single-sheet straws\n\n"
                . "📹 3D Video & Specs: https://wanglai.onrender.com/en/machine\n"
                . "📩 Leave your country & target capacity here, or submit RFQ: https://wanglai.onrender.com/rfq";
        }
        return "⚙️ 台灣旺萊專利【1200W 無膠一體成型紙吸管製造機】：\n"
            . "✅ 額定功率僅 1,200W（比傳統 5000W 省電 75%+）\n"
            . "✅ 佔地僅 700×150 cm（省下 70% 廠房空間）\n"
            . "✅ 免膠水槽、免烘乾爐、100% 食品級不鏽鋼＋HMI 觸控\n"
            . "✅ 支援全球整廠輸出與多國專利授權\n\n"
            . "📹 3D 設備展示：https://wanglai.onrender.com/en/machine\n"
            . "📩 歡迎直接在此留下貴司名稱、聯絡電話與需求產能，專員將儘速聯繫！";
    }

    // Paper Straws
    if (preg_match('/(吸管|珍奶|波霸|耐泡|8mm|13mm|白膠|封膜|straw|boba|ストロー|빨대|ống hút)/u', $ql)) {
        if ($lang === 'en') {
            return "🧋 Wang Lai Patented Glue-Free Paper Straws (8mm / 13mm):\n"
                . "• Stays rigid 8+ hours in iced/hot drinks — never soggy\n"
                . "• 0% chemical glue, 0% plastic lining, 0% PFAS\n"
                . "• 13mm reinforced beveled tip pierces boba sealing film cleanly\n"
                . "• Sizes: 8mm (coffee/tea/smoothie) & 13mm (boba), 18cm/21cm, OEM laser logo\n\n"
                . "🎁 Free Sample & Wholesale Quote: https://wanglai.onrender.com/en/straws";
        }
        return "🧋 台灣旺萊【一體成型無膠專利防水紙吸管】：\n"
            . "✅ 實測耐泡 8 小時以上：從早喝到晚依然挺立不散開\n"
            . "✅ 0% 化學白膠、0% 塑膠淋膜、0% PFAS，完全無紙漿味\n"
            . "✅ 主力規格：8mm（咖啡／手搖茶飲／果汁）、13mm（珍奶強化斜口一戳即破封膜），長度 18cm / 21cm\n"
            . "✅ 支援無油墨雷射雕刻品牌 LOGO\n\n"
            . "🎁 免費樣品實測申請：https://wanglai.onrender.com/rfq\n"
            . "（也可直接在此留下「公司名稱＋收件電話＋需求規格」，我們安排寄樣！）";
    }

    // Guanmiao Noodles
    if (preg_match('/(關廟麵|蕎麥麵|紅藜|黑芝麻|日曬麵|麵|noodle|そば|국수|mì)/u', $ql)) {
        return "🍜 台灣旺萊【3Q 關廟五道日曬養生麵】：\n"
            . "✅ 傳承台南關廟古法「五道陽光自然日曬」，久煮不糊湯、口感 3Q 彈牙\n"
            . "✅ 三大養生口味：黃金蕎麥、台灣紅藜、醇香黑芝麻\n"
            . "✅ 無防腐劑、全素可食，通過 ISO22000 / HACCP 驗證\n"
            . "✅ 支援通路批發、企業團購、餐廳大包裝與禮盒 OEM 客製\n\n"
            . "📦 產品介紹與詢價：https://wanglai.onrender.com/products";
    }

    // Spirits & Liquid Aging
    if (preg_match('/(清酒|威士忌|一起醉|強蒡|酒|醇化|sufi|sake|whisky|spirit|alcohol|酒品)/u', $ql)) {
        return "🍶 台灣旺萊【職人酒品與專利液體醇化科技】：\n"
            . "• 一起醉・台灣 147 香米清酒（15度 / 750ml）：高雄大寮 147 號香米精釀，五段果香層次\n"
            . "• 強蒡威士忌（43度 / 700ml）：台南在地黃金牛蒡精華融合熟成威士忌，溫潤滑順\n"
            . "• Spinning Sufi 專利液體醇化裝置：純物理動能旋轉，數分鐘展現陳年圓潤口感\n\n"
            . "🌐 職人酒品專頁與預約品評：https://wanglai.onrender.com/spirits\n"
            . "🎬 一起醉清酒 20 秒實拍片：https://youtube.com/shorts/sfqb0z2oV0o\n"
            . "🔞 禁止酒駕｜未滿十八歲請勿飲酒";
    }

    // Fruit Vinegar
    if (preg_match('/(果醋|水果醋|醋|鳳梨醋|芒果醋|vinegar|酢|식초|giấm)/u', $ql)) {
        return "🍍 台灣旺萊【24 個月陶甕純釀六大鮮果果醋】：\n"
            . "✅ 嚴選台灣當季鮮果，古法陶甕慢釀熟陳 24 個月\n"
            . "✅ 0% 化學冰醋酸、0% 人工香精，溫潤回甘不嗆喉\n"
            . "✅ 六大經典鮮果：金鑽鳳梨、愛文芒果、玉荷包荔枝、富士蘋果、香甜柳橙、清潤水梨\n"
            . "✅ 適用通路批發、星級飯店迎賓飲、企業節慶禮盒與 OEM 貼牌\n\n"
            . "📦 查看詳情與索取試飲：https://wanglai.onrender.com/products";
    }

    // Certifications
    if (preg_match('/(認證|證書|堆肥|pfas|fda|halal|清真|iso|haccp|flustix|cert|認証|인증|chứng nhận)/u', $ql)) {
        if ($lang === 'en') {
            return "🏅 Wang Lai 8 International Certifications & Verifications:\n"
                . "• EU TÜV OK compost HOME (100% home compostable)\n"
                . "• FLUSTIX Plastic-Reduced & US FDA food-contact\n"
                . "• PEFC sustainable forest & PFAS-Free Lab Test\n"
                . "• ISO 22000, HACCP & Indonesia MUI Halal\n\n"
                . "📄 View certificates: https://wanglai.onrender.com/certifications";
        }
        return "🏅 台灣旺萊完整【八大國際認證與安全檢測】：\n"
            . "• 歐盟 TÜV OK compost HOME 家庭堆肥認證\n"
            . "• FLUSTIX 減塑認證 & 美國 FDA 食品接觸認證\n"
            . "• PEFC 永續森林 & 無 PFAS 氟化物安全檢測\n"
            . "• ISO 22000、HACCP 與印尼 MUI 清真認證\n\n"
            . "📄 線上檢視證書正本：https://wanglai.onrender.com/certifications";
    }

    // Price / Sample / MOQ / Contact
    if (preg_match('/(報價|價格|多少錢|樣品|試用|試喝|試吃|moq|客製|聯絡|電話|地址|quote|price|sample|contact|見積|가격|báo giá)/u', $ql)) {
        if ($lang === 'en') {
            return "📩 Free Sample & Wholesale Quotation:\n"
                . "Please reply with your:\n"
                . "1. Company name & country\n"
                . "2. Product of interest (8mm/13mm straws, 1200W machine, noodles, or fruit vinegar)\n"
                . "3. Estimated quantity & email\n\n"
                . "🌐 Online RFQ & ESG Calculator: https://wanglai.onrender.com/rfq\n"
                . "📞 Tel: +886-6-6528528 ｜ Email: tw09090911@gmail.com";
        }
        return "📩 免費樣品申請與專案報價：\n"
            . "您可以直接在此回覆：\n"
            . "1️⃣ 公司／店家名稱與聯絡人\n"
            . "2️⃣ 想了解品項（8/13mm 紙吸管、1200W 成型機、關廟日曬麵或純釀果醋）\n"
            . "3️⃣ 預估採購數量與聯絡電話\n\n"
            . "🧮 線上即時試算與詢價：https://wanglai.onrender.com/rfq\n"
            . "📞 專線：06-6528528 ｜ 信箱：tw09090911@gmail.com";
    }

    // 2. Optional Gemini AI smart answer for complex / open-ended questions
    $geminiKey = trim((string)($cfg['gemini_api_key'] ?? ''));
    if ($geminiKey !== '') {
        $aiTxt = wl_call_gemini($q, $lang, $geminiKey);
        if ($aiTxt !== '') {
            return $aiTxt;
        }
    }

    // 3. Friendly default welcome / menu
    if ($lang === 'en') {
        return "🍍 Hello! Welcome to Taiwan Wang Lai Biotech Co., Ltd.\n"
            . "I'm your 24/7 AI assistant. Tap a button below or ask me about:\n"
            . "• 8mm / 13mm Glue-Free Paper Straws (8h+ rigid)\n"
            . "• 1200W Patented Paper Straw Machine\n"
            . "• Guanmiao Sun-Dried Noodles & 24-Month Fruit Vinegar\n"
            . "• Certifications & Free Sample Request\n\n"
            . "🌐 Website: https://www.tw0909.com";
    }
    return "🍍 您好！歡迎來到【台灣旺萊生技】官方 LINE，我是 24 小時 AI 客服「旺萊寶」～\n"
        . "您可以直接點選下方按鈕，或輸入想詢問的項目：\n"
        . "🧋 8mm / 13mm 無膠專利防水紙吸管（耐泡 8 小時）\n"
        . "⚙️ 1200W 無膠紙吸管高速成型機（整廠輸出）\n"
        . "🍜 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻）\n"
        . "🍍 24 個月陶甕純釀六大鮮果果醋\n"
        . "📩 免費樣品申請與 B2B 專案報價\n\n"
        . "🌐 官網總覽：https://www.tw0909.com";
}

function wl_build_quick_reply($lang) {
    if ($lang === 'en') {
        $items = array(
            array('🧋 8/13mm Straws', 'Tell me about 8mm and 13mm glue-free paper straws'),
            array('⚙️ 1200W Machine', 'Tell me about the 1200W paper straw machine'),
            array('🏅 Certifications', 'What certifications do you have?'),
            array('📩 Free Sample', 'How can I request free samples and a quote?'),
        );
    } else {
        $items = array(
            array('🧋 8/13mm紙吸管', '請問 8mm 與 13mm 無膠紙吸管規格與特色？'),
            array('⚙️ 1200W成型機', '請問 1200W 無膠紙吸管成型機介紹？'),
            array('🍜 關廟日曬麵', '請問關廟日曬養生麵口味與批發？'),
            array('🍍 純釀鮮果醋', '請問 24 個月純釀鮮果果醋介紹？'),
            array('🏅 八大國際認證', '請問旺萊有哪些國際認證？'),
            array('📩 免費索樣報價', '我想申請免費樣品與專案報價'),
        );
    }
    $qrItems = array();
    foreach ($items as $it) {
        $qrItems[] = array(
            'type'   => 'action',
            'action' => array(
                'type'  => 'message',
                'label' => $it[0],
                'text'  => $it[1],
            ),
        );
    }
    return array('items' => $qrItems);
}

function wl_line_reply($replyToken, $text, $lang, $accessToken) {
    if ($accessToken === '' || $replyToken === '' || !function_exists('curl_init')) return false;
    $payload = array(
        'replyToken' => $replyToken,
        'messages'   => array(
            array(
                'type'       => 'text',
                'text'       => $text,
                'quickReply' => wl_build_quick_reply($lang),
            ),
        ),
    );
    $ch = curl_init('https://api.line.me/v2/bot/message/reply');
    curl_setopt_array($ch, array(
        CURLOPT_POST           => true,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER     => array(
            'Content-Type: application/json',
            'Authorization: Bearer ' . $accessToken,
        ),
        CURLOPT_POSTFIELDS     => json_encode($payload, JSON_UNESCAPED_UNICODE),
        CURLOPT_TIMEOUT        => 8,
    ));
    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    return ($code >= 200 && $code < 300);
}

// --------------------------------------------------------------------
// 4. Process Incoming LINE Events
// --------------------------------------------------------------------
if (!empty($cfg['enabled'])) {
    foreach ($jsonIn['events'] as $ev) {
        $type = $ev['type'] ?? '';
        $replyToken = $ev['replyToken'] ?? '';
        $userId = $ev['source']['userId'] ?? 'unknown';

        if ($type === 'follow' && $replyToken !== '') {
            $welcome = "🍍 感謝加入【台灣旺萊生技】官方 LINE (@742mmdwz)！\n\n"
                . "我是 24 小時 AI 客服「旺萊寶」，歡迎點擊下方快速按鈕或直接留言詢問：\n"
                . "• 🧋 8mm / 13mm 無膠防水紙吸管（實測耐泡 8 小時）\n"
                . "• ⚙️ 1200W 無膠紙吸管高速成型機\n"
                . "• 🍜 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻）\n"
                . "• 🍍 24 個月陶甕純釀六大鮮果果醋\n\n"
                . "如需免費樣品實測或專人報價，直接留下聯絡方式即可喔！";
            wl_line_reply($replyToken, $welcome, 'zh-TW', $channelToken);
            wl_line_append_log(array(
                'ts'     => date('Y-m-d H:i:s'),
                'type'   => 'follow',
                'user'   => substr($userId, 0, 10) . '...',
                'query'  => '(新加入好友)',
                'reply'  => '(已發送歡迎選單)',
            ));
        } elseif ($type === 'message' && ($ev['message']['type'] ?? '') === 'text' && $replyToken !== '') {
            $userText = trim((string)($ev['message']['text'] ?? ''));
            if ($userText === '') continue;
            $lang = wl_detect_lang($userText);
            $replyText = wl_build_ai_reply($userText, $cfg);
            wl_line_reply($replyToken, $replyText, $lang, $channelToken);
            wl_line_append_log(array(
                'ts'     => date('Y-m-d H:i:s'),
                'type'   => 'message',
                'lang'   => $lang,
                'user'   => substr($userId, 0, 10) . '...',
                'query'  => mb_substr($userText, 0, 80, 'UTF-8'),
                'reply'  => mb_substr($replyText, 0, 90, 'UTF-8'),
            ));
        }
    }
}

http_response_code(200);
echo 'OK';
