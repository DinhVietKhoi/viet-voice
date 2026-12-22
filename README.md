# Viet Voice — Tiếng Việt Studio

[English](README.en.md) · [Cài trên Windows](WINDOWS.md) · [Đóng góp](CONTRIBUTING.md)

Công cụ chuyển văn bản tiếng Việt thành giọng đọc, chạy trên máy của bạn. Bản mặc định dùng **KorvaTTS trên CPU**, có 10 giọng dựng sẵn và chọn **Hữu Đạt** khi mở lần đầu. Không cần GPU hoặc PyTorch để tạo audio.

![Giao diện Viet Voice Studio](docs/studio.jpg)

## Làm được gì?

- Đọc bài dài tới **20.000 ký tự**, chia đoạn và hiện tiến độ thực tế.
- Tạo audio trong nền; hủy sau đoạn đang xử lý, mở lại trang để xem tiếp.
- Nghe trực tiếp, lưu thư viện trên máy và tải **WAV/TXT**.
- Điều chỉnh tốc độ, khoảng nghỉ giữa đoạn và khoảng lặng thêm ở từng loại dấu câu.
- Từ điển phát âm giữ chữ gốc cho TXT/phụ đề; CLI đọc theo lô xuất một WAV cho mỗi câu và dùng lại kết quả đã tạo.
- Trang `/studio` kiểm tra phần cứng, xem trạng thái thử nghiệm và chuẩn bị dataset.

Nghe mẫu: [Hữu Đạt](evaluation/long-form/huu_dat.wav) · [Hoàng Nam](evaluation/long-form/hoang_nam.wav) · [Thanh Phong](evaluation/long-form/thanh_phong.wav) · [Văn bản mẫu](evaluation/long-form/text.txt)

Mẫu dùng model có sẵn, **không phải kết quả fine-tune của dự án**. Chất lượng ngữ điệu, tên riêng và cách ngắt câu còn tùy văn bản; nên nghe thử trước khi dùng cho nội dung dài.

## Chạy nhanh

Cần Python **3.11 hoặc 3.12 64-bit** và mạng để cài thư viện, tải model lần đầu. Trọng số không nằm trong repo. Nội dung nhập và audio được xử lý tại máy, không gửi đến dịch vụ TTS bên ngoài.

### Windows

