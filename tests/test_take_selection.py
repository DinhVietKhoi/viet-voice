import tempfile
import unittest
from pathlib import Path

import numpy as np

from training.build_dataset import LONGEST_CLIP_SECONDS, cut_clips, read_finished_labels
from viet_voice.speech import TAKE_LIMIT, choose_take_seed

SAMPLE_RATE = 16000


def speech_with_pause(pause_seconds):
    voice = np.sin(2 * np.pi * 150 * np.arange(SAMPLE_RATE) / SAMPLE_RATE).astype(np.float32) * 0.3
    return np.concatenate([voice, np.zeros(int(SAMPLE_RATE * pause_seconds), dtype=np.float32), voice])


class DraftModel:
    sample_rate = SAMPLE_RATE

    def __init__(self, pauses):
        self.pauses = pauses
        self.seeds = []

    def synthesize(self, text, *, seed, **options):
        self.seeds.append(seed)
        return speech_with_pause(self.pauses[len(self.seeds) - 1]), None


class TakeSelectionTests(unittest.TestCase):
    def test_first_natural_take_keeps_requested_seed(self):
        model = DraftModel([0.4])
        self.assertEqual(choose_take_seed(model, "Xin chào", "huu_dat", 1.15, 42), 42)
        self.assertEqual(model.seeds, [42])

    def test_stops_at_first_natural_take(self):
        model = DraftModel([2.0, 0.5, 0.4, 0.4])
        self.assertEqual(choose_take_seed(model, "Xin chào", "huu_dat", 1.15, 42), model.seeds[1])
        self.assertEqual(len(model.seeds), 2)

    def test_uses_shortest_pause_when_no_take_is_natural(self):
        model = DraftModel([2.0, 1.5, 1.1, 1.8])
        self.assertEqual(choose_take_seed(model, "Xin chào", "huu_dat", 1.15, 2**32 - 1), model.seeds[2])
        self.assertEqual(len(model.seeds), TAKE_LIMIT)
        self.assertTrue(all(0 <= seed < 2**32 for seed in model.seeds))


class ClipCuttingTests(unittest.TestCase):
    def test_clips_stay_within_length_limits(self):
        audio = np.concatenate([speech_with_pause(0.5)] * 80 + [np.zeros(0, dtype=np.float32)])
        audio = np.concatenate([np.concatenate([audio[i:i + 40000], np.zeros(8000, dtype=np.float32)]) for i in range(0, len(audio), 40000)])
        clips = cut_clips(audio, SAMPLE_RATE)
        self.assertGreater(len(clips), 2)
        for start, end in clips:
            self.assertTrue(3 <= (end - start) / SAMPLE_RATE <= LONGEST_CLIP_SECONDS)

    def test_truncated_last_label_is_dropped(self):
        with tempfile.TemporaryDirectory() as folder:
            labels_path = Path(folder) / "labels.jsonl"
            labels_path.write_text('{"audio": "a.wav"}\n{"audio": "b.w', encoding="utf-8")
            self.assertEqual(read_finished_labels(labels_path), {"a.wav"})
            self.assertEqual(labels_path.read_text(encoding="utf-8"), '{"audio": "a.wav"}\n')

    def test_short_recording_has_no_clips(self):
        self.assertEqual(cut_clips(speech_with_pause(0.5), SAMPLE_RATE), [])


if __name__ == "__main__":
    unittest.main()
