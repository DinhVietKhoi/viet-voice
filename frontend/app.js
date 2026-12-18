const form = document.querySelector('#voice-form');
const text = document.querySelector('#text');
const file = document.querySelector('#reference_audio');
const count = document.querySelector('#count');
const status = document.querySelector('#status');
const button = document.querySelector('#generate');
const output = document.querySelector('#output');
const preview = document.querySelector('#reference-preview');
const engine = document.querySelector('#engine');
engine.addEventListener('change', () => {
  document.querySelector('#korva-options').hidden = engine.value !== 'korva';
  document.querySelector('#voxcpm-options').hidden = engine.value !== 'voxcpm';
});
let outputUrl;
let previewUrl;
let previousUrl;
let outputDescription;

fetch('/comparison/noi-dung.json').then(response => {
  if (!response.ok) throw new Error();
  return response.json();
}).then(samples => {
  const container = document.querySelector('#comparison-samples');
  for (const sample of samples) {
    const row = document.createElement('div');
    row.className = 'comparison-row';
    const quote = document.createElement('p');
    quote.textContent = `“${sample.text}”`;
    row.append(quote);
    for (const [label, filename] of [['Người thật', sample.human], ['AI', sample.ai]]) {
      const group = document.createElement('div');
      const title = document.createElement('strong');
      title.textContent = label;
      const audio = document.createElement('audio');
      audio.controls = true;
      audio.preload = 'none';
      audio.src = `/comparison/${encodeURIComponent(filename)}`;
      group.append(title, audio);
      row.append(group);
    }
    container.append(row);
  }
}).catch(() => { document.querySelector('#comparison-samples').textContent = 'Không tải được mẫu so sánh.'; });

function updateCount() { count.textContent = `${text.value.length.toLocaleString('vi-VN')} ký tự`; }
text.addEventListener('input', updateCount);
document.querySelector('#example').addEventListener('click', () => {
  text.value = 'Đêm hôm ấy, con đường làng vắng lặng lạ thường. Chỉ còn tiếng gió lùa qua những tán cây, và một ánh đèn nhỏ le lói ở cuối đường.';
  updateCount();
  text.focus();
});
file.addEventListener('change', () => {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  const selected = file.files[0];
  document.querySelector('#file-label').textContent = selected ? selected.name : 'Chọn tệp âm thanh';
  document.querySelector('#file-hint').textContent = selected ? 'Nhấn để chọn tệp khác' : 'WAV, FLAC hoặc OGG · 1–60 giây · tối đa 20 MB';
  preview.hidden = !selected;
  if (selected) { previewUrl = URL.createObjectURL(selected); preview.src = previewUrl; }
});
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!text.value.trim()) { status.textContent = 'Hãy nhập nội dung cần đọc.'; status.className = 'error'; text.focus(); return; }
  button.disabled = true;
  button.firstElementChild.textContent = 'Đang tạo giọng…';
  status.className = '';
  status.textContent = 'Đang tạo âm thanh. Lần chạy đầu có thể mất nhiều thời gian.';
  try {
    const data = new FormData();
    data.append('text', text.value.trim());
    data.append('engine', engine.value);
    data.append('voice_id', document.querySelector('#voice_id').value);
    if (engine.value === 'voxcpm' && file.files.length) data.append('reference_audio', file.files[0]);
    const description = [
      document.querySelector('#voice_preset').value,
      document.querySelector('#style_preset').value,
      document.querySelector('#voice_description').value.trim(),
    ].filter(Boolean).join('. ');
    if (engine.value === 'voxcpm' && description) data.append('voice_description', description);
    const response = await fetch('/api/generate', { method: 'POST', body: data });
    if (!response.ok) {
      let message = `Không thể tạo âm thanh (lỗi ${response.status}).`;
      try { const detail = await response.json(); message = detail.detail || detail.error || message; } catch (_) {}
      throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
    }
    const blob = await response.blob();
    if (!blob.size || !blob.type.startsWith('audio/')) throw new Error('Máy chủ không trả về âm thanh hợp lệ.');
    if (previousUrl) URL.revokeObjectURL(previousUrl);
    if (outputUrl) {
      previousUrl = outputUrl;
      document.querySelector('#previous-output').src = previousUrl;
      document.querySelector('#previous-description').textContent = outputDescription;
      document.querySelector('#previous-section').hidden = false;
    }
    outputUrl = URL.createObjectURL(blob);
    outputDescription = `${engine.options[engine.selectedIndex].text} · ${engine.value === 'korva' ? document.querySelector('#voice_id').selectedOptions[0].text : 'VoxCPM thử nghiệm'} · ${text.value.trim()}`;
    output.src = outputUrl;
    output.play().catch(() => {});
    document.querySelector('#download').href = outputUrl;
    document.querySelector('#player').hidden = false;
    document.querySelector('#result-message').textContent = 'Đã tạo xong. Nghe lại hoặc tải về để sử dụng.';
    status.textContent = 'Đã tạo âm thanh thành công.';
  } catch (error) {
    status.className = 'error';
    status.textContent = error.message || 'Không thể kết nối máy chủ. Hãy kiểm tra ứng dụng đang chạy rồi thử lại.';
  } finally {
    button.disabled = false;
    button.firstElementChild.textContent = 'Tạo giọng đọc';
  }
});
