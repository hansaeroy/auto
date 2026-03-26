"""
🐟 빙어자동화 - 아임웹(imweb) 사이트 분석기
===================================================
Playwright를 사용하여 아임웹으로 제작된 사이트의 DOM을 분석합니다.
- 섹션/위젯 구조 파싱
- 코드 위젯 vs 일반 위젯 분류
- 텍스트 위젯 인라인 스타일 추출
- 따라만들기 가이드 생성
"""

import asyncio
import json
import sys
import os
import io
from datetime import datetime

# Windows cp949 인코딩 오류 방지 — UTF-8 강제 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ============================================================
# JavaScript: 브라우저에서 실행할 DOM 분석 스크립트
# ============================================================
EXTRACT_SCRIPT = """
() => {
    const result = {
        url: window.location.href,
        title: document.title,
        analyzed_at: new Date().toISOString(),
        global_css: "",
        global_scripts: [], // 고급 효과 (Three.js 등) 수집용
        sections: [],
        summary: {
            total_sections: 0,
            total_widgets: 0,
            code_widgets: 0,
            text_widgets: 0,
            image_widgets: 0,
            button_widgets: 0,
            other_widgets: 0,
            widget_types: {},
            has_advanced_effects: false
        }
    };

    // ── 글로벌 스크립트 추출 ──
    try {
        const scripts = document.querySelectorAll('script');
        scripts.forEach(s => {
            const src = s.getAttribute('src');
            const content = s.innerHTML;
            if (src || (content && content.length > 20)) {
                // 중요 라이브러리 또는 커스텀 로직만 필터링 (Google Analytics 등 제외)
                const ignoreKeywords = ['google-analytics', 'googletagmanager', 'facebook.net', 'naver.com'];
                if (src && ignoreKeywords.some(k => src.includes(k))) return;
                
                result.global_scripts.push({
                    src: src,
                    content: content.substring(0, 5000), // 너무 길면 일단 자름
                    is_library: !!src
                });

                if (src && (src.includes('three') || src.includes('snow.js') || src.includes('ThreeCanvas'))) {
                    result.summary.has_advanced_effects = true;
                }
            }
        });
    } catch (e) { console.error("Script 추출 오류:", e); }

    // ── 글로벌 CSS 추출 ──
    try {
        let cssStr = "";
        // 1. 문서 내 모든 <style> 태그 내용 수집
        const styleTags = document.querySelectorAll('style');
        styleTags.forEach(style => {
            cssStr += `/* Inline Style Tag */\n${style.innerHTML}\n\n`;
        });
        
        // 2. 접근 가능한 외부 CSS 파일 규칙 수집 (CORS 허용된 것만)
        for (let i = 0; i < document.styleSheets.length; i++) {
            const sheet = document.styleSheets[i];
            try {
                if (sheet.cssRules) {
                    cssStr += `/* External Sheet: ${sheet.href || 'inline'} */\n`;
                    for (let j = 0; j < sheet.cssRules.length; j++) {
                        cssStr += sheet.cssRules[j].cssText + "\\n";
                    }
                    cssStr += "\\n";
                }
            } catch (e) {
                // CORS 제한으로 접근 불가한 스타일시트는 무시
                console.warn("Cannot read stylesheet:", sheet.href);
            }
        }
        result.global_css = cssStr;
    } catch (err) {
        console.error("CSS 추출 중 오류:", err);
    }

    // ── 섹션 추출 ──
    const sectionWraps = document.querySelectorAll('.section_wrap');

    sectionWraps.forEach((sectionEl, sIdx) => {
        const sectionId = sectionEl.id || `section_${sIdx}`;
        const sectionStyle = window.getComputedStyle(sectionEl);

        const section = {
            index: sIdx,
            id: sectionId,
            style: {
                backgroundColor: sectionStyle.backgroundColor,
                backgroundImage: sectionStyle.backgroundImage,
                padding: sectionStyle.padding,
                minHeight: sectionStyle.minHeight
            },
            background_effects: [], // 3D Canvas 등 특수 효과
            widgets: []
        };

        // ── 섹션 배경 특수 효과 탐지 (Canvas 등) ──
        const canvasEls = sectionEl.querySelectorAll('canvas');
        canvasEls.forEach(canv => {
            section.background_effects.push({
                type: 'canvas',
                id: canv.id,
                className: canv.className,
                style: canv.getAttribute('style')
            });
            result.summary.has_advanced_effects = true;
        });

        // ── 위젯 추출 ──
        const widgetEls = sectionEl.querySelectorAll('[data-widget-type]');

        widgetEls.forEach((widgetEl, wIdx) => {
            const widgetType = widgetEl.getAttribute('data-widget-type') || 'unknown';
            const widgetId = widgetEl.id || widgetEl.closest('[id]')?.id || `widget_${sIdx}_${wIdx}`;
            const widgetStyle = window.getComputedStyle(widgetEl);

            // 기본 위젯 정보
            const widget = {
                index: wIdx,
                id: widgetId,
                type: widgetType,
                position: {
                    top: widgetEl.offsetTop,
                    left: widgetEl.offsetLeft,
                    width: widgetEl.offsetWidth,
                    height: widgetEl.offsetHeight
                }
            };

            // ── 위젯 타입별 상세 추출 ──
            switch (widgetType) {
                case 'code': {
                    // 코드 위젯: 전체 innerHTML 추출
                    const codeContainer = widgetEl.querySelector('.widget_code') || widgetEl;
                    widget.code_content = codeContainer.innerHTML;
                    widget.code_text = codeContainer.innerText;
                    result.summary.code_widgets++;
                    break;
                }
                case 'text': {
                    // 텍스트 위젯: innerHTML + 인라인 스타일 추출
                    const textContainer = widgetEl.querySelector('.widget_text') ||
                                          widgetEl.querySelector('[class*="text"]') || widgetEl;
                    widget.html_content = textContainer.innerHTML;
                    widget.text_content = textContainer.innerText;

                    // 인라인 스타일이 있는 모든 자식 요소 추출
                    const styledElements = textContainer.querySelectorAll('[style]');
                    widget.inline_styles = [];
                    styledElements.forEach(el => {
                        widget.inline_styles.push({
                            tag: el.tagName.toLowerCase(),
                            style: el.getAttribute('style'),
                            text: el.innerText?.substring(0, 100)
                        });
                    });

                    // 전체 computed 스타일
                    const textStyle = window.getComputedStyle(textContainer);
                    widget.computed_style = {
                        fontFamily: textStyle.fontFamily,
                        fontSize: textStyle.fontSize,
                        fontWeight: textStyle.fontWeight,
                        color: textStyle.color,
                        lineHeight: textStyle.lineHeight,
                        textAlign: textStyle.textAlign,
                        letterSpacing: textStyle.letterSpacing
                    };
                    result.summary.text_widgets++;
                    break;
                }
                case 'image': {
                    const imgEl = widgetEl.querySelector('img');
                    if (imgEl) {
                        widget.image_url = imgEl.src;
                        widget.image_alt = imgEl.alt;
                        widget.image_width = imgEl.naturalWidth;
                        widget.image_height = imgEl.naturalHeight;
                    }
                    // 배경 이미지 체크
                    const bgImg = widgetStyle.backgroundImage;
                    if (bgImg && bgImg !== 'none') {
                        widget.background_image = bgImg;
                    }
                    result.summary.image_widgets++;
                    break;
                }
                case 'button': {
                    const btnEl = widgetEl.querySelector('a, button') || widgetEl;
                    widget.button_text = btnEl.innerText;
                    widget.button_link = btnEl.href || '';
                    const btnStyle = window.getComputedStyle(btnEl);
                    widget.button_style = {
                        backgroundColor: btnStyle.backgroundColor,
                        color: btnStyle.color,
                        borderRadius: btnStyle.borderRadius,
                        fontSize: btnStyle.fontSize,
                        padding: btnStyle.padding,
                        border: btnStyle.border
                    };
                    result.summary.button_widgets++;
                    break;
                }
                default: {
                    // 기타 위젯: 기본 정보 + 설정 힌트
                    widget.outer_html = widgetEl.outerHTML.substring(0, 500);
                    widget.inner_text = widgetEl.innerText?.substring(0, 200);
                    result.summary.other_widgets++;
                    break;
                }
            }

            // 위젯 타입 카운트
            result.summary.widget_types[widgetType] = (result.summary.widget_types[widgetType] || 0) + 1;
            section.widgets.push(widget);
        });

        result.sections.push(section);
    });

    result.summary.total_sections = result.sections.length;
    result.summary.total_widgets = Object.values(result.summary.widget_types).reduce((a, b) => a + b, 0);

    return result;
}
"""

