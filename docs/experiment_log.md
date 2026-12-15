# Nhật ký thí nghiệm

## Kích thước chunk

Đo bằng `python -m eval.retrieval_only` (chỉ truy xuất, không gọi LLM), 18 câu có đáp án.

| MAX_CHARS | Số chunk | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|
| 3500 (chọn) | 119 | 0.67 | 0.89 | 0.89 | 0.759 |
| 2000 | 156 | 0.61 | 0.89 | 0.89 | 0.741 |

Giới hạn:
- Chênh lệch hit@1 chỉ là một câu, chưa đủ để kết luận 3500 tốt hơn rõ rệt.
- Ở mức 2000, đoạn dài nhất vẫn là 5111 ký tự vì code chưa tách được khoản quá dài.
- Cấu hình được chọn trên cùng bộ câu hỏi dùng để báo cáo.

## Bổ sung đáp án câu 4

Thêm Thông tư 40 Điều 24 vào đáp án. Số liệu đổi từ hit@1 0.56 / hit@3 0.83 / MRR 0.676 thành 0.61 / 0.89 / 0.731 do bộ test thay đổi, hệ thống giữ nguyên.
Số liệu cuối (0.67 / 0.89 / 0.759) đo sau khi sửa lỗi văn bản trong bản tin Nghị định 436.
