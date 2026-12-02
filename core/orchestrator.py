"""Orchestrator: coordinates the five agents in a 3-stage pipeline.

    Stage 1 (parallel):   Resume Parser  +  JD Analyzer
    Stage 2:              Match Scorer        (needs both Stage 1 outputs)
    Stage 3 (parallel):   Resume Optimizer  +  Cover Letter Writer
                                              (need Stage 1 + Stage 2 outputs)

Independent agents run at the same time in threads, so the whole pipeline
takes roughly 3 model calls' worth of time instead of 5.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

from agents import (
    CoverLetterWriterAgent,
    JDAnalyzerAgent,
    MatchScorerAgent,
    ResumeOptimizerAgent,
    ResumeParserAgent,
)
from core.llm_client import GeminiClient

# Callback signature: on_progress(step_number, total_steps, message)
ProgressCallback = Callable[[int, int, str], None]


@dataclass
class PipelineResult:
    resume_profile: dict
    job_profile: dict
    match_report: dict
    optimized_resume: dict
    cover_letter: dict
    timings: dict = field(default_factory=dict)  # agent name -> seconds


def _timed(func, **kwargs):
    start = time.perf_counter()
    result = func(**kwargs)
    return result, round(time.perf_counter() - start, 1)


class Orchestrator:
    TOTAL_STAGES = 3

    def __init__(self, llm: GeminiClient):
        self.resume_parser = ResumeParserAgent(llm)
        self.jd_analyzer = JDAnalyzerAgent(llm)
        self.match_scorer = MatchScorerAgent(llm)
        self.resume_optimizer = ResumeOptimizerAgent(llm)
        self.cover_letter_writer = CoverLetterWriterAgent(llm)

    @property
    def agents(self):
        return [
            self.resume_parser,
            self.jd_analyzer,
            self.match_scorer,
            self.resume_optimizer,
            self.cover_letter_writer,
        ]

    def run(
        self,
        resume_text: str,
        job_text: str,
        tone: str = "Professional",
        candidate_notes: str = "",
        on_progress: ProgressCallback | None = None,
    ) -> PipelineResult:
        notify = on_progress or (lambda *_: None)
        timings: dict[str, float] = {}

        with ThreadPoolExecutor(max_workers=2) as pool:
            # ---- Stage 1: understand both documents (parallel) -------------
            notify(1, self.TOTAL_STAGES, "🔎 Resume Parser + 📋 JD Analyzer are reading the documents...")
            f_resume = pool.submit(_timed, self.resume_parser.run, resume_text=resume_text)
            f_job = pool.submit(_timed, self.jd_analyzer.run, job_text=job_text)
            resume_profile, timings[self.resume_parser.name] = f_resume.result()
            job_profile, timings[self.jd_analyzer.name] = f_job.result()

            # ---- Stage 2: compare -----------------------------------------
            notify(2, self.TOTAL_STAGES, "📊 Match Scorer is comparing your profile with the job...")
            match_report, timings[self.match_scorer.name] = _timed(
                self.match_scorer.run,
                resume_profile=resume_profile,
                job_profile=job_profile,
            )

            # ---- Stage 3: generate documents (parallel) --------------------
            notify(3, self.TOTAL_STAGES, "✍️ Resume Optimizer + ✉️ Cover Letter Writer are drafting...")
            f_optimized = pool.submit(
                _timed,
                self.resume_optimizer.run,
                resume_text=resume_text,
                resume_profile=resume_profile,
                job_profile=job_profile,
                match_report=match_report,
            )
            f_letter = pool.submit(
                _timed,
                self.cover_letter_writer.run,
                resume_profile=resume_profile,
                job_profile=job_profile,
                match_report=match_report,
                tone=tone,
                candidate_notes=candidate_notes,
            )
            optimized_resume, timings[self.resume_optimizer.name] = f_optimized.result()
            cover_letter, timings[self.cover_letter_writer.name] = f_letter.result()

        return PipelineResult(
            resume_profile=resume_profile,
            job_profile=job_profile,
            match_report=match_report,
            optimized_resume=optimized_resume,
            cover_letter=cover_letter,
            timings=timings,
        )
