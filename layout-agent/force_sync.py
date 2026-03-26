
import asyncio
import json
import os
import sys

# 프로젝트 루트 및 패키지 경로 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = "c:/Users/medim/OneDrive/문서/code/자동화연구원/layout-agent"
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from collector.notebooklm_sync import save_layouts_to_notebooklm

async def force_sync():
    layouts_file = os.path.join(PROJECT_ROOT, "data", "layouts.json")
    if not os.path.exists(layouts_file):
        print(f"❌ 레이아웃 파일이 없습니다: {layouts_file}")
        return

    with open(layouts_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    layouts = data.get("layouts", [])
    if not layouts:
        print("ℹ️ 동기화할 레이아웃이 없습니다.")
        return

    print(f"🔄 총 {len(layouts)}개 레이아웃 강제 동기화 시작...")
    # 전체 동기화 실행
    await save_layouts_to_notebooklm(layouts)

if __name__ == "__main__":
    asyncio.run(force_sync())
