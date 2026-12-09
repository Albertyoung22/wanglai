# -*- coding: utf-8 -*-
"""
Asynchronous Threaded SMTP Mail Service
- Sends admin RFQ notification WITH uploaded attachment
- Sends localized customer confirmation email
- Configurable live via Admin CRM settings
"""
import mimetypes
import smtplib
import threading
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Dict, Optional

from data.catalog import COMPANY_INFO
from services.storage import storage


CONFIRM_SUBJECTS = {
    "zh-TW": "【台灣旺萊生技】已收到您的線上詢價單（單號：{id}）",
    "en": "[Taiwan Wang Lai Biotech] We Received Your RFQ ({id})",
    "ja": "【台湾旺萊生技】お見積り依頼を受け付けました（受付番号：{id}）",
    "ko": "[대만 왕라이 바이오텍] 온라인 견적 요청이 접수되었습니다 (접수번호: {id})",
}

CONFIRM_BODIES = {
    "zh-TW": (
        "{name} 您好：\n\n"
        "感謝您洽詢台灣旺萊生技股份有限公司！我們已收到您的線上詢價單（單號：{id}）。\n"
        "詢價品項：\n{items}\n\n"
        "我們的專員將儘速審閱您的需求並與您聯繫。如有急件，歡迎直接來電：\n"
        "• 聯絡人：董事長 黃淇笙（建明）\n"
        "• 手機：0975-929905 ｜ 電話：06-6528528\n"
        "• 官網：www.tw0909.com\n"
        "• 地址：台南市佳里區六安里佳北路161號5F\n\n"
        "敬祝 商祺\n台灣旺萊生技股份有限公司"
    ),
    "en": (
        "Dear {name},\n\n"
        "Thank you for contacting TAIWAN WANG LAI BIOTECH CO., LTD.! We have received your RFQ (Ref: {id}).\n"
        "Requested Items:\n{items}\n\n"
        "Our sales team will review your requirements and respond shortly.\n"
        "• Contact: Chairman Chi-Sheng Huang (Chien-Ming)\n"
        "• Mobile: +886-975-929905 | Tel: +886-6-6528528\n"
        "• Website: www.tw0909.com\n\n"
        "Best regards,\nTAIWAN WANG LAI BIOTECH CO., LTD."
    ),
    "ja": (
        "{name} 様\n\n"
        "台湾旺萊生技株式会社へお問い合わせいただき誠にありがとうございます。\n"
        "お見積り依頼（受付番号：{id}）を承りました。\n"
        "ご依頼品目：\n{items}\n\n"
        "担当者より速やかにご連絡いたします。\n"
        "電話：+886-6-6528528 / 公式サイト：www.tw0909.com\n"
        "台湾旺萊生技株式会社"
    ),
    "ko": (
        "{name} 님 안녕하세요,\n\n"
        "대만 왕라이 바이오텍 주식회사에 문의해 주셔서 감사합니다.\n"
        "귀하의 견적 요청서(접수번호: {id})가 정상적으로 접수되었습니다.\n"
        "요청 품목:\n{items}\n\n"
        "담당자가 신속히 검토 후 연락드리겠습니다.\n"
        "전화: +886-6-6528528 / 공식 웹사이트: www.tw0909.com\n"
        "대만 왕라이 바이오텍 주식회사"
    ),
}


def _format_items(items) -> str:
    if not items:
        return "  - 一般專案諮詢 / General Inquiry"
    lines = []
    for idx, it in enumerate(items, 1):
        lines.append(
            f"  {idx}. {it.get('name', it.get('sku', 'Item'))} "
            f"(SKU: {it.get('sku', '-')}) × {it.get('qty', 1)} {it.get('note', '')}"
        )
    return "\n".join(lines)


def _send_smtp_messages(messages, settings: Dict[str, Any]):
    if not settings.get("smtp_enabled"):
        return
    host = settings.get("smtp_host", "").strip()
    port = int(settings.get("smtp_port", 587))
    user = settings.get("smtp_username", "").strip()
    pwd = settings.get("smtp_password", "").strip()
    use_tls = bool(settings.get("smtp_use_tls", True))
    if not host or not user or not pwd:
        return

    try:
        if port == 465 and not use_tls:
            server = smtplib.SMTP_SSL(host, port, timeout=20)
        else:
            server = smtplib.SMTP(host, port, timeout=20)
            if use_tls:
                server.starttls()
        server.login(user, pwd)
        for msg in messages:
            server.send_message(msg)
        server.quit()
    except Exception as exc:
        print(f"[MailService] SMTP send failed: {exc}")


def send_rfq_emails_async(rfq: Dict[str, Any], attachment_path: Optional[Path] = None):
    """Fire-and-forget threaded email dispatch for both admin & customer."""
    settings = storage.get_settings()
    if not settings.get("smtp_enabled"):
        return

    def _worker():
        from_email = settings.get("smtp_from_email") or settings.get("smtp_username") or COMPANY_INFO["email"]
        from_name = settings.get("smtp_from_name") or "台灣旺萊生技股份有限公司"
        admin_email = settings.get("admin_notify_email") or COMPANY_INFO["email"]
        items_text = _format_items(rfq.get("items", []))
        lang = rfq.get("lang", "zh-TW")
        if lang not in CONFIRM_SUBJECTS:
            lang = "zh-TW"

        # 1. Admin notification with attachment
        admin_msg = EmailMessage()
        admin_msg["Subject"] = f"[新詢價單 {rfq['id']}] {rfq['company']} - {rfq['contact_name']}"
        admin_msg["From"] = f"{from_name} <{from_email}>"
        admin_msg["To"] = admin_email
        admin_msg["Reply-To"] = rfq["email"]
        admin_msg.set_content(
            f"收到新的線上詢價單！\n\n"
            f"單號：{rfq['id']}\n"
            f"時間：{rfq['created_at']}\n"
            f"語系：{lang}\n"
            f"公司：{rfq['company']}\n"
            f"聯絡人：{rfq['contact_name']}\n"
            f"信箱：{rfq['email']}\n"
            f"電話：{rfq['phone']}\n"
            f"國家/地區：{rfq.get('country', '-')}\n\n"
            f"詢價品項：\n{items_text}\n\n"
            f"需求說明：\n{rfq.get('message', '(無)')}\n\n"
            f"附件：{rfq.get('attachment_name') or '(無)'}\n"
        )
        if attachment_path and attachment_path.exists():
            ctype, _ = mimetypes.guess_type(str(attachment_path))
            maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
            admin_msg.add_attachment(
                attachment_path.read_bytes(),
                maintype=maintype,
                subtype=subtype,
                filename=rfq.get("attachment_name") or attachment_path.name,
            )

        # 2. Customer auto-confirmation
        cust_msg = EmailMessage()
        cust_msg["Subject"] = CONFIRM_SUBJECTS[lang].format(id=rfq["id"])
        cust_msg["From"] = f"{from_name} <{from_email}>"
        cust_msg["To"] = rfq["email"]
        cust_msg.set_content(
            CONFIRM_BODIES[lang].format(
                name=rfq["contact_name"],
                id=rfq["id"],
                items=items_text,
            )
        )

        _send_smtp_messages([admin_msg, cust_msg], settings)

    threading.Thread(target=_worker, daemon=True).start()
