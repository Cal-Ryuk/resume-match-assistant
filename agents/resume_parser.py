"""Agent 1 - Resume Parser: turns raw resume text into a structured profile."""

from agents.base_agent import BaseAgent, as_list, as_str

OUTPUT_SCHEMA = """{
  "name": "string",
  "contact": {"email": "string", "phone": "string", "location": "string", "links": ["string"]},
  "headline": "string - current title or professional headline",
  "summary": "string - 2-3 sentence factual summary of the candidate",
  "total_years_experience": "number or null",
  "skills": {
    "technical": ["string"],
    "tools": ["string"],
    "soft": ["string"]
  },
  "experience": [
    {"title": "string", "company": "string", "duration": "string", "highlights": ["string"]}
  ],
  "education": [{"degree": "string", "institution": "string", "year": "string"}],
  "certifications": ["string"],
  "projects": [{"name": "string", "description": "string"}]
}"""


class ResumeParserAgent(BaseAgent):
    name = "Resume Parser"
    description = "Extracts skills, experience, education and projects from the resume."
    system_instruction = """
You are the Resume Parser Agent in a multi-agent career assistant.
Your only job is to extract structured, factual information from a resume.
Copy facts exactly as written. If something is missing, use "" , [] or null.
"""

    def build_prompt(self, resume_text: str) -> str:
        return f"""Extract the candidate's information from the resume below.

Return JSON with exactly this structure:
{OUTPUT_SCHEMA}

<resume>
{resume_text}
</resume>"""

    def postprocess(self, output: dict) -> dict:
        skills = output.get("skills") or {}
        output["name"] = as_str(output.get("name"))
        output["headline"] = as_str(output.get("headline"))
        output["summary"] = as_str(output.get("summary"))
        output["contact"] = output.get("contact") or {}
        output["skills"] = {
            "technical": as_list(skills.get("technical")),
            "tools": as_list(skills.get("tools")),
            "soft": as_list(skills.get("soft")),
        }
        for key in ("experience", "education", "certifications", "projects"):
            output[key] = as_list(output.get(key))
        return output
