import asyncio
import os
import re
import logging
import question_engine
import winsound
import datetime

logger = logging.getLogger("platform.ats")

async def capture_snapshot(page, name):
    try:
        os.makedirs("storage/screenshots/real_world", exist_ok=True)
        os.makedirs("storage/html_snapshots", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
        
        # Take screenshot
        screenshot_path = f"storage/screenshots/real_world/{timestamp}_{name}.png"
        await page.screenshot(path=screenshot_path, timeout=5000)
        
        # Save HTML
        html_path = f"storage/html_snapshots/{timestamp}_{name}.html"
        html_content = await page.content()
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
            
        logger.info(f"Captured real-world step: {name} (saved to {screenshot_path} and {html_path})")
    except Exception as e:
        logger.warning(f"Failed to capture real-world snapshot for {name}: {e}")

def play_alert():
    try:
        winsound.Beep(1000, 500)
    except Exception:
        pass

async def detect_captcha(page):
    captcha_selectors = [
        "iframe[src*='recaptcha']",
        "iframe[src*='hcaptcha']",
        "iframe[src*='arkose']",
        ".g-recaptcha",
        ".h-captcha",
        "#captcha-container",
        "iframe[title*='recaptcha']",
        "iframe[title*='hcaptcha']"
    ]
    for sel in captcha_selectors:
        try:
            if await page.locator(sel).first.is_visible():
                return True
        except Exception:
            pass
            
    # Check body text for captcha indications
    try:
        body_text = await page.locator("body").inner_text()
        if any(x in body_text.lower() for x in ["solve the captcha", "security verification", "verify you are human", "please verify you are a human"]):
            return True
    except Exception:
        pass
        
    return False

async def handle_captcha_pause(page):
    if await detect_captcha(page):
        print("\n" + "!" * 60)
        print("ALERT: CAPTCHA / SECURITY CHALLENGE DETECTED on external ATS site.")
        print("Please solve the CAPTCHA in the browser window manually.")
        print("!" * 60 + "\n")
        play_alert()
        # Poll up to 5 minutes (150 iterations * 2s) for CAPTCHA to be solved
        for _ in range(150):
            await asyncio.sleep(2)
            try:
                if page.is_closed():
                    break
                if not await detect_captcha(page):
                    print("CAPTCHA/Security challenge cleared. Resuming automation.")
                    return True
            except Exception:
                break
        return True
    return False

async def dismiss_cookie_banners(page):
    cookie_selectors = [
        "button:has-text('Accept All')", "button:has-text('Accept all')", "button:has-text('Accept Cookies')",
        "button:has-text('Accept cookies')", "button:has-text('I Agree')", "button:has-text('Agree')",
        "button:has-text('Allow all')", "button:has-text('Accept')", "#cookie-accept", ".cookie-accept-btn",
        "button[id*='cookie']", "button[class*='cookie']"
    ]
    for sel in cookie_selectors:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible():
                await btn.click(timeout=1500)
                logger.info(f"Dismissed cookie banner using selector: {sel}")
                await asyncio.sleep(1)
                break
        except Exception:
            pass

async def detect_validation_errors(page):
    error_selectors = [
        ".error", ".invalid", ".required-error", ".artdeco-inline-feedback--error",
        "[aria-invalid='true']", ".alert-danger", ".form-error", ".is-invalid",
        "[class*='error']", "[class*='invalid']"
    ]
    errors_found = []
    for sel in error_selectors:
        try:
            locs = page.locator(sel)
            count = await locs.count()
            for i in range(count):
                el = locs.nth(i)
                if await el.is_visible():
                    txt = await el.inner_text()
                    if txt.strip():
                        errors_found.append(txt.strip())
        except Exception:
            pass
    return list(set(errors_found))

async def fill_inputs(page, profile, resume_path, cover_letter_path):
    if not isinstance(profile, dict):
        profile = {}
    if "personal_info" not in profile:
        import json
        if os.path.exists("input/resume_data.json"):
            try:
                with open("input/resume_data.json", "r", encoding="utf-8") as f:
                    resume_data = json.load(f)
                    profile["personal_info"] = resume_data["personal_info"]
            except Exception:
                pass
                
    # Dismiss any cookie banners blocking forms
    await dismiss_cookie_banners(page)
    
    await capture_snapshot(page, "before_fill")

    # 1. Upload Resume
    try:
        if not os.path.exists(resume_path):
            logger.warning(f"Resume path does not exist: {resume_path}. Trying fallback...")
            if os.path.exists("input/resume.pdf"):
                resume_path = "input/resume.pdf"
            else:
                logger.error("No resume file found for upload.")
                raise FileNotFoundError("Resume file not found.")

        resume_inputs = await page.locator("input[type='file'][name*='resume'], input[type='file'][id*='resume'], input[type='file'][accept*='pdf'], input[type='file'][data-automation-id*='resume'], input[type='file'][data-automation-id*='fileUploadInput']").all()
        for inp in resume_inputs:
            if await inp.is_visible():
                for attempt in range(1, 4):
                    try:
                        await inp.set_input_files(resume_path)
                        await asyncio.sleep(2)
                        files_attached = await inp.evaluate("el => el.files.length")
                        if files_attached > 0:
                            logger.info(f"Uploaded resume on attempt {attempt}: {resume_path}")
                            break
                    except Exception as e:
                        logger.warning(f"Resume upload attempt {attempt} failed: {e}")
                        if attempt == 3:
                            raise e
                break
    except Exception as e:
        logger.warning(f"Resume upload check: {e}")

    # 2. Upload Cover Letter
    try:
        if cover_letter_path and not os.path.exists(cover_letter_path):
            logger.warning(f"Cover letter path does not exist: {cover_letter_path}. Checking fallback...")
            if os.path.exists("output/generated_resumes/cover_letter_fallback.pdf"):
                cover_letter_path = "output/generated_resumes/cover_letter_fallback.pdf"
            else:
                cover_letter_path = None
                
        if cover_letter_path:
            cl_inputs = await page.locator("input[type='file'][name*='cover'], input[type='file'][id*='cover'], input[type='file'][id*='coverletter'], input[type='file'][data-automation-id*='coverLetter']").all()
            for inp in cl_inputs:
                if await inp.is_visible():
                    for attempt in range(1, 4):
                        try:
                            await inp.set_input_files(cover_letter_path)
                            await asyncio.sleep(2)
                            files_attached = await inp.evaluate("el => el.files.length")
                            if files_attached > 0:
                                logger.info(f"Uploaded cover letter on attempt {attempt}: {cover_letter_path}")
                                break
                        except Exception as e:
                            logger.warning(f"Cover letter upload attempt {attempt} failed: {e}")
                            if attempt == 3:
                                raise e
                    break
    except Exception as e:
        logger.warning(f"Cover letter upload check: {e}")

    # 3. Fill Text & Email & Tel inputs
    inputs = page.locator("input[type='text'], input[type='email'], input[type='tel'], input[type='number'], textarea")
    count = await inputs.count()
    for i in range(count):
        inp = inputs.nth(i)
        if not await inp.is_visible() or not await inp.is_editable():
            continue
            
        val = await inp.input_value()
        if val: # already filled
            continue
            
        # Extract label and context descriptors
        label_text = ""
        inp_id = await inp.get_attribute("id")
        name_attr = (await inp.get_attribute("name") or "").lower()
        placeholder = (await inp.get_attribute("placeholder") or "").lower()
        aria_label = (await inp.get_attribute("aria-label") or "").lower()
        
        if inp_id:
            lbl = page.locator(f"label[for='{inp_id}']").first
            if await lbl.count() > 0:
                label_text = await lbl.inner_text()
                
        if not label_text.strip():
            try:
                label_text = await inp.evaluate("""el => {
                    const div = el.closest('div');
                    if (div) {
                        const lbl = div.querySelector('label');
                        if (lbl && lbl.innerText.trim()) return lbl.innerText;
                    }
                    let sibling = el.previousElementSibling;
                    while (sibling) {
                        if (sibling.innerText && sibling.innerText.trim()) return sibling.innerText;
                        sibling = sibling.previousElementSibling;
                    }
                    return '';
                }""")
            except Exception:
                pass
                
        # Combine all descriptors for semantic resolution
        q_context = f"{label_text} {aria_label} {placeholder} {name_attr}".strip()
        label_lower = q_context.lower()
        ans = ""
        
        # Determine appropriate answer
        if "first name" in label_lower or "first_name" in name_attr or "firstname" in name_attr:
            ans = profile.get("personal_info", {}).get("name", "").split()[0]
        elif "last name" in label_lower or "last_name" in name_attr or "lastname" in name_attr:
            last_names = profile.get("personal_info", {}).get("name", "").split()[1:]
            ans = " ".join(last_names) if last_names else ""
        elif "email" in label_lower or "email" in name_attr or "email" in placeholder:
            ans = profile.get("personal_info", {}).get("email", "")
        elif "phone" in label_lower or "phone" in name_attr or "tel" in name_attr or "phone" in placeholder:
            ans = profile.get("personal_info", {}).get("phone", "")
        elif "linkedin" in label_lower or "linkedin" in name_attr or "linkedin" in placeholder:
            ans = profile.get("personal_info", {}).get("linkedin", "")
        elif "github" in label_lower or "github" in name_attr or "github" in placeholder:
            ans = profile.get("personal_info", {}).get("github", "")
        elif "portfolio" in label_lower or "portfolio" in name_attr or "website" in label_lower or "website" in name_attr:
            ans = profile.get("personal_info", {}).get("portfolio", "")
        elif q_context:
            # Pass full harvested context descriptors to question engine
            ans = question_engine.answer_question(q_context, profile, profile)
            
        if ans:
            try:
                await inp.fill(str(ans))
                logger.info(f"Centralized Filler: Filled field '{q_context[:40]}' with '{ans}'")
                await asyncio.sleep(0.2)
            except Exception as fill_err:
                logger.warning(f"Could not fill field: {fill_err}")

    # 4. Handle select dropdowns
    selects = page.locator("select")
    sel_count = await selects.count()
    for i in range(sel_count):
        sel = selects.nth(i)
        if not await sel.is_visible():
            continue
            
        # Get label / descriptors
        label_text = ""
        sel_id = await sel.get_attribute("id")
        sel_name = (await sel.get_attribute("name") or "").lower()
        if sel_id:
            lbl = page.locator(f"label[for='{sel_id}']").first
            if await lbl.count() > 0:
                label_text = await lbl.inner_text()
        if not label_text:
            try:
                label_text = await sel.evaluate("""el => {
                    const div = el.closest('div');
                    if (div) {
                        const lbl = div.querySelector('label');
                        if (lbl && lbl.innerText.trim()) return lbl.innerText;
                    }
                    return '';
                }""")
            except Exception:
                pass
                
        q_context = f"{label_text} {sel_name}".strip()
        if q_context:
            ans = question_engine.answer_question(q_context, profile, profile)
            try:
                options = sel.locator("option")
                opt_count = await options.count()
                for o_idx in range(opt_count):
                    opt = options.nth(o_idx)
                    opt_val = await opt.get_attribute("value") or ""
                    opt_text = await opt.inner_text()
                    if ans.lower() in opt_text.lower() or opt_text.lower() in ans.lower():
                        await sel.select_option(value=opt_val)
                        logger.info(f"Centralized Filler: Selected '{opt_text}' for '{q_context[:40]}'")
                        break
            except Exception:
                pass

    # 5. Handle checkboxes (required legal consent / disclosures)
    checkboxes = page.locator("input[type='checkbox']")
    chk_count = await checkboxes.count()
    for i in range(chk_count):
        chk = checkboxes.nth(i)
        if await chk.is_visible() and not await chk.is_checked():
            try:
                await chk.click()
                logger.info("Centralized Filler: Toggled consent checkbox.")
            except Exception:
                pass
                
    # Detect validation errors and do a self-healing pass
    errors = await detect_validation_errors(page)
    if errors:
        logger.warning(f"Validation errors detected after fill pass: {errors}. Retrying required fields with defaults...")
        # Self-heal logic: Find visible required fields that are empty and fill with defaults
        for i in range(count):
            inp = inputs.nth(i)
            if await inp.is_visible() and await inp.is_editable():
                val = await inp.input_value()
                if not val:
                    # Fill default generic values to satisfy validation
                    try:
                        await inp.fill("Yes")
                        logger.info("Self-healing: Auto-filled empty required field with default 'Yes'")
                    except Exception:
                        pass
                        
    await capture_snapshot(page, "after_fill")

async def navigate_step(page):
    nav_selectors = [
        "button:has-text('Next')", "button:has-text('Continue')", "button:has-text('Save & Continue')",
        "button:has-text('Next Step')", "input[type='submit'][value*='Next']", "input[type='submit'][value*='Continue']",
        "button[data-automation-id='bottomPlaybookSubmitButton']", "button[data-automation-id='next']"
    ]
    for sel in nav_selectors:
        btn = page.locator(sel).first
        if await btn.is_visible() and await btn.is_enabled():
            logger.info(f"Centralized Filler: Clicking step navigation button: '{sel}'")
            await capture_snapshot(page, "before_next")
            await btn.click()
            await asyncio.sleep(3)
            await capture_snapshot(page, "after_next")
            return True
    return False

async def click_submit(page):
    submit_selectors = [
        "button:has-text('Submit')", "button:has-text('Submit Application')", "button:has-text('Apply')",
        "input[type='submit'][value*='Submit']", "input[type='submit'][value*='Apply']"
    ]
    for sel in submit_selectors:
        btn = page.locator(sel).first
        if await btn.is_visible() and await btn.is_enabled():
            logger.info(f"Centralized Filler: Clicking final submission button: '{sel}'")
            await capture_snapshot(page, "before_submit")
            await btn.click()
            await asyncio.sleep(4)
            await capture_snapshot(page, "after_submit")
            return True
    return False

async def detect_success(page):
    success_indicators = [
        "thank you", "application received", "successfully applied", "application submitted",
        "your application has been received", "thanks for applying", "done"
    ]
    try:
        body_text = await page.locator("body").inner_text()
        body_lower = body_text.lower()
        if any(ind in body_lower for ind in success_indicators):
            return True
    except Exception:
        pass
        
    url_lower = page.url.lower()
    if any(ind in url_lower for ind in ["success", "thank-you", "thankyou", "submitted", "confirmation"]):
        return True
        
    return False
