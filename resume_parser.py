import pdfplumber
import json
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL

client = Groq(api_key=GROQ_API_KEY)


def extract_resume_text(pdf_path):
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text
    except Exception as e:
        return f"Error reading PDF: {str(e)}"


def parse_resume_profile(resume_text):
    # send raw resume text to LLM and ask it to extract structured info
    prompt = f"""Extract structured information from this resume. Return only valid JSON, no explanation.

Resume:
{resume_text[:3000]}

JSON format (fill what's present, leave empty if not found):
{{
    "name": "",
    "skills": [],
    "programming_languages": [],
    "frameworks": [],
    "tools": [],
    "databases": [],
    "experience_years": 0,
    "education": "",
    "recent_job_title": "",
    "projects": [],
    "domain": ""
}}"""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=700
        )
        content = resp.choices[0].message.content
        # grab JSON part only in case model adds extra text
        start = content.find("{")
        end = content.rfind("}") + 1
        return json.loads(content[start:end])
    except Exception:
        return {
            "name": "", "skills": [], "programming_languages": [],
            "frameworks": [], "tools": [], "databases": [],
            "experience_years": 0, "education": "",
            "recent_job_title": "", "projects": [], "domain": ""
        }
