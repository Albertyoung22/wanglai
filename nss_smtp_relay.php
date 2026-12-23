<?php
// ====================================================================
//  Authenticated HTTPS-to-SMTP Relay for Wang Lai Biotech
//  Allows Render Free Tier (which blocks outbound ports 25/465/587)
//  to send emails over HTTPS (443) using Wang Lai's OWN SMTP account.
// ====================================================================
date_default_timezone_set('Asia/Taipei');
error_reporting(0);
ini_set('display_errors', '0');
header('Content-Type: application/json; charset=utf-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(array('ok' => true, 'service' => 'Wanglai HTTPS-SMTP Relay Ready'));
    exit;
}

$raw = file_get_contents('php://input');
$in = json_decode($raw, true);
if (!is_array($in)) {
    http_response_code(400);
    echo json_encode(array('ok' => false, 'error' => 'Invalid JSON'));
    exit;
}

$secret = trim((string)($in['relay_key'] ?? ''));
if ($secret !== 'WanglaiRelay2026') {
    http_response_code(403);
    echo json_encode(array('ok' => false, 'error' => 'Unauthorized relay key'));
    exit;
}

$host       = trim((string)($in['smtp_host'] ?? ''));
$port       = intval($in['smtp_port'] ?? 587);
$user       = trim((string)($in['smtp_username'] ?? ''));
$pass       = trim((string)($in['smtp_password'] ?? ''));
$use_tls    = array_key_exists('smtp_use_tls', $in) ? (bool)$in['smtp_use_tls'] : true;
$from_email = trim((string)($in['from_email'] ?? $user));
$from_name  = trim((string)($in['from_name'] ?? '台灣旺萊生技股份有限公司'));
$reply_to   = trim((string)($in['reply_to'] ?? $from_email));
$to_email   = trim((string)($in['to_email'] ?? ''));
$subject    = trim((string)($in['subject'] ?? ''));
$body_html  = (string)($in['body_html'] ?? '');

if ($host === '' || $user === '' || $pass === '' || $to_email === '' || $subject === '') {
    http_response_code(400);
    echo json_encode(array('ok' => false, 'error' => '缺少必要的 SMTP 或收件參數'));
    exit;
}

$target = ($port === 465 && !$use_tls) ? ("ssl://{$host}:{$port}") : ("tcp://{$host}:{$port}");
$ctx = stream_context_create(array('ssl' => array('verify_peer' => false, 'verify_peer_name' => false)));
$sock = @stream_socket_client($target, $errno, $errstr, 20, STREAM_CLIENT_CONNECT, $ctx);
if (!$sock) {
    http_response_code(502);
    echo json_encode(array('ok' => false, 'error' => "SMTP 連線失敗 ({$host}:{$port})：{$errstr}"));
    exit;
}
stream_set_timeout($sock, 20);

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
        $crypto_ok = @stream_socket_enable_crypto($sock, true, STREAM_CRYPTO_METHOD_TLS_CLIENT);
        if (!$crypto_ok) {
            fclose($sock);
            http_response_code(502);
            echo json_encode(array('ok' => false, 'error' => 'STARTTLS 加密交握失敗'));
            exit;
        }
        fputs($sock, "EHLO tw0909.com\r\n");
        $read_resp($sock);
    }
}

fputs($sock, "AUTH LOGIN\r\n");
$read_resp($sock);
fputs($sock, base64_encode($user) . "\r\n");
$read_resp($sock);
fputs($sock, base64_encode($pass) . "\r\n");
$auth_res = $read_resp($sock);
if (substr($auth_res, 0, 3) !== '235') {
    fclose($sock);
    http_response_code(400);
    echo json_encode(array('ok' => false, 'error' => 'SMTP 帳密驗證失敗（若用 Gmail 請確認已使用 16 碼應用程式密碼）：' . trim($auth_res)));
    exit;
}

fputs($sock, "MAIL FROM:<{$from_email}>\r\n");
$read_resp($sock);
fputs($sock, "RCPT TO:<{$to_email}>\r\n");
$rcpt_res = $read_resp($sock);
if (substr($rcpt_res, 0, 3) !== '250' && substr($rcpt_res, 0, 3) !== '251') {
    fclose($sock);
    http_response_code(400);
    echo json_encode(array('ok' => false, 'error' => '收件信箱遭拒絕：' . trim($rcpt_res)));
    exit;
}

fputs($sock, "DATA\r\n");
$read_resp($sock);

// Escape lone leading dots per RFC 5321
$safe_html = preg_replace('/^\./m', '..', $body_html);
$hdr = "From: =?UTF-8?B?" . base64_encode($from_name) . "?= <{$from_email}>\r\n"
     . "Reply-To: {$reply_to}\r\n"
     . "To: {$to_email}\r\n"
     . "Subject: =?UTF-8?B?" . base64_encode($subject) . "?=\r\n"
     . "MIME-Version: 1.0\r\n"
     . "Content-Type: text/html; charset=UTF-8\r\n"
     . "Content-Transfer-Encoding: base64\r\n"
     . "Date: " . date('r') . "\r\n";

fputs($sock, $hdr . "\r\n" . chunk_split(base64_encode($safe_html)) . "\r\n.\r\n");
$send_res = $read_resp($sock);
fputs($sock, "QUIT\r\n");
fclose($sock);

if (substr($send_res, 0, 3) === '250') {
    echo json_encode(array('ok' => true, 'sent_to' => $to_email, 'via' => 'https-relay'));
} else {
    http_response_code(502);
    echo json_encode(array('ok' => false, 'error' => 'SMTP 送出失敗：' . trim($send_res)));
}
