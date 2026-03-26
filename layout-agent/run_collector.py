"""
🚀 메인 실행 스크립트
- 수집 에이전트 실행 → NotebookLM 저장 → 결과 리포트
"""

import asyncio
import sys
import os

# 프로젝트 루트를 path에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from collector.scraper import run_collection
from collector.notebooklm_sync import save_layouts_to_notebooklm


async def main():
    """전체 파이프라인 실행"""
    print("🎨 웹 레이아웃 디자인 에이전트")
    print("=" * 60)

    # 1단계: 웹사이트 수집
    print("\n📌 1단계: 디자인 갤러리에서 레이아웃 수집")
    new_layouts = await run_collection()

    # 2단계: NotebookLM에 저장
    if new_layouts:
        print("\n📌 2단계: NotebookLM에 저장")
        await save_layouts_to_notebooklm(new_layouts)
    else:
        print("\n📌 2단계: 새로 수집된 레이아웃 없음, NotebookLM 저장 스킵")

    print("\n✅ 모든 작업 완료!")


if __name__ == "__main__":
    asyncio.run(main())
