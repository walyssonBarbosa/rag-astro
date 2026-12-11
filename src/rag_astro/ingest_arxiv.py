import arxiv, json, pathlib

client = arxiv.Client(page_size=100, delay_seconds=3)
search = arxiv.Search(query="cat:astro-ph.GA", max_results=500,
                      sort_by=arxiv.SortCriterion.SubmittedDate)
papers = [{"id": r.get_short_id(), "title": r.title,
           "abstract": r.summary.replace("\n", " "),
           "published": r.published.date().isoformat()}
          for r in client.results(search)]
pathlib.Path("data").mkdir(exist_ok=True)
json.dump(papers, open("data/papers.json", "w"), indent=2)
print(len(papers), "papers")