1. Tải và giải nén [mã nguồn](https://github.com/DinhVietKhoi/viet-voice/archive/refs/heads/main.zip), hoặc clone repo.
2. Cài [Python và Python Launcher](https://www.python.org/downloads/).
3. Chạy `cai-dat-windows.bat`, sau đó `mo-cong-cu-windows.bat`.
4. Mở [http://127.0.0.1:8765](http://127.0.0.1:8765/).

Xem [hướng dẫn Windows và xử lý lỗi](WINDOWS.md). Bản CPU đã tạo và phát audio thật trên Windows 11/Python 3.12; chưa kiểm thử bộ cài bằng nhấp đúp trên mọi máy Windows.

### Linux / macOS

Các lệnh sau dùng Python 3.11 hoặc 3.12 đã cài sẵn:

```sh
git clone https://github.com/DinhVietKhoi/viet-voice.git
cd viet-voice
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m backend.launch
```

Mở [http://127.0.0.1:8765](http://127.0.0.1:8765/). Trên macOS (Apple M4, Python 3.11) đã tạo audio qua API với đủ 10 giọng, chưa kiểm thử giao diện; Linux mới chạy test tự động trên CI. Trên macOS cũng có thể dùng `bash start.command` (chưa kiểm thử) sau khi cài [uv](https://docs.astral.sh/uv/getting-started/installation/).

## Dùng hằng ngày

Nhập văn bản, chọn giọng rồi tạo bài đọc. Dùng dòng trống để tách đoạn. Giữ cửa sổ server mở trong lúc tạo; đóng tab trình duyệt không dừng tác vụ. Ctrl+C trong cửa sổ server để thoát.

Thư viện nằm trong `local-data/` và bị loại khỏi Git. Bài đang chạy khi server dừng được đánh dấu gián đoạn ở lần khởi động tiếp theo. Chỉ chạy **một server cho mỗi thư mục dữ liệu**.

Ứng dụng dành cho sử dụng local, **không có đăng nhập hoặc phân quyền**. Giữ địa chỉ `127.0.0.1`; không mở trực tiếp cổng này ra Internet. Xem [SECURITY.md](SECURITY.md).

### Luật đọc và kiểu đọc

Trước khi đọc, app đổi số, tiền, ngày giờ, đơn vị, số điện thoại, số La Mã và chữ viết tắt phổ biến sang chữ, ví dụ `21/03/2026`, `37,5°C`, `UBND TP.HCM`. Bấm **Xem chữ sẽ đọc** để kiểm tra; chỗ mơ hồ như `3/4` hoặc mã lạ như `A12B` sẽ được báo. Từ điển phát âm được áp dụng trước luật đọc. TXT vẫn giữ chữ gốc.

**Kiểu đọc** gồm Tự nhiên, Truyện ma, Kể chuyện và Tin tức, chỉnh khoảng nghỉ và độ lên xuống giọng của audio đã tạo; đây không phải training. Mỗi đoạn được đọc nháp tối đa 4 lượt để tránh khoảng lặng bất thường. Nên giữ tốc độ từ 1.05 trở lên: với Hữu Đạt, tốc độ 0.94 từng gây khoảng lặng dài và mất chữ.

### Ngắt nghỉ và phát âm

Trong mục **Ngắt nghỉ và phát âm nâng cao · Korva**, bật **Chèn khoảng lặng bằng cách tách vế** để đặt riêng dấu phẩy, cuối câu, dấu ba chấm (`…` hoặc `...`), hai chấm và chấm phẩy. Mỗi giá trị từ 0–5 giây là khoảng lặng **thêm vào** bên cạnh ngắt nghỉ tự nhiên của model. Mặc định mục này tắt, giữ cách chia bài cũ. Khi bật, chèn `[pause=1.5s]` để nghỉ 1,5 giây (cho phép 0–10 giây); ký hiệu không được đọc thành lời. Việc chia nhỏ theo dấu câu có thể đổi ngữ điệu, nên nghe kiểm tra.

Từ điển nhận từng dòng `Chữ gốc = Cách đọc`. Ví dụ thử `Quảng Ngãi = Quảng ngãi` nếu tên này đang bị nhấn sai; chỉ giữ thay thế khi nghe thấy tốt hơn. Không cần thay các từ địa phương đang được đọc đúng. Tối đa 200 cặp, chữ gốc 100 ký tự, cách đọc 200 ký tự và tổng 20.000 ký tự. Chữ gốc trong ô nội dung và tệp TXT vẫn giữ nguyên; chỉ bản đưa vào TTS được thay. Chọn **Dùng lại nội dung** trong thư viện để khôi phục cả các thiết lập này. Các tùy chọn nâng cao chỉ áp dụng với Korva.

### Đọc từng câu cho pipeline phim

Có thể cài batch vào môi trường Python 3.11/3.12 của pipeline rồi gọi từ bất kỳ thư mục nào:

```sh
python -m pip install "git+https://github.com/DinhVietKhoi/viet-voice.git"
```

Lệnh này cài bản mới nhất trên `main`. Trên macOS và Linux, `pyworld` được build từ mã nguồn nên cần trình biên dịch C++ (Xcode Command Line Tools hoặc `build-essential`). Gói pip phục vụ **batch/Python API**; để dùng Studio đầy đủ (HTML, mẫu nghe và trang training), clone hoặc tải ZIP rồi chạy theo hướng dẫn phía trên. Trong môi trường đã cài, chạy:

```sh
python -m viet_voice.batch --in loi.json --out am-thanh/giong --dict phat-am.json --voice huu_dat --speed 1.15 --style truyen_ma --seed 42 --sample-rate 48000
```

`loi.json` là danh sách `{ "id": "canh-001", "text": "Câu cần đọc." }`. Ví dụ:

```json
[{"id":"canh-001","text":"Căn nhà im lặng…"},{"id":"canh-002","text":"Rồi có tiếng gõ cửa."}]
```

`phat-am.json` tùy chọn có dạng:

```json
{"Quảng Ngãi":"Quảng ngãi"}
```

Tệp `pauses.json` (chỉ khi muốn thêm khoảng lặng bằng cách tách vế):

```json
{"comma":0.2,"sentence":0.5,"ellipsis":1.2,"colon":0.35,"semicolon":0.35}
```

Bỏ `--dict` khi không thay cách đọc. Muốn chèn khoảng lặng tách vế, thêm `--pauses pauses.json` với cấu hình ví dụ phía trên; mặc định giữ cách ngắt tự nhiên. Mỗi câu xuất một WAV; kết quả JSON gồm `id`, `path`, `dur` (giây), `text_goc`, `text_doc`, `sample_rate` và trạng thái dùng lại cache. Seed được gắn ổn định theo ID, không theo vị trí câu. Chạy lại cùng nội dung, giọng và cấu hình sẽ dùng lại WAV hợp lệ đã có, thay cấu hình sẽ tạo kết quả tương ứng. Giữ JSON gốc cho phụ đề. Xem thêm `python -m viet_voice.batch --help`; đây là tạo giọng từ model có sẵn, không phải training.

Input chỉ bắt buộc `id` và `text`; có thể giữ các khóa phụ như `sec`, `dur`. Các khóa phụ chỉ là metadata, không điều khiển giọng hoặc tốc độ. Khóa phụ được chép sang kết quả khi không trùng trường hệ thống và luôn được giữ trong `input_metadata`. `dur` của kết quả là thời lượng WAV thực tế; thời lượng dự kiến từ input nằm ở `input_metadata.dur`. Đổi metadata không làm tạo lại audio.

Gọi trong Python:

```python
from viet_voice.batch import run

results = run(
    [{"id": "canh-001", "text": "Căn nhà im lặng…"}],
    out_dir="am-thanh/giong",
    voice="huu_dat",
    speed=1.15,
    delivery_style="truyen_ma",
    sr=48000,
    dict_path="phat-am.json",
)
```

CLI còn có `--trim` / `--no-trim` để cắt hoặc giữ khoảng lặng đầu/cuối, `--normalize peak|none`, `--threads 8`, `--low-priority` và `--log-format json|lines`. Chỉ trim mép tệp, không cắt khoảng nghỉ trong câu. Chọn `--log-format json` cho pipeline cần JSON trên stdout; thông báo chẩn đoán đi qua stderr.

### Đổi cổng

Nếu cổng 8765 đang được công cụ khác dùng, đặt `VIET_VOICE_PORT` trước khi chạy launcher. PowerShell:

```powershell
$env:VIET_VOICE_PORT = "8766"
.\.venv\Scripts\python.exe -m backend.launch
```

Linux/macOS: `VIET_VOICE_PORT=8766 .venv/bin/python -m backend.launch`. Các launcher dùng chung biến này; trình duyệt mở đúng cổng đã chọn. Chỉ chạy một server cho mỗi thư mục dữ liệu.

## Training và lựa chọn khác

Giọng mặc định là **Hữu Đạt gốc của KorvaTTS**. Thử nghiệm LoRA riêng với VieNeu v3 Turbo đã chạy thật **3 bước** và lưu adapter; đó chỉ là kiểm tra kỹ thuật, không chứng minh giọng hay hơn và không được dùng làm giọng mặc định. Xem [pipeline và giới hạn](training/vieneu/README.md).

Repo chưa có đường fine-tune/LoRA Korva đã được kiểm chứng. Các điều chỉnh dấu câu và phát âm không phải huấn luyện mô hình; pipeline VieNeu không áp dụng trực tiếp cho Korva.

Chuẩn bị dữ liệu cần bản ghi, transcript, thông tin buổi thu và quyền sử dụng phù hợp. Không đưa audio cá nhân, bằng chứng đồng ý hoặc checkpoint vào Git. Pipeline training đầy đủ tới merge trên dataset thực chưa được kiểm chứng toàn bộ.

VoxCPM2 là lựa chọn thử nghiệm, cài riêng qua `requirements-voxcpm.txt`. Bản CPU mặc định không cài VoxCPM/PyTorch; chưa kiểm thử lựa chọn này trên Windows trong bản hiện tại. Mô tả cảm xúc/phong cách không bảo đảm kết quả chính xác.

## Kiểm thử và đóng góp

Đã kiểm tra tạo audio CPU, tiến độ, hủy, tải WAV/TXT, khôi phục thư viện và chạy từ môi trường Python sạch trên Windows. Cấu hình 8 luồng được chọn sau phép đo 2/4/8 luồng trên một máy; không phải tối ưu cho mọi CPU. [Số đo CPU](evaluation/long-form/cpu-benchmark.json) không phải điểm đánh giá độ tự nhiên.

Báo lỗi hoặc đề xuất tại [Issues](https://github.com/DinhVietKhoi/viet-voice/issues). Xem [CONTRIBUTING.md](CONTRIBUTING.md) và [hướng dẫn phát triển](TIEP-TUC-VOI-CODEX.md).

## Giấy phép

Mã riêng của dự án phát hành theo [MIT](LICENSE). Model, thư viện và asset bên thứ ba giữ giấy phép riêng; MIT của repo không thay thế các điều kiện đó. Xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Repo không kèm trọng số model, dataset cá nhân hoặc adapter thử nghiệm.
