"""
🕷️ 웹 레이아웃 수집 에이전트
- Unsection, Godly, Landingfolio 등 디자인 갤러리 사이트에서
  잘 만든 웹사이트 섹션별 레이아웃을 자동 수집합니다.
- 수집된 데이터는 로컬 JSON + NotebookLM에 저장됩니다.
"""

import asyncio
import json
import os
import time
import hashlib
from datetime import datetime
from playwright.async_api import async_playwright

from collector.config import (
    GALLERY_SITES,
    SECTION_CATEGORIES,
    ITEMS_PER_SITE_CATEGORY,
    MAX_SCROLLS,
    DATA_DIR,
    SCREENSHOTS_DIR,
    LAYOUTS_JSON,
)


def load_existing_layouts():
    """기존 수집 데이터 로드"""
    if os.path.exists(LAYOUTS_JSON):
        with open(LAYOUTS_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"layouts": [], "last_updated": None, "total_count": 0}


def save_layouts(data):
    """수집 데이터 저장"""
    os.makedirs(DATA_DIR, exist_ok=True)
    data["last_updated"] = datetime.now().isoformat()
    data["total_count"] = len(data["layouts"])
    with open(LAYOUTS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  💾 저장 완료: {data['total_count']}개 레이아웃")


def generate_id(url, category):
    """URL + 카테고리로 고유 ID 생성"""
    raw = f"{url}_{category}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def is_recent(text):
    """텍스트에 최근 연도가 포함되어 있는지 확인 (2025, 2026)"""
    if not text: return True # 정보 없으면 일단 패스
    current_years = ["2025", "2026", "March", "February", "January", "New"] 
    return any(year in text for year in current_years)


async def collect_from_unsection(page, category, max_items=ITEMS_PER_SITE_CATEGORY):
    """Unsection.com에서 섹션별 레이아웃 수집"""
    site_config = GALLERY_SITES["unsection"]
    cat_path = site_config["categories"].get(category)
    if not cat_path:
        print(f"  ⚠️ Unsection에 '{category}' 카테고리 없음, 스킵")
        return []

    url = f"{site_config['base_url']}{cat_path}"
    print(f"  🌐 {url} 접속 중...")

    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
    except Exception as e:
        print(f"  ❌ 페이지 로드 실패: {e}")
        return []

    # 스크롤하여 더 많은 항목 로드 (최신성 유지를 위해 최소화)
    for _ in range(MAX_SCROLLS):
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1)

    # 레이아웃 카드에서 정보 추출
    items = await page.evaluate("""
        () => {
            // Unsection의 링크 구조: /section/ 또는 /design/ 또는 /inspiration/
            const cards = document.querySelectorAll('a[href*="/section/"], a[href*="/design/"], a[href*="/inspiration/"], article a, .grid a, .card a');
            const results = [];
            const seen = new Set();
            
            for (const card of cards) {
                const href = card.href || '';
                if (!href || seen.has(href) || href.includes('#') || href === window.location.href) continue;
                seen.add(href);
                
                // 카드 전체의 텍스트 (날짜 포함여부 확인용)
                const cardText = card.innerText || '';
                
                // 이미지 찾기
                const img = card.querySelector('img');
                const imgSrc = img ? (img.dataset.src || img.src || '') : '';
                
                // 텍스트 정보
                const title = card.querySelector('h2, h3, h4, .title, [class*="title"]');
                const titleText = title ? title.textContent.trim() : '';
                
                if (imgSrc || titleText) {
                    results.push({
                        url: href,
                        title: titleText,
                        thumbnail: imgSrc,
                        cardText: cardText
                    });
                }
            }
            return results;
        }
    """)

    collected = []
    for i, item in enumerate(items[:max_items]):
        layout_id = generate_id(item["url"], category)
        collected.append({
            "id": layout_id,
            "source": "unsection",
            "category": category,
            "url": item["url"],
            "title": item.get("title", ""),
            "thumbnail": item.get("thumbnail", ""),
            "cardText": item.get("cardText", ""),
            "screenshot": None,
            "collected_at": datetime.now().isoformat(),
        })

    print(f"  ✅ Unsection/{category}: {len(collected)}개 수집")
    return collected


async def collect_from_landingfolio(page, category, max_items=ITEMS_PER_SITE_CATEGORY):
    """Landingfolio.com에서 섹션별 레이아웃 수집"""
    site_config = GALLERY_SITES["landingfolio"]
    cat_path = site_config["categories"].get(category)
    if not cat_path:
        print(f"  ⚠️ Landingfolio에 '{category}' 카테고리 없음, 스킵")
        return []

    url = f"{site_config['base_url']}{cat_path}"
    print(f"  🌐 {url} 접속 중...")

    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
    except Exception as e:
        print(f"  ❌ 페이지 로드 실패: {e}")
        return []

    # 스크롤
    for _ in range(MAX_SCROLLS):
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1)

    items = await page.evaluate("""
        () => {
            const cards = document.querySelectorAll('a[href*="/inspiration/"], a[href*="landing-page"], .grid a, article a');
            const results = [];
            const seen = new Set();
            
            for (const card of cards) {
                const href = card.href || '';
                if (!href || seen.has(href) || href.includes('#') || href === window.location.href) continue;
                seen.add(href);
                
                const cardText = card.innerText || '';
                const img = card.querySelector('img');
                const imgSrc = img ? (img.dataset.src || img.src || '') : '';
                
                const title = card.querySelector('h2, h3, h4, .title, [class*="title"], [class*="name"]');
                const titleText = title ? title.textContent.trim() : '';
                
                if (imgSrc || titleText) {
                    results.push({
                        url: href,
                        title: titleText,
                        thumbnail: imgSrc,
                        cardText: cardText
                    });
                }
            }
            return results;
        }
    """)

    collected = []
    for item in items[:max_items]:
        layout_id = generate_id(item["url"], category)
        collected.append({
            "id": layout_id,
            "source": "landingfolio",
            "category": category,
            "url": item["url"],
            "title": item.get("title", ""),
            "thumbnail": item.get("thumbnail", ""),
            "cardText": item.get("cardText", ""),
            "screenshot": None,
            "collected_at": datetime.now().isoformat(),
        })

    print(f"  ✅ Landingfolio/{category}: {len(collected)}개 수집")
    return collected


