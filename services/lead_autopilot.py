# -*- coding: utf-8 -*-
"""
Taiwan Wang Lai Biotech (台灣旺萊生技) - Autonomous B2B Lead Hunter & Outreach Autopilot
四大核心產品線全自動化客群獵線與推展巡航引擎：
1. ⚙️ 1200W 節能無膠紙吸管成型機（歐美、日本、印度、東南亞機械廠與整廠代理）
2. 🧋 8mm / 13mm 無膠專利防水紙吸管（連鎖手搖飲、咖啡、五星飯店、航空空廚）
3. 🍜 關廟五道日曬養生蕎麥麵（有機超市、百貨伴手禮、素食餐飲、企業團購通路）
4. 🍍 24 個月陶甕純釀六大鮮果果醋（健康通路、頂級超市、星級度假飯店、免稅伴手禮）
"""
import csv
import io
import os
import smtplib
import socket
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

import requests

from config import DB_PATH
from services.storage import storage

TW_TZ = timezone(timedelta(hours=8))

PRODUCT_LINE_LABELS = {
    "machine": "⚙️ 1200W 無膠紙吸管成型機",
    "straw": "🧋 無膠防水紙吸管 (8mm / 13mm)",
    "noodles": "🍜 關廟日曬養生麵",
    "vinegar": "🍍 24個月純釀鮮果果醋",
    "spirits": "🍶 職人酒品與醇化科技",
}

INDUSTRY_LABELS = {
    # Machine
    "eu_machinery": "🇪🇺 歐洲吸管／紙加工機械廠",
    "na_machinery": "🇺🇸 北美捲紙與包裝設備廠",
    "jp_machinery": "🇯🇵 日本紙加工與設備商",
    "sea_machinery": "🌏 東南亞機械代理與整廠商",
    "in_machinery": "🇮🇳 印度／南亞紙吸管設備商",
    "global_oem": "⚙️ 全球整廠設備／專利授權",
    # Straw
    "bubble_tea": "🧋 連鎖手搖飲總部",
    "cafe_bakery": "☕ 連鎖咖啡與烘焙",
    "hotel_fnb": "🏨 五星飯店與餐飲集團",
    "airline_transit": "✈️ 航空空廚與交通餐飲",
    "packaging_dist": "📦 環保包材與通路經銷",
    # Noodles
    "organic_retail": "🥬 有機生機與健康超市",
    "gift_supermarket": "🎁 頂級超市與伴手禮通路",
    "veggie_fnb": "🥗 蔬食養生餐飲與團購",
    # Vinegar
    "wellness_channel": "🌿 保健飲品與生活通路",
    "resort_spa": "🏝️ 度假飯店迎賓飲與伴手禮",
    "duty_free_gift": "🛍️ 免稅百貨與企業禮盒採購",
    # Spirits
    "spirits_dist": "🥃 酒商代理與菸酒專賣通路",
    "hotel_bar": "🍸 星級飯店酒水部／餐酒館",
    "duty_free_spirits": "✈️ 免稅酒品與企業禮賓贈禮",
}

INDUSTRY_TO_PRODUCT_LINE = {
    "eu_machinery": "machine",
    "na_machinery": "machine",
    "jp_machinery": "machine",
    "sea_machinery": "machine",
    "in_machinery": "machine",
    "global_oem": "machine",
    "machinery_oem": "machine",
    "bubble_tea": "straw",
    "cafe_bakery": "straw",
    "hotel_fnb": "straw",
    "airline_transit": "straw",
    "packaging_dist": "straw",
    "organic_retail": "noodles",
    "gift_supermarket": "noodles",
    "veggie_fnb": "noodles",
    "wellness_channel": "vinegar",
    "resort_spa": "vinegar",
    "duty_free_gift": "vinegar",
    "spirits_dist": "spirits",
    "hotel_bar": "spirits",
    "duty_free_spirits": "spirits",
}

