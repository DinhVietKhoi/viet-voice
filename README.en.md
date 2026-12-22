# Viet Voice — Vietnamese Speech Studio

[Tiếng Việt](README.md) · [Windows guide](WINDOWS.md) · [Contributing](CONTRIBUTING.md)

A local Vietnamese text-to-speech app. The default **KorvaTTS CPU** runtime offers 10 preset voices, with **Hữu Đạt** selected initially. Speech generation does not require a GPU or PyTorch.

![Viet Voice Studio](docs/studio.jpg)

## Features

- Narrations up to **20,000 characters**, with chunk-based progress.
- Background queue, cancellation after the current chunk, and page reload recovery.
- In-browser playback, a persistent local library, and **WAV/TXT** downloads.
- Speed, paragraph pauses, opt-in punctuation silence, and a pronunciation dictionary that preserves original text.
- Batch CLI: one WAV per sentence, durations, and reuse of matching completed output.
- A separate `/studio` page for hardware checks, experiment status, and dataset preparation.

Listen: [Hữu Đạt](evaluation/long-form/huu_dat.wav) · [Hoàng Nam](evaluation/long-form/hoang_nam.wav) · [Thanh Phong](evaluation/long-form/thanh_phong.wav) · [Sample text](evaluation/long-form/text.txt)

The samples use the existing model; they are **not from a model fine-tuned by this project**. Pronunciation and delivery vary with the text. Listen before using a long narration.

## Quick start

Install **64-bit Python 3.11 or 3.12**. Internet access is needed to install dependencies and download model weights on first use. Weights are not included. Input text and generated audio are processed locally rather than sent to a hosted TTS service.

### Windows