# ============================================================
# 따라만들기 가이드 생성
# ============================================================
WIDGET_GUIDES = {
    "text": "📝 **텍스트 위젯** — 아임웹 디자인모드 > 위젯 추가 > '텍스트' 선택 후 내용을 입력하세요.",
    "image": "🖼️ **이미지 위젯** — 위젯 추가 > '이미지' 선택 > 이미지 파일 업로드 또는 URL 입력.",
    "button": "🔘 **버튼 위젯** — 위젯 추가 > '버튼' 선택 > 텍스트, 링크, 스타일(색상/모서리) 설정.",
    "code": "💻 **코드 위젯** — 위젯 추가 > '코드' 선택 > 아래 코드를 그대로 붙여넣기.",
    "padding": "↕️ **여백 위젯** — 위젯 추가 > '여백' 선택 > 높이 조절.",
    "hr": "➖ **구분선 위젯** — 위젯 추가 > '구분선' 선택 > 두께/색상 설정.",
    "video": "🎬 **동영상 위젯** — 위젯 추가 > '동영상' 선택 > YouTube URL 또는 파일 업로드.",
    "map": "🗺️ **지도 위젯** — 위젯 추가 > '지도' 선택 > 주소 입력.",
    "form": "📋 **폼 위젯** — 위젯 추가 > '폼/설문' 선택 > 입력 항목 설정.",
    "shop_showcase": "🛒 **쇼핑 진열 위젯** — 위젯 추가 > '쇼핑 > 상품 진열' 선택 > 카테고리/표시 수 설정.",
    "gallery": "🎨 **갤러리 위젯** — 위젯 추가 > '갤러리' 선택 > 이미지 업로드 후 레이아웃 설정.",
    "slide": "🎠 **슬라이드 위젯** — 위젯 추가 > '슬라이드' 선택 > 이미지/텍스트 추가.",
    "menu_list": "📑 **메뉴리스트 위젯** — 위젯 추가 > '메뉴리스트' 선택 > 메뉴 항목 설정.",
}

