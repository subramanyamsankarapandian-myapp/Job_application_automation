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
    def __init__(self, host="127.0.0.1", port=9222, profile_path="storage/browser_profile"):
        self.host = host
        self.port = port
        self.profile_path = profile_path
        self.playwright = None
        self.browser = None
        self.edge_process = None
        self.context = None

    async def initialize(self):
        """Starts playwright and connects/launches."""
        if not self.playwright:
            logger.info("Starting Playwright...")
            self.playwright = await async_playwright().start()
        return await self.connect()

    async def connect(self):
        """Launches Edge persistent context directly with dedicated profile."""
        logger.info("Launching Edge")
        profile_path = os.path.abspath(self.profile_path)
        os.makedirs(profile_path, exist_ok=True)
        
        logger.info("Creating context...")
        
        edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        self.context = None
        self.browser_pid = None
        
        # Try all known Edge install locations in priority order
        _edge_candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\Edge\Application\msedge.exe"),
            os.path.join(os.environ.get("PROGRAMFILES", ""), r"Microsoft\Edge\Application\msedge.exe"),
            os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), r"Microsoft\Edge\Application\msedge.exe"),
        ]
        for _candidate in _edge_candidates:
            if _candidate and os.path.exists(_candidate):
                edge_path = _candidate
                break
        logger.info(f"Resolved Edge executable: {edge_path} (exists={os.path.exists(edge_path)})")
        
        launch_args = [
            "--start-maximized",
            "--disable-features=EdgeStartupBoost,EdgePrelaunch",
            "--disable-background-mode",
            "--no-first-run",
            "--no-default-browser-check"
        ]
        
        # BUG FIX: channel='msedge' silently falls back to Playwright's bundled Chromium
        # on Playwright 1.60 when the installed Edge version does not match the expected
        # Playwright channel binary — no exception is raised, so the except block never
        # fires and the code proceeds with plain Chromium, which LinkedIn bot-detects and
        # serves 0 job cards.
        #
        # Fix: try executable_path first (proven to spawn real msedge.exe processes).
        # Only fall back to channel='msedge' if the exe path does not exist.
        if os.path.exists(edge_path):
            try:
                logger.info(f"Attempting launch with executable_path='{edge_path}'...")
                self.context = await self.playwright.chromium.launch_persistent_context(
                    user_data_dir=profile_path,
                    headless=False,
                    executable_path=edge_path,
                    args=launch_args,
                    no_viewport=True
                )
                logger.info("launch_persistent_context returned (executable_path)")
            except Exception as e:
                logger.warning(f"Launch with executable_path failed: {e}. Trying channel='msedge' fallback...")
                try:
                    logger.info("Attempting launch with channel='msedge'...")
                    self.context = await self.playwright.chromium.launch_persistent_context(
                        user_data_dir=profile_path,
                        headless=False,
                        channel="msedge",
                        args=launch_args,
                        no_viewport=True
                    )
                    logger.info("launch_persistent_context returned (channel=msedge)")
                except Exception as fallback_err:
                    logger.error(f"Both launch strategies failed. executable_path error: {e} | channel error: {fallback_err}")
                    import traceback
                    traceback_print = traceback.format_exc()
                    logger.error(traceback_print)
                    raise fallback_err
        else:
            logger.warning(f"Edge executable not found at any known path. Falling back to channel='msedge'...")
            try:
                logger.info("Attempting launch with channel='msedge'...")
                self.context = await self.playwright.chromium.launch_persistent_context(
                    user_data_dir=profile_path,
                    headless=False,
                    channel="msedge",
                    args=launch_args,
                    no_viewport=True
                )
                logger.info("launch_persistent_context returned (channel=msedge)")
            except Exception as fallback_err:
                logger.error(f"Fallback launch with channel='msedge' also failed: {fallback_err}")
                import traceback
                traceback_print = traceback.format_exc()
                logger.error(traceback_print)
                raise fallback_err

        logger.info("Context created")
        
        # Step 5 - Verify BrowserManager Details
        print(f"Edge executable:\n{edge_path}")
        print(f"Channel:\nmsedge")
        print(f"User Data Directory:\n{profile_path}")
        print(f"Launch Args:\n{launch_args}")
        print(f"Browser Context Object:\n{self.context}")
        print(f"Page Count:\n{len(self.context.pages)}")
        sys.stdout.flush()

        if len(self.context.pages) == 0:
            logger.info("No pages found in context, creating new page...")
            await self.context.new_page()

        # Capture and log PID by scanning active processes for the unique profile path
        try:
            import psutil
            abs_profile_path = os.path.abspath(self.profile_path).lower()
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                if proc.info['name'] and 'msedge' in proc.info['name'].lower():
                    cmdline = proc.info['cmdline']
                    if cmdline and any(abs_profile_path in arg.lower() for arg in cmdline):
                        self.browser_pid = proc.info['pid']
                        logger.info(f"Browser process identified. PID: {self.browser_pid}")
                        break
        except Exception as pid_err:
            import traceback
            traceback.print_exc()
            logger.error(f"Could not retrieve browser process PID: {pid_err}")
            raise pid_err
        
        # Print details as requested
        try:
            logger.info(f"Context Object: {self.context}")
            logger.info(f"Number of Pages: {len(self.context.pages)}")
            if len(self.context.pages) > 0:
                logger.info(f"Current URL: {self.context.pages[0].url}")
        except Exception as info_err:
            import traceback
            traceback.print_exc()
            logger.error(f"Could not retrieve context info: {info_err}")
            raise info_err

        # Mock self.browser to support self.browser.contexts[0]
        class MockBrowser:
            def __init__(self, context):
                self.contexts = [context]
                self.version = "msedge"
            def is_connected(self):
                return True
            async def close(self):
                await self.contexts[0].close()
                
        self.browser = MockBrowser(self.context)
        return self.browser

    async def ensure_active(self, page):
        """Checks if browser page is active and attempts reconnection if disconnected."""
        try:
            if not page or page.is_closed():
                logger.warning("Target page is closed or invalid. Attempting to recover...")
                if page and hasattr(page, 'context') and page.context:
                    for ctx in page.context.browser.contexts:
                        if len(ctx.pages) > 0:
                            recovered_page = ctx.pages[0]
                            if not recovered_page.is_closed():
                                return recovered_page
                if self.browser:
                    for ctx in self.browser.contexts:
                        if len(ctx.pages) > 0:
                            recovered_page = ctx.pages[0]
                            if not recovered_page.is_closed():
                                return recovered_page
                return None
            await page.title()
            return page
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.warning(f"Page active check failed: {e}. Attempting browser reconnection...")
            try:
                try:
                    if self.browser:
                        await self.browser.close()
                except Exception as close_err:
                    import traceback
                    traceback.print_exc()
                    logger.error(f"Failed to close browser: {close_err}")
                    raise close_err
                try:
                    if self.playwright:
                        await self.playwright.stop()
                except Exception as stop_err:
                    import traceback
                    traceback.print_exc()
                    logger.error(f"Failed to stop playwright: {stop_err}")
                    raise stop_err

                logger.info("Starting Playwright...")
                self.playwright = await async_playwright().start()
                await self.connect()
                context = self.browser.contexts[0]
                recovered_page = context.pages[0] if len(context.pages) > 0 else await context.new_page()
                await recovered_page.bring_to_front()
                await recovered_page.title()
                logger.info("Successfully reconnected to Edge browser.")
                return recovered_page
            except Exception as reconnect_err:
                import traceback
                traceback.print_exc()
                logger.error(f"Failed to reconnect to Edge browser: {reconnect_err}")
                raise reconnect_err

    async def validate_session(self, page, target_url="https://www.linkedin.com/feed/"):
        """Checks if user session is active (e.g. not redirected to login page)."""
        try:
            await self.safe_navigate(page, target_url, timeout_ms=10000)
            current_url = page.url
            if "login" in current_url.lower() or "signin" in current_url.lower():
                return False
            # Check for common indicators (avatar, search bars, etc.)
            avatar = page.locator(".global-nav__me-photo, button[aria-label*='me'], .nav-person").first
            if await avatar.is_visible(timeout=3000):
                return True
            return False
        except Exception as e:
            logger.warning(f"validate_session failed: {e}")
            return False

    async def health_check(self):
        """Verifies if browser is running and connected."""
        try:
            if self.browser and self.browser.is_connected():
                return True
            return False
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"health_check failed: {e}")
            raise e

    async def close(self):
        """Cleans up browser processes."""
        logger.info("Closing Playwright browser and cleaning up Edge processes...")
        try:
            if self.browser:
                try:
                    await asyncio.wait_for(self.browser.close(), timeout=5.0)
                    logger.info("Playwright browser closed successfully.")
                except asyncio.TimeoutError:
                    logger.warning("Timeout closing Playwright browser context.")
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Error closing browser: {e}")
            raise e
        try:
            if self.playwright:
                try:
                    await asyncio.wait_for(self.playwright.stop(), timeout=5.0)
                    logger.info("Playwright stopped successfully.")
                except asyncio.TimeoutError:
                    logger.warning("Timeout stopping Playwright.")
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Error stopping playwright: {e}")
            raise e
            
        # Clean up only the exact Edge automation process PID and its children
        try:
            if hasattr(self, 'browser_pid') and self.browser_pid:
                import psutil
                if psutil.pid_exists(self.browser_pid):
                    proc = psutil.Process(self.browser_pid)
                    logger.info(f"Killing Edge automation process PID {self.browser_pid} and children...")
                    for child in proc.children(recursive=True):
                        try:
                            logger.info(f"Killing child process PID {child.pid}...")
                            child.kill()
                        except Exception as child_err:
                            import traceback
                            traceback.print_exc()
                            logger.error(f"Failed to kill child: {child_err}")
                            raise child_err
                    try:
                        proc.kill()
                    except Exception as proc_err:
                        import traceback
                        traceback.print_exc()
                        logger.error(f"Failed to kill main process: {proc_err}")
                        raise proc_err
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Error cleaning up Edge automation process by PID: {e}")
            raise e

    def setup_page_listeners(self, page, trace_logs_list=None):
        """Sets up console, network error, and page error listeners."""
        if trace_logs_list is None:
            trace_logs_list = []
            
        if getattr(page, '_listeners_attached', False):
            return trace_logs_list
        page._listeners_attached = True
            
        def log_console(msg):
            msg_text = msg.text or ""
            if "chrome-extension://" in msg_text or "invalid" in msg_text or "Failed to load resource" in msg_text:
                return
            text = f"BROWSER CONSOLE [{msg.type}]: {msg_text}"
            if msg.type in ["error", "warning"]:
                logger.error(text)
            else:
                logger.info(text)
            trace_logs_list.append(text)


        def log_request_failed(req):
            url = req.url or ""
            if "chrome-extension://" in url or "invalid" in url or "data:" in url:
                return
            text = f"BROWSER NETWORK FAILURE: {req.method} {url} - Error: {req.failure}"
            logger.error(text)
            trace_logs_list.append(text)

        def log_page_error(err):
            text = f"BROWSER PAGE UNCAUGHT ERROR: {err.message}\nStack:\n{err.stack}"
            logger.error(text)
            trace_logs_list.append(text)

        page.on("console", log_console)
        page.on("requestfailed", log_request_failed)
        page.on("pageerror", log_page_error)
        
        return trace_logs_list


    async def safe_navigate(self, page, url, timeout_ms=30000):
        """
        Safely navigates to a URL, checking for empty/file URLs,
        waiting for navigation completion, capturing exceptions/timeouts,
        and taking screenshots/HTML/traces on failure.
        """
        logger.info(f"SAFE NAVIGATION TRIGGERED: Target URL -> {url}")
        
        if not url:
            logger.error("Navigation Error: The URL is empty or undefined!")
            return False
            
        if not isinstance(url, str):
            logger.error(f"Navigation Error: URL is not a string! Type: {type(url)}")
            return False
            
        if url.startswith("file://"):
            logger.warning(f"Navigation Warning: A local file URL is being opened: {url}")
            import traceback
            logger.warning("Stack trace calling local file navigation:\n" + "".join(traceback.format_stack()))
            
        trace_logs = self.setup_page_listeners(page)
        
        tracing_enabled = False
        try:
            if hasattr(page, 'context') and page.context:
                await page.context.tracing.start(screenshots=True, snapshots=True, sources=True)
                tracing_enabled = True
        except Exception as e:
            logger.warning(f"Could not start Playwright tracing: {e}")

        logger.info(f"Executing page.goto() for URL: {url} (timeout: {timeout_ms}ms)")
        
        try:
            response = await page.goto(url, wait_until="load", timeout=timeout_ms)
            if response:
                logger.info(f"Navigation complete! HTTP Status: {response.status} for {url}")
                logger.info(f"Actual loaded page URL: {page.url}")
                
                body_content = await page.content()
                if not body_content or body_content == "<html><head></head><body></body></html>" or len(body_content) < 150:
                    logger.warning("Loaded page body appears to be completely empty/blank!")
                    
                if tracing_enabled:
                    await page.context.tracing.stop()
                return True
            else:
                logger.warning(f"Navigation returned no response object for {url}")
                
        except asyncio.TimeoutError as te:
            logger.error(f"Navigation Timeout Error after {timeout_ms}ms: {te}")
            await self._handle_navigation_failure(page, url, "timeout", trace_logs, tracing_enabled)
            raise te
        except Exception as e:
            logger.error(f"Playwright Exception during navigation: {e}")
            await self._handle_navigation_failure(page, url, type(e).__name__, trace_logs, tracing_enabled)
            raise e
            
        return False

    async def _handle_navigation_failure(self, page, url, failure_reason, trace_logs, tracing_enabled):
        """Captures page state (screenshot, HTML, tracing, console logs) on navigation failure."""
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        sanitized_url = re.sub(r'[^a-zA-Z0-9]', '_', url)[:50]
        
        os.makedirs("storage/screenshots", exist_ok=True)
        os.makedirs("storage/html_snapshots", exist_ok=True)
        os.makedirs("storage/logs", exist_ok=True)
        
        screenshot_path = f"storage/screenshots/nav_fail_{timestamp}_{sanitized_url}.png"
        try:
            await page.screenshot(path=screenshot_path, full_page=True)
            logger.info(f"Saved navigation failure screenshot: {screenshot_path}")
        except Exception as se:
            logger.error(f"Failed to capture screenshot: {se}")

        html_path = f"storage/html_snapshots/nav_fail_{timestamp}_{sanitized_url}.html"
        try:
            html_content = await page.content()
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            logger.info(f"Saved navigation failure HTML snapshot: {html_path}")
        except Exception as he:
            logger.error(f"Failed to save HTML snapshot: {he}")

        if tracing_enabled:
            trace_path = f"storage/logs/trace_fail_{timestamp}_{sanitized_url}.zip"
            try:
                await page.context.tracing.stop(path=trace_path)
                logger.info(f"Saved navigation failure Playwright trace: {trace_path}")
            except Exception as te:
                logger.error(f"Failed to save Playwright trace: {te}")
                
        log_path = f"storage/logs/console_fail_{timestamp}_{sanitized_url}.log"
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(f"Failure Reason: {failure_reason}\nTarget URL: {url}\n\n")
                f.write("--- Console/Network logs ---\n")
                f.write("\n".join(trace_logs))
            logger.info(f"Saved navigation failure console log: {log_path}")
        except Exception as le:
            logger.error(f"Failed to save console log: {le}")


