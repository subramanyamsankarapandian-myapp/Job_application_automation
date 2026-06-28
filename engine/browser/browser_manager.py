import os
import sys
import re
import random
import asyncio
import logging
import json
from playwright.async_api import async_playwright

logger = logging.getLogger("platform.browser")

class BrowserManager:
    """
    Manages Playwright connections to Microsoft Edge over CDP.
    Supports persistent profiles, browser self-healing recovery,
    session validation, health checks, and profile isolation.
    """
    def __init__(self, host="127.0.0.1", port=9222, profile_path="storage/edge-profile"):
        self.host = host
        self.port = port
        self.profile_path = profile_path
        self.playwright = None
        self.browser = None
        self.edge_process = None

    async def initialize(self):
        """Starts playwright and connects over CDP."""
        if not self.playwright:
            self.playwright = await async_playwright().start()
        return await self.connect()

    async def connect(self):
        """Connects to Edge over CDP with self-healing options."""
        logger.info(f"Connecting to Edge over CDP ({self.host}:{self.port})...")
        try:
            self.browser = await self.playwright.chromium.connect_over_cdp(f"http://{self.host}:{self.port}")
            logger.info("Successfully connected to Edge browser via CDP!")
            return self.browser
        except Exception as e:
            logger.warning(f"Could not connect to Edge CDP: {e}. Attempting self-healing headless launch...")
            try:
                edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
                import subprocess
                subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                await asyncio.sleep(1)
                
                os.makedirs(self.profile_path, exist_ok=True)
                
                self.edge_process = subprocess.Popen([
                    edge_path,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    "--remote-debugging-port=" + str(self.port),
                    "--user-data-dir=" + os.path.abspath(self.profile_path)
                ])
                logger.info(f"Self-healed Edge process spawned with PID {self.edge_process.pid}. Waiting for port {self.port}...")
                await asyncio.sleep(3)
                
                self.browser = await self.playwright.chromium.connect_over_cdp(f"http://{self.host}:{self.port}")
                logger.info("Successfully connected to self-healed Edge CDP!")
                return self.browser
            except Exception as self_heal_err:
                logger.error(f"Self-healing launch failed: {self_heal_err}")
                raise self_heal_err

    async def ensure_active(self, page):
        """Checks if browser page is active and attempts CDP reconnection if disconnected."""
        try:
            if not page or page.is_closed():
                logger.warning("Target page is closed or invalid. Attempting to recover...")
                if page and hasattr(page, 'context') and page.context:
                    for ctx in page.context.browser.contexts:
                        if len(ctx.pages) > 0:
                            recovered_page = ctx.pages[0]
                            if not recovered_page.is_closed():
                                return recovered_page
                if self.browser and self.browser.is_connected():
                    for ctx in self.browser.contexts:
                        if len(ctx.pages) > 0:
                            recovered_page = ctx.pages[0]
                            if not recovered_page.is_closed():
                                return recovered_page
                return None
            await page.title()
            return page
        except Exception as e:
            logger.warning(f"Page active check failed: {e}. Attempting browser CDP reconnection...")
            try:
                if self.browser:
                    await self.browser.close()
            except Exception:
                pass
            try:
                if self.playwright:
                    await self.playwright.stop()
            except Exception:
                pass

            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.connect_over_cdp(f"http://{self.host}:{self.port}")
            context = self.browser.contexts[0]
            recovered_page = context.pages[0] if len(context.pages) > 0 else await context.new_page()
            await recovered_page.title()
            logger.info("Successfully reconnected to Edge browser via CDP.")
            return recovered_page
        except Exception as reconnect_err:
            logger.error(f"Failed to reconnect to Edge CDP: {reconnect_err}")
            return None

    async def validate_session(self, page, target_url="https://www.linkedin.com/feed/"):
        """Checks if user session is active (e.g. not redirected to login page)."""
        try:
            await page.goto(target_url, wait_until="domcontentloaded", timeout=10000)
            current_url = page.url
            if "login" in current_url.lower() or "signin" in current_url.lower():
                return False
            # Check for common indicators (avatar, search bars, etc.)
            avatar = page.locator(".global-nav__me-photo, button[aria-label*='me'], .nav-person").first
            if await avatar.is_visible(timeout=3000):
                return True
            return False
        except Exception:
            return False

    async def health_check(self):
        """Verifies if the remote debugging port is reachable."""
        try:
            import urllib.request
            with urllib.request.urlopen(f"http://{self.host}:{self.port}/json/version", timeout=3) as conn:
                data = json.loads(conn.read().decode("utf-8"))
                return data is not None
        except Exception:
            return False

    async def close(self):
        """Cleans up browser processes."""
        try:
            if self.browser:
                await self.browser.close()
        except Exception:
            pass
        try:
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            pass
        if self.edge_process:
            try:
                self.edge_process.terminate()
            except Exception:
                pass


# =====================================================================
# Legacy Backwards Compatibility Functional Wrappers
# =====================================================================

async def connect_browser(agent):
    """Legacy wrapper for browser connection."""
    manager = BrowserManager(
        host=agent.config['browser']['debugging_host'],
        port=agent.config['browser']['debugging_port']
    )
    if hasattr(agent, 'playwright') and agent.playwright:
        manager.playwright = agent.playwright
    else:
        agent.playwright = await async_playwright().start()
        manager.playwright = agent.playwright
    agent.browser = await manager.connect()
    agent.edge_process = manager.edge_process
    agent.browser_manager = manager