async def collect_from_godly(page, max_items=ITEMS_PER_SITE_CATEGORY):
    """Godly.website에서 인기 웹사이트 수집"""
    url = "https://godly.website"
    print(f"  🌐 {url} 접속 중...")

    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
    except Exception as e:
        print(f"  ❌ 페이지 로드 실패: {e}")
        return []

    # 스크롤하여 더 많은 항목 로드
    for _ in range(MAX_SCROLLS + 1):
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1.5)

    items = await page.evaluate("""
        () => {
            const cards = document.querySelectorAll('a[href*="godly.website/website/"], a[href*="/website/"]');
            const results = [];
            const seen = new Set();
            
            for (const card of cards) {
                const href = card.href || '';
                if (!href || seen.has(href)) continue;
                seen.add(href);
                
                const img = card.querySelector('img');
                const imgSrc = img ? (img.dataset.src || img.src || '') : '';
                
                const title = card.querySelector('h2, h3, span, p');
                const titleText = title ? title.textContent.trim() : '';
                
                results.push({
                    url: href,
                    title: titleText,
                    thumbnail: imgSrc,
                });
            }
            return results;
        }
    """)

    collected = []
    for item in items[:max_items]:
        layout_id = generate_id(item["url"], "godly")
        collected.append({
            "id": layout_id,
            "source": "godly",
            "category": "inspiration",
            "url": item["url"],
            "title": item.get("title", ""),
            "thumbnail": item.get("thumbnail", ""),
            "screenshot": None,
            "collected_at": datetime.now().isoformat(),
        })

    print(f"  ✅ Godly: {len(collected)}개 수집")
    return collected


async def capture_screenshots(page, layouts, max_screenshots=5):
    """수집된 레이아웃의 스크린샷 캡처 (선택적)"""
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    captured = 0

    for layout in layouts:
        if layout.get("screenshot") or captured >= max_screenshots:
            continue

        target_url = layout.get("url", "")
        if not target_url.startswith("http"):
            continue

        try:
            await page.goto(target_url, wait_until="networkidle", timeout=15000)
            await asyncio.sleep(1)

            filename = f"{layout['id']}_{layout['category']}.png"
            filepath = os.path.join(SCREENSHOTS_DIR, filename)

            await page.screenshot(path=filepath, full_page=False)
            layout["screenshot"] = filename
            captured += 1
            print(f"  📸 스크린샷 캡처: {filename}")
        except Exception as e:
            print(f"  ⚠️ 스크린샷 실패 ({target_url}): {e}")

    return layouts


async def run_collection():
    """메인 수집 실행"""
    print("=" * 60)
    print("🚀 웹 레이아웃 수집 에이전트 시작!")
    print(f"📅 실행 시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    existing_data = load_existing_layouts()
    existing_ids = {l["id"] for l in existing_data["layouts"]}
    new_layouts = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # 카테고리별로 각 사이트를 교차하며 수집 (다양성 확보)
        print("\n📚 사이트별/카테고리별 교차 수집 시작...")
        
        for category in SECTION_CATEGORIES:
            print(f"\n📂 [{category.upper()}] 카테고리 수집 중...")
            
            # 1. Unsection 수집
            try:
                items = await collect_from_unsection(page, category, max_items=ITEMS_PER_SITE_CATEGORY)
                for item in items:
                    if item["id"] not in existing_ids:
                        if is_recent(item.get("cardText", "")):
                            new_layouts.append(item)
                            existing_ids.add(item["id"])
                await asyncio.sleep(0.5) 
            except Exception as e:
                print(f"  ❌ Unsection/{category} 수집 오류: {e}")

            # 2. Landingfolio 수집
            try:
                items = await collect_from_landingfolio(page, category, max_items=ITEMS_PER_SITE_CATEGORY)
                for item in items:
                    if item["id"] not in existing_ids:
                        if is_recent(item.get("cardText", "")):
                            new_layouts.append(item)
                            existing_ids.add(item["id"])
                await asyncio.sleep(0.5)
            except Exception as e:
                print(f"  ❌ Landingfolio/{category} 수집 오류: {e}")

        # 3. Godly에서 인기 사이트 수집 (영감용)
        print("\n📚 Godly.website 수집 시작...")
        try:
            items = await collect_from_godly(page, max_items=ITEMS_PER_SITE_CATEGORY)
            for item in items:
                if item["id"] not in existing_ids:
                    new_layouts.append(item)
                    existing_ids.add(item["id"])
        except Exception as e:
            print(f"  ❌ Godly 수집 오류: {e}")

        await browser.close()

    # 기존 데이터에 새 레이아웃 추가
    existing_data["layouts"].extend(new_layouts)
    save_layouts(existing_data)

    print("\n" + "=" * 60)
    print(f"✅ 수집 완료!")
    print(f"  🆕 신규 수집: {len(new_layouts)}개")
    print(f"  📊 누적 총계: {len(existing_data['layouts'])}개")
    print("=" * 60)

    return new_layouts


if __name__ == "__main__":
    asyncio.run(run_collection())
