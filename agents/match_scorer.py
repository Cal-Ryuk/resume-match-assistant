"""Agent 3 - Match Scorer: compares the candidate profile with the job profile.

The model scores each category; the overall score is then computed in Python
with fixed weights, so the final number is consistent and explainable.
"""

import json

from agents.base_agent import BaseAgent, as_list, as_str

# Category weights for the overall score (must sum to 1.0).
SCORE_WEIGHTS = {
    "skills": 0.40,
    "experience": 0.30,
    "education": 0.15,
    "keywords": 0.15,
}

OUTPUT_SCHEMA = """{
  "score_breakdown": {
    "skills": "integer 0-100 - how well the candidate's skills cover the required + preferred skills",
    "experience": "integer 0-100 - relevance and years of experience vs. the role",
    "education": "integer 0-100 - fit with education requirements (100 if none are required)",
    "keywords": "integer 0-100 - share of ATS keywords present in the resume"
  },
  "matched_skills": ["string - job skills the candidate clearly has"],
  "partial_matches": ["string - job skills the candidate has something close to, e.g. 'AWS (has GCP)'"],
  "missing_skills": ["string - required/preferred skills not found in the resume"],
  "missing_keywords": ["string - ATS keywords not in the resume"],
  "strengths": ["string - 3 to 5 reasons this candidate fits"],
  "gaps": ["string - 3 to 5 main weaknesses for this role"],
  "recommendations": ["string - 3 to 6 concrete actions to improve the application"],
  "summary": "string - 2-3 sentence honest assessment"
}"""


def verdict_for(score: int) -> str:
    if score >= 80:
        return "Strong match"
    if score >= 60:
        return "Good match"
    if score >= 40:
        return "Moderate match"
    return "Low match"


def _clamp(value) -> int:
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return 0


class MatchScorerAgent(BaseAgent):
    name = "Match Scorer"
    description = "Scores the fit, lists matched / missing skills and gives recommendations."
    system_instruction = """
You are the Match Scorer Agent in a multi-agent career assistant, acting like an
experienced technical recruiter and ATS system. Compare a candidate profile with a
job profile and score the fit honestly and strictly - do not inflate scores.
Count a skill as matched only if the candidate profile clearly shows it.
"""

    def build_prompt(self, resume_profile: dict, job_profile: dict) -> str:
        return f"""Compare the candidate with the job.

CANDIDATE PROFILE (from the Resume Parser Agent):
{json.dumps(resume_profile, indent=2)}

JOB PROFILE (from the JD Analyzer Agent):
{json.dumps(job_profile, indent=2)}

Return JSON with exactly this structure:
{OUTPUT_SCHEMA}"""

    def postprocess(self, output: dict) -> dict:
        breakdown = output.get("score_breakdown") or {}
        output["score_breakdown"] = {k: _clamp(breakdown.get(k)) for k in SCORE_WEIGHTS}
        overall = sum(output["score_breakdown"][k] * w for k, w in SCORE_WEIGHTS.items())
        output["overall_score"] = int(round(overall))
        output["verdict"] = verdict_for(output["overall_score"])
        output["summary"] = as_str(output.get("summary"))
        for key in (
            "matched_skills",
            "partial_matches",
            "missing_skills",
            "missing_keywords",
            "strengths",
            "gaps",
            "recommendations",
        ):
            output[key] = as_list(output.get(key))
        return output
