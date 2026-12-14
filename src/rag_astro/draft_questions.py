import json, random
import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
from rag_astro.config import JUDGE_MODEL

load_dotenv()
llm = anthropic.Anthropic()

class Draft(BaseModel):
    question: str
    reference: str

SYSTEM = """Write one question that an astronomer might ask and that this abstract answers.
Do not reuse the abstract's phrasing: paraphrase, as someone who has not read it would.
The question must make sense on its own (never "this paper" or "the authors").
The question is one sentence of at most 30 words, about the abstract's main result.
reference = the answer in one or two sentences, using only the abstract."""

if __name__ == "__main__":
    papers = json.load(open("data/papers.json"))
    sample = random.Random(0).sample(papers, 80)       # seed 0: the same 80 papers every time
    with open("eval/drafts.jsonl", "w") as out:
        for n, p in enumerate(sample, 1):
            resp = llm.messages.parse(
                model=JUDGE_MODEL, max_tokens=1000, system=SYSTEM,
                messages=[{"role": "user", "content": f"{p['title']}\n\n{p['abstract']}"}],
                output_format=Draft)
            draft = resp.parsed_output
            out.write(json.dumps({"q": draft.question, "relevant": [p["id"]], "answerable": True,
                                  "reference": draft.reference, "title": p["title"]}) + "\n")
            print(n, draft.question)
