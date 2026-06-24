import time

def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Workday job: {job_details['title']} at {job_details['company']}")
    
    # Workday forms are multi-page wizards.
    # We will automate the initial click and upload, then allow the user to review or autofill.
    try:
        # Look for "Apply" or "Apply Manually" or "Autofill with Resume"
        autofill_btn = page.locator("a[data-automation-id='quickApply'], button[data-automation-id='quickApply']").first
        if autofill_btn.is_visible():
            autofill_btn.click()
            time.sleep(2)
            
        # File upload step
        upload_input = page.locator("input[type='file'][data-automation-id='fileUploadInput']").first
        if upload_input.is_visible():
            upload_input.set_input_files(resume_pdf_path)
            time.sleep(3)
            
        # Try to click next
        next_btn = page.locator("button[data-automation-id='bottomPlaybookSubmitButton']").first
        if next_btn.is_visible():
            next_btn.click()
            time.sleep(3)
    except Exception as e:
        print(f"Workday: Automation hit error: {e}")
        
    print("Workday: Handled initial page. Manual review recommended.")