def generate_guide(analysis_result):
    """분석 결과로부터 따라만들기 가이드를 생성합니다."""
    guide = {
        "title": f"아임웹 사이트 따라만들기 가이드",
        "source_url": analysis_result.get("url", ""),
        "generated_at": datetime.now().isoformat(),
        "steps": []
    }

    for section in analysis_result.get("sections", []):
        section_step = {
            "step_type": "section",
            "title": f"섹션 #{section['index'] + 1}",
            "instruction": "아임웹 디자인모드 > '섹션 추가' 클릭",
            "style_settings": {},
            "widget_steps": []
        }

        # 섹션 스타일 가이드
        bg_color = section.get("style", {}).get("backgroundColor", "")
        if bg_color and bg_color not in ("rgba(0, 0, 0, 0)", "transparent"):
            section_step["style_settings"]["배경색"] = bg_color

        bg_image = section.get("style", {}).get("backgroundImage", "")
        if bg_image and bg_image != "none":
            section_step["style_settings"]["배경이미지"] = bg_image

        # 위젯별 가이드
        for widget in section.get("widgets", []):
            wtype = widget.get("type", "unknown")
            widget_step = {
                "widget_type": wtype,
                "guide": WIDGET_GUIDES.get(wtype, f"⚙️ **{wtype} 위젯** — 위젯 추가 > '{wtype}' 선택."),
            }

            if wtype == "code":
                widget_step["action"] = "CODE_PASTE"
                widget_step["code"] = widget.get("code_content", "")
                widget_step["detail"] = "이 코드를 코드 위젯에 그대로 붙여넣으세요."

            elif wtype == "text":
                widget_step["action"] = "INLINE_STYLE"
                widget_step["html_content"] = widget.get("html_content", "")
                widget_step["inline_styles"] = widget.get("inline_styles", [])
                widget_step["computed_style"] = widget.get("computed_style", {})
                widget_step["detail"] = "텍스트를 입력한 후, 아래 인라인 스타일을 참고하여 서식을 맞추세요."

            elif wtype == "image":
                widget_step["action"] = "IMAGE_UPLOAD"
                widget_step["image_url"] = widget.get("image_url", "")
                widget_step["detail"] = f"이미지 URL: {widget.get('image_url', 'N/A')}"

            elif wtype == "button":
                widget_step["action"] = "BUTTON_SETUP"
                widget_step["button_text"] = widget.get("button_text", "")
                widget_step["button_link"] = widget.get("button_link", "")
                widget_step["button_style"] = widget.get("button_style", {})
                widget_step["detail"] = f"버튼 텍스트: '{widget.get('button_text', '')}', 링크: '{widget.get('button_link', '')}'"

            else:
                widget_step["action"] = "WIDGET_SETUP"
                widget_step["detail"] = f"아임웹에서 '{wtype}' 위젯을 추가하고 설정하세요."

            section_step["widget_steps"].append(widget_step)

        guide["steps"].append(section_step)

    return guide


