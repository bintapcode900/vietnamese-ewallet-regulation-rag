"""Tạo chỉ mục FAISS bằng LangChain từ data/processed/chunks.jsonl.

Chạy từ thư mục gốc dự án:   python -m ingest.build_index
Đầu ra: index/faiss_lc/  (index.faiss + index.pkl)
"""
import json
import os
from pathlib import Path

INDEX_DIR = "index/faiss_lc"


def get_embeddings():
    """Embedding tiếng Việt chạy local (cấu hình bằng .env). Import trễ để file này nhẹ khi import."""
    from dotenv import load_dotenv
    from langchain_huggingface import HuggingFaceEmbeddings
    load_dotenv()
    emb = HuggingFaceEmbeddings(
        model_name=os.getenv("EMBED_MODEL", "AITeamVN/Vietnamese_Embedding"),
        model_kwargs={"device": os.getenv("EMBED_DEVICE", "cpu")},
        encode_kwargs={"normalize_embeddings": True, "batch_size": int(os.getenv("EMBED_BATCH", "8"))},
    )
    try:  # giới hạn độ dài để tiết kiệm RAM trên máy 8GB
        emb._client.max_seq_length = int(os.getenv("EMBED_MAXLEN", "1024"))
    except Exception:
        pass
    return emb


def load_documents(path="data/processed/chunks.jsonl"):
    from langchain_core.documents import Document
    docs = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        docs.append(Document(page_content=r["text"], metadata=r["metadata"]))
    return docs


def build(embeddings=None, index_dir=INDEX_DIR):
    from langchain_community.vectorstores import FAISS
    from langchain_community.vectorstores.utils import DistanceStrategy
    docs = load_documents()
    embeddings = embeddings or get_embeddings()
    # vector đã chuẩn hóa -> tích vô hướng = cosine; điểm càng CAO càng giống
    store = FAISS.from_documents(docs, embeddings, distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT)
    Path(index_dir).mkdir(parents=True, exist_ok=True)
    store.save_local(index_dir)
    print(f"Đã lập chỉ mục {len(docs)} chunk -> {index_dir}")
    return store


if __name__ == "__main__":
    build()
