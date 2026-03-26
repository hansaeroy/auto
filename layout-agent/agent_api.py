"""
📡 레이아웃 수집/동기화 마이크로서비스 (포트: 8001)
===================================================
layout-agent 폴더를 독립적인 API 서버로 구동합니다.
빙어부장(Commander)이 통신으로 찔러주면 수집 및 NotebookLM 동기화를 수행합니다.

실행방법: uvicorn agent_api:app --host 0.0.0.0 --port 8001
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from collector.scraper import run_collection, collect_from_unsection, collect_from_godly, collect_from_landingfolio
from collector.notebooklm_sync import save_layouts_to_notebooklm, search_layouts_from_notebooklm
from collector.config import GALLERY_SITES

app = FastAPI(title="Layout Agent API", version="1.0")


# --- DTOs (Data Transfer Objects) ---
class ScoutRequest(BaseModel):
    action: str = "collect_layouts"
    site: Optional[str] = "unsection"
    category: Optional[str] = None
    max_items: int = 10

class SyncRequest(BaseModel):
    action: str = "sync_layouts"
    layouts: Optional[List[Dict[str, Any]]] = None
    query: Optional[str] = None


# --- 정찰병 (Scout) 엔드포인트 ---
@app.post("/scout/collect")
async def scout_collect(req: ScoutRequest):
    """레이아웃 갤러리 사이트를 수집합니다."""
    print(f"📡 [API:8001] 정찰 명령 수신: action={req.action}, site={req.site}")
    
    try:
        if req.action == "collect_layouts":
            result = await run_collection()
            return {"success": True, "action": req.action, "result": result}
            
        elif req.action == "collect_single_site":
            site_key = req.site
            if site_key not in GALLERY_SITES:
                raise HTTPException(status_code=400, detail=f"알 수 없는 사이트: {site_key}")
                
            from playwright.async_api import async_playwright
            
            results = []
            site_info = GALLERY_SITES[site_key]
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                if site_key == "unsection":
                    cats = [req.category] if req.category else list(site_info["categories"].keys())
                    for c in cats:
                        items = await collect_from_unsection(page, c, req.max_items)
                        results.extend(items)
                elif site_key == "landingfolio":
                    cats = [req.category] if req.category else list(site_info["categories"].keys())
                    for c in cats:
                        items = await collect_from_landingfolio(page, c, req.max_items)
                        results.extend(items)
                elif site_key == "godly":
                    items = await collect_from_godly(page, req.max_items)
                    results.extend(items)

                await browser.close()
                
            return {
                "success": True, 
                "action": req.action, 
                "site": site_key, 
                "collected_count": len(results), 
                "layouts": results
            }
        else:
            raise HTTPException(status_code=400, detail=f"알 수 없는 action: {req.action}")
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# --- 연락병 (Sync) 엔드포인트 ---
@app.post("/sync/notebooklm")
async def sync_notebooklm(req: SyncRequest):
    """수집된 레이아웃을 NotebookLM에 동기화하거나 검색합니다."""
    print(f"📡 [API:8001] 동기화 명령 수신: action={req.action}")
    
    try:
        if req.action == "sync_layouts":
            layouts = req.layouts
            if not layouts:
                from collector.scraper import load_existing_layouts
                data = load_existing_layouts()
                layouts = data.get("layouts", [])
                
            if not layouts:
                return {"success": True, "synced_count": 0, "message": "동기화할 내용 없음"}
                
            await save_layouts_to_notebooklm(layouts)
            return {"success": True, "synced_count": len(layouts)}
            
        elif req.action == "search":
            if not req.query:
                raise HTTPException(status_code=400, detail="검색어(query)가 필요합니다.")
            answer = await search_layouts_from_notebooklm(req.query)
            return {"success": True, "query": req.query, "answer": answer}
            
        else:
            raise HTTPException(status_code=400, detail=f"알 수 없는 action: {req.action}")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
