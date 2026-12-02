"""Agent 5 - Cover Letter Writer: drafts a tailored cover letter."""

import json

from agents.base_agent import BaseAgent, as_str

OUTPUT_SCHEMA = """{
  "subject_line": "string - email subject line for the application",
  "cover_letter": "string - the full cover letter as plain text, paragraphs separated by a blank line"
}"""


class CoverLetterWriterAgent(BaseAgent):
    name = "Cover Letter Writer"
    description = "Drafts a tailored cover letter in the chosen tone."
    system_instruction = """
You are the Cover Letter Writer Agent in a multi-agent career assistant.
Write a compelling, specific cover letter (250-380 words, 4 paragraphs):
1. Opening: the role, the company, and a strong hook.
2-3. Body: connect 2-3 of the candidate's REAL achievements to the job's key requirements.
4. Closing: enthusiasm, availability, and a call to action.
Rules:
- Address the hiring manager by name if known, otherwise "Dear Hiring Manager,".
- Sign off with the candidate's real name.
- Only use facts from the candidate profile. Do not claim skills the candidate lacks.
- Avoid clichés like "I am writing to express my interest". Plain text, no Markdown.
"""

    def build_prompt(
        self,
        resume_profile: dict,
        job_profile: dict,
        match_report: dict,
        tone: str = "Professional",
        candidate_notes: str = "",
    ) -> str:
        highlights = {
            "matched_skills": match_report.get("matched_skills", []),
            "strengths": match_report.get("strengths", []),
        }
        notes_block = (
            f"\nEXTRA NOTES FROM THE CANDIDATE (use them if relevant):\n<notes>\n{candidate_notes}\n</notes>\n"
            if candidate_notes.strip()
            else ""
        )
        return f"""Write a cover letter in a {tone.lower()} tone.

CANDIDATE PROFILE (from the Resume Parser Agent):
{json.dumps(resume_profile, indent=2)}

TARGET JOB (from the JD Analyzer Agent):
{json.dumps(job_profile, indent=2)}

CANDIDATE STRENGTHS FOR THIS JOB (from the Match Scorer Agent):
{json.dumps(highlights, indent=2)}
{notes_block}
Return JSON with exactly this structure:
{OUTPUT_SCHEMA}"""

    def postprocess(self, output: dict) -> dict:
        output["subject_line"] = as_str(output.get("subject_line"))
        output["cover_letter"] = as_str(output.get("cover_letter")).replace("\\n", "\n")
        return output
