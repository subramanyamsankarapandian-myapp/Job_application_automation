import time

def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Smartrecruiters job: {{job_details['title']}} at {{job_details['company']}}")
    print("Dynamic form filling initiated...")
    try:
        # Detect resume upload
        resume_inputs = page.locator("input[type='file'][id*='resume'], input[type='file'][name*='resume'], input[type='file'][accept*='pdf']").first
        if resume_inputs.is_visible():
            resume_inputs.set_input_files(resume_pdf_path)
            print("Uploaded resume.")
            time.sleep(1.5)
    except Exception as e:
        print(f"Error handling file upload: {e}")
        
    try:
        # Basic text inputs
        inputs = page.locator("input[type='text'], input[type='email'], textarea")
        for i in range(inputs.count()):
            inp = inputs.nth(i)
            if not inp.is_visible():
                continue
            val = inp.input_value()
            if not val:
                # Find label
                label_text = ""
                inp_id = inp.get_attribute("id")
                if inp_id:
                    lbl = page.locator(f"label[for='{inp_id}']").first
                    if lbl.count() > 0:
                        label_text = lbl.inner_text().strip()
                if not label_text:
                    try:
                        label_text = inp.evaluate("el => el.closest('div').querySelector('label').innerText")
                    except Exception:
                        pass
                if label_text:
                    import question_engine
                    ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
                    inp.fill(ans)
    except Exception as e:
        print(f"Error filling text fields: {e}")