1. Download and extract the [source ZIP](https://github.com/DinhVietKhoi/viet-voice/archive/refs/heads/main.zip), or clone the repository.
2. Install [Python with Python Launcher](https://www.python.org/downloads/).
3. Run `cai-dat-windows.bat`, then `mo-cong-cu-windows.bat`.
4. Open [http://127.0.0.1:8765](http://127.0.0.1:8765/).

Real CPU generation and playback were tested on Windows 11 with Python 3.12. The double-click installer has not been tested across Windows machines. See [WINDOWS.md](WINDOWS.md) for troubleshooting in Vietnamese.

### Linux / macOS

With Python 3.11 or 3.12 installed:

```sh
git clone https://github.com/DinhVietKhoi/viet-voice.git
cd viet-voice
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m backend.launch
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765/). On macOS (Apple M4, Python 3.11), audio generation was tested through the API with all 10 voices; the browser interface has not been tested. Linux has only been covered by automated CI tests. On macOS, `bash start.command` (untested) is also available after installing [uv](https://docs.astral.sh/uv/getting-started/installation/).

## Operation and limits

Separate paragraphs with blank lines. Keep the server running while generating; closing the browser tab does not cancel the job. Stop the server with Ctrl+C.

Generated files are stored in the Git-ignored `local-data/` directory. Completed items survive a restart; unfinished jobs are marked interrupted. Run only **one server per data directory**.

This is a local app with **no authentication or access controls**. Keep the default `127.0.0.1` binding and do not expose its port directly to the Internet. See [SECURITY.md](SECURITY.md).

### Reading rules and delivery styles

Numbers, money, dates, times, units, phone numbers, Roman numerals and common abbreviations are expanded into Vietnamese words before synthesis. Use **Xem chữ sẽ đọc** to check the result; ambiguous tokens such as `3/4` and unknown codes such as `A12B` are reported. The pronunciation dictionary is applied before these rules. TXT downloads keep the original text.

**Kiểu đọc** (natural, ghost story, storytelling, news) adjusts pauses and pitch movement of generated audio; it is not training. Each chunk gets up to 4 draft takes to avoid abnormal silences. Keep the speed at 1.05 or above: with Hữu Đạt, 0.94 caused long silences and dropped words.

### Pauses and pronunciation

Expand **Ngắt nghỉ và phát âm nâng cao · Korva**. Punctuation silence is off by default, preserving the model's natural delivery. Enabling **Chèn khoảng lặng bằng cách tách vế** splits clauses and inserts additional silence for commas, sentence endings, ellipses (`…` / `...`), colons, and semicolons. Values range from 0–5 seconds. This may make the voice sound disconnected; listen before using it. When enabled, `[pause=1.5s]` inserts 1.5 seconds of silence (0–10 seconds) without speaking the marker.

The dictionary accepts one `Original spelling = Spoken spelling` pair per line. Only text sent to TTS is replaced; the editor and TXT/subtitle source remain unchanged. Limits: 200 pairs, 100 characters per key, 200 per value, 20,000 characters total. Use substitutions only when listening confirms an improvement. **Dùng lại nội dung** restores the saved job's options; old jobs fall back to no added punctuation silence and an empty dictionary. These controls are Korva-only and are saved locally as a draft.

### Batch generation for a video pipeline

Install into a Python 3.11/3.12 pipeline environment, then call from any working directory:

```sh
python -m pip install "git+https://github.com/DinhVietKhoi/viet-voice.git"
```

This installs the latest `main`. On macOS and Linux, `pyworld` builds from source and needs a C++ compiler (Xcode Command Line Tools or `build-essential`). The pip package supports **batch/Python API** usage; clone or download the repository for the complete Studio, frontend assets, samples, and training page. Run:

```sh
python -m viet_voice.batch --in loi.json --out am-thanh/giong --dict phat-am.json --voice huu_dat --speed 1.15 --style truyen_ma --seed 42 --sample-rate 48000
```

Input `loi.json`:

```json
[{"id":"scene-001","text":"Căn nhà im lặng…"},{"id":"scene-002","text":"Rồi có tiếng gõ cửa."}]
```

Optional dictionary `phat-am.json`, for a substitution you have checked by listening:

```json
{"Quảng Ngãi":"Quảng ngãi"}
```

Omit `--dict` if unnecessary. Optional `--pauses pauses.json` enables clause splitting and added silence, using this JSON shape:

```json
{"comma":0.2,"sentence":0.5,"ellipsis":1.2,"colon":0.35,"semicolon":0.35}
```

Each sentence produces a separate WAV. JSON results contain `id`, `path`, `dur` (seconds), `text_goc` (original), `text_doc` (spoken), `sample_rate`, and cache status. Matching text, voice, and settings reuse an existing valid WAV; changed settings produce matching new output. Seeds are stable per ID rather than sentence position. Keep the original text for subtitles. See `python -m viet_voice.batch --help`. This runs the existing model, not training.

Only `id` and `text` are required. Extra fields are metadata, not per-item voice or speed controls. Extra input fields such as `sec` and `dur` are accepted, copied to the result when they do not collide with system fields, and always preserved in `input_metadata`. Result `dur` is the actual WAV duration; an input duration remains at `input_metadata.dur`. Metadata-only changes reuse cached audio.

Python API:

```python
from viet_voice.batch import run

results = run(
    [{"id": "scene-001", "text": "Căn nhà im lặng…"}],
    out_dir="audio/voice",
    voice="huu_dat",
    speed=1.15,
    delivery_style="truyen_ma",
    sr=48000,
    dict_path="phat-am.json",
)
```

Additional CLI controls: `--trim` / `--no-trim` for leading/trailing silence only, `--normalize peak|none`, `--threads 8`, `--low-priority`, and `--log-format json|lines`. Internal pauses are preserved. Use JSON logging for machine-readable stdout; diagnostics go to stderr.

### Change the port

Set `VIET_VOICE_PORT` before launching if another tool uses port 8765. In PowerShell:

```powershell
$env:VIET_VOICE_PORT = "8766"
.\.venv\Scripts\python.exe -m backend.launch
```

Linux/macOS: `VIET_VOICE_PORT=8766 .venv/bin/python -m backend.launch`. Launchers share the variable and open the browser on the selected port. Run only one server per data directory.

## Training status

The default voice remains the **original KorvaTTS Hữu Đạt**. A separate VieNeu v3 Turbo LoRA smoke test completed **3 optimizer steps** and saved an adapter. This verifies a small technical training path, not improved speech quality. It does not modify Hữu Đạt and is not used by the app. See [training documentation](training/vieneu/README.md).

There is no validated Korva fine-tuning/LoRA path in this repository. Pause and pronunciation controls do not train the model. VieNeu's pipeline cannot be applied directly to Korva; Korva training is deferred from this update.

Training requires suitable recordings, matching transcripts, recording-session metadata, and appropriate usage rights. Keep personal recordings, consent evidence, and checkpoints out of Git. The complete dataset-to-merged-model pipeline has not been validated end to end on a sufficient real dataset.

VoxCPM2 is an optional experiment installed separately through `requirements-voxcpm.txt`; it is not part of the default CPU runtime and has not been tested on Windows in this release. Style prompts do not guarantee a particular delivery.

## Validation and contributions

Windows checks cover real CPU synthesis, progress, cancellation, downloads, library persistence, and a clean Python environment. Eight CPU threads were selected after comparing 2/4/8 threads on one machine. [Benchmark results](evaluation/long-form/cpu-benchmark.json) are not a naturalness score or a universal optimum.

Use [Issues](https://github.com/DinhVietKhoi/viet-voice/issues) for bugs and feature requests. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [development guide](TIEP-TUC-VOI-CODEX.md).

## License

Original project code is available under [MIT](LICENSE). Third-party models, libraries, and assets retain their own licenses; the repository license does not replace their terms. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Model weights, personal datasets, and the experimental adapter are not included.
