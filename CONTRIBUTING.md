# Đóng góp / Contributing

Cảm ơn bạn đã giúp cải thiện công cụ đọc tiếng Việt local. Có thể gửi issue hoặc pull request bằng tiếng Việt hoặc English.

## Báo lỗi và đề xuất

- Tìm issue tương tự trước khi tạo mới.
- Ghi hệ điều hành, Python, engine/model, bước tái hiện, kết quả mong đợi và kết quả thực tế.
- Với lỗi phát âm, dùng một câu ngắn tự viết có thể chia sẻ công khai. Nêu rõ từ đọc sai và giọng đã chọn.
- Không đính kèm token, nội dung riêng tư, bản ghi chưa được phép hoặc toàn bộ dataset. Với lỗ hổng, xem [SECURITY.md](SECURITY.md).

## Pull request

1. Fork repo, tạo nhánh cho thay đổi và giữ diff tập trung vào một vấn đề.
2. Làm theo [hướng dẫn phát triển](TIEP-TUC-VOI-CODEX.md); giữ bản CPU mặc định gọn nhẹ. Chạy `python -m unittest discover -s tests -v` để kiểm tra hàng đợi và lưu trạng thái.
3. Kiểm tra chức năng bị ảnh hưởng bằng audio thật khi sửa đường tạo giọng. Nêu phần chưa kiểm thử.
4. Cập nhật tài liệu nếu thay đổi cách dùng, giới hạn hoặc dependency.
5. Ghi nguồn và giấy phép cho asset/dependency mới; chỉ gửi nội dung bạn có quyền đóng góp.

Khi sửa batch, kiểm tra chạy lại không tạo lại WAV hợp lệ, đổi nội dung/cấu hình không dùng nhầm cache, thời lượng khớp WAV và seed ổn định theo ID khi đảo thứ tự câu. Khi sửa phát âm/ngắt nghỉ, kiểm tra TXT vẫn giữ chữ gốc, tùy chọn tắt giữ cách đọc cũ, marker không bị đọc khi bật, và không áp dụng âm thầm lên VoxCPM. Kiểm tra tùy chọn nâng cao trên màn hình hẹp và nền tối, khôi phục draft/thư viện, cùng `VIET_VOICE_PORT` khác mặc định.

Không commit `.venv/`, `.cache/`, `local-data/`, model weights, checkpoint, dữ liệu cá nhân hoặc bằng chứng đồng ý. Không trình bày baseline có sẵn thành model vừa train. Đề xuất thay model cần so sánh nghe có đối chứng, không chỉ loss hoặc ASR.

Mã đóng góp được phát hành theo [MIT](LICENSE); thành phần bên thứ ba vẫn giữ giấy phép riêng.