# Verified Real B2B Prospects across ALL 4 Wang Lai Product Lines
PROSPECT_POOL: List[Dict[str, str]] = [
    # ==================== 1. ⚙️ 1200W 無膠紙吸管成型機 (16) ====================
    {
        "product_line": "machine",
        "company_name": "Tembo Paper B.V.",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Europe",
        "website": "https://www.tembopaper.com",
        "contact_email": "info@tembo.eu",
        "contact_phone": "",
        "pain_point": "Conventional high-speed spiral paper straw lines rely on multi-ply gluing, glue-tank cleaning, and energy-intensive drying ovens.",
        "recommended_product": "Bossway 1200W Glue-Free One-Piece Paper Straw Machine (No Glue Tanks, No Drying Oven, Patent Licensing)",
    },
    {
        "product_line": "machine",
        "company_name": "PAKEA (BLEMA Group)",
        "industry_key": "eu_machinery",
        "region": "Rixheim, France / Europe",
        "website": "https://www.pakea.eu",
        "contact_email": "contact@pakea.eu",
        "contact_phone": "",
        "pain_point": "European paper-converting equipment buyers face strict EU SUPD & PFAS regulations and rising factory electricity costs on 5000W+ winding lines.",
        "recommended_product": "1200W Single-Sheet Thermo-Pressed Paper Straw Line (-75% Power, 700×150cm Compact Footprint)",
    },
    {
        "product_line": "machine",
        "company_name": "IMA Group (IMA T&T Division)",
        "industry_key": "eu_machinery",
        "region": "Bologna, Italy / Europe",
        "website": "https://imagroup.com",
        "contact_email": "info@ima.it",
        "contact_phone": "",
        "pain_point": "Integrated straw forming & wrapping lines require zero-adhesive food-contact compliance and lower thermal drying footprint.",
        "recommended_product": "Patented 1200W Glue-Free Paper Straw Forming Unit & European Technology Licensing",
    },
    {
        "product_line": "machine",
        "company_name": "VBD Industrial",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Europe",
        "website": "https://vbdindustrial.com",
        "contact_email": "info@vbdindustrial.com",
        "contact_phone": "",
        "pain_point": "European buyers of industrial straw production lines increasingly reject legacy glued spiral machines due to soggy straw complaints.",
        "recommended_product": "Turnkey 1200W Glue-Free Paper Straw Forming Machine (100% Food-Grade Stainless Steel)",
    },
    {
        "product_line": "machine",
        "company_name": "Krudo Industrial",
        "industry_key": "eu_machinery",
        "region": "Netherlands / Poland",
        "website": "https://www.krudo.nl",
        "contact_email": "info@krudo.nl",
        "contact_phone": "",
        "pain_point": "Industrial converting machinery clients seek next-generation glue-free straw lines with lower energy OPEX and compact floor layout.",
        "recommended_product": "Bossway 1200W Glue-Free Paper Straw Machine (Turnkey Distribution & EU Partnership)",
    },
    {
        "product_line": "machine",
        "company_name": "Converting Systems Inc. (CSI)",
        "industry_key": "na_machinery",
        "region": "Schaumburg, IL, USA",
        "website": "https://www.convertingsystems.com",
        "contact_email": "info@convertingsystems.com",
        "contact_phone": "",
        "pain_point": "North American web-converting manufacturers need differentiated PFAS-free, glue-free paper straw forming lines to replace legacy 3-ply winders.",
        "recommended_product": "1200W Single-Sheet Glue-Free Paper Straw Forming Machine (North America Turnkey / OEM)",
    },
    {
        "product_line": "machine",
        "company_name": "Converting Equipment International (CEI)",
        "industry_key": "na_machinery",
        "region": "USA & Canada",
        "website": "https://www.slitandrewind.com",
        "contact_email": "eric@slitandrewind.com",
        "contact_phone": "",
        "pain_point": "Paper converting clients require high-margin sustainable equipment that eliminates glue maintenance and drying tunnels.",
        "recommended_product": "Patented 1200W Glue-Free Paper Straw Machine (Single-Strip Feed, Water-Cooling Shaping)",
    },
    {
        "product_line": "machine",
        "company_name": "International Machinery",
        "industry_key": "na_machinery",
        "region": "Ontario, Canada",
        "website": "https://www.intequip.net",
        "contact_email": "info@intequip.net",
        "contact_phone": "",
        "pain_point": "Canadian packaging & converting plants face strict single-use plastic bans and need low-power, glue-free paper straw production equipment.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine & Full Turnkey Production Line",
    },
    {
        "product_line": "machine",
        "company_name": "Future Packs",
        "industry_key": "in_machinery",
        "region": "India / South Asia",
        "website": "https://www.futurepacks.co.in",
        "contact_email": "info.futuremachines@gmail.com",
        "contact_phone": "",
        "pain_point": "High competition in conventional 3-ply glued spiral straw machines; upgrading to patented glue-free single-sheet tech unlocks premium export markets.",
        "recommended_product": "Taiwan Patented 1200W Glue-Free Paper Straw Forming Machine & Technology Partnership",
    },
    {
        "product_line": "machine",
        "company_name": "Radiant Technologies",
        "industry_key": "in_machinery",
        "region": "India",
        "website": "",
        "contact_email": "radianttgy@yahoo.co.in",
        "contact_phone": "",
        "pain_point": "Packaging and straw machinery buyers in India demand lower electricity cost (1200W vs 5000W+) and zero glue-tank downtime.",
        "recommended_product": "1200W Energy-Saving Glue-Free Paper Straw Machine (Regional Agency & Turnkey Supply)",
    },
    {
        "product_line": "machine",
        "company_name": "Gojo Paper Mfg. Co., Ltd.",
        "industry_key": "jp_machinery",
        "region": "Japan",
        "website": "https://www.gojo.co.jp",
        "contact_email": "shanghai@gojo.co.jp",
        "contact_phone": "",
        "pain_point": "Japanese food-packaging standards demand 0% adhesive odor, 100% food-grade stainless steel machinery, and compact cleanroom footprint.",
        "recommended_product": "Bossway 1200W Glue-Free One-Piece Paper Straw Machine (100% Stainless Steel + HMI)",
    },
    {
        "product_line": "machine",
        "company_name": "Gojo Paper (Vietnam) Co., Ltd.",
        "industry_key": "sea_machinery",
        "region": "Vietnam / Southeast Asia",
        "website": "",
        "contact_email": "contact@vietnam-gojo.com",
        "contact_phone": "",
        "pain_point": "Vietnam packaging plants need fast-ROI, low-power paper straw forming equipment with zero drying oven heat load in tropical factories.",
        "recommended_product": "1200W Glue-Free Paper Straw Forming Machine (No Drying Oven, 75% Power Savings)",
    },
    {
        "product_line": "machine",
        "company_name": "Vietnam Sunway Joint Stock Company",
        "industry_key": "sea_machinery",
        "region": "Vietnam",
        "website": "",
        "contact_email": "sunwayjsc@gmail.com",
        "contact_phone": "",
        "pain_point": "Industrial machinery distributors in Vietnam seek patented eco-packaging equipment with strong differentiation over standard Chinese spiral machines.",
        "recommended_product": "Taiwan Patented 1200W Glue-Free Paper Straw Machine (Vietnam Distributor Program)",
    },
    {
        "product_line": "machine",
        "company_name": "Citytron Machinery Sdn. Bhd.",
        "industry_key": "sea_machinery",
        "region": "Malaysia",
        "website": "",
        "contact_email": "ctytron@yahoo.com",
        "contact_phone": "",
        "pain_point": "Malaysian beverage & Halal-certified packaging factories need 0% glue, MUI Halal-ready paper straw manufacturing equipment.",
        "recommended_product": "1200W Glue-Free Paper Straw Forming Machine (Halal-Ready, 100% Food-Grade Stainless Steel)",
    },
    {
        "product_line": "machine",
        "company_name": "Best Tech Machine Co., Ltd.",
        "industry_key": "sea_machinery",
        "region": "Thailand",
        "website": "",
        "contact_email": "sales.besttechmachine@gmail.com",
        "contact_phone": "",
        "pain_point": "Thai packaging machinery buyers want compact 700×150cm straw lines that save 70% floor space and eliminate adhesive cleanup.",
        "recommended_product": "Bossway 1200W One-Piece Paper Straw Machine (Thailand Agency & Turnkey Line)",
    },
    {
        "product_line": "machine",
        "company_name": "N.S. Service Machinery",
        "industry_key": "sea_machinery",
        "region": "Thailand",
        "website": "",
        "contact_email": "naynoyclab@gmail.com",
        "contact_phone": "",
        "pain_point": "Local engineering & production line suppliers seek reliable, low-maintenance paper straw forming machines with global patent protection.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine (Turnkey Supply + Technical Training)",
    },
    {
        "product_line": "machine",
        "company_name": "Guschky & Tönnesmann GmbH",
        "industry_key": "eu_machinery",
        "region": "Düsseldorf, Germany / Europe",
        "website": "https://www.guschky.de",
        "contact_email": "info@guschky.de",
        "contact_phone": "",
        "pain_point": "European paper-tube & spiral-winding machine builders face rising client demand for glue-free, EU SUPD compliant beverage straw lines.",
        "recommended_product": "Bossway 1200W Glue-Free One-Piece Paper Straw Machine (EU Licensing & OEM Partnership)",
    },
    {
        "product_line": "machine",
        "company_name": "Majer GmbH (Paper Tube & Converting)",
        "industry_key": "eu_machinery",
        "region": "Tübingen, Germany / Europe",
        "website": "https://www.majer.de",
        "contact_email": "info@majer.de",
        "contact_phone": "",
        "pain_point": "Traditional paper-converting machinery consumes 5000W+ with adhesive cleanup; single-sheet thermo-pressing cuts energy and floor space by 70%+.",
        "recommended_product": "1200W Single-Sheet Thermo-Pressed Paper Straw Line (Germany / DACH Distribution)",
    },
    {
        "product_line": "machine",
        "company_name": "Paco Winders Mfg., Inc.",
        "industry_key": "na_machinery",
        "region": "Philadelphia, PA, USA",
        "website": "https://www.pacowinders.com",
        "contact_email": "sales@pacowinders.com",
        "contact_phone": "",
        "pain_point": "US tube-winding machinery buyers need a PFAS-free, 0%-glue solution to replace soggy 3-ply glued paper straws in foodservice.",
        "recommended_product": "Taiwan Patented 1200W Glue-Free Paper Straw Forming Machine (North America Partnership)",
    },
    {
        "product_line": "machine",
        "company_name": "Rockport Machine",
        "industry_key": "na_machinery",
        "region": "Lakewood, OH, USA",
        "website": "https://www.rockportmachine.com",
        "contact_email": "sales@rockportmachine.com",
        "contact_phone": "",
        "pain_point": "North American paper tube and straw equipment operators seek lower OPEX (1200W) and zero glue-tank downtime.",
        "recommended_product": "Bossway 1200W One-Piece Paper Straw Forming Unit (Turnkey Supply & Tooling)",
    },
    {
        "product_line": "machine",
        "company_name": "Aardvark Straws / Hoffmaster Group",
        "industry_key": "na_machinery",
        "region": "Fort Wayne, IN, USA",
        "website": "https://www.aardvarkstraws.com",
        "contact_email": "customerservice@hoffmaster.com",
        "contact_phone": "",
        "pain_point": "High-volume US paper straw producers seek next-gen single-sheet glue-free technology that stays rigid 8+ hours without multi-ply unraveling.",
        "recommended_product": "Bossway 1200W Glue-Free Single-Sheet Straw Technology Licensing & Line Supply",
    },
    {
        "product_line": "machine",
        "company_name": "Oji F-Tex / Oji Holdings Converting",
        "industry_key": "jp_machinery",
        "region": "Tokyo, Japan",
        "website": "https://www.ojiholdings.co.jp",
        "contact_email": "info@oji-gr.com",
        "contact_phone": "",
        "pain_point": "Japanese eco-packaging leaders demand 0% adhesive taste, 100% stainless steel food-contact machinery, and compact factory footprint.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine (Japan Quality Standard & Technical Transfer)",
    },
    {
        "product_line": "machine",
        "company_name": "Nippon Paper Group (Eco Packaging Tech)",
        "industry_key": "jp_machinery",
        "region": "Tokyo, Japan",
        "website": "https://www.nipponpapergroup.com",
        "contact_email": "contact@nipponpapergroup.com",
        "contact_phone": "",
        "pain_point": "Specialty food-grade paper developers benefit from pairing barrier papers with a zero-glue single-sheet thermo-forming line.",
        "recommended_product": "Bossway 1200W Single-Sheet Paper Straw Forming Machine (R&D & Commercial Line)",
    },
    {
        "product_line": "machine",
        "company_name": "Detpak (Detmold Group)",
        "industry_key": "sea_machinery",
        "region": "Adelaide, Australia / APAC",
        "website": "https://www.detpak.com",
        "contact_email": "enquiries@detpak.com",
        "contact_phone": "",
        "pain_point": "ANZ & APAC sustainable packaging plants face strict single-use plastic bans and require high-rigidity, glue-free straw manufacturing lines.",
        "recommended_product": "1200W Glue-Free Paper Straw Machine (APAC Turnkey Line & Patent Licensing)",
    },
    {
        "product_line": "machine",
        "company_name": "Sodra / Huhtamaki Fiber Foodservice",
        "industry_key": "global_oem",
        "region": "Espoo, Finland / Global",
        "website": "https://www.huhtamaki.com",
        "contact_email": "info@huhtamaki.com",
        "contact_phone": "",
        "pain_point": "Global foodservice packaging giants need 0% PFAS, 0% adhesive home-compostable straw lines with 75% lower power consumption.",
        "recommended_product": "Global Patented 1200W Glue-Free Paper Straw Line (Global Licensing & OEM)",
    },
    # ==================== 2. 🧋 無膠專利防水紙吸管 (25) ====================
    {
        "product_line": "straw",
        "company_name": "迷客夏國際股份有限公司 (Milksha)",
        "industry_key": "bubble_tea",
        "region": "台南／全台",
        "website": "https://www.milksha.com",
        "contact_email": "service@milksha.com",
        "contact_phone": "06-205-8886",
        "pain_point": "門市大量珍奶與鮮奶飲品，一般紙吸管泡不到 30 分鐘就軟化、戳不破封膜，且需兼顧 ESG 減塑形象。",
        "recommended_product": "13mm 珍奶專用無膠防水紙吸管（8h+ 耐泡＋強化斜口穿刺＋雷射雕字 LOGO）",
    },
    {
        "product_line": "straw",
        "company_name": "可不可熟成紅茶 (KEBUKE)",
        "industry_key": "bubble_tea",
        "region": "台中／全台",
        "website": "https://www.kebuke.com",
        "contact_email": "service@kebuke.com",
        "contact_phone": "04-2326-0800",
        "pain_point": "高質感連鎖茶飲品牌，重視杯身與吸管視覺一致性，需要 0% 化學白膠、無紙味且可客製雷射雕字的環保吸管。",
        "recommended_product": "8mm / 13mm 無膠防水紙吸管（無油墨雷射客製品牌字樣）",
    },
    {
        "product_line": "straw",
        "company_name": "麻古茶坊 (MACU TEA)",
        "industry_key": "bubble_tea",
        "region": "高雄／全台",
        "website": "https://www.macutea.com.tw",
        "contact_email": "service@macutea.com.tw",
        "contact_phone": "0800-525-520",
        "pain_point": "果粒茶與芝芝系列飲品需大口徑粗吸管，傳統螺旋紙吸管遇冰沙與果汁易分層爛掉。",
        "recommended_product": "13mm 無膠防水粗紙吸管（高挺度耐冰沙、8 小時不散開）",
    },
    {
        "product_line": "straw",
        "company_name": "大苑子開發股份有限公司 (DaYungs)",
        "industry_key": "bubble_tea",
        "region": "彰化／全台",
        "website": "https://www.dayungs.com",
        "contact_email": "service@dayungs.com.tw",
        "contact_phone": "04-836-6289",
        "pain_point": "主打鮮果永續理念，需 100% 無化學白膠、0% PFAS、通過 OK compost HOME 家庭堆肥認證的紙吸管。",
        "recommended_product": "8mm / 13mm 100% 無膠可家庭堆肥防水紙吸管",
    },
    {
        "product_line": "straw",
        "company_name": "珍煮丹 (TRUEDAN)",
        "industry_key": "bubble_tea",
        "region": "台北／全台及海外",
        "website": "https://www.truedan.com.tw",
        "contact_email": "service@truedan.com.tw",
        "contact_phone": "02-2793-0835",
        "pain_point": "黑糖珍珠鮮奶為核心商品，美加日澳海外門市面臨嚴格限塑法規，需出口認證無膠珍奶吸管。",
        "recommended_product": "13mm 外銷級無膠防水珍奶紙吸管（OK compost HOME / FLUSTIX / FDA）",
    },
    {
        "product_line": "straw",
        "company_name": "茶湯會股份有限公司 (TP TEA)",
        "industry_key": "bubble_tea",
        "region": "台中／全台及海外",
        "website": "https://tw.tp-tea.com",
        "contact_email": "service@tp-tea.com",
        "contact_phone": "04-2236-8585",
        "pain_point": "春水堂體系海內外門市對食品接觸包材安全標準極高，忌諱傳統膠水紙吸管異味干擾茶香。",
        "recommended_product": "8mm / 13mm 零化學白膠防水紙吸管（無紙味、耐冷熱飲）",
    },
    {
        "product_line": "straw",
        "company_name": "清心福全企業集團 (Chingshin)",
        "industry_key": "bubble_tea",
        "region": "台南／全台",
        "website": "https://www.chingshin.tw",
        "contact_email": "service@chingshin.tw",
        "contact_phone": "06-291-1188",
        "pain_point": "台南在地最大連鎖手搖飲體系，重視南部原廠快速補貨與 13mm 強化斜口穿刺封膜順暢度。",
        "recommended_product": "8mm / 13mm 台南佳里原廠直供無膠防水紙吸管",
    },
    {
        "product_line": "straw",
        "company_name": "路易莎職人咖啡股份有限公司 (Louisa Coffee)",
        "industry_key": "cafe_bakery",
        "region": "新北／全台",
        "website": "https://www.louisacoffee.co",
        "contact_email": "service@louisacoffee.co",
        "contact_phone": "02-2999-3306",
        "pain_point": "全台逾 500 家門市日耗巨量冷飲吸管，辦公客群常飲用 2–4 小時，需要耐泡不軟爛的環保紙吸管。",
        "recommended_product": "8mm 連鎖咖啡專用無膠防水紙吸管（耐泡 8 小時、大宗專案報價）",
    },
    {
        "product_line": "straw",
        "company_name": "咖碼股份有限公司 (cama café)",
        "industry_key": "cafe_bakery",
        "region": "台北／全台",
        "website": "https://www.camacafe.com",
        "contact_email": "service@camacafe.com",
        "contact_phone": "02-2755-0069",
        "pain_point": "精品咖啡客群對香氣與口感極敏感，傳統紙吸管容易釋出紙漿味與膠水味。",
        "recommended_product": "8mm 零膠水無異味防水紙吸管（不干擾精品咖啡風味）",
    },
    {
        "product_line": "straw",
        "company_name": "美食達人股份有限公司 (85度C)",
        "industry_key": "cafe_bakery",
        "region": "台中／全球門市",
        "website": "https://www.85cafe.com",
        "contact_email": "service@85cafe.com",
        "contact_phone": "04-2358-5358",
        "pain_point": "台灣、美國與澳洲皆有龐大門市，需符合跨國減塑與 PFAS-Free 法規的穩定吸管供應商。",
        "recommended_product": "8mm / 13mm 國際認證無膠紙吸管（支援整櫃出口）",
    },
    {
        "product_line": "straw",
        "company_name": "晶華國際酒店股份有限公司 (Regent Taipei)",
        "industry_key": "hotel_fnb",
        "region": "台北／全台",
        "website": "https://www.regenttaiwan.com",
        "contact_email": "rsvn@regenttaipei.com",
        "contact_phone": "02-2523-8000",
        "pain_point": "五星級飯店酒吧與自助餐廳落實綠色旅宿，需要泡在調酒與鮮榨果汁中依然挺立的高質感紙吸管。",
        "recommended_product": "8mm 五星飯店專用無膠防水紙吸管（可雷射客製飯店 LOGO）",
    },
    {
        "product_line": "straw",
        "company_name": "王品餐飲股份有限公司 (Wowprime)",
        "industry_key": "hotel_fnb",
        "region": "台中／全台",
        "website": "https://www.wowprime.com",
        "contact_email": "service@wowprime.com",
        "contact_phone": "0800-071-198",
        "pain_point": "上市餐飲集團落實 ESG 減塑指標，需具備八大國際檢驗報告且不影響顧客體驗的無膠紙吸管。",
        "recommended_product": "8mm / 13mm 無膠防水紙吸管（附 ESG 減塑換算與食品級認證）",
    },
    {
        "product_line": "straw",
        "company_name": "漢來美食股份有限公司 (Hi-Lai Foods)",
        "industry_key": "hotel_fnb",
        "region": "高雄／全台",
        "website": "https://www.hilai-foods.com",
        "contact_email": "service@hilai-foods.com",
        "contact_phone": "07-213-5799",
        "pain_point": "漢來海港與宴會廳飲品用量大，重視南部在地穩定交貨與零化學膠水食安標準。",
        "recommended_product": "8mm 無膠防水紙吸管（台南佳里原廠直供、快速配送）",
    },
    {
        "product_line": "straw",
        "company_name": "華膳空廚股份有限公司 (China Pacific Catering)",
        "industry_key": "airline_transit",
        "region": "桃園／航空體系",
        "website": "https://www.cpcs.com.tw",
        "contact_email": "service@cpcs.com.tw",
        "contact_phone": "03-354-1000",
        "pain_point": "國際航線機上餐飲須同時符合歐盟 SUPD 與台灣減塑規範，要求極高食安與單支獨立紙包衛生標準。",
        "recommended_product": "8mm 航空餐飲級無膠紙吸管（單支獨立紙包客製）",
    },
    {
        "product_line": "straw",
        "company_name": "50嵐企業有限公司 (50 Lan)",
        "industry_key": "bubble_tea",
        "region": "台南／全台",
        "website": "https://50lan.com",
        "contact_email": "service@50lan.com",
        "contact_phone": "06-291-5050",
        "pain_point": "波霸奶茶與四季春珍波椰為國民飲品，需要一戳即破封膜、8 小時不軟爛的台南在地無膠粗紙吸管。",
        "recommended_product": "13mm 珍奶專用無膠紙吸管（台南原廠直供・穩定大宗排單）",
    },
    {
        "product_line": "straw",
        "company_name": "億可國際飲食股份有限公司 (CoCo都可)",
        "industry_key": "bubble_tea",
        "region": "台北／全球逾 4000 店",
        "website": "https://www.coco-tea.com",
        "contact_email": "service@coco-tea.com",
        "contact_phone": "02-2898-6262",
        "pain_point": "全球跨國手搖飲門市面臨各國限塑法規，需同時滿足歐美日家庭堆肥認證與 8 小時耐泡體驗。",
        "recommended_product": "8mm / 13mm 外銷認證無膠防水紙吸管（支援整櫃海運出口）",
    },
    {
        "product_line": "straw",
        "company_name": "五桐號國際股份有限公司 (WooTEA)",
        "industry_key": "bubble_tea",
        "region": "台北／全台",
        "website": "https://www.wootea.com",
        "contact_email": "service@wootea.com",
        "contact_phone": "02-2775-1580",
        "pain_point": "杏仁凍、綠茶凍等配料飲品需要高挺度大口徑吸管，忌諱傳統紙吸管泡久變軟吸不起凍料。",
        "recommended_product": "13mm 強化斜口無膠紙吸管（耐泡 8h+・配料順暢不卡管）",
    },
    {
        "product_line": "straw",
        "company_name": "得正飲品股份有限公司 (DEJENG)",
        "industry_key": "bubble_tea",
        "region": "台中／全台及海外",
        "website": "https://dejeng.com",
        "contact_email": "service@dejeng.com",
        "contact_phone": "04-2301-9520",
        "pain_point": "主打焙烏龍茶香與極簡美學，傳統含膠紙吸管易釋出紙味破壞茶韻，需要零異味且可雷射雕字吸管。",
        "recommended_product": "8mm / 13mm 0% 白膠無紙味紙吸管（品牌雷射雕刻）",
    },
    {
        "product_line": "straw",
        "company_name": "龜記茗品 (GUJI TEA)",
        "industry_key": "bubble_tea",
        "region": "台北／全台",
        "website": "https://guji-group.com",
        "contact_email": "service@guji-group.com",
        "contact_phone": "02-2506-6620",
        "pain_point": "紅柚翡翠等鮮果茶飲酸度較高，一般上膠紙吸管遇果酸更容易軟化散開。",
        "recommended_product": "8mm / 13mm 耐酸耐泡無膠防水紙吸管（0% 膠水・不散開）",
    },
    {
        "product_line": "straw",
        "company_name": "鶴茶樓鶴頂紅茶商店 (Hechalou)",
        "industry_key": "bubble_tea",
        "region": "台北／全台",
        "website": "https://hechaloutea.com.tw",
        "contact_email": "service@hechaloutea.com.tw",
        "contact_phone": "02-2776-1101",
        "pain_point": "復古質感紅茶與粉粿飲品需高強度粗吸管，同時提升品牌減塑 ESG 價值。",
        "recommended_product": "13mm 強化斜口無膠防水紙吸管（粉粿／珍珠暢吸不軟塌）",
    },
    {
        "product_line": "straw",
        "company_name": "春水堂實業股份有限公司 (Chun Shui Tang)",
        "industry_key": "bubble_tea",
        "region": "台中／全台及日本",
        "website": "https://www.chunshuitang.com.tw",
        "contact_email": "service@chunshuitang.com.tw",
        "contact_phone": "04-2229-7991",
        "pain_point": "珍珠奶茶發源品牌，內用與外帶皆極度重視食安無膠與飲用體驗，日本分店亦須符合高規格環保標準。",
        "recommended_product": "13mm 職人級無膠防水珍奶紙吸管（台日門市專案供應）",
    },
    {
        "product_line": "straw",
        "company_name": "悠旅生活事業股份有限公司 (星巴克台灣)",
        "industry_key": "cafe_bakery",
        "region": "台北／全台逾 550 店",
        "website": "https://www.starbucks.com.tw",
        "contact_email": "service@starbucks.com.tw",
        "contact_phone": "0800-000-482",
        "pain_point": "星冰樂與冷萃咖啡吸管需求量龐大，顧客普遍反映一般紙吸管泡不久就軟化影響體驗。",
        "recommended_product": "8mm / 13mm 耐泡 8 小時無膠防水紙吸管（OK compost HOME 認證）",
    },
    {
        "product_line": "straw",
        "company_name": "丹堤咖啡食品股份有限公司 (Dante Coffee)",
        "industry_key": "cafe_bakery",
        "region": "台北／全台連鎖",
        "website": "https://www.dante.com.tw",
        "contact_email": "service@dante.com.tw",
        "contact_phone": "02-2658-9288",
        "pain_point": "連鎖早午餐與咖啡門市需要成本合理、久泡不糊口且無化學白膠殘留的環保冷飲吸管。",
        "recommended_product": "8mm 無膠專利防水紙吸管（連鎖餐飲合約價）",
    },
    {
        "product_line": "straw",
        "company_name": "瓦城泰統股份有限公司 (TTFB Group)",
        "industry_key": "hotel_fnb",
        "region": "新北／全台上市餐飲",
        "website": "https://www.ttfb.com",
        "contact_email": "service@ttfb.com",
        "contact_phone": "02-8227-1228",
        "pain_point": "泰式奶茶、摩摩喳喳與冰沙飲品豐富，上市集團重視 ESG 減塑採購與 FLUSTIX 減塑認證文件。",
        "recommended_product": "8mm / 13mm 無膠防水紙吸管（附八大國際認證＋ESG 報表數據）",
    },
    {
        "product_line": "straw",
        "company_name": "台北君悅酒店 (Grand Hyatt Taipei)",
        "industry_key": "hotel_fnb",
        "region": "台北信義／國際五星飯店",
        "website": "https://www.hyatt.com",
        "contact_email": "taipei.grand@hyatt.com",
        "contact_phone": "02-2720-1234",
        "pain_point": "國際五星凱悅體系全面禁用一次性塑膠吸管，宴會廳與酒吧需要 8 小時挺立不軟的頂級環保紙吸管。",
        "recommended_product": "8mm 五星飯店專用無膠紙吸管（0% PFAS・可家庭堆肥）",
    },
    # ==================== 3. 🍜 關廟日曬養生麵 (25) ====================
    {
        "product_line": "noodles",
        "company_name": "里仁事業股份有限公司 (Leezen)",
        "industry_key": "organic_retail",
        "region": "台北／全台有機連鎖",
        "website": "https://www.leezen.com.tw",
        "contact_email": "service@leezen.com.tw",
        "contact_phone": "02-2713-2829",
        "pain_point": "重視天然無添加、支持台灣在地農產與古法製作，需要口感 3Q 彈牙且具備差異化穀物營養的日曬麵品項。",
        "recommended_product": "旺萊 3Q 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻，無防腐劑・全素可食）",
    },
    {
        "product_line": "noodles",
        "company_name": "聖德科斯生機食品股份有限公司 (Santa Cruz)",
        "industry_key": "organic_retail",
        "region": "台北／全台生機連鎖",
        "website": "https://www.santacruz.com.tw",
        "contact_email": "service@santacruz.com.tw",
        "contact_phone": "0800-005-598",
        "pain_point": "生機飲食客群對全穀物蕎麥與紅藜需求高，一般快煮麵容易軟爛糊湯，缺乏古法日曬香氣與嚼勁。",
        "recommended_product": "關廟日曬養生蕎麥麵／紅藜麵／黑芝麻麵（3Q 久煮不爛・生機通路專案）",
    },
    {
        "product_line": "noodles",
        "company_name": "棉花田生機園地股份有限公司 (Sun Organism)",
        "industry_key": "organic_retail",
        "region": "台北／全台門市",
        "website": "https://www.sun-organism.com.tw",
        "contact_email": "service@sun-organism.com.tw",
        "contact_phone": "0800-555-123",
        "pain_point": "尋找台灣在地小農特色常溫麵食，強調高纖、低鈉、自然陽光熟成且適合全家大小的健康主食。",
        "recommended_product": "台南關廟五道日曬養生麵系列（支援通路專屬包裝／OEM 合作）",
    },
    {
        "product_line": "noodles",
        "company_name": "有限責任台灣主婦聯盟生活消費合作社",
        "industry_key": "organic_retail",
        "region": "新北／全台站所",
        "website": "https://www.hucc-coop.tw",
        "contact_email": "service@hucc-coop.tw",
        "contact_phone": "02-2999-6122",
        "pain_point": "社員嚴格把關原料來源與無化學修飾澱粉，重視台南傳統日曬工法與乾淨成分表。",
        "recommended_product": "古法五道日曬關廟養生蕎麥麵（純粹成分・無人工添加物）",
    },
    {
        "product_line": "noodles",
        "company_name": "新東陽股份有限公司 (Hsin Tung Yang)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台及機場門市",
        "website": "https://www.hty.com.tw",
        "contact_email": "service@hty.com.tw",
        "contact_phone": "0800-011-367",
        "pain_point": "國道服務區、機場與觀光伴手禮通路需要具備「台南關廟」文化故事、常溫好保存且外國旅客喜愛的台灣特色禮盒。",
        "recommended_product": "台灣關廟日曬養生麵精裝禮盒（三口味組合・支援企業／伴手禮 OEM）",
    },
    {
        "product_line": "noodles",
        "company_name": "微風超市 (Breeze Super)",
        "industry_key": "gift_supermarket",
        "region": "台北／頂級百貨超市",
        "website": "https://www.breezesuper.com",
        "contact_email": "service@breeze.com.tw",
        "contact_phone": "02-6600-8888",
        "pain_point": "高端百貨超市客群偏好職人手作、精品感十足的台灣在地日曬麵與養生穀物乾拌麵。",
        "recommended_product": "旺萊職人五道日曬蕎麥／紅藜／黑芝麻養生麵（精品通路禮盒裝）",
    },
    {
        "product_line": "noodles",
        "company_name": "寬心園精緻蔬食料理 (Easy House)",
        "industry_key": "veggie_fnb",
        "region": "台中／全台蔬食連鎖",
        "website": "https://www.easyhouse.tw",
        "contact_email": "service@easyhouse.tw",
        "contact_phone": "04-2251-6182",
        "pain_point": "精緻蔬食餐廳除內用外亦拓展門市常溫伴手禮，需要久煮不糊、全素無蛋奶且具養生話題的手工日曬麵。",
        "recommended_product": "關廟五道日曬養生麵（餐飲大包裝＋門市伴手禮雙規格）",
    },
    {
        "product_line": "noodles",
        "company_name": "裕毛屋企業股份有限公司 (Yumaowu)",
        "industry_key": "gift_supermarket",
        "region": "台中／日系生鮮超市",
        "website": "https://www.yumaowu.com.tw",
        "contact_email": "service@yumaowu.com.tw",
        "contact_phone": "04-2321-6360",
        "pain_point": "日系超市客群高度認同天然日曬蕎麥麵與無添加工法，重視穩定品質與高回購率常溫麵食。",
        "recommended_product": "台南關廟 3Q 日曬蕎麥養生麵（日系生鮮通路專案供貨）",
    },
    {
        "product_line": "noodles",
        "company_name": "全聯實業股份有限公司 (PX Mart 全聯福利中心)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台逾 1100 店",
        "website": "https://www.pxmart.com.tw",
        "contact_email": "service@pxmart.com.tw",
        "contact_phone": "0800-010-178",
        "pain_point": "家庭常溫乾麵與養生蕎麥麵回購率高，需要品質穩定、口感 3Q 彈牙且具台南關廟特色的台灣日曬麵。",
        "recommended_product": "旺萊 3Q 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻・量販袋裝專案）",
    },
    {
        "product_line": "noodles",
        "company_name": "家福股份有限公司 (家樂福 Carrefour Taiwan)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台量販與超市",
        "website": "https://www.carrefour.com.tw",
        "contact_email": "service@carrefour.com.tw",
        "contact_phone": "0809-001-365",
        "pain_point": "積極推動食物轉型與台灣在地安心農產，尋找無防腐劑、古法日曬且通過 ISO22000/HACCP 的關廟麵供應商。",
        "recommended_product": "台南關廟五道日曬養生麵系列（家樂福在地嚴選／自有品牌 OEM）",
    },
    {
        "product_line": "noodles",
        "company_name": "遠東都會股份有限公司 (city'super)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台高端百貨超市",
        "website": "https://www.citysuper.com.tw",
        "contact_email": "service@citysuper.com.tw",
        "contact_phone": "0809-070-010",
        "pain_point": "高端百貨客群重視職人日曬工法與全穀物紅藜／黑芝麻營養，偏好精緻送禮與自用皆宜的常溫養生麵。",
        "recommended_product": "旺萊職人關廟日曬養生麵精裝禮盒（三口味組合）",
    },
    {
        "product_line": "noodles",
        "company_name": "新光三越百貨・好好集 (Good Goods)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台百貨選物",
        "website": "https://www.skm.com.tw",
        "contact_email": "service@skm.com.tw",
        "contact_phone": "0800-008-801",
        "pain_point": "好好集專注發掘台灣在地風土好物，台南關廟五道陽光日曬養生麵極具故事性與年節送禮潛力。",
        "recommended_product": "台南關廟五道日曬 3Q 養生麵伴手禮盒（百貨專櫃／年節預購）",
    },
    {
        "product_line": "noodles",
        "company_name": "遠東 SOGO 百貨超市 (SOGO Fresh Mart)",
        "industry_key": "gift_supermarket",
        "region": "台北忠孝復興／全台",
        "website": "https://www.sogo.com.tw",
        "contact_email": "service@sogo.com.tw",
        "contact_phone": "02-2776-5555",
        "pain_point": "都會高端家庭客群喜愛天然無添加、久煮不爛的手工日曬蕎麥麵與節慶養生禮盒。",
        "recommended_product": "關廟五道日曬蕎麥／紅藜／黑芝麻麵（百貨超市直供）",
    },
    {
        "product_line": "noodles",
        "company_name": "富邦媒體科技股份有限公司 (momo 購物網食品館)",
        "industry_key": "gift_supermarket",
        "region": "台北／全台最大電商",
        "website": "https://www.momoshop.com.tw",
        "contact_email": "service@momo.com.tw",
        "contact_phone": "02-8512-7148",
        "pain_point": "常溫快煮／日曬乾麵為電商團購長青品類，箱購免運與三口味組合包轉單率極高。",
        "recommended_product": "關廟日曬養生麵電商箱購組（三口味任選・支援代發與團購）",
    },
    {
        "product_line": "noodles",
        "company_name": "博客來數位科技股份有限公司 (博客來美食館)",
        "industry_key": "organic_retail",
        "region": "台北／文青質感電商",
        "website": "https://www.books.com.tw",
        "contact_email": "service@books.com.tw",
        "contact_phone": "02-2653-5588",
        "pain_point": "客群偏好台灣在地職人食品與乾淨成分表，對紅藜、蕎麥、黑芝麻等養生麵接受度高。",
        "recommended_product": "旺萊 3Q 關廟五道日曬養生麵組（職人選品上架專案）",
    },
    {
        "product_line": "noodles",
        "company_name": "靜思人文志業股份有限公司 (Jing Si)",
        "industry_key": "veggie_fnb",
        "region": "花蓮／台北全台靜思書軒",
        "website": "https://www.jingsi.com",
        "contact_email": "service@jingsi.com",
        "contact_phone": "02-2898-9888",
        "pain_point": "全素淨斯飲食族群重視無添加、全穀物與天然日曬工法，需穩定且潔淨的台灣在地素食乾麵。",
        "recommended_product": "全素無添加關廟日曬蕎麥／紅藜／黑芝麻養生麵（OEM／聯名合作）",
    },
    {
        "product_line": "noodles",
        "company_name": "饗賓餐旅・果然匯蔬食宴 (Fruitful Food)",
        "industry_key": "veggie_fnb",
        "region": "桃園／全台指標蔬食連鎖",
        "website": "https://www.fruitfulfood.com.tw",
        "contact_email": "service@feastogether.com.tw",
        "contact_phone": "03-316-5880",
        "pain_point": "全台人氣蔬食自助餐品牌，兼營門市伴手禮與現煮麵食，需要耐煮 Q 彈的全素養生關廟麵。",
        "recommended_product": "關廟五道日曬養生麵（餐飲大包裝＋門市伴手禮聯名）",
    },
    {
        "product_line": "noodles",
        "company_name": "林百貨 (Hayashi Department Store 台南文創)",
        "industry_key": "gift_supermarket",
        "region": "台南中西區／指標文創伴手禮",
        "website": "https://www.hayashi.com.tw",
        "contact_email": "service@hayashi.com.tw",
        "contact_phone": "06-221-3000",
        "pain_point": "台南最具代表性的文化伴手禮據點，海內外旅客極愛採購「台南關廟日曬麵」質感禮盒。",
        "recommended_product": "台南在地關廟五道日曬養生麵文創禮盒（台南原廠直送）",
    },
    {
        "product_line": "noodles",
        "company_name": "養心茶樓蔬食飲茶 (Yang Shin Vegetarian)",
        "industry_key": "veggie_fnb",
        "region": "台北／人氣蔬食餐飲集團",
        "website": "https://www.ysvege.com",
        "contact_email": "service@ysvege.com",
        "contact_phone": "02-2542-8828",
        "pain_point": "蔬食餐飲與烘焙選品客群高度重視健康主食，常溫日曬養生麵適合門市加價購與年節禮盒。",
        "recommended_product": "旺萊 3Q 關廟日曬養生麵（全素無防腐劑・門市伴手禮專案）",
    },
    {
        "product_line": "noodles",
        "company_name": "無毒農友善環境安心水果／農產平台",
        "industry_key": "organic_retail",
        "region": "台北／全台安心農產電商",
        "website": "https://greenbox.tw",
        "contact_email": "service@greenbox.tw",
        "contact_phone": "02-2747-1088",
        "pain_point": "親子家庭與注重食安會員重視檢驗報告與無化學添加，常溫養生關廟麵極適合作為週配加購品。",
        "recommended_product": "關廟五道日曬蕎麥／紅藜／黑芝麻麵（安心農產團購專案）",
    },
    {
        "product_line": "noodles",
        "company_name": "台灣好農 (Wonderful Food)",
        "industry_key": "organic_retail",
        "region": "台北／全台農產電商",
        "website": "https://www.wonderfulfood.com.tw",
        "contact_email": "service@wonderfulfood.com.tw",
        "contact_phone": "02-8780-3000",
        "pain_point": "嚴選台灣在地特色農產加工品，台南關廟傳統日曬工法加上紅藜／蕎麥營養極具行銷賣點。",
        "recommended_product": "台南關廟 3Q 日曬養生麵三口味組合（產地直送合作）",
    },
    {
        "product_line": "noodles",
        "company_name": "愛買量販 (a.mart 遠百企業)",
        "industry_key": "gift_supermarket",
        "region": "新北／全台量販門市",
        "website": "https://www.fe-amart.com.tw",
        "contact_email": "service@fe-amart.com.tw",
        "contact_phone": "0800-822-888",
        "pain_point": "中元普渡、年節檔期與日常家庭採購對台灣關廟麵需求量大，養生穀物口味可拉高客單價。",
        "recommended_product": "旺萊關廟五道日曬養生麵量販包與禮盒裝",
    },
    {
        "product_line": "noodles",
        "company_name": "99 Ranch Market (美國大華超級市場)",
        "industry_key": "gift_supermarket",
        "region": "California / USA 連鎖亞洲超市",
        "website": "https://www.99ranch.com",
        "contact_email": "customerservice@tawa.com",
        "contact_phone": "",
        "pain_point": "北美華人與亞洲客群對「台灣台南關廟日曬麵」指名度極高，健康蕎麥與紅藜口味具高毛利外銷潛力。",
        "recommended_product": "Taiwan Guanmiao Sun-Dried Buckwheat & Red Quinoa Noodles (Export / OEM)",
    },
    {
        "product_line": "noodles",
        "company_name": "T&T Supermarket (加拿大太平洋大統華超市)",
        "industry_key": "gift_supermarket",
        "region": "Vancouver / Toronto, Canada",
        "website": "https://www.tntsupermarket.com",
        "contact_email": "customerservice@tntsupermarket.com",
        "contact_phone": "",
        "pain_point": "加拿大最大亞洲連鎖超市，台灣日曬關廟麵與養生拌麵常年熱銷，需 FDA/ISO22000 出口認證廠直供。",
        "recommended_product": "3Q Guanmiao Sun-Dried Health Noodles (Canada Export Supply)",
    },
    {
        "product_line": "noodles",
        "company_name": "YATA 一田百貨超市 (香港)",
        "industry_key": "gift_supermarket",
        "region": "Hong Kong / 香港百貨超市",
        "website": "https://www.yata.hk",
        "contact_email": "cs@yata.hk",
        "contact_phone": "",
        "pain_point": "香港消費者熱愛台灣古法關廟日曬麵，無添加、久煮不爛與養生黑芝麻／蕎麥風味深受家庭喜愛。",
        "recommended_product": "台灣關廟五道日曬養生麵（香港百貨超市外銷直供）",
    },
    # ==================== 4. 🍍 24個月純釀鮮果果醋 (25) ====================
    {
        "product_line": "vinegar",
        "company_name": "誠品生活・誠品知味 (Eslite Gourmet)",
        "industry_key": "wellness_channel",
        "region": "台北／全台文創通路",
        "website": "https://www.eslite.com",
        "contact_email": "service@eslite.com",
        "contact_phone": "02-6638-5168",
        "pain_point": "誠品知味主打台灣風土好食與職人釀造故事，需要 100% 台灣鮮果 24 個月純釀、無化學冰醋酸的精品果醋。",
        "recommended_product": "旺萊 24 個月陶甕純釀六大鮮果果醋（鳳梨／芒果／荔枝／蘋果／柳橙／水梨）",
    },
    {
        "product_line": "vinegar",
        "company_name": "老爺酒店集團 (Hotel Royal Group)",
        "industry_key": "resort_spa",
        "region": "台北／礁溪／知本／台南",
        "website": "https://www.hotelroyal.com.tw",
        "contact_email": "service@hotelroyal.com.tw",
        "contact_phone": "02-2542-3266",
        "pain_point": "度假飯店迎賓飲品、自助餐健康醋飲與大廳選品店，尋求具台南在地風土代表性的天然純釀鮮果果醋。",
        "recommended_product": "24 個月純釀六大鮮果果醋（飯店迎賓餐飲桶裝＋選品店精裝禮盒）",
    },
    {
        "product_line": "vinegar",
        "company_name": "涵碧樓大飯店 (The Lalu Sun Moon Lake)",
        "industry_key": "resort_spa",
        "region": "南投日月潭／頂級度假",
        "website": "https://www.thelalu.com.tw",
        "contact_email": "service@thelalu.com.tw",
        "contact_phone": "049-285-5311",
        "pain_point": "頂級養生度假飯店與 SPA 賓客重視天然發酵健康飲品，忌諱市售高糖香精調和醋。",
        "recommended_product": "古法陶甕 24 個月純釀鮮果果醋（0 化學冰醋酸・SPA 迎賓與禮盒聯名）",
    },
    {
        "product_line": "vinegar",
        "company_name": "雲朗觀光集團 (LDC Hotels & Resorts)",
        "industry_key": "resort_spa",
        "region": "台北／全台星級飯店",
        "website": "https://www.ldchotels.com",
        "contact_email": "service@ldchotels.com",
        "contact_phone": "02-2998-6788",
        "pain_point": "旗下君品、雲品與翰品酒店強調永續與台灣在地物產入菜／佐餐，需要品質穩定的天然純釀水果醋。",
        "recommended_product": "台灣六大鮮果 24 個月純釀果醋（佐餐調飲＋宴會伴手禮合作）",
    },
    {
        "product_line": "vinegar",
        "company_name": "昇恆昌免稅商店 (Ever Rich Duty Free)",
        "industry_key": "duty_free_gift",
        "region": "台北／全台機場免稅",
        "website": "https://www.everrich.com",
        "contact_email": "service@everrich.com.tw",
        "contact_phone": "0800-098-668",
        "pain_point": "國際旅客特別鍾愛「台灣鳳梨、愛文芒果、玉荷包荔枝」風味伴手禮，需要高品質常溫禮盒與完整出口檢驗。",
        "recommended_product": "台灣金鑽鳳梨／芒果／荔枝 24 個月純釀果醋精品禮盒（支援機場免稅專供）",
    },
    {
        "product_line": "vinegar",
        "company_name": "康是美生活藥妝 (COSMED)",
        "industry_key": "wellness_channel",
        "region": "台北／全台連鎖藥妝",
        "website": "https://www.cosmed.com.tw",
        "contact_email": "service@cosmed.com.tw",
        "contact_phone": "0800-005-665",
        "pain_point": "女性美容保養與消化代謝飲品市場快速成長，消費者偏好天然發酵、無人工色素與防腐劑的純釀果醋。",
        "recommended_product": "24 個月古法純釀六大鮮果果醋（輕保養飲品專案／OEM 貼牌代工）",
    },
    {
        "product_line": "vinegar",
        "company_name": "義美生機／義美食品通路採購 (I-MEI Foods)",
        "industry_key": "wellness_channel",
        "region": "台北／全台門市",
        "website": "https://www.imeifoods.com.tw",
        "contact_email": "service@imeifoods.com.tw",
        "contact_phone": "0800-255-999",
        "pain_point": "重視台灣農產契作與潔淨標章（Clean Label），尋求 100% 純鮮果發酵、無化學合成醋酸的優質果醋合作夥伴。",
        "recommended_product": "台灣鮮果 24 個月陶甕純釀果醋（原液供應／聯名合作／OEM 代工）",
    },
    {
        "product_line": "vinegar",
        "company_name": "長榮空廚／長榮樂e購伴手禮 (EVA Sky Shop)",
        "industry_key": "duty_free_gift",
        "region": "桃園／航空禮品通路",
        "website": "https://www.egsc.com.tw",
        "contact_email": "service@egsc.com.tw",
        "contact_phone": "03-351-6888",
        "pain_point": "航空貴賓室養生飲品與機上宅配禮盒，需要具備台灣水果特色、品質獲 ISO22000/HACCP 認證的純釀果醋。",
        "recommended_product": "24 個月純釀六大鮮果果醋（貴賓室佐餐＋企業節慶禮盒專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "Mia C'bon 頂級超市 (原 Jasons)",
        "industry_key": "wellness_channel",
        "region": "台北／全台高端精品超市",
        "website": "https://www.miacbon.com.tw",
        "contact_email": "service@miacbon.com.tw",
        "contact_phone": "0809-001-365",
        "pain_point": "精品超市客群偏好天然發酵、0 化學冰醋酸的台灣在地鮮果純釀果醋作為佐餐與日常保養飲品。",
        "recommended_product": "旺萊 24 個月陶甕純釀六大鮮果果醋（鳳梨／芒果／荔枝精品瓶裝）",
    },
    {
        "product_line": "vinegar",
        "company_name": "晶英酒店集團 (Silks Place 台南／蘭城／太魯閣)",
        "industry_key": "resort_spa",
        "region": "台南／宜蘭／花蓮五星飯店",
        "website": "https://www.silksplace.com",
        "contact_email": "service@silksplace.com",
        "contact_phone": "06-213-6290",
        "pain_point": "台南晶英與各館強調結合在地風土物產，24 個月純釀金鑽鳳梨與愛文芒果果醋極適合作為迎賓飲與伴手禮。",
        "recommended_product": "24 個月純釀鮮果果醋（飯店迎賓調飲＋大廳選品店禮盒）",
    },
    {
        "product_line": "vinegar",
        "company_name": "福容大飯店連鎖集團 (Fullon Hotels)",
        "industry_key": "resort_spa",
        "region": "台北／全台 18 館連鎖飯店",
        "website": "https://www.fullon-hotels.com.tw",
        "contact_email": "service@fullon-hotels.com.tw",
        "contact_phone": "0800-455-588",
        "pain_point": "全台觀光與商務據點眾多，宴會餐飲與年節伴手禮盒需要具差異化且健康的台灣純釀鮮果醋飲。",
        "recommended_product": "六大鮮果 24 個月純釀果醋（餐飲營業裝＋節慶聯名禮盒）",
    },
    {
        "product_line": "vinegar",
        "company_name": "寒舍餐旅管理顧問股份有限公司 (My Humble House)",
        "industry_key": "resort_spa",
        "region": "台北／礁溪五星飯店集團",
        "website": "https://www.mhh-group.com",
        "contact_email": "service@mhh-group.com",
        "contact_phone": "02-6631-8000",
        "pain_point": "旗下艾美、喜來登與礁溪寒沐重視養生迎賓飲與頂級禮盒選品，追求 100% 純釀無化學添加品質。",
        "recommended_product": "24 個月陶甕純釀鮮果果醋（溫泉迎賓醋飲＋精緻伴手禮盒）",
    },
    {
        "product_line": "vinegar",
        "company_name": "凱撒飯店連鎖 (Caesar Park Hotels)",
        "industry_key": "resort_spa",
        "region": "台北／墾丁／板橋連鎖",
        "website": "https://www.caesarpark.com.tw",
        "contact_email": "service@caesarpark.com.tw",
        "contact_phone": "02-2311-5151",
        "pain_point": "墾丁凱撒等度假據點重視南台灣熱帶鮮果特色飲品，鳳梨與芒果純釀醋飲深獲國內外旅客青睞。",
        "recommended_product": "金鑽鳳梨／愛文芒果 24 個月純釀果醋（度假飯店專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "長榮國際連鎖酒店 (Evergreen Laurel Hotels)",
        "industry_key": "resort_spa",
        "region": "台中／礁溪／台南五星飯店",
        "website": "https://www.evergreen-hotels.com",
        "contact_email": "service@evergreen-hotels.com",
        "contact_phone": "04-2313-9988",
        "pain_point": "台糖長榮酒店（台南）與礁溪鳳凰酒店注重在地養生飲品與中秋／春節企業禮盒開發。",
        "recommended_product": "24 個月純釀六大鮮果果醋禮盒（企業送禮／飯店選品）",
    },
    {
        "product_line": "vinegar",
        "company_name": "台灣屈臣氏個人用品商店 (Watsons Taiwan)",
        "industry_key": "wellness_channel",
        "region": "台北／全台逾 580 家藥妝",
        "website": "https://www.watsons.com.tw",
        "contact_email": "service@watsons.com.tw",
        "contact_phone": "0800-051-148",
        "pain_point": "機能保養與美妍輕飲品類需求大增，消費者傾向選擇 0 化學醋酸、天然發酵的水果醋產品。",
        "recommended_product": "24 個月純釀鮮果果醋（美妍保養飲品專案／OEM 代工）",
    },
    {
        "product_line": "vinegar",
        "company_name": "寶雅國際股份有限公司 (POYA 寶雅生活館)",
        "industry_key": "wellness_channel",
        "region": "台南／全台逾 380 家門市",
        "website": "https://www.poya.com.tw",
        "contact_email": "service@poya.com.tw",
        "contact_phone": "0800-033-168",
        "pain_point": "總部位於台南且女性客群占比高，天然果醋飲與氣泡醋調飲屬於高回購健康飲品。",
        "recommended_product": "六大鮮果 24 個月純釀果醋（台南在地原廠直供・通路專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "采盟免稅店 (Tasa Meng Duty Free)",
        "industry_key": "duty_free_gift",
        "region": "桃園機場第二航廈／免稅通路",
        "website": "https://www.tasameng.com.tw",
        "contact_email": "service@tasameng.com.tw",
        "contact_phone": "0800-001-699",
        "pain_point": "機場國際旅客鍾愛台灣熱帶水果伴手禮，24 個月純釀鳳梨／芒果／荔枝果醋具高辨識度與送禮體面感。",
        "recommended_product": "台灣鮮果 24 個月純釀果醋機場精品禮盒（附多語系介紹）",
    },
    {
        "product_line": "vinegar",
        "company_name": "中華航空 eMall 空中商城 (China Airlines)",
        "industry_key": "duty_free_gift",
        "region": "桃園／航空免稅與宅配禮品",
        "website": "https://eshop.china-airlines.com",
        "contact_email": "service@china-airlines.com",
        "contact_phone": "02-412-9000",
        "pain_point": "機上誌與會員哩程兌換商城持續招募台灣在地得獎與職人純釀特色伴手禮。",
        "recommended_product": "24 個月古法陶甕純釀六大鮮果果醋精裝禮盒",
    },
    {
        "product_line": "vinegar",
        "company_name": "健康食彩生鮮超市 (Healthy Food)",
        "industry_key": "wellness_channel",
        "region": "台北／全台生機連鎖",
        "website": "https://www.healthyfood.com.tw",
        "contact_email": "service@healthyfood.com.tw",
        "contact_phone": "02-2700-8818",
        "pain_point": "注重無農藥與天然釀造的生機客群，極度排斥化學合成醋酸，偏好長時間自然發酵純釀果醋。",
        "recommended_product": "24 個月純釀六大鮮果果醋（潔淨成分・生機超市專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "奇美食品幸福工廠／奇美伴手禮採購",
        "industry_key": "duty_free_gift",
        "region": "台南／全台觀光與禮品通路",
        "website": "https://www.chimeifood.com.tw",
        "contact_email": "service@chimeifood.com.tw",
        "contact_phone": "06-269-8588",
        "pain_point": "台南指標食品觀光與伴手禮企業，適合異業聯名或選品合作推廣台南在地鳳梨與芒果純釀果醋。",
        "recommended_product": "台南鮮果 24 個月純釀果醋（在地聯名禮盒／OEM 合作）",
    },
    {
        "product_line": "vinegar",
        "company_name": "大樹醫藥股份有限公司 (大樹連鎖藥局)",
        "industry_key": "wellness_channel",
        "region": "桃園／全台逾 350 家藥局",
        "website": "https://www.greattree.com.tw",
        "contact_email": "service@greattree.com.tw",
        "contact_phone": "0800-288-233",
        "pain_point": "保健飲品與促進代謝機能食品需求強勁，純釀水果醋不含人工甜味劑與防腐劑，契合藥局養生選品。",
        "recommended_product": "24 個月陶甕純釀鮮果果醋（藥局養生禮盒與健康飲品專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "杏一醫療用品股份有限公司 (MedFirst)",
        "industry_key": "wellness_channel",
        "region": "桃園／全台醫療保健門市",
        "website": "https://www.medfirst.com.tw",
        "contact_email": "service@medfirst.com.tw",
        "contact_phone": "0800-028-328",
        "pain_point": "銀髮與康復養生客群重視溫和不刺激的發酵健康飲品，24 個月熟陳果醋口感圓潤不嗆喉。",
        "recommended_product": "24 個月純釀蘋果／水梨／鳳梨果醋（溫潤養生專案）",
    },
    {
        "product_line": "vinegar",
        "company_name": "Pinkoi 亞洲設計購物網站（台灣好食選品）",
        "industry_key": "duty_free_gift",
        "region": "台北／台港澳日泰跨境電商",
        "website": "https://www.pinkoi.com",
        "contact_email": "service@pinkoi.com",
        "contact_phone": "",
        "pain_point": "跨境伴手禮與節慶禮盒買家熱衷台灣職人小農純釀果醋，尤其日本與香港買家對愛文芒果與荔枝醋極有興趣。",
        "recommended_product": "台灣六大鮮果 24 個月純釀果醋設計禮盒（跨境選品合作）",
    },
    {
        "product_line": "vinegar",
        "company_name": "NTUC FairPrice Finest (新加坡精品超市)",
        "industry_key": "wellness_channel",
        "region": "Singapore / 東南亞精品超市",
        "website": "https://www.fairprice.com.sg",
        "contact_email": "general.feedback@fairprice.com.sg",
        "contact_phone": "",
        "pain_point": "新加坡健康飲品市場高度肯定台灣天然發酵水果醋（鳳梨／蘋果／芒果），且具備清真與 ISO22000 出口優勢。",
        "recommended_product": "24-Month Naturally Fermented Taiwan Fruit Vinegar (Singapore Export Supply)",
    },
    {
        "product_line": "vinegar",
        "company_name": "Kaldi Coffee Farm / Camel Coffee Co. (日本輸入食品)",
        "industry_key": "duty_free_gift",
        "region": "Tokyo, Japan / 日本連鎖進口食品",
        "website": "https://www.kaldi.co.jp",
        "contact_email": "info@kaldi.co.jp",
        "contact_phone": "",
        "pain_point": "日本「台灣フェア（台灣展）」極度熱銷鳳梨、芒果、荔枝等台灣果物飲品與健康黑醋／果醋。",
        "recommended_product": "24-Month Aged Taiwan Pineapple & Mango Fruit Vinegar (Japan Import / OEM)",
    },
    # ==================== 5. 🍶 職人酒品與醇化科技 (10) ====================
    {
        "product_line": "spirits",
        "company_name": "橡木桶洋酒股份有限公司 (Drinks.com.tw)",
        "industry_key": "spirits_dist",
        "region": "台北／全台連鎖酒專",
        "website": "https://www.drinks.com.tw",
        "contact_email": "service@drinks.com.tw",
        "contact_phone": "02-2536-8261",
        "pain_point": "全台最大連鎖洋酒專賣通路，尋求具高度台灣風土差異化、話題性強的特色清酒與在地風味威士忌。",
        "recommended_product": "一起醉・台灣 147 香米清酒 ＋ 強蒡威士忌 ＋ Spinning Sufi 專利液體醇化裝置",
    },
    {
        "product_line": "spirits",
        "company_name": "酒條通洋酒股份有限公司 (609 洋酒連鎖)",
        "industry_key": "spirits_dist",
        "region": "台北／全台逾 60 門市",
        "website": "https://www.609.com.tw",
        "contact_email": "service@609.com.tw",
        "contact_phone": "02-2523-0609",
        "pain_point": "連鎖酒專門市客群對高 CP 值特色清酒與台灣在地風味威士忌接受度高，需要具故事性與品飲亮點的新品。",
        "recommended_product": "一起醉 147 香米清酒（五段果香層次）＋ 強蒡牛蒡威士忌",
    },
    {
        "product_line": "spirits",
        "company_name": "台北圓山大飯店（餐飲酒水部）",
        "industry_key": "hotel_bar",
        "region": "台北／國宴指標五星飯店",
        "website": "https://www.grand-hotel.org",
        "contact_email": "service@grand-hotel.org",
        "contact_phone": "02-2886-8888",
        "pain_point": "接待國際貴賓與中式宴席極重視「台灣風土代表性酒款」與專屬聯名紀念酒禮盒。",
        "recommended_product": "一起醉・台灣 147 香米清酒 ＋ 強蒡威士忌（國宴佐餐／專屬聯名酒標 OEM）",
    },
    {
        "product_line": "spirits",
        "company_name": "台北萬豪酒店（餐飲與酒水採購部）",
        "industry_key": "hotel_bar",
        "region": "台北大直／國際五星飯店",
        "website": "https://www.taipeimarriott.com.tw",
        "contact_email": "info@taipeimarriott.com.tw",
        "contact_phone": "02-8502-9999",
        "pain_point": "高空酒吧 INGE'S 與日料／中餐廳持續尋求台灣在地精品酒款與桌邊品酒體驗亮點。",
        "recommended_product": "一起醉 147 香米清酒 ＋ Spinning Sufi 桌邊液體醇化展演合作",
    },
    {
        "product_line": "spirits",
        "company_name": "乾杯股份有限公司（酒水採購部）",
        "industry_key": "hotel_bar",
        "region": "台北／全台燒肉與日料集團",
        "website": "https://www.kanpai.com.tw",
        "contact_email": "service@kanpai.com.tw",
        "contact_phone": "02-2776-3460",
        "pain_point": "旗下老乾杯、和牛47與黑毛屋重視清酒與威士忌搭餐體驗，台灣 147 香米清酒與牛蒡威士忌極具佐餐賣點。",
        "recommended_product": "一起醉 147 香米清酒（搭海鮮／和牛）＋ 強蒡威士忌（Highball 專屬）",
    },
    {
        "product_line": "spirits",
        "company_name": "昇恆昌免稅商店（酒類商品採購部）",
        "industry_key": "duty_free_spirits",
        "region": "台北／桃園機場免稅酒專",
        "website": "https://www.everrich.com",
        "contact_email": "service@everrich.com.tw",
        "contact_phone": "0800-098-668",
        "pain_point": "機場免稅酒類區最缺具台灣在地農產故事（高雄147香米、台南牛蒡）且獲 TWSA 肯定的精品伴手酒。",
        "recommended_product": "一起醉 147 香米清酒 ＋ 強蒡威士忌（機場免稅精裝禮盒）",
    },
    {
        "product_line": "spirits",
        "company_name": "采盟免稅店（酒品與禮賓採購部）",
        "industry_key": "duty_free_spirits",
        "region": "桃園機場第二航廈／免稅酒區",
        "website": "https://www.tasameng.com.tw",
        "contact_email": "service@tasameng.com.tw",
        "contact_phone": "0800-001-699",
        "pain_point": "國際旅客鍾愛台灣特色烈酒與清酒禮盒，同時對創新物理醇化醒酒器充滿好奇與送禮需求。",
        "recommended_product": "強蒡威士忌 ＋ 一起醉 147 香米清酒 ＋ Spinning Sufi 醇化禮盒組",
    },
    {
        "product_line": "spirits",
        "company_name": "遠東都會 city'super（酒窖與酒類採購部）",
        "industry_key": "spirits_dist",
        "region": "台北／全台高端百貨酒窖",
        "website": "https://www.citysuper.com.tw",
        "contact_email": "service@citysuper.com.tw",
        "contact_phone": "0809-070-010",
        "pain_point": "百貨頂級酒窖客群偏好小批量職人釀造、具明確品飲層次與台灣風土故事的清酒及特色威士忌。",
        "recommended_product": "一起醉・台灣 147 香米清酒 ＋ 強蒡威士忌（百貨酒窖選品）",
    },
    {
        "product_line": "spirits",
        "company_name": "微風超市 Breeze Super（酒類採購部）",
        "industry_key": "spirits_dist",
        "region": "台北／精品百貨酒水專區",
        "website": "https://www.breezesuper.com",
        "contact_email": "service@breeze.com.tw",
        "contact_phone": "02-6600-8888",
        "pain_point": "高端自飲與商務送禮客群重視獨特風味與質感包裝，Spinning Sufi 現場醇化試飲活動轉單率高。",
        "recommended_product": "一起醉 147 香米清酒 ＋ 強蒡威士忌 ＋ Spinning Sufi 現場品評專案",
    },
    {
        "product_line": "spirits",
        "company_name": "晶華國際酒店（餐飲酒水部）",
        "industry_key": "hotel_bar",
        "region": "台北／五星飯店酒吧與日料",
        "website": "https://www.regenttaiwan.com",
        "contact_email": "rsvn@regenttaipei.com",
        "contact_phone": "02-2523-8000",
        "pain_point": "三燔本家、晶華軒與上庭酒廊持續尋找具台灣代表性的佐餐清酒與特色威士忌聯名酒款。",
        "recommended_product": "一起醉 147 香米清酒 ＋ 強蒡威士忌 ＋ Spinning Sufi 醇化科技",
    },
]


