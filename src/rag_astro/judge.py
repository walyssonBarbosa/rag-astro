import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
from rag_astro.config import JUDGE_MODEL

load_dotenv()
llm = anthropic.Anthropic()
RUBRIC_VERSION = "v1"

class Verdict(BaseModel):
    unsupported_claims: list[str]   # evidence first
    grounded: bool                  # then the verdict
    refused: bool

RUBRIC = """You grade answers from a RAG system.
List every factual claim in ANSWER that SOURCES do not support (unsupported_claims).
grounded = true only if that list is empty.
refused = true if the answer says it does not know."""

def judge(sources: str, answer: str) -> Verdict:
    resp = llm.messages.parse(
        model=JUDGE_MODEL, max_tokens=600, system=RUBRIC,
        messages=[{"role": "user", "content": f"SOURCES:\n{sources}\n\nANSWER:\n{answer}"}],
        output_format=Verdict)
    return resp.parsed_output

if __name__ == "__main__":
    sources = "[1] (2612.00001v1) Example\nRam pressure removes cold gas from satellites in clusters."
    print(judge(sources, "Ram pressure strips cold gas from satellite galaxies [1]."))
    print(judge(sources, "Ram pressure strips gas, and AGN feedback is the main cause [1]."))
