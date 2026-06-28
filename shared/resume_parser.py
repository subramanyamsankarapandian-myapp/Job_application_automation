import os
import re
import json
import datetime
from pypdf import PdfReader
import docx

def extract_text_from_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    full_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            full_text.append(text)
    return "\n".join(full_text)

def extract_text_from_docx(docx_path):
    doc = docx.Document(docx_path)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                full_text.append(cell.text)
    return "\n".join(full_text)

def clean_text(text):
    # Remove excessive carriage returns and trailing/leading spaces
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines)

def parse_contact_info(text):
    info = {
        "name": "",
        "email": "",
        "phone": "",
        "location": "",
        "linkedin": ""
    }
    
    # Heuristically look for name in first few non-empty lines
    lines = [line.strip() for line in text.split("\n") if line.strip() and not line.strip().startswith("---")]
    for line in lines[:3]:
        # Ignore lines containing typical contact indicators
        if "@" not in line and "linkedin" not in line.lower() and not re.search(r'\d{5,}', line):
            info["name"] = line
            break
            
    # Extract Email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if email_match:
        info["email"] = email_match.group(0).strip()
        
    # Extract Phone
    phone_match = re.search(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4,}', text)
    if phone_match:
        info["phone"] = phone_match.group(0).strip()
        
    # Extract LinkedIn
    linkedin_match = re.search(r'(?:linkedin\.com/in/|linkedin\.com/pub/)[a-zA-Z0-9_-]+', text)
    if linkedin_match:
        info["linkedin"] = linkedin_match.group(0).strip()
        
    # Extract Location
    # Look for lines containing "Location" or City, State patterns like "Chennai, TN"
    for line in lines[:10]:
        if "location:" in line.lower():
            info["location"] = line.split(":", 1)[1].strip()
            break
        loc_match = re.search(r'\b[A-Z][a-zA-Z\s]+,\s*[A-Z]{2}\b', line)
        if loc_match:
            info["location"] = loc_match.group(0).strip()
            break
            
    return info

def parse_date(date_str):
    date_str = date_str.strip().lower()
    if not date_str or "present" in date_str or "current" in date_str or "now" in date_str:
        return datetime.date.today()
        
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        "january": 1, "february": 2, "march": 3, "april": 4, "june": 6,
        "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12
    }
    
    # Try Month Year format (e.g., "July 2022" or "07/2022")
    match_my = re.search(r'([a-zA-Z]+|\d{1,2})[-/\s,]+(\d{4})', date_str)
    if match_my:
        month_part = match_my.group(1).lower()
        year = int(match_my.group(2))
        month = 1
        if month_part.isdigit():
            month = int(month_part)
        elif month_part in months:
            month = months[month_part]
        return datetime.date(year, month, 1)
        
    # Fallback to year only
    match_y = re.search(r'\b(\d{4})\b', date_str)
    if match_y:
        return datetime.date(int(match_y.group(1)), 1, 1)
        
    return datetime.date.today()

