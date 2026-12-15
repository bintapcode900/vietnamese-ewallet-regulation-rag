import json
from pathlib import Path
from eval.run_eval import rank_of
from rag.chain import load_store

store = load_store()
qs = [json.loads(l) for l in Path("eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
ranks = []
for q in qs:
    if q.get("gold"):
        ranks.append(rank_of(store.similarity_search_with_score(q["q"], k=10), q["gold"]))
n = len(ranks)
hit = lambda k: sum(1 for r in ranks if r and r <= k) / n
mrr = sum(1 / r for r in ranks if r) / n
print(f"n={n}  hit@1={hit(1):.2f}  hit@3={hit(3):.2f}  hit@5={hit(5):.2f}  MRR={mrr:.3f}")