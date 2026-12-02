"""Agent 2 - Job Description Analyzer: extracts what the employer is looking for."""

from agents.base_agent import BaseAgent, as_list, as_str

OUTPUT_SCHEMA = """{
  "job_title": "string",
  "company": "string",
  "hiring_manager": "string - name if mentioned, else empty",
  "seniority": "string - e.g. Intern, Junior, Mid, Senior, Lead",
  "min_years_experience": "number or null",
  "required_skills": ["string - must-have skills"],
  "preferred_skills": ["string - nice-to-have skills"],
  "responsibilities": ["string"],
  "education_requirements": ["string"],
  "ats_keywords": ["string - 10 to 20 important keywords an ATS would scan for"],
  "company_values": ["string - culture or values mentioned"]
}"""


class JDAnalyzerAgent(BaseAgent):
    name = "JD Analyzer"
    description = "Extracts required skills, keywords and expectations from the job description."
    system_instruction = """
You are the Job Description Analyzer Agent in a multi-agent career assistant.
Your only job is to analyze a job posting and list exactly what the employer wants.
Separate must-have requirements from nice-to-have ones. Keep each item short (1-6 words for skills).
"""

    def build_prompt(self, job_text: str) -> str:
        return f"""Analyze the job description below.

Return JSON with exactly this structure:
{OUTPUT_SCHEMA}

<job_description>
{job_text}
</job_description>"""

    def postprocess(self, output: dict) -> dict:
        for key in ("job_title", "company", "hiring_manager", "seniority"):
            output[key] = as_str(output.get(key))
        for key in (
            "required_skills",
            "preferred_skills",
            "responsibilities",
            "education_requirements",
            "ats_keywords",
            "company_values",
        ):
            output[key] = as_list(output.get(key))
        return output
