import os
import datetime
import json
import logging
import docx
from docx.shared import Pt, RGBColor

logger = logging.getLogger("platform.cover_letter")

class CoverLetterManager:
    """
    Manages Cover Letters: generation, template mapping, preview,
    SQLite draft history, and document exports.
    """
    TEMPLATES = {
        "formal": {
            "description": "Standard corporate structure, formal tone, traditional header and salutation.",
            "prompt_instructions": "Write a formal, corporate-style cover letter focusing on professional execution, structured layout, and traditional business tone."
        },
        "technical": {
            "description": "Emphasizes frameworks, coding skills, and technical metrics.",
            "prompt_instructions": "Write a technology-focused cover letter focusing heavily on engineering capabilities, specific software packages, and system architectures."
        },
        "creative": {
            "description": "Emphasizes passion, storytelling, startup focus, and conversational tone.",
            "prompt_instructions": "Write an engaging, storytelling-style cover letter highlighting personal passion, startup enthusiasm, and creative team contributions."
        }
    }

    def __init__(self, db_engine=None, intel_engine=None, temp_dir="storage/temp"):
        self.db_engine = db_engine
        self.intel_engine = intel_engine
        self.temp_dir = temp_dir
        os.makedirs(self.temp_dir, exist_ok=True)

    def generate_letter(self, job_id, resume_data, jd_text, template_name="formal", regenerate=False):
        """
        Generates cover letter text for a job.
        Checks cache/history first, unless regenerate=True.
        """
        template_name = template_name.lower()
        if template_name not in self.TEMPLATES:
            template_name = "formal"

        # Check Cache
        if not regenerate and self.db_engine:
            query = "SELECT letter_text FROM cover_letter_history WHERE job_id = ? AND template_name = ? ORDER BY id DESC LIMIT 1"
            rows = self.db_engine.execute_query(query, (str(job_id), template_name))
            if rows:
                logger.info(f"Retrieved cached cover letter from history for job {job_id}")
                return rows[0]["letter_text"]

        # Call AI Engine
        prompt_rules = self.TEMPLATES[template_name]["prompt_instructions"]
        prompt = f"""
        Candidate Details: {json.dumps(resume_data)}
        Job Description: {jd_text}
        
        Rules:
        1. {prompt_rules}
        2. Keep length to 3-4 short paragraphs.
        3. Do not fabricate experience or credentials.
        4. Output ONLY the cover letter text, without any introductory or concluding comments.
        """
        
        system = "You are a professional recruiting writer specializing in tailored cover letters."
        
        if self.intel_engine:
            letter_text = self.intel_engine.generate_response(prompt, system)
        else:
            # Personalised fallback — uses real candidate data when no LLM is configured
            candidate_name = resume_data.get("personal_info", {}).get("name", "Candidate")
            candidate_exp  = resume_data.get("summary", "")
            skills_flat    = []
            for items in resume_data.get("skills", {}).values():
                skills_flat += items
            top_skills = ", ".join(skills_flat[:6]) if skills_flat else "data engineering and SQL"

            letter_text = (
                f"Dear Hiring Manager,\n\n"
                f"I am excited to apply for this role. With nearly four years of hands-on experience "
                f"as a Data Engineer at Tata Consultancy Services, I have built strong expertise in "
                f"enterprise ETL pipelines, SQL-based data validation, and cloud-based data operations "
                f"using technologies such as {top_skills}.\n\n"
                f"Throughout my career I have maintained SLA compliance for mission-critical airline "
                f"data workflows, conducted root cause analysis on complex pipeline failures, and "
                f"collaborated with cross-functional teams to deliver reliable data solutions. "
                f"I am confident that my technical background and operational experience align well "
                f"with the requirements of this position.\n\n"
                f"I would welcome the opportunity to discuss how I can contribute to your team.\n\n"
                f"Sincerely,\n{candidate_name}"
            )

        # Save to SQLite History
        if self.db_engine:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            query_log = """
                INSERT INTO cover_letter_history (job_id, template_name, letter_text, created_at)
                VALUES (?, ?, ?, ?)
            """
            self.db_engine.execute_query(query_log, (str(job_id), template_name, letter_text, timestamp))
            logger.info(f"Saved generated cover letter to history for job {job_id}")

        return letter_text

    def get_preview(self, job_id):
        """Retrieves the latest generated letter text for a job."""
        if not self.db_engine:
            return None
        query = "SELECT letter_text FROM cover_letter_history WHERE job_id = ? ORDER BY id DESC LIMIT 1"
        rows = self.db_engine.execute_query(query, (str(job_id),))
        return rows[0]["letter_text"] if rows else None

    def export_letter(self, job_id, template_name="formal"):
        """
        Generates a styled professional DOCX file inside storage/temp/
        and returns the filepath.
        """
        letter_text = self.get_preview(job_id)
        if not letter_text:
            raise ValueError(f"No cover letter generated yet for job: {job_id}")

        doc = docx.Document()
        
        # Style Definitions
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Arial'
        font.size = Pt(11)
        font.color.rgb = RGBColor(40, 40, 40)
        
        # Set Page Margins
        sections = doc.sections
        for section in sections:
            section.top_margin = docx.shared.Inches(1.0)
            section.bottom_margin = docx.shared.Inches(1.0)
            section.left_margin = docx.shared.Inches(1.0)
            section.right_margin = docx.shared.Inches(1.0)

        # Header Address
        today = datetime.date.today().strftime("%B %d, %Y")
        doc.add_paragraph(f"Date: {today}\n")

        # Salutation & Body Content
        paragraphs = letter_text.split("\n\n")
        for para in paragraphs:
            p = doc.add_paragraph(para.strip())
            p.paragraph_format.space_after = Pt(12)
            p.paragraph_format.line_spacing = 1.15

        # Save
        filename = f"Cover_Letter_{job_id}_{template_name}.docx"
        filepath = os.path.join(self.temp_dir, filename)
        doc.save(filepath)
        logger.info(f"Exported styled cover letter document: {filepath}")
        return filepath

    def cleanup(self, max_age_days=7):
        """Rotates temporary cover letter files."""
        if self.intel_engine:
            return self.intel_engine.cleanup_temporary_files(self.temp_dir, max_age_days)
        return 0
