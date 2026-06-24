import time
import os

def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to Greenhouse job: {job_details['title']} at {job_details['company']}")
    
    # 1. Fill basic personal details
    try:
        page.locator("#first_name").fill(candidate_profile["personal_info"]["name"].split()[0])
        last_name = candidate_profile["personal_info"]["name"].split()[-1] if len(candidate_profile["personal_info"]["name"].split()) > 1 else ""
        page.locator("#last_name").fill(last_name)
    except Exception:
        # Fallback if first/last name are combined in one field
        try:
            page.locator("input[name*='name']").fill(candidate_profile["personal_info"]["name"])
        except Exception:
            pass
            
    try:
        page.locator("#email").fill(candidate_profile["personal_info"]["email"])
        page.locator("#phone").fill(candidate_profile["personal_info"]["phone"])
    except Exception:
        pass

    # 2. Upload resume
    try:
        resume_input = page.locator("input[type='file'][name*='resume'], input[type='file'][id*='resume']").first
        resume_input.set_input_files(resume_pdf_path)
        time.sleep(2)
    except Exception as e:
        print(f"Greenhouse: Resume upload failed: {e}")

    # 3. Upload cover letter if requested
    try:
        cl_input = page.locator("input[type='file'][name*='cover_letter'], input[type='file'][id*='cover_letter']").first
        if cl_input.is_visible() and cover_letter_pdf_path:
            cl_input.set_input_files(cover_letter_pdf_path)
            time.sleep(2)
    except Exception:
        pass

    # 4. Fill custom fields if they exist
    # (Notice period, salary, expected salary, etc.)
    try:
        inputs = page.locator("input[type='text'], textarea, select")
        for i in range(inputs.count()):
            inp = inputs.nth(i)
            if not inp.is_visible():
                continue
            
            # Find label
            label_text = ""
            inp_id = inp.get_attribute("id")
            if inp_id:
                lbl = page.locator(f"label[for='{inp_id}']").first
                if lbl.count() > 0:
                    label_text = lbl.inner_text().strip().lower()
            
            if not label_text:
                try:
                    label_text = inp.evaluate("el => el.closest('div').querySelector('label').innerText").strip().lower()
                except Exception:
                    pass
            
            if not label_text:
                continue
                
            # Use question engine
            import question_engine
            ans = question_engine.answer_question(label_text, candidate_profile, candidate_profile)
            
            tag_name = inp.evaluate("el => el.tagName.toLowerCase()")
            if tag_name == "select":
                try:
                    inp.select_option(label=ans)
                except Exception:
                    try:
                        inp.select_option(value=ans)
                    except Exception:
                        pass
            else:
                val = inp.input_value()
                if not val:
                    inp.fill(ans)
    except Exception as e:
        print(f"Greenhouse: Error filling custom fields: {e}")
        
    print("Greenhouse: Form filled. Waiting for review...")
