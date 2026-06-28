# 13 Security - Job Acquisition Platform v2.0

## 1. Secrets Isolation
To prevent credentials leak, the codebase enforces strict secrets isolation guidelines:
* **Zero Hardcoding**: Passwords, API credentials, and session tokens are strictly prohibited in code files.
* **Environment Configuration**: API keys (e.g. `GEMINI_API_KEY`, `OPENAI_API_KEY`) are managed via a local `.env` file.
* **Minimalist Loader**: Environment variables are loaded manually inside `tailor_resume.py` to prevent dependencies on packages like `python-dotenv`:
  ```python
  def load_env():
      if os.path.exists(".env"):
          with open(".env", "r", encoding="utf-8") as f:
              for line in f:
                  line = line.strip()
                  if line and not line.startswith("#") and "=" in line:
                      k, v = line.split("=", 1)
                      os.environ[k.strip()] = v.strip()
  ```

---

## 2. Browser Cookie & Session Safety
Instead of storing browser cookies, cache files, or authentication tokens in plain text configurations, the system uses CDP session hijacking avoidance:
* **Playwright Connection Over CDP**: The browser manager connects directly to an already running Microsoft Edge instance using Remote Debugging.
* **Session Retentivity**: LinkedIn session cookies and login parameters are kept inside Microsoft Edge's secure sandbox. The platform does not read or export cookies to disk.

---

## 3. CDP Debugging & Port Access Control
Microsoft Edge's Remote Debugging Port represents a potential attack surface. The system implements the following network configurations:
* **Loopback Constraints**: The remote debugging port (`9222`) must bind exclusively to `127.0.0.1`.
* **Subprocess Security**: If `browser_manager.py` spawns a self-healed Edge process, it binds it to loopback, ensuring that no remote systems on the same Wi-Fi network can inspect the browser session.

---

## 4. Local Dashboard Security Guidelines
The dashboard serves as a REST endpoint to approve or skip job applications. By default, it operates on a trust model:
* **Local Subnet Isolation**: The server binds to `localhost:5000`, blocking external network requests.
* **Future Security Recommendations**:
  * **JWT / Token Validation**: Implement token parameters on GET/POST API endpoints to prevent unauthorized local script injections.
  * **HTTPS Bindings**: Enable SSL certificate bindings to encrypt traffic between the browser and the python server.
