"""
🎨 디자인 래퍼런스 분석 에이전트 (Extractor)
- URL 또는 이미지를 입력받아 디자인 시스템(톤앤매너) 토큰을 추출합니다.
- 추출된 결과는 theme.json 형태로 저장되며, 코드 생성 시 프롬프트 지침으로 사용됩니다.
"""

import os
import json
import base64
from datetime import datetime

# ==============================
# 경로 설정
# ==============================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
THEME_JSON = os.path.join(DATA_DIR, "theme.json")

# TODO: 실제 환경에서는 Gemini Pro Vision API 또는 CSS 파싱 라이브러리를
# 연동하여 이미지/URL에서 실제 컬러와 분석 데이터를 추출합니다.
# 현재는 에이전트의 구조와 연동 테스트를 위한 Mock Extractor로 동작합니다.

class DesignSystemExtractor:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
    
    def extract_from_url(self, url):
        """URL에서 디자인 시스템 추출 (Mock)"""
        print(f"🔍 [분석 에이전트] URL 분석 중: {url}")
        # 실제 구현: Playwright로 페이지 로드 -> 전체 CSS 계산 스타일 추출 -> 가장 많이 쓰인 컬러/폰트 계산
        
        # 임시 Mock 데이터 (사이버 글래스 테마 분석 결과 가정)
        return self._generate_mock_theme("url_extracted", source=url)

    def extract_from_image(self, image_path):
        """이미지(스크린샷)에서 디자인 시스템 추출 (Mock)"""
        print(f"🔍 [분석 에이전트] 스크린샷 이미지 분석 중: {image_path}")
        # 실제 구현: Gemini Pro Vision (gemini-1.5-pro) API 호출
        # 프롬프트: "이 웹 디자인의 기본 배경색, 텍스트 색상, 메인/서브 강조 컬러, 둥글기 값, 여백 컨셉을 JSON 토큰으로 추출해줘"
        
        return self._generate_mock_theme("image_extracted", source=image_path)

    def _generate_mock_theme(self, theme_id, source=""):
        """분석 결과 생성 헬퍼"""
        theme_data = {
            "theme_info": {
                "id": theme_id,
                "name": "추출된 커스텀 테마",
                "source": source,
                "extracted_at": datetime.now().isoformat(),
                "description": "다크 모드 기반의 네온 포인트가 들어간 모던 글래스모피즘 스타일입니다."
            },
            "tokens": {
                "colors": {
                    "bg_main": "#0f172a",          # 기본 배경
                    "bg_panel": "rgba(30, 41, 59, 0.4)", # 패널/카드 배경
                    "text_primary": "#f8fafc",     # 기본 텍스트
                    "text_muted": "#94a3b8",       # 보조 텍스트
                    "primary": "#8b5cf6",          # 주요 강조색 (버튼, 링크 등)
                    "secondary": "#0ea5e9",        # 보조 강조색
                    "border": "rgba(255, 255, 255, 0.1)" # 테두리 색상
                },
                "typography": {
                    "heading_font": "'Outfit', sans-serif",
                    "body_font": "'Pretendard', sans-serif",
                    "base_size": "16px"
                },
                "spacing": {
                    "section_padding": "4rem 2rem",
                    "element_gap": "1.5rem"
                },
                "effects": {
                    "radius_button": "8px",
                    "radius_card": "16px",
                    "glass_blur": "16px",
                    "shadow_soft": "0 4px 30px rgba(0, 0, 0, 0.1)",
                    "shadow_glow": "0 0 20px rgba(139, 92, 246, 0.2)"
                }
            }
        }
        return theme_data

    def save_theme(self, theme_data):
        """추출된 테마를 JSON으로 저장"""
        try:
            with open(THEME_JSON, "w", encoding="utf-8") as f:
                json.dump(theme_data, f, ensure_ascii=False, indent=2)
            print(f"💾 [분석 에이전트] 톤앤매너 토큰 저장 완료: {THEME_JSON}")
            return True
        except Exception as e:
            print(f"❌ [분석 에이전트] 테마 저장 실패: {e}")
            return False

    def get_prompt_context(self):
        """Antigravity 모델에 전달할 프롬프트 지침 텍스트 생성"""
        if not os.path.exists(THEME_JSON):
            return "저장된 톤앤매너 토큰이 없습니다. 기본 스타일을 사용하세요."
            
        try:
            with open(THEME_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            tokens = data.get("tokens", {})
            colors = tokens.get("colors", {})
            typo = tokens.get("typography", {})
            effects = tokens.get("effects", {})
            
            prompt_guidelines = f"""
=== 🎨 디자인 시스템 토큰 필수 적용 지침 ===
코드를 생성할 때, 반드시 아래의 토큰 값들을 CSS 변수(:root) 또는 Tailwind/인라인 스타일에 강제 적용하세요.

[1. 핵심 색상(Colors)]
- 기본 배경(bg_main): {colors.get('bg_main')}
- 패널 배경(bg_panel): {colors.get('bg_panel')}
- 기본 텍스트(text_primary): {colors.get('text_primary')}
- 보조 텍스트(text_muted): {colors.get('text_muted')}
- 주요 강조색(primary): {colors.get('primary')}
- 보조 강조색(secondary): {colors.get('secondary')}
- 테두리(border): {colors.get('border')}

[2. 타이포그래피(Typography)]
- 제목 폰트(heading_font): {typo.get('heading_font')}
- 본문 폰트(body_font): {typo.get('body_font')}

[3. 핵심 효과(Effects & Shape)]
- 버튼 둥글기(radius_button): {effects.get('radius_button')}
- 카드 둥글기(radius_card): {effects.get('radius_card')}
- 유리 블러(glass_blur): {effects.get('glass_blur')}
- 기본 그림자(shadow_soft): {effects.get('shadow_soft')}
- 네온 그림자(shadow_glow): {effects.get('shadow_glow')}

[주의사항]
이 스크린샷을 코드로 변환하되, 스크린샷 원본의 색상이 아닌 위의 '디자인 시스템 토큰 필수 적용 지침'을 최우선으로 적용하여 톤앤매너를 일치시키세요.
==============================================
"""
            return prompt_guidelines
        except Exception as e:
            return f"테마 로드 오류: {e}"

if __name__ == "__main__":
    # 단독 실행 시 테스트
    extractor = DesignSystemExtractor()
    print("🤖 디자인 분석 에이전트 테스트 실행")
    
    # 1. 목업 추출
    theme = extractor.extract_from_url("https://example-reference.com")
    
    # 2. 결과 저장
    extractor.save_theme(theme)
    
    # 3. 프롬프트 지침 출력 (확인용)
    print("\n📝 [에이전트→Antigravity 전달용 프롬프트 컨텍스트]")
    print(extractor.get_prompt_context())
