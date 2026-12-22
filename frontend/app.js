const narrationForm = document.querySelector('#voice-form');
const narrationText = document.querySelector('#text');
const statusMessage = document.querySelector('#status');
const generateButton = document.querySelector('#generate');
const audioOutput = document.querySelector('#output');
const engineSelection = document.querySelector('#engine');
const voiceSelection = document.querySelector('#voice_id');
const progressSection = document.querySelector('#job-progress');
const cancellationButton = document.querySelector('#cancel-job');
const punctuationPauseToggle = document.querySelector('#enable-punctuation-pauses');
const pronunciationDictionaryInput = document.querySelector('#pronunciation-dictionary');
const punctuationPauseDefaults = {comma: 0.2, sentence: 0.5, ellipsis: 1.2, colon: 0.35, semicolon: 0.35};
const deliveryStyleSelection = document.querySelector('#delivery-style');
let activeJobId = null;
let pollTimer = null;
let referencePreviewUrl = null;
let experimentalOutputUrl = null;
const stateLabels = {
  queued: 'Đang chờ', running: 'Đang tạo', completed: 'Hoàn tất', failed: 'Lỗi',
  cancelled: 'Đã dừng', interrupted: 'Bị gián đoạn',
};

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const responseBody = await response.json();
  if (!response.ok) {
    const errorDetail = responseBody.detail;
    throw new Error(typeof errorDetail === 'string' ? errorDetail : 'Thông số không hợp lệ hoặc máy chủ chưa sẵn sàng.');
  }
  return responseBody;
}

function updateTextCount() {
  document.querySelector('#count').textContent = `${narrationText.value.length.toLocaleString('vi-VN')} / 20.000 ký tự`;
  try { localStorage.setItem('viet-voice-draft', narrationText.value); } catch (_) {}
}

function updateSpeechOptionsAvailability() {
  const isKorva = engineSelection.value === 'korva';
  document.querySelector('#speech-options').hidden = !isKorva;
  punctuationPauseToggle.disabled = !isKorva;
  pronunciationDictionaryInput.disabled = !isKorva;
  document.querySelector('#punctuation-pause-fields').disabled = !isKorva || !punctuationPauseToggle.checked;
}

function saveSpeechOptionsDraft() {
  const pauseInputs = {};
  for (const pauseName of Object.keys(punctuationPauseDefaults)) {
    pauseInputs[pauseName] = document.querySelector(`#pause-${pauseName}`).value;
  }
  try {
    localStorage.setItem('viet-voice-speech-options', JSON.stringify({enabled: punctuationPauseToggle.checked,
      pauseInputs, dictionaryText: pronunciationDictionaryInput.value}));
  } catch (_) {}
}

function parseSpeechOptions() {
  let punctuationPauses = null;
  if (punctuationPauseToggle.checked) {
    punctuationPauses = {};
    for (const pauseName of Object.keys(punctuationPauseDefaults)) {
      const pauseInput = document.querySelector(`#pause-${pauseName}`);
      const pauseSeconds = Number(pauseInput.value);
      if (!pauseInput.value.trim() || !Number.isFinite(pauseSeconds) || pauseSeconds < 0 || pauseSeconds > 5) {
        throw new Error('Khoảng nghỉ dấu câu phải là số từ 0 đến 5 giây.');
      }
      punctuationPauses[pauseName] = pauseSeconds;
    }
  }
  const dictionaryEntries = [];
  for (const [lineIndex, dictionaryLine] of pronunciationDictionaryInput.value.split(/\r?\n/).entries()) {
    if (!dictionaryLine.trim()) continue;
    const separatorIndex = dictionaryLine.indexOf('=');
    const originalSpelling = dictionaryLine.slice(0, separatorIndex).trim();
    const spokenSpelling = dictionaryLine.slice(separatorIndex + 1).trim();
    if (separatorIndex < 1 || !originalSpelling || !spokenSpelling) {
      throw new Error(`Từ điển dòng ${lineIndex + 1}: dùng định dạng Chữ gốc = Cách đọc.`);
    }
    if (originalSpelling.length > 100 || spokenSpelling.length > 200) {
      throw new Error(`Từ điển dòng ${lineIndex + 1}: chữ gốc tối đa 100 ký tự, cách đọc tối đa 200 ký tự.`);
    }
    if (dictionaryEntries.some(([existingSpelling]) => existingSpelling === originalSpelling)) {
      throw new Error(`Từ điển dòng ${lineIndex + 1}: chữ gốc bị trùng.`);
    }
    dictionaryEntries.push([originalSpelling, spokenSpelling]);
  }
  const dictionaryCharacterCount = dictionaryEntries.reduce((totalCharacters, [originalSpelling, spokenSpelling]) => totalCharacters + originalSpelling.length + spokenSpelling.length, 0);
  if (dictionaryEntries.length > 200 || dictionaryCharacterCount > 20000) {
    throw new Error('Từ điển tối đa 200 cặp và tổng cộng 20.000 ký tự.');
  }
  return {punctuation_pauses: punctuationPauses, pronunciation_dictionary: Object.fromEntries(dictionaryEntries)};
}

