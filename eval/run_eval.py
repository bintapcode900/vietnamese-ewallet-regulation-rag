"""Đánh giá RAG: (1) độ chính xác truy xuất hit@k / MRR, (2) điểm truy xuất để chọn ngưỡng từ chối,
(3) xuất kết quả trả lời ra CSV để bạn gán nhãn tay và phân tích lỗi.

Chạy:  python -m eval.run_eval
Đầu vào : eval/questions.jsonl
Đầu ra  : eval/results.csv  (cột label, error_cause để trống cho bạn điền)
"""
import csv
import json
import os
import time
from collections import defaultdict
from pathlib import Path

from rag.chain import build_chain, get_llm, load_store


def rank_of(pairs, gold):
    for i, (doc, _) in enumerate(pairs, 1):
        for g in gold:
            if doc.metadata["doc_id"] == g["doc"] and str(doc.metadata["dieu"]) == str(g["dieu"]):
                return i
    return None


def main(store=None, llm=None, q_path="eval/questions.jsonl", out_path="eval/results.csv", sleep=None):
    store = store or load_store()
    llm = llm or get_llm()
    sleep = float(os.getenv("EVAL_SLEEP", "4")) if sleep is None else sleep   # tránh vượt hạn mức API
    chain = build_chain(store, llm)
    qs = [json.loads(l) for l in Path(q_path).read_text(encoding="utf-8").splitlines() if l.strip()]

    rows, ranks, by_group_scores = [], [], defaultdict(list)
    for q in qs:
        pairs = store.similarity_search_with_score(q["q"], k=10)
        top = float(pairs[0][1]) if pairs else 0.0
        by_group_scores[q["group"]].append(top)
        rk = rank_of(pairs, q["gold"]) if q.get("gold") else None
        if q.get("gold"):
            ranks.append(rk)
        try:
            out = chain.invoke({"question": q["q"]})
            ans = out["answer"]
        except Exception as e:                                  # lỗi API: ghi lại, không dừng cả bộ test
            ans = f"[LỖI] {type(e).__name__}: {e}"
        rows.append({"id": q["id"], "group": q["group"], "question": q["q"],
                     "gold": json.dumps(q.get("gold"), ensure_ascii=False),
                     "expect": q.get("expect", ""), "rank": rk, "top_score": round(top, 3),
                     "top_hits": " | ".join(f"{d.metadata['doc_id']} Đ{d.metadata['dieu']}" for d, _ in pairs[:3]),
                     "answer": ans, "label": "", "error_cause": ""})
        time.sleep(sleep)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    n = len(ranks)
    if n:
        hit = lambda k: sum(1 for r in ranks if r and r <= k) / n
        mrr = sum(1 / r for r in ranks if r) / n
        print(f"Truy xuất ({n} câu có đáp án): hit@1={hit(1):.2f}  hit@3={hit(3):.2f}  hit@5={hit(5):.2f}  MRR={mrr:.3f}")
    print("Điểm truy xuất cao nhất trung bình theo nhóm (dùng để chọn RETRIEVE_THRESHOLD):")
    for g, v in sorted(by_group_scores.items()):
        print(f"  {g:14s} n={len(v):2d}  min={min(v):.3f}  avg={sum(v)/len(v):.3f}  max={max(v):.3f}")
    print(f"Đã ghi {out_path}. Hãy mở file, điền cột label (dung/sai/tu_choi_dung/tu_choi_sai) và error_cause.")


if __name__ == "__main__":
    main()