# ============================================================
# 메인 분석 함수
# ============================================================
async def analyze_imweb_site(url: str, output_path: str = None) -> dict:
    """
    아임웹 사이트를 Playwright로 분석합니다.
    
    Args:
        url: 분석할 아임웹 사이트 URL
        output_path: 결과 저장 경로 (None이면 저장하지 않음)
    
    Returns:
        dict: 분석 결과 + 가이드
    """
    from playwright.async_api import async_playwright

    print(f"🐟 빙어 분석기 가동! URL: {url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="ko-KR"
        )
        page = await context.new_page()

        print("⏳ 페이지 로딩 중...")
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
        except Exception:
            # networkidle 타임아웃 시 load 이벤트로 재시도
            await page.goto(url, wait_until="load", timeout=30000)

        # 추가 대기 (동적 위젯 렌더링)
        await page.wait_for_timeout(3000)

        # 전체 페이지 스크롤 (lazy-load 트리거)
        await page.evaluate("""
            async () => {
                const delay = ms => new Promise(r => setTimeout(r, ms));
                const height = document.body.scrollHeight;
                for (let i = 0; i < height; i += 500) {
                    window.scrollTo(0, i);
                    await delay(100);
                }
                window.scrollTo(0, 0);
            }
        """)
        await page.wait_for_timeout(2000)

        print("🔍 DOM 분석 중...")
        analysis = await page.evaluate(EXTRACT_SCRIPT)

        # 스크린샷 (선택)
        if output_path:
            screenshot_path = os.path.join(os.path.dirname(output_path), "screenshot.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            print(f"📸 스크린샷 저장: {screenshot_path}")

        await browser.close()

    # 가이드 생성
    print("📋 따라만들기 가이드 생성 중...")
    guide = generate_guide(analysis)

    # 풀코드 생성
    print("💻 HTML/CSS 풀코드 생성 중...")
    from code_generator import generate_full_code
    generated_code = generate_full_code(analysis)

    # 최종 결과
    final_result = {
        "analysis": analysis,
        "guide": guide,
        "generated_code": generated_code
    }

    # 파일 저장
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(final_result, f, ensure_ascii=False, indent=2)
        print(f"💾 결과 저장: {output_path}")

        # 풀코드 HTML 파일도 별도 저장
        html_path = os.path.join(os.path.dirname(output_path), "generated.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(generated_code.get("full_page", ""))
        print(f"📄 풀코드 HTML 저장: {html_path}")

    print(f"""
========================================
🐟 분석 완료!
   섹션: {analysis['summary']['total_sections']}개
   위젯: {analysis['summary']['total_widgets']}개
   코드 위젯: {analysis['summary']['code_widgets']}개
   텍스트 위젯: {analysis['summary']['text_widgets']}개
========================================
""")

    return final_result


# ============================================================
# CLI 실행
# ============================================================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python analyzer.py <URL>")
        print("예시: python analyzer.py https://plantism.imweb.me/")
        sys.exit(1)

    url = sys.argv[1]
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output = os.path.join(script_dir, "data", "result.json")

    asyncio.run(analyze_imweb_site(url, output))
