const refreshButton = document.querySelector('#refresh');

async function refreshTrainingStatus() {
  refreshButton.disabled = true;
  try {
    const statusResponse = await fetch('/api/training-status');
    if (!statusResponse.ok) throw new Error('Không lấy được trạng thái máy chủ.');
    const trainingStatus = await statusResponse.json();
    document.querySelector('#gpu').textContent = trainingStatus.gpu;
    document.querySelector('#runtime').textContent = trainingStatus.pytorch_installed
      ? 'Có PyTorch; chưa xác minh CUDA hoặc cấu hình training.'
      : 'Môi trường đang chạy UI chưa cài PyTorch; chưa xác minh CUDA qua PyTorch.';
    if (trainingStatus.korva_installed) {
      document.querySelector('#runtime').textContent += ' Đã cài KorvaTTS để tạo baseline trên CPU; đây không phải training.';
    }
    const technicalTest = trainingStatus.technical_test;
    if (technicalTest) {
      document.querySelector('#technical-summary').textContent = `Ghi nhận trên máy phát triển RTX 3060 Ti ngày 19/12/2026: VieNeu · ${technicalTest.voice} · ${technicalTest.optimizer_steps} bước thật · ${technicalTest.dataset_rows} clip / ${technicalTest.audio_seconds} giây dữ liệu · ${technicalTest.updated_lora_B_tensors} tensor LoRA B đã cập nhật. Đỉnh cấp phát tensor ${technicalTest.peak_allocated_gib.toFixed(2)} GiB, không gồm driver/cache hoặc đại diện bài train dài. Adapter đã lưu riêng, chưa tích hợp vào Hữu Đạt.`;
      const metricsContainer = document.querySelector('#technical-metrics');
      metricsContainer.replaceChildren();
      const metricsTable = document.createElement('table');
      metricsTable.className = 'metrics-table';
      const tableCaption = document.createElement('caption');
      tableCaption.textContent = 'Log optimizer thực tế của test kỹ thuật, không phải điểm tự nhiên';
      metricsTable.append(tableCaption);
      const tableHeader = document.createElement('tr');
      for (const label of ['Bước', 'Train loss', 'Audio loss']) {
        const headerCell = document.createElement('th');
        headerCell.textContent = label;
        tableHeader.append(headerCell);
      }
      metricsTable.append(tableHeader);
      for (const metric of trainingStatus.technical_metrics) {
        const metricRow = document.createElement('tr');
        for (const value of [metric.step, metric.loss, metric.audio_loss]) {
          const valueCell = document.createElement('td');
          valueCell.textContent = String(value);
          metricRow.append(valueCell);
        }
        metricsTable.append(metricRow);
      }
      metricsContainer.append(metricsTable);
    } else {
      document.querySelector('#technical-summary').textContent = 'Bản cài này chưa có log test training. Không có checkpoint được xác minh.';
    }
    document.querySelector('#blockers').replaceChildren(...trainingStatus.blockers.map(reason => {
      const blockerItem = document.createElement('li');
      blockerItem.textContent = reason;
      return blockerItem;
    }));
    document.querySelector('#checked').textContent = `Kiểm tra lúc ${new Date(trainingStatus.checked_at).toLocaleString('vi-VN')}`;
  } catch (error) {
    document.querySelector('#gpu').textContent = error.message;
    document.querySelector('#runtime').textContent = 'Trạng thái chưa xác minh; không có training được khởi chạy từ màn hình này.';
  } finally {
    refreshButton.disabled = false;
  }
}

async function loadBaselineSamples() {
  const samplesContainer = document.querySelector('#samples');
  try {
    const samplesResponse = await fetch('/comparison/noi-dung.json');
    if (!samplesResponse.ok) throw new Error('Không tải được danh sách baseline.');
    const baselineSamples = await samplesResponse.json();
    for (const sample of baselineSamples) {
      const sampleRow = document.createElement('div');
      sampleRow.className = 'sample';
      const sampleDescription = document.createElement('p');
      const sampleLabel = document.createElement('span');
      sampleLabel.textContent = `BASELINE · CÂU ${sample.id}`;
      sampleDescription.append(sampleLabel, document.createTextNode(sample.text));
      const audioPlayer = document.createElement('audio');
      audioPlayer.controls = true;
      audioPlayer.preload = 'metadata';
      audioPlayer.src = `/comparison/${sample.ai}`;
      audioPlayer.setAttribute('aria-label', `Baseline câu ${sample.id}`);
      const playButton = document.createElement('button');
      playButton.textContent = `Nghe câu ${sample.id}`;
      playButton.addEventListener('click', async () => {
        document.querySelectorAll('audio').forEach(otherPlayer => otherPlayer.pause());
        try {
          audioPlayer.currentTime = 0;
          await audioPlayer.play();
          playButton.textContent = `Đang phát câu ${sample.id}`;
        } catch (error) {
          playButton.textContent = `Không phát được: ${error.message}`;
        }
      });
      audioPlayer.addEventListener('ended', () => { playButton.textContent = `Nghe câu ${sample.id}`; });
      audioPlayer.addEventListener('pause', () => { playButton.textContent = `Nghe câu ${sample.id}`; });
      sampleRow.append(sampleDescription, audioPlayer, playButton);
      samplesContainer.append(sampleRow);
    }
  } catch (error) {
    samplesContainer.textContent = error.message;
  }
}

refreshButton.addEventListener('click', refreshTrainingStatus);
refreshTrainingStatus();
loadBaselineSamples();

document.querySelector('#dataset-form').addEventListener('submit', async event => {
  event.preventDefault();
  const prepareButton = document.querySelector('#prepare-dataset');
  const datasetStatus = document.querySelector('#dataset-status');
  const datasetResult = document.querySelector('#dataset-result');
  prepareButton.disabled = true;
  datasetResult.hidden = true;
  datasetStatus.textContent = 'Đang đọc manifest và kiểm tra các WAV trên máy…';
  try {
    const response = await fetch('/api/training/prepare', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({
      manifest_path: document.querySelector('#manifest-path').value,
      consent_record_path: document.querySelector('#consent-path').value,
      rights_confirmed: document.querySelector('#rights-confirmed').checked,
    })});
    const result = await response.json();
    if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Manifest hoặc đường dẫn không hợp lệ.');
    datasetStatus.textContent = result.message;
    datasetResult.textContent = `Train: ${result.summary.train_samples} clip\nValidation: ${result.summary.val_samples} clip\nNhóm buổi thu: ${result.summary.groups}\nThư mục đầu ra: ${result.prepared_directory}\nTraining: chưa khởi chạy`;
    datasetResult.hidden = false;
  } catch (error) {
    datasetStatus.textContent = error.message;
  } finally {
    prepareButton.disabled = false;
  }
});
