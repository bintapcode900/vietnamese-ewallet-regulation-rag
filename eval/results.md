# Kết quả đánh giá

Bộ test gồm 21 câu tự viết: 18 câu có đáp án trong tài liệu và 3 câu ngoài phạm vi.

## Truy xuất (18 câu có đáp án)

| hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|
| 0.67 | 0.89 | 0.89 | 0.759 |

`hit@k` tính theo Điều: lấy được bất kỳ đoạn nào của Điều đúng là tính trúng, kể cả khi đoạn đó không chứa khoản cần thiết.

## Câu trả lời (gán nhãn tay)

| Chỉ số | Kết quả |
|---|---|
| Đúng hoàn toàn | 15/18 (83%) |
| Đúng hoàn toàn hoặc một phần | 17/18 (94%) |
| Từ chối sai | 1/18 |
| Ngoài phạm vi, từ chối đúng | 3/3 |

## Phân tích lỗi

### Câu 5: "Mở ví điện tử bằng tên giả hoặc cho mượn, mua bán ví có bị cấm không?" (đúng một phần)

- **Hệ thống trả lời:** có bị cấm, dẫn Thông tư 40 Điều 28 và Điều 37.
- **Vấn đề:** kết luận đúng nhưng căn cứ sai. Quy định cấm nằm ở Nghị định 52 Điều 8 khoản 5, không được truy xuất trong 10 kết quả đầu. Mô hình tự suy ra lệnh cấm từ các điều về phòng chống gian lận. Đây là lỗi nghiêm trọng nhất vì người đọc dễ tin vào trích dẫn.
- **Nguyên nhân (giả thuyết):** Điều 8 gộp nhiều hành vi cấm trong một đoạn nên vector bị loãng.
- **Sẽ thử:** tách Điều dạng danh sách theo khoản; thêm tìm kiếm lai BM25 + vector; siết prompt để chỉ kết luận "bị cấm" khi ngữ cảnh ghi rõ.

### Câu 17: "han muc giao dich vi dien tu moi thang" (từ chối sai)

- **Hệ thống trả lời:** không tìm thấy thông tin.
- **Nguyên nhân:** mô hình embedding kém với tiếng Việt không dấu; Thông tư 40 Điều 26 không có trong 10 kết quả đầu.
- **Sẽ thử:** thêm dấu hoặc viết lại câu hỏi trước khi truy xuất; BM25 trên văn bản đã bỏ dấu.

### Câu 1: "Dịch vụ ví điện tử là gì?" (đúng một phần)

- **Hệ thống trả lời:** mô tả ví điện tử là nơi lưu trữ tiền điện tử và dùng để thanh toán.
- **Vấn đề:** không nêu định nghĩa tại Nghị định 52 Điều 3 khoản 16 (nạp tiền, rút tiền, thực hiện giao dịch thanh toán).
- **Nguyên nhân (giả thuyết):** truy xuất trúng Điều 3 nhưng có thể không trúng đoạn chứa khoản 16.
- **Sẽ thử:** chia phần giải thích từ ngữ thành từng khoản và chấm truy xuất theo khoản.

## Lưu ý khi đọc số liệu

- Bộ test nhỏ: mỗi câu tương ứng khoảng 5,6 điểm phần trăm.
- Cấu hình chunk được chọn trên chính bộ test này, nên số liệu có thể lạc quan.
- Câu 4 được bổ sung đáp án thay thế (Thông tư 40 Điều 24) sau khi phân tích lỗi.
- Định dạng trích dẫn không đồng nhất, nhiều khả năng do một số câu được mô hình dự phòng (Groq) trả lời. File kết quả không ghi mô hình nào đã trả lời.