def _tw_now_str() -> str:
    return datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M:%S")


def resolve_product_line(lead: Dict[str, Any]) -> str:
    pl = str(lead.get("product_line") or "").strip().lower()
    if pl in PRODUCT_LINE_LABELS:
        return pl
    ind = str(lead.get("industry_key") or "").strip().lower()
    return INDUSTRY_TO_PRODUCT_LINE.get(ind, "machine")


def generate_outreach_email(lead: Dict[str, Any]) -> Dict[str, str]:
    """Generate tailored B2B outreach email for each of the 4 Wang Lai product lines."""
    pl = resolve_product_line(lead)
    comp = lead.get("company_name") or ("Valued Partner" if pl == "machine" else "貴公司")

    if pl == "machine":
        pain = lead.get("pain_point") or "Conventional 3-ply spiral paper straw machines suffer from high 5000W+ energy consumption, glue-tank maintenance, and large drying ovens."
        rec = lead.get("recommended_product") or "Bossway 1200W Glue-Free One-Piece Paper Straw Forming Machine (Turnkey Line & Patent Licensing)"
        subject = f"Patented 1200W Glue-Free Paper Straw Machine (No Drying Oven, -75% Power) — Partnership Proposal for {comp}"
        body_html = f"""
<div style="font-family:'Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.7;border:1px solid #dbe7e0;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#0f3d2e,#15803d);color:#ffffff;padding:24px 28px;">
    <div style="font-size:11px;letter-spacing:1.2px;opacity:.88;text-transform:uppercase;">TAIWAN WANG LAI BIOTECH CO., LTD. · PATENTED MACHINERY DIVISION</div>
    <h2 style="margin:6px 0 0;font-size:20px;">1200W Glue-Free One-Piece Paper Straw Forming Machine</h2>
  </div>
  <div style="padding:26px 28px;background:#ffffff;">
    <p style="margin-top:0;">Dear <strong>{comp}</strong> Team,</p>
    <p>We are <strong>Taiwan Wang Lai Biotech Co., Ltd.</strong>, the patented equipment developer in Taiwan behind the globally unique <strong>Bossway Single-Sheet Glue-Free Paper Straw Forming Machine</strong>.</p>
    <div style="background:#f0fdf4;border-left:4px solid #15803d;padding:13px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#14532d;">
      <strong>Industry Challenge:</strong> {pain}<br/>
      <strong>Proposed Equipment Solution:</strong> {rec}
    </div>
    <p><strong>Why Machinery Buyers &amp; Distributors Switch to Our 1200W Line:</strong></p>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>Only 1,200W Rated Power (-75% Energy Savings):</strong> Eliminates 5,000W+ spiral winders and energy-hungry drying tunnels completely.</li>
      <li><strong>0% Glue &amp; Single-Sheet Forming:</strong> Forms rigid 8mm / 13mm straws from 1 continuous paper strip via thermo-pressing + water-cooling — zero glue tanks, zero cleanup downtime.</li>
      <li><strong>70% Smaller Footprint (700 × 150 cm):</strong> Built with 100% food-grade stainless steel and touchscreen HMI, ready for EU/US/Japan food-contact standards.</li>
      <li><strong>Output Quality That Sells Itself:</strong> Straws produced on this machine stay rigid for 8+ hours (0% PFAS, OK compost HOME &amp; FLUSTIX compliant).</li>
    </ul>
    <p style="margin:20px 0;">
      <a href="https://wanglai.onrender.com/en/machine" style="display:inline-block;background:#15803d;color:#ffffff;text-decoration:none;padding:11px 22px;border-radius:999px;font-weight:bold;font-size:14px;">⚙️ View 1200W Machine 3D Video &amp; Technical Specs →</a>
    </p>
    <p>Would you be open to receiving our full machine dossier (output capacity, floor layout, ROI comparison, and turnkey pricing)? Simply reply directly to this email.</p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>Taiwan Wang Lai Biotech Co., Ltd. (台灣旺萊生技股份有限公司)</strong><br/>
      Chairman Chi-Sheng Huang ｜ Export Desk: tw09090911@gmail.com ｜ Tel: +886-6-6528528<br/>
      5F, No. 161, Jiabei Rd., Jiali Dist., Tainan City, Taiwan ｜ <a href="https://wanglai.onrender.com/en/machine" style="color:#15803d;">Machine Specs &amp; Quote</a>
    </p>
  </div>
</div>
""".strip()
        return {"subject": subject, "body_html": body_html}

    if pl == "straw":
        pain = lead.get("pain_point") or "一般螺旋紙吸管泡不到 30 分鐘就軟化、滿口紙漿味，且不易戳破飲料封膜。"
        rec = lead.get("recommended_product") or "8mm / 13mm 無膠專利防水紙吸管（耐泡 8 小時以上）"
        subject = f"【耐泡 8 小時不軟爛】台灣專利 0% 膠水防水紙吸管免費實測樣品提案 — 致 {comp}"
        body_html = f"""
<div style="font-family:'Microsoft JhengHei','Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #dbe7e0;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#0f3d2e,#15803d);color:#ffffff;padding:22px 26px;">
    <div style="font-size:12px;letter-spacing:1px;opacity:.88;">TAIWAN WANG LAI BIOTECH · 專利無膠紙吸管事業部</div>
    <h2 style="margin:6px 0 0;font-size:20px;">🧋 實測耐泡 8 小時｜0% 白膠・0% PFAS 一體成型紙吸管</h2>
  </div>
  <div style="padding:24px 26px;background:#ffffff;">
    <p style="margin-top:0;"><strong>{comp} 採購暨品牌永續團隊 您好：</strong></p>
    <p>我們是深耕台灣台南的<strong>台灣旺萊生技股份有限公司</strong>，獨家擁有 Bossway「單張原紙熱壓一體成型」多國專利，徹底解決傳統紙吸管軟爛與膠水異味痛點：</p>
    <div style="background:#f0fdf4;border-left:4px solid #15803d;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#14532d;">
      <strong>🎯 專案切入點：</strong>{pain}<br/>
      <strong>✨ 建議導入方案：</strong>{rec}
    </div>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>實測耐泡 8 小時以上：</strong>從早喝到晚依然挺立不散開，徹底消除門市客訴。</li>
      <li><strong>0% 化學白膠・0% 塑膠淋膜・0% PFAS：</strong>單張食品級原紙一體成型，無紙味不干擾茶香與咖啡香。</li>
      <li><strong>全規格＋強化斜口：</strong>8mm（咖啡／果汁／手搖茶飲）、13mm（珍奶／配料一戳即破封膜），支援雷射雕刻品牌 LOGO。</li>
      <li><strong>八大國際環保認證：</strong>通過歐盟 OK compost HOME 家庭堆肥、FLUSTIX、美國 FDA、ISO22000 等認證。</li>
    </ul>
    <p>我們誠摯邀請您<strong>免費申請實體樣品包</strong>進行 8 小時耐泡與封膜穿刺實測！歡迎直接回覆本信，或加入官方 LINE 由專人即時服務：</p>
    <p style="margin:18px 0;">
      <a href="https://wanglai.onrender.com/products" style="display:inline-block;background:#15803d;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;margin-right:8px;">🧋 查看規格與 8h 耐泡實測 →</a>
      <a href="https://lin.ee/uocyRne" style="display:inline-block;background:#06c755;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;">💬 官方 LINE (@742mmdwz)</a>
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>台灣旺萊生技股份有限公司</strong>｜董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>
      台南市佳里區六安里佳北路161號5F ｜ 信箱：tw09090911@gmail.com
    </p>
  </div>
</div>
""".strip()
        return {"subject": subject, "body_html": body_html}

    if pl == "noodles":
        pain = lead.get("pain_point") or "現代通路與消費者高度重視無添加、古法日曬與高纖全穀物主食，一般快煮麵容易軟爛缺乏嚼勁。"
        rec = lead.get("recommended_product") or "旺萊 3Q 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻三款・禮盒與通路批發）"
        subject = f"【台南關廟古法五道日曬】3Q 彈牙養生蕎麥／紅藜／黑芝麻麵・通路與禮盒合作提案 — 致 {comp}"
        body_html = f"""
<div style="font-family:'Microsoft JhengHei','Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #fde68a;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#78350f,#b45309);color:#ffffff;padding:22px 26px;">
    <div style="font-size:12px;letter-spacing:1px;opacity:.9;">TAIWAN WANG LAI BIOTECH · 台南在地農產養生食品事業部</div>
    <h2 style="margin:6px 0 0;font-size:20px;">🍜 關廟五道日曬 3Q 養生麵｜蕎麥・紅藜・黑芝麻</h2>
  </div>
  <div style="padding:24px 26px;background:#ffffff;">
    <p style="margin-top:0;"><strong>{comp} 採購與商品開發團隊 您好：</strong></p>
    <p>我們是深耕台灣台南的<strong>台灣旺萊生技股份有限公司</strong>。堅持承襲台南關廟天然陽光「五道翻面日曬」工法，打造久煮不爛、Q 彈爽口的<strong>3Q 關廟日曬養生麵系列</strong>：</p>
    <div style="background:#fffbeb;border-left:4px solid #d97706;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#78350f;">
      <strong>🎯 通路切入點：</strong>{pain}<br/>
      <strong>✨ 建議合作方案：</strong>{rec}
    </div>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>古法五道陽光自然日曬：</strong>非高溫烘乾，麵體自然熟成、久煮不糊湯，呈現絕佳 3Q 彈牙口感。</li>
      <li><strong>三大黃金養生口味：</strong>嚴選<strong>黃金蕎麥</strong>（高纖清爽）、<strong>台灣紅藜</strong>（穀類紅寶石營養）、<strong>醇香黑芝麻</strong>（濃郁養生）。</li>
      <li><strong>無防腐劑・全素可食・常溫好保存：</strong>符合 ISO 22000 / HACCP 食品安全管理，非常適合生機超市、百貨選品、蔬食餐廳與企業節慶禮盒。</li>
      <li><strong>彈性合作模式：</strong>支援通路直供上架、團購批發、餐飲大包裝與品牌禮盒 OEM 客製。</li>
    </ul>
    <p>我們非常樂意<strong>免費寄送三口味試吃樣品組</strong>供貴司團隊品評！歡迎直接回覆本信，或加入官方 LINE 洽詢報價：</p>
    <p style="margin:18px 0;">
      <a href="https://wanglai.onrender.com/products" style="display:inline-block;background:#b45309;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;margin-right:8px;">🍜 查看關廟日曬麵完整介紹 →</a>
      <a href="https://lin.ee/uocyRne" style="display:inline-block;background:#06c755;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;">💬 官方 LINE (@742mmdwz)</a>
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>台灣旺萊生技股份有限公司</strong>｜董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>
      台南市佳里區六安里佳北路161號5F ｜ 信箱：tw09090911@gmail.com
    </p>
  </div>
</div>
""".strip()
        return {"subject": subject, "body_html": body_html}

    if pl == "spirits":
        pain = lead.get("pain_point") or "酒類通路與星級餐飲持續尋找具備台灣在地風土故事、高辨識度與差異化品飲體驗的特色清酒、威士忌與醇化科技。"
        rec = lead.get("recommended_product") or "一起醉・台灣 147 香米清酒 ＋ 強蒡威士忌 ＋ Spinning Sufi 專利液體醇化裝置"
        subject = f"【台灣職人精釀・預約品評】一起醉 147 香米清酒 × 強蒡威士忌 × 專利液體醇化合作提案 — 致 {comp} 酒品採購團隊"
        body_html = f"""
<div style="font-family:'Microsoft JhengHei','Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #d4a84f;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#0c1714,#1a332b);color:#f3d692;padding:24px 28px;border-bottom:2px solid #d4a84f;">
    <div style="font-size:11px;letter-spacing:1.2px;opacity:.9;">TAIWAN WANG LAI BIOTECH · 職人酒品與專利液體醇化事業部</div>
    <h2 style="margin:6px 0 0;font-size:20px;color:#ffffff;">🍶 一起醉 147 香米清酒 × 🥃 強蒡威士忌 × 🌀 物理醇化科技</h2>
  </div>
  <div style="padding:24px 26px;background:#ffffff;">
    <p style="margin-top:0;"><strong>{comp} 酒品暨餐飲採購團隊 您好：</strong></p>
    <p>我們是深耕台灣台南、擁有 <strong>30 年台・日・比利時跨國釀造技術底蘊</strong> 的<strong>台灣旺萊生技股份有限公司</strong>（作品獲 TWSA 台灣酒類盲飲評鑑肯定）。特此向貴司酒類部門呈上我們最具台灣風土差異化的三大主力品項：</p>
    <div style="background:#fdf8ec;border-left:4px solid #b8862b;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#5c400a;">
      <strong>🎯 合作切入點：</strong>{pain}<br/>
      <strong>✨ 推薦評估品項：</strong>{rec}
    </div>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>🍶 一起醉・台灣 147 香米清酒（15° / 750ml）：</strong>嚴選高雄大寮 147 號香米與金磁化水單一酵母精釀，展現「清梨 → 蘋果、荔枝、白桃 → 柔和梅香」五段果香層次，冰飲／溫飲皆宜，絕配日料與台菜海鮮。</li>
      <li><strong>🥃 強蒡威士忌（43° / 700ml｜台南在地牛蒡精釀）：</strong>將富含菊粉與天然多酚的台南黃金牛蒡精華融入經典熟成威士忌，入口溫潤不嗆辣、極具市場差異化與禮賓話題度。</li>
      <li><strong>🌀 Spinning Sufi 專利液體醇化裝置：</strong>100% 純物理動能旋轉（澤爾多維奇效應），附實驗室醇化前後數據報告，適合酒吧／飯店桌邊展演與提升酒液圓潤度。</li>
      <li><strong>🎁 彈性 B2B 合作：</strong>支援通路批發、星級飯店酒單、機場免稅伴手禮、企業節慶專屬酒標與聯名 OEM 開發。</li>
    </ul>
    <p>我們已備妥專屬酒品介紹專頁（含實拍酒款、風味筆記、TWSA 得獎紀錄與實驗室數據），誠摯邀請貴司酒類部門<strong>預約品評試飲</strong>：</p>
    <p style="margin:18px 0;">
      <a href="https://wanglai.onrender.com/spirits" style="display:inline-block;background:#0c1714;color:#f3d692;text-decoration:none;padding:11px 20px;border-radius:999px;font-weight:bold;font-size:14px;margin:0 6px 8px 0;border:1px solid #d4a84f;">🍶 檢視職人酒品與醇化專頁 →</a>
      <a href="https://youtube.com/shorts/sfqb0z2oV0o" style="display:inline-block;background:#dc2626;color:#ffffff;text-decoration:none;padding:11px 18px;border-radius:999px;font-weight:bold;font-size:14px;margin:0 6px 8px 0;">▶ 觀看一起醉 20 秒實拍影片</a>
      <a href="https://lin.ee/uocyRne" style="display:inline-block;background:#06c755;color:#ffffff;text-decoration:none;padding:11px 18px;border-radius:999px;font-weight:bold;font-size:14px;margin:0 0 8px 0;">💬 官方 LINE (@742mmdwz)</a>
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:18px 0;" />
    <p style="font-size:12px;color:#b91c1c;font-weight:bold;margin:0 0 8px;">🔞 禁止酒駕 ｜ 未滿十八歲請勿飲酒 ｜ 飲酒過量，有害健康</p>
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>台灣旺萊生技股份有限公司</strong>｜董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>
      台南市佳里區六安里佳北路161號5F ｜ 信箱：tw09090911@gmail.com
    </p>
  </div>
</div>
""".strip()
        return {"subject": subject, "body_html": body_html}

    # Default: vinegar (🍍 24個月純釀六大鮮果果醋)
    pain = lead.get("pain_point") or "市售果醋多為化學冰醋酸或香精調和，高端通路與養生客群急需真正 100% 鮮果長期發酵的純釀果醋。"
    rec = lead.get("recommended_product") or "旺萊 24 個月陶甕純釀六大鮮果果醋（鳳梨／芒果／荔枝／蘋果／柳橙／水梨）"
    subject = f"【24 個月陶甕純釀・0 化學冰醋酸】台灣六大鮮果果醋・通路／伴手禮／OEM 試飲提案 — 致 {comp}"
    body_html = f"""
<div style="font-family:'Microsoft JhengHei','Segoe UI',Arial,sans-serif;max-width:650px;margin:0 auto;color:#1e293b;line-height:1.75;border:1px solid #fed7aa;border-radius:14px;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#9a3412,#ea580c);color:#ffffff;padding:22px 26px;">
    <div style="font-size:12px;letter-spacing:1px;opacity:.9;">TAIWAN WANG LAI BIOTECH · 職人純釀鮮果果醋事業部</div>
    <h2 style="margin:6px 0 0;font-size:20px;">🍍 24 個月古法陶甕純釀｜台灣六大鮮果健康果醋</h2>
  </div>
  <div style="padding:24px 26px;background:#ffffff;">
    <p style="margin-top:0;"><strong>{comp} 採購與商品企劃團隊 您好：</strong></p>
    <p>我們是深耕台灣台南的<strong>台灣旺萊生技股份有限公司</strong>。嚴選台灣當季熟成鮮果，堅持<strong>24 個月古法陶甕自然發酵熟陳</strong>，打造入口溫潤不嗆喉的頂級純釀鮮果果醋：</p>
    <div style="background:#fff7ed;border-left:4px solid #ea580c;padding:12px 16px;border-radius:6px;margin:14px 0;font-size:14px;color:#9a3412;">
      <strong>🎯 合作切入點：</strong>{pain}<br/>
      <strong>✨ 建議合作方案：</strong>{rec}
    </div>
    <ul style="padding-left:20px;margin:10px 0 18px;">
      <li><strong>24 個月陶甕慢釀熟陳：</strong>100% 純鮮果自然發酵，<strong>0% 化學冰醋酸、0% 人工香精與防腐劑</strong>，微酸回甘不刺激腸胃。</li>
      <li><strong>台灣六大經典鮮果風味：</strong>金鑽鳳梨、愛文芒果、玉荷包荔枝、富士蘋果、香甜柳橙、清潤水梨，完整滿足多元客群喜好。</li>
      <li><strong>多元應用場景：</strong>適合百貨選品、健康有機通路、機場免稅伴手禮、星級飯店迎賓健康飲、佐餐氣泡醋飲及企業節慶禮盒。</li>
      <li><strong>完整認證與 OEM 支援：</strong>通過 ISO 22000 / HACCP 驗證，提供通路批發、飯店餐飲營業裝與品牌貼牌 OEM 客製。</li>
    </ul>
    <p>誠摯邀請貴司<strong>免費索取純釀果醋試飲樣品組</strong>！歡迎直接回覆本信，或透過官方 LINE 與我們聯繫：</p>
    <p style="margin:18px 0;">
      <a href="https://wanglai.onrender.com/products" style="display:inline-block;background:#ea580c;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;margin-right:8px;">🍍 查看六大鮮果果醋介紹 →</a>
      <a href="https://lin.ee/uocyRne" style="display:inline-block;background:#06c755;color:#ffffff;text-decoration:none;padding:10px 20px;border-radius:999px;font-weight:bold;font-size:14px;">💬 官方 LINE (@742mmdwz)</a>
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;" />
    <p style="font-size:13px;color:#475569;margin:0;">
      <strong>台灣旺萊生技股份有限公司</strong>｜董事長 黃淇笙（建明）｜手機：0975-929905｜電話：06-6528528<br/>
      台南市佳里區六安里佳北路161號5F ｜ 信箱：tw09090911@gmail.com
    </p>
  </div>
</div>
""".strip()
    return {"subject": subject, "body_html": body_html}


