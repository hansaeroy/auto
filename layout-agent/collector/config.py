"""
웹 레이아웃 수집 에이전트 설정
"""
import os

# ==============================
# 수집 대상 사이트 목록
# ==============================
GALLERY_SITES = {
    "unsection": {
        "name": "Unsection",
        "base_url": "https://www.unsection.com",
        "categories": {
            "hero": "/category/hero-section-design",
            "navigation": "/category/navigation-section-design",
            "features": "/category/feature-section-design",
            "pricing": "/category/pricing-section-design",
            "testimonials": "/category/testimonial-section-design",
            "cta": "/category/cta-section-design",
            "footer": "/category/footer-section-design",
            "faq": "/category/faq-section-design",
            "about": "/category/about-section-design",
            "team": "/category/team-section-design",
        }
    },
    "godly": {
        "name": "Godly",
        "base_url": "https://godly.website",
        "categories": {
            "all": "/",
        }
    },
    "landingfolio": {
        "name": "Landingfolio",
        "base_url": "https://www.landingfolio.com",
        "categories": {
            "hero": "/inspiration/landing-page/hero",
            "features": "/inspiration/landing-page/feature",
            "pricing": "/inspiration/landing-page/pricing",
            "testimonials": "/inspiration/landing-page/testimonial",
            "cta": "/inspiration/landing-page/call-to-action",
            "footer": "/inspiration/landing-page/footer",
            "faq": "/inspiration/landing-page/faq",
            "navigation": "/inspiration/landing-page/navigation",
        }
    }
}

# ==============================
# 섹션 카테고리
# ==============================
SECTION_CATEGORIES = [
    "hero",
    "navigation",
    "features",
    "pricing",
    "testimonials",
    "cta",
    "footer",
    "faq",
    "about",
    "team",
]

# 카테고리별/사이트별 수집 개수 (한 곳에서 너무 많이 가져오지 않도록 조정)
ITEMS_PER_SITE_CATEGORY = 10

# 최신성 유지를 위한 최대 스크롤 횟수 (너무 많이 스크롤하면 옛날 데이터가 섞임)
MAX_SCROLLS = 1

# ==============================
# 경로 설정
# ==============================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
LAYOUTS_JSON = os.path.join(DATA_DIR, "layouts.json")

# ==============================
# NotebookLM 설정
# ==============================
NOTEBOOKLM_NOTEBOOK_TITLE = "웹 레이아웃 라이브러리"

# ==============================
# 스케줄러 설정
# ==============================
SCHEDULE_DAY = "monday"  # 매주 월요일
SCHEDULE_TIME = "09:00"  # 오전 9시
