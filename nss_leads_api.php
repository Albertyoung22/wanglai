<?php
// ====================================================================
//  台灣旺萊生技股份有限公司 (TAIWAN WANG LAI BIOTECH CO., LTD.)
//  PHP 獨立架構：全面自動化客群獵線與推展巡航 API
//  支援：定時排程 / 訪客背景自動巡航 / Admin CRM 即時操作 / SMTP 寄信 / CSV 匯出
// ====================================================================
date_default_timezone_set('Asia/Taipei');
error_reporting(0);
ini_set('display_errors', '0');

require_once __DIR__ . '/_common.php';

define('WL_LEADS_FILE', WL_DATA_DIR . '/b2b_leads.json');
define('WL_AP_LOG_FILE', WL_DATA_DIR . '/autopilot_logs.json');
define('WL_AP_STATE_FILE', WL_DATA_DIR . '/autopilot_state.json');
define('WL_AP_KEY', 'WanglaiAutopilot2026');

$WL_INDUSTRIES = array(
    'bubble_tea'      => '🧋 連鎖手搖飲總部',
    'hotel_fnb'       => '🏨 五星飯店與餐飲集團',
    'cafe_bakery'     => '☕ 連鎖咖啡與烘焙',
    'airline_transit' => '✈️ 航空空廚與交通餐飲',
    'packaging_dist'  => '📦 環保包材與通路經銷',
    'machinery_oem'   => '⚙️ 海外紙吸管設備／OEM 廠',
);

