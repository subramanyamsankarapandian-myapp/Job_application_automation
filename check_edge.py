import os
import sys
import subprocess
import time
import asyncio
from playwright.async_api import async_playwright

async def check():
    print("Closing existing Edge instances...")
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(2)
    
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    profile_dir = r"f:\jobs automation\edge-profile-temp"
    
    print(f"Launching Edge headlessly with user-data-dir: {profile_dir}...")
    edge_proc = subprocess.Popen([
        edge_path,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile_dir}"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    await asyncio.sleep(3)
    
    print("Connecting Playwright over CDP...")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            print("Successfully connected via CDP!")
            
            context = browser.contexts[0]
            page = context.pages[0] if len(context.pages) > 0 else await context.new_page()
            
            print("Navigating to LinkedIn homepage...")
            await page.goto("https://www.linkedin.com", timeout=30000)
            await page.wait_for_timeout(3000)
            
            print(f"Current URL: {page.url}")
            print(f"Page Title: {await page.title()}")
            
            # Capture diagnostic screenshot
            screenshot_path = "f:\\jobs automation\\linkedin_diagnostic.png"
            await page.screenshot(path=screenshot_path)
            print(f"Screenshot captured at: {screenshot_path}")
            
            body_text = await page.locator("body").inner_text()
            if "Feed" in body_text or "Notifications" in body_text or "Jobs" in body_text:
                print("Status: LOGGED IN to LinkedIn!")
            else:
                print("Status: NOT logged in to LinkedIn (or redirected).")
                
            await browser.close()
    except Exception as e:
        print(f"Error during check: {e}")
    finally:
        print("Terminating Edge process...")
        edge_proc.terminate()

if __name__ == "__main__":
    asyncio.run(check())
