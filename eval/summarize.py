import csv
from collections import Counter, defaultdict

rows = list(csv.DictReader(open("eval/results.csv", encoding="utf-8-sig")))
missing = [r["id"] for r in rows if not r["label"].strip()]
if missing:
    print("CHƯA gán nhãn các câu:", missing)

ans = [r for r in rows if r["gold"] != "null"]
oos = [r for r in rows if r["gold"] == "null"]
c = Counter(r["label"].strip() for r in ans)
n = len(ans)
print(f"Câu có đáp án: {n}")
print(f"  đúng hoàn toàn : {c['dung']}/{n} = {c['dung']/n:.0%}")
print(f"  đúng + một phần: {(c['dung'] + c['dung_mot_phan'])}/{n} = {(c['dung'] + c['dung_mot_phan'])/n:.0%}")
print(f"  từ chối sai    : {c['tu_choi_sai']}/{n}")
print(f"  sai            : {c['sai']}/{n}")
co = Counter(r["label"].strip() for r in oos)
print(f"Ngoài phạm vi: từ chối đúng {co['tu_choi_dung']}/{len(oos)}, trả lời sai {co['sai']}/{len(oos)}")
by = defaultdict(Counter)
for r in ans:
    by[r["group"]][r["label"].strip()] += 1
for g, v in by.items():
    print("  ", g, dict(v))
print("Nguyên nhân lỗi:", dict(Counter(r["error_cause"].strip() for r in rows if r["error_cause"].strip())))