function restoreNarrationInputs(job) {
  narrationText.value = job.text;
  engineSelection.value = 'korva';
  voiceSelection.value = job.voice_id;
  deliveryStyleSelection.value = job.delivery_style || 'tu_nhien';
  document.querySelector('#speed').value = job.speed;
  document.querySelector('#paragraph-pause').value = job.paragraph_pause;
  punctuationPauseToggle.checked = Boolean(job.punctuation_pauses);
  for (const [pauseName, defaultPause] of Object.entries(punctuationPauseDefaults)) {
    document.querySelector(`#pause-${pauseName}`).value = job.punctuation_pauses?.[pauseName] ?? defaultPause;
  }
  pronunciationDictionaryInput.value = Object.entries(job.pronunciation_dictionary || {}).map(([originalSpelling, spokenSpelling]) => `${originalSpelling} = ${spokenSpelling}`).join('\n');
  document.querySelector('#korva-options').hidden = false;
  document.querySelector('#preview-reading').hidden = false;
  document.querySelector('#voxcpm-options').hidden = true;
  updateSpeechOptionsAvailability();
  saveSpeechOptionsDraft();
  updateTextCount();
  narrationText.focus();
}

function displayNarration(job) {
  activeJobId = job.id;
  const isProcessing = ['queued', 'running'].includes(job.state);
  generateButton.disabled = isProcessing;
  generateButton.firstElementChild.textContent = isProcessing ? 'Đang tạo bài đọc…' : 'Tạo giọng đọc';
  progressSection.hidden = !isProcessing;
  cancellationButton.disabled = !isProcessing;
  statusMessage.className = ['failed', 'interrupted'].includes(job.state) ? 'error' : '';
  statusMessage.textContent = `${stateLabels[job.state] || job.state} · ${job.message}`;
  const progressIndicator = document.querySelector('#progress');
  if (job.total_chunks) {
    progressIndicator.max = job.total_chunks;
    progressIndicator.value = job.completed_chunks;
  } else {
    progressIndicator.removeAttribute('value');
  }
  if (job.state === 'completed') {
    if (audioOutput.getAttribute('src') !== job.audio_url) audioOutput.src = job.audio_url;
    document.querySelector('#player').hidden = false;
    document.querySelector('#download').href = job.audio_url;
    document.querySelector('#download-text').href = `/api/narrations/${job.id}/text`;
    document.querySelector('#download-text').hidden = false;
    document.querySelector('#result-message').textContent = `${voiceSelection.querySelector(`option[value="${job.voice_id}"]`)?.textContent || job.voice_id} · ${Math.round(job.duration_seconds)} giây audio · tạo trong ${Math.round(job.generation_seconds)} giây · đã lưu trên máy.`;
  }
  try {
    if (isProcessing) localStorage.setItem('viet-voice-active-job', job.id);
    else localStorage.removeItem('viet-voice-active-job');
  } catch (_) {}
}