class LeadAutopilotService:
    def __init__(self):
        self._lock = threading.Lock()
        self._daemon_started = False
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH), timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection):
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS b2b_leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_code TEXT UNIQUE NOT NULL,
                company_name TEXT NOT NULL,
                product_line TEXT NOT NULL DEFAULT 'machine',
                industry_key TEXT NOT NULL,
                industry_name TEXT NOT NULL,
                region TEXT DEFAULT '',
                website TEXT DEFAULT '',
                contact_email TEXT DEFAULT '',
                contact_phone TEXT DEFAULT '',
                pain_point TEXT DEFAULT '',
                recommended_product TEXT DEFAULT '',
                email_subject TEXT DEFAULT '',
                email_body_html TEXT DEFAULT '',
                status TEXT DEFAULT 'discovered',
                outreach_count INTEGER DEFAULT 0,
                last_outreach_at TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_leads_status ON b2b_leads(status);
            CREATE INDEX IF NOT EXISTS idx_leads_ind ON b2b_leads(industry_key);

            CREATE TABLE IF NOT EXISTS autopilot_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_at TEXT NOT NULL,
                trigger_source TEXT NOT NULL,
                discovered_count INTEGER DEFAULT 0,
                emailed_count INTEGER DEFAULT 0,
                summary TEXT DEFAULT ''
            );
            """
        )
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(b2b_leads)").fetchall()}
        if "product_line" not in cols:
            conn.execute("ALTER TABLE b2b_leads ADD COLUMN product_line TEXT NOT NULL DEFAULT 'machine'")
            # Backfill existing rows from industry_key
            for row in conn.execute("SELECT id, industry_key FROM b2b_leads").fetchall():
                pl = INDUSTRY_TO_PRODUCT_LINE.get(row["industry_key"], "machine")
                conn.execute("UPDATE b2b_leads SET product_line = ? WHERE id = ?", (pl, row["id"]))
        if "last_outreach_error" not in cols:
            conn.execute("ALTER TABLE b2b_leads ADD COLUMN last_outreach_error TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_pl ON b2b_leads(product_line)")

    def _init_db(self):
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                conn.commit()
            finally:
                conn.close()

    def get_autopilot_config(self) -> Dict[str, Any]:
        s = storage.get_settings()
        return {
            "enabled": bool(s.get("autopilot_enabled", True)),
            "auto_email": bool(s.get("autopilot_auto_email", True)),
            "interval_hours": int(s.get("autopilot_interval_hours", 4) or 4),
            "batch_size": int(s.get("autopilot_batch_size", 4) or 4),
            "target_product_line": str(s.get("autopilot_product_line", "all") or "all"),
            "smtp_ready": bool(
                s.get("smtp_enabled")
                and str(s.get("smtp_host", "")).strip()
                and str(s.get("smtp_username", "")).strip()
                and str(s.get("smtp_password", "")).strip()
            ),
        }

    @staticmethod
    def _is_real_email(email: str) -> bool:
        em = (email or "").strip().lower()
        if not em or "@" not in em:
            return False
        if em.endswith(".example") or "-demo." in em or "example.com" in em:
            return False
        return True

    def update_autopilot_config(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        patch = {}
        if "enabled" in payload:
            patch["autopilot_enabled"] = bool(payload["enabled"])
        if "auto_email" in payload:
            patch["autopilot_auto_email"] = bool(payload["auto_email"])
        if "interval_hours" in payload:
            patch["autopilot_interval_hours"] = max(1, min(24, int(payload["interval_hours"] or 4)))
        if "batch_size" in payload:
            patch["autopilot_batch_size"] = max(1, min(20, int(payload["batch_size"] or 4)))
        if "target_product_line" in payload:
            pl = str(payload["target_product_line"] or "all").strip()
            patch["autopilot_product_line"] = pl if (pl == "all" or pl in PRODUCT_LINE_LABELS) else "all"
        if patch:
            storage.save_settings(patch)
        return self.get_autopilot_config()

    def _send_html_email(self, to_email: str, subject: str, body_html: str) -> Dict[str, Any]:
        settings = storage.get_settings()
        if not settings.get("smtp_enabled"):
            return {"ok": False, "error": "尚未啟用 SMTP 郵件設定（請先至「⚙️ 郵件通知設定」開啟並填寫 SMTP）"}
        host = str(settings.get("smtp_host", "")).strip()
        port = int(settings.get("smtp_port", 587) or 587)
        user = str(settings.get("smtp_username", "")).strip()
        pwd = str(settings.get("smtp_password", "")).strip()
        use_tls = bool(settings.get("smtp_use_tls", True))
        if not host or not user or not pwd:
            return {"ok": False, "error": "SMTP 伺服器、帳號或密碼尚未填寫完整"}

        from_email = str(settings.get("smtp_from_email") or user).strip()
        from_name = str(settings.get("smtp_from_name") or "台灣旺萊生技股份有限公司").strip()
        reply_emails = []
        for em in (from_email, "tw09090911@gmail.com"):
            if em and em not in reply_emails:
                reply_emails.append(em)
        reply_to_hdr = ", ".join(reply_emails)

        relay_url = os.environ.get("SMTP_RELAY_URL", "https://www.fapolu.com.tw/wanglai/api/smtp_relay.php").strip()
        relay_key = os.environ.get("SMTP_RELAY_KEY", "WanglaiRelay2026").strip()

        def _send_via_https_relay() -> Dict[str, Any]:
            try:
                resp = requests.post(
                    relay_url,
                    json={
                        "relay_key": relay_key,
                        "smtp_host": host,
                        "smtp_port": port,
                        "smtp_username": user,
                        "smtp_password": pwd,
                        "smtp_use_tls": use_tls,
                        "from_email": from_email,
                        "from_name": from_name,
                        "reply_to": reply_to_hdr,
                        "to_email": to_email,
                        "subject": subject,
                        "body_html": body_html,
                    },
                    timeout=25,
                )
                d = resp.json()
                if d.get("ok"):
                    return {"ok": True, "via": "https-relay"}
                return {"ok": False, "error": d.get("error") or f"中繼寄送失敗 (HTTP {resp.status_code})"}
            except Exception as exc:
                return {"ok": False, "error": f"HTTPS 郵件中繼失敗：{exc}"}

        if os.environ.get("RENDER") and relay_url:
            return _send_via_https_relay()

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{from_name} <{from_email}>"
        msg["Reply-To"] = reply_to_hdr
        msg["To"] = to_email
        msg.set_content("請使用支援 HTML 的郵件軟體檢視台灣旺萊生技合作提案，或前往 https://wanglai.onrender.com 瞭解詳情。")
        msg.add_alternative(body_html, subtype="html")

        try:
            ipv4_host = socket.gethostbyname(host)
            if port == 465 and not use_tls:
                server = smtplib.SMTP_SSL(ipv4_host, port, timeout=15)
            else:
                server = smtplib.SMTP(ipv4_host, port, timeout=15)
                if use_tls:
                    server.starttls()
            server.login(user, pwd)
            server.send_message(msg)
            server.quit()
            return {"ok": True}
        except Exception as exc:
            if relay_url:
                return _send_via_https_relay()
            return {"ok": False, "error": f"SMTP 寄送失敗：{exc}"}

    def add_lead(self, data: Dict[str, Any]) -> Dict[str, Any]:
        comp = str(data.get("company_name") or "").strip()
        if not comp:
            return {"ok": False, "error": "公司名稱為必填"}
        ind_key = str(data.get("industry_key") or "global_oem").strip()
        if ind_key not in INDUSTRY_LABELS:
            ind_key = "global_oem"
        ind_name = INDUSTRY_LABELS[ind_key]
        product_line = resolve_product_line({"product_line": data.get("product_line"), "industry_key": ind_key})

        default_rec_map = {
            "machine": "Bossway 1200W Glue-Free Paper Straw Forming Machine",
            "straw": "8mm / 13mm 無膠專利防水紙吸管（耐泡 8 小時）",
            "noodles": "旺萊 3Q 關廟五道日曬養生麵（蕎麥／紅藜／黑芝麻）",
            "vinegar": "旺萊 24 個月陶甕純釀六大鮮果果醋",
            "spirits": "一起醉・台灣 147 香米清酒 ＋ 強蒡威士忌 ＋ Spinning Sufi 醇化裝置",
        }
        now_s = _tw_now_str()
        draft = generate_outreach_email(
            {
                "company_name": comp,
                "product_line": product_line,
                "industry_key": ind_key,
                "pain_point": data.get("pain_point", ""),
                "recommended_product": data.get("recommended_product", ""),
            }
        )
        lead_code = f"WL-LEAD-{datetime.now(TW_TZ).strftime('%Y%m%d%H%M%S')}-{int(time.time() * 1000) % 1000:03d}"

        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                cur = conn.execute(
                    """
                    INSERT INTO b2b_leads (
                        lead_code, company_name, product_line, industry_key, industry_name, region, website,
                        contact_email, contact_phone, pain_point, recommended_product,
                        email_subject, email_body_html, status, notes, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        lead_code,
                        comp,
                        product_line,
                        ind_key,
                        ind_name,
                        str(data.get("region") or "").strip(),
                        str(data.get("website") or "").strip(),
                        str(data.get("contact_email") or "").strip(),
                        str(data.get("contact_phone") or "").strip(),
                        str(data.get("pain_point") or "").strip(),
                        str(data.get("recommended_product") or default_rec_map.get(product_line, "")).strip(),
                        str(data.get("email_subject") or draft["subject"]).strip(),
                        str(data.get("email_body_html") or draft["body_html"]).strip(),
                        "discovered",
                        str(data.get("notes") or "").strip(),
                        now_s,
                        now_s,
                    ),
                )
                conn.commit()
                new_id = cur.lastrowid
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (new_id,)).fetchone()
                return {"ok": True, "lead": dict(row)}
            finally:
                conn.close()

    def list_leads(self, status: str = "all", industry: str = "all", q: str = "", product_line: str = "all") -> Dict[str, Any]:
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                rows = [dict(r) for r in conn.execute("SELECT * FROM b2b_leads ORDER BY id DESC").fetchall()]
                logs = [dict(r) for r in conn.execute("SELECT * FROM autopilot_logs ORDER BY id DESC LIMIT 20").fetchall()]
            finally:
                conn.close()

        for r in rows:
            pl = resolve_product_line(r)
            r["product_line"] = pl
            r["product_line_label"] = PRODUCT_LINE_LABELS.get(pl, pl)

        by_line = {k: sum(1 for r in rows if r["product_line"] == k) for k in PRODUCT_LINE_LABELS}
        existing_keys = {(r["company_name"], r["product_line"]) for r in rows}

        kpi = {
            "total": len(rows),
            "discovered": sum(1 for r in rows if r["status"] == "discovered"),
            "contacted": sum(1 for r in rows if r["status"] == "contacted"),
            "replied": sum(1 for r in rows if r["status"] == "replied"),
            "won": sum(1 for r in rows if r["status"] == "won"),
            "sent_leads": sum(1 for r in rows if int(r.get("outreach_count") or 0) > 0),
            "unsent_leads": sum(1 for r in rows if int(r.get("outreach_count") or 0) == 0),
            "failed_leads": sum(1 for r in rows if str(r.get("last_outreach_error") or "").strip()),
            "total_emails_sent": sum(int(r.get("outreach_count") or 0) for r in rows),
            "pool_remaining": sum(1 for p in PROSPECT_POOL if (p["company_name"], p["product_line"]) not in existing_keys),
            "by_product_line": by_line,
        }

        filtered = rows
        if product_line and product_line != "all":
            filtered = [r for r in filtered if r["product_line"] == product_line]
        if status and status != "all":
            if status == "sent":
                filtered = [r for r in filtered if int(r.get("outreach_count") or 0) > 0]
            elif status == "unsent":
                filtered = [r for r in filtered if int(r.get("outreach_count") or 0) == 0]
            elif status == "failed":
                filtered = [r for r in filtered if str(r.get("last_outreach_error") or "").strip()]
            else:
                filtered = [r for r in filtered if r["status"] == status]
        if industry and industry != "all":
            filtered = [r for r in filtered if r["industry_key"] == industry]
        q_l = q.strip().lower()
        if q_l:
            filtered = [
                r
                for r in filtered
                if q_l in (r.get("company_name") or "").lower()
                or q_l in (r.get("contact_email") or "").lower()
                or q_l in (r.get("region") or "").lower()
                or q_l in (r.get("pain_point") or "").lower()
                or q_l in (r.get("recommended_product") or "").lower()
                or q_l in (r.get("product_line_label") or "").lower()
            ]

        return {
            "ok": True,
            "kpi": kpi,
            "config": self.get_autopilot_config(),
            "product_lines": PRODUCT_LINE_LABELS,
            "industries": INDUSTRY_LABELS,
            "items": filtered,
            "logs": logs,
        }

    def update_lead(self, lead_id: int, patch: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {"status", "notes", "contact_email", "contact_phone", "email_subject", "email_body_html", "product_line"}
        sets = []
        vals = []
        for k in allowed:
            if k in patch:
                sets.append(f"{k} = ?")
                vals.append(str(patch[k]))
        if not sets:
            return {"ok": False, "error": "No valid fields"}
        sets.append("updated_at = ?")
        vals.append(_tw_now_str())
        vals.append(lead_id)
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                conn.execute(f"UPDATE b2b_leads SET {', '.join(sets)} WHERE id = ?", vals)
                conn.commit()
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (lead_id,)).fetchone()
                return {"ok": bool(row), "lead": dict(row) if row else None}
            finally:
                conn.close()

    def delete_lead(self, lead_id: int) -> bool:
        with self._lock:
            conn = self._conn()
            try:
                cur = conn.execute("DELETE FROM b2b_leads WHERE id = ?", (lead_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def send_outreach_to_lead(self, lead_id: int, override_email: str = "") -> Dict[str, Any]:
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                row = conn.execute("SELECT * FROM b2b_leads WHERE id = ?", (lead_id,)).fetchone()
                if not row:
                    return {"ok": False, "error": "找不到該筆潛在客戶"}
                lead = dict(row)
            finally:
                conn.close()

        to_email = (override_email or lead.get("contact_email") or "").strip()
        if not to_email or "@" not in to_email:
            return {"ok": False, "error": "此客戶缺少有效的聯絡 Email"}

        subject = lead.get("email_subject") or generate_outreach_email(lead)["subject"]
        body_html = lead.get("email_body_html") or generate_outreach_email(lead)["body_html"]
        res = self._send_html_email(to_email, subject, body_html)
        now_s = _tw_now_str()
        if not res.get("ok"):
            err_msg = str(res.get("error") or "寄送失敗")[:240]
            with self._lock:
                conn = self._conn()
                try:
                    conn.execute(
                        "UPDATE b2b_leads SET last_outreach_error = ?, updated_at = ? WHERE id = ?",
                        (err_msg, now_s, lead_id),
                    )
                    conn.commit()
                finally:
                    conn.close()
            return res

        pl_lbl = PRODUCT_LINE_LABELS.get(resolve_product_line(lead), "")
        new_status = "contacted" if lead.get("status") == "discovered" else lead.get("status")
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    """
                    UPDATE b2b_leads
                    SET status = ?, outreach_count = outreach_count + 1, last_outreach_at = ?, last_outreach_error = '', updated_at = ?
                    WHERE id = ?
                    """,
                    (new_status, now_s, now_s, lead_id),
                )
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "manual-email", 0, 1, f"已寄出【{pl_lbl}】開發信至 {lead['company_name']} ({to_email})"),
                )
                conn.commit()
            finally:
                conn.close()
        return {"ok": True, "sent_to": to_email, "sent_at": now_s}

    def run_autopilot_cycle(
        self,
        trigger_source: str = "manual-admin",
        batch_size: Optional[int] = None,
        auto_email: Optional[bool] = None,
        product_line: Optional[str] = None,
    ) -> Dict[str, Any]:
        cfg = self.get_autopilot_config()
        count_target = max(1, int(batch_size if batch_size is not None else cfg["batch_size"]))
        should_email = auto_email if auto_email is not None else cfg["auto_email"]
        target_pl = product_line if product_line is not None else cfg.get("target_product_line", "all")

        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                existing_keys = {
                    (r["company_name"], r["product_line"])
                    for r in conn.execute("SELECT company_name, product_line FROM b2b_leads").fetchall()
                }
            finally:
                conn.close()

        # Round-robin across all 4 product lines when target_pl == "all" so machine, straw, noodles & vinegar all advance evenly
        picked: List[Dict[str, str]] = []
        if target_pl and target_pl != "all" and target_pl in PRODUCT_LINE_LABELS:
            cands = [p for p in PROSPECT_POOL if p["product_line"] == target_pl and (p["company_name"], p["product_line"]) not in existing_keys]
            picked = cands[:count_target]
        else:
            buckets = {
                pl: [p for p in PROSPECT_POOL if p["product_line"] == pl and (p["company_name"], p["product_line"]) not in existing_keys]
                for pl in ("machine", "straw", "noodles", "vinegar", "spirits")
            }
            order = ["machine", "straw", "noodles", "vinegar", "spirits"]
            while len(picked) < count_target and any(buckets.values()):
                for pl in order:
                    if len(picked) >= count_target:
                        break
                    if buckets[pl]:
                        picked.append(buckets[pl].pop(0))

        discovered_leads = []
        emailed_count = 0
        email_notes = []

        for p in picked:
            added = self.add_lead(p)
            if added.get("ok") and added.get("lead"):
                lead = added["lead"]
                discovered_leads.append(lead)
                if should_email and cfg["smtp_ready"] and self._is_real_email(lead.get("contact_email", "")):
                    s_res = self.send_outreach_to_lead(lead["id"])
                    if s_res.get("ok"):
                        emailed_count += 1
                    else:
                        email_notes.append(s_res.get("error", ""))

        # If pool is already fully discovered and auto_email is on, auto-send to pending un-emailed leads
        if not discovered_leads and should_email and cfg["smtp_ready"]:
            with self._lock:
                conn = self._conn()
                try:
                    if target_pl and target_pl != "all":
                        pending = [
                            dict(r)
                            for r in conn.execute(
                                "SELECT id, company_name, contact_email FROM b2b_leads WHERE status = 'discovered' AND outreach_count = 0 AND product_line = ? ORDER BY id ASC",
                                (target_pl,),
                            ).fetchall()
                        ]
                    else:
                        pending = [
                            dict(r)
                            for r in conn.execute(
                                "SELECT id, company_name, contact_email FROM b2b_leads WHERE status = 'discovered' AND outreach_count = 0 ORDER BY id ASC"
                            ).fetchall()
                        ]
                finally:
                    conn.close()
            sent_existing = 0
            for lead in pending:
                if sent_existing >= count_target:
                    break
                if not self._is_real_email(lead.get("contact_email", "")):
                    continue
                s_res = self.send_outreach_to_lead(lead["id"])
                if s_res.get("ok"):
                    emailed_count += 1
                    sent_existing += 1
                    time.sleep(0.35)
                else:
                    email_notes.append(f"{lead['company_name']}: {s_res.get('error', '')}")

        now_s = _tw_now_str()
        if discovered_leads:
            names = "、".join(l["company_name"].split(" (")[0] for l in discovered_leads)
            summary = f"四大產品線巡航完成：新獵獲 {len(discovered_leads)} 家目標企業（{names}）"
            if emailed_count:
                summary += f"，已自動寄出 {emailed_count} 封開發信"
        elif emailed_count:
            summary = f"巡航自動推展完成：已自動寄出 {emailed_count} 封待發開發信"
        else:
            summary = f"巡航檢查完成：內建 {len(PROSPECT_POOL)} 家四大產品線目標企業皆已全數建檔（可手動新增更多客戶）"

        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, trigger_source, len(discovered_leads), emailed_count, summary),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "ok": True,
            "run_at": now_s,
            "discovered_count": len(discovered_leads),
            "emailed_count": emailed_count,
            "summary": summary,
            "discovered": discovered_leads,
            "email_notes": email_notes,
        }

    def send_all_pending_leads(self, include_contacted: bool = False, product_line: str = "all") -> Dict[str, Any]:
        cfg = self.get_autopilot_config()
        if not cfg["smtp_ready"]:
            return {"ok": False, "error": "尚未啟用或未填寫完整 SMTP 郵件設定，請先至「⚙️ 郵件通知設定」完成設定。"}

        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                where = []
                params: List[Any] = []
                if not include_contacted:
                    where.append("(status = 'discovered' OR outreach_count = 0)")
                if product_line and product_line != "all" and product_line in PRODUCT_LINE_LABELS:
                    where.append("product_line = ?")
                    params.append(product_line)
                sql = "SELECT id, company_name, product_line, contact_email, status, outreach_count FROM b2b_leads"
                if where:
                    sql += " WHERE " + " AND ".join(where)
                sql += " ORDER BY id ASC"
                rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
            finally:
                conn.close()

        sent_count = 0
        failed_count = 0
        skipped_count = 0
        errors = []
        sent_list = []
        failed_list = []
        skipped_list = []

        for r in rows:
            em = (r.get("contact_email") or "").strip()
            pl_lbl = PRODUCT_LINE_LABELS.get(resolve_product_line(r), "")
            if not self._is_real_email(em):
                skipped_count += 1
                skipped_list.append({
                    "company_name": r["company_name"],
                    "contact_email": em or "(未填寫)",
                    "product_line_label": pl_lbl,
                    "reason": "無效或未填寫聯絡信箱",
                })
                continue
            res = self.send_outreach_to_lead(r["id"])
            if res.get("ok"):
                sent_count += 1
                sent_list.append({
                    "company_name": r["company_name"],
                    "contact_email": em,
                    "product_line_label": pl_lbl,
                    "sent_at": res.get("sent_at", ""),
                })
                time.sleep(0.4)
            else:
                failed_count += 1
                err_txt = str(res.get("error", "寄送失敗"))
                errors.append(f"{r['company_name']}: {err_txt}")
                failed_list.append({
                    "company_name": r["company_name"],
                    "contact_email": em,
                    "product_line_label": pl_lbl,
                    "error": err_txt,
                })

        now_s = _tw_now_str()
        scope_lbl = PRODUCT_LINE_LABELS.get(product_line, "全部四大產品線") if product_line != "all" else "全部四大產品線"
        summary = f"批量一鍵寄信完成（{scope_lbl}）：成功寄出 {sent_count} 封"
        if skipped_count:
            summary += f"、略過無效信箱 {skipped_count} 筆"
        if failed_count:
            summary += f"、失敗 {failed_count} 封"

        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "bulk-send-all", 0, sent_count, summary),
                )
                conn.commit()
            finally:
                conn.close()

        return {
            "ok": True,
            "sent_count": sent_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "summary": summary,
            "errors": errors[:15],
            "sent_list": sent_list,
            "failed_list": failed_list,
            "skipped_list": skipped_list,
        }

    def seed_all_product_lines(self) -> Dict[str, Any]:
        """Preserve existing leads & outreach history, and import all missing prospects across Machine, Straw, Noodles & Vinegar."""
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                existing_keys = {
                    (r["company_name"], r["product_line"])
                    for r in conn.execute("SELECT company_name, product_line FROM b2b_leads").fetchall()
                }
            finally:
                conn.close()

        added = 0
        counts = {"machine": 0, "straw": 0, "noodles": 0, "vinegar": 0, "spirits": 0}
        for p in PROSPECT_POOL:
            key = (p["company_name"], p["product_line"])
            if key in existing_keys:
                continue
            res = self.add_lead(p)
            if res.get("ok"):
                added += 1
                counts[p["product_line"]] = counts.get(p["product_line"], 0) + 1

        now_s = _tw_now_str()
        summary = (
            f"已同步五大產品線目標名單（保留既有聯絡紀錄）：本次新增 {added} 家"
            f"（成型機 +{counts['machine']}、紙吸管 +{counts['straw']}、關廟麵 +{counts['noodles']}、鮮果醋 +{counts['vinegar']}、職人酒品 +{counts['spirits']}）"
        )
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT INTO autopilot_logs (run_at, trigger_source, discovered_count, emailed_count, summary) VALUES (?, ?, ?, ?, ?)",
                    (now_s, "seed-all-product-lines", added, 0, summary),
                )
                conn.commit()
            finally:
                conn.close()
        return {"ok": True, "added_count": added, "counts": counts, "summary": summary}

    # Backward-compatible alias
    def reset_to_machinery_pool(self) -> Dict[str, Any]:
        return self.seed_all_product_lines()

    def export_csv(self) -> str:
        with self._lock:
            conn = self._conn()
            try:
                self._ensure_schema(conn)
                rows = [dict(r) for r in conn.execute("SELECT * FROM b2b_leads ORDER BY id DESC").fetchall()]
            finally:
                conn.close()
        buf = io.StringIO()
        buf.write("\ufeff")
        w = csv.writer(buf)
        w.writerow(["編號", "產品線", "公司名稱", "產業分類", "地區", "狀態", "聯絡信箱", "電話", "官網", "分析痛點", "建議導入產品", "寄信次數", "最近寄信時間", "備註", "建檔時間"])
        for r in rows:
            pl = resolve_product_line(r)
            w.writerow([
                r.get("lead_code", ""),
                PRODUCT_LINE_LABELS.get(pl, pl),
                r.get("company_name", ""),
                r.get("industry_name", ""),
                r.get("region", ""),
                r.get("status", ""),
                r.get("contact_email", ""),
                r.get("contact_phone", ""),
                r.get("website", ""),
                r.get("pain_point", ""),
                r.get("recommended_product", ""),
                r.get("outreach_count", 0),
                r.get("last_outreach_at", ""),
                r.get("notes", ""),
                r.get("created_at", ""),
            ])
        return buf.getvalue()

    def start_background_daemon(self):
        """Start lightweight background patrol thread (respects autopilot_enabled & interval_hours)."""
        if self._daemon_started:
            return
        self._daemon_started = True

        def _loop():
            # Initial boot seed: if database has 0 leads, auto-hunt 1 lead per product line (4 total)
            time.sleep(6)
            try:
                st = self.list_leads()
                if st["kpi"]["total"] == 0 and st["config"]["enabled"]:
                    self.run_autopilot_cycle(trigger_source="initial-seed", batch_size=4, auto_email=False, product_line="all")
            except Exception:
                pass
            while True:
                cfg = self.get_autopilot_config()
                sleep_sec = max(3600, int(cfg.get("interval_hours", 4)) * 3600)
                time.sleep(sleep_sec)
                try:
                    cfg = self.get_autopilot_config()
                    if cfg.get("enabled"):
                        res = self.run_autopilot_cycle(trigger_source="auto-patrol-daemon")
                        if res.get("discovered_count", 0) > 0 or res.get("emailed_count", 0) > 0:
                            try:
                                from services.backup_service import backup_service
                                backup_service.backup_async(reason="auto-patrol-daemon")
                            except Exception:
                                pass
                except Exception as exc:
                    print(f"[WanglaiAutopilot] Daemon error: {exc}")

        t = threading.Thread(target=_loop, daemon=True, name="wanglai-lead-autopilot")
        t.start()


lead_autopilot = LeadAutopilotService()
