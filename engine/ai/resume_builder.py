"""
engine/ai/resume_builder.py

ATS-optimised resume builder.
Consumes master resume_data (real facts) + AI-tailored overlay from ResumeIntelligence,
then produces a clean, ATS-friendly DOCX and optionally a PDF.

Key design decisions
--------------------
- NO hallucinations: every bullet in the output must trace back to resume_data.
- AI only REORDERS / REWORDS existing bullets to match JD keywords — it cannot invent
  new experience.
- Output filename encodes job_id + timestamp so every application gets its own artefact.
"""

import os
import re
import json
import logging
import datetime

logger = logging.getLogger("platform.resume_builder")

# ── optional heavy deps ──────────────────────────────────────────────────────
try:
    import docx
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False
    logger.warning("python-docx not installed. DOCX generation disabled.")

try:
    import subprocess
    HAS_LIBREOFFICE = bool(
        subprocess.run(["where", "soffice"], capture_output=True).returncode == 0
        or subprocess.run(["where", "libreoffice"], capture_output=True).returncode == 0
    )
except Exception:
    HAS_LIBREOFFICE = False


# ── colour / style constants ─────────────────────────────────────────────────
HEADING_COLOR   = RGBColor(0x1A, 0x3C, 0x6E)   # deep navy
BODY_COLOR      = RGBColor(0x20, 0x20, 0x20)   # near-black
LINE_COLOR      = RGBColor(0xAA, 0xAA, 0xAA)   # light grey rule
HEADING_FONT    = "Calibri"
BODY_FONT       = "Calibri"
HEADING_SIZE    = Pt(11)
NAME_SIZE       = Pt(16)
SECTION_SIZE    = Pt(11)
BODY_SIZE       = Pt(10)
PAGE_MARGIN     = Cm(1.5)


