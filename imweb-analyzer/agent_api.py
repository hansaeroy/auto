"""
📊 분석/코드생성 마이크로서비스 (포트: 8002)
===================================================
imweb-analyzer 폴더를 독립적인 API 서버로 구동합니다.
빙어부장(Commander)이나 웹 UI(server.js)가 통신으로 찔러주면 DOM 분석 및 코드 조립을 수행합니다.

실행방법: uvicorn agent_api:app --host 0.0.0.0 --port 8002
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import json
import os

from analyzer import EXTRACT_SCRIPT
from code_generator import generate_full_code

app = FastAPI(title="Imweb Analyzer API", version="1.0")

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


# --- DTOs (Data Transfer Objects) ---
class AnalyzeRequest(BaseModel):
    action: str = "analyze_url"
    url: Optional[str] = None
    wait_seconds: int = 3
    html: Optional[str] = None
    title: Optional[str] = "분석 대상"

class BuildRequest(BaseModel):
    action: str = "generate_code"
    analysis: Optional[Dict[str, Any]] = None
    analysis_file: Optional[str] = None


# --- 분석관 (Analyzer) 엔드포인트 ---
@app.post("/analyzer/analyze")
async def analyzer_analyze(req: AnalyzeRequest):
    """URL 또는 HTML을 받아 아임웹 DOM 구조를 분석합니다."""
    print(f"📊 [API:8002] 분석 명령 수신: action={req.action}, url={req.url}")
    
    try:
        from playwright.async_api import async_playwright
        
        if req.action == "analyze_url":
            if not req.url:
                raise HTTPException(status_code=400, detail="분석할 URL이 필요합니다.")
                
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(viewport={"width": 1920, "height": 1080})

                await page.goto(req.url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(req.wait_seconds * 1000)

                # DOM 분석 스크립트 실행
                analysis_result = await page.evaluate(EXTRACT_SCRIPT)
                await browser.close()
                
            # 로컬 파일 저장
            os.makedirs(DATA_DIR, exist_ok=True)
            output_path = os.path.join(DATA_DIR, "analysis_result.json")
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(analysis_result, f, ensure_ascii=False, indent=2)
                
            summary = analysis_result.get("summary", {})
            return {
                "success": True, 
                "action": req.action,
                "url": req.url,
                "analysis": analysis_result,
                "output_path": output_path,
                "message": f"섹션 {summary.get('total_sections',0)}개 분석 완료"
            }
            
        elif req.action == "analyze_html":
            if not req.html:
                raise HTTPException(status_code=400, detail="분석할 HTML 문자열이 필요합니다.")
                
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                await page.set_content(req.html)
                await page.wait_for_timeout(1000)
                analysis_result = await page.evaluate(EXTRACT_SCRIPT)
                await browser.close()
                
            return {
                "success": True, 
                "action": req.action,
                "title": req.title,
                "analysis": analysis_result
            }
            
        else:
            raise HTTPException(status_code=400, detail=f"알 수 없는 action: {req.action}")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- 조립공 (Builder) 엔드포인트 ---
@app.post("/builder/generate")
async def builder_generate(req: BuildRequest):
    """분석 결과를 바탕으로 HTML/CSS/JS 풀코드를 조립합니다."""
    print(f"🔨 [API:8002] 조립 명령 수신: action={req.action}")
    
    try:
        analysis = req.analysis
        
        if req.action == "generate_from_file":
            file_path = req.analysis_file or os.path.join(DATA_DIR, "analysis_result.json")
            if not os.path.exists(file_path):
                raise HTTPException(status_code=404, detail=f"분석 파일을 찾을 수 없습니다: {file_path}")
            with open(file_path, "r", encoding="utf-8") as f:
                analysis = json.load(f)
                
        if not analysis:
            raise HTTPException(status_code=400, detail="분석 데이터(analysis)가 필요합니다.")
            
        # 코드 생성
        result = generate_full_code(analysis)
        
        # 파일 저장
        os.makedirs(DATA_DIR, exist_ok=True)
        output_path = os.path.join(DATA_DIR, "generated.html")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result["full_page"])
            
        return {
            "success": True, 
            "action": req.action,
            "html_size": len(result.get("html", "")),
            "css_size": len(result.get("css", "")),
            "js_size": len(result.get("js", "")),
            "output_path": output_path,
            "full_page": result["full_page"]
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
