# So sánh cùng câu: người thật và giọng AI

Ba bản ghi người thật lấy từ bản sao [FPT Open Speech Dataset](https://huggingface.co/datasets/doof-ferb/fpt_fosd). Nguồn gốc: Duc Chung Tran, [FPT Open Speech Dataset, phiên bản 4](https://data.mendeley.com/datasets/k9sxg2twv4/4), DOI 10.17632/k9sxg2twv4.4. Copyright 2018 FPT Corporation; trang gốc công bố FPT Public License và ghi CC BY 4.0. Các tệp MP3 giữ nguyên từ bản sao dataset; bản WAV do KorvaTTS giọng Khánh Vy tạo lại từ bản chép, không phải giọng người đọc gốc.

| Câu | Nội dung | Người thật | AI |
|---|---|---:|---:|
| 1 | họ đã xét nghiệm máu cho cheng nhưng mọi thứ vẫn hoàn toàn bình thường | 3,82 giây | 4,78 giây |
| 7 | cô ấy mua hai mươi trái chôm chôm và ba con cá | 4,20 giây | 3,44 giây |
| 10 | đừng lo tôi vừa mới đến rồi | 2,04 giây | 2,37 giây |

Các thời lượng bao gồm cả khoảng im lặng đầu/cuối và không cho biết giọng nào tự nhiên hơn. Đây là ba câu ngắn, không đại diện cho kể chuyện dài hay cảm xúc. Chưa chấm bởi người nghe; cần so sánh phát âm, thanh điệu, nhịp, ngắt nghỉ và mức phù hợp nội dung trong thử nghiệm nghe có đối chứng. Không dùng các chỉ số này làm bằng chứng chất lượng giống người thật.

Đã thử ASR tự động bằng faster-whisper small, xem `asr-results.json`. Trên cả ba cặp, bộ nhận dạng có lỗi; ví dụ nó ghi “hai mươi” thành “20”, làm tăng WER dù có thể là cùng nội dung, và câu 1 của người thật bị nhận dạng sai nhiều từ. Cần nghe lại, không thể lấy điểm này để kết luận giọng AI tốt hơn người thật. Ba mẫu rất ít và có thể đã từng nằm trong dữ liệu học của các mô hình.
