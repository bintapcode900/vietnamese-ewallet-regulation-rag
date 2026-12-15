#!/usr/bin/env python3
"""Làm sạch văn bản pháp luật đã trích từ PDF (hoặc file .txt dán tay).

Chạy từ thư mục gốc dự án:
    python ingest/clean_text.py TT40-2024_VBHN76
    python ingest/clean_text.py ND52-2024

Đầu vào  : data/processed/<stem>.pages.json   (do extract_text.py tạo)
           hoặc data/raw/<stem>.txt           (dán tay, coi như 1 trang)
Đầu ra   : data/processed/<stem>.clean.txt        văn bản sạch (bắt đầu từ "Chương I")
           data/processed/<stem>.preamble.txt     phần đầu bị cắt (căn cứ ban hành...)
           data/processed/<stem>.footnotes.json   chú thích cuối trang (dùng làm metadata hiệu lực)

Script xử lý ba loại "rác" thường gặp trong bản hợp nhất văn bản pháp luật:
  1. Số trang đứng riêng một dòng.
  2. Chú thích cuối trang (tách riêng, không xóa mất thông tin).
  3. Số chú thích dính vào chữ chính, ví dụ "a)3 Quy định", "2.12 Tổ chức",
     "Giấy phép39", hoặc nhãn "4." / "b)" tách khỏi nội dung ở dòng kế tiếp.
Số chú thích chỉ bị gỡ khi trùng với chú thích CÓ THẬT trên cùng trang, để không
xóa nhầm số liệu thật trong văn bản.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

PAGE_NO = re.compile(r"^\s*\d{1,3}\s*$")
FN_START = re.compile(
    r"^\s*(\d{1,3})\s+(Điểm này|Khoản này|Điều này|Mục này|Chương này|Thông tư số|Nghị định số)\b"
)
LABEL_ONLY = re.compile(r"^\s*(\d{1,2}[a-z]?\.|[a-zđ]\)|\([ivx]+\))\s*$")
LEAD_MARK = re.compile(r"^(\d{1,2}[a-z]?\.|[a-zđ]\)|\([ivx]+\))(\d{1,3})\s*")
TAIL_NUM = re.compile(r"(\d{1,3}(?:,\d{1,3})*)(?=[\s.,;:)]|$)")
CHUONG_I = re.compile(r"^\s*Chương\s+I\b", re.IGNORECASE)
DIEU = re.compile(r"(?m)^Điều (\d+[a-z]?)\.")

STATS = Counter()


def normalize(text):
    """Chuẩn hóa Unicode về NFC và bỏ ký tự vô hình (PDF hay trả về dấu tổ hợp)."""
    text = unicodedata.normalize("NFC", text)
    return text.replace("\u00a0", " ").replace("\u200b", "")


def load_pages(stem, base, raw):
    pj = Path(base, f"{stem}.pages.json")
    if pj.exists():
        pages = json.loads(pj.read_text(encoding="utf-8"))
    else:
        tx = Path(raw, f"{stem}.txt")
        if not tx.exists():
            sys.exit(f"Không thấy {pj} hoặc {tx}. Chạy extract_text.py trước, "
                     f"hoặc đặt file .txt vào {raw}/.")
        pages = [{"page": 1, "text": tx.read_text(encoding="utf-8")}]
    for p in pages:
        p["text"] = normalize(p["text"])
    return pages


def find_start(pages):
    """Vị trí (trang, dòng) của dòng 'Chương I' đầu tiên, hoặc None."""
    for pi, p in enumerate(pages):
        for li, ln in enumerate(p["text"].splitlines()):
            if CHUONG_I.match(ln):
                return pi, li
    return None


def split_page(lines):
    """Tách thân văn bản và chú thích cuối trang; bỏ số trang đứng riêng."""
    body, notes, in_notes = [], [], False
    for ln in lines:
        if PAGE_NO.match(ln):
            STATS["số trang bỏ"] += 1
            continue
        if FN_START.match(ln):
            in_notes = True  # từ dòng này đến hết trang là chú thích
        (notes if in_notes else body).append(ln)
    return body, notes


def parse_notes(lines):
    """Gom các dòng chú thích thành {số: nội dung}."""
    notes, cur = {}, None
    for ln in lines:
        m = FN_START.match(ln)
        if m:
            cur = int(m.group(1))
            notes[cur] = ln.strip()[len(m.group(1)):].strip()
        elif cur is not None and ln.strip():
            notes[cur] += " " + ln.strip()
    return notes


def merge_labels(lines, valid):
    """Nối nhãn đứng một mình ('4.', 'b)') với dòng sau nếu dòng sau mở đầu bằng số chú thích."""
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if LABEL_ONLY.match(ln) and i + 1 < len(lines):
            m = re.match(r"^\s*(\d{1,3})\s+(\S.*)$", lines[i + 1])
            if m and int(m.group(1)) in valid:
                out.append(ln.strip() + " " + m.group(2))
                i += 2
                continue
        out.append(ln)
        i += 1
    return out


def strip_lead(ln, valid):
    """'2.12 Tổ chức' -> '2. Tổ chức'; 'a)3 Quy định' -> 'a) Quy định'."""
    m = LEAD_MARK.match(ln)
    if m and int(m.group(2)) in valid:
        rest = ln[m.end():]
        if rest and (rest[0].isupper() or rest[0] == "("):
            STATS["số chú thích đầu dòng gỡ"] += 1
            return m.group(1) + " " + rest
    return ln


def strip_tail(ln, valid):
    """'Giấy phép39' -> 'Giấy phép'. Chỉ gỡ số đứng ngay sau CHỮ THƯỜNG và là chú thích có thật."""

    def repl(m):
        nums = [int(x) for x in m.group(1).split(",")]
        prev = m.string[m.start() - 1] if m.start() > 0 else " "
        if prev.islower() and all(n in valid for n in nums):
            STATS["số chú thích cuối câu gỡ"] += 1
            return ""
        return m.group(0)

    return TAIL_NUM.sub(repl, ln)


def check_dieu(text):
    nums = DIEU.findall(text)
    if not nums:
        return "Không tìm thấy dòng 'Điều N.' nào."
    base = [int(re.match(r"\d+", n).group()) for n in nums]
    gaps = sorted(set(range(base[0], base[-1] + 1)) - set(base))
    dups = sorted({n for n in nums if nums.count(n) > 1})
    return (f"{len(nums)} Điều, từ Điều {nums[0]} đến Điều {nums[-1]} | "
            f"số bị thiếu: {gaps or 'không'} | số bị lặp: {dups or 'không'}")


def clean(stem, base="data/processed", raw="data/raw"):
    pages = load_pages(stem, base, raw)
    start = find_start(pages)
    if start is None:
        print("CẢNH BÁO: không thấy dòng 'Chương I'; giữ toàn bộ văn bản. "
              "Hãy mở file ra kiểm tra phần đầu.")
        start = (0, 0)
    sp, sl = start

    preamble, kept, notes_all = [], [], {}
    for pi, p in enumerate(pages):
        lines = p["text"].splitlines()
        if pi < sp:
            preamble += lines
            continue
        if pi == sp:
            preamble += lines[:sl]
            lines = lines[sl:]
        body, note_lines = split_page(lines)
        notes = parse_notes(note_lines)
        notes_all.update(notes)
        valid = set(notes)  # chỉ gỡ số trùng với chú thích có thật trên trang này
        for ln in merge_labels(body, valid):
            ln = strip_tail(strip_lead(ln.rstrip(), valid), valid)
            kept.append(re.sub(r"[ \t]+", " ", ln).strip())

    text = "\n".join(kept)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"

    out = Path(base)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stem}.clean.txt").write_text(text, encoding="utf-8")
    (out / f"{stem}.preamble.txt").write_text("\n".join(preamble), encoding="utf-8")
    (out / f"{stem}.footnotes.json").write_text(
        json.dumps({str(k): v for k, v in sorted(notes_all.items())},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )

    print(f"{stem}: {len(kept)} dòng sạch | {len(notes_all)} chú thích đã tách")
    for k, v in STATS.items():
        print(f"  - {k}: {v}")
    print("  - " + check_dieu(text))
    left = len(re.findall(r"có hiệu lực kể từ ngày", text))
    print(f"  - dòng còn chứa 'có hiệu lực kể từ ngày': {left} (nên gần 0; nếu cao là còn sót chú thích)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Cách dùng: python ingest/clean_text.py <tên-file-không-đuôi>")
    clean(sys.argv[1])