# =====================================================================
# Legacy Backwards Compatibility Functional Wrappers
# =====================================================================

async def connect_browser(agent):
    """Legacy wrapper for browser connection."""
    logger.info("Creating BrowserManager...")
    browser_cfg = agent.config.get('browser', {}) if hasattr(agent, 'config') and isinstance(agent.config, dict) else {}
    manager = BrowserManager(
        host=browser_cfg.get('debugging_host', '127.0.0.1'),
        port=browser_cfg.get('debugging_port', 9222)
    )
    logger.info("BrowserManager created")
    if hasattr(agent, 'playwright') and agent.playwright:
        manager.playwright = agent.playwright
    else:
        logger.info("Starting Playwright...")
        agent.playwright = await async_playwright().start()
        manager.playwright = agent.playwright
    agent.browser = await manager.connect()
    agent.browser_manager = manager

async def ensure_page_active(agent, page):
    """Legacy wrapper for page checks."""
    if not hasattr(agent, 'browser_manager') or not agent.browser_manager:
        browser_cfg = agent.config.get('browser', {}) if hasattr(agent, 'config') and isinstance(agent.config, dict) else {}
        manager = BrowserManager(
            host=browser_cfg.get('debugging_host', '127.0.0.1'),
            port=browser_cfg.get('debugging_port', 9222)
        )
        if hasattr(agent, 'playwright') and agent.playwright:
            manager.playwright = agent.playwright
        else:
            logger.info("Starting Playwright...")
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
            except Exception as get_attr_err:
                import traceback
                traceback.print_exc()
                logger.error(f"Error checking modal attributes: {get_attr_err}")
                raise get_attr_err
            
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
        except Exception as eval_err:
            import traceback
            traceback.print_exc()
            logger.error(f"Error hiding message overlay: {eval_err}")
            raise eval_err

        try:
            import engine.ats.generic_filler as generic_filler
            await generic_filler.dismiss_cookie_banners(page)
        except Exception as cookie_err:
            import traceback
            traceback.print_exc()
            logger.error(f"Error dismissing cookie banners: {cookie_err}")
            raise cookie_err

    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"Error running handle_linkedin_overlays: {e}")
        raise e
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
    except Exception as discard_err:
        import traceback
        traceback.print_exc()
        logger.error(f"Error checking/dismissing discard dialog: {discard_err}")
        raise discard_err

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
    except Exception as clear_err:
        import traceback
        traceback.print_exc()
        logger.error(f"Error in clear_overlays: {clear_err}")
        raise clear_err