$WL_PROSPECT_POOL = array(
    array('company_name' => '迷客夏國際股份有限公司 (Milksha)', 'industry_key' => 'bubble_tea', 'region' => '台南／全台', 'website' => 'https://www.milksha.com', 'contact_email' => 'service@milksha.com', 'contact_phone' => '06-205-8886', 'pain_point' => '門市大量珍奶與鮮奶飲品，一般紙吸管泡久易軟化、無法順利戳破封膜，且需兼顧 ESG 品牌形象。', 'recommended_product' => '13mm 珍奶專用無膠防水紙吸管（8h 耐泡＋精準穿刺封膜＋雷射雕刻 LOGO）'),
    array('company_name' => '可不可熟成紅茶 (KEBUKE)', 'industry_key' => 'bubble_tea', 'region' => '台中／全台', 'website' => 'https://www.kebuke.com', 'contact_email' => 'service@kebuke.com', 'contact_phone' => '04-2326-0800', 'pain_point' => '高質感連鎖茶飲品牌，重視杯身與吸管視覺一致性，需要無膠無異味且可客製雷射雕字的環保吸管。', 'recommended_product' => '8mm / 13mm 無膠防水紙吸管（雷射客製品牌字樣）'),
    array('company_name' => '麻古茶坊 (MACU TEA)', 'industry_key' => 'bubble_tea', 'region' => '高雄／全台', 'website' => 'https://www.macutea.com.tw', 'contact_email' => 'service@macutea.com.tw', 'contact_phone' => '0800-525-520', 'pain_point' => '果粒茶與芝芝系列飲品需大口徑粗吸管，傳統紙吸管遇冰沙與果汁易分層爛掉。', 'recommended_product' => '13mm 無膠防水粗紙吸管（高挺度耐冰沙、8 小時不散開）'),
    array('company_name' => '大苑子開發股份有限公司 (DaYungs)', 'industry_key' => 'bubble_tea', 'region' => '彰化／全台', 'website' => 'https://www.dayungs.com', 'contact_email' => 'service@dayungs.com.tw', 'contact_phone' => '04-836-6289', 'pain_point' => '主打鮮果永續與環保理念，需 100% 無化學膠水、可家庭堆肥的食品級紙吸管強化 ESG 訴求。', 'recommended_product' => '8mm / 13mm 100% 無膠可家庭堆肥防水紙吸管'),
    array('company_name' => '珍煮丹 (TRUEDAN)', 'industry_key' => 'bubble_tea', 'region' => '台北／全台及海外', 'website' => 'https://www.truedan.com.tw', 'contact_email' => 'service@truedan.com.tw', 'contact_phone' => '02-2793-0835', 'pain_point' => '黑糖珍珠鮮奶為核心商品，海外分店面臨嚴格限塑法規，需出口認證無膠吸管。', 'recommended_product' => '13mm 外銷級無膠防水珍奶紙吸管（符合歐美日減塑／家庭堆肥規範）'),
    array('company_name' => '茶湯會股份有限公司 (TP TEA)', 'industry_key' => 'bubble_tea', 'region' => '台中／全台及海外', 'website' => 'https://tw.tp-tea.com', 'contact_email' => 'service@tp-tea.com', 'contact_phone' => '04-2236-8585', 'pain_point' => '春水堂體系連鎖茶飲，海內外門市對食品接觸包材安全標準極高，忌諱傳統膠水紙吸管異味。', 'recommended_product' => '8mm / 13mm 零化學膠水防水紙吸管（無紙味、耐冷熱飲）'),
    array('company_name' => '路易莎職人咖啡股份有限公司 (Louisa Coffee)', 'industry_key' => 'cafe_bakery', 'region' => '新北／全台', 'website' => 'https://www.louisacoffee.co', 'contact_email' => 'service@louisacoffee.co', 'contact_phone' => '02-2999-3306', 'pain_point' => '全台逾 500 家門市日耗巨量冷飲吸管，需穩定大宗供貨、耐長時間飲用不軟爛的環保紙吸管。', 'recommended_product' => '8mm 連鎖咖啡專用無膠防水紙吸管（耐泡 8 小時、大宗專案報價）'),
    array('company_name' => '咖碼股份有限公司 (cama café)', 'industry_key' => 'cafe_bakery', 'region' => '台北／全台', 'website' => 'https://www.camacafe.com', 'contact_email' => 'service@camacafe.com', 'contact_phone' => '02-2755-0069', 'pain_point' => '精品咖啡客群對飲用口感敏感，傳統紙吸管容易影響咖啡香氣並軟化脫膠。', 'recommended_product' => '8mm 零膠水無異味防水紙吸管（不干擾咖啡風味）'),
    array('company_name' => '美食達人股份有限公司 (85度C)', 'industry_key' => 'cafe_bakery', 'region' => '台中／全球門市', 'website' => 'https://www.85cafe.com', 'contact_email' => 'service@85cafe.com', 'contact_phone' => '04-2358-5358', 'pain_point' => '台灣、美國與澳洲皆有龐大門市，需符合跨國減塑法規且成本可控的高良率環保吸管供應商。', 'recommended_product' => '8mm / 13mm 國際認證無膠防水紙吸管（支援整櫃出口）'),
    array('company_name' => '晶華國際酒店股份有限公司 (Regent Taipei)', 'industry_key' => 'hotel_fnb', 'region' => '台北／全台', 'website' => 'https://www.regenttaiwan.com', 'contact_email' => 'rsvn@regenttaipei.com', 'contact_phone' => '02-2523-8000', 'pain_point' => '五星級飯店酒吧與自助餐廳全面落實綠色旅宿，需要高質感、泡在調酒與果汁中不軟爛的奢華紙吸管。', 'recommended_product' => '8mm 五星飯店專用無膠防水紙吸管（可雷射客製飯店 LOGO）'),
    array('company_name' => '王品餐飲股份有限公司 (Wowprime)', 'industry_key' => 'hotel_fnb', 'region' => '台中／全台', 'website' => 'https://www.wowprime.com', 'contact_email' => 'service@wowprime.com', 'contact_phone' => '0800-071-198', 'pain_point' => '旗下逾 20 個餐飲品牌納入上市集團 ESG 減塑指標，需具完整檢驗報告且顧客體驗佳的無膠紙吸管。', 'recommended_product' => '8mm / 13mm 無膠防水紙吸管（附食品級檢驗與FLUSTIX 減塑與堆肥資料）'),
    array('company_name' => '漢來美食股份有限公司 (Hi-Lai Foods)', 'industry_key' => 'hotel_fnb', 'region' => '高雄／全台', 'website' => 'https://www.hilai-foods.com', 'contact_email' => 'service@hilai-foods.com', 'contact_phone' => '07-213-5799', 'pain_point' => '漢來海港與宴會廳飲品用量大，重視南部在地穩定交貨與無化學膠水食安標準。', 'recommended_product' => '8mm 無膠防水紙吸管（台南佳里原廠直供、快速配送）'),
    array('company_name' => '老爺酒店集團 (Hotel Royal Group)', 'industry_key' => 'hotel_fnb', 'region' => '台北／全台', 'website' => 'https://www.hotelroyal.com.tw', 'contact_email' => 'service@hotelroyal.com.tw', 'contact_phone' => '02-2542-3266', 'pain_point' => '積極推動永續旅遊與零塑旅宿，需要可自然家庭堆肥、零塑膠塗層的頂級紙吸管。', 'recommended_product' => '8mm 可家庭堆肥無膠防水紙吸管（支援品牌雷射雕刻）'),
    array('company_name' => '華膳空廚股份有限公司 (China Pacific Catering)', 'industry_key' => 'airline_transit', 'region' => '桃園／航空體系', 'website' => 'https://www.cpcs.com.tw', 'contact_email' => 'service@cpcs.com.tw', 'contact_phone' => '03-354-1000', 'pain_point' => '國際航線機上餐飲須同時符合歐盟 SUPD 與台灣減塑規範，要求極高食安與無膠認證。', 'recommended_product' => '8mm 航空餐飲級無膠防水紙吸管（單支獨立紙包可客製）'),
    array('company_name' => '長榮空廚股份有限公司 (EVA Sky Catering)', 'industry_key' => 'airline_transit', 'region' => '桃園／航空體系', 'website' => 'https://www.egsc.com.tw', 'contact_email' => 'service@egsc.com.tw', 'contact_phone' => '03-351-6888', 'pain_point' => '長程航班飲品服務需長時間維持吸管挺度且無化學黏著劑溶出疑慮。', 'recommended_product' => '8mm 零膠水耐泡紙吸管（食品接觸安全＋ESG 碳足跡優勢）'),
    array('company_name' => '台灣環保餐飲包材通路聯盟 (Eco Pack Taiwan)', 'industry_key' => 'packaging_dist', 'region' => '新北／全台批發', 'website' => 'https://www.tw0909.com/products', 'contact_email' => 'sales@ecopack-demo.tw', 'contact_phone' => '02-2299-1688', 'pain_point' => '下游客戶普遍抱怨傳統紙吸管 20 分鐘就軟爛，急需具備差異化賣點的「8 小時無膠防水紙吸管」搶市。', 'recommended_product' => '8mm / 13mm 經銷商批發專案（提供測試樣品包與雷射雕字 OEM）'),
    array('company_name' => 'EcoStraw Japan Co., Ltd. (日本環保包材代理)', 'industry_key' => 'machinery_oem', 'region' => '日本／東京', 'website' => 'https://www.tw0909.com/en/machine', 'contact_email' => 'procurement@ecostraw-jp.example', 'contact_phone' => '+81-3-5555-0192', 'pain_point' => '日本餐飲市場對紙吸管品質極度挑剔，尋求零膠水、低耗電（1200W）且高良率的自動化紙吸管成型設備。', 'recommended_product' => '旺萊 1200W 節能無膠紙吸管成型機整廠方案（含技術轉移）'),
    array('company_name' => 'GreenSip Europe GmbH (歐洲減塑餐飲進口商)', 'industry_key' => 'machinery_oem', 'region' => '德國／歐盟', 'website' => 'https://www.tw0909.com/en/straws', 'contact_email' => 'sourcing@greensip-eu.example', 'contact_phone' => '+49-30-5555-0144', 'pain_point' => '歐盟 SUPD 嚴格禁止塑膠與含膠塗層吸管，急需真正無膠、可家庭堆肥且耐泡 8 小時的紙吸管與在地生產設備。', 'recommended_product' => '8mm / 13mm 歐盟合規無膠紙吸管 ＋ 1200W 節能成型機整線輸出'),
    array('company_name' => 'ASEAN BioPack Sdn. Bhd. (馬來西亞包材製造廠)', 'industry_key' => 'machinery_oem', 'region' => '馬來西亞／東南亞', 'website' => 'https://www.tw0909.com/en/machine', 'contact_email' => 'info@aseanbiopack.example', 'contact_phone' => '+60-3-5555-0188', 'pain_point' => '東南亞手搖飲與觀光飯店爆發成長，既有上膠紙吸管機耗電高、清洗膠槽費工且良率不穩。', 'recommended_product' => '旺萊 1200W 無膠高速紙吸管機（省電、免洗膠槽、投資回收快）'),
    array('company_name' => '清心福全企業集團 (Chingshin)', 'industry_key' => 'bubble_tea', 'region' => '台南／全台', 'website' => 'https://www.chingshin.tw', 'contact_email' => 'service@chingshin.tw', 'contact_phone' => '06-291-1188', 'pain_point' => '台南在地最大手搖飲連鎖體系，門市密集度高，重視在地供應商快速補貨與 13mm 穿刺封膜順暢度。', 'recommended_product' => '8mm / 13mm 台南佳里原廠直供無膠防水紙吸管'),
);

