# -*- coding: utf-8 -*-
"""
Smart AI Customer Service Engine for Taiwan Wang Lai Biotech
Matches 4-language FAQs, product catalog specs, calculator tips, and contact details.
"""
from typing import Dict, Any, List
from data.catalog import COMPANY_INFO, FAQS, PRODUCTS, CERTIFICATIONS


def answer_user_query(query: str, lang: str = "zh-TW") -> Dict[str, Any]:
    q = (query or "").strip().lower()
    if lang not in ("zh-TW", "en", "ja", "ko", "vi"):
        lang = "zh-TW"

    if not q:
        return {"reply": "", "suggestions": []}

    # 1. Contact / Address / Showroom intent
    contact_kw = ["電話", "手機", "地址", "聯絡", "信箱", "展示中心", "董事長", "統編", "line", "官方line", "官line", "fb", "facebook", "粉專", "粉絲頁", "contact", "phone", "address", "email", "showroom", "連絡", "住所", "연락", "주소", "전화", "liên hệ", "điện thoại", "địa chỉ"]
    if any(k in q for k in contact_kw):
        replies = {
            "zh-TW": (
                f"📞 台灣旺萊生技聯絡資訊：\n"
                f"• 聯絡人：{COMPANY_INFO['contact_person']['zh-TW']}\n"
                f"• 官方 LINE：{COMPANY_INFO['line_id']} ({COMPANY_INFO['line_url']})\n"
                f"• Facebook 粉專：{COMPANY_INFO['facebook_url']}\n"
                f"• 手機：{COMPANY_INFO['mobile']} ｜ 電話：{COMPANY_INFO['phone']}\n"
                f"• 信箱：{COMPANY_INFO['email']} ｜ 統編：{COMPANY_INFO['tax_id']}\n"
                f"• 公司地址：{COMPANY_INFO['address']['zh-TW']}\n"
                f"• 展示中心：{COMPANY_INFO['showroom']['zh-TW']}"
            ),
            "en": (
                f"📞 Contact Taiwan Wang Lai Biotech:\n"
                f"• Contact: {COMPANY_INFO['contact_person']['en']}\n"
                f"• Official LINE: {COMPANY_INFO['line_id']} ({COMPANY_INFO['line_url']})\n"
                f"• Facebook: {COMPANY_INFO['facebook_url']}\n"
                f"• Mobile: {COMPANY_INFO['mobile']} | Tel: {COMPANY_INFO['phone']}\n"
                f"• Email: {COMPANY_INFO['email']} | Tax ID: {COMPANY_INFO['tax_id']}\n"
                f"• HQ: {COMPANY_INFO['address']['en']}\n"
                f"• Showroom: {COMPANY_INFO['showroom']['en']}"
            ),
            "ja": (
                f"📞 台湾旺萊生技 お問い合わせ先：\n"
                f"• 代表者：{COMPANY_INFO['contact_person']['ja']}\n"
                f"• 公式 LINE：{COMPANY_INFO['line_id']} ({COMPANY_INFO['line_url']})\n"
                f"• Facebook：{COMPANY_INFO['facebook_url']}\n"
                f"• 携帯：{COMPANY_INFO['mobile']} ｜ 電話：{COMPANY_INFO['phone']}\n"
                f"• メール：{COMPANY_INFO['email']}\n"
                f"• 本社：{COMPANY_INFO['address']['ja']}\n"
                f"• ショールーム：{COMPANY_INFO['showroom']['ja']}"
            ),
            "ko": (
                f"📞 대만 왕라이 바이오텍 연락처:\n"
                f"• 대표자: {COMPANY_INFO['contact_person']['ko']}\n"
                f"• 공식 LINE: {COMPANY_INFO['line_id']} ({COMPANY_INFO['line_url']})\n"
                f"• Facebook: {COMPANY_INFO['facebook_url']}\n"
                f"• 휴대전화: {COMPANY_INFO['mobile']} | 전화: {COMPANY_INFO['phone']}\n"
                f"• 이메일: {COMPANY_INFO['email']}\n"
                f"• 본사: {COMPANY_INFO['address']['ko']}\n"
                f"• 전시 센터: {COMPANY_INFO['showroom']['ko']}"
            ),
            "vi": (
                f"📞 Liên hệ Công ty TNHH Công nghệ Sinh học Wang Lai Đài Loan:\n"
                f"• Đại diện: {COMPANY_INFO['contact_person']['vi']}\n"
                f"• LINE chính thức: {COMPANY_INFO['line_id']} ({COMPANY_INFO['line_url']})\n"
                f"• Facebook: {COMPANY_INFO['facebook_url']}\n"
                f"• Di động: {COMPANY_INFO['mobile']} | ĐT: {COMPANY_INFO['phone']}\n"
                f"• Email: {COMPANY_INFO['email']}\n"
                f"• Trụ sở: {COMPANY_INFO['address']['vi']}\n"
                f"• Showroom: {COMPANY_INFO['showroom']['vi']}"
            ),
        }
        return {"reply": replies[lang], "action_route": "/rfq"}

    # 2. Match FAQ knowledge base
    best_faq = None
    best_score = 0
    for faq in FAQS:
        score = sum(1 for kw in faq["keywords"] if kw in q)
        if score > best_score:
            best_score = score
            best_faq = faq

    if best_faq and best_score > 0:
        return {"reply": best_faq["a"][lang], "action_route": "/tools" if best_faq["id"] == "faq-oem" else "/products"}

    # 3. Match product names or tags
    matched_products: List[Dict[str, Any]] = []
    for p in PRODUCTS:
        haystack = " ".join([
            p["name"][lang].lower(),
            p["summary"][lang].lower(),
            " ".join(t.lower() for t in p["tags"]),
            p["sku"].lower(),
        ])
        if any(token in haystack for token in q.split() if len(token) >= 2) or q in haystack:
            matched_products.append(p)

    if matched_products:
        top = matched_products[0]
        specs_preview = " / ".join(top["specs"][lang][:2])
        intro = {
            "zh-TW": f"🍍 為您推薦「{top['name']['zh-TW']}」：\n{top['summary']['zh-TW']}\n重點規格：{specs_preview}\n您可以點擊下方前往產品中心加入詢價清單喔！",
            "en": f"🍍 Recommended: {top['name']['en']}\n{top['summary']['en']}\nKey Specs: {specs_preview}\nFeel free to add it to your RFQ cart in the Products center!",
            "ja": f"🍍 おすすめ製品「{top['name']['ja']}」：\n{top['summary']['ja']}\n主な仕様：{specs_preview}",
            "ko": f"🍍 추천 제품 「{top['name']['ko']}」:\n{top['summary']['ko']}\n주요 규격: {specs_preview}",
            "vi": f"🍍 Sản phẩm đề xuất 「{top['name']['vi']}」:\n{top['summary']['vi']}\nThông số chính: {specs_preview}",
        }
        return {"reply": intro[lang], "action_route": "/products"}

    # 4. Friendly fallback
    fallback = {
        "zh-TW": (
            "🍍 謝謝您的提問！旺萊生技專精於：\n"
            "1️⃣ 100% 生物分解無膠專利紙吸管（8mm / 13mm）\n"
            "2️⃣ 1200W 超低功耗成型機與全球整廠授權\n"
            "3️⃣ 日曬養生蕎麥麵、24 個月純釀果醋\n"
            "4️⃣ 一起醉台灣清酒、強蒡威士忌與專利液體醇化裝置\n"
            "您可以試著問我「13mm 珍奶吸管會軟嗎？」、「八大認證有哪些？」或直接點選「線上詢價」！"
        ),
        "en": (
            "🍍 Thanks for asking! Taiwan Wang Lai Biotech specializes in:\n"
            "1️⃣ 100% home-compostable glue-free paper straws (8mm / 13mm)\n"
            "2️⃣ 1200W ultra-low-energy forming machinery & turnkey licensing\n"
            "3️⃣ Sun-dried buckwheat noodles & 24-month raw fruit vinegar\n"
            "4️⃣ Taiwanese rice sake, burdock whisky & vortex liquid aging device\n"
            "Ask me about MOQ, certifications, or click Request Quote!"
        ),
        "ja": (
            "🍍 お問い合わせありがとうございます！台湾旺萊生技は、無接着特許紙ストロー、1200W省エネ成形機、天日干しそば、24ヶ月熟成果実酢、台湾清酒、特許液体熟成装置を展開しております。MOQや認証についてもお気軽にどうぞ！"
        ),
        "ko": (
            "🍍 문의해 주셔서 감사합니다! 대만 왕라이 바이오텍은 무접착 특허 종이빨대, 1200W 초절전 성형기, 햇볕 건조 메밀국수, 24개월 과일식초, 대만 사케 및 특허 액체 숙성 장치를 제공합니다. MOQ나 국제 인증에 대해 물어보세요!"
        ),
        "vi": (
            "🍍 Cảm ơn bạn đã liên hệ! Taiwan Wang Lai Biotech chuyên cung cấp ống hút giấy không keo đạt bằng sáng chế (8mm / 13mm), máy sản xuất 1200W siêu tiết kiệm điện, mì kiều mạch phơi nắng, giấm trái cây ủ 24 tháng, rượu sake Đài Loan và thiết bị ủ rượu Spinning Sufi. Hãy hỏi về MOQ, chứng nhận hoặc nhấn Báo giá ngay!"
        ),
    }
    return {"reply": fallback[lang], "action_route": "/rfq"}
