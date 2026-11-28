from crewai import Agent, Task
from schemas import AnalysisReport, ExplanationReport


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def build_stub_analyzer(llm):
    return Agent(role="Stub Analyzer", goal="Repeat the given JSON exactly",
                 backstory="You copy JSON without changing it.", llm=llm)


def build_stub_task(agent):
    return Task(description="Return exactly this JSON and nothing else:\n"
                + _read("samples/example_findings.json"),
                expected_output="The same JSON.", agent=agent,
                output_pydantic=AnalysisReport)


def build_stub_explainer(llm):
    return Agent(role="Stub Explainer", goal="Repeat the given JSON exactly",
                 backstory="You copy JSON without changing it.", llm=llm)


def build_stub_explanation_task(agent, analysis_task):
    return Task(description="Return exactly this JSON and nothing else:\n"
                + _read("samples/example_explanations.json"),
                expected_output="The same JSON.", agent=agent,
                context=[analysis_task], output_pydantic=ExplanationReport)