function wl_load_json_list($path) {
    if (!file_exists($path)) return array();
    $d = json_decode(@file_get_contents($path), true);
    return is_array($d) ? $d : array();
}

function wl_save_json_list($path, $arr) {
    @file_put_contents($path, json_encode($arr, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
}

function wl_get_ap_config() {
    $s = wl_load_json_list(WL_SETTINGS_FILE);
    $smtp_ready = !empty($s['smtp_enabled']) && !empty($s['smtp_host']) && !empty($s['smtp_username']) && !empty($s['smtp_password']);
    return array(
        'enabled'        => array_key_exists('autopilot_enabled', $s) ? (bool)$s['autopilot_enabled'] : true,
        'auto_email'     => array_key_exists('autopilot_auto_email', $s) ? (bool)$s['autopilot_auto_email'] : true,
        'interval_hours' => max(1, min(24, intval($s['autopilot_interval_hours'] ?? 4))),
        'batch_size'     => max(1, min(10, intval($s['autopilot_batch_size'] ?? 2))),
        'smtp_ready'     => $smtp_ready,
    );
}

function wl_build_outreach_email($lead) {
    $comp = !empty($lead['company_name']) ? $lead['company_name'] : '貴公司';
    $ind  = $lead['industry_key'] ?? 'bubble_tea';
    $pain = !empty($lead['pain_point']) ? $lead['pain_point'] : '一般紙吸管泡久易軟化、無法順利穿刺封膜或有化學膠水異味。';
    $rec  = !empty($lead['recommended_product']) ? $lead['recommended_product'] : '8mm / 13mm 無膠防水紙吸管';

    if ($ind === 'machinery_oem') {
        $subject = "【台灣旺萊生技】零膠水 1200W 節能紙吸管成型機與外銷級無膠吸管合作提案 — 致 {$comp}";
        $hi = "<li><strong>專利零膠水物理成型</strong>：免膠槽清洗、零化學黏著劑溶出，輕鬆通過歐美日食安與堆肥法規。</li>"
            . "<li><strong>1200W 超節能低功耗</strong>：相較傳統熱烘上膠機大幅節省電費與人工維護成本。</li>"
            . "<li><strong>整廠輸出＋樣品實測</strong>：可先寄送 8mm / 13mm 實品吸管進行 8 小時耐泡實測，再安排產線評估。</li>";
    } elseif ($ind === 'bubble_tea') {
        $subject = "【珍奶 8 小時不軟爛】13mm 無膠防水紙吸管免費試用提案 — 致 {$comp} 採購團隊";
        $hi = "<li><strong>耐泡 8 小時依然硬挺</strong>：專為台灣手搖飲、冰沙與珍奶設計，告別傳統紙吸管 20 分鐘就爛掉的客訴。</li>"
            . "<li><strong>13mm 精準斜口穿刺封膜</strong>：高剛性管身，一戳即破封口膜不彎折。</li>"
            . "<li><strong>100% 零化學膠水＋雷射雕字</strong>：無紙味不影響茶香，支援吸管身雷射雕刻品牌 LOGO 提升質感。</li>";
    } else {
        $subject = "【ESG 減塑升級】100% 無膠防水紙吸管（8h 耐泡・可家庭堆肥）免費樣品提案 — 致 {$comp}";
        $hi = "<li><strong>100% 無化學膠水・可家庭堆肥</strong>：真正落實 ESG 減塑餐飲標準，無異味不影響飲品風味。</li>"
            . "<li><strong>8 小時超強耐泡防水</strong>：冷飲、果汁、咖啡、調酒長時間浸泡仍保持挺度不散開。</li>"
            . "<li><strong>8mm / 13mm 全規格＋品牌客製</strong>：台灣台南原廠直供，支援雷射雕刻品牌名稱與穩定排單交貨。</li>";
    }

    $body = '<div style="font-family:\'Microsoft JhengHei\',Arial,sans-serif;max-width:640px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">'
        . '<div style="background:linear-gradient(135deg,#0f4c3a,#15803d);color:#fff;padding:22px 26px;">'
        . '<div style="font-size:12px;letter-spacing:1px;opacity:.88;">TAIWAN WANG LAI BIOTECH CO., LTD.</div>'
        . '<h2 style="margin:6px 0 0;font-size:20px;">台灣旺萊生技 · 零膠水防水紙吸管與節能設備提案</h2></div>'
        . '<div style="padding:24px 26px;background:#ffffff;">'
        . '<p style="margin-top:0;"><strong>' . htmlspecialchars($comp) . ' 採購暨品牌永續團隊 您好：</strong></p>'
        . '<p>我們是深耕台灣台南的 <strong>台灣旺萊生技股份有限公司</strong>。觀察到貴司在飲品與永續包材領域的領導地位，特別針對業界常見痛點：</p>'
        . '<div style="background:#f0fdf4;border-left:4px solid #15803d;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#14532d;">'
        . '<strong>🎯 專案切入點：</strong>' . htmlspecialchars($pain) . '<br/>'
        . '<strong>✨ 建議導入方案：</strong>' . htmlspecialchars($rec) . '</div>'
        . '<p>旺萊獨家研發的<strong>無膠物理防水製程</strong>具備以下三大優勢：</p>'
        . '<ul style="padding-left:20px;margin:10px 0 16px;">' . $hi . '</ul>'
        . '<p>我們非常樂意<strong>免費寄送 8mm / 13mm 實體樣品組</strong>供貴司團隊進行 8 小時浸泡與穿刺封膜實測，歡迎直接回覆本信或線上觀看實測實驗室：</p>'
        . '<p style="margin:18px 0;"><a href="https://www.tw0909.com/labs" style="display:inline-block;background:#15803d;color:#fff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;">🧪 觀看 8 小時耐泡與穿刺實測 →</a></p>'
        . '<hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />'
        . '<p style="font-size:13px;color:#475569;margin:0;"><strong>台灣旺萊生技股份有限公司</strong><br/>'
        . '聯絡人：董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>'
        . '地址：台南市佳里區六安里佳北路161號5F｜官網：<a href="https://www.tw0909.com" style="color:#15803d;">www.tw0909.com</a></p>'
        . '</div></div>';

    return array('subject' => $subject, 'body_html' => $body);
}

function wl_send_nss_html_mail($to, $subject, $body_html) {
    $s = wl_load_json_list(WL_SETTINGS_FILE);
    if (empty($s['smtp_enabled']) || empty($s['smtp_host']) || empty($s['smtp_username']) || empty($s['smtp_password'])) {
        return array('ok' => false, 'error' => '請先至後台「⚙️ 郵件通知設定」填寫旺萊專屬 SMTP 信箱（例如 Gmail 或 @tw0909.com），確保寄件者完全為台灣旺萊生技');
    }
    $host = trim((string)$s['smtp_host']);
    $port = intval($s['smtp_port'] ?? 587);
    $user = trim((string)$s['smtp_username']);
    $pass = trim((string)$s['smtp_password']);
    $use_tls = array_key_exists('smtp_use_tls', $s) ? (bool)$s['smtp_use_tls'] : true;
    $from_email = !empty($s['smtp_from_email']) ? trim((string)$s['smtp_from_email']) : $user;
    $from_name = !empty($s['smtp_from_name']) ? trim((string)$s['smtp_from_name']) : '台灣旺萊生技股份有限公司';

    $target = ($port === 465 && !$use_tls) ? ("ssl://{$host}:{$port}") : ("tcp://{$host}:{$port}");
    $ctx = stream_context_create(array('ssl' => array('verify_peer' => false, 'verify_peer_name' => false)));
    $sock = @stream_socket_client($target, $errno, $errstr, 15, STREAM_CLIENT_CONNECT, $ctx);
    if (!$sock) {
        return array('ok' => false, 'error' => "SMTP 連線失敗：{$errstr}");
    }
    stream_set_timeout($sock, 15);
    $read_resp = function($fp) {
        $out = '';
        while ($l = fgets($fp, 512)) {
            $out .= $l;
            if (strlen($l) >= 4 && $l[3] === ' ') break;
        }
        return $out;
    };
    $read_resp($sock);
    fputs($sock, "EHLO tw0909.com\r\n");
    $read_resp($sock);

    if ($use_tls && $port !== 465) {
        fputs($sock, "STARTTLS\r\n");
        $tls_r = $read_resp($sock);
        if (substr($tls_r, 0, 3) === '220') {
            @stream_socket_enable_crypto($sock, true, STREAM_CRYPTO_METHOD_TLS_CLIENT);
            fputs($sock, "EHLO tw0909.com\r\n");
            $read_resp($sock);
        }
    }

    fputs($sock, "AUTH LOGIN\r\n"); $read_resp($sock);
    fputs($sock, base64_encode($user) . "\r\n"); $read_resp($sock);
    fputs($sock, base64_encode($pass) . "\r\n");
    $auth_res = $read_resp($sock);
    if (substr($auth_res, 0, 3) !== '235') {
        fclose($sock);
        return array('ok' => false, 'error' => 'SMTP 帳號密碼驗證失敗，請檢查應用程式密碼');
    }

    fputs($sock, "MAIL FROM:<{$from_email}>\r\n"); $read_resp($sock);
    fputs($sock, "RCPT TO:<{$to}>\r\n"); $read_resp($sock);
    fputs($sock, "DATA\r\n"); $read_resp($sock);

    $hdr = "From: =?UTF-8?B?" . base64_encode($from_name) . "?= <{$from_email}>\r\n"
         . "Reply-To: {$from_email}\r\n"
         . "To: {$to}\r\n"
         . "Subject: =?UTF-8?B?" . base64_encode($subject) . "?=\r\n"
         . "MIME-Version: 1.0\r\n"
         . "Content-Type: text/html; charset=UTF-8\r\n"
         . "Date: " . date('r') . "\r\n";
    fputs($sock, $hdr . "\r\n" . $body_html . "\r\n.\r\n");
    $res = $read_resp($sock);
    fputs($sock, "QUIT\r\n");
    fclose($sock);
    if (substr($res, 0, 3) === '250') {
        return array('ok' => true);
    }
    return array('ok' => false, 'error' => 'SMTP 寄送未完成，請稍後再試');
}

function wl_append_ap_log($source, $disc, $emailed, $summary) {
    $logs = wl_load_json_list(WL_AP_LOG_FILE);
    array_unshift($logs, array(
        'run_at'           => date('Y-m-d H:i:s'),
        'trigger_source'   => $source,
        'discovered_count' => $disc,
        'emailed_count'    => $emailed,
        'summary'          => $summary,
    ));
    if (count($logs) > 50) $logs = array_slice($logs, 0, 50);
    wl_save_json_list(WL_AP_LOG_FILE, $logs);
}

function wl_add_lead_record($data, &$leads) {
    global $WL_INDUSTRIES;
    $comp = trim((string)($data['company_name'] ?? ''));
    if ($comp === '') return null;
    $ind_key = trim((string)($data['industry_key'] ?? 'bubble_tea'));
    if (!isset($WL_INDUSTRIES[$ind_key])) $ind_key = 'bubble_tea';
    $max_id = 0;
    foreach ($leads as $x) { if (intval($x['id'] ?? 0) > $max_id) $max_id = intval($x['id']); }
    $draft = wl_build_outreach_email($data);
    $now = date('Y-m-d H:i:s');
    $rec = array(
        'id'                  => $max_id + 1,
        'lead_code'           => 'WL-LEAD-' . date('YmdHis') . '-' . sprintf('%03d', ($max_id + 1) % 1000),
        'company_name'        => $comp,
        'industry_key'        => $ind_key,
        'industry_name'       => $WL_INDUSTRIES[$ind_key],
        'region'              => trim((string)($data['region'] ?? '')),
        'website'             => trim((string)($data['website'] ?? '')),
        'contact_email'       => trim((string)($data['contact_email'] ?? '')),
        'contact_phone'       => trim((string)($data['contact_phone'] ?? '')),
        'pain_point'          => trim((string)($data['pain_point'] ?? '')),
        'recommended_product' => trim((string)($data['recommended_product'] ?? '8mm / 13mm 無膠防水紙吸管')),
        'email_subject'       => trim((string)($data['email_subject'] ?? $draft['subject'])),
        'email_body_html'     => trim((string)($data['email_body_html'] ?? $draft['body_html'])),
        'status'              => 'discovered',
        'outreach_count'      => 0,
        'last_outreach_at'    => '',
        'notes'               => trim((string)($data['notes'] ?? '')),
        'created_at'          => $now,
        'updated_at'          => $now,
    );
    array_unshift($leads, $rec);
    return $rec;
}

function wl_run_autopilot_cycle($source = 'manual-admin', $batch_override = null, $auto_email_override = null) {
    global $WL_PROSPECT_POOL;
    $cfg = wl_get_ap_config();
    $batch = ($batch_override !== null) ? max(1, intval($batch_override)) : $cfg['batch_size'];
    $do_email = ($auto_email_override !== null) ? (bool)$auto_email_override : $cfg['auto_email'];

    $leads = wl_load_json_list(WL_LEADS_FILE);
    $existing = array();
    foreach ($leads as $l) $existing[$l['company_name'] ?? ''] = true;

    $picked = array();
    foreach ($WL_PROSPECT_POOL as $p) {
        if (!isset($existing[$p['company_name']])) {
            $picked[] = $p;
            if (count($picked) >= $batch) break;
        }
    }

    $discovered = array();
    $emailed = 0;
    foreach ($picked as $p) {
        $rec = wl_add_lead_record($p, $leads);
        if ($rec) {
            $discovered[] = $rec;
            if ($do_email && !empty($rec['contact_email']) && strpos($rec['contact_email'], '.example') === false && strpos($rec['contact_email'], '-demo.') === false) {
                $mr = wl_send_nss_html_mail($rec['contact_email'], $rec['email_subject'], $rec['email_body_html']);
                if (!empty($mr['ok'])) {
                    $emailed++;
                    $leads[0]['status'] = 'contacted';
                    $leads[0]['outreach_count'] = 1;
                    $leads[0]['last_outreach_at'] = date('Y-m-d H:i:s');
                }
            }
        }
    }
    // If pool already fully discovered and auto_email is on, auto-send up to $batch pending leads
    if (count($discovered) === 0 && $do_email && !empty($cfg['smtp_ready'])) {
        $sent_existing = 0;
        for ($i = count($leads) - 1; $i >= 0; $i--) {
            if ($sent_existing >= $batch) break;
            if (($leads[$i]['status'] ?? '') !== 'discovered' || intval($leads[$i]['outreach_count'] ?? 0) > 0) continue;
            $em = trim((string)($leads[$i]['contact_email'] ?? ''));
            if ($em === '' || strpos($em, '@') === false || strpos($em, '.example') !== false || strpos($em, '-demo.') !== false) continue;
            $mr = wl_send_nss_html_mail($em, $leads[$i]['email_subject'], $leads[$i]['email_body_html']);
            if (!empty($mr['ok'])) {
                $emailed++;
                $sent_existing++;
                $leads[$i]['status'] = 'contacted';
                $leads[$i]['outreach_count'] = 1;
                $leads[$i]['last_outreach_at'] = date('Y-m-d H:i:s');
                $leads[$i]['updated_at'] = date('Y-m-d H:i:s');
            }
        }
    }
    wl_save_json_list(WL_LEADS_FILE, $leads);

    if (count($discovered) > 0) {
        $names = array();
        foreach ($discovered as $d) $names[] = explode(' (', $d['company_name'])[0];
        $summary = '自動巡航完成：新獵獲 ' . count($discovered) . ' 家目標企業（' . implode('、', $names) . '）';
        if ($emailed > 0) $summary .= "，自動寄出 {$emailed} 封開發信";
    } elseif ($emailed > 0) {
        $summary = "自動巡航推展完成：已自動寄出 {$emailed} 封待發開發信";
    } else {
        $summary = '自動巡航檢查完成：內建 20 家精選目標企業皆已全數建檔（可手動新增更多企業）';
    }

    wl_append_ap_log($source, count($discovered), $emailed, $summary);
    wl_save_json_list(WL_AP_STATE_FILE, array('last_tick_ts' => time(), 'last_tick_at' => date('Y-m-d H:i:s')));

    return array(
        'ok'               => true,
        'run_at'           => date('Y-m-d H:i:s'),
        'discovered_count' => count($discovered),
        'emailed_count'    => $emailed,
        'summary'          => $summary,
    );
}

// --------------------------------------------------------------------
// Route Dispatcher
// --------------------------------------------------------------------
$action = trim((string)($_GET['action'] ?? 'list'));

// Public Cron / Visitor Pseudo-Cron Tick (runs on ZhanGuoCe PHP, zero Render needed)
if ($action === 'tick') {
    $is_cli = (php_sapi_name() === 'cli');
    $req_key = trim((string)($_GET['key'] ?? $_POST['key'] ?? ''));
    if (!$is_cli && $req_key !== WL_AP_KEY) {
        wl_json_response(array('ok' => false, 'error' => 'Unauthorized'), 403);
    }
    $cfg = wl_get_ap_config();
    if (!$cfg['enabled']) {
        wl_json_response(array('ok' => true, 'skipped' => true, 'reason' => 'Autopilot paused'));
    }
    $force = !empty($_GET['force']);
    $state = wl_load_json_list(WL_AP_STATE_FILE);
    $last_ts = intval($state['last_tick_ts'] ?? 0);
    $cooldown = max(3600, $cfg['interval_hours'] * 3600);
    $leads = wl_load_json_list(WL_LEADS_FILE);
    if (!$force && count($leads) > 0 && (time() - $last_ts) < $cooldown) {
        wl_json_response(array('ok' => true, 'skipped' => true, 'reason' => 'Cooldown active', 'next_in_sec' => $cooldown - (time() - $last_ts)));
    }
    $src = $is_cli ? 'scheduled-cron' : (!empty($_GET['source']) ? trim((string)$_GET['source']) : 'autopilot-tick');
    $batch = (count($leads) === 0) ? 4 : null;
    wl_json_response(wl_run_autopilot_cycle($src, $batch));
}

// All other actions require Admin login cookie
if (!wl_is_authed()) {
    wl_json_response(array('ok' => false, 'error' => 'Unauthorized'), 401);
}

if ($action === 'export_csv') {
    $leads = wl_load_json_list(WL_LEADS_FILE);
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="wanglai_b2b_leads_' . date('Ymd') . '.csv"');
    echo "\xEF\xBB\xBF";
    $out = fopen('php://output', 'w');
    fputcsv($out, array('編號', '公司名稱', '產業分類', '地區', '狀態', '聯絡信箱', '電話', '官網', '分析痛點', '建議導入產品', '寄信次數', '最近寄信時間', '備註', '建檔時間'));
    foreach ($leads as $r) {
        fputcsv($out, array(
            $r['lead_code'] ?? '', $r['company_name'] ?? '', $r['industry_name'] ?? '',
            $r['region'] ?? '', $r['status'] ?? '', $r['contact_email'] ?? '',
            $r['contact_phone'] ?? '', $r['website'] ?? '', $r['pain_point'] ?? '',
            $r['recommended_product'] ?? '', intval($r['outreach_count'] ?? 0),
            $r['last_outreach_at'] ?? '', $r['notes'] ?? '', $r['created_at'] ?? ''
        ));
    }
    fclose($out);
    exit;
}

$in = json_decode(file_get_contents('php://input'), true);
if (!is_array($in)) $in = array();

if ($action === 'list') {
    $leads = wl_load_json_list(WL_LEADS_FILE);
    // Auto-seed initial 4 leads on first open if enabled and empty
    $cfg = wl_get_ap_config();
    if (count($leads) === 0 && $cfg['enabled']) {
        wl_run_autopilot_cycle('initial-seed', 4, false);
        $leads = wl_load_json_list(WL_LEADS_FILE);
    }
    $logs = wl_load_json_list(WL_AP_LOG_FILE);

    $kpi = array('total' => count($leads), 'discovered' => 0, 'contacted' => 0, 'replied' => 0, 'won' => 0, 'total_emails_sent' => 0);
    foreach ($leads as $r) {
        $st = $r['status'] ?? 'discovered';
        if (isset($kpi[$st])) $kpi[$st]++;
        $kpi['total_emails_sent'] += intval($r['outreach_count'] ?? 0);
    }

    $st_f  = trim((string)($_GET['status'] ?? 'all'));
    $ind_f = trim((string)($_GET['industry'] ?? 'all'));
    $q_f   = mb_strtolower(trim((string)($_GET['q'] ?? '')), 'UTF-8');
    $filtered = array();
    foreach ($leads as $r) {
        if ($st_f !== 'all' && ($r['status'] ?? '') !== $st_f) continue;
        if ($ind_f !== 'all' && ($r['industry_key'] ?? '') !== $ind_f) continue;
        if ($q_f !== '') {
            $hay = mb_strtolower(($r['company_name'] ?? '') . ' ' . ($r['contact_email'] ?? '') . ' ' . ($r['region'] ?? '') . ' ' . ($r['pain_point'] ?? '') . ' ' . ($r['recommended_product'] ?? ''), 'UTF-8');
            if (mb_strpos($hay, $q_f) === false) continue;
        }
        $filtered[] = $r;
    }
    wl_json_response(array('ok' => true, 'kpi' => $kpi, 'config' => $cfg, 'industries' => $WL_INDUSTRIES, 'items' => $filtered, 'logs' => $logs));
}

if ($action === 'add') {
    $leads = wl_load_json_list(WL_LEADS_FILE);
    $rec = wl_add_lead_record($in, $leads);
    if (!$rec) wl_json_response(array('ok' => false, 'error' => '公司名稱為必填'), 400);
    wl_save_json_list(WL_LEADS_FILE, $leads);
    wl_json_response(array('ok' => true, 'lead' => $rec));
}

if ($action === 'update') {
    $id = intval($in['id'] ?? $_GET['id'] ?? 0);
    $leads = wl_load_json_list(WL_LEADS_FILE);
    $found = null;
    foreach ($leads as $idx => $r) {
        if (intval($r['id'] ?? 0) === $id) {
            foreach (array('status', 'notes', 'contact_email', 'contact_phone', 'email_subject', 'email_body_html') as $k) {
                if (array_key_exists($k, $in)) $leads[$idx][$k] = (string)$in[$k];
            }
            $leads[$idx]['updated_at'] = date('Y-m-d H:i:s');
            $found = $leads[$idx];
            break;
        }
    }
    if (!$found) wl_json_response(array('ok' => false, 'error' => 'Not found'), 404);
    wl_save_json_list(WL_LEADS_FILE, $leads);
    wl_json_response(array('ok' => true, 'lead' => $found));
}

if ($action === 'delete') {
    $id = intval($in['id'] ?? $_GET['id'] ?? 0);
    $leads = wl_load_json_list(WL_LEADS_FILE);
    $next = array();
    foreach ($leads as $r) { if (intval($r['id'] ?? 0) !== $id) $next[] = $r; }
    wl_save_json_list(WL_LEADS_FILE, $next);
    wl_json_response(array('ok' => true));
}

if ($action === 'send_email') {
    $id = intval($in['id'] ?? $_GET['id'] ?? 0);
    $override = trim((string)($in['email'] ?? ''));
    $leads = wl_load_json_list(WL_LEADS_FILE);
    $hit_idx = -1;
    foreach ($leads as $idx => $r) {
        if (intval($r['id'] ?? 0) === $id) { $hit_idx = $idx; break; }
    }
    if ($hit_idx < 0) wl_json_response(array('ok' => false, 'error' => '找不到該筆客戶'), 404);
    $lead = $leads[$hit_idx];
    $to = $override !== '' ? $override : trim((string)($lead['contact_email'] ?? ''));
    if ($to === '' || strpos($to, '@') === false) wl_json_response(array('ok' => false, 'error' => '缺少有效收件 Email'), 400);

    $res = wl_send_nss_html_mail($to, $lead['email_subject'], $lead['email_body_html']);
    if (empty($res['ok'])) wl_json_response($res, 400);

    $now = date('Y-m-d H:i:s');
    if (($leads[$hit_idx]['status'] ?? '') === 'discovered') $leads[$hit_idx]['status'] = 'contacted';
    $leads[$hit_idx]['outreach_count'] = intval($leads[$hit_idx]['outreach_count'] ?? 0) + 1;
    $leads[$hit_idx]['last_outreach_at'] = $now;
    $leads[$hit_idx]['updated_at'] = $now;
    wl_save_json_list(WL_LEADS_FILE, $leads);
    wl_append_ap_log('manual-email', 0, 1, "已寄出專屬開發信至 {$lead['company_name']} ({$to})");
    wl_json_response(array('ok' => true, 'sent_to' => $to, 'sent_at' => $now));
}

if ($action === 'send_all') {
    $cfg = wl_get_ap_config();
    if (empty($cfg['smtp_ready'])) {
        wl_json_response(array('ok' => false, 'error' => '尚未啟用或未填寫完整 SMTP 郵件設定，請先至「⚙️ 郵件通知設定」完成設定。'), 400);
    }
    $include_contacted = !empty($in['include_contacted']);
    $leads = wl_load_json_list(WL_LEADS_FILE);
    $sent = 0; $failed = 0; $skipped = 0; $errors = array();
    $now = date('Y-m-d H:i:s');
    for ($i = count($leads) - 1; $i >= 0; $i--) {
        $is_pending = (($leads[$i]['status'] ?? '') === 'discovered') || (intval($leads[$i]['outreach_count'] ?? 0) === 0);
        if (!$include_contacted && !$is_pending) continue;
        $em = trim((string)($leads[$i]['contact_email'] ?? ''));
        if ($em === '' || strpos($em, '@') === false || strpos($em, '.example') !== false || strpos($em, '-demo.') !== false) {
            $skipped++;
            continue;
        }
        $res = wl_send_nss_html_mail($em, $leads[$i]['email_subject'], $leads[$i]['email_body_html']);
        if (!empty($res['ok'])) {
            $sent++;
            if (($leads[$i]['status'] ?? '') === 'discovered') $leads[$i]['status'] = 'contacted';
            $leads[$i]['outreach_count'] = intval($leads[$i]['outreach_count'] ?? 0) + 1;
            $leads[$i]['last_outreach_at'] = $now;
            $leads[$i]['updated_at'] = $now;
        } else {
            $failed++;
            $errors[] = ($leads[$i]['company_name'] ?? '') . ': ' . ($res['error'] ?? '寄送失敗');
        }
    }
    wl_save_json_list(WL_LEADS_FILE, $leads);
    $summary = "批量一鍵寄信完成：成功寄出 {$sent} 封";
    if ($skipped > 0) $summary .= "、略過範例/無效信箱 {$skipped} 筆";
    if ($failed > 0) $summary .= "、失敗 {$failed} 封";
    wl_append_ap_log('bulk-send-all', 0, $sent, $summary);
    wl_json_response(array('ok' => true, 'sent_count' => $sent, 'failed_count' => $failed, 'skipped_count' => $skipped, 'summary' => $summary, 'errors' => array_slice($errors, 0, 10)));
}

if ($action === 'autopilot_run') {
    $batch = isset($in['batch_size']) ? intval($in['batch_size']) : null;
    $ae    = array_key_exists('auto_email', $in) ? (bool)$in['auto_email'] : null;
    wl_json_response(wl_run_autopilot_cycle('manual-admin', $batch, $ae));
}

if ($action === 'autopilot_config') {
    $s = wl_load_json_list(WL_SETTINGS_FILE);
    if (array_key_exists('enabled', $in)) $s['autopilot_enabled'] = (bool)$in['enabled'];
    if (array_key_exists('auto_email', $in)) $s['autopilot_auto_email'] = (bool)$in['auto_email'];
    if (isset($in['interval_hours'])) $s['autopilot_interval_hours'] = max(1, min(24, intval($in['interval_hours'])));
    if (isset($in['batch_size'])) $s['autopilot_batch_size'] = max(1, min(10, intval($in['batch_size'])));
    wl_save_json_list(WL_SETTINGS_FILE, $s);
    wl_json_response(array('ok' => true, 'config' => wl_get_ap_config()));
}

wl_json_response(array('ok' => false, 'error' => 'Unknown action'), 400);