async function watchNarration(jobId) {
  clearTimeout(pollTimer);
  try {
    const job = await fetchJson(`/api/narrations/${jobId}`);
    if (activeJobId !== jobId) return;
    displayNarration(job);
    if (['queued', 'running'].includes(job.state)) {
      pollTimer = setTimeout(() => { watchNarration(jobId); }, 1500);
    } else {
      await refreshLibrary();
    }
  } catch (error) {
    statusMessage.textContent = `Chưa lấy được tiến trình: ${error.message} Trang sẽ thử kết nối lại.`;
    if (activeJobId === jobId) pollTimer = setTimeout(() => { watchNarration(jobId); }, 4000);
  }
}

async function refreshLibrary() {
  const library = document.querySelector('#library');
  try {
    const narrations = await fetchJson('/api/narrations');
    library.replaceChildren();
    if (!narrations.length) {
      const emptyMessage = document.createElement('p');
      emptyMessage.className = 'hint';
      emptyMessage.textContent = 'Chưa có bài đọc. Nhập nội dung hoặc dùng đoạn mẫu để tạo bài đầu tiên.';
      library.append(emptyMessage);
    }
    for (const job of narrations) {
      const libraryRow = document.createElement('div');
      libraryRow.className = 'library-row';
      const jobSummary = document.createElement('div');
      jobSummary.className = 'library-summary';
      const jobTitle = document.createElement('p');
      jobTitle.textContent = job.title;
      const jobDescription = document.createElement('small');
      jobDescription.textContent = `${new Date(job.created_at).toLocaleString('vi-VN')} · ${job.voice_id.replaceAll('_', ' ')}${job.duration_seconds ? ` · ${Math.round(job.duration_seconds)} giây` : ''}`;
      jobSummary.append(jobTitle, jobDescription);
      const stateTag = document.createElement('span');
      stateTag.className = `state-tag ${job.state}`;
      stateTag.textContent = stateLabels[job.state] || job.state;
      const selectionButton = document.createElement('button');
      selectionButton.type = 'button';
      selectionButton.textContent = job.state === 'completed' ? 'Nghe / tải' : ['queued', 'running'].includes(job.state) ? 'Xem tiến trình' : 'Dùng lại nội dung';
      selectionButton.addEventListener('click', async () => {
        if (activeJobId && !generateButton.disabled && job.state !== 'completed') clearTimeout(pollTimer);
        if (['queued', 'running', 'completed'].includes(job.state)) {
          if (generateButton.disabled && activeJobId !== job.id) {
            statusMessage.textContent = 'Hãy chờ hoặc dừng bài đang tạo trước khi chuyển bài.';
            return;
          }
          displayNarration(job);
          if (job.state === 'completed') {
            document.querySelectorAll('audio').forEach(player => player.pause());
            try { await audioOutput.play(); } catch (_) { statusMessage.textContent = 'Bấm nút Phát trong trình nghe để nghe bài này.'; }
            audioOutput.scrollIntoView({behavior: 'smooth', block: 'center'});
          } else {
            watchNarration(job.id);
          }
        } else {
          restoreNarrationInputs(job);
        }
      });
      libraryRow.append(jobSummary, stateTag, selectionButton);
      if (['queued', 'running', 'completed'].includes(job.state)) {
        const reuseButton = document.createElement('button');
        reuseButton.type = 'button';
        reuseButton.textContent = 'Dùng lại nội dung';
        reuseButton.addEventListener('click', () => {
          if (generateButton.disabled) {
            statusMessage.textContent = 'Hãy chờ hoặc dừng bài đang tạo trước khi dùng lại nội dung.';
            return;
          }
          restoreNarrationInputs(job);
        });
        libraryRow.append(reuseButton);
      }
      library.append(libraryRow);
    }
  } catch (error) {
    library.textContent = `Chưa tải được thư viện: ${error.message}`;
  }
}

