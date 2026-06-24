import asyncio
import question_engine

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to SmartRecruiters job: {job_details['title']} at {job_details['company']}")
    print("Dynamic form filling initiated...")
    try:
        resume_inputs = page.locator("input[type='file'][id*='resume'], input[type='file'][name*='resume'], input[type='file'][accept*='pdf']").first
        if await resume_inputs.is_visible():
            await resume_inputs.set_input_files(resume_pdf_path)
            print("Uploaded resume.")
            await asyncio.sleep(1.5)
    except Exception as e:
        print(f"Error handling file upload: {e}")
        
    try:
        inputs = page.locator("input[type='text'], input[type='email'], textarea")
        count = await inputs.count()
        for i in range(count):
            inp = inputs.nth(i)
            if not await inp.is_visible():
                continue
            val = await inp.input_value()
            if not val:
                label_text = ""
                inp_id = await inp.get_attribute("id")
                if inp_id:
                    lbl = page.locator(f"label[for='{inp_id}']").first
                    if await lbl.count() > 0:
                        label_text = await lbl.inner_text()
                if not label_text:
                    try:
                        label_text = await inp.evaluate("el => el.closest('div').querySelector('label').innerText")
                    except Exception:
                        pass
                if label_text:
                    ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
                    await inp.fill(ans)
    except Exception as e:
        print(f"Error filling text fields: {e}")
