
import asyncio
from playwright.async_api import async_playwright
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

from collector.scraper import collect_from_unsection

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print("Testing Unsection 'hero' category...")
        items = await collect_from_unsection(page, "hero", max_items=5)
        print(f"Collected items: {len(items)}")
        for item in items:
            print(f"- {item['title']} : {item['url']}")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(test())
