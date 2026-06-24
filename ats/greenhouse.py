import asyncio
import os

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Greenhouse job: {job_details['title']} at {job_details['company']}")
    
    # 1. Fill basic personal details
    try:
        first_name = candidate_profile["personal_info"]["name"].split()[0]
        await page.locator("#first_name").fill(first_name)
        last_names = candidate_profile["personal_info"]["name"].split()[1:]
        last_name = " ".join(last_names) if last_names else ""
        await page.locator("#last_name").fill(last_name)
    except Exception:
        try:
            await page.locator("input[name*='name']").fill(candidate_profile["personal_info"]["name"])
        except Exception:
            pass
            
    try:
        await page.locator("#email").fill(candidate_profile["personal_info"]["email"])
        await page.locator("#phone").fill(candidate_profile["personal_info"]["phone"])
    except Exception:
        pass

    # 2. Upload resume
    try:
        resume_input = page.locator("input[type='file'][name*='resume'], input[type='file'][id*='resume']").first
        await resume_input.set_input_files(resume_pdf_path)
        await asyncio.sleep(2)
    except Exception as e:
        print(f"Greenhouse: Resume upload failed: {e}")

    # 3. Upload cover letter if requested
    try:
        cl_input = page.locator("input[type='file'][name*='cover_letter'], input[type='file'][id*='cover_letter']").first
        if await cl_input.is_visible() and cover_letter_pdf_path:
            await cl_input.set_input_files(cover_letter_pdf_path)
            await asyncio.sleep(2)
    except Exception:
        pass

    # 4. Fill custom fields if they exist
    try:
        inputs = page.locator("input[type='text'], textarea, select")
        count = await inputs.count()
        for i in range(count):
            inp = inputs.nth(i)
            if not await inp.is_visible():
                continue
            
            label_text = ""
            inp_id = await inp.get_attribute("id")
            if inp_id:
                lbl = page.locator(f"label[for='{inp_id}']").first
                if await lbl.count() > 0:
                    label_text = await lbl.inner_text()
                    label_text = label_text.strip().lower()
            
            if not label_text:
                try:
                    label_text = await inp.evaluate("el => el.closest('div').querySelector('label').innerText")
                    label_text = label_text.strip().lower()
                except Exception:
                    pass
            
            if not label_text:
                continue
                
            import question_engine
            ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
            
            tag_name = await inp.evaluate("el => el.tagName.toLowerCase()")
            if tag_name == "select":
                try:
                    await inp.select_option(label=ans)
                except Exception:
                    try:
                        await inp.select_option(value=ans)
                    except Exception:
                        pass
            else:
                val = await inp.input_value()
                if not val:
                    await inp.fill(ans)
    except Exception as e:
        print(f"Greenhouse: Error filling custom fields: {e}")
        
    print("Greenhouse: Form filled. Waiting for review...")
