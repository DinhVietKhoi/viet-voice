# Kiểm tra FPT Open Speech Dataset (FOSD)

Ngày kiểm tra: 18/12/2026. Đây là kiểm tra dữ liệu sẵn có, chưa phải một lượt huấn luyện hoặc đánh giá nghe chất lượng giọng.

## Nguồn và quyền sử dụng

- Bản gốc FOSD v4 trên [Mendeley Data](https://data.mendeley.com/datasets/k9sxg2twv4/4), DOI 10.17632/k9sxg2twv4.4: mô tả 25.921 bản ghi, khoảng 30 giờ, có bản chép và mốc thời gian. Trang liệt kê CC BY 4.0; đồng thời mô tả FPT Public License cho phép sử dụng, thay đổi và phân phối, kể cả thương mại, với điều kiện giữ thông báo bản quyền, giấy phép và ghi rõ thay đổi. Giữ cả hai thông báo nguồn và kiểm tra các điều kiện đi kèm trước khi phân phối dữ liệu hoặc mô hình; không coi việc này là xác minh độc lập sự đồng ý cá nhân của người đọc cho việc nhân bản giọng.
- Bản đang dùng là [bản mirror không chính thức trên Hugging Face](https://huggingface.co/datasets/doof-ferb/fpt_fosd), revision `e6ff950456eeaef7a257e79bf7f4597bb39c264c`. Trang ghi CC BY 4.0, 25.917 mẫu sau khi bỏ 4 file thiếu bản chép. Mirror ghi 100 giờ, khác với khoảng 30 giờ ở nguồn Mendeley; chưa xác minh được tổng thời lượng nên không khẳng định con số nào.
- Không tự động công bố bản ghi của tập này như một bộ giọng nhân bản đã có sự đồng ý cụ thể. Cần rà soát nguồn, quyền về giọng và mục đích phát hành trước khi công bố. Với giọng do người dùng cung cấp, cần sự đồng ý phù hợp của người nói.

## Đã kiểm tra trên máy

- Mới tải **1 trong 2 shard** `train-00000-of-00002.parquet`, khoảng 324 MiB; chưa có toàn bộ tập. Shard này có 12.959 dòng, mọi dòng có audio bytes và đường dẫn; schema chỉ có `audio.bytes`, `audio.path`, `transcription`. Không có cột speaker, session, vùng miền hoặc phong cách.
- Tất cả tên file trong shard bắt đầu bằng `FPTOpenSpeechData_Set001_V0.1_`; số file là chỉ số mẫu, **không có bằng chứng là ID người nói hay session**. Không suy ra giọng, giới tính, vùng miền hoặc session từ tên file. Bản gốc có thể có metadata khác, nhưng chưa kiểm tra được.
- Có 10.634 bản chép khác nhau; 1.830 nội dung xuất hiện nhiều hơn một lần. Cần gom các bản chép trùng vào cùng tập chia để tránh đánh giá bị lặp câu. Chưa kiểm tra trùng âm thanh hoặc trùng nội dung gần giống.
- Trích xuất và kiểm tra 3 MP3 ở chỉ số 0, 1, 100: 48 kHz mono, thời lượng theo ffprobe lần lượt 1,296; 3,816; 2,184 giây. Đây chỉ là kiểm tra kỹ thuật của ba mẫu, không đại diện toàn bộ tập và không thay thế nghe kiểm chất lượng.
- Một số bản chép thiếu dấu câu, có thể có lỗi; mirror cũng ghi cần kiểm tra chính tả. Cần đối chiếu audio–văn bản, nhiễu và đoạn cắt trước khi huấn luyện TTS.

## Hướng dùng và giới hạn

1. Dùng như **ứng viên dữ liệu nghiên cứu tiếng Việt**, không xem là bộ chuyện ma/thuyết minh đa cảm xúc. Không có nhãn để chứng minh bao phủ các thể loại đó.
2. Không fine-tune một giọng đơn từ toàn shard khi chưa xác định người nói: pha nhiều giọng không nhãn có thể làm mục tiêu giọng không rõ. Cần tìm metadata chính thức hoặc phân cụm người nói rồi xác nhận thủ công; phân cụm không phải bằng chứng danh tính hay sự đồng ý.
3. Tách holdout trước mọi lọc/tinh chỉnh. Tối thiểu chuẩn hóa và nhóm bản chép trùng rồi chia theo nhóm, lưu danh sách cùng hash và seed. Cách đó chỉ kiểm tra câu chưa thấy, **không bảo đảm tách người nói hoặc session**. Với đánh giá tổng quát hóa theo người nói/session, phải có nhãn đáng tin cậy và chia theo nhóm đó; hiện chưa thể khẳng định làm được.
4. Không dùng các clip trong `evaluation/so-sanh` đồng thời làm dữ liệu train và test; dựng manifest, kiểm tra trùng bằng hash âm thanh và bản chép. Cần thêm bộ đánh giá độc lập đúng phong cách kể chuyện, do người nói cho phép sử dụng.
5. Sau khi kiểm tra quyền và dữ liệu, xuất manifest chứa đường dẫn, transcript, nguồn, hash, split; chỉ thêm speaker/session khi có chứng cứ. Quyết định chuyển WAV/sample rate theo yêu cầu mô hình được chọn, không tự mặc định cấu hình train.

Chưa chạy huấn luyện, chưa phân loại người nói, chưa xác thực chất lượng đọc hay hiệu quả của dữ liệu này trên RTX 3060 Ti.
