import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
from rag_astro.config import JUDGE_MODEL

load_dotenv()
llm = anthropic.Anthropic()
RUBRIC_VERSION = "v3"

class Verdict(BaseModel):
    unsupported_claims: list[str]   # evidence first
    grounded: bool                  # then the verdict
    refused: bool

RUBRIC = """You grade answers from a RAG system.
Grade only claims about the subject matter: what is true of the objects, methods and results.
Ignore statements about the sources themselves (what they say, omit, hedge or cut off) and
the answer's own caveats about how certain it is.
List every subject-matter claim in ANSWER that SOURCES do not support (unsupported_claims).
- Supported: it restates the sources, or follows from them by arithmetic or plain logic.
- Unsupported: a fact, number, name, cause or conclusion the sources do not state, or the
  completion of a sentence a source cuts off.
grounded = true only if that list is empty.
refused = true if the answer says the sources do not contain the answer, even when it
goes on to describe what the sources do contain."""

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
