import asyncio
import os
import engine.ats.generic_filler as generic_filler

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to SuccessFactors job: {job_details['title']} at {job_details['company']}")
    
    # SuccessFactors often has multiple pages / steps
    for step in range(1, 10):
        await generic_filler.handle_captcha_pause(page)
        await generic_filler.fill_inputs(page, candidate_profile, resume_pdf_path, cover_letter_pdf_path)
        
        # Check if we can submit
        if await generic_filler.click_submit(page):
            print("SuccessFactors: Final submission clicked.")
            await asyncio.sleep(3)
            break
            
        navigated = await generic_filler.navigate_step(page)
        if not navigated:
            print(f"SuccessFactors: Reached end of automated navigation steps or hit block at page {step}.")
            break
            
    success = await generic_filler.detect_success(page)
    if success:
        print("SuccessFactors: Application completed successfully!")
    else:
        print("SuccessFactors: Form filled. Manual verification and submission check recommended.")
        generic_filler.play_alert()
