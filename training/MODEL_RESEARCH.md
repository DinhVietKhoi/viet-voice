# Nghiên cứu mô hình và dữ liệu cho tiếng Việt

Ngày rà soát: 18-12-2026. Đây là các ứng viên để thí nghiệm, chưa có kết quả nghe, huấn luyện hay đo VRAM trên RTX 3060 Ti 8 GB.

## Lựa chọn thử nghiệm

**F5-TTS-Vietnamese (hynt)** là ứng viên đối chiếu với VieNeu, không phải lựa chọn đã được chứng minh tốt hơn. [Model card](https://huggingface.co/hynt/F5-TTS-Vietnamese-ViVoice) công bố mô hình tinh chỉnh trên khoảng 1.000 giờ tiếng Việt; [repo của tác giả](https://github.com/nguyenthienhy/F5-TTS-Vietnamese) có pipeline fine-tune và các bước chuẩn bị metadata, từ vựng, embedding. Cần thử nghe cùng văn bản và mẫu tham chiếu có quyền, trước khi quyết định huấn luyện. Phát âm, giọng kể dài, cảm xúc và độ ổn định chưa được dự án này đo.

**VRAM là ẩn số:** model card nêu RTX 3090 cho lượt huấn luyện của tác giả, không chứng minh fine-tune vừa 8 GB. Một repo bên thứ ba nêu 6 GB cho chạy suy luận; con số đó không phải yêu cầu cho training. Chỉ nói vừa 3060 Ti sau khi chạy thật, ghi đỉnh bộ nhớ và thử khôi phục sau lỗi. Không mặc định giảm batch sẽ đủ. Mẫu ngắn, batch nhỏ, gradient accumulation, checkpointing có thể là hướng thử nếu phiên bản mã hỗ trợ; phải đánh giá ảnh hưởng tốc độ và chất lượng.

**Quyền:** mã F5-TTS gốc MIT, nhưng [tác giả gốc](https://github.com/SWivid/F5-TTS#license) ghi trọng số pretrained CC-BY-NC. Checkpoint tiếng Việt hynt ghi CC-BY-NC-SA-4.0 và chỉ cho nghiên cứu/phi thương mại; không suy từ giấy phép mã sang trọng số. Fine-tune không tự xóa hạn chế gốc. Miễn phí không đồng nghĩa mọi cách triển khai đều là phi thương mại. Nếu mục tiêu cho phép cộng đồng sử dụng cả thương mại cần chọn một nhánh có đầy đủ quyền phù hợp; không hứa khả năng phát hành checkpoint trên cơ sở một nhãn license chưa được kiểm tra nguồn gốc. Chốt checkpoint, revision và giấy phép các thành phần trước khi phát hành.

**VoxCPM2:** giữ làm baseline đã có trong ứng dụng; theo [hướng dẫn chính thức](https://voxcpm.readthedocs.io/en/latest/finetuning/finetune.html), cấu hình LoRA tham khảo cần khoảng 20 GB VRAM. Chưa chứng minh chạy training trên 8 GB; không chọn là phương án chắc chắn cho card của người dùng. Đối chiếu giấy phép code, model, dữ liệu và vocoder trên revision cụ thể trước khi dùng/phát hành.

## Dữ liệu

- [FPT Open Speech Dataset v4](https://data.mendeley.com/datasets/k9sxg2twv4/4): trang gốc nêu khoảng 30 giờ, audio và transcript, và văn bản FPT Public License cho phép dùng/phân phối kể cả thương mại với điều kiện giữ thông báo và đánh dấu sửa đổi; trang đồng thời hiển thị CC BY 4.0. Lưu nguyên thông tin nguồn và giấy phép, kiểm tra kỹ từng tập con và quyền liên quan đến giọng trước khi phân phối giọng riêng. Không mặc định dữ liệu ASR này có chất lượng thu hoặc cách diễn phù hợp để tạo giọng kể chuyện.
- [PhoAudiobook](https://huggingface.co/datasets/thivux/phoaudiobook): có nhiều người đọc và dữ liệu tiếng Việt; điều kiện yêu cầu chỉ nghiên cứu/giáo dục và không phân phối dataset. Cần tài khoản chấp nhận điều kiện; không đóng gói, không giả định được phép phát hành trọng số tạo ra hay dùng thương mại. Hỏi tác giả nếu phạm vi sử dụng mô hình chưa rõ.
- Giọng mục tiêu nên thu có đồng ý rõ ràng cho huấn luyện, tạo âm thanh, chia sẻ checkpoint và phạm vi dùng; văn bản được đọc cũng cần quyền. Mỗi bản ghi đi cùng transcript chính xác và metadata giọng/vùng/kiểu đọc. Không lấy video/audio mạng để train hay clone chỉ vì nghe được công khai.

## Kế hoạch thực nghiệm

1. Khóa model/revision/giấy phép. Chuẩn bị bộ kiểm thử chưa nằm trong tập train, có tin tức, kể chuyện, hội thoại, tên riêng, số, đoạn dài và nhiều sắc thái; lưu quyền, transcript và người nói.
2. Dùng cùng văn bản so sánh người thật, baseline app và F5; giữ mẫu tham chiếu tách khỏi câu kiểm thử. Đánh giá mù bởi người Việt về tự nhiên, dễ hiểu, ngắt nghỉ, cảm xúc, độ nhất quán; ghi lỗi và thời gian, không tuyên bố nghe như thật chỉ từ một thước đo tự động.
3. Trên 3060 Ti: chạy 1 bước forward/backward thử với dữ liệu ít, ghi VRAM, tốc độ, lỗi; sau đó huấn luyện ngắn có checkpoint và đo cùng bộ hold-out trước/sau. Nếu OOM, thử giải pháp mã hỗ trợ hoặc chuyển mô hình/phần cứng; không hứa 8 GB đủ.
4. Phát hành checkpoint chỉ sau kiểm tra provenance, quyền và chất lượng. Chưa có bất kỳ checkpoint nào được huấn luyện hay đánh giá ở đây.
