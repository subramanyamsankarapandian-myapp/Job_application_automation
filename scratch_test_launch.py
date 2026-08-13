import asyncio
import os
import traceback
from playwright.async_api import async_playwright

async def run_diagnostics():
    print("--- Playwright Edge Launch Diagnostics ---")
    profile_path = os.path.abspath("storage/browser_profile_test")
    os.makedirs(profile_path, exist_ok=True)
    print(f"User data directory: {profile_path}")
    
    launch_args = [
        "--start-maximized",
        "--disable-features=EdgeStartupBoost,EdgePrelaunch",
        "--disable-background-mode",
        "--no-first-run",
        "--no-default-browser-check"
    ]
    
    print("Starting Playwright...")
    try:
        pw = await async_playwright().start()
        print("Playwright started successfully.")
    except Exception as e:
        print("CRITICAL: Failed to start Playwright itself:")
        traceback.print_exc()
        return

    # Method 1: Channel 'msedge'
    print("\n--- TEST 1: Launch persistent context with channel='msedge' ---")
    try:
        context = await pw.chromium.launch_persistent_context(
            user_data_dir=profile_path,
            headless=False,
            channel="msedge",
            args=launch_args,
            no_viewport=True
        )
        print("SUCCESS: Edge opened successfully with channel='msedge'")
        print(f"Browser version: {context.browser.version if context.browser else 'Unknown'}")
        print(f"Pages: {len(context.pages)}")
        await context.close()
    except Exception as e:
        print("FAILED: Launch with channel='msedge' threw exception:")
        traceback.print_exc()

    # Method 2: Direct executable_path
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    print(f"\n--- TEST 2: Launch persistent context with executable_path='{edge_path}' ---")
    if not os.path.exists(edge_path):
        print(f"WARNING: File does not exist at {edge_path}")
    else:
        try:
            context = await pw.chromium.launch_persistent_context(
                user_data_dir=profile_path,
                headless=False,
                executable_path=edge_path,
                args=launch_args,
                no_viewport=True
            )
            print("SUCCESS: Edge opened successfully with executable_path")
            print(f"Pages: {len(context.pages)}")
            await context.close()
        except Exception as e:
            print("FAILED: Launch with executable_path threw exception:")
            traceback.print_exc()

    await pw.stop()
    print("\n--- Diagnostics Finished ---")

if __name__ == "__main__":
    asyncio.run(run_diagnostics())
