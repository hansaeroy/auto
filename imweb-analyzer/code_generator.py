"""
🐟 빙어자동화 - 아임웹 사이트 → 풀코드 HTML/CSS 생성기
==========================================================
분석 결과를 기반으로 독립 실행 가능한 HTML/CSS/JS 코드를 생성합니다.
"""

import json


def generate_full_code(analysis_result: dict) -> dict:
    """
    분석 결과에서 HTML/CSS/JS 풀코드를 생성합니다.
    
    Returns:
        dict: { html, css, js, full_page }
    """
    sections = analysis_result.get("sections", [])
    title = analysis_result.get("title", "아임웹 클론 페이지")
    global_css = analysis_result.get("global_css", "")
    global_scripts = analysis_result.get("global_scripts", [])
    
    base_css = _generate_base_css()
    css_parts = [base_css]
    if global_css:
        css_parts.append(global_css)
        
    html_parts = []
    js_parts = []
    sections_code = []
    
    for section in sections:
        s_html, s_css, s_js = _generate_section(section)
        html_parts.append(s_html)
        css_parts.append(s_css)
        if s_js:
            js_parts.append(s_js)
            
        # 섹션별 독립 미리보기 HTML 생성 (iframe용)
        # 해당 섹션만 보이게 하기 위해 base_css + global_css + s_css 적용
        s_preview_css = base_css + "\n" + global_css + "\n" + s_css
        s_preview_html = _assemble_page(f"Section {section.get('index')} Preview", s_preview_css, s_html, s_js)
        
        sections_code.append({
            "index": section.get("index"),
            "id": section.get("id"),
            "html": s_html,
            "css": s_css,
            "js": s_js,
            "preview_html": s_preview_html
        })
    
    css_code = "\n\n".join(css_parts)
    html_body = "\n\n".join(html_parts)
    js_code = "\n\n".join(js_parts) if js_parts else ""
    
    full_page = _assemble_page(title, css_code, html_body, js_code, global_scripts)
    
    return {
        "html": html_body,
        "css": css_code,
        "js": js_code,
        "full_page": full_page,
        "sections_code": sections_code
    }


def _generate_base_css() -> str:
    """기본 리셋 및 베이스 스타일"""
    return """/* ── 기본 리셋 ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { font-size: 16px; scroll-behavior: smooth; }
body {
    font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    line-height: 1.6;
    color: #333;
    -webkit-font-smoothing: antialiased;
}
img { max-width: 100%; height: auto; display: block; }
a { text-decoration: none; color: inherit; }
.section-wrap {
    width: 100%;
    position: relative;
}
.section-inner {
    max-width: 1200px;
    margin: 0 auto;
    padding: 40px 20px;
    position: relative;
}"""


def _generate_section(section: dict) -> tuple:
    """섹션 하나를 HTML + CSS + JS로 변환"""
    s_idx = section.get("index", 0)
    s_id = f"section-{s_idx}"
    style = section.get("style", {})
    widgets = section.get("widgets", [])
    
    # 섹션 CSS
    css_rules = []
    bg_color = style.get("backgroundColor", "")
    bg_image = style.get("backgroundImage", "")
    padding = style.get("padding", "")
    min_height = style.get("minHeight", "")
    
    section_css = f"#{s_id} {{"
    if bg_color and bg_color not in ("rgba(0, 0, 0, 0)", "transparent"):
        section_css += f"\n    background-color: {bg_color};"
    if bg_image and bg_image != "none":
        section_css += f"\n    background-image: {bg_image};"
        section_css += "\n    background-size: cover;"
        section_css += "\n    background-position: center;"
    if padding:
        section_css += f"\n    padding: {padding};"
    if min_height and min_height != "0px":
        section_css += f"\n    min-height: {min_height};"
    section_css += "\n}"
    css_rules.append(section_css)
    
    # 위젯 HTML + CSS
    widget_htmls = []
    widget_js_list = []
    
    for widget in widgets:
        w_html, w_css, w_js = _generate_widget(widget, s_idx)
        widget_htmls.append(w_html)
        if w_css:
            css_rules.append(w_css)
        if w_js:
            widget_js_list.append(w_js)
    
    # 섹션 배경 효과 (Canvas 등)
    bg_effects_html = []
    for effect in section.get("background_effects", []):
        if effect.get("type") == "canvas":
            canv_id = effect.get("id") or f"canvas-{s_idx}"
            canv_class = effect.get("className") or ""
            canv_style = effect.get("style") or ""
            bg_effects_html.append(f'<canvas id="{canv_id}" class="{canv_class}" style="{canv_style}"></canvas>')

    html = f'''<section id="{s_id}" class="section-wrap">
    {chr(10).join(bg_effects_html)}
    <div class="section-inner">
{chr(10).join("        " + line for wh in widget_htmls for line in wh.split(chr(10)))}
    </div>
</section>'''
    
    css = "\n\n".join(css_rules)
    js = "\n".join(widget_js_list) if widget_js_list else ""
    
    return html, css, js


