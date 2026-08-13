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
            except Exception as e:
                import traceback
                traceback.print_exc()
                raise e
                
    # Calculate experience dynamically if we got loaded resume_data but default exp_years
    if isinstance(resume_data, dict) and "experience" in resume_data and exp_years == 4:
        try:
            import resume_parser
            years, months, years_down = resume_parser.calculate_experience_duration(resume_data["experience"])
            exp_years = years_down
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise e

    q_norm = normalize_text(question_text)
    custom = profile.get("custom_answers", {})
    
    # 0. Check custom answers map from profile.json first for exact key matches
    for key, val in custom.items():
        if normalize_text(key) in q_norm:
            return str(val)

    # 1. Notice Period & Availability
    if "notice" in q_norm or "how soon" in q_norm or "availability" in q_norm or "start date" in q_norm or "available to start" in q_norm:
        if "notice period" in q_norm or "notice" in q_norm:
            return str(profile.get("notice_period", "30 Days"))
        return str(profile.get("availability", "Immediately"))

    # 2. Salary expectations / CTC
    if "salary" in q_norm or "ctc" in q_norm or "compensation" in q_norm or "expecting" in q_norm or "earning" in q_norm or "desired pay" in q_norm:
        if "expected" in q_norm or "desire" in q_norm or "target" in q_norm or "expecting" in q_norm or "want to make" in q_norm:
            return str(profile.get("expected_ctc", "1000000"))
        return str(profile.get("current_ctc", "600000"))

    # 3. Work Authorization & Sponsorship
    if "sponsorship" in q_norm or "require visa" in q_norm or "sponsorship in the future" in q_norm or "h-1b" in q_norm:
        val = profile.get("visa_sponsorship_required", "No")
        if isinstance(val, bool):
            return "Yes" if val else "No"
        if str(val).lower() in ["no", "false"]:
            return "No"
        return str(val)
    
    if "authorized to work" in q_norm or "legally authorized" in q_norm or "work authorization" in q_norm or "permit" in q_norm:
        val = profile.get("work_authorization", "Yes")
        if isinstance(val, bool):
            return "Yes" if val else "No"
        if str(val).lower() in ["yes", "true"]:
            return "Yes"
        return str(val)

    # 4. Relocation
    if "relocate" in q_norm or "willing to relocate" in q_norm:
        val = profile.get("willing_to_relocate", True)
        if isinstance(val, bool):
            return "Yes" if val else "No"
        if str(val).lower() in ["yes", "true"]:
            return "Yes"
        return str(val)

    # 5. Remote Work & Preferred Work Model
    if "remote" in q_norm or "work from home" in q_norm:
        val = profile.get("remote_work", True)
        if isinstance(val, bool):
            return "Yes" if val else "No"
        if str(val).lower() in ["yes", "true"]:
            return "Yes"
        return str(val)
        
    if "work model" in q_norm or "work setup" in q_norm or "hybrid" in q_norm or "onsite" in q_norm:
        return str(profile.get("preferred_work_model", "Remote"))

    # 6. Current & Preferred Location
    if "current location" in q_norm or "live in" in q_norm or "reside" in q_norm or "located" in q_norm or "address" in q_norm:
        return str(profile.get("current_location", "Chennai, TN"))
        
    if "preferred location" in q_norm or "target location" in q_norm or "location preference" in q_norm:
        locations = profile.get("preferred_locations", ["Chennai", "Remote"])
        return str(locations[0]) if locations else "Remote"

    # 7. Experience (overall or skill-specific)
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

    # 8. GPA / CGPA / Education Grades
    if "gpa" in q_norm or "cgpa" in q_norm or "percentage" in q_norm or "marks" in q_norm or "grade" in q_norm:
        return str(profile.get("gpa", "8.5"))

    # 9. Social Links: LinkedIn, GitHub, Portfolio
    if "linkedin" in q_norm:
        return str(profile.get("personal_info", {}).get("linkedin", ""))
    if "github" in q_norm:
        return str(profile.get("personal_info", {}).get("github", ""))
    if "portfolio" in q_norm or "website" in q_norm:
        return str(profile.get("personal_info", {}).get("portfolio", ""))

    # 10. Driving License
    if "license" in q_norm or "driver" in q_norm or "driving" in q_norm:
        return str(profile.get("driving_license", "Yes"))

    # 11. Travel Percentage
    if "travel" in q_norm or "travel percentage" in q_norm:
        return str(profile.get("travel_percentage", "10%"))

    # 12. Security Clearance
    if "clearance" in q_norm or "security clearance" in q_norm:
        return str(profile.get("security_clearance", "No"))

    # 13. Languages Spoken
    if "language" in q_norm or "languages" in q_norm or "speak" in q_norm:
        langs = profile.get("languages", ["English", "Tamil"])
        return ", ".join(langs) if isinstance(langs, list) else str(langs)

    # 14. Education details / Degree / Major
    if "degree" in q_norm or "major" in q_norm or "education" in q_norm or "university" in q_norm or "college" in q_norm:
        edu = resume_data.get("education", {})
        if "degree" in q_norm or "major" in q_norm:
            return str(edu.get("degree", "Bachelor of Engineering (Computer Science and Engineering)"))
        return str(edu.get("institution", "Nadar Saraswathi College of Engineering and Technology, Anna University"))

    # 15. Reason for leaving
    if "reason for leaving" in q_norm or "why did you leave" in q_norm or "left your previous" in q_norm or "job change" in q_norm:
        return str(profile.get("reason_for_leaving", "Seeking career growth and alignment with data engineering opportunities."))

    # 16. Career gap
    if "career gap" in q_norm or "gap in" in q_norm or "employment gap" in q_norm or "explain the gap" in q_norm:
        return str(profile.get("career_gap", "Dedicated time to full-time advanced skills development and personal project work."))

    # Check custom answers map from profile.json
    for key, val in custom.items():
        if key.lower() in q_norm:
            return str(val)

    # Fallback default if we have no match
    return "Yes"
