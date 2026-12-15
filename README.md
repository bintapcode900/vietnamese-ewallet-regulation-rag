# Hỏi đáp quy định ví điện tử bằng RAG

Trợ lý tiếng Việt trả lời câu hỏi về ví điện tử và thanh toán không dùng tiền mặt, có trích dẫn Điều và từ chối khi tài liệu không đủ thông tin.

> Dự án học tập, không phải tư vấn pháp lý.

## Dữ liệu

| Tài liệu | Ghi chú | Hiệu lực |
|---|---|---|
| Nghị định 52/2024/NĐ-CP | Bản PDF scan, trích bằng Tesseract OCR | Từ 01/7/2024 |
| Thông tư 40/2024/TT-NHNN (VBHN 76/VBHN-NHNN) | Văn bản hợp nhất | Từ 17/7/2024 |
| Nghị định 436/2026/NĐ-CP | Chỉ là bản tin tóm tắt, không phải toàn văn | **Chưa hiệu lực**, từ 01/3/2027 |

Đã chỉnh tay: bỏ phụ lục và số chú thích còn sót trong Thông tư 40; sửa số hiệu nghị định bị ghi nhầm và lỗi dính chữ trong bản tin 436.

## Kiến trúc

1. Trích văn bản (OCR với bản scan) và làm sạch.
2. Chia theo Điều; Điều dài hơn 3500 ký tự được tách theo khoản. Gắn metadata hiệu lực và khoản đã bãi bỏ.
3. Embedding bằng `AITeamVN/Vietnamese_Embedding`, lưu vào FAISS.
4. Lấy 4 đoạn gần nhất, ghép với prompt yêu cầu trích dẫn và từ chối khi thiếu thông tin.
5. Sinh câu trả lời bằng Gemini, dự phòng Groq.

## Quyết định thiết kế

- **Chia theo Điều** thay vì độ dài cố định: giữ trọn ý và trùng với đơn vị trích dẫn.
- **Metadata hiệu lực:** câu trả lời nhắc khi Điều sắp được sửa đổi.
- **Ngưỡng từ chối để 0:** điểm của câu trong và ngoài phạm vi chồng lên nhau, nên việc từ chối dựa vào prompt.

## Cách chạy

```bash
pip install -r requirements.txt
cp .env.example .env        # điền API key và tên mô hình
python -m ingest.chunking
python -m ingest.build_index
python -m rag.chain "Dịch vụ ví điện tử là gì?"
python -m eval.run_eval     # ghi đè eval/results.csv, gồm cả nhãn đã gán
```

`eval/results_final.csv` và `eval/results.csv` lưu kết quả đã công bố; hãy sao lưu trước khi chạy lại đánh giá.

## Kết quả (21 câu, 18 câu có đáp án)

| Chỉ số | Kết quả |
|---|---|
| hit@1 / hit@3 / hit@5 | 0.67 / 0.89 / 0.89 |
| MRR | 0.759 |
| Câu trả lời đúng hoàn toàn | 15/18 |
| Đúng hoàn toàn hoặc một phần | 17/18 |
| Ngoài phạm vi, từ chối đúng | 3/3 |

Chi tiết và phân tích lỗi: [eval/results.md](eval/results.md). Thí nghiệm kích thước chunk: [docs/experiment_log.md](docs/experiment_log.md).

## Hạn chế

- Bộ test nhỏ, tự viết, và đã dùng để chọn cấu hình.
- Yếu với câu hỏi không dấu.
- Có trường hợp kết luận đúng nhưng trích dẫn sai căn cứ (câu 5).
- Văn bản OCR còn lỗi chính tả.
- Câu trả lời có thể khác nhau giữa các lần chạy.
- Chưa có re-ranking, tìm kiếm lai hay đánh giá tự động (RAGAS, LLM-judge).

## Hướng phát triển

Tìm kiếm lai BM25 + vector, re-ranking, LLM-as-a-judge, FastAPI và Docker.
