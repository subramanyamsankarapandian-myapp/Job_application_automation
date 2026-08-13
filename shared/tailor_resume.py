import os
import json
import re
import datetime
import time
import urllib.request
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import win32com.client
import resume_parser

# Defined colors for premium aesthetics (Deep Navy and Slate Gray)
COLOR_PRIMARY = RGBColor(16, 44, 87)    # Deep Navy
COLOR_SECONDARY = RGBColor(83, 100, 147) # Muted Slate Blue
COLOR_TEXT = RGBColor(40, 40, 40)        # Soft Charcoal
COLOR_LIGHT_GRAY = RGBColor(120, 120, 120)

def set_font(run, font_name="Arial", size_pt=10.5, color=COLOR_TEXT, bold=False, italic=False):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    run.bold = bold
    run.italic = italic

def add_section_header(doc, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    
    run = p.add_run(title.upper())
    set_font(run, font_name="Arial", size_pt=11.5, color=COLOR_PRIMARY, bold=True)
    
    p_rule = doc.add_paragraph()
    p_rule.paragraph_format.space_before = Pt(0)
    p_rule.paragraph_format.space_after = Pt(8)
    p_rule_run = p_rule.add_run("―" * 58)
    set_font(p_rule_run, font_name="Arial", size_pt=8, color=COLOR_SECONDARY, bold=True)

def load_env():
    """Manually parse .env file if it exists and load variables into os.environ"""
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ[k.strip()] = v.strip()

# Load env variables at module import
load_env()

def llm_tailor_summary(summary, matched_skills, jd_text):
    gemini_key = os.environ.get("GEMINI_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    
    prompt = f"""You are a professional ATS resume writer. Your task is to rewrite the candidate's professional summary to tailor it for a target job description.
Candidate's original summary: {summary}
Candidate's matched skills for this job: {', '.join(matched_skills)}
Target Job Description: {jd_text}

Rules:
1. Focus on matching skills, experience, and technologies.
2. The summary must be brief (3-4 sentences max).
3. Do NOT fabricate any certifications, experience, or skills. Only use details from the candidate's original summary or skills list.
4. Output ONLY the rewritten professional summary text, without any introductory or concluding comments, markdown, or headers."""

    if gemini_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
        headers = {"Content-Type": "application/json"}
        data = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ]
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                text = response["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    print("LLM (Gemini) successfully tailored the summary.")
                    return text
        except Exception as e:
            print(f"Gemini API call failed: {e}. Falling back to rule-based template.")
            
    elif openai_key:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {openai_key}"
        }
        data = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "You are a professional resume writer."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200,
            "temperature": 0.3
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                text = response["choices"][0]["message"]["content"].strip()
                if text:
                    print("LLM (OpenAI) successfully tailored the summary.")
                    return text
        except Exception as e:
            print(f"OpenAI API call failed: {e}. Falling back to rule-based template.")
            
    return None

def template_tailor_summary(resume_data, matched_skills):
    # Get base role name from the first job
    first_job_role = resume_data["experience"][0]["role"] if resume_data["experience"] else "Professional"
    clean_role = re.split(r'[-–—:]', first_job_role)[0].strip()
    
    # Calculate years of experience dynamically
    years, months, years_down = resume_parser.calculate_experience_duration(resume_data["experience"])
    exp_str = f"{years_down}+ years" if years_down > 0 else f"{months} months"
    
    top_skills = [s.replace("(Basic)", "").replace("(Monitoring)", "").strip() for s in matched_skills[:4]]
    if len(top_skills) >= 2:
        skills_str = ", ".join(top_skills[:-1]) + f", and {top_skills[-1]}"
    elif top_skills:
        skills_str = top_skills[0]
    else:
        skills_str = "key technologies"
        
    tailored_summary = (
        f"Results-driven {clean_role} with {exp_str} of experience specializing in {skills_str}. "
        f"Proven expertise in managing and supporting technical workflows, troubleshooting system failures, and ensuring SLA compliance. "
        f"Skilled in database operations, workflow automation, and structured data validation."
    )
    return tailored_summary

def tailor_resume_data(resume_data, jd_text):
    # Flatten candidate skills
    all_skills = []
    for cat, list_skills in resume_data["skills"].items():
        all_skills.extend(list_skills)
        
    # Match skills from JD
    matched_skills = []
    for skill in all_skills:
        clean_skill = re.escape(skill.replace("(Basic)", "").replace("(Monitoring)", "").strip())
        if re.search(r'\b' + clean_skill + r'\b', jd_text, re.IGNORECASE):
            matched_skills.append(skill)
            
    # Remove duplicates
    matched_skills = list(dict.fromkeys(matched_skills))
    
    # 1. Reorder skills in categories
    tailored_skills = {}
    for cat, list_skills in resume_data["skills"].items():
        if cat == "Soft Skills":
            tailored_skills[cat] = list_skills
            continue
        # Move matched skills to front
        matched_in_cat = [s for s in list_skills if s in matched_skills]
        unmatched_in_cat = [s for s in list_skills if s not in matched_skills]
        tailored_skills[cat] = matched_in_cat + unmatched_in_cat

    # 2. Tailor Summary (LLM or Fallback Template)
    tailored_summary = llm_tailor_summary(resume_data["summary"], matched_skills, jd_text)
    if not tailored_summary:
        tailored_summary = template_tailor_summary(resume_data, matched_skills)

    # 3. Tailor Experience Responsibilities (Move matching bullet points to the top)
    tailored_experience = []
    for exp in resume_data["experience"]:
        matching_bullets = []
        unmatching_bullets = []
        for bullet in exp["responsibilities"]:
            is_match = False
            for m_skill in matched_skills:
                clean_m_skill = m_skill.replace("(Basic)", "").replace("(Monitoring)", "").strip()
                if clean_m_skill.lower() in bullet.lower():
                    is_match = True
                    break
            if is_match:
                matching_bullets.append(bullet)
            else:
                unmatching_bullets.append(bullet)
        
        tailored_exp = exp.copy()
        tailored_exp["responsibilities"] = matching_bullets + unmatching_bullets
        tailored_experience.append(tailored_exp)

    # 4. Tailor Projects (Reorder projects if they match JD keywords)
    tailored_projects = []
    matched_projects = []
    unmatched_projects = []
    for proj in resume_data["projects"]:
        is_proj_match = False
        for m_skill in matched_skills:
            clean_m_skill = m_skill.replace("(Basic)", "").replace("(Monitoring)", "").strip()
            if clean_m_skill.lower() in proj["name"].lower() or any(clean_m_skill.lower() in hl.lower() for hl in proj["highlights"]):
                is_proj_match = True
                break
        if is_proj_match:
            matched_projects.append(proj)
        else:
            unmatched_projects.append(proj)
    tailored_projects = matched_projects + unmatched_projects

    return tailored_summary, tailored_skills, tailored_experience, tailored_projects, len(matched_skills), len(all_skills)

def build_docx_resume(personal_info, summary, skills, experience, projects, education, awards, output_docx_path, certifications=None):
    doc = docx.Document()
    
    # Page setup - 0.75-inch margins for compact, professional look
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # Header: Name, Contact
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_header.paragraph_format.space_after = Pt(2)
    
    run_name = p_header.add_run(personal_info["name"].upper() + "\n")
    set_font(run_name, size_pt=18, color=COLOR_PRIMARY, bold=True)
    
    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_after = Pt(12)
    
    contact_details = (
        f"Phone: {personal_info['phone']}  |  Email: {personal_info['email']}\n"
        f"Location: {personal_info['location']}" + (f"  |  LinkedIn: {personal_info['linkedin']}" if personal_info.get('linkedin') else "")
    )
    run_contact = p_contact.add_run(contact_details)
    set_font(run_contact, size_pt=9.5, color=COLOR_SECONDARY)

    # Section: Executive Summary
    add_section_header(doc, "Professional Summary")
    p_summary = doc.add_paragraph()
    p_summary.paragraph_format.space_after = Pt(8)
    p_summary.paragraph_format.line_spacing = 1.15
    run_summary = p_summary.add_run(summary)
    set_font(run_summary, size_pt=10)

    # Section: Technical Skills
    add_section_header(doc, "Technical Skills")
    for cat, list_skills in skills.items():
        p_skill = doc.add_paragraph()
        p_skill.paragraph_format.space_after = Pt(3)
        p_skill.paragraph_format.left_indent = Inches(0.2)
        
        run_cat = p_skill.add_run(f"•  {cat}: ")
        set_font(run_cat, size_pt=9.5, color=COLOR_PRIMARY, bold=True)
        
        run_list = p_skill.add_run(", ".join(list_skills))
        set_font(run_list, size_pt=9.5)

    # Section: Professional Experience
    add_section_header(doc, "Professional Experience")
    for exp in experience:
        p_role = doc.add_paragraph()
        p_role.paragraph_format.space_before = Pt(4)
        p_role.paragraph_format.space_after = Pt(2)
        p_role.paragraph_format.keep_with_next = True
        
        run_comp = p_role.add_run(f"{exp['company']}  —  {exp['role']}")
        set_font(run_comp, size_pt=10.5, color=COLOR_PRIMARY, bold=True)
        
        p_dates = doc.add_paragraph()
        p_dates.paragraph_format.space_after = Pt(4)
        run_dates = p_dates.add_run(f"{exp['start_date']} – {exp['end_date']}")
        set_font(run_dates, size_pt=9.5, color=COLOR_SECONDARY, italic=True)
        
        for resp in exp["responsibilities"]:
            p_bullet = doc.add_paragraph(style='List Bullet')
            p_bullet.paragraph_format.space_after = Pt(2)
            p_bullet.paragraph_format.left_indent = Inches(0.4)
            run_bullet = p_bullet.add_run(resp)
            set_font(run_bullet, size_pt=9.5)

    # Section: Projects
    if projects:
        add_section_header(doc, "Key Projects")
        for proj in projects:
            p_proj = doc.add_paragraph()
            p_proj.paragraph_format.space_before = Pt(4)
            p_proj.paragraph_format.space_after = Pt(2)
            p_proj.paragraph_format.keep_with_next = True
            run_proj = p_proj.add_run(proj["name"])
            set_font(run_proj, size_pt=10, color=COLOR_PRIMARY, bold=True)
            
            for hl in proj["highlights"]:
                p_bullet = doc.add_paragraph(style='List Bullet')
                p_bullet.paragraph_format.space_after = Pt(2)
                p_bullet.paragraph_format.left_indent = Inches(0.4)
                run_bullet = p_bullet.add_run(hl)
                set_font(run_bullet, size_pt=9.5)

    # Section: Education
    add_section_header(doc, "Education")
    p_edu = doc.add_paragraph()
    p_edu.paragraph_format.space_after = Pt(2)
    run_deg = p_edu.add_run(f"{education['degree']} ({education['year']})\n")
    set_font(run_deg, size_pt=10, color=COLOR_PRIMARY, bold=True)
    run_inst = p_edu.add_run(education['institution'])
    set_font(run_inst, size_pt=9.5, color=COLOR_SECONDARY)

    # Section: Awards & Accomplishments
    if awards:
        add_section_header(doc, "Awards & Accomplishments")
        for award in awards:
            p_award = doc.add_paragraph(style='List Bullet')
            p_award.paragraph_format.space_after = Pt(2)
            p_award.paragraph_format.left_indent = Inches(0.4)
            run_award = p_award.add_run(award)
            set_font(run_award, size_pt=9.5)

    # Section: Certifications
    if certifications:
        add_section_header(doc, "Certifications")
        for cert in certifications:
            cert_text = f"{cert.get('name', '')} \u2013 {cert.get('issuer', '')} ({cert.get('year', '')})"
            p_cert = doc.add_paragraph(style='List Bullet')
            p_cert.paragraph_format.space_after = Pt(2)
            p_cert.paragraph_format.left_indent = Inches(0.4)
            run_cert = p_cert.add_run(cert_text)
            set_font(run_cert, size_pt=9.5)

    doc.save(output_docx_path)


def convert_docx_to_pdf(docx_path, pdf_path):
    print(f"Converting {docx_path} to PDF via Word COM...")
    word = None
    doc = None
    try:
        import pythoncom
        pythoncom.CoInitialize()
        word = win32com.client.Dispatch("Word.Application")
        word.DisplayAlerts = 0
        word.Visible = False
        doc = word.Documents.Open(os.path.abspath(docx_path))
        doc.SaveAs(os.path.abspath(pdf_path), FileFormat=17)
        print(f"Successfully converted PDF saved to: {pdf_path}")
        return True
    except Exception as e:
        print(f"Error during Word COM conversion: {e}")
        return False
    finally:
        try:
            if doc:
                doc.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if word:
                word.Quit()
        except Exception:
            pass
        try:
            import pythoncom
            pythoncom.CoUninitialize()
        except Exception:
            pass


def generate_tailored_resume(resume_data, jd_text, company_name, role_name):
    # Ensure generated resumes output folder exists
    output_dir = os.path.join("output", "generated_resumes")
    os.makedirs(output_dir, exist_ok=True)
    
    # Check if authoritative storage/input/profile.json has updated personal info
    try:
        if os.path.exists("storage/input/profile.json"):
            with open("storage/input/profile.json", "r", encoding="utf-8") as _pf:
                _pjson = json.load(_pf)
                if "personal_info" in _pjson and isinstance(_pjson["personal_info"], dict):
                    if "personal_info" not in resume_data:
                        resume_data["personal_info"] = {}
                    for k, v in _pjson["personal_info"].items():
                        if v:
                            resume_data["personal_info"][k] = v
    except Exception:
        pass

    # Sanitize file names
    safe_company = re.sub(r'[^a-zA-Z0-9_]', '', company_name.replace(" ", "_"))
    safe_role = re.sub(r'[^a-zA-Z0-9_]', '', role_name.replace(" ", "_"))
    
    base_filename = f"Resume_{safe_company}_{safe_role}"
    docx_path = os.path.join(output_dir, f"{base_filename}.docx")
    pdf_path = os.path.join(output_dir, f"{base_filename}.pdf")
    
    # Reuse generated resumes if possible
    if os.path.exists(pdf_path) and os.path.exists(docx_path):
        if os.path.getsize(pdf_path) > 1024:
            print(f"Reusing existing tailored resume: {pdf_path}")
            return pdf_path
        
    summary, skills, experience, projects, match_count, total_count = tailor_resume_data(resume_data, jd_text)
    
    build_docx_resume(
        personal_info=resume_data["personal_info"],
        summary=summary,
        skills=skills,
        experience=experience,
        projects=projects,
        education=resume_data["education"],
        awards=resume_data.get("awards", []),
        certifications=resume_data.get("certifications", []),
        output_docx_path=docx_path
    )
    
    success = convert_docx_to_pdf(docx_path, pdf_path)
    if not success or not os.path.exists(pdf_path) or os.path.getsize(pdf_path) <= 1024:
        raise RuntimeError(f"Word COM conversion to PDF failed or produced invalid file: {pdf_path}")
    
    return pdf_path

def llm_cover_letter_body(resume_data, jd_text, company_name, role_name):
    gemini_key = os.environ.get("GEMINI_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    
    # Candidate details
    first_job = resume_data["experience"][0] if resume_data["experience"] else {}
    current_company = first_job.get("company", "Company")
    current_role = first_job.get("role", "Professional")
    clean_current_role = re.split(r'[-–—:]', current_role)[0].strip()
    years, months, years_down = resume_parser.calculate_experience_duration(resume_data["experience"])
    exp_str = f"{years_down}+ years" if years_down > 0 else f"{months} months"
    
    skills_list = []
    for cat, sks in resume_data["skills"].items():
        if cat != "Soft Skills":
            skills_list.extend(sks)
    skills_sample = ", ".join(skills_list)
    
    prompt = f"""You are a professional ATS resume writer. Write a customized cover letter body (paragraphs only) for:
Job Title: {role_name}
Company Name: {company_name}
Candidate Current Role: {clean_current_role} at {current_company}
Candidate Experience: {exp_str}
Candidate Skills: {skills_sample}
Target Job Description: {jd_text}

Rules:
1. Write 3 paragraphs of highly tailored content.
2. Focus on matching skills and experience keywords.
3. Do NOT fabricate any certifications, experience, or skills. Only use details from the candidate's skills and experience lists.
4. Output ONLY the paragraphs of the cover letter body text (no headers, no salutations like 'Dear Hiring Manager', no dates, no signatures)."""

    if gemini_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
        headers = {"Content-Type": "application/json"}
        data = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ]
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                text = response["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    print("LLM (Gemini) successfully tailored the cover letter body.")
                    return text
        except Exception as e:
            print(f"Gemini cover letter call failed: {e}")
            
    elif openai_key:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {openai_key}"
        }
        data = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "You are a professional resume writer."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 300,
            "temperature": 0.3
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                text = response["choices"][0]["message"]["content"].strip()
                if text:
                    print("LLM (OpenAI) successfully tailored the cover letter body.")
                    return text
        except Exception as e:
            print(f"OpenAI cover letter call failed: {e}")
            
    return None

def template_cover_letter_body(resume_data, jd_text, company_name, role_name):
    first_job = resume_data["experience"][0] if resume_data["experience"] else {}
    current_company = first_job.get("company", "Company")
    current_role = first_job.get("role", "Professional")
    clean_current_role = re.split(r'[-–—:]', current_role)[0].strip()
    
    years, months, years_down = resume_parser.calculate_experience_duration(resume_data["experience"])
    exp_str = f"{years_down}+ years" if years_down > 0 else f"{months} months"
    
    skills_list = []
    for cat, sks in resume_data["skills"].items():
        if cat != "Soft Skills":
            skills_list.extend(sks)
    skills_sample = ", ".join([s.replace("(Basic)", "").replace("(Monitoring)", "").strip() for s in skills_list[:4]])
    
    body = (
        f"I am writing to express my strong interest in the {role_name} position at {company_name}. "
        f"As a {clean_current_role} with {exp_str} of professional experience, I specialize in "
        f"designing, building, and maintaining technical workflows and data systems.\n\n"
        f"In my previous roles (including my tenure at {current_company}), I have developed robust practical skills in "
        f"{skills_sample}. I am highly experienced in analyzing system requirements, troubleshooting workflow failures, "
        f"performing root cause analysis, and implementing process improvements. My background aligns perfectly with the "
        f"qualifications outlined in your job posting.\n\n"
        f"I am excited about the opportunity to bring my technical expertise and problem-solving mindset to your team. "
        f"Thank you for your time and consideration."
    )
    return body

def build_docx_cover_letter(personal_info, company_name, role_name, body_text, output_docx_path):
    doc = docx.Document()
    
    # Page setup
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        
    # Header: Name, Contact
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_header.paragraph_format.space_after = Pt(2)
    run_name = p_header.add_run(personal_info["name"].upper() + "\n")
    set_font(run_name, size_pt=18, color=COLOR_PRIMARY, bold=True)
    
    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_after = Pt(12)
    contact_details = f"Phone: {personal_info['phone']}  |  Email: {personal_info['email']}\nLocation: {personal_info['location']}"
    run_contact = p_contact.add_run(contact_details)
    set_font(run_contact, size_pt=9.5, color=COLOR_SECONDARY)
    
    # Date
    p_date = doc.add_paragraph()
    p_date.paragraph_format.space_after = Pt(12)
    run_date = p_date.add_run(datetime.date.today().strftime("%B %d, %Y"))
    set_font(run_date, size_pt=10)
    
    # Recipient
    p_rec = doc.add_paragraph()
    p_rec.paragraph_format.space_after = Pt(12)
    run_rec = p_rec.add_run(f"Hiring Team\n{company_name}")
    set_font(run_rec, size_pt=10, bold=True)
    
    # Salutation
    p_sal = doc.add_paragraph()
    p_sal.paragraph_format.space_after = Pt(12)
    run_sal = p_sal.add_run("Dear Hiring Manager,")
    set_font(run_sal, size_pt=10)
    
    # Body
    body_paragraphs = body_text.split("\n\n")
    for para in body_paragraphs:
        if para.strip():
            p_body = doc.add_paragraph()
            p_body.paragraph_format.space_after = Pt(10)
            p_body.paragraph_format.line_spacing = 1.15
            run_body = p_body.add_run(para.strip())
            set_font(run_body, size_pt=10)
            
    # Sign-off
    p_sign = doc.add_paragraph()
    p_sign.paragraph_format.space_before = Pt(12)
    p_sign.paragraph_format.space_after = Pt(4)
    run_sign = p_sign.add_run("Sincerely,\n\n" + personal_info["name"])
    set_font(run_sign, size_pt=10)
    
    doc.save(output_docx_path)

def generate_tailored_cover_letter(resume_data, jd_text, company_name, role_name):
    # Ensure output folder exists
    output_dir = os.path.join("output", "generated_resumes")
    os.makedirs(output_dir, exist_ok=True)
    
    # Check if authoritative storage/input/profile.json has updated personal info
    try:
        if os.path.exists("storage/input/profile.json"):
            with open("storage/input/profile.json", "r", encoding="utf-8") as _pf:
                _pjson = json.load(_pf)
                if "personal_info" in _pjson and isinstance(_pjson["personal_info"], dict):
                    if "personal_info" not in resume_data:
                        resume_data["personal_info"] = {}
                    for k, v in _pjson["personal_info"].items():
                        if v:
                            resume_data["personal_info"][k] = v
    except Exception:
        pass

    # Sanitize file names
    safe_company = re.sub(r'[^a-zA-Z0-9_]', '', company_name.replace(" ", "_"))
    safe_role = re.sub(r'[^a-zA-Z0-9_]', '', role_name.replace(" ", "_"))
    
    base_filename = f"CoverLetter_{safe_company}_{safe_role}"
    docx_path = os.path.join(output_dir, f"{base_filename}.docx")
    pdf_path = os.path.join(output_dir, f"{base_filename}.pdf")
    
    # Reuse generated cover letters if possible
    if os.path.exists(pdf_path) and os.path.exists(docx_path):
        if os.path.getsize(pdf_path) > 1024:
            print(f"Reusing existing tailored cover letter: {pdf_path}")
            return pdf_path
        
    body = llm_cover_letter_body(resume_data, jd_text, company_name, role_name)
    if not body:
        body = template_cover_letter_body(resume_data, jd_text, company_name, role_name)
        
    build_docx_cover_letter(
        personal_info=resume_data["personal_info"],
        company_name=company_name,
        role_name=role_name,
        body_text=body,
        output_docx_path=docx_path
    )
    
    success = convert_docx_to_pdf(docx_path, pdf_path)
    if not success or not os.path.exists(pdf_path) or os.path.getsize(pdf_path) <= 1024:
        raise RuntimeError(f"Word COM conversion to PDF failed or produced invalid file: {pdf_path}")
        
    return pdf_path

def cleanup_old_resumes():
    output_dir = os.path.join("output", "generated_resumes")
    if not os.path.exists(output_dir):
        return
    now = time.time()
    deleted_count = 0
    for filename in os.listdir(output_dir):
        file_path = os.path.join(output_dir, filename)
        if os.path.isfile(file_path):
            # Check if older than 7 days
            if now - os.path.getmtime(file_path) > 7 * 24 * 3600:
                try:
                    os.remove(file_path)
                    deleted_count += 1
                except Exception as e:
                    print(f"Could not remove old resume file {file_path}: {e}")
    if deleted_count > 0:
        print(f"Cleaned up {deleted_count} temporary resume/cover letter files older than 7 days.")

if __name__ == "__main__":
    # Test execution
    test_json = "storage/input/resume_data.json"
    if os.path.exists(test_json):
        with open(test_json, "r") as f:
            data = json.load(f)
        test_jd = "Looking for a Data Engineer with experience in Snowflake, Databricks, Python, and SQL."
        pdf_res = generate_tailored_resume(data, test_jd, "TestCompany", "Data Engineer")
        print(f"Tailored resume file path: {pdf_res}")
        pdf_cl = generate_tailored_cover_letter(data, test_jd, "TestCompany", "Data Engineer")
        print(f"Tailored cover letter file path: {pdf_cl}")
    else:
        print(f"Error: {test_json} not found. Run resume_parser.py first.")

