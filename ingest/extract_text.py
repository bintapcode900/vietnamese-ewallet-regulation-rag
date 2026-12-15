import json, sys
from pathlib import Path
import pdfplumber

def extract(pdf_path, out_dir="data/processed"):
    pdf_path = Path(pdf_path)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            pages.append({"page": i, "text": page.extract_text() or ""})
    stem = pdf_path.stem
    (out / f"{stem}.pages.json").write_text(
        json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"{stem}.raw.txt").write_text(
        "\n\n".join(f"=== TRANG {p['page']} ===\n{p['text']}" for p in pages),
        encoding="utf-8")
    thin = [p["page"] for p in pages if len(p["text"].strip()) < 50]
    print(f"{stem}: {len(pages)} trang | trang gần như rỗng: {thin}")

if __name__ == "__main__":
    extract(sys.argv[1])