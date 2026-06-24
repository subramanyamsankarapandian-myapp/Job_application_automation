import re
import json

def normalize_text(text):
    return re.sub(r'\s+', ' ', text).strip().lower()

def answer_question(question_text, profile, resume_data, exp_years=4):
    # Self-healing fallback if resume_data is missing skills (e.g. when ATS modules pass candidate_profile)
    if not isinstance(resume_data, dict) or "skills" not in resume_data:
        import os
        import json
        if os.path.exists("input/resume_data.json"):
            try:
                with open("input/resume_data.json", "r", encoding="utf-8") as f:
                    resume_data = json.load(f)
            except Exception:
                pass
                
    # Calculate experience dynamically if we got loaded resume_data but default exp_years
    if isinstance(resume_data, dict) and "experience" in resume_data and exp_years == 4:
        try:
            import resume_parser
            years, months, years_down = resume_parser.calculate_experience_duration(resume_data["experience"])
            exp_years = years_down
        except Exception:
            pass

    q_norm = normalize_text(question_text)

    
    # 1. Notice Period
    if "notice" in q_norm or "how soon" in q_norm or "start date" in q_norm or "availability" in q_norm:
        if "notice period" in q_norm:
            # Check custom answer first
            custom = profile.get("custom_answers", {})
            if "notice" in custom:
                return custom["notice"]
            return profile.get("notice_period", "30 days")
        # Default start date / availability
        return "Immediately"
        
    # 2. Current CTC / Expected CTC
    if "salary" in q_norm or "ctc" in q_norm or "compensation" in q_norm or "expecting" in q_norm:
        custom = profile.get("custom_answers", {})
        if "expected" in q_norm or "desire" in q_norm or "target" in q_norm or "expecting" in q_norm:
            if "expected_ctc" in custom:
                return custom["expected_ctc"]
            return str(profile.get("expected_ctc", "1000000"))
        else:
            if "current_ctc" in custom:
                return custom["current_ctc"]
            return str(profile.get("current_ctc", "600000"))

    # 3. Work Authorization & Sponsorship
    if "sponsorship" in q_norm or "require visa" in q_norm or "sponsorship in the future" in q_norm:
        return "No"
    
    if "authorized to work" in q_norm or "legally authorized" in q_norm or "work authorization" in q_norm:
        val = profile.get("work_authorization", "Yes")
        if isinstance(val, bool):
            return "Yes" if val else "No"
        return str(val)

    # 4. Relocation
    if "relocate" in q_norm or "willing to relocate" in q_norm:
        return "Yes" if profile.get("willing_to_relocate", True) else "No"

    # 5. Remote Work
    if "remote" in q_norm or "work from home" in q_norm:
        return "Yes" if profile.get("remote_work", True) else "No"

    # 6. Experience (overall or skill-specific)
    if "experience" in q_norm or "years of" in q_norm or "how many years" in q_norm:
        # Check if it asks for a specific skill from candidate's skills list
        skill_found = None
        for cat, sk_list in resume_data.get("skills", {}).items():
            if cat == "Soft Skills":
                continue
            for sk in sk_list:
                clean_sk = sk.replace("(Basic)", "").replace("(Monitoring)", "").strip().lower()
                if clean_sk in q_norm:
                    skill_found = sk
                    break
            if skill_found:
                break
                
        if skill_found:
            return str(int(exp_years))
            
        # Check if it's overall / total work experience
        if any(x in q_norm for x in ["total", "overall", "work", "professional", "management", "active"]):
            return str(int(exp_years))
            
        # Fallback default experience
        return str(int(exp_years))

    # 7. GPA / Education score
    if "gpa" in q_norm or "percentage" in q_norm or "marks" in q_norm:
        custom_map = profile.get("custom_answers", {})
        for key, val in custom_map.items():
            if key.lower() in q_norm:
                return str(val)
        return "8.5" # Reasonable default fallback
        
    # Check custom answers map from profile.json
    custom_map = profile.get("custom_answers", {})
    for key, val in custom_map.items():
        if key.lower() in q_norm:
            return str(val)

    # Fallback default if we have no match
    return "Yes"
