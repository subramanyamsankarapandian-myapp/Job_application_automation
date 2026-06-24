import asyncio

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Workday job: {job_details['title']} at {job_details['company']}")
    try:
        autofill_btn = page.locator("a[data-automation-id='quickApply'], button[data-automation-id='quickApply']").first
        if await autofill_btn.is_visible():
            await autofill_btn.click()
            await asyncio.sleep(2)
            
        upload_input = page.locator("input[type='file'][data-automation-id='fileUploadInput']").first
        if await upload_input.is_visible():
            await upload_input.set_input_files(resume_pdf_path)
            await asyncio.sleep(3)
            
        next_btn = page.locator("button[data-automation-id='bottomPlaybookSubmitButton']").first
        if await next_btn.is_visible():
            await next_btn.click()
            await asyncio.sleep(3)
    except Exception as e:
        print(f"Workday: Automation hit error: {e}")
        
    print("Workday: Handled initial page. Manual review recommended.")
