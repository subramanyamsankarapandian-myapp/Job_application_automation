import asyncio
import os
import engine.ats.generic_filler as generic_filler

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Generic ATS job: {job_details['title']} at {job_details['company']}")
    
    # Check for CAPTCHA
    await generic_filler.handle_captcha_pause(page)
    
    # Fill inputs using centralized filler
    await generic_filler.fill_inputs(page, candidate_profile, resume_pdf_path, cover_letter_pdf_path)
    
    submitted = await generic_filler.click_submit(page)
    if not submitted:
        print("Generic ATS: Could not automatically click Submit. Manual completion required.")
        generic_filler.play_alert()
    else:
        await asyncio.sleep(2)
        success = await generic_filler.detect_success(page)
        if success:
            print("Generic ATS: Application submitted successfully!")
        else:
            print("Generic ATS: Form submitted, but success page not automatically detected.")