engineSelection.addEventListener('change', () => {
  document.querySelector('#korva-options').hidden = engineSelection.value !== 'korva';
  document.querySelector('#preview-reading').hidden = engineSelection.value !== 'korva';
  document.querySelector('#reading-preview').hidden = true;
  document.querySelector('#voxcpm-options').hidden = engineSelection.value !== 'voxcpm';
  updateSpeechOptionsAvailability();
});
document.querySelector('#speech-options').addEventListener('input', () => {
  updateSpeechOptionsAvailability();
  saveSpeechOptionsDraft();
});
narrationText.addEventListener('input', updateTextCount);
document.querySelector('#example').addEventListener('click', async () => {
  try {
    const response = await fetch('/long-form/text.txt');
    if (!response.ok) throw new Error('Không tải được nội dung mẫu.');
    narrationText.value = await response.text();
    updateTextCount();
    narrationText.focus();
  } catch (error) { statusMessage.textContent = error.message; }
});
document.querySelector('#import-text').addEventListener('click', () => { document.querySelector('#text-file').click(); });
document.querySelector('#text-file').addEventListener('change', async event => {
  const selectedFile = event.target.files[0];
  if (!selectedFile) return;
  if (selectedFile.size > 128000) { statusMessage.textContent = 'Tệp TXT quá lớn. Hãy chọn tệp dưới 128 KB.'; return; }
  const importedText = await selectedFile.text();
  if (importedText.length > 20000) { statusMessage.textContent = 'Nội dung vượt 20.000 ký tự. Hãy chia thành các bài nhỏ hơn.'; return; }
  narrationText.value = importedText;
  updateTextCount();
});
document.querySelector('#reference_audio').addEventListener('change', event => {
  if (referencePreviewUrl) URL.revokeObjectURL(referencePreviewUrl);
  const selectedFile = event.target.files[0];
  const preview = document.querySelector('#reference-preview');
  preview.hidden = !selectedFile;
  document.querySelector('#file-label').textContent = selectedFile ? selectedFile.name : 'Chọn tệp âm thanh';
  if (selectedFile) { referencePreviewUrl = URL.createObjectURL(selectedFile); preview.src = referencePreviewUrl; }
});
cancellationButton.addEventListener('click', async () => {
  if (!activeJobId) return;
  cancellationButton.disabled = true;
  try {
    const job = await fetchJson(`/api/narrations/${activeJobId}/cancel`, {method: 'POST'});
    statusMessage.textContent = job.message;
  } catch (error) { statusMessage.textContent = error.message; cancellationButton.disabled = false; }
});
document.querySelector('#preview-reading').addEventListener('click', async () => {
  const previewSection = document.querySelector('#reading-preview');
  const previewMessage = document.querySelector('#reading-preview-message');
  const warningList = document.querySelector('#reading-warnings');
  const previewText = document.querySelector('#reading-preview-text');
  previewSection.hidden = false;
  warningList.replaceChildren();
  previewText.hidden = true;
  if (!narrationText.value.trim()) { previewMessage.textContent = 'Hãy nhập nội dung cần đọc.'; return; }
  try {
    const preview = await fetchJson('/api/reading-preview', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text: narrationText.value, pronunciation_dictionary: parseSpeechOptions().pronunciation_dictionary}),
    });
    previewText.value = preview.spoken_text;
    previewText.hidden = false;
    previewMessage.textContent = preview.warnings.length ? `Có ${preview.warnings.length} chỗ cần xem lại:` : 'Số, ngày tháng và chữ viết tắt đã đổi thành chữ. Không có chỗ nào cần xem lại.';
    for (const warning of preview.warnings) {
      const warningItem = document.createElement('li');
      warningItem.textContent = warning;
      warningList.append(warningItem);
    }
  } catch (error) { previewMessage.textContent = error.message; }
});
document.querySelector('#refresh-library').addEventListener('click', refreshLibrary);

