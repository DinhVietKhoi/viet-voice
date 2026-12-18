# Bộ nghe thử tiếng Việt

Bộ 20 câu bao gồm đọc báo, kể chuyện, truyện ma, thuyết minh phim, hội thoại, cảm xúc, số, ngày giờ, tên riêng, từ tiếng Anh, ngắt nghỉ và thanh điệu. Đây là bộ khởi đầu nhỏ, không đại diện cho toàn bộ tiếng Việt. Đừng dùng nội dung đã nhìn thấy khi huấn luyện làm bộ kiểm tra chất lượng cuối cùng.

Khởi động ứng dụng trước. Sau đó chạy bằng Python 3.10 trở lên, ví dụ:

```sh
python evaluation/run.py --engine korva --voices khanh_vy hoang_nam --out evaluation/results-test
python evaluation/run.py --engine voxcpm --description "A Vietnamese storyteller, calm voice" --out evaluation/results-vox
```

Bỏ `--voices` với Korva để thử cả 10 giọng, tức 200 lượt tạo và có thể mất nhiều thời gian. VoxCPM dùng một mô tả giọng cho mỗi lượt chạy, không phải lựa chọn giọng cố định. Lần chạy đầu có thể tải mô hình; bộ nhớ và thời gian phụ thuộc phần cứng. `--url` đổi cổng server, `--cases` chọn JSON khác, `--seed` và `--steps` điều khiển thử nghiệm VoxCPM. Korva cố định 32 bước theo mặc định chất lượng của upstream; API không nhận số bước riêng cho Korva. Dùng thư mục kết quả mới hoặc rỗng để tránh ghi đè.

Kết quả gồm WAV cho mỗi câu và giọng, `metadata.json` và `scores.csv`. Dòng lỗi không có file WAV; script vẫn chạy các câu còn lại và kết thúc với mã lỗi khác 0 nếu có lỗi. Chất lượng giọng chưa được kiểm chứng bằng bộ này.

Người nghe mở WAV và điền các cột trong CSV theo thang 1–5: `naturalness` (tự nhiên), `pronunciation` (phát âm và thanh điệu), `emotion` (cách thể hiện phù hợp nội dung), và `notes` (chi tiết cần sửa). Nên nghe ngẫu nhiên, ẩn tên bộ máy và dùng nhiều người nghe nếu có thể; không suy ra chất lượng chung chỉ từ một giọng hoặc một đoạn. Script chỉ tạo mẫu và bảng chấm, **không chấm tự động và không thay thế đánh giá của người nghe**.

## Nhận dạng tự động để kiểm tra phát âm

Cài thêm `pip install -r evaluation/requirements-asr.txt`; mô hình sẽ tải lần đầu. Chạy:

```sh
python evaluation/compare_asr.py --out evaluation/so-sanh/asr-results.json
```

Script nhận dạng ba cặp người thật/AI bằng faster-whisper small (tiếng Việt) và so sánh transcript với câu gốc. Đây là phép thử hỗ trợ tìm chỗ cần nghe, **không chứng minh giọng nghe tự nhiên hay có cảm xúc**. ASR có thể sai ngay cả với giọng thật; WER còn đếm khác biệt cách viết số là lỗi (ví dụ `20` so với `hai mươi`), nên phải xem transcript trước khi diễn giải. Nếu mô hình TTS từng thấy dữ liệu thử trong huấn luyện, kết quả cũng không phải kiểm thử độc lập. Không dùng điểm này làm thước đo chất lượng chính.
