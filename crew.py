import os
import re

from crewai import Crew, Process
from config import get_llm
from schemas import AnalysisReport, ExplanationReport

if os.getenv("USE_STUBS") == "1":
    from agents.stub_agents import (
        build_stub_analyzer as build_analyzer,
        build_stub_task as build_analysis_task,
        build_stub_explainer as build_explainer,
        build_stub_explanation_task as build_explanation_task)
else:
    from agents.analyzer import build_analyzer, build_analysis_task
    from agents.explainer import build_explainer, build_explanation_task

os.makedirs("outputs", exist_ok=True)


def parse_model(task_output, model):
    """Turn a task's JSON text into a schemas.py object."""
    if getattr(task_output, "pydantic", None) is not None:
        return task_output.pydantic
    raw = re.sub(r"```(?:json)?", "", task_output.raw).strip()
    start, end = raw.find("{"), raw.rfind("}")
    return model.model_validate_json(raw[start:end + 1])


def build_crew(use_memory: bool = False) -> Crew:
    llm = get_llm()
    analyzer = build_analyzer(llm)
    explainer = build_explainer(llm)
    t1 = build_analysis_task(analyzer)
    t2 = build_explanation_task(explainer, t1)   # t2 gets t1 as context
    return Crew(agents=[analyzer, explainer], tasks=[t1, t2],
                process=Process.sequential, memory=use_memory,
                max_rpm=10, verbose=True,
                output_log_file="outputs/crew_log.txt")


def run_pipeline(source_path: str):
    crew = build_crew()
    result = crew.kickoff(inputs={"source_path": source_path})
    analysis = parse_model(result.tasks_output[0], AnalysisReport)
    explanation = parse_model(result.tasks_output[1], ExplanationReport)
    return analysis, explanation