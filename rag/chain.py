"""Chuỗi RAG bằng LangChain (LCEL): truy xuất -> kiểm tra ngưỡng -> sinh câu trả lời có trích dẫn.

Chạy:  python -m rag.chain "Hạn mức giao dịch ví điện tử cá nhân mỗi tháng là bao nhiêu?"
"""
from dotenv import load_dotenv
load_dotenv()
import os
import sys

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from rag.prompts import NOT_FOUND, SYSTEM

INDEX_DIR = "index/faiss_lc"
TOP_K = int(os.getenv("TOP_K", "4"))
# 0.0 = tắt. Hiệu chỉnh bằng eval/run_eval.py (xem điểm cao nhất của câu trong và ngoài phạm vi).
THRESHOLD = float(os.getenv("RETRIEVE_THRESHOLD", "0.0"))


def load_store(embeddings=None, index_dir=INDEX_DIR):
    from langchain_community.vectorstores import FAISS
    from langchain_community.vectorstores.utils import DistanceStrategy
    if embeddings is None:
        from ingest.build_index import get_embeddings
        embeddings = get_embeddings()
    return FAISS.load_local(index_dir, embeddings, allow_dangerous_deserialization=True,
                            distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT)


def get_llm():
    """Gemini là chính; nếu có khóa Groq thì dùng làm dự phòng khi bị giới hạn tốc độ."""
    from dotenv import load_dotenv
    from langchain_google_genai import ChatGoogleGenerativeAI
    load_dotenv()
    primary = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"), temperature=0)
    if os.getenv("GROQ_API_KEY") and os.getenv("GROQ_MODEL"):
        from langchain_groq import ChatGroq
        return primary.with_fallbacks([ChatGroq(model=os.getenv("GROQ_MODEL"), temperature=0)])
    return primary


def format_context(hits):
    blocks = []
    for h in hits:
        m = h["doc"].metadata
        head = f"[{m['doc_id']}, Điều {m['dieu']}]"
        if m.get("note"):
            head += f" LƯU Ý: {m['note']}"
        blocks.append(head + "\n" + h["doc"].page_content)
    return "\n\n".join(blocks)


def build_chain(store, llm, k=TOP_K, threshold=THRESHOLD):
    prompt = ChatPromptTemplate.from_messages(
        [("system", SYSTEM), ("human", "NGỮ CẢNH:\n{context}\n\nCÂU HỎI: {question}")])
    generate = prompt | llm | StrOutputParser()

    def retrieve(x):
        pairs = store.similarity_search_with_score(x["question"], k=k)
        return [{"doc": d, "score": float(s)} for d, s in pairs]

    def answer(x):
        if not x["answerable"]:
            return NOT_FOUND                      # không gọi LLM khi truy xuất quá yếu
        return generate.invoke({"context": x["context"], "question": x["question"]})

    return (
        RunnablePassthrough.assign(hits=RunnableLambda(retrieve))
        | RunnablePassthrough.assign(
            top_score=lambda x: x["hits"][0]["score"] if x["hits"] else 0.0,
            context=lambda x: format_context(x["hits"]))
        | RunnablePassthrough.assign(answerable=lambda x: x["top_score"] >= threshold)
        | RunnablePassthrough.assign(answer=RunnableLambda(answer))
    )


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Dịch vụ ví điện tử là gì?"
    chain = build_chain(load_store(), get_llm())
    out = chain.invoke({"question": q})
    print("\nTRẢ LỜI:\n" + out["answer"])
    print("\nNGUỒN TRUY XUẤT:")
    for h in out["hits"]:
        m = h["doc"].metadata
        print(f"  {h['score']:.3f}  {m['doc_id']} Điều {m['dieu']} - {m['dieu_title'][:60]}")