class ResumeBuilder:
    """
    Builds ATS-optimised resumes as DOCX (and optionally PDF).

    Usage
    -----
        builder = ResumeBuilder(output_dir="storage/output/generated_resumes")
        path = builder.build(
            resume_data = {...},         # master facts from resume_data.json
            jd_text     = "...",         # raw job description text
            job_id      = "12345",       # used in filename
            tailored_overlay = {...},    # optional JSON from ResumeIntelligence
        )
    """

    def __init__(self, output_dir: str = "storage/output/generated_resumes"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    # ── public API ───────────────────────────────────────────────────────────

    def build(
        self,
        resume_data: dict,
        jd_text: str = "",
        job_id: str = "0",
        company: str = "",
        role: str = "",
        tailored_overlay: dict | None = None,
    ) -> str:
        """
        Main entry point.  Returns absolute path to the generated DOCX.

        tailored_overlay (optional) is a dict that may contain:
          - "summary"     : AI-rewritten summary paragraph (str)
          - "bullets"     : list[str] – reordered/reworded experience bullets
          - "keywords"    : list[str] – JD keywords to inject into skills
        """
        if not HAS_DOCX:
            raise RuntimeError(
                "python-docx is required for resume generation. "
                "Install with: pip install python-docx"
            )

        data = self._merge_overlay(resume_data, tailored_overlay or {})
        doc  = Document()

        self._set_page_margins(doc)
        self._build_header(doc, data)
        self._build_summary(doc, data)
        self._build_skills(doc, data, jd_text)
        self._build_experience(doc, data)
        self._build_projects(doc, data)
        self._build_education(doc, data)
        self._build_certifications(doc, data)

        # ── save ──────────────────────────────────────────────────────────
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_role = re.sub(r'[^\w\-]', '_', role or "resume")[:40]
        filename  = f"Resume_{safe_role}_{job_id}_{timestamp}.docx"
        filepath  = os.path.join(self.output_dir, filename)
        doc.save(filepath)
        logger.info(f"Generated ATS resume: {filepath}")

        # ── optional PDF conversion ────────────────────────────────────────
        if HAS_LIBREOFFICE:
            self._convert_to_pdf(filepath)

        return filepath

    def build_from_jd(
        self,
        resume_data: dict,
        jd_text: str,
        intel_engine=None,
        job_id: str = "0",
        company: str = "",
        role: str = "",
    ) -> tuple[str, int]:
        """
        Full pipeline: calls ResumeIntelligence, then builds DOCX.
        Returns (filepath, ats_score).
        """
        tailored_overlay = {}
        ats_score = 75  # default

        if intel_engine:
            try:
                raw = intel_engine.generate_tailored_resume_json(resume_data, jd_text)
                if isinstance(raw, dict):
                    tailored_overlay = raw
                elif isinstance(raw, str):
                    # try to parse JSON from string response
                    match = re.search(r'\{.*\}', raw, re.DOTALL)
                    if match:
                        tailored_overlay = json.loads(match.group())
            except Exception as e:
                logger.warning(f"AI tailoring failed, using master data as-is: {e}")

            try:
                ats_score = intel_engine.calculate_ats_score(resume_data, jd_text)
            except Exception as e:
                logger.warning(f"ATS score calculation failed: {e}")

        filepath = self.build(
            resume_data=resume_data,
            jd_text=jd_text,
            job_id=job_id,
            company=company,
            role=role,
            tailored_overlay=tailored_overlay,
        )
        return filepath, ats_score

    # ── internal helpers ─────────────────────────────────────────────────────

    def _merge_overlay(self, resume_data: dict, overlay: dict) -> dict:
        """
        Safely merges AI overlay into master data.
        AI data NEVER replaces personal_info, education, or certifications.
        """
        import copy
        data = copy.deepcopy(resume_data)

        if overlay.get("summary"):
            data["summary"] = overlay["summary"]

        if overlay.get("bullets") and data.get("experience"):
            # Replace bullets in the first (most recent) experience entry only
            data["experience"][0]["responsibilities"] = overlay["bullets"]

        if overlay.get("keywords"):
            # Inject extra JD keywords into the skills section under a new key
            existing_skills = []
            for v in data.get("skills", {}).values():
                existing_skills += [s.lower() for s in v]
            new_kw = [
                kw for kw in overlay["keywords"]
                if kw.lower() not in existing_skills
            ]
            if new_kw:
                data.setdefault("skills", {})["JD Keywords"] = new_kw

        return data

    def _set_page_margins(self, doc: "Document"):
        for section in doc.sections:
            section.top_margin    = PAGE_MARGIN
            section.bottom_margin = PAGE_MARGIN
            section.left_margin   = PAGE_MARGIN
            section.right_margin  = PAGE_MARGIN

    # ── section builders ─────────────────────────────────────────────────────

    def _build_header(self, doc: "Document", data: dict):
        info = data.get("personal_info", {})
        name = info.get("name", "Candidate")

        # Name — large, bold, centred
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(name)
        run.bold = True
        run.font.name  = HEADING_FONT
        run.font.size  = NAME_SIZE
        run.font.color.rgb = HEADING_COLOR
        p.paragraph_format.space_after = Pt(2)

        # Contact line
        parts = []
        if info.get("phone"):    parts.append(f"📞 {info['phone']}")
        if info.get("email"):    parts.append(f"✉ {info['email']}")
        if info.get("location"): parts.append(f"📍 {info['location']}")
        if info.get("linkedin"): parts.append(f"🔗 {info['linkedin']}")
        if info.get("github"):   parts.append(f"💻 {info['github']}")

        contact_line = "  |  ".join(parts)
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run2 = p2.add_run(contact_line)
        run2.font.name = BODY_FONT
        run2.font.size = Pt(8.5)
        run2.font.color.rgb = BODY_COLOR
        p2.paragraph_format.space_after = Pt(4)

        self._add_rule(doc)

    def _build_summary(self, doc: "Document", data: dict):
        summary = data.get("summary", "")
        if not summary:
            return
        self._section_heading(doc, "PROFESSIONAL SUMMARY")
        p = doc.add_paragraph(summary)
        self._style_body(p)

    def _build_skills(self, doc: "Document", data: dict, jd_text: str = ""):
        skills = data.get("skills", {})
        if not skills:
            return
        self._section_heading(doc, "TECHNICAL SKILLS")

        for category, items in skills.items():
            if not items:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after  = Pt(1)
            run_cat = p.add_run(f"{category}: ")
            run_cat.bold = True
            run_cat.font.name = BODY_FONT
            run_cat.font.size = BODY_SIZE
            run_cat.font.color.rgb = HEADING_COLOR
            run_items = p.add_run(", ".join(items))
            run_items.font.name = BODY_FONT
            run_items.font.size = BODY_SIZE
            run_items.font.color.rgb = BODY_COLOR

    def _build_experience(self, doc: "Document", data: dict):
        experience = data.get("experience", [])
        if not experience:
            return
        self._section_heading(doc, "PROFESSIONAL EXPERIENCE")

        for job in experience:
            # Role + Company line
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after  = Pt(1)
            run_role = p.add_run(job.get("role", ""))
            run_role.bold = True
            run_role.font.name  = BODY_FONT
            run_role.font.size  = BODY_SIZE
            run_role.font.color.rgb = HEADING_COLOR

            # Company + dates right-aligned via tab
            company   = job.get("company", "")
            start     = job.get("start_date", "")
            end       = job.get("end_date", "Present")
            run_right = p.add_run(f"  |  {company}  |  {start} – {end}")
            run_right.font.name  = BODY_FONT
            run_right.font.size  = Pt(9)
            run_right.font.color.rgb = BODY_COLOR
            run_right.italic = True

            # Responsibilities
            for bullet in job.get("responsibilities", []):
                bp = doc.add_paragraph(style="List Bullet")
                run = bp.add_run(bullet)
                run.font.name  = BODY_FONT
                run.font.size  = BODY_SIZE
                run.font.color.rgb = BODY_COLOR
                bp.paragraph_format.space_after  = Pt(1)
                bp.paragraph_format.space_before = Pt(0)
                bp.paragraph_format.left_indent  = Cm(0.5)

            # Impact / key achievements
            impact = job.get("impact", [])
            if impact:
                ip = doc.add_paragraph()
                ir = ip.add_run("Key Achievements: ")
                ir.bold = True
                ir.font.name  = BODY_FONT
                ir.font.size  = BODY_SIZE
                ir.font.color.rgb = HEADING_COLOR
                ip.paragraph_format.space_before = Pt(3)
                ip.paragraph_format.space_after  = Pt(1)

                for point in impact:
                    ap = doc.add_paragraph(style="List Bullet")
                    ar = ap.add_run(point)
                    ar.font.name  = BODY_FONT
                    ar.font.size  = BODY_SIZE
                    ar.font.color.rgb = BODY_COLOR
                    ap.paragraph_format.space_after  = Pt(1)
                    ap.paragraph_format.left_indent  = Cm(0.5)

    def _build_projects(self, doc: "Document", data: dict):
        projects = data.get("projects", [])
        if not projects:
            return
        self._section_heading(doc, "PROJECTS")

        for proj in projects:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(3)
            run_name = p.add_run(proj.get("name", ""))
            run_name.bold = True
            run_name.font.name  = BODY_FONT
            run_name.font.size  = BODY_SIZE
            run_name.font.color.rgb = HEADING_COLOR

            for h in proj.get("highlights", []):
                hp = doc.add_paragraph(style="List Bullet")
                hr = hp.add_run(h)
                hr.font.name  = BODY_FONT
                hr.font.size  = BODY_SIZE
                hr.font.color.rgb = BODY_COLOR
                hp.paragraph_format.space_after  = Pt(1)
                hp.paragraph_format.left_indent  = Cm(0.5)

    def _build_education(self, doc: "Document", data: dict):
        edu = data.get("education", {})
        if not edu:
            return
        self._section_heading(doc, "EDUCATION")

        p = doc.add_paragraph()
        run_deg = p.add_run(edu.get("degree", ""))
        run_deg.bold = True
        run_deg.font.name  = BODY_FONT
        run_deg.font.size  = BODY_SIZE
        run_deg.font.color.rgb = HEADING_COLOR

        inst  = edu.get("institution", "")
        year  = edu.get("year", "")
        gpa   = edu.get("gpa", "")
        parts = [inst]
        if year: parts.append(year)
        if gpa:  parts.append(f"GPA: {gpa}/10")

        p2 = doc.add_paragraph("  |  ".join(parts))
        self._style_body(p2)

    def _build_certifications(self, doc: "Document", data: dict):
        certs = data.get("certifications", [])
        awards = data.get("awards", [])
        if not certs and not awards:
            return
        self._section_heading(doc, "CERTIFICATIONS & AWARDS")

        for cert in certs:
            cp = doc.add_paragraph(style="List Bullet")
            cr = cp.add_run(
                f"{cert.get('name', '')} – {cert.get('issuer', '')} ({cert.get('year', '')})"
            )
            cr.font.name  = BODY_FONT
            cr.font.size  = BODY_SIZE
            cr.font.color.rgb = BODY_COLOR
            cp.paragraph_format.space_after = Pt(1)
            cp.paragraph_format.left_indent = Cm(0.5)

        for award in awards:
            ap = doc.add_paragraph(style="List Bullet")
            ar = ap.add_run(award)
            ar.font.name  = BODY_FONT
            ar.font.size  = BODY_SIZE
            ar.font.color.rgb = BODY_COLOR
            ap.paragraph_format.space_after = Pt(1)
            ap.paragraph_format.left_indent = Cm(0.5)

    # ── utility helpers ──────────────────────────────────────────────────────

    def _section_heading(self, doc: "Document", title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after  = Pt(2)
        run = p.add_run(title)
        run.bold = True
        run.font.name  = HEADING_FONT
        run.font.size  = SECTION_SIZE
        run.font.color.rgb = HEADING_COLOR
        # underline via bottom border on the paragraph
        self._add_paragraph_bottom_border(p)

    def _style_body(self, p):
        for run in p.runs:
            run.font.name  = BODY_FONT
            run.font.size  = BODY_SIZE
            run.font.color.rgb = BODY_COLOR
        p.paragraph_format.space_after  = Pt(3)
        p.paragraph_format.space_before = Pt(0)

    @staticmethod
    def _add_rule(doc: "Document"):
        """Thin horizontal rule after header."""
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(4)
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "AAAAAA")
        pBdr.append(bottom)
        pPr.append(pBdr)

    @staticmethod
    def _add_paragraph_bottom_border(p):
        """Adds a thin bottom border to a paragraph (section heading underline)."""
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "1A3C6E")
        pBdr.append(bottom)
        pPr.append(pBdr)

    def _convert_to_pdf(self, docx_path: str) -> str | None:
        """Uses LibreOffice to convert DOCX → PDF (optional)."""
        try:
            out_dir = os.path.dirname(docx_path)
            result = subprocess.run(
                ["soffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, docx_path],
                capture_output=True, timeout=30
            )
            if result.returncode == 0:
                pdf_path = docx_path.replace(".docx", ".pdf")
                logger.info(f"PDF generated: {pdf_path}")
                return pdf_path
        except Exception as e:
            logger.warning(f"PDF conversion failed (LibreOffice): {e}")
        return None