def calculate_experience_duration(experience_list):
    total_months = 0
    intervals = []
    
    for exp in experience_list:
        start_str = exp.get("start_date", "")
        end_str = exp.get("end_date", "")
        if not start_str:
            continue
            
        start_date = parse_date(start_str)
        end_date = parse_date(end_str)
        
        intervals.append((start_date, end_date))
        
    # Deduplicate overlapping intervals
    if not intervals:
        return 0.0, 0, 0
        
    intervals.sort(key=lambda x: x[0])
    merged = [intervals[0]]
    for current in intervals[1:]:
        prev_start, prev_end = merged[-1]
        curr_start, curr_end = current
        if curr_start <= prev_end:
            # Overlap, merge them
            merged[-1] = (prev_start, max(prev_end, curr_end))
        else:
            merged.append(current)
            
    # Calculate total duration in months
    total_days = 0
    for start, end in merged:
        total_days += (end - start).days
        
    years = total_days / 365.25
    months = int((total_days % 365.25) // 30.44)
    years_rounded_down = int(years)
    
    return years, months, years_rounded_down

def merge_bullet_continuations(text_block):
    lines = [line.strip() for line in text_block.split("\n") if line.strip()]
    merged_lines = []
    
    for i, line in enumerate(lines):
        # Is it a bullet point?
        is_bullet = line.startswith("•") or line.startswith("-") or line.startswith("*")
        
        # Check if the next line starts with a bullet (indicating the current line is a header/title)
        next_is_bullet = False
        if i + 1 < len(lines):
            next_line = lines[i+1].strip()
            next_is_bullet = next_line.startswith("•") or next_line.startswith("-") or next_line.startswith("*")
            
        # Check if the line ends with a period, indicating sentence continuation
        ends_with_period = line.endswith(".") or line.endswith(";")
        
        # Check if this is a header or key labels
        is_header = (
            line.lower().startswith("role:") or 
            "responsibilities" in line.lower() or 
            "impact" in line.lower() or 
            re.search(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{1,2}/\d{4}|\d{4})\b', line.lower()) or
            (next_is_bullet and not ends_with_period)
        )
        
        if is_bullet:
            merged_lines.append(line)
        elif not is_header and merged_lines and (merged_lines[-1].startswith("•") or merged_lines[-1].startswith("-") or merged_lines[-1].startswith("*")):
            # Append continuation to previous bullet
            merged_lines[-1] = merged_lines[-1] + " " + line
        else:
            merged_lines.append(line)
            
    return "\n".join(merged_lines)

def parse_resume(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        raw_text = extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported resume file extension: {ext}")
        
    # Clean out page separator lines
    raw_text = re.sub(r'(?i)--- page \d+ ---', '', raw_text)
    text = clean_text(raw_text)
    
    # Base structure
    resume_data = {
        "personal_info": parse_contact_info(text),
        "summary": "",
        "skills": {},
        "experience": [],
        "projects": [],
        "education": {
            "degree": "",
            "institution": "",
            "year": ""
        },
        "awards": []
    }
    
    # Locate section headers and split text
    headings = {
        "summary": ["executive summary", "professional summary", "summary", "about me"],
        "skills": ["technical skills", "skills", "core competencies", "expertise"],
        "soft_skills": ["soft skills"],
        "experience": ["professional experience", "experience", "work history", "employment history"],
        "projects": ["projects", "key projects", "personal projects"],
        "education": ["education", "academic background"],
        "awards": ["awards & accomplishments", "awards", "accomplishments", "certifications", "honors"]
    }
    
    section_bounds = []
    lines = text.split("\n")
    
    for idx, line in enumerate(lines):
        clean_line = re.sub(r'[^a-zA-Z0-9\s]', '', line).strip().lower()
        matched_section = None
        for sec, syns in headings.items():
            if clean_line in syns:
                matched_section = sec
                break
        if matched_section:
            section_bounds.append((matched_section, idx))
            
    # Sort section bounds by line index
    section_bounds.sort(key=lambda x: x[1])
    
    # Split text into sections
    sections_text = {}
    for i in range(len(section_bounds)):
        sec_name, start_idx = section_bounds[i]
        end_idx = section_bounds[i+1][1] if i + 1 < len(section_bounds) else len(lines)
        sections_text[sec_name] = "\n".join(lines[start_idx+1:end_idx]).strip()
        
    # 1. Parse Summary
    resume_data["summary"] = sections_text.get("summary", "")
    if not resume_data["summary"]:
        first_sec_start = section_bounds[0][1] if section_bounds else 10
        resume_data["summary"] = "\n".join(lines[6:first_sec_start]).strip()
    resume_data["summary"] = resume_data["summary"].replace("\n", " ").strip()
        
    # 2. Parse Technical Skills
    skills_text = sections_text.get("skills", "")
    if skills_text:
        current_cat = "General"
        resume_data["skills"][current_cat] = []
        for line in skills_text.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("•") or line.startswith("-") or line.startswith("*"):
                skill_val = re.sub(r'^[•\-\*]\s*', '', line).strip()
                resume_data["skills"][current_cat].append(skill_val)
            else:
                current_cat = line.replace(":", "").strip()
                resume_data["skills"][current_cat] = []
        resume_data["skills"] = {k: v for k, v in resume_data["skills"].items() if v}
        
    # 3. Parse Soft Skills
    soft_text = sections_text.get("soft_skills", "")
    if soft_text:
        resume_data["skills"]["Soft Skills"] = []
        for line in soft_text.split("\n"):
            line = line.strip()
            if line.startswith("•") or line.startswith("-") or line.startswith("*"):
                skill_val = re.sub(r'^[•\-\*]\s*', '', line).strip()
                resume_data["skills"]["Soft Skills"].append(skill_val)
                
    # 4. Parse Experience (using bullets merger)
    exp_raw = sections_text.get("experience", "")
    if exp_raw:
        exp_text = merge_bullet_continuations(exp_raw)
        
        job_blocks = []
        current_block = []
        for line in exp_text.split("\n"):
            line_str = line.strip()
            if not line_str:
                continue
            is_header = not line_str.startswith("•") and not line_str.startswith("-") and not line_str.startswith("*") and not line_str.lower().startswith("role:") and not "responsibilities" in line_str.lower() and not "impact" in line_str.lower()
            if is_header and not re.search(r'\d{4}', line_str) and not "present" in line_str.lower():
                if current_block:
                    job_blocks.append(current_block)
                    current_block = []
            current_block.append(line_str)
        if current_block:
            job_blocks.append(current_block)
            
        for block in job_blocks:
            job = {
                "company": block[0],
                "role": "",
                "start_date": "",
                "end_date": "",
                "responsibilities": [],
                "impact": []
            }
            
            mode = "responsibilities"
            for line in block[1:]:
                if line.lower().startswith("role:"):
                    job["role"] = line.split(":", 1)[1].strip()
                elif re.search(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{1,2}/\d{4}|\d{4})\b', line.lower()) and ("present" in line.lower() or re.search(r'\d{4}', line)):
                    dates = re.split(r'\s*[\-–—]\s*|\s+to\s+', line, flags=re.IGNORECASE)
                    if len(dates) >= 2:
                        job["start_date"] = dates[0].strip()
                        job["end_date"] = dates[1].strip()
                    else:
                        job["start_date"] = line.strip()
                elif "responsibilities" in line.lower():
                    mode = "responsibilities"
                elif "impact" in line.lower():
                    mode = "impact"
                elif line.startswith("•") or line.startswith("-") or line.startswith("*"):
                    bullet = re.sub(r'^[•\-\*]\s*', '', line).strip()
                    if mode == "responsibilities":
                        job["responsibilities"].append(bullet)
                    else:
                        job["impact"].append(bullet)
                        
            resume_data["experience"].append(job)
            
    # Remove empty/invalid jobs
    resume_data["experience"] = [j for j in resume_data["experience"] if j["company"] and (j["role"] or j["start_date"])]
            
    # 5. Parse Projects (using bullets merger)
    proj_raw = sections_text.get("projects", "")
    if proj_raw:
        proj_text = merge_bullet_continuations(proj_raw)
        proj_blocks = []
        current_block = []
        for line in proj_text.split("\n"):
            line_str = line.strip()
            if not line_str:
                continue
            is_header = not line_str.startswith("•") and not line_str.startswith("-") and not line_str.startswith("*")
            if is_header:
                if current_block:
                    proj_blocks.append(current_block)
                    current_block = []
            current_block.append(line_str)
        if current_block:
            proj_blocks.append(current_block)
            
        for block in proj_blocks:
            proj = {
                "name": block[0],
                "highlights": []
            }
            for line in block[1:]:
                if line.startswith("•") or line.startswith("-") or line.startswith("*"):
                    proj["highlights"].append(re.sub(r'^[•\-\*]\s*', '', line).strip())
            resume_data["projects"].append(proj)
            
    # 6. Parse Education
    edu_text = sections_text.get("education", "")
    if edu_text:
        lines = [line.strip() for line in edu_text.split("\n") if line.strip()]
        if len(lines) >= 1:
            resume_data["education"]["degree"] = lines[0]
        if len(lines) >= 2:
            resume_data["education"]["institution"] = lines[1]
        if len(lines) >= 3:
            resume_data["education"]["year"] = lines[2]
            
    # 7. Parse Awards / Certifications (using bullets merger)
    awards_raw = sections_text.get("awards", "")
    if awards_raw:
        awards_text = merge_bullet_continuations(awards_raw)
        for line in awards_text.split("\n"):
            line_str = line.strip()
            if line_str:
                bullet = re.sub(r'^[•\-\*]\s*', '', line_str).strip()
                if bullet:
                    resume_data["awards"].append(bullet)
                    
    return resume_data

def parse_experience_required(jd_text):
    """
    Heuristically extract experience requirements (e.g., '3+ years', '2-5 years')
    from the job description.
    """
    matches = re.findall(r'(\d+)\s*(?:-|to|\+)?\s*(\d*)\s*years?', jd_text, re.IGNORECASE)
    for m in matches:
        low = int(m[0])
        high = int(m[1]) if m[1] else low
        return low, high
    return None

def run_parser(resume_path="input/resume.pdf"):
    print(f"Parsing resume: {resume_path}...")
    if not os.path.exists(resume_path):
        fallback_docx = resume_path.replace(".pdf", ".docx")
        if os.path.exists(fallback_docx):
            resume_path = fallback_docx
        else:
            print(f"Error: Resume file not found at {resume_path}")
            return False
            
    try:
        resume_data = parse_resume(resume_path)
        
        # Write to input/resume_data.json
        output_path = "storage/input/resume_data.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(resume_data, f, indent=2)
            
        print(f"Successfully parsed resume and wrote structured profile to {output_path}")
        return True
    except Exception as e:
        print(f"Failed to parse resume: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    run_parser()
