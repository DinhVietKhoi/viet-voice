async function loadLongFormComparison() {
  const comparisonSection = document.createElement('section');
  comparisonSection.className = 'panel comparison';
  comparisonSection.id = 'voice-reference';
  const sectionHeading = document.createElement('h2');
  sectionHeading.textContent = 'Hữu Đạt · Mẫu giọng mặc định';
  const comparisonDescription = document.createElement('p');
  comparisonDescription.className = 'hint';
  comparisonDescription.textContent = 'Mẫu Hữu Đạt là mốc nghe mặc định. Trang tạo giọng dùng tốc độ 1.15, có thêm tùy chọn nghỉ giữa đoạn. Đây là mô hình có sẵn; chưa có checkpoint Hữu Đạt được fine-tune.';
  comparisonSection.append(sectionHeading, comparisonDescription);
  const mainContent = document.querySelector('main');
  const referenceAnchor = mainContent.querySelector('#reference-anchor');
  if (referenceAnchor) referenceAnchor.replaceWith(comparisonSection);
  else mainContent.insertBefore(comparisonSection, mainContent.querySelector('form, .studio-grid'));
  try {
    const sampleResponse = await fetch('/api/baseline-samples');
    if (!sampleResponse.ok) throw new Error('Mẫu kể dài chưa sẵn sàng; hãy tải lại sau khi tạo xong.');
    const longFormSamples = await sampleResponse.json();
    if (!longFormSamples.samples.length) {
      comparisonDescription.textContent = 'Bản cài này chưa có audio mẫu. Anh có thể dùng đoạn mẫu trong khung Nội dung rồi tạo bằng Hữu Đạt; mẫu nghe sẽ được lưu trong thư viện.';
      return;
    }
    const preferredSamplesFirst = [...longFormSamples.samples].sort((firstSample, secondSample) => Number(secondSample.voice_id === 'huu_dat') - Number(firstSample.voice_id === 'huu_dat'));
    for (const sample of preferredSamplesFirst) {
      const sampleRow = document.createElement('div');
      sampleRow.className = 'comparison-row';
      const sampleName = document.createElement('p');
      sampleName.textContent = `${sample.name} · ${Math.round(sample.duration_seconds)} giây · ${sample.voice_id === 'huu_dat' ? 'Mặc định' : 'Mẫu đối chiếu'}`;
      const audioPlayer = document.createElement('audio');
      audioPlayer.controls = true;
      audioPlayer.preload = 'metadata';
      audioPlayer.src = `/long-form/${sample.file}`;
      audioPlayer.setAttribute('aria-label', `Đoạn kể dài ${sample.name}`);
      const playButton = document.createElement('button');
      playButton.type = 'button';
      playButton.className = 'primary';
      playButton.textContent = `Nghe ${sample.name}`;
      playButton.addEventListener('click', async () => {
        document.querySelectorAll('audio').forEach(otherPlayer => otherPlayer.pause());
        try {
          audioPlayer.currentTime = 0;
          await audioPlayer.play();
        } catch (error) {
          sampleName.textContent = `Không phát được: ${error.message}`;
        }
      });
      sampleRow.append(sampleName, audioPlayer, playButton);
      comparisonSection.append(sampleRow);
    }
    const storyDetails = document.createElement('details');
    const storySummary = document.createElement('summary');
    storySummary.textContent = 'Xem nội dung chung để đối chiếu phát âm và ngắt nghỉ';
    const storyText = document.createElement('p');
    storyText.style.whiteSpace = 'pre-line';
    storyText.style.lineHeight = '1.8';
    storyText.style.marginTop = '16px';
    storyText.textContent = longFormSamples.text;
    storyDetails.append(storySummary, storyText);
    const evaluationNote = document.createElement('p');
    evaluationNote.className = 'hint';
    evaluationNote.textContent = 'Sau training: chưa có checkpoint để so sánh. Khi có, giữ nguyên đoạn và cách tạo audio, nghe mù trước/sau, chấm 1–5 về trầm ấm, tự nhiên, nhịp kể và ổn định giọng; ghi riêng lỗi mất/lặp/sai từ. Đổi giọng hoặc giảm tốc độ không chứng minh training hiệu quả.';
    comparisonSection.append(storyDetails, evaluationNote);
  } catch (error) {
    comparisonDescription.textContent = error.message;
  }
}

loadLongFormComparison();
