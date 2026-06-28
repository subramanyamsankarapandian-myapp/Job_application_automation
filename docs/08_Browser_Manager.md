# 08 Browser Manager - Job Acquisition Platform v2.0

## 1. CDP Remote Debugging Connection & Isolation
Rather than initializing a standard automated browser context that requires local credentials or risks prompt blocks, the platform attaches to an active instance of Microsoft Edge over Chrome DevTools Protocol (CDP) on port `9222`.

This is implemented using the `BrowserManager` class, which separates user profiles to ensure profile isolation (stored inside `storage/edge-profile/` instead of overriding local user profiles).

---

## 2. BrowserManager Class Interface

The `BrowserManager` class exposes the following attributes and methods:

### 2.1 Properties
* `host` (str): Host address (default `127.0.0.1`).
* `port` (int): CDP remote debugging port (default `9222`).
* `profile_path` (str): Location of isolated persistent profiles.
* `playwright` (Playwright): Active Playwright runner.
* `browser` (Browser): Chromium/Edge browser context instance.

### 2.2 Core Methods
* `initialize()`: Boots up Playwright process and calls `connect()`.
* `connect()`: Connects over CDP; triggers subprocess-based self-healing launch if port is closed.
* `ensure_active(page)`: Health check on active page title; performs full session recovery if disconnected.
* `validate_session(page, url)`: Navigation check to confirm session authentication cookies (e.g. not redirected to login page).
* `health_check()`: Verifies if the CDP debugging port is reachable and returning version responses.
* `close()`: Closes browser handles and stops playwright.

---

## 3. Browser Self-Healing Pipeline
The `BrowserManager.connect()` method implements a self-healing pipeline when connection errors occur:

```mermaid
graph TD
    A[Connect via CDP on Port 9222] -->|Success| B[Return Browser Instance]
    A -->|Failure| C[Kill local msedge.exe processes]
    C --> D[Spawn new Edge process in headless mode via subprocess]
    D --> E[Wait for Port 9222 to open]
    E --> F[Reconnect via CDP]
```

### Self-Healing Launch Flags:
If the primary connection fails, Edge is spawned with specific subprocess arguments:
* `--remote-debugging-port=9222`: Exposes the CDP endpoint.
* `--user-data-dir=f:\jobs automation\storage\edge-profile`: Utilizes a custom user data directory for cookies persistence.
* `--headless=new`: Prevents launching a graphical window when running in background environments.
* `--no-sandbox` & `--disable-gpu`: Prevents execution halts in containerized or low-spec OS layers.

---

## 4. Backwards-Compatible Functional Wrappers
To avoid breaking the core agent engine (`agent.py`) or legacy integration test suites, module-level functional wrappers delegate directly to a default `BrowserManager` instance:
* `connect_browser(agent)`: Instantiates the manager, registers it as `agent.browser_manager`, and connects.
* `ensure_page_active(agent, page)`: Wraps `manager.ensure_active()`, keeping browser properties in sync.
* `handle_linkedin_overlays(agent, page)`: Intercepts and handles modals/discard dialogs.
* `clear_overlays(agent, page)`: Cleans up active modal containers.
