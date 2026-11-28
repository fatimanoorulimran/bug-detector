import os
from dotenv import load_dotenv
from crewai import LLM

load_dotenv()


def get_llm() -> LLM:
    model = os.getenv("LLM_MODEL", "groq/PUT-CURRENT-MODEL-NAME")
    return LLM(model=model, temperature=0.2)