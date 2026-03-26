
import sys
import os
import tempfile
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

# notebooklm-py 패키지 경로 추가
sys.path.insert(0, r"c:\Users\medim\OneDrive\문서\code\자동화연구원\notebooklm-py\src")
from notebooklm.cli.session import get_storage_path

def manual_login():
    storage_path = get_storage_path()
    
    # 대표님의 크롬 경로 (실제 설치된 크롬을 쓰면 구글이 안심합니다)
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome_path):
        chrome_path = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

    print(f"🚀 시스템에 설치된 실제 Chrome을 사용하여 보안 검사를 우회합니다...")
    print(f"📁 크롬 경로: {chrome_path}")
    
    storage_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    
    try:
        with sync_playwright() as p:
            # executable_path를 지정하여 실제 크롬 사용
            # '--disable-blink-features=AutomationControlled'는 내가 로봇이 아님을 알리는 마법의 주문입니다.
            browser = p.chromium.launch(
                executable_path=chrome_path,
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-infobars",
                    "--window-position=100,100",
                    "--window-size=1200,800"
                ]
            )
            
            # 구글이 자동화를 감지하지 못하도록 추가 설정
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            )
            
            page = context.new_page()
            
            # navigator.webdriver를 false로 조작 (스텔스 모드)
            page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            page.goto("https://notebooklm.google.com/")
            
            print("\n" + "!" * 50)
            print("1. 새로 뜬 Chrome 창에서 '구글 로그인'을 진행해주세요.")
            print("2. '안전하지 않은 브라우저' 경고가 이제는 뜨지 않을 겁니다.")
            print("3. NotebookLM 홈 화면이 완전히 나오면 이 터미널에서 ENTER를 눌러주세요.")
            print("!" * 50 + "\n")
            
            input("[로그인 완료 후 여기서 ENTER를 눌러주세요] ")
            
            context.storage_state(path=str(storage_path))
            print(f"\n✅ 빙어부장이 인증 정보를 안전하게 저장했습니다: {storage_path}")
            browser.close()
            
    except Exception as e:
        print(f"\n❌ 로그인 도중 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    manual_login()
