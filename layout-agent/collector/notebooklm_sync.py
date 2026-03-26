"""
📚 NotebookLM 연동 모듈
- 수집된 레이아웃을 NotebookLM에 저장합니다.
- 전용 노트북에 URL을 소스로, 설명을 노트로 추가합니다.
"""

import asyncio
import json
import sys
import os

# notebooklm-py 패키지 경로 추가
NOTEBOOKLM_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "notebooklm-py", "src"
)
if NOTEBOOKLM_PATH not in sys.path:
    sys.path.insert(0, NOTEBOOKLM_PATH)

from notebooklm import NotebookLMClient
from collector.config import NOTEBOOKLM_NOTEBOOK_TITLE, SECTION_CATEGORIES


async def get_or_create_notebook(client):
    """'웹 레이아웃 라이브러리' 노트북을 찾거나 새로 생성"""
    notebooks = await client.notebooks.list()

    for nb in notebooks:
        if nb.title == NOTEBOOKLM_NOTEBOOK_TITLE:
            print(f"  📓 기존 노트북 발견: {nb.title} (ID: {nb.id})")
            return nb

    # 없으면 새로 생성
    nb = await client.notebooks.create(NOTEBOOKLM_NOTEBOOK_TITLE)
    print(f"  📓 노트북 생성: {nb.title} (ID: {nb.id})")
    return nb


async def save_layouts_to_notebooklm(layouts):
    """수집된 레이아웃을 NotebookLM에 저장"""
    if not layouts:
        print("  ℹ️ 저장할 새 레이아웃이 없습니다.")
        return

    print(f"\n📚 NotebookLM에 {len(layouts)}개 레이아웃 저장 시작...")

    try:
        # 💡 로컬 storage_state.json 파일 탐색 (절대 경로)
        # collector/ 디렉토리 기준 상위 디렉토리(루트) 확인
        current_dir = os.path.dirname(os.path.abspath(__file__))
        root_dir = os.path.dirname(current_dir)
        local_storage = os.path.join(root_dir, "storage_state.json")
        
        st_path = local_storage if os.path.exists(local_storage) else None
        
        if st_path:
            print(f"  🔑 로컬 인증 세션 사용: {st_path}")
        else:
            print("  ⚠️ 로컬 인증 파일을 찾을 수 없어 기본 경로를 시도합니다.")
        
        async with await NotebookLMClient.from_storage(path=st_path) as client:
            notebook = await get_or_create_notebook(client)
            saved_count = 0

            # 카테고리별로 그룹핑하여 노트 생성
            by_category = {}
            for layout in layouts:
                cat = layout.get("category", "기타")
                if cat not in by_category:
                    by_category[cat] = []
                by_category[cat].append(layout)

            for category, cat_layouts in by_category.items():
                # 카테고리별 요약 노트 생성
                note_content = f"# 📐 {category.upper()} 섹션 레이아웃 수집\n\n"
                note_content += f"수집일: {cat_layouts[0].get('collected_at', 'N/A')}\n"
                note_content += f"수집 개수: {len(cat_layouts)}개\n\n"

                for i, layout in enumerate(cat_layouts, 1):
                    note_content += f"## {i}. {layout.get('title', '제목 없음')}\n"
                    note_content += f"- 소스: {layout.get('source', 'N/A')}\n"
                    note_content += f"- URL: {layout.get('url', 'N/A')}\n"
                    note_content += f"- 카테고리: {layout.get('category', 'N/A')}\n\n"

                try:
                    await client.notes.create(notebook.id, note_content)
                    saved_count += len(cat_layouts)
                    print(f"  ✅ [{category}] {len(cat_layouts)}개 레이아웃 노트 저장 완료")
                except Exception as e:
                    print(f"  ❌ [{category}] 노트 저장 실패: {e}")

                await asyncio.sleep(0.5)  # API 부하 방지

            # 주요 URL들을 소스로 추가 (상위 20개)
            top_urls = []
            for layout in layouts[:20]:
                url = layout.get("url", "")
                if url.startswith("http"):
                    top_urls.append(url)

            for url in top_urls:
                try:
                    await client.sources.add_url(notebook.id, url)
                    print(f"  🔗 소스 추가: {url[:60]}...")
                    await asyncio.sleep(1)
                except Exception as e:
                    print(f"  ⚠️ 소스 추가 실패: {e}")

            print(f"\n  📊 NotebookLM 저장 완료: {saved_count}개 레이아웃")

    except Exception as e:
        print(f"  ❌ NotebookLM 연결 실패: {e}")
        print("  💡 'python -m notebooklm.notebooklm_cli login'으로 먼저 로그인하세요.")


async def search_layouts_from_notebooklm(query):
    """NotebookLM에서 상황에 맞는 레이아웃 검색"""
    print(f"\n🔍 NotebookLM에서 검색: '{query}'")

    try:
        # 💡 로컬 storage_state.json 파일 탐색 (절대 경로)
        # collector/ 디렉토리 기준 상위 디렉토리(루트) 확인
        current_dir = os.path.dirname(os.path.abspath(__file__))
        root_dir = os.path.dirname(current_dir)
        local_storage = os.path.join(root_dir, "storage_state.json")
        
        st_path = local_storage if os.path.exists(local_storage) else None
        
        if st_path:
            print(f"  🔑 로컬 인증 세션 사용: {st_path}")
        else:
            print("  ⚠️ 로컬 인증 파일을 찾을 수 없어 기본 경로를 시도합니다.")
        
        async with await NotebookLMClient.from_storage(path=st_path) as client:
            notebook = await get_or_create_notebook(client)
            result = await client.chat.ask(notebook.id, query)
            print(f"\n📝 검색 결과:\n{result.answer}")
            return result.answer
    except Exception as e:
        print(f"  ❌ 검색 실패: {e}")
        return None


if __name__ == "__main__":
    # 테스트: NotebookLM에서 레이아웃 검색
    query = "SaaS 랜딩페이지에 적합한 히어로 섹션 레이아웃을 추천해줘"
    asyncio.run(search_layouts_from_notebooklm(query))
