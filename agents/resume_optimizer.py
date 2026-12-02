"""Agent 4 - Resume Optimizer: rewrites the resume to target the job, truthfully."""

import json

from agents.base_agent import BaseAgent, as_list, as_str

OUTPUT_SCHEMA = """{
  "optimized_resume": "string - the full improved resume in Markdown (# Name, ## Section headings, - bullet points)",
  "changes_made": ["string - each important change and why it helps"],
  "keywords_added": ["string - job keywords woven in that the candidate genuinely has"],
  "suggestions_for_candidate": ["string - things the candidate could add IF true, or learn, e.g. 'Add a project using Docker if you have one'"]
}"""


class ResumeOptimizerAgent(BaseAgent):
    name = "Resume Optimizer"
    description = "Rewrites the resume to target the job using only true information."
    system_instruction = """
You are the Resume Optimizer Agent in a multi-agent career assistant, acting like a
professional resume writer who knows how ATS systems work.

Rewrite the resume so it targets the specific job:
- Write a tailored professional summary at the top.
- Reorder skills and sections so the most relevant ones come first.
- Rewrite bullet points with strong action verbs and the job's terminology.
- Keep every existing metric/number; do not invent new ones. You may use placeholders
  like [X%] where a metric would help, so the candidate can fill in the real value.
- Use the job's keywords ONLY where the original resume supports them.
- NEVER add skills, tools, jobs, degrees or achievements that are not in the original
  resume. Put such ideas in "suggestions_for_candidate" instead.
- Keep the candidate's real name, contact details, employers, titles and dates.
"""

    def build_prompt(
        self,
        resume_text: str,
        resume_profile: dict,
        job_profile: dict,
        match_report: dict,
    ) -> str:
        focus = {
            "missing_keywords": match_report.get("missing_keywords", []),
            "partial_matches": match_report.get("partial_matches", []),
            "gaps": match_report.get("gaps", []),
            "recommendations": match_report.get("recommendations", []),
        }
        return f"""Optimize the resume for the target job.

TARGET JOB (from the JD Analyzer Agent):
{json.dumps(job_profile, indent=2)}

MATCH FINDINGS (from the Match Scorer Agent):
{json.dumps(focus, indent=2)}

STRUCTURED CANDIDATE PROFILE (from the Resume Parser Agent):
{json.dumps(resume_profile, indent=2)}

ORIGINAL RESUME (the source of truth for all facts):
<resume>
{resume_text}
</resume>

Return JSON with exactly this structure:
{OUTPUT_SCHEMA}"""

    def postprocess(self, output: dict) -> dict:
        output["optimized_resume"] = as_str(output.get("optimized_resume"))
        for key in ("changes_made", "keywords_added", "suggestions_for_candidate"):
            output[key] = as_list(output.get(key))
        return output
