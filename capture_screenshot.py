import os
from playwright.sync_api import sync_playwright

def capture():
    print("Connecting to Edge over CDP to capture screenshot...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            context = browser.contexts[0]
            if len(context.pages) == 0:
                print("No open pages found.")
                return
            
            page = context.pages[0]
            screenshot_path = "screenshot.png"
            print(f"Current Page: {page.title()} ({page.url})")
            
            # Print select options
            try:
                selects = page.locator("select")
                count = selects.count()
                print(f"Found {count} select dropdowns:")
                for s in range(count):
                    sel = selects.nth(s)
                    sel_id = sel.get_attribute("id")
                    lbl_text = "Unknown Label"
                    if sel_id:
                        label = page.locator(f"label[for='{sel_id}']").first
                        if label.count() > 0:
                            lbl_text = label.inner_text().strip()
                    options = sel.locator("option")
                    opt_details = []
                    for o in range(options.count()):
                        opt = options.nth(o)
                        opt_details.append(f"{opt.get_attribute('value')}: '{opt.inner_text().strip()}'")
                    print(f"Dropdown {s+1} | Label: '{lbl_text}' | ID: '{sel_id}'")
                    print(f"  Options: {opt_details}")
            except Exception as e:
                print(f"Error reading select dropdowns: {e}")
                
            try:
                page.add_style_tag(content="* { font-family: Arial, sans-serif !important; }")
            except Exception:
                pass
            page.screenshot(path=screenshot_path, timeout=5000)
            print(f"Screenshot successfully saved to {screenshot_path}")
            # Let context manager handle cleanup
            pass
        except Exception as e:
            print(f"Error capturing screenshot: {e}")

if __name__ == "__main__":
    capture()