def _generate_widget(widget: dict, section_idx: int) -> tuple:
    """위젯 하나를 HTML + CSS + JS로 변환"""
    wtype = widget.get("type", "unknown")
    w_idx = widget.get("index", 0)
    w_id = f"widget-{section_idx}-{w_idx}"
    pos = widget.get("position", {})
    
    if wtype == "code":
        html, css, js = _gen_code_widget(widget, w_id)
    elif wtype == "text":
        html, css, js = _gen_text_widget(widget, w_id)
    elif wtype == "image":
        html, css, js = _gen_image_widget(widget, w_id)
    elif wtype == "button":
        html, css, js = _gen_button_widget(widget, w_id)
    elif wtype == "padding":
        html, css, js = _gen_padding_widget(widget, w_id)
    elif wtype == "hr":
        html, css, js = _gen_hr_widget(widget, w_id)
    else:
        html, css, js = _gen_generic_widget(widget, w_id)
        
    # --- 위치/크기 레이아웃 CSS 자동 주입 ---
    layout_css = f"#{w_id} {{\n    position: relative;\n"
    if pos.get("width"):
        layout_css += f"    width: 100%;\n    max-width: {pos['width']}px;\n    margin-left: auto;\n    margin-right: auto;\n"
    if pos.get("height"):
        layout_css += f"    min-height: {pos['height']}px;\n"
    layout_css += "    margin-bottom: 24px;\n}"
    
    final_css = f"{layout_css}\n{css}" if css.strip() else layout_css
    return html, final_css, js


def _gen_code_widget(widget: dict, w_id: str) -> tuple:
    """코드 위젯 → 원본 HTML을 그대로 삽입"""
    code = widget.get("code_content", "")
    html = f'<div id="{w_id}" class="code-widget">\n{code}\n</div>'
    css = ""
    js = ""
    return html, css, js


def _gen_text_widget(widget: dict, w_id: str) -> tuple:
    """텍스트 위젯 → 인라인 스타일 포함된 HTML 그대로 복원"""
    html_content = widget.get("html_content", "")
    comp_style = widget.get("computed_style", {})
    
    if html_content:
        html = f'<div id="{w_id}" class="text-widget">\n{html_content}\n</div>'
    else:
        text = widget.get("text_content", "")
        html = f'<div id="{w_id}" class="text-widget">{_escape(text)}</div>'
    
    css_props = []
    if comp_style.get("fontFamily"):
        css_props.append(f"    font-family: {comp_style['fontFamily']};")
    if comp_style.get("fontSize"):
        css_props.append(f"    font-size: {comp_style['fontSize']};")
    if comp_style.get("fontWeight"):
        css_props.append(f"    font-weight: {comp_style['fontWeight']};")
    if comp_style.get("color"):
        css_props.append(f"    color: {comp_style['color']};")
    if comp_style.get("lineHeight"):
        css_props.append(f"    line-height: {comp_style['lineHeight']};")
    if comp_style.get("textAlign") and comp_style["textAlign"] != "start":
        css_props.append(f"    text-align: {comp_style['textAlign']};")
    if comp_style.get("letterSpacing") and comp_style["letterSpacing"] != "normal":
        css_props.append(f"    letter-spacing: {comp_style['letterSpacing']};")
    
    css = f"#{w_id} {{\n" + "\n".join(css_props) + "\n}" if css_props else ""
    return html, css, ""


