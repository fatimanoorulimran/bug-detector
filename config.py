import os

os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

from crewai import LLM
from dotenv import load_dotenv

load_dotenv()

# Default matches the model on your progress slide.
DEFAULT_MODEL = "groq/openai/gpt-oss-120b"


def get_llm() -> LLM:
    """Build the Groq LLM used by all agents."""

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to the .env file in the project folder."
        )

    model = os.getenv("LLM_MODEL", DEFAULT_MODEL)

    return LLM(
        model=model,
        api_key=api_key,
        temperature=0,   # same code gives (almost) the same answer each run
    )