import os
from crewai import Crew, Process
from config import get_llm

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
    analysis = result.tasks_output[0].pydantic       # AnalysisReport
    explanation = result.tasks_output[1].pydantic    # ExplanationReport
    return analysis, explanation