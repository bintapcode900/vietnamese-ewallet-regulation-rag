"""Chia văn bản pháp luật đã làm sạch thành các đoạn (chunk) theo Điều, kèm metadata.

Chạy từ thư mục gốc dự án:   python -m ingest.chunking
Đầu vào : data/docs.json  (mô tả từng tài liệu) + các file .clean.txt
Đầu ra  : data/processed/chunks.jsonl

Quy tắc:
- Mỗi Điều là một chunk. Điều quá dài (> MAX_CHARS) được tách theo khoản; mỗi chunk con
  lặp lại dòng tiêu đề của Điều để giữ ngữ cảnh.
- Các dòng Chương / Mục được ghi vào metadata, không lẫn vào nội dung Điều.
- Gắn nhãn hiệu lực: văn bản chưa có hiệu lực, Điều sắp bị sửa đổi, khoản đã bãi bỏ.
"""
import json
import re
from pathlib import Path

DIEU = re.compile(r"(?m)^Điều (\d+[a-z]?)\.\s*(.*)$")
HEAD = re.compile(r"(?m)^((?:Chương [IVXL]+|Mục \d+)\b.*)$")
KHOAN = re.compile(r"(?m)^(?=\d{1,2}\. )")
KHOAN_NO = re.compile(r"(?m)^(\d{1,2})\. ")
# MAX_CHARS = 3500          # ~1000-1200 token tiếng Việt; chỉnh theo max_seq_length của embedding
import os
MAX_CHARS = int(os.getenv("MAX_CHARS", "3500"))

def _note(doc, dieu):
    notes = []
    if doc.get("status") == "not_yet_in_force":
        notes.append(f"Văn bản này CHƯA có hiệu lực (hiệu lực từ {doc['effective_from']}).")
    pa = doc.get("pending_amendment")
    if pa and dieu in pa.get("articles", []):
        notes.append(f"Điều này sẽ được sửa đổi bởi {pa['by']} từ {pa['effective_from']}; "
                     f"hiện vẫn áp dụng nội dung trong tài liệu.")
    return " ".join(notes)


def _split_by_khoan(body, header, max_chars):
    if len(body) <= max_chars:
        return [body]
    parts = [p for p in KHOAN.split(body) if p.strip()]
    chunks, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) > max_chars:
            chunks.append(cur.strip())
            cur = header + "\n" + p
        else:
            cur = (cur + "\n" + p) if cur else p
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


def chunk_legal(text, doc, max_chars=MAX_CHARS):
    short = doc.get("short", doc["doc_id"])
    # các mốc cấu trúc: đầu mỗi Điều và đầu mỗi dòng Chương/Mục
    marks = sorted([(m.start(), "dieu", m) for m in DIEU.finditer(text)] +
                   [(m.start(), "head", m) for m in HEAD.finditer(text)], key=lambda x: x[0])
    chuong = muc = ""
    out = []
    for i, (pos, kind, m) in enumerate(marks):
        if kind == "head":
            line = m.group(1).strip()
            if line.startswith("Chương"):
                chuong, muc = line, ""
            else:
                muc = line
            continue
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        body = text[pos:end].strip()
        dieu, title = m.group(1), m.group(2).strip()
        header = body.splitlines()[0]
        for piece in _split_by_khoan(body, header, max_chars):
            nums = [int(n) for n in KHOAN_NO.findall(piece)]
            out.append({
                "text": f"[{short}]\n{piece}",
                "metadata": {
                    "doc_id": doc["doc_id"], "doc_title": doc["title"], "doc_type": doc["doc_type"],
                    "status": doc["status"], "effective_from": doc["effective_from"],
                    "source_url": doc.get("source_url", ""),
                    "dieu": dieu, "dieu_title": title, "chuong": chuong, "muc": muc,
                    "khoan": f"{min(nums)}-{max(nums)}" if nums else "",
                    "has_repealed_clause": "(được bãi bỏ)" in piece,
                    "note": _note(doc, dieu),
                },
            })
    return out


def chunk_news(text, doc, max_chars=MAX_CHARS):
    paras = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) > max_chars:
            chunks.append(cur); cur = p
        else:
            cur = (cur + "\n" + p) if cur else p
    if cur:
        chunks.append(cur)
    short = doc.get("short", doc["doc_id"])
    return [{
        "text": f"[{short}]\n{c}",
        "metadata": {
            "doc_id": doc["doc_id"], "doc_title": doc["title"], "doc_type": doc["doc_type"],
            "status": doc["status"], "effective_from": doc["effective_from"],
            "source_url": doc.get("source_url", ""), "dieu": "tin", "dieu_title": "", "chuong": "",
            "muc": "", "khoan": "", "has_repealed_clause": False, "note": _note(doc, "tin"),
        },
    } for c in chunks]


def main(docs_path="data/docs.json", out_path="data/processed/chunks.jsonl"):
    docs = json.loads(Path(docs_path).read_text(encoding="utf-8"))
    rows = []
    for d in docs:
        p = Path(d["clean_file"])
        if not p.exists():
            print(f"BỎ QUA {d['doc_id']}: không thấy {p}")
            continue
        text = p.read_text(encoding="utf-8")
        ch = chunk_news(text, d) if d["doc_type"] == "news_summary" else chunk_legal(text, d)
        lens = [len(c["text"]) for c in ch]
        print(f"{d['doc_id']}: {len(ch)} chunk | dài {min(lens)}-{max(lens)} ký tự | "
              f"{sum(l > MAX_CHARS for l in lens)} chunk vượt {MAX_CHARS}")
        rows += ch
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Tổng {len(rows)} chunk -> {out_path}")


if __name__ == "__main__":
    main()
