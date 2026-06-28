import os
import sys
import json
import time
import datetime
import urllib.request
import logging

logger = logging.getLogger("platform.resume_intelligence")

class ResumeIntelligence:
    """
    Client interface for interacting with LLM APIs (OpenAI, Claude, Gemini, Ollama)
    to optimize resumes, identify keywords, evaluate scores, analyze skill gaps,
    and execute temporary file rotations.
    """
    def __init__(self, provider="gemini", api_key=None, base_url=None):
        self.provider = provider.lower()
        self.api_key = api_key or os.environ.get(f"{provider.upper()}_API_KEY")
        self.base_url = base_url

    def generate_response(self, prompt, system_instruction=None):
        """
        Executes a blocking prompt request targeting the configured provider.
        If keys/connections are missing, returns a high-fidelity local mockup response.
        """
        if self.provider == "openai" and self.api_key:
            return self._call_openai(prompt, system_instruction)
        elif self.provider == "claude" and self.api_key:
            return self._call_claude(prompt, system_instruction)
        elif self.provider == "gemini" and self.api_key:
            return self._call_gemini(prompt, system_instruction)
        elif self.provider == "ollama":
            return self._call_ollama(prompt, system_instruction)
            
        # Mock Fallback if no provider keys are set up
        return self._generate_mock_fallback(prompt)

    def optimize_resume(self, resume_data, jd_text):
        """Tailors resume experience bullets to the target Job Description."""
        prompt = f"Optimize this resume data: {json.dumps(resume_data)} to fit target Job Description: {jd_text}"
        system = "You are an ATS resume writer. Output optimized resume bullets mapping candidate skills to JD requirements."
        return self.generate_response(prompt, system)

    def optimize_keywords(self, resume_data, jd_text):
        """Extracts high-priority keywords from JD that are missing in candidate profile."""
        prompt = f"Find missing keywords in resume: {json.dumps(resume_data)} compared to JD: {jd_text}"
        system = "Output a list of 5-10 technical keywords to improve ATS matching score."
        return self.generate_response(prompt, system)

    def calculate_ats_score(self, resume_data, jd_text):
        """Evaluates compatibility score (0-100) of resume compared to JD."""
        prompt = f"Calculate numeric ATS score (0-100) for resume: {json.dumps(resume_data)} against JD: {jd_text}. Return ONLY the integer score."
        system = "You are a scanner. Output only a single number between 0 and 100."
        response = self.generate_response(prompt, system)
        # Extract integer from response
        try:
            nums = [int(s) for s in response.split() if s.isdigit()]
            if nums:
                return min(100, max(0, nums[0]))
        except Exception:
            pass
        return 75  # Default fallback score

    def analyze_skill_gap(self, resume_data, jd_text):
        """Lists skills present in JD but missing in candidate profile."""
        prompt = f"Compare skills in resume: {json.dumps(resume_data)} against JD: {jd_text}. Output skill gaps."
        system = "Output missing technical frameworks or skills."
        return self.generate_response(prompt, system)

    def compare_resumes(self, resume_a, resume_b):
        """Provides a detailed comparison analysis between two drafts."""
        prompt = f"Compare Draft A: {json.dumps(resume_a)} with Draft B: {json.dumps(resume_b)}"
        system = "Compare key highlights, formatting flow, and ATS match levels."
        return self.generate_response(prompt, system)

    def cleanup_temporary_files(self, temp_dir="storage/temp", max_age_days=7):
        """
        Scans temporary directory and deletes files older than target threshold.
        """
        if not os.path.exists(temp_dir):
            return 0
            
        deleted_count = 0
        now = time.time()
        max_age_seconds = max_age_days * 86400

        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                filepath = os.path.join(root, file)
                try:
                    mtime = os.path.getmtime(filepath)
                    if (now - mtime) > max_age_seconds:
                        os.remove(filepath)
                        deleted_count += 1
                except Exception as e:
                    logger.warning(f"Failed to delete temp file {filepath}: {e}")
        logger.info(f"Cleaned up {deleted_count} temporary resume/cover letter files older than {max_age_days} days.")
        return deleted_count

    # Internal REST API Client Implementations

    def _call_openai(self, prompt, system):
        url = self.base_url or "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        data = {"model": "gpt-4o-mini", "messages": messages, "temperature": 0.2}
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                return response["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.error(f"OpenAI call failure: {e}")
            return self._generate_mock_fallback(prompt)

    def _call_claude(self, prompt, system):
        url = self.base_url or "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        data = {
            "model": "claude-3-haiku-20240307",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000
        }
        if system:
            data["system"] = system
            
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                return response["content"][0]["text"].strip()
        except Exception as e:
            logger.error(f"Claude call failure: {e}")
            return self._generate_mock_fallback(prompt)

    def _call_gemini(self, prompt, system):
        url = self.base_url or f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        data = {"contents": [{"parts": [{"text": full_prompt}]}]}
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                return response["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            logger.error(f"Gemini call failure: {e}")
            return self._generate_mock_fallback(prompt)

    def _call_ollama(self, prompt, system):
        url = self.base_url or "http://localhost:11434/api/generate"
        headers = {"Content-Type": "application/json"}
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        data = {"model": "llama3", "prompt": full_prompt, "stream": False}
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=15) as res:
                response = json.loads(res.read().decode("utf-8"))
                return response["response"].strip()
        except Exception as e:
            logger.error(f"Ollama local call failure: {e}")
            return self._generate_mock_fallback(prompt)

    def _generate_mock_fallback(self, prompt):
        """
        High-fidelity mockup answers for offline test cases and dry runs.
        """
        prompt_lower = prompt.lower()
        if "score" in prompt_lower or "calculate numeric" in prompt_lower:
            return "85"
        elif "missing keywords" in prompt_lower:
            return "Apache Spark, Kafka, Kubernetes, Terraform"
        elif "skill gaps" in prompt_lower or "compare skills" in prompt_lower:
            return "Missing skills: AWS, Snowflake, Docker"
        elif "optimize this resume" in prompt_lower:
            return "Tailored Summary: Experienced Developer with verified skills in Python and SQL."
        elif "cover letter" in prompt_lower:
            return "Dear Hiring Manager,\n\nI am writing to express my interest in this position.\n\nSincerely,\nCandidate"
        return "Generic optimized LLM feedback response."