def _gen_image_widget(widget: dict, w_id: str) -> tuple:
    """이미지 위젯"""
    img_url = widget.get("image_url", "")
    alt = widget.get("image_alt", "이미지")
    bg_img = widget.get("background_image", "")
    
    if img_url:
        html = f'<div id="{w_id}" class="image-widget">\n    <img src="{img_url}" alt="{_escape(alt)}" loading="lazy" />\n</div>'
    elif bg_img:
        html = f'<div id="{w_id}" class="image-widget" style="background-image:{bg_img};background-size:cover;background-position:center;width:100%;height:100%;"></div>'
    else:
        html = f'<div id="{w_id}" class="image-widget"><div class="placeholder">이미지</div></div>'
    
    css = f"#{w_id} img {{\n    width: 100%;\n    height: auto;\n    display: block;\n}}"
    return html, css, ""


def _gen_button_widget(widget: dict, w_id: str) -> tuple:
    """버튼 위젯"""
    text = widget.get("button_text", "버튼")
    link = widget.get("button_link", "#")
    btn_style = widget.get("button_style", {})
    
    html = f'<div id="{w_id}" class="button-widget" style="text-align:center;">\n    <a href="{link}" class="btn">{_escape(text)}</a>\n</div>'
    
    css_props = ["    display: inline-block;", "    cursor: pointer;", "    transition: opacity 0.2s;"]
    if btn_style.get("backgroundColor"):
        css_props.append(f"    background-color: {btn_style['backgroundColor']};")
    if btn_style.get("color"):
        css_props.append(f"    color: {btn_style['color']};")
    if btn_style.get("borderRadius"):
        css_props.append(f"    border-radius: {btn_style['borderRadius']};")
    if btn_style.get("fontSize"):
        css_props.append(f"    font-size: {btn_style['fontSize']};")
    if btn_style.get("padding"):
        css_props.append(f"    padding: {btn_style['padding']};")
    if btn_style.get("border"):
        css_props.append(f"    border: {btn_style['border']};")
    
    css = f"#{w_id} .btn {{\n{chr(10).join(css_props)}\n}}\n#{w_id} .btn:hover {{\n    opacity: 0.85;\n}}"
    return html, css, ""


def _gen_padding_widget(widget: dict, w_id: str) -> tuple:
    """여백 위젯"""
    html = f'<div id="{w_id}" class="padding-widget"></div>'
    # height는 공통 레이아웃에서 처리됨
    return html, "", ""


def _gen_hr_widget(widget: dict, w_id: str) -> tuple:
    """구분선 위젯"""
    html = f'<hr id="{w_id}" class="hr-widget" />'
    css = f"#{w_id} {{\n    border: none;\n    border-top: 1px solid #ddd;\n}}"
    return html, css, ""


def _gen_generic_widget(widget: dict, w_id: str) -> tuple:
    """기타 위젯 — 내용 텍스트만 표시"""
    text = widget.get("inner_text", "") or ""
    wtype = widget.get("type", "unknown")
    
    html = f'<div id="{w_id}" class="generic-widget" data-type="{wtype}">'
    if text.strip():
        html += f'\n    <p>{_escape(text[:200])}</p>'
    else:
        html += f'\n    <!-- {wtype} 위젯 -->'
    html += '\n</div>'
    
    return html, "", ""


def _assemble_page(title: str, css: str, html_body: str, js: str, global_scripts: list = None) -> str:
    """완성된 HTML 페이지 조합"""
    js_block = f"\n<script>\n{js}\n</script>" if js else ""
    
    script_tags = []
    if global_scripts:
        for s in global_scripts:
            if s.get("src"):
                script_tags.append(f'<script src="{s["src"]}"></script>')
            elif s.get("content"):
                script_tags.append(f'<script>\n{s["content"]}\n</script>')
    
    scripts_html = "\n".join(script_tags)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_escape(title)}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700&display=swap" rel="stylesheet">
    <style>
{css}
    </style>
</head>
<body>
{html_body}
{scripts_html}
{js_block}
</body>
</html>"""


def _escape(text: str) -> str:
    """HTML 이스케이프"""
    if not text:
        return ""
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))