async def ensure_page_active(agent, page):
    """Legacy wrapper for page checks."""
    if not hasattr(agent, 'browser_manager') or not agent.browser_manager:
        manager = BrowserManager(
            host=agent.config['browser']['debugging_host'],
            port=agent.config['browser']['debugging_port']
        )
        if hasattr(agent, 'playwright') and agent.playwright:
            manager.playwright = agent.playwright
        else:
            agent.playwright = await async_playwright().start()
            manager.playwright = agent.playwright
        manager.browser = getattr(agent, 'browser', None)
        manager.edge_process = getattr(agent, 'edge_process', None)
        agent.browser_manager = manager
    
    active_page = await agent.browser_manager.ensure_active(page)
    
    agent.browser = agent.browser_manager.browser
    agent.playwright = agent.browser_manager.playwright
    agent.edge_process = agent.browser_manager.edge_process
    return active_page

async def handle_linkedin_overlays(agent, page):
    """Intercepts and handles modal overlays."""
    try:
        discard_selectors = [
            "[data-test-modal-id='data-test-easy-apply-discard-confirmation']",
            "[data-test-easy-apply-discard-confirmation]",
            "[class*='discard-confirmation']",
            "div.artdeco-modal:has-text('Discard this application?')",
            "div.artdeco-modal:has-text('discard')"
        ]
        
        discard_dialog = None
        for sel in discard_selectors:
            loc = page.locator(sel).first
            if await loc.is_visible():
                discard_dialog = loc
                break
                
        if discard_dialog:
            logger.info("Overlay Interceptor: Discard confirmation overlay detected. Cancelling discard...")
            cancel_btn_selectors = [
                "button:has-text('Cancel')",
                "button:has-text('Continue applying')",
                "button:has-text('Keep applying')",
                "button:has-text('Go back')",
                "[data-test-dialog-secondary-btn]",
                "button.artdeco-button--secondary"
            ]
            for btn_sel in cancel_btn_selectors:
                btn = discard_dialog.locator(btn_sel).first
                if await btn.is_visible():
                    logger.info(f"Overlay Interceptor: Clicking button to dismiss discard: {btn_sel}")
                    await btn.click()
                    for _ in range(10):
                        if not await discard_dialog.is_visible():
                            break
                        await page.wait_for_timeout(300)
                    logger.info("Discard confirmation closed successfully.")
                    return True

        all_modals = page.locator("[role='alertdialog'], .artdeco-modal, [class*='dialog-container']")
        count = await all_modals.count()
        for idx in range(count):
            modal_el = all_modals.nth(idx)
            if not await modal_el.is_visible():
                continue
            
            is_easy_apply_main = False
            try:
                modal_class = await modal_el.get_attribute("class") or ""
                id_attr = await modal_el.get_attribute("id") or ""
                if "easy-apply" in modal_class.lower() or "easy-apply" in id_attr.lower() or "easyapply" in modal_class.lower():
                    is_easy_apply_main = True
                else:
                    is_easy_apply_main = await modal_el.evaluate("el => el.classList.contains('jobs-easy-apply-modal') || el.querySelector('.jobs-easy-apply-modal') !== null || el.closest('.jobs-easy-apply-modal') !== null")
            except Exception:
                pass
            
            if not is_easy_apply_main:
                close_btn = modal_el.locator("button[aria-label*='Dismiss'], button[aria-label*='Close'], button[class*='close'], .artdeco-modal__dismiss").first
                if await close_btn.is_visible():
                    logger.info("Overlay Interceptor: Secondary alert / notification popup detected. Dismissing...")
                    await close_btn.click()
                    await page.wait_for_timeout(1000)
                    return True

        try:
            await page.evaluate("""() => {
                const el = document.querySelector('aside.msg-overlay-container, #msg-overlay');
                if (el) el.style.display = 'none';
            }""")
        except Exception:
            pass

        try:
            import ats.generic_filler as generic_filler
            await generic_filler.dismiss_cookie_banners(page)
        except Exception:
            pass

    except Exception as e:
        logger.warning(f"Error running handle_linkedin_overlays: {e}")
    return False

async def clear_overlays(agent, page):
    """Cleans up active application modals."""
    try:
        discard_dialog = page.locator("[data-test-modal-id='data-test-easy-apply-discard-confirmation']").first
        if await discard_dialog.is_visible():
            discard_btn = discard_dialog.locator("button:has-text('Discard'), button:has-text('Yes, discard')").first
            if await discard_btn.is_visible():
                await agent.safe_click(page, discard_btn, handle_overlays=False)
                await asyncio.sleep(1.5)
    except Exception:
        pass

    try:
        easy_apply_modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
        if await easy_apply_modal.is_visible():
            close_btn = easy_apply_modal.locator("button[aria-label*='Dismiss']").first
            if await close_btn.is_visible():
                await agent.safe_click(page, close_btn, handle_overlays=False)
                await asyncio.sleep(1)
                discard_dialog = page.locator("[data-test-modal-id='data-test-easy-apply-discard-confirmation']").first
                if await discard_dialog.is_visible():
                    discard_btn = discard_dialog.locator("button:has-text('Discard'), button:has-text('Yes, discard')").first
                    if await discard_btn.is_visible():
                        await agent.safe_click(page, discard_btn, handle_overlays=False)
                        await asyncio.sleep(1)
    except Exception:
        pass
