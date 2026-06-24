import time
import os

def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Lever job: {job_details['title']} at {job_details['company']}")
    
    # 1. Upload Resume (Lever often auto-fills fields after resume upload)
    try:
        resume_input = page.locator("input[type='file'][id='resume-upload-input']").first
        resume_input.set_input_files(resume_pdf_path)
        time.sleep(3) # Wait for parse
    except Exception as e:
        print(f"Lever: Resume upload failed: {e}")

    # 2. Fill basic details (if not auto-filled by Lever parser)
    try:
        name_input = page.locator("input[name='name']")
        if not name_input.input_value():
            name_input.fill(candidate_profile["personal_info"]["name"])
            
        email_input = page.locator("input[name='email']")
        if not email_input.input_value():
            email_input.fill(candidate_profile["personal_info"]["email"])
            
        phone_input = page.locator("input[name='phone']")
        if not phone_input.input_value():
            phone_input.fill(candidate_profile["personal_info"]["phone"])
    except Exception as e:
        print(f"Lever: Basic details filling failed: {e}")

    # 3. Fill custom fields/questions
    try:
        inputs = page.locator("input[type='text'], textarea, select, input[type='radio']")
        # Iterate over text fields
        text_inputs = page.locator("input[type='text'], textarea")
        for i in range(text_inputs.count()):
            inp = text_inputs.nth(i)
            name_attr = inp.get_attribute("name") or ""
            if not inp.is_visible() or name_attr in ["name", "email", "phone", "org"]:
                continue
            
            # Find label
            try:
                label_text = inp.evaluate("el => el.closest('.application-question').querySelector('.application-label').innerText").strip()
                import question_engine
                ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
                if not inp.input_value():
                    inp.fill(ans)
            except Exception:
                pass
    except Exception as e:
        print(f"Lever: Error filling custom fields: {e}")
        
    print("Lever: Form filled. Waiting for review...")