narrationForm.addEventListener('submit', async event => {
  event.preventDefault();
  statusMessage.className = '';
  if (!narrationText.value.trim()) { statusMessage.textContent = 'Hãy nhập nội dung cần đọc.'; return; }
  generateButton.disabled = true;
  try {
    if (engineSelection.value === 'korva') {
      const speechOptions = parseSpeechOptions();
      const job = await fetchJson('/api/narrations', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({text: narrationText.value, voice_id: voiceSelection.value,
          speed: Number(document.querySelector('#speed').value), paragraph_pause: Number(document.querySelector('#paragraph-pause').value), seed: 42,
          delivery_style: deliveryStyleSelection.value, ...speechOptions}),
      });
      displayNarration(job);
      refreshLibrary();
      watchNarration(job.id);
    } else {
      if (narrationText.value.length > 5000) throw new Error('VoxCPM thử nghiệm chỉ nhận tối đa 5.000 ký tự.');
      statusMessage.textContent = 'Đang tạo với VoxCPM. Bộ máy thử nghiệm này chưa có tiến trình theo đoạn.';
      const formData = new FormData();
      formData.append('text', narrationText.value);
      formData.append('engine', 'voxcpm');
      const referenceAudio = document.querySelector('#reference_audio').files[0];
      if (referenceAudio) formData.append('reference_audio', referenceAudio);
      formData.append('voice_description', ['#voice_preset', '#style_preset', '#voice_description'].map(selector => document.querySelector(selector).value).filter(Boolean).join('. '));
      const response = await fetch('/api/generate', {method: 'POST', body: formData});
      if (!response.ok) { const detail = await response.json(); throw new Error(detail.detail || 'Không tạo được giọng.'); }
      if (experimentalOutputUrl) URL.revokeObjectURL(experimentalOutputUrl);
      experimentalOutputUrl = URL.createObjectURL(await response.blob());
      audioOutput.src = experimentalOutputUrl;
      document.querySelector('#download').href = experimentalOutputUrl;
      document.querySelector('#download-text').hidden = true;
      document.querySelector('#player').hidden = false;
      document.querySelector('#result-message').textContent = 'Kết quả VoxCPM thử nghiệm; hãy tải xuống để giữ bản này.';
      statusMessage.textContent = 'Đã tạo audio VoxCPM. Chưa qua fine-tune.';
      generateButton.disabled = false;
    }
  } catch (error) {
    statusMessage.className = 'error';
    statusMessage.textContent = error.message;
    generateButton.disabled = false;
    generateButton.firstElementChild.textContent = 'Tạo giọng đọc';
  }
});

async function initializeWorkspace() {
  try { narrationText.value = localStorage.getItem('viet-voice-draft') || ''; } catch (_) {}
  try {
    const savedOptions = JSON.parse(localStorage.getItem('viet-voice-speech-options') || 'null');
    if (savedOptions) {
      punctuationPauseToggle.checked = savedOptions.enabled === true;
      pronunciationDictionaryInput.value = typeof savedOptions.dictionaryText === 'string' ? savedOptions.dictionaryText : '';
      for (const [pauseName, defaultPause] of Object.entries(punctuationPauseDefaults)) {
        document.querySelector(`#pause-${pauseName}`).value = savedOptions.pauseInputs?.[pauseName] ?? defaultPause;
      }
    }
  } catch (_) {}
  updateSpeechOptionsAvailability();
  updateTextCount();
  try {
    const health = await fetchJson('/api/health');
    document.querySelector('#connection-status').textContent = '● Chạy trên máy này';
    const experimentalOption = engineSelection.querySelector('option[value="voxcpm"]');
    experimentalOption.disabled = !health.engine_installed;
    if (!health.engine_installed) experimentalOption.textContent = 'VoxCPM — chưa cài';
    voiceSelection.value = health.narration_preset.voice_id;
    statusMessage.textContent = 'Sẵn sàng · Hữu Đạt · Mô hình có sẵn, chưa fine-tune.';
    let savedJobId = null;
    try { savedJobId = localStorage.getItem('viet-voice-active-job'); } catch (_) {}
    if (savedJobId) {
      activeJobId = savedJobId;
      watchNarration(savedJobId);
    }
  } catch (_) {
    document.querySelector('#connection-status').textContent = 'Chưa kết nối máy chủ';
    statusMessage.textContent = 'Ứng dụng chưa sẵn sàng. Kiểm tra cửa sổ chạy máy chủ rồi tải lại trang.';
  }
  await refreshLibrary();
}

initializeWorkspace();
