import asyncio
import os

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Lever job: {job_details['title']} at {job_details['company']}")
    
    # 1. Upload Resume
    try:
        resume_input = page.locator("input[type='file'][id='resume-upload-input']").first
        await resume_input.set_input_files(resume_pdf_path)
        await asyncio.sleep(3)
    except Exception as e:
        print(f"Lever: Resume upload failed: {e}")

    # 2. Fill basic details
    try:
        name_input = page.locator("input[name='name']")
        if not await name_input.input_value():
            await name_input.fill(candidate_profile["personal_info"]["name"])
            
        email_input = page.locator("input[name='email']")
        if not await email_input.input_value():
            await email_input.fill(candidate_profile["personal_info"]["email"])
            
        phone_input = page.locator("input[name='phone']")
        if not await phone_input.input_value():
            await phone_input.fill(candidate_profile["personal_info"]["phone"])
    except Exception as e:
        print(f"Lever: Basic details filling failed: {e}")

    # 3. Fill custom fields/questions
    try:
        text_inputs = page.locator("input[type='text'], textarea")
        count = await text_inputs.count()
        for i in range(count):
            inp = text_inputs.nth(i)
            name_attr = await inp.get_attribute("name") or ""
            if not await inp.is_visible() or name_attr in ["name", "email", "phone", "org"]:
                continue
            
            try:
                label_text = await inp.evaluate("el => el.closest('.application-question').querySelector('.application-label').innerText")
                import question_engine
                ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
                if not await inp.input_value():
                    await inp.fill(ans)
            except Exception:
                pass
    except Exception as e:
        print(f"Lever: Error filling custom fields: {e}")
        
    print("Lever: Form filled. Waiting for review